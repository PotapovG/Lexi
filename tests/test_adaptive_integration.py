#!/usr/bin/env python3
"""Real scored journeys for adaptive practice; isolated synthetic learners only."""
from pathlib import Path
import copy
import sys
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import adaptive_practice as adaptive
import ai_insights_rules as rules
import board_course as board
import server
import study_tracks as tracks
import weak_practice as weak

FOCUS = "verb:verb_G1"


class AdaptiveIntegration(IsolatedDatabase):
    def read(self, namespace="weak", uid=None, lang="ru"):
        with server.conn() as db:
            return server.board_read(db, uid or self.uid, lang, namespace)

    def action(self, action, namespace="weak", uid=None, **fields):
        owner = uid or self.uid
        body = dict(action=action, revision=self.read(namespace, owner)["revision"],
                    requestId=str(uuid4()), lang="ru")
        body.update(fields)
        self.last_body = copy.deepcopy(body)
        with server.conn() as db:
            return server.board_write(db, owner, body, namespace)

    def answer(self, namespace="weak", wrong=False, acknowledge=True):
        lesson = self.read(namespace)["lesson"]
        self.assertIsNotNone(lesson)
        question = lesson["question"]
        if question["type"] == "life":
            correct = server._life.BY_ID[question["id"]]["accepted"][0]
        elif question["type"] == "lexicon":
            correct = server.vocab.VOCAB_BY_ID[question["id"]][question["lang"]]
        elif question["kind"] == "accent":
            correct = str(server.book_or_audio_card(question["id"])["accent_index"])
        else:
            correct = server.shape(server.book_or_audio_card(question["id"]),
                                   question["direction"], question["lang"])[1]
        selected = (next((c for c in question.get("choices", []) if c != correct),
                         "λάθος") if wrong else correct)
        result = self.action("answer", namespace, questionId=question["id"],
                             lessonIndex=lesson["index"], selected=selected)
        sent = copy.deepcopy(self.last_body)
        if acknowledge:
            self.action("ack_feedback", namespace,
                        requestId=result["lastReceipt"]["requestId"])
        return result, sent

    def recommendation(self, focus=FOCUS, namespace="weak", uid=None):
        items = self.read(namespace, uid)["recommendations"]["items"]
        return next((r for r in items if r["focus"] == focus), None)

    def prepare_focus_errors(self, count=4, unread_last=False):
        self.action("plan", skills=["grammar"], chapters=[9], focus=FOCUS)
        original = self.action("lesson_start")["lesson"]["runId"]
        wrong_ids = []
        first_body = None
        for index in range(count):
            question = self.read()["lesson"]["question"]
            self.assertTrue(question["typedAnswer"])
            self.assertEqual(rules.classify(server.book_or_audio_card(question["id"]))[0], FOCUS)
            wrong_ids.append(question["id"])
            result, body = self.answer(wrong=True,
                acknowledge=not (unread_last and index == count - 1))
            self.assertFalse(result["feedback"]["correct"])
            first_body = first_body or body
        recommendation = self.recommendation()
        self.assertIsNotNone(recommendation)
        return recommendation, original, wrong_ids, first_body

    def profile(self, chapters=(9,)):
        with server.conn() as db:
            return adaptive.profile(db, self.uid, server._board_materials(), list(chapters), "ru")

    def gamma_cards(self, focus=FOCUS):
        return [c for c in server._board_materials()[0]
                if c.get("chapter") == 9 and rules.classify(c)
                and rules.classify(c)[0] == focus and c.get("typedAnswer")]

    def mark_gamma(self, cards, correct=False):
        for card in cards:
            answer = server.shape(card, "grammar_fill", "ru")[1] if correct else "λάθος"
            server.mark(self.uid, dict(id=card["id"], direction="grammar_fill",
                                      lang="ru", selected=answer))

    def test_incomplete_run_errors_are_counted_once_and_replay_is_neutral(self):
        recommendation, run_id, wrong_ids, first_body = self.prepare_focus_errors()
        self.assertEqual(len(set(wrong_ids)), 4)
        self.assertEqual(recommendation["counts"]["answers"], 4)
        self.assertEqual(recommendation["counts"]["errors"], 4)
        self.assertEqual(recommendation["counts"]["targets"], 4)
        self.assertEqual(recommendation["responseType"], "typed")
        with server.conn() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts WHERE user_id=?",
                                        (self.uid,)).fetchone()[0], 4)
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM lesson_evidence_answers WHERE user_id=? AND run_id=?",
                (self.uid, run_id)).fetchone()[0], 4)
            self.assertIsNone(db.execute(
                "SELECT completed_at FROM lesson_evidence_runs WHERE user_id=? AND run_id=?",
                (self.uid, run_id)).fetchone()[0])
            replay = server.board_write(db, self.uid, first_body, "weak")
        self.assertTrue(replay["replayed"])
        self.assertEqual(self.recommendation()["counts"], recommendation["counts"])
        self.assertEqual(self.read()["lesson"]["attempts"], 4)
        self.action("scope", "board", chapters=[9])
        self.assertEqual(self.recommendation(namespace="board")["counts"],
                         recommendation["counts"])
        self.assertEqual(self.read(uid="another-synthetic-learner")["recommendations"]["items"], [])

    def test_start_is_owned_scoped_atomic_and_preserves_parked_feedback(self):
        recommendation, original_run, wrong_ids, _ = self.prepare_focus_errors(unread_last=True)
        old_receipt = self.read()["lastReceipt"]["requestId"]
        with server.conn() as db:
            state, _ = weak._load(db, self.uid)
            frozen = copy.deepcopy(weak.active(state))
            attempts_before = db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
        started = self.action("recommendation_start",
            recommendationId=recommendation["id"], chapters=[9])
        request = copy.deepcopy(self.last_body)
        self.assertIsNotNone(started["lesson"])
        self.assertEqual(started["focus"], FOCUS)
        self.assertEqual(started["selectedChapters"], [9])
        self.assertEqual(started["selectedSkills"], ["grammar"])
        with server.conn() as db:
            state, _ = weak._load(db, self.uid)
            current = weak.active(state)
            frozen_after = next(c["active"] for c in state["contexts"].values()
                if c.get("active") and c["active"]["runId"] == original_run)
            self.assertEqual(frozen_after["items"], frozen["items"])
            self.assertEqual(frozen_after["at"], frozen["at"])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0], attempts_before)
            self.assertTrue(all(q["chapter"] == 9 and q.get("typedAnswer")
                                for q in current["items"]))
            self.assertTrue(all(rules.classify(server.book_or_audio_card(q["id"]))[0] == FOCUS
                                for q in current["items"]))
            self.assertTrue(set(q["id"] for q in current["items"]) - set(wrong_ids))
            replay = server.board_write(db, self.uid, request, "weak")
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["lesson"]["runId"], started["lesson"]["runId"])
        # A typed recommendation must not leak its response filter into an
        # existing choice-based plan opened from Statistics or another view.
        word_plan = self.action("plan", skills=["words"], chapters=[1], focus="meaning")
        self.assertGreater(word_plan["poolSize"], 0)
        restored = self.action("plan", skills=["grammar"], chapters=[9], focus=FOCUS)
        self.assertEqual(restored["lesson"]["runId"], original_run)
        self.assertEqual(restored["lastReceipt"]["requestId"], old_receipt)
        other_before = self.read(uid="another-synthetic-learner")["revision"]
        with self.assertRaisesRegex(ValueError, "recommendation_unavailable"):
            self.action("recommendation_start", uid="another-synthetic-learner",
                        recommendationId=recommendation["id"], chapters=[9])
        self.assertEqual(self.read(uid="another-synthetic-learner")["revision"], other_before)

    def test_successful_transfer_reduces_priority_without_rewriting_history(self):
        recommendation, _, wrong_ids, _ = self.prepare_focus_errors()
        key = recommendation["id"]
        before = self.profile()["byKey"][key]["debt"]
        with server.conn() as db:
            old_attempts = [tuple(row) for row in db.execute(
                "SELECT * FROM attempts WHERE user_id=? ORDER BY id", (self.uid,))]
            old_evidence = [tuple(row) for row in db.execute(
                "SELECT * FROM lesson_evidence_answers WHERE user_id=? ORDER BY ordinal", (self.uid,))]
        self.action("recommendation_start", recommendationId=key, chapters=[9])
        answered = []
        for _ in range(40):
            view = self.read()
            if not view["lesson"]:
                break
            answered.append(view["lesson"]["question"]["id"])
            self.answer()
        else:
            self.fail("Recommended practice did not end in a bounded number of answers")
        self.assertTrue(set(answered) - set(wrong_ids), "Practice must transfer to different examples")
        topic = self.profile()["byKey"].get(key)
        self.assertLess(topic["debt"] if topic else 0, before)
        self.assertIsNone(self.recommendation())
        with server.conn() as db:
            self.assertEqual([tuple(row) for row in db.execute(
                "SELECT * FROM attempts WHERE user_id=? ORDER BY id LIMIT 4", (self.uid,))],
                old_attempts)
            for original in old_evidence:
                after = db.execute(
                    "SELECT * FROM lesson_evidence_answers WHERE user_id=? AND run_id=? AND ordinal=?",
                    (original[0], original[1], original[2])).fetchone()
                self.assertEqual(tuple(after), original)
        self.assertEqual(self.read("board")["totals"]["lessons"], 0)

    def test_sparse_scope_and_stale_recommendation_never_widen_the_course(self):
        recommendation, _, _, _ = self.prepare_focus_errors()
        outside = self.action("scope", chapters=[1, 3, 6])
        self.assertEqual(outside["recommendations"]["items"], [])
        before = outside["revision"]
        with self.assertRaisesRegex(ValueError, "recommendation_unavailable"):
            self.action("recommendation_start", recommendationId=recommendation["id"],
                        chapters=[1, 3, 6])
        self.assertEqual(self.read()["revision"], before)
        self.assertEqual(self.read()["selectedChapters"], [1, 3, 6])
        with self.assertRaisesRegex(ValueError, "recommendation_unavailable"):
            self.action("recommendation_start", recommendationId="invented:typed", chapters=[9])
        self.assertEqual(self.read()["revision"], before)
        self.action("scope", "board", chapters=[9, 11])
        scoped = self.recommendation(namespace="board")
        self.assertTrue(set(scoped["chapters"]) <= {9, 11})
        started = self.action("recommendation_start", recommendationId=scoped["id"], chapters=[9])
        self.assertEqual(started["selectedChapters"], [9])
        with server.conn() as db:
            state, _ = weak._load(db, self.uid)
            for question in weak.active(state)["items"]:
                card = server.book_or_audio_card(question["id"])
                self.assertEqual(question["chapter"], 9)
                self.assertLessEqual(server._grammar_guard.milestone(card), 9)

    def test_guided_lesson_mix_stays_bounded_and_answered_run_is_frozen(self):
        self.mark_gamma(self.gamma_cards()[:4])
        with server.conn() as db:
            state, revision, _ = board._load(db, self.uid)
            state.update(chapterLimit=9, selectedChapters=[9],
                         position=8 * 8 + board.FAMILIES.index("verb"))
            board.tracks._save(db, self.uid, "board", "shared", state, revision)
        started = self.action("lesson_start", "board")
        self.assertGreater(started["lesson"]["adaptiveCount"], 0)
        self.assertLessEqual(started["lesson"]["adaptiveCount"], 2)
        self.assertLessEqual(started["lesson"]["adaptiveCount"], started["lesson"]["count"] // 5)
        with server.conn() as db:
            state, _, _ = board._load(db, self.uid)
            items = copy.deepcopy(state["active"]["items"])
            self.assertEqual(sum(bool(q.get("adaptive")) for q in items),
                             started["lesson"]["adaptiveCount"])
            self.assertTrue(all(q["chapter"] == 9 and q["family"] == "verb" for q in items))
            self.assertTrue(all(not q.get("adaptive") or q.get("review") for q in items))
        self.answer("board")
        with server.conn() as db:
            state, _, _ = board._load(db, self.uid)
            frozen = copy.deepcopy(state["active"])
        self.mark_gamma(self.gamma_cards("verb:verb_G2")[:4])
        resumed = self.action("lesson_start", "board")
        self.assertEqual(resumed["lesson"]["runId"], frozen["runId"])
        self.assertEqual(resumed["lesson"]["at"], frozen["at"])
        with server.conn() as db:
            current, _, _ = board._load(db, self.uid)
            self.assertEqual(current["active"]["items"], frozen["items"])

    def matching_words(self, count=3):
        catalogue = {c["gr"]: c for c in server._board_materials()[0]
                     if c.get("kind") == "word" and c.get("chapter") in (1, 2, 3)}
        found = []
        for word in tracks.WORDS:
            if word["gr"] in catalogue and word["gr"] not in {w["gr"] for w in found}:
                found.append(word)
                if len(found) == count:
                    return found
        self.fail("Synthetic test requires vocabulary shared by existing Flashcards and the course")

    def test_flashcard_errors_feed_recommendations_and_immediate_correction_is_not_mastery(self):
        words = self.matching_words()
        self.action("scope", "board", chapters=[1, 2, 3])
        with server.conn() as db:
            state = tracks._anki_initial()
            state.update(phase="review", mastered=[w["id"] for w in words],
                         queue=[w["id"] for w in words])
            tracks._save(db, self.uid, "anki", "ru", state, 0)
        first_body = None
        for _ in words:
            with server.conn() as db:
                current = tracks.anki_get(db, self.uid, "ru")
                word = tracks.BY_ID[current["card"]["id"]]
                body = dict(action="answer", revision=current["revision"],
                            cardId=word["id"], selected=next(c for c in current["options"] if c != word["ru"]))
                answer = tracks.anki_action(db, self.uid, "ru", body)
                self.assertFalse(answer["feedback"]["correct"])
                first_body = first_body or body
        recommendation = self.recommendation("meaning", "board")
        self.assertIsNotNone(recommendation)
        self.assertEqual(recommendation["counts"]["errors"], 3)
        self.assertEqual(recommendation["counts"]["answers"], 3)
        with server.conn() as db, self.assertRaisesRegex(ValueError, "stale_track"):
            tracks.anki_action(db, self.uid, "ru", first_body)
        for _ in words:
            with server.conn() as db:
                current = tracks.anki_get(db, self.uid, "ru")
                word = tracks.BY_ID[current["card"]["id"]]
                tracks.anki_action(db, self.uid, "ru", dict(action="answer",
                    revision=current["revision"], cardId=word["id"], selected=word["ru"]))
        self.assertEqual(self.recommendation("meaning", "board")["counts"],
                         recommendation["counts"])
        self.assertEqual(self.read("board", "another-synthetic-learner")["recommendations"]["items"], [])

    def test_vocabulary_receipts_feed_shared_word_recommendations_once(self):
        words = self.matching_words()
        self.action("scope", "board", chapters=[1, 2, 3])
        body = None
        for word in words:
            body = dict(id=word["id"], direction="gr-target", lang="ru",
                        selected="synthetic wrong answer", requestId=str(uuid4()))
            with server.conn() as db:
                self.assertFalse(server.vocabulary_write(db, self.uid, body)["correct"])
        recommendation = self.recommendation("meaning", "board")
        self.assertIsNotNone(recommendation)
        self.assertEqual(recommendation["counts"]["answers"], 3)
        self.assertEqual(recommendation["counts"]["errors"], 3)
        with server.conn() as db:
            repeated = server.vocabulary_write(db, self.uid, body)
        self.assertTrue(repeated["replayed"])
        self.assertEqual(self.recommendation("meaning", "board")["counts"],
                         recommendation["counts"])
        self.assertEqual(self.read("board")["totals"]["answers"], 0)

    def test_connected_reading_recommendation_keeps_full_declared_scope_and_launches(self):
        chapters = list(range(1, 11))
        self.action("skills", skills=["reading"])
        self.action("scope", chapters=chapters)
        self.action("lesson_start")
        for _ in range(2):
            lesson = self.read()["lesson"]
            question = lesson["question"]
            self.assertEqual(question["type"], "reading")
            wrong = next(choice for choice in question["choices"]
                         if not weak.reading_score(question, choice)["correct"])
            result = self.action("answer", questionId=question["id"],
                                 lessonIndex=lesson["index"], selected=wrong)
            self.action("ack_feedback", requestId=result["lastReceipt"]["requestId"])
        recommendation = self.recommendation("reading")
        self.assertIsNotNone(recommendation)
        self.assertEqual(recommendation["chapters"], chapters)
        self.assertEqual(recommendation["counts"]["answers"], 2)
        self.assertEqual(recommendation["counts"]["errors"], 2)
        started = self.action("recommendation_start",
            recommendationId=recommendation["id"], chapters=chapters)
        self.assertIsNotNone(started["lesson"])
        self.assertEqual(started["selectedChapters"], chapters)
        self.assertEqual(started["lesson"]["question"]["type"], "reading")
        self.assertEqual(started["lesson"]["question"]["requiredChapters"], chapters)
        self.assertTrue(started["lesson"]["question"]["passages"])
        narrowed = self.action("scope", chapters=[10])
        self.assertEqual(narrowed["recommendations"]["items"], [])

    def test_cold_start_empty_scope_and_all_locales_are_honest(self):
        cold = self.read("board")["recommendations"]
        self.assertEqual(cold["status"], "collecting")
        self.assertEqual(cold["items"], [])
        empty = self.action("scope", "board", chapters=[])["recommendations"]
        self.assertEqual(empty["status"], "empty_scope")
        self.assertEqual(empty["items"], [])
        self.prepare_focus_errors()
        self.action("scope", "board", chapters=[9])
        for lang in ("ru", "en", "zh", "ar", "es", "pt"):
            recommendation = self.read("board", lang=lang)["recommendations"]
            self.assertEqual(recommendation["status"], "ready")
            self.assertEqual(recommendation["items"][0]["focus"], FOCUS)
            self.assertTrue(recommendation["items"][0]["title"])
            self.assertEqual(recommendation["items"][0]["counts"]["answers"], 4)


if __name__ == "__main__":
    unittest.main()
