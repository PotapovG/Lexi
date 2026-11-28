#!/usr/bin/env python3
"""Offline source/scope/answer-key checks; no provider or production fixtures."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ai_teaching
import catalog_v2


def app_for(cards):
    mapping = {c["id"]: c for c in cards}
    return SimpleNamespace(BY_ID=mapping, book_or_audio_card=mapping.get)


def word(cid, greek, meaning, chapter=7, **extra):
    return dict(id=cid, gr=greek, ru=meaning, en=meaning,
                kind="word", chapter=chapter, topic="test", **extra)


def fact(card, eid="e0", correct=False, selected="", direction="ru-gr", lang="ru", **extra):
    return dict(evidenceId=eid, cardId=card["id"], kind=card["kind"],
                type="choice", direction=direction, promptLang=lang,
                prompt=card.get(lang, ""), answer=card["gr"] if direction == "ru-gr" else card.get(lang, ""),
                selected=selected, correct=correct, skipped=False, unverified=False,
                **extra)


class TeachingSupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = catalog_v2.BY_ID
        cls.app = SimpleNamespace(BY_ID=cls.cards, book_or_audio_card=cls.cards.get)

    def time_facts(self, lang="ru"):
        return [fact(self.cards["x06w018"], "e0", selected="συχνά", lang=lang),
                fact(self.cards["x06w016"], "e1", selected="συχνά", lang=lang)]

    def build(self, evidence, app=None, lang="ru", chapter=7):
        return ai_teaching.build(app or self.app, {"sourceVersion": "public-synthetic"},
                                 evidence, lang, chapter)

    def test_actual_time_errors_have_context_examples_and_known_contextual_answers(self):
        result = self.build(self.time_facts())
        self.assertEqual(set(result), {"references", "examples", "checks", "constraints"})
        refs = {r["greek"]: r for r in result["references"]}
        for greek in ("ποτέ", "χτες", "συχνά"):
            self.assertIn(greek, refs)
        self.assertIn("negative", refs["ποτέ"]["notes"])
        self.assertIn("πότε", refs["ποτέ"]["notes"])
        self.assertIn("χθες", refs["χτες"]["notes"])
        examples = {e["greek"]: e["translation"] for e in result["examples"]
                    if e["sourceId"] == "authored-summary-time-1"}
        self.assertEqual(examples, {
            "Δουλεύω συχνά το Σάββατο.": "Я часто работаю по субботам.",
            "Δεν δουλεύω ποτέ το Σάββατο.": "Я никогда не работаю по субботам.",
            "χτες το πρωί": "вчера утром",
        })
        contextual = result["checks"][:2]
        self.assertEqual({c["choices"][c["answerIndex"]] for c in contextual}, {"ποτέ", "χτες"})
        for check in contextual:
            self.assertEqual(set(check["choices"]), {"ποτέ", "συχνά", "χτες"})
            self.assertNotIn("χθες", check["choices"])
            self.assertTrue(set(check["evidenceIds"]) <= {"e0", "e1"})

    def test_all_six_locales_have_authored_examples_checks_and_valid_keys(self):
        snapshots = {}
        for lang in ai_teaching.LANGUAGES:
            result = self.build(self.time_facts(lang), lang=lang)
            examples = [e for e in result["examples"] if e["sourceId"] == "authored-summary-time-1"]
            self.assertEqual(len(examples), 3, lang)
            self.assertEqual(len({e["translation"] for e in examples}), 3, lang)
            self.assertTrue(result["checks"], lang)
            for check in result["checks"]:
                self.assertTrue(2 <= len(check["choices"]) <= 4)
                self.assertEqual(len(check["choices"]), len(set(check["choices"])))
                self.assertTrue(0 <= check["answerIndex"] < len(check["choices"]))
                self.assertTrue(check["explanation"])
            snapshots[lang] = (examples[0]["translation"], result["checks"][0]["question"])
        self.assertEqual(len(set(snapshots.values())), 6)

    def test_tonos_is_preserved_in_selected_distractor_lookup(self):
        when = word("when", "πότε", "когда")
        never = word("never", "ποτέ", "никогда")
        source = app_for([when, never])
        result = self.build([fact(when, selected="ποτέ")], source)
        refs = {r["sourceId"]: r["greek"] for r in result["references"]}
        self.assertEqual(refs, {"when": "πότε", "never": "ποτέ"})
        # A distractor alone must not open the special three-word mini-lesson.
        self.assertFalse(any(e["sourceId"] == "authored-summary-time-1" for e in result["examples"]))

    def test_no_time_family_from_an_unrelated_anchor_with_often_distractor(self):
        evidence = [fact(self.cards["w001"], selected="συχνά")]
        result = self.build(evidence)
        self.assertFalse(any(e["sourceId"] == "authored-summary-time-1" for e in result["examples"]))
        self.assertFalse(any("ни разу" in c["question"] or "перед сегодняшним" in c["question"]
                             for c in result["checks"]))

    def test_chapter_scope_blocks_future_sources_and_early_time_family(self):
        early = word("early", "νερό", "вода", chapter=2)
        future = dict(id="future", gr="Θα πάω.", ru="Я пойду.", en="I will go.",
                      kind="phrase", chapter=2)
        source = app_for([early, future, self.cards["x06w019"]])
        result = self.build([fact(early, selected="Θα πάω.")], source, chapter=2)
        self.assertNotIn("future", {r["sourceId"] for r in result["references"]})
        self.assertFalse(result["examples"])
        self.assertFalse(self.build(self.time_facts(), chapter=6)["references"])

    def test_yesterday_morning_requires_taught_morning_vocabulary(self):
        ids = ["x06w016", "x06w018", "x06w019", "x06w006", "x06w023", "x06p003"]
        source = app_for([self.cards[cid] for cid in ids])
        result = self.build(self.time_facts(), source)
        greek = [e["greek"] for e in result["examples"]]
        self.assertNotIn("χτες το πρωί", greek)
        self.assertIn("Δεν δουλεύω ποτέ το Σάββατο.", greek)

    def test_unknown_locale_is_not_mislabelled_as_a_translation(self):
        card = dict(id="english-only", kind="phrase", chapter=2,
                    gr="Μένω εδώ.", en="I live here.")
        result = self.build([fact(card)], app_for([card]), lang="ar", chapter=2)
        self.assertEqual(result["references"][0]["meaningLanguage"], "en")
        self.assertEqual(result["examples"], [])
        self.assertEqual(result["checks"], [])

    def test_cloze_translation_needs_correct_language_or_known_full_translation(self):
        card = dict(id="grammar", kind="grammar", chapter=3, prompt="Εγώ ___ εδώ.",
                    correct="μένω", acceptedForms=["μένω"])
        evidence = fact(dict(card, gr="μένω"), clozeGreek="Εγώ μένω εδώ.",
                        clozeTranslation="I live here.", clozeTranslationLang="en")
        result = self.build([evidence], app_for([card]), chapter=3)
        self.assertEqual(result["examples"], [])
        # The current source owns this exact complete translation.
        card["fullTranslations"] = {"ru": "Я живу здесь.", "en": "I live here."}
        result = self.build([evidence], app_for([card]), chapter=3)
        self.assertEqual(result["examples"][0]["translation"], "Я живу здесь.")
        self.assertEqual(result["examples"][0]["greek"], "Εγώ μένω εδώ.")
        # Never use a model/client-supplied sentence instead of the filled source.
        evidence["clozeGreek"] = "Εγώ θα πάω εκεί."
        self.assertFalse(self.build([evidence], app_for([card]), chapter=3)["examples"])

    def test_filled_grammar_example_is_checked_against_actual_sentence_scope(self):
        card = dict(id="premature", kind="grammar", chapter=2, prompt="Χθες ___.",
                    correct="πήγα", fullTranslations={"ru": "Вчера я пошёл."})
        evidence = fact(dict(card, gr="πήγα"), clozeGreek="Χθες πήγα.")
        result = self.build([evidence], app_for([card]), chapter=2)
        self.assertEqual(result["examples"], [])
        self.assertEqual(result["references"], [])

    def test_reversed_word_check_excludes_accepted_synonyms_and_variants(self):
        cards = [word("two", "δύο", "два"), word("two-variant", "δυο", "два"),
                 word("three", "τρία", "три"), word("four", "τέσσερα", "четыре")]
        evidence = fact(cards[0], selected="три", direction="gr-ru")
        result = self.build([evidence], app_for(cards))
        check = result["checks"][0]
        self.assertIn("греческое слово", check["question"])
        self.assertEqual(check["choices"][check["answerIndex"]], "δύο")
        self.assertNotIn("δυο", check["choices"])
        self.assertTrue(set(check["choices"]) <= {"δύο", "τρία", "τέσσερα"})
        evidence = fact(cards[0], selected="τρία", direction="ru-gr")
        check = self.build([evidence], app_for(cards))["checks"][0]
        self.assertIn("означает «δύο»", check["question"])
        self.assertEqual(check["choices"][check["answerIndex"]], "два")

    def test_stale_known_answer_never_creates_a_new_generic_answer_key(self):
        cards = [word("water", "νερό", "вода"), word("milk", "γάλα", "молоко")]
        evidence = fact(cards[0], direction="ru-gr", selected="γάλα")
        evidence["answer"] = "outdated source answer"
        self.assertEqual(self.build([evidence], app_for(cards))["checks"], [])

    def test_skipped_unverified_and_non_boolean_grades_are_not_anchors(self):
        source = self.time_facts()
        source[0]["skipped"] = True
        source[1]["unverified"] = True
        source.append(dict(self.time_facts()[0], evidenceId="e2", correct="false"))
        result = self.build(source)
        self.assertEqual(result["references"], [])
        self.assertEqual(result["examples"], [])
        self.assertEqual(result["checks"], [])

    def test_error_priority_limits_unicode_budget_and_deterministic_purity(self):
        cards = [word("bounded-%02d" % i, "α" * 150 + chr(945+i), "义" * 180 + str(i),
                      zh="义" * 180 + str(i)) for i in range(18)]
        evidence = [fact(cards[i], "e%d" % i, correct=True, lang="zh") for i in range(12)]
        evidence += [fact(cards[i], "e%d" % i, selected=cards[(i+1) % 18]["gr"], lang="zh")
                     for i in range(12, 18)]
        source = app_for(cards)
        before_cards, before_evidence = copy.deepcopy(cards), copy.deepcopy(evidence)
        result = self.build(evidence, source, lang="zh")
        self.assertEqual(result, self.build(evidence, source, lang="zh"))
        self.assertEqual(cards, before_cards)
        self.assertEqual(evidence, before_evidence)
        self.assertLessEqual(len(result["references"]), 18)
        self.assertLessEqual(len(result["examples"]), 8)
        self.assertLessEqual(len(result["checks"]), 8)
        self.assertLessEqual(len(json.dumps(result, ensure_ascii=False).encode()), 18000)
        ids = set(eid for key in ("references", "examples", "checks")
                  for item in result[key] for eid in item["evidenceIds"])
        self.assertTrue(ids <= {"e12", "e13", "e14", "e15", "e16", "e17"})
        self.assertIn("e12", ids)

    def test_invalid_locale_and_scope_fail_without_catalogue_access(self):
        app = SimpleNamespace()
        for lang, chapter in [("fr", 7), ("ru", 0), ("ru", 21), ("ru", True)]:
            with self.assertRaises(ValueError):
                self.build([], app, lang, chapter)


if __name__ == "__main__":
    unittest.main()
