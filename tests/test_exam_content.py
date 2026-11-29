"""Regression checks for the independently authored twenty-paper exam catalog."""
import copy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exam_content as content


def full_answers(paper):
    return {
        item["id"]: item["answer"]
        for section in ("listening", "reading")
        for task in paper[section]
        for item in task.get("facts", task.get("questions", task.get("gaps", [])))
    }


class ExamContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.papers = content.papers()

    def test_twenty_distinct_complete_papers(self):
        self.assertEqual([p["id"] for p in self.papers],
                         ["a1-%02d" % n for n in range(1, 21)])
        self.assertEqual(len({p["title"] for p in self.papers}), 20)
        for section in ("dialogue", "profiles", "reading", "cloze"):
            texts = []
            for paper in self.papers:
                if section == "dialogue":
                    texts.append(" ".join(t["text"] for t in paper["listening"][0]["turns"]))
                elif section == "profiles":
                    texts.extend(t["text"] for t in paper["listening"][1]["turns"])
                elif section == "reading":
                    texts.extend(p["text"] for p in paper["reading"][0]["people"])
                else:
                    texts.append(paper["reading"][1]["text"])
            self.assertEqual(len(set(texts)), len(texts), section + " must not repeat passages")
        for paper in self.papers:
            self.assertEqual(content.validate_paper(paper), paper)
            self.assertEqual([w["id"] for w in paper["writing"]], ["writing1", "writing2"])
            self.assertNotEqual(paper["writing"][0]["prompt"], paper["writing"][1]["prompt"])
            for writing in paper["writing"]:
                self.assertEqual(writing["minWords"], 100)
                self.assertGreaterEqual(sum(r["critical"] for r in writing["requirements"]), 2)
            cloze = paper["reading"][1]
            self.assertEqual(len(cloze["options"]) - len(cloze["gaps"]), 3)
            self.assertIn("μόνο μία φορά", cloze["instruction"])

    def test_candidate_payload_has_no_answers_scripts_or_descriptive_scene_ids(self):
        forbidden = {"answer", "evidence", "expected", "scene", "persona", "openingFactIds", "statement"}
        def inspect(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden.intersection(value))
                for item in value.values():
                    inspect(item)
            elif isinstance(value, list):
                for item in value:
                    inspect(item)
        for full in self.papers:
            public = content.public_paper(full)
            inspect(public)
            for task in public["listening"]:
                self.assertNotIn("turns", task)
                for clue in task.get("questions", []):
                    self.assertNotIn("text", clue)
                    self.assertNotIn("audioId", clue)
            self.assertNotIn("goals", public["speaking"])
            self.assertEqual(public["listening"][2]["audioId"], full["id"] + "-pictures")
            self.assertEqual(public["speaking"]["conversationTurns"], 6)
            self.assertEqual(public["speaking"]["minQuestions"], 2)
            self.assertEqual(public["speaking"]["minRecallFacts"], 3)
            self.assertEqual(len(public["writing"]), 2)
            self.assertEqual(public["reading"][0]["people"], full["reading"][0]["people"])

    def test_public_and_full_views_are_independent_copies(self):
        original = content.get_paper("a1-01")
        public = content.public_paper(original)
        public["reading"][0]["people"][0]["text"] = "changed"
        public["writing"][0]["requirements"][0]["text"] = "changed"
        revealed = content.public_paper("a1-01", reveal=True)
        self.assertEqual(revealed, original)
        revealed["listening"][0]["facts"][0]["answer"] = "wrong"
        self.assertEqual(content.get_paper("a1-01"), original)

    def test_invalid_paper_ids_cannot_be_paths(self):
        for value in ("../a1-01", "a1-00", "a1-21", "/tmp/a1-01", "", None, 1):
            with self.subTest(value=value), self.assertRaises(KeyError):
                content.get_paper(value)

    def test_missing_second_essay_and_bad_content_fail_validation(self):
        paper = copy.deepcopy(self.papers[0])
        paper["writing"] = paper["writing"][:1]
        with self.assertRaises(ValueError):
            content.validate_paper(paper)
        paper = copy.deepcopy(self.papers[0])
        paper["listening"][0]["facts"][0]["evidence"] = "not a supplied quotation"
        with self.assertRaises(ValueError):
            content.validate_paper(paper)
        paper = copy.deepcopy(self.papers[0])
        paper["listening"][1]["speakers"][1]["voice"] = "eleni"
        with self.assertRaises(ValueError):
            content.validate_paper(paper)

    def test_full_score_empty_score_and_extra_keys(self):
        for paper in self.papers:
            answers = full_answers(paper)
            perfect = content.objective_score(paper, answers)
            self.assertEqual((perfect["listening"], perfect["reading"]), (100, 100))
            self.assertTrue(perfect["complete"])
            self.assertTrue(all(d["correct"] for d in perfect["details"]))
            self.assertEqual(len(perfect["details"]), 31)
            wrong = content.objective_score(paper, {})
            self.assertEqual((wrong["listening"], wrong["reading"]), (0, 0))
            self.assertFalse(wrong["complete"])
            answers.update({"score": 100000, "passed": True, "new-answer": "p1"})
            self.assertEqual(content.objective_score(paper, answers), perfect)

    def test_non_string_selections_and_non_mapping_answers_are_wrong(self):
        paper = self.papers[0]
        for value in (None, [], "all correct", 100):
            result = content.objective_score(paper, value)
            self.assertEqual(result["listening"], 0)
            self.assertEqual(result["reading"], 0)
            self.assertFalse(result["complete"])
        bad = {key: {"answer": answer} for key, answer in full_answers(paper).items()}
        result = content.objective_score(paper, bad)
        self.assertEqual(result["listening"], 0)
        self.assertEqual(result["reading"], 0)

    def test_flat_and_nested_answers_have_same_score(self):
        paper = self.papers[0]
        nested = {
            task["id"]: {
                item["id"]: item["answer"]
                for item in task.get("facts", task.get("questions", task.get("gaps", [])))
            }
            for section in ("listening", "reading")
            for task in paper[section]
        }
        self.assertEqual(content.objective_score(paper, nested),
                         content.objective_score(paper, full_answers(paper)))

    def test_exact_sixty_boundary_and_equal_task_weights(self):
        paper = self.papers[0]
        answers = {}
        for task, count in zip(paper["listening"], (3, 3, 4)):
            items = task.get("facts", task.get("questions", []))
            answers.update({x["id"]: x["answer"] for x in items[:count]})
        # 50% + 50% + 80%, equally weighted, is exactly 60%, not 10/17.
        result = content.objective_score(paper, answers)
        self.assertEqual(result["listening"], 60)
        self.assertTrue(result["listeningPassed"])
        self.assertFalse(result["readingPassed"])
        answers.pop(paper["listening"][2]["questions"][3]["id"])
        below = content.objective_score(paper, answers)
        self.assertLess(below["listening"], 60)
        self.assertFalse(below["listeningPassed"])

    def test_exact_evidence_is_retained_for_review(self):
        paper = self.papers[0]
        result = content.objective_score(paper, {})
        self.assertTrue(all(x["evidence"] and x["expected"] for x in result["details"]))
        self.assertTrue(all(x["answer"] is None for x in result["details"]))
        self.assertEqual({x["taskId"] for x in result["details"]},
                         {"listen_dialogue", "listen_profiles", "listen_pictures",
                          "reading_people", "reading_cloze"})

    def test_unicode_word_count_and_cloze_markers(self):
        self.assertEqual(content.word_count("Γεια σου, Άννα!"), 3)
        self.assertEqual(content.word_count("Γεια σου, Α\u0301ννα!"), 3)
        self.assertEqual(content.word_count("{{g1}} 123 — και γι’ αυτό"), 3)


    def test_reciprocal_personas_and_final_recall_are_complete(self):
        self.assertEqual(len({p["speaking"]["persona"]["name"] for p in self.papers}), 20)
        for paper in self.papers:
            self.assertEqual(paper["version"], 2)
            speaking = paper["speaking"]
            self.assertEqual(speaking["format"], "reciprocal_v2")
            self.assertEqual(speaking["turns"], 7)
            self.assertEqual(len(speaking["goals"]), 7)
            facts = speaking["persona"]["facts"]
            self.assertEqual({x["id"] for x in facts},
                             {"name", "origin", "residence", "job", "languages", "routine"})
            self.assertEqual(len({x["statement"] for x in facts}), 6)
            self.assertEqual(speaking["openingFactIds"], ["name"])
            name = next(x["statement"] for x in facts if x["id"] == "name")
            self.assertIn(name, speaking["opening"])
            self.assertIn("από τη συζήτησή μας", speaking["goals"][-1]["prompt"])
            self.assertIn("τρεις", speaking["goals"][-1]["prompt"])

    def test_private_persona_must_have_unique_grounded_facts(self):
        for mutation in ("duplicate", "missing_name_disclosure", "wrong_turns", "wrong_minimum"):
            paper = copy.deepcopy(self.papers[0])
            speaking = paper["speaking"]
            if mutation == "duplicate":
                speaking["persona"]["facts"][1]["id"] = "name"
            elif mutation == "missing_name_disclosure":
                speaking["opening"] = speaking["goals"][0]["prompt"] = "Γεια σου! Πώς σε λένε;"
            elif mutation == "wrong_turns":
                speaking["turns"] = 5
            else:
                speaking["minRecallFacts"] = 0
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                content.validate_paper(paper)

    def test_frozen_v1_paper_remains_valid_and_public_adapter_does_not_mutate_it(self):
        paper = copy.deepcopy(self.papers[0])
        paper["version"] = 1
        paper["listening"][2].pop("audioId")
        speaking = paper["speaking"]
        paper["speaking"] = {key: speaking[key] for key in ("id", "role", "opening")}
        paper["speaking"].update(turns=5, goals=copy.deepcopy(speaking["goals"][:5]))
        frozen = copy.deepcopy(paper)
        self.assertEqual(content.validate_paper(paper), paper)
        public = content.public_paper(paper)
        self.assertEqual(paper, frozen)
        self.assertEqual(public["speaking"]["turns"], 5)
        self.assertEqual(public["listening"][2]["audioId"], "a1-01-pictures")
        self.assertTrue(all("audioId" not in q for q in public["listening"][2]["questions"]))
        self.assertEqual(content.objective_score(paper, full_answers(paper))["listening"], 100)


if __name__ == "__main__":
    unittest.main()
