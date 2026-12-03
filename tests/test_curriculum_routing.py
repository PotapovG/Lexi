"""Curriculum regressions over the real catalogue; no learner DB or network."""
import copy
import json
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import board_course as board
import curriculum_objectives as objectives
import greek_life
import learning_locales
import life_answer_check
import scoped_reading
import server
import weak_practice as weak


class CurriculumRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = server.PRACTICE_ALL
        cls.by_id = {card["id"]: card for card in cls.cards}
        cls.materials = (cls.cards, server.vocab.VOCAB, server.format_question,
                         server._grammar_guard.milestone, False, lambda text: None)

    def lesson(self, chapter, family="grammar", selected=None, seed="curriculum-a", backlog=None):
        state = copy.deepcopy(board.DEFAULT)
        state.update(chapterLimit=chapter,
                     selectedChapters=selected if selected is not None else [chapter],
                     position=(chapter-1)*8 + board.FAMILIES.index(family),
                     backlog=backlog or {})
        return board._build_lesson(state, seed, "ru", *self.materials)

    def pool(self, chapters, skill):
        return weak._pool(dict(selectedChapters=chapters, selectedSkills=[skill]), self.materials)[0]

    def test_all_102_present_verb_cards_are_reachable_without_source_mutation(self):
        original = [c for c in self.cards if c["kind"] == "verb"]
        snapshot = copy.deepcopy(original)
        self.assertEqual(len(original), 102)
        candidates = board._candidates("verb", 20, self.cards, self.materials[3], False)
        self.assertEqual({c["id"] for c in candidates if c["kind"] == "verb"}, {c["id"] for c in original})
        self.assertTrue(all(c["chapter"] == c["introducedUnit"] for c in candidates if c["kind"] == "verb"))
        pool = self.pool(list(range(1,21)), "grammar")
        self.assertEqual({p["id"] for p in pool if p["card"]["kind"] == "verb"},
                         {c["id"] for c in original})
        for chapter in (2, 4, 7, 16, 20):
            lesson = self.lesson(chapter, "verb", list(range(1,chapter+1)))
            self.assertEqual(lesson["family"], "verb")
            self.assertTrue(all(objectives.verb_exercise(self.by_id[q["id"]])
                                and q["direction"] in ("conjugate", "grammar_fill")
                                and q["chapter"] <= chapter for q in lesson["items"]))
        self.assertEqual(original, snapshot)
        self.assertTrue(all(c["chapter"] == -9 for c in original))

    def test_strict_later_verb_lessons_teach_their_chapter_forms(self):
        for chapter in (9,11,12,13,14,15,16,17):
            lesson = self.lesson(chapter, "verb")
            self.assertEqual(lesson["family"], "verb")
            self.assertTrue(all(q["chapter"] == chapter and
                                objectives.verb_exercise(self.by_id[q["id"]])
                                for q in lesson["items"]))

    def test_all_63_plural_cards_and_both_directions_are_available(self):
        expected = {c["id"] for c in self.cards if c["kind"] == "plural"}
        self.assertEqual(len(expected), 63)
        candidates = board._candidates("grammar", 20, self.cards, self.materials[3], False)
        self.assertEqual({c["id"] for c in candidates if c["kind"] == "plural"}, expected)
        self.assertEqual({p["id"] for p in self.pool(list(range(1,21)), "grammar")
                          if p["card"]["kind"] == "plural"}, expected)
        self.assertEqual({board._direction({"kind":"plural"}, random.Random(n)) for n in range(20)},
                         {"sg-pl", "pl-sg"})
        for card in (c for c in candidates if c["kind"] == "plural"):
            for direction in ("sg-pl", "pl-sg"):
                question = server.format_question(card, direction, "ru")
                self.assertIn(server.shape(card, direction, "ru")[1], question["choices"])
        for seed in ("plural-a", "plural-b", "plural-c"):
            lesson = self.lesson(8, seed=seed)
            self.assertTrue(any(q["kind"] == "plural" for q in lesson["items"]))

    def test_new_views_correct_premature_forms_and_keep_scenarios_whole(self):
        cards = {c["id"]: c for c in objectives.views(self.cards)}
        for number in (3,7,8,10):
            cid = f"g2261021_{number:03}"
            self.assertEqual(cards[cid]["chapter"], 11)
            self.assertEqual(self.by_id[cid]["chapter"], 4)
        for number in (5,6):
            self.assertEqual(cards[f"g2261021_{number:03}"]["chapter"], 8)
        scenario = {f"g2261021_{n}" for n in range(509,514)}
        self.assertTrue(all(cards[cid]["chapter"] == 11 for cid in scenario))
        early = {p["id"] for p in self.pool([1,2,3,4], "grammar")}
        self.assertFalse(scenario & early)
        self.assertFalse(any(c.get("group") == "likes" for c in
                             board._candidates("grammar", 8, self.cards, self.materials[3], False)))
        self.assertTrue(all(c["chapter"] >= 9 for c in cards.values() if c.get("group") == "likes"))
        self.assertTrue(any(c["chapter"] == 16 for c in cards.values() if c.get("group") == "likes"))

    def test_every_current_chapter_objective_is_exercised_for_several_seeds_and_scopes(self):
        chapters = sorted({c["chapter"] for c in self.cards if c.get("grammarObjective")})
        self.assertTrue({4,9,12,17,18,19,20} <= set(chapters))
        for chapter in chapters:
            expected = {c["grammarObjective"] for c in self.cards
                        if c.get("chapter") == chapter and c.get("grammarObjective")}
            for selected in ([chapter], list(range(1,chapter+1))):
                for seed in ("curriculum-a", "curriculum-b", "curriculum-c"):
                    with self.subTest(chapter=chapter, selected=selected, seed=seed):
                        lesson = self.lesson(chapter, selected=selected, seed=seed)
                        actual = {self.by_id[q["id"]].get("grammarObjective")
                                  for q in lesson["items"] if q["chapter"] == chapter}
                        self.assertTrue(expected <= actual, (expected, actual))
                        self.assertLessEqual(len(lesson["items"]), 12)
                        self.assertTrue(all(q["chapter"] in selected for q in lesson["items"]))
                        self.assertTrue(all(not q.get("scenarioId") or
                                            q["chapter"] in objectives.scenario_chapters(chapter)
                                            for q in lesson["items"]))

    def test_objective_coverage_and_delayed_review_budget_coexist(self):
        chapter = 9
        cards = [c for c in self.cards if c.get("chapter") == chapter and c.get("grammarObjective")]
        backlog = {c["id"]: dict(id=c["id"],kind="grammar",family="grammar",chapter=chapter,
                                     due=True,errors=2,lastWrong="2026-01-01") for c in cards[:2]}
        lesson = self.lesson(chapter, backlog=backlog)
        expected = {c["grammarObjective"] for c in cards}
        actual = {self.by_id[q["id"]].get("grammarObjective") for q in lesson["items"]}
        self.assertTrue(expected <= actual)
        self.assertLessEqual(sum(q.get("review", False) for q in lesson["items"])*5,
                             len(lesson["items"]))

    def test_review_chapters_only_revisit_their_selected_block(self):
        for chapter, block in objectives.REVIEW_BLOCKS.items():
            for family in board.FAMILIES:
                lesson = self.lesson(chapter, family, selected=list(range(1, chapter+1)))
                self.assertTrue(all(q["chapter"] in set(block) | {chapter} for q in lesson["items"]),
                                (chapter, family))
            own = self.lesson(chapter)
            self.assertTrue(all(q["chapter"] == chapter for q in own["items"]))

    def test_each_chapter_has_localized_scoped_reading_without_answer_leaks(self):
        self.assertEqual({p["chapter"] for p in scoped_reading.PASSAGES}, set(range(1,21)))
        for chapter in range(1,21):
            entries = self.pool([chapter], "reading")
            self.assertTrue(entries)
            self.assertTrue(all(e["chapter"] == chapter and e.get("readingSource") == "chapter" for e in entries))
            for lang in scoped_reading.LANGUAGES:
                q = weak._questions(entries[0], [], "reader", 0, 0, lang, self.materials)[0]
                public = board._public_question({"at":0,"items":[q]})
                self.assertEqual(public["requiredChapters"], [chapter])
                self.assertEqual(public["promptLang"], lang)
                self.assertTrue(public["passages"])
                self.assertFalse({"correct", "answer", "explanation", "accepted", "questions"} & public.keys())
                self.assertFalse({"correct", "answer", "explanation", "questions"} & public["passages"][0].keys())
                _, item = scoped_reading._item(q["passageId"], q["itemId"])
                self.assertTrue(weak.reading_score(q, item["correct"])["correct"])
                wrong = next(value for value in q["choices"] if value != item["correct"])
                feedback = weak.reading_score(q, wrong)
                self.assertFalse(feedback["correct"])
                self.assertTrue(feedback["explanation"])
                with self.assertRaisesRegex(ValueError, "invalid_choice"):
                    weak.reading_score(q, "not an offered choice")

    def test_legacy_reading_ids_and_scorer_remain_available(self):
        entries = [e for e in self.pool(list(range(1,11)), "reading") if e.get("readingSource") != "chapter"]
        self.assertEqual(len(entries), 120)
        q = weak._questions(entries[0], [], "legacy-reader", 0, 0, "ru", self.materials)[0]
        paper = weak.exam_content.get_paper(q["paperId"])
        task = paper["reading"][0]
        fact = next(f for f in task["facts"] if f["id"] == q["itemId"])
        correct = next(p["name"] for p in task["people"] if p["id"] == fact["answer"])
        self.assertTrue(weak.reading_score(q, correct)["correct"])

    def test_later_writing_uses_existing_localized_scorer(self):
        added = [scene for scene in greek_life.SCENES if scene.get("localizations")]
        self.assertEqual(len(added), 10)
        self.assertEqual({s["chapter"] for s in added}, {12,13,17,18,19})
        for scene in added:
            for lang in scoped_reading.LANGUAGES:
                self.assertTrue(learning_locales.scene_text(scene, "prompt", lang))
                self.assertTrue(life_answer_check.evaluate(scene["accepted"][0], scene["accepted"], lang)["correct"])
            self.assertFalse(life_answer_check.evaluate("Αυτό είναι άλλο κείμενο.", scene["accepted"])["correct"])

    def test_saved_version_four_active_and_completed_work_stays_frozen(self):
        state = copy.deepcopy(board.DEFAULT)
        state.update(schema=2, lessons=[dict(index=1, correct=8, errors=4, runId="completed-old")],
                     active=dict(index=67, chapter=9, at=0, generatorVersion=4,
                                 runId="active-old", items=[dict(id="g2261021_224", chapter=7)]))
        active = copy.deepcopy(state["active"])
        completed = copy.deepcopy(state["lessons"])
        with patch.object(board.tracks, "_load", return_value=(state,17)):
            loaded, revision, dirty = board._load(None, "existing-user")
        self.assertEqual(revision, 17)
        self.assertFalse(dirty)
        self.assertEqual(loaded["active"], active)
        self.assertEqual(loaded["lessons"], completed)


if __name__ == "__main__":
    unittest.main()
