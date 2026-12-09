#!/usr/bin/env python3
"""Real scored A1 preparation journeys; synthetic SQLite learners only."""
from pathlib import Path
import copy
import datetime as dt
import json
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import a1_preparation as prep
import board_course
import server
import weak_practice as weak


def title(value):
    return {lang: value + "-" + lang for lang in prep.LANGUAGES}


class PreparationEngine(IsolatedDatabase):
    def setUp(self):
        super().setUp()
        eligible = prep._eligible(server._board_materials())
        self.grammar = [card for card in eligible.values()
                        if card["kind"] == "grammar" and card.get("typedAnswer")][:3]
        self.word = next(card for card in eligible.values()
                         if card["kind"] == "word" and card["chapter"] == 1)
        self.fixture = {
            "id": "synthetic-teacher", "title": title("A1"),
            "sourceNote": title("teacher supplied goals"), "missingMaterials": [],
            "topics": [
                {"id": "synthetic_topic", "title": title("topic"), "chapters": [9],
                 "pages": [83], "objectives": [
                    {"id": "synthetic_rule", "title": title("rule"),
                     "cardIds": [card["id"] for card in self.grammar]},
                    {"id": "synthetic_word", "title": title("word"),
                     "cardIds": [self.word["id"]]},
                ]}],
            "dialogues": [
                {"id": "synthetic_dialogue", "title": title("dialogue"),
                 "chapters": [1], "pages": [],
                 "objectives": [{"id": "synthetic_exchange", "title": title("exchange"),
                                 "cardIds": [self.word["id"]]}],
                 "variants": [{"id": "synthetic_variant", "title": title("model"),
                               "turns": [{"speaker": "A", "text": "Καλημέρα."}],
                               "checklist": [title("say hello")]}]}
            ],
        }
        self.source_patch = patch.object(prep, "source", return_value=self.fixture)
        self.source_patch.start()
        self.addCleanup(self.source_patch.stop)

    def read(self, uid=None):
        with server.conn() as db:
            return server.board_read(db, uid or self.uid, "ru", "weak")

    def report(self, uid=None, lang="ru"):
        with server.conn() as db:
            return prep.get(db, uid or self.uid, lang, server._board_materials())

    def action(self, action, uid=None, **fields):
        owner = uid or self.uid
        body = dict(action=action, revision=self.read(owner)["revision"],
                    requestId=str(uuid4()), lang="ru")
        body.update(fields)
        self.last_body = copy.deepcopy(body)
        with server.conn() as db:
            return server.board_write(db, owner, body, "weak")

    def answer(self, wrong=False, acknowledge=False):
        lesson = self.read()["lesson"]
        question = lesson["question"]
        answer = server.shape(server.book_or_audio_card(question["id"]),
                              question["direction"], question["lang"])[1]
        selected = (next((c for c in question.get("choices", []) if c != answer), "λάθος")
                    if wrong else answer)
        result = self.action("answer", questionId=question["id"],
                             lessonIndex=lesson["index"], selected=selected)
        sent = copy.deepcopy(self.last_body)
        if acknowledge:
            self.action("ack_feedback", requestId=result["lastReceipt"]["requestId"])
        return result, sent

    def test_scoped_start_preserves_ordinary_plan_run_and_unread_feedback(self):
        self.action("skills", skills=["words"])
        self.action("scope", chapters=[2, 4])
        original = self.action("lesson_start")["lesson"]
        failed, _ = self.answer(wrong=True)
        old_receipt = failed["lastReceipt"]["requestId"]
        with server.conn() as db:
            original_state, _ = weak._load(db, self.uid)
            frozen = copy.deepcopy(weak.active(original_state))
            board_before = copy.deepcopy(board_course._load(db, self.uid)[0])
        view = self.action("preparation_start", objectiveId="synthetic_rule")
        self.assertEqual(view["preparation"]["objectiveId"], "synthetic_rule")
        self.assertTrue(view["lesson"]["question"]["typedAnswer"])
        self.assertIsNone(view["lastReceipt"])
        with server.conn() as db:
            state, _ = weak._load(db, self.uid)
            current = weak.active(state)
            self.assertTrue({q["id"] for q in current["items"]} <=
                            {card["id"] for card in self.grammar})
            self.assertEqual(state["preparationReturn"]["selectedChapters"], [2, 4])
            self.assertEqual(board_course._load(db, self.uid)[0], board_before)
        prep_run = view["lesson"]["runId"]
        self.answer(wrong=True, acknowledge=True)
        restored = self.action("preparation_end")
        self.assertIsNone(restored["preparation"])
        self.assertEqual(restored["selectedChapters"], [2, 4])
        self.assertEqual(restored["selectedSkills"], ["words"])
        self.assertEqual(restored["lesson"]["runId"], original["runId"])
        self.assertEqual(restored["lesson"]["at"], frozen["at"])
        self.assertEqual(restored["lastReceipt"]["requestId"], old_receipt)
        resumed = self.action("preparation_start", objectiveId="synthetic_rule")
        self.assertEqual(resumed["lesson"]["runId"], prep_run)
        self.assertEqual(resumed["lesson"]["at"], 1)

    def test_start_replay_invalid_id_and_account_isolation(self):
        initial = self.read()["revision"]
        with self.assertRaisesRegex(ValueError, "invalid_preparation_objective"):
            self.action("preparation_start", objectiveId="../../anything")
        self.assertEqual(self.read()["revision"], initial)
        started = self.action("preparation_start", objectiveId="synthetic_topic")
        body = copy.deepcopy(self.last_body)
        with server.conn() as db:
            replay = server.board_write(db, self.uid, body, "weak")
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["lesson"]["runId"], started["lesson"]["runId"])
        self.assertEqual(self.read()["revision"], started["revision"])
        self.assertIsNone(self.read("second-learner")["preparation"])
        self.assertEqual(self.report("second-learner")["summary"]["answers"], 0)
        self.assertEqual(self.report("second-learner")["summary"]["practicedCards"], 0)

    def test_first_response_progress_no_double_count_or_readiness_claim(self):
        before = self.report()["summary"]
        self.assertEqual(before["practicedCards"], 0)
        self.assertEqual(before["unseenCards"], 4)
        self.assertIsNone(before["recentAccuracy"])
        self.action("preparation_start", objectiveId="synthetic_rule")
        result, body = self.answer(wrong=True)
        after = self.report()["summary"]
        self.assertEqual(after["answers"], 1)
        self.assertEqual(after["typedAnswers"], 1)
        self.assertEqual(after["choiceAnswers"], 0)
        self.assertEqual(after["practicedCards"], 1)
        self.assertEqual(after["errorCards"], 1)
        self.assertNotIn("ready", after)
        self.assertNotIn("readiness", after)
        with server.conn() as db:
            replay = server.board_write(db, self.uid, body, "weak")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM attempts WHERE user_id=?",
                                        (self.uid,)).fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM lesson_evidence_answers WHERE user_id=?",
                                        (self.uid,)).fetchone()[0], 1)
        self.assertTrue(replay["replayed"])
        self.assertEqual(self.report()["summary"], after)
        # Another immediate scored presentation is not independent recovery.
        card = server.book_or_audio_card(body["questionId"])
        server.mark(self.uid, dict(id=card["id"], direction="grammar_fill",
                                  lang="ru", selected=card["correct"]))
        self.assertEqual(self.report()["summary"]["answers"], 1)
        self.assertEqual(self.report()["summary"]["errorCards"], 1)

    def test_durable_coverage_survives_recent_evidence_expiry(self):
        self.action("preparation_start", objectiveId="synthetic_rule")
        self.answer()
        old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=45)).isoformat()
        with server.conn() as db:
            db.execute("UPDATE attempts SET created_at=? WHERE user_id=?", (old, self.uid))
            db.execute("UPDATE lesson_evidence_answers SET created_at=? WHERE user_id=?", (old, self.uid))
        result = self.report()["summary"]
        self.assertEqual(result["practicedCards"], 1)
        self.assertEqual(result["answers"], 0)
        self.assertEqual(result["windowDays"], 30)

    def test_explicit_ordinary_selection_exits_preparation_without_scope_leak(self):
        self.action("skills", skills=["words"])
        self.action("scope", chapters=[2, 4])
        self.action("preparation_start", objectiveId="synthetic_rule")
        changed = self.action("skills", skills=["dialogue"])
        self.assertIsNone(changed["preparation"])
        self.assertEqual(changed["selectedChapters"], [2, 4])
        self.assertEqual(changed["selectedSkills"], ["dialogue"])
        with server.conn() as db:
            state, _ = weak._load(db, self.uid)
        self.assertNotIn("preparationReturn", state)

    def test_all_pool_deduplicates_content_and_source_is_localized(self):
        chosen = prep.plan("all", server._board_materials())
        self.assertEqual(len(chosen["cards"]), 4)
        for lang in prep.LANGUAGES:
            result = self.report(lang=lang)
            self.assertTrue(result["title"].endswith("-" + lang))
            self.assertTrue(result["dialogues"][0]["variants"][0]["checklist"][0].endswith("-" + lang))
            serialized = json.dumps(result)
            self.assertNotIn("cardIds", serialized)
            self.assertNotIn("acceptedForms", serialized)
            self.assertEqual(result["topics"][0]["practiceId"], "synthetic_topic")
        with self.assertRaisesRegex(ValueError, "invalid_language"):
            self.report(lang="xx")
        self.fixture["topics"][0]["objectives"][0]["cardIds"].append("nonexistent")
        with self.assertRaisesRegex(ValueError, "unavailable_preparation_cards"):
            prep.validate(server._board_materials())

    def test_different_dialogue_gaps_count_and_later_error_remains_visible(self):
        dialogue = next(card for card in prep._eligible(server._board_materials()).values()
                        if card["kind"] == "dialogue" and len(card["gaps"]) >= 2)
        self.fixture["dialogues"][0]["objectives"][0]["cardIds"] = [dialogue["id"]]
        self.action("preparation_start", objectiveId="synthetic_exchange")
        self.answer(acknowledge=True)
        _, wrong_body = self.answer(wrong=True, acknowledge=True)
        result = self.report()["dialogues"][0]["progress"]
        self.assertEqual(result["answers"], 2)
        self.assertEqual(result["correctAnswers"], 1)
        self.assertEqual(result["choiceAnswers"], 2)
        self.assertEqual(result["errorCards"], 1)
        server.mark(self.uid, dict(id=dialogue["id"], direction="gap1", lang="ru",
                                  selected=server.shape(dialogue, "gap1", "ru")[1]))
        repeated = self.report()["dialogues"][0]["progress"]
        self.assertEqual(repeated["answers"], 2)
        self.assertEqual(repeated["errorCards"], 1)

    def test_runtime_scope_fails_closed_for_later_or_unavailable_cards(self):
        later = next(card for card in server._board_materials()[0]
                     if card.get("chapter", 0) > 9)
        self.fixture["topics"][0]["objectives"][0]["cardIds"] = [later["id"]]
        view = self.report()["topics"][0]["objectives"][0]
        self.assertEqual(view["cardCount"], 0)
        self.assertEqual(view["unavailableCardCount"], 1)
        self.assertEqual(view["progress"]["status"], "unavailable")
        before = self.read()["revision"]
        with self.assertRaisesRegex(ValueError, "preparation_unavailable"):
            self.action("preparation_start", objectiveId="synthetic_rule")
        self.assertEqual(self.read()["revision"], before)


class PreparationSource(unittest.TestCase):
    def test_real_syllabus_has_five_topics_six_dialogue_families_and_eligible_cards(self):
        result = prep.validate(server._board_materials())
        self.assertEqual(result["topics"], 5)
        self.assertEqual(result["dialogues"], 6)
        self.assertGreaterEqual(result["objectives"], 30)
        self.assertGreater(result["cards"], 30)
        self.assertTrue(prep.source().get("missingMaterials"))
        for section in prep.sections():
            for objective in section["objectives"]:
                self.assertTrue(prep.plan(objective["id"], server._board_materials())["cards"])

    def test_mixed_preparation_covers_five_topics_and_shopping_rotates_objectives(self):
        materials = server._board_materials()
        for identifier in ("all", "shopping"):
            chosen = prep.plan(identifier, materials)
            pool, _ = prep.pool(identifier, materials)
            # Even strongly prioritized errors in the first theme do not erase
            # every other teacher topic from a mixed preparation pass.
            first_ids = prep._ids(prep.sections()[0])
            batch = weak._preparation_batch(pool, {"preparationObjective": identifier},
                chosen["skills"], set(), {cid: 7 for cid in first_ids}, None)
            ids = {item["id"] for item in batch}
            self.assertEqual(len(ids), len(batch))
            groups = (prep.source()["topics"] if identifier == "all" else
                      next(section for section in prep.sections()
                           if section["id"] == "shopping")["objectives"])
            self.assertLessEqual(len(groups), weak.BATCH)
            for group in groups:
                self.assertTrue(ids & prep._ids(group), (identifier, group["id"]))


if __name__ == "__main__":
    unittest.main()
