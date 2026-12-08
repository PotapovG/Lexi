#!/usr/bin/env python3
"""Authored teaching feedback through the real grader and durable lesson receipts."""
from pathlib import Path
import json
import sys
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import mixed_review_cards as review
import server


class ScenarioFeedback(IsolatedDatabase):
    def mark(self, cid, selected, lang="ru", uid=None):
        return server.mark(uid or self.uid, dict(
            id=cid, direction="grammar_fill", lang=lang, selected=selected))

    def test_every_scene_has_localized_teaching_instead_of_the_answer_template(self):
        self.assertEqual(len(review.FEEDBACK), 50)
        banned = ("По смыслу подходит", "The fitting answer is",
                  "La respuesta adecuada es", "A resposta certa é",
                  "existing weak review", "существующий повтор")
        for card in review.CARDS:
            self.assertEqual(set(card["fullTips"]), set(review.LANGS))
            self.assertEqual(len(set(card["fullTips"].values())), 6)
            for lang in review.LANGS:
                with self.subTest(card=card["id"], lang=lang):
                    explanation = card["fullTips"][lang]
                    self.assertGreater(len(explanation), 100)
                    self.assertIn("\n\n", explanation)
                    self.assertFalse(any(value in explanation for value in banned))
                    question = server.format_question(card, "grammar_fill", lang)
                    for key in ("fullTips", "grammarTip", "clozeFormHint", "explanation"):
                        self.assertNotIn(key, question)
                    self.assertNotIn(explanation, json.dumps(question, ensure_ascii=False))

    def test_screenshot_explains_case_gender_and_adjective_agreement_in_every_locale(self):
        for lang in review.LANGS:
            with self.subTest(lang=lang):
                wrong = self.mark("g2261021_511", "ένα", lang, "article-" + lang)
                self.assertFalse(wrong["correct"])
                self.assertEqual(wrong["answer"], "έναν")
                self.assertIn("Έχω έναν αδελφό.", wrong["clozeGreek"])
                explanation = wrong["explanation"]
                for form in ("αδελφός", "ένας", "έναν", "ένα", "μια", "μικρός", "μικρό"):
                    self.assertIn(form, explanation)
                correct = self.mark("g2261021_511", "έναν", lang, "correct-" + lang)
                self.assertTrue(correct["correct"])
                self.assertEqual(correct["clozeFormHint"], explanation)
                self.assertEqual(correct["grammarTip"], explanation)

    def test_neuter_and_feminine_genitive_get_their_own_rule(self):
        for lang in review.LANGS:
            with self.subTest(lang=lang):
                correct = self.mark("g2261021_507", "ένα", lang)
                self.assertTrue(correct["correct"])
                wrong = self.mark("g2261021_507", "έναν", lang)
                self.assertFalse(wrong["correct"])
                self.assertIn("τηλέφωνο", wrong["explanation"])
                self.assertNotEqual(wrong["explanation"], review.BY_ID["g2261021_511"]["fullTips"][lang])
                possessive = self.mark("g2261021_510", "του", lang)
                self.assertFalse(possessive["correct"])
                for form in ("Μαρία", "Μαρίας", "της"):
                    self.assertIn(form, possessive["explanation"])

    def test_question_intent_is_given_before_choosing_an_interrogative(self):
        for cid in ("g2261021_495", "g2261021_508"):
            for lang in review.LANGS:
                question = server.format_question(review.BY_ID[cid], "grammar_fill", lang)
                self.assertNotEqual(question["note"], review.CHOICE_CUE[lang])
                self.assertNotIn(review.BY_ID[cid]["correct"], question["note"])
        self.assertIn("как", review.BY_ID["g2261021_495"]["ru"])
        self.assertIn("где", review.BY_ID["g2261021_508"]["ru"])

    def test_valid_time_question_is_no_longer_an_incorrect_choice(self):
        card = review.BY_ID["g2261021_519"]
        self.assertEqual(card["correct"], "Τι")
        self.assertNotIn("Ποια", card["options"])
        self.assertIn("Ποιος", card["options"])

    def test_existing_weak_points_receipt_keeps_grade_and_teaching_on_replay(self):
        # A real prior error prioritizes the reported card without test-only
        # product routes, catalog replacement or production learner data.
        self.mark("g2261021_511", "ένα")
        def read():
            with server.conn() as db:
                return server.board_read(db, self.uid, "ru", "weak")
        def action(name, **fields):
            body = dict(action=name, revision=read()["revision"],
                        requestId=str(uuid4()), lang="ru", **fields)
            with server.conn() as db:
                return server.board_write(db, self.uid, body, "weak")
        action("skills", skills=["grammar"])
        action("scope", chapters=[11])  # The complete family scene requires noun genitive.
        view = action("lesson_start")
        question = view["lesson"]["question"]
        self.assertEqual(question["id"], "g2261021_511")
        self.assertEqual(question["chapter"], 11)
        body = dict(action="answer", revision=view["revision"], requestId=str(uuid4()),
                    lang="ru", questionId=question["id"],
                    lessonIndex=view["lesson"]["index"], selected="ένα")
        with server.conn() as db:
            result = server.board_write(db, self.uid, body, "weak")
        with server.conn() as db:
            replay = server.board_write(db, self.uid, body, "weak")
        self.assertTrue(replay["replayed"])
        feedback = result["lastReceipt"]["feedback"]
        self.assertEqual(feedback, replay["lastReceipt"]["feedback"])
        self.assertEqual(feedback, read()["lastReceipt"]["feedback"])
        self.assertFalse(feedback["correct"])
        self.assertEqual(feedback["explanation"], review.BY_ID["g2261021_511"]["fullTips"]["ru"])
        with server.conn() as db:
            totals = db.execute(
                "SELECT SUM(attempts),SUM(correct) FROM progress WHERE user_id=? AND card_key LIKE ?",
                (self.uid, "g2261021_511:%")).fetchone()
        self.assertEqual(tuple(totals), (2, 0))


if __name__ == "__main__":
    unittest.main()
