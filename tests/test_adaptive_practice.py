"""Behavioral checks for cross-mode adaptive evidence, without real accounts."""
import datetime as dt
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import adaptive_practice as adaptive
import lesson_evidence


class AdaptivePracticeTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,user_id TEXT,card_key TEXT,
            kind TEXT,correct INTEGER,created_at TEXT,assisted INTEGER DEFAULT 0)""")
        lesson_evidence.schema(self.db)
        adaptive.schema(self.db)
        self.now = dt.datetime(2026, 12, 8, 12, tzinfo=dt.timezone.utc)
        self.words = [dict(id="word" + str(i), kind="word", chapter=1, gr=gr)
                      for i, gr in enumerate(("το σπίτι", "το βιβλίο", "το τραπέζι", "το ποτήρι", "το μολύβι", "η πόρτα"))]
        self.verbs = [dict(id="gamma" + str(i), kind="grammar", chapter=9,
                          group="verb_G1", typedAnswer=True, gr="Synthetic catalogue prompt")
                      for i in range(10)]
        self.life = [dict(id="life" + str(i), kind="life", chapter=3) for i in range(4)]
        self.reading = [dict(id="a1-01:fact" + str(i), kind="reading", chapter=10,
                             requiredChapters=list(range(1, 11))) for i in range(3)]
        self.vocab = [dict(id="vocab" + str(i), gr=word["gr"]) for i, word in enumerate(self.words)]
        self.cards = self.words + self.verbs
        self.materials = (self.cards, self.vocab, None,
                          lambda card: card.get("ready", card["chapter"]), True, None)
        self.patches = [patch.object(adaptive, "_life_cards", return_value=self.life),
                        patch.object(adaptive, "_reading_cards", return_value=self.reading)]
        for p in self.patches:
            p.start()
        self.n = 0

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.db.close()

    def stamp(self, offset=0):
        return (self.now + dt.timedelta(seconds=offset)).isoformat(timespec="seconds")

    def attempt(self, card, correct=False, *, offset=-3600, uid="owner", assisted=False):
        self.db.execute("""INSERT INTO attempts(user_id,card_key,kind,correct,created_at,assisted)
            VALUES(?,?,?,?,?,?)""", (uid, card["id"] + ":direction", card["kind"], int(correct),
                                     self.stamp(offset), int(assisted)))

    def evidence(self, card, correct=False, *, kind=None, offset=-3600, mutate=None, uid="owner"):
        self.n += 1
        rid = "run-" + str(self.n)
        self.db.execute("""INSERT INTO lesson_evidence_runs
            VALUES(?,?,0,?,'synthetic','synthetic',1,0,?,NULL,NULL)""",
            (uid, rid, card["chapter"], self.stamp(offset)))
        item = dict(firstSubmission=True, cardId=card["id"],
                    question=dict(type=kind or card["kind"], kind=card["kind"]),
                    result=dict(correct=correct), skipped=False, unverified=False, assisted=False)
        if mutate:
            mutate(item)
        self.db.execute("INSERT INTO lesson_evidence_answers VALUES(?,?,0,?,?,?)",
                        (uid, rid, "request-" + str(self.n), json.dumps(item), self.stamp(offset)))
        return rid

    def profile(self, chapters=(1, 3, 9), uid="owner", lang="en"):
        return adaptive.profile(self.db, uid, self.materials, chapters, lang, self.now)

    def test_owner_isolation_and_no_invented_cold_start(self):
        before = self.profile()
        self.assertEqual(before["status"], "collecting")
        self.assertEqual(before["items"], [])
        self.attempt(self.words[0])
        self.attempt(self.words[1])
        profile = self.profile()
        self.assertEqual(profile["status"], "ready")
        self.assertEqual(profile["items"][0]["focus"], "meaning")
        self.assertEqual(profile["items"][0]["counts"]["errors"], 2)
        self.assertEqual(self.profile(uid="other")["observedAnswers"], 0)
        self.assertEqual(self.profile(chapters=[])["status"], "empty_scope")

    def test_quiz_evidence_does_not_duplicate_authoritative_attempt(self):
        for card in self.words[:2]:
            self.attempt(card)
            self.evidence(card, kind="quiz")
        result = self.profile()
        self.assertEqual(result["observedAnswers"], 2)
        self.assertEqual(result["items"][0]["counts"]["answers"], 2)

    def test_second_precision_ledger_keeps_numeric_answer_order(self):
        for i in range(8):
            self.attempt(dict(id="unavailable" + str(i), kind="word"), correct=True)
        self.attempt(self.words[0], correct=False)
        self.attempt(self.words[0], correct=True)
        result = self.profile()
        self.assertEqual(result["observedAnswers"], 1)
        self.assertEqual(result["cardScores"]["word0"], 2)
        self.assertEqual(result["byKey"]["meaning:choice"]["counts"]["errors"], 1)

    def test_simultaneous_cross_mode_correction_cannot_hide_error(self):
        self.attempt(self.words[0], correct=False, offset=-3000)
        adaptive.record_aux(self.db, "owner", "anki:1", self.vocab[0], True, "anki",
                            now=self.now-dt.timedelta(seconds=3000))
        result = self.profile()
        self.assertEqual(result["observedAnswers"], 1)
        self.assertEqual(result["cardScores"]["word0"], 2)

    def test_incomplete_nonquiz_lesson_is_evidence_without_waiting_for_finish(self):
        for card in self.life[:2]:
            self.evidence(card)
        result = self.profile()
        self.assertEqual(result["observedAnswers"], 2)
        self.assertEqual(result["items"][0]["focus"], "life")
        self.assertEqual(result["items"][0]["responseType"], "typed")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM lesson_evidence_runs WHERE completed_at IS NOT NULL").fetchone()[0], 0)

    def test_unverified_skipped_assisted_and_nonfirst_submissions_are_not_weaknesses(self):
        mutations = [
            lambda e: e.update(unverified=True),
            lambda e: e.update(skipped=True),
            lambda e: e.update(assisted=True),
            lambda e: e.update(firstSubmission=False),
            lambda e: e["result"].update(unverified=True),
        ]
        for change in mutations:
            self.evidence(self.life[0], mutate=change)
        self.attempt(self.words[0], assisted=True)
        self.assertEqual(self.profile()["observedAnswers"], 0)

    def test_recent_success_resolves_priority_without_rewriting_history(self):
        for i, card in enumerate(self.words[:2]):
            self.attempt(card, offset=-6000+i)
            self.attempt(card, correct=True, offset=-4000+i)
            self.attempt(card, correct=True, offset=-2000+i)
        result = self.profile()
        self.assertEqual(result["status"], "clear")
        self.assertEqual(result["byKey"]["meaning:choice"]["debt"], 0)
        self.assertEqual(result["cardScores"]["word0"], 0)
        self.assertEqual(result["cardScores"]["word1"], 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM attempts WHERE correct=0").fetchone()[0], 2)

    def test_fresh_same_rule_examples_are_prioritized_and_can_show_recovery(self):
        for i, card in enumerate(self.verbs[:2]):
            self.attempt(card, offset=-6000+i)
        weak = self.profile()
        self.assertGreater(adaptive.card_priority(weak, self.verbs[8]), 0)
        self.assertNotIn(self.verbs[8]["id"], weak["cardScores"])
        self.assertEqual(adaptive.card_priority(weak, self.words[0]), 0)
        for i, card in enumerate(self.verbs[2:6]):
            self.attempt(card, correct=True, offset=-3000+i)
        stronger = self.profile()
        self.assertEqual(adaptive.card_priority(stronger, self.verbs[8]), 0)
        self.assertEqual(stronger["status"], "clear")

    def test_flashcard_immediate_correction_is_not_recovery_or_another_error(self):
        word = self.vocab[0]
        self.assertTrue(adaptive.record_aux(self.db, "owner", "anki:0", word, False, "anki",
                                           context_key="batch-1", now=self.now-dt.timedelta(seconds=3000)))
        self.assertFalse(adaptive.record_aux(self.db, "owner", "anki:0", word, False, "anki",
                                            context_key="batch-1", now=self.now-dt.timedelta(seconds=2990)))
        adaptive.record_aux(self.db, "owner", "anki:1", word, True, "anki",
                            context_key="batch-1", now=self.now-dt.timedelta(seconds=2980))
        result = self.profile()
        self.assertEqual(result["observedAnswers"], 1)
        self.assertEqual(result["cardScores"]["word0"], 2)
        self.assertEqual(result["status"], "collecting")
        adaptive.record_aux(self.db, "owner", "anki:2", word, True, "anki",
                            context_key="review-2", now=self.now-dt.timedelta(seconds=1000))
        later = self.profile()
        self.assertEqual(later["observedAnswers"], 2)
        self.assertEqual(later["cardScores"]["word0"], 1)

    def test_vocabulary_aliases_join_book_words_but_no_student_text_is_stored(self):
        adaptive.record_aux(self.db, "owner", "vocab:0", self.vocab[0], False, "vocabulary",
                            now=self.now-dt.timedelta(seconds=2000))
        self.attempt(self.words[1], offset=-1990)
        result = self.profile()
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["cardScores"]["word0"], 2)
        self.assertNotIn("vocab0", result["cardScores"])
        columns = {row["name"] for row in self.db.execute("PRAGMA table_info(adaptive_aux_outcomes)")}
        self.assertFalse(columns & {"selected", "answer", "text", "prompt", "evidence"})
        self.assertEqual(adaptive.public(result)["items"], result["items"])
        self.assertNotIn("cardScores", adaptive.public(result))

    def test_scope_readiness_audio_and_culture_remain_hard_filters(self):
        late = dict(id="late", kind="grammar", group="case", chapter=1, ready=11)
        audio = dict(id="audio", kind="listening", chapter=1, sourceId="word0", audioVariants=[{"file": "synthetic.wav"}])
        culture = dict(id="cyq_fake", kind="word", chapter=1, gr="test")
        self.cards.extend([late, audio, culture])
        for card in (late, audio, culture, self.verbs[0]):
            self.attempt(card)
        self.materials = (*self.materials[:4], False, None)
        result = self.profile(chapters=[1])
        self.assertEqual(result["observedAnswers"], 0)
        self.assertEqual(result["items"], [])
        self.assertFalse(adaptive.record_aux(self.db, "owner", "culture", culture, False, "vocabulary", now=self.now))

    def test_reading_practice_counts_only_with_all_declared_chapters(self):
        for card in self.reading[:2]:
            self.evidence(card)
        self.assertEqual(self.profile(chapters=[10])["observedAnswers"], 0)
        result = self.profile(chapters=list(range(1, 11)))
        self.assertEqual(result["items"][0]["focus"], "reading")
        self.assertEqual(result["items"][0]["chapters"], list(range(1, 11)))
        self.assertEqual(result["items"][0]["responseType"], "choice")
        # No attempt from the actual exam ledger is loaded.
        self.attempt(self.reading[2])
        self.assertEqual(self.profile(chapters=list(range(1, 11)))["observedAnswers"], 2)

    def test_recognition_and_typed_production_have_separate_denominators(self):
        for card in self.verbs[:2]:
            self.attempt(card)
        choice = [dict(card, id="choice-" + card["id"], typedAnswer=False) for card in self.verbs[:2]]
        self.cards.extend(choice)
        for card in choice:
            self.attempt(card, correct=True)
        result = self.profile()
        self.assertEqual(result["byKey"]["verb:verb_G1:typed"]["counts"]["errors"], 2)
        self.assertEqual(result["byKey"]["verb:verb_G1:choice"]["counts"]["errors"], 0)
        self.assertGreater(adaptive.card_priority(result, self.verbs[3]), 0)
        self.assertEqual(adaptive.card_priority(result, choice[0]), 0)
        self.assertEqual(adaptive.response_type(self.verbs[0]), "typed")
        self.assertEqual(adaptive.response_type(choice[0]), "choice")

    def test_history_is_bounded_and_new_aux_storage_prunes_expired_rows(self):
        for card in self.words[:2]:
            self.attempt(card, offset=-31*86400)
        adaptive.record_aux(self.db, "owner", "old", self.vocab[0], False, "anki",
                            now=self.now-dt.timedelta(days=31))
        adaptive.record_aux(self.db, "owner", "new", self.vocab[1], True, "anki", now=self.now)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM adaptive_aux_outcomes").fetchone()[0], 1)
        self.assertEqual(self.profile()["observedAnswers"], 1)

    def test_topics_have_specific_six_locale_titles_and_unseen_matching_cards(self):
        for card in self.verbs[:2]:
            self.attempt(card)
        titles = []
        for lang in adaptive.LANGUAGES:
            item = self.profile(lang=lang)["items"][0]
            self.assertIn("Γ1", item["title"])
            self.assertEqual(adaptive.focus_title(item["focus"], lang, self.materials), item["title"])
            self.assertEqual(adaptive.title_for(self.verbs[0], lang), item["title"])
            self.assertEqual(item["availableCount"], len(self.verbs))
            self.assertEqual(item["chapters"], [9])
            titles.append(item["title"])
        self.assertEqual(len(set(titles)), 6)

    def test_missing_optional_tables_are_a_safe_cold_start(self):
        for table in ("attempts", "lesson_evidence_answers", "lesson_evidence_runs", "adaptive_aux_outcomes"):
            self.db.execute("DROP TABLE " + table)
        self.assertEqual(self.profile()["status"], "collecting")
        self.assertEqual(self.profile()["items"], [])


if __name__ == "__main__":
    unittest.main()
