#!/usr/bin/env python3
"""Real catalogue/lesson integration; temporary synthetic learner state only."""
from collections import Counter
import copy
from pathlib import Path
import sys
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import board_course as board
import server
import verb_gamma_cards as gamma
import weak_practice as weak

LANGS = ("ru", "en", "zh", "ar", "es", "pt")
NEW_IDS = {c["id"] for c in gamma.CARDS}


class GammaIntegration(IsolatedDatabase):
    def read(self):
        with server.conn() as db:
            return server.board_read(db, self.uid, "ru", "weak")

    def action(self, action, **fields):
        body = dict(action=action, revision=self.read()["revision"],
                    requestId=str(uuid4()), lang="ru", **fields)
        with server.conn() as db:
            return server.board_write(db, self.uid, body, "weak")

    def test_exact_scope_in_existing_weak_points(self):
        materials = server._board_materials()
        for chapters, expected in (([8], 0), ([9], 50), ([10], 18), ([9, 10], 68), ([11], 4)):
            state = weak._initial()
            state.update(skill="grammar", selectedSkills=["grammar"],
                         selectedChapters=chapters)
            pool, scoped = weak._pool(state, materials)
            additions = [p for p in pool if p["id"] in NEW_IDS]
            self.assertEqual(len(additions), expected)
            self.assertTrue(all(p["card"]["chapter"] in chapters for p in additions))
            self.assertTrue(all(p["card"]["typedAnswer"] for p in additions))
            for lang in LANGS:
                for slot, item in enumerate(additions):
                    q, = weak._questions(item, scoped, self.uid, 0, slot, lang, materials)
                    self.assertEqual(q["direction"], "grammar_fill")
                    self.assertEqual(q["choices"], [])
                    self.assertTrue(q["typedAnswer"])
                    self.assertEqual(q["lang"], lang)
                    for key in ("correct", "acceptedForms", "fullTranslations", "fullTips"):
                        self.assertNotIn(key, q)

    def test_gamma_appears_in_existing_verbs_and_grammar_lessons(self):
        for family in ("verb", "grammar"):
            for lang in LANGS:
                state = copy.deepcopy(board.DEFAULT)
                state.update(chapterLimit=9, selectedChapters=[9],
                             position=8*8 + board.FAMILIES.index(family))
                lesson = board._build_lesson(state, self.uid, lang, *server._board_materials())
                self.assertEqual(lesson["family"], family)
                self.assertTrue(any(q["id"] in NEW_IDS for q in lesson["items"]))
                self.assertTrue(all(q["chapter"] == 9 for q in lesson["items"]))
                if family == "verb":
                    self.assertTrue(all(q["grammarGroup"] in ("verb_G1", "verb_G2")
                                        for q in lesson["items"]))
        early = board._candidates("verb", 8, server.PRACTICE_ALL,
                                  server._grammar_guard.milestone, False)
        self.assertFalse(NEW_IDS & {c["id"] for c in early})

    def test_words_and_productive_grammar_share_one_session(self):
        self.action("skills", skills=["words", "grammar"])
        self.action("scope", chapters=[9, 10])
        self.action("lesson_start")
        with server.conn() as db:
            state, _ = weak._load(db, self.uid)
            items = weak.active(state)["items"]
        self.assertEqual(Counter(q["practiceSkill"] for q in items),
                         {"words": 6, "grammar": 6})
        self.assertTrue(any(q["id"] in NEW_IDS and q["typedAnswer"] for q in items))
        self.assertTrue(all(q["chapter"] in (9, 10) for q in items))

    def test_new_errors_use_existing_receipts_without_changing_old_scores(self):
        old = server.GRAMMAR2_ALL[0]
        server.mark(self.uid, dict(id=old["id"], direction="grammar_fill",
                                  lang="ru", selected=old["correct"]))
        with server.conn() as db:
            old_rows = [tuple(r) for r in db.execute(
                "SELECT * FROM progress WHERE user_id=? AND card_key LIKE ?",
                (self.uid, old["id"] + ":%"))]
        self.assertTrue(old_rows)
        self.action("skill", skill="grammar")
        self.action("scope", chapters=[9])
        view = self.action("lesson_start")
        q = view["lesson"]["question"]
        self.assertIn(q["id"], NEW_IDS)
        self.assertTrue(q["typedAnswer"])
        body = dict(action="answer", revision=view["revision"], requestId=str(uuid4()),
                    lang="ru", questionId=q["id"], lessonIndex=view["lesson"]["index"],
                    selected="λάθος")
        with server.conn() as db:
            result = server.board_write(db, self.uid, body, "weak")
        with server.conn() as db:
            replay = server.board_write(db, self.uid, body, "weak")
        self.assertTrue(replay["replayed"])
        self.assertEqual(result["lastReceipt"]["feedback"], replay["lastReceipt"]["feedback"])
        feedback = result["lastReceipt"]["feedback"]
        self.assertFalse(feedback["correct"])
        self.assertTrue(feedback["clozeGreek"])
        self.assertTrue(feedback["clozeTranslation"])
        self.assertTrue(feedback["clozeFormHint"])
        self.assertEqual(feedback["clozeTranslationLang"], "ru")
        with server.conn() as db:
            rows = db.execute(
                "SELECT attempts,correct,miss_debt FROM progress WHERE user_id=? AND card_key LIKE ?",
                (self.uid, q["id"] + ":%")).fetchall()
            self.assertEqual(sum(r["attempts"] for r in rows), 1)
            self.assertEqual(sum(r["correct"] for r in rows), 0)
            self.assertGreater(sum(r["miss_debt"] for r in rows), 0)
            after = [tuple(r) for r in db.execute(
                "SELECT * FROM progress WHERE user_id=? AND card_key LIKE ?",
                (self.uid, old["id"] + ":%"))]
        self.assertEqual(old_rows, after)


if __name__ == "__main__":
    unittest.main()
