"""Validate AI grounding and curriculum gates with the real existing catalog."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
import ai_curriculum as curriculum

class CurriculumTests(unittest.TestCase):
    def setUp(self):
        self.card=next(c for c in server.ALL if c["kind"]=="word" and c["chapter"]==1)
        self.snapshot={"runId":"synthetic-run","chapter":1,"sourceVersion":"source-fixture",
                       "rubricVersion":"rubric-fixture","evidenceComplete":True,
                       "evidence":[{"ordinal":0,"cardId":self.card["id"],"printedChapter":1,
                                    "skill":"word","question":{"prompt":self.card["gr"]},
                                    "selected":"synthetic wrong answer",
                                    "result":{"answer":self.card["en"],"correct":False},
                                    "assisted":None,"hintUsageKnown":False}]}
        self.context=curriculum.build(server,self.snapshot,"en")
    def value(self):
        return {"observation":{"text":"You practised a word.","evidenceIds":["e0"],"example":self.card["gr"]},
                "improvements":[{"text":"Review the shown meaning.","evidenceIds":["e0"],"example":self.card["en"]}],
                "nextStep":"Open existing review.","targetCardId":self.card["id"]}
    def test_examples_and_target_must_be_real_evidence(self):
        self.assertEqual(curriculum.legacy_validate_summary(self.value(),self.context)["targetCardId"],self.card["id"])
        cases=[("missing evidence",lambda v:v["observation"].update(evidenceIds=["invented"])),
               ("invented example",lambda v:v["observation"].update(example="not present in any answer")),
               ("unknown target",lambda v:v.update(targetCardId="new-ai-card")),
               ("third improvement",lambda v:v.update(improvements=v["improvements"]*3)),
               ("long advice",lambda v:v.update(nextStep="x"*401))]
        for name,mutate in cases:
            with self.subTest(name=name):
                value=self.value();mutate(value)
                with self.assertRaises(ValueError):curriculum.legacy_validate_summary(value,self.context)
    def test_correct_skipped_unverified_are_not_negative_evidence(self):
        for flag in ("correct","skipped","unverified"):
            context=copy.deepcopy(self.context);context["evidence"][0][flag]=True
            with self.subTest(flag=flag):
                with self.assertRaisesRegex(ValueError,"unsupported_correction"):
                    curriculum.legacy_validate_summary(self.value(),context)
    def test_changed_answers_change_context_and_unknown_hints_stay_unknown(self):
        second=copy.deepcopy(self.snapshot);second["evidence"][0]["selected"]="another answer"
        different=curriculum.build(server,second,"en")
        self.assertNotEqual(self.context["hash"],different["hash"])
        self.assertIsNone(self.context["evidence"][0]["assisted"])
        self.assertFalse(self.context["evidence"][0]["hintUsageKnown"])
        second["evidenceComplete"]=False
        self.assertFalse(curriculum.build(server,second,"en")["evidenceComplete"])
    def test_arbitrary_chapter_scope_applies_to_speech_and_teaching_sources(self):
        snapshot=copy.deepcopy(self.snapshot)
        snapshot.update(chapter=7,summary={"selectedChapters":[1,3,6]})
        context=curriculum.build(server,snapshot,"en")
        self.assertTrue(all(m["chapter"] in (1,3,6) for m in context["readings"]))
        self.assertTrue(all(t["chapter"] in (1,3,6) for t in context["eligibleTargets"]))
        sources={m["sourceId"] for m in context["readings"]}
        self.assertTrue(all(q["sourceId"] in sources for q in context["questions"]))
        for ref in context["teachingSupport"]["references"]:
            if ref.get("chapter") is not None:self.assertIn(ref["chapter"],(1,3,6))
    def test_real_pilot_materials_never_exceed_chapter_or_grammar_gate(self):
        for chapter in (1,2,3,4,5,7,20):
            snapshot=dict(self.snapshot,chapter=chapter)
            context=curriculum.build(server,snapshot,"ru")
            for material in context["readings"]:
                card=server.book_or_audio_card(material["sourceId"])
                self.assertLessEqual(card["chapter"],chapter)
                self.assertLessEqual(server._grammar_guard.milestone(card),chapter)
                self.assertNotIn("[[",material["text"])
                self.assertTrue(material["sourceVersion"])
                if chapter==5:self.assertLessEqual(card["chapter"],4)
            self.assertFalse(context["claims"]["pronunciationValidated"])
            self.assertFalse(context["claims"]["textbookVocabularyFullyVerified"])
    def test_questions_are_self_contained_and_distinct_in_early_scope(self):
        context = curriculum.build(server, dict(self.snapshot, chapter=2), "ru")
        self.assertEqual({q["id"]: q["text"] for q in context["questions"]}, {
            "dlg001:0": "Πώς σε λένε;",
            "dlg001:2": "Από πού είσαι;",
            "dlg002:0": "Πώς είσαι;",
            "dlg003:0": "Πού μένεις;",
        })
        # Four distinct early intents support a four-turn conversation; a
        # duplicate wellbeing question must not manufacture a fifth turn.
        self.assertEqual(len(context["questions"]), 4)
        context = curriculum.build(server, dict(self.snapshot, chapter=3), "ru")
        questions = {q["id"]: q["text"] for q in context["questions"]}
        self.assertEqual(questions["dlg004:2"], "Από πού είναι ο φίλος σου;")
        self.assertEqual(questions["dlg006:2"], "Τι δουλειά κάνει ο πατέρας σου;")
        self.assertGreaterEqual(len(questions), 5)
        for text in questions.values():
            self.assertNotIn("Άννα", text)
            self.assertNotIn("Εσύ", text)
            self.assertNotIn("αυτός", text)
            self.assertEqual(text.count(";"), 1)
            self.assertFalse(set(curriculum.words(text)) -
                             set(context["allowedGreekVocabulary"]))

    def test_question_policy_preserves_sources_readings_and_two_word_prompts(self):
        before = {cid: copy.deepcopy(server.book_or_audio_card(cid))
                  for cid in curriculum.PILOT_IDS}
        context = curriculum.build(server, dict(self.snapshot, chapter=20), "ru")
        questions = {q["id"]: q["text"] for q in context["questions"]}
        self.assertEqual(questions["dlg003:0"], "Πού μένεις;")
        self.assertEqual(questions["dlg005:0"], "Έχεις αδέλφια;")
        self.assertEqual(context["version"], "lexi-ai-scope-3")
        self.assertEqual(context["questionPolicyVersion"], "lexi-ai-questions-2")
        for reading in context["readings"]:
            source = before[reading["sourceId"]]
            lines = curriculum._filled(source).splitlines()
            expected = " ".join(line.split(": ", 1)[-1].strip() for line in lines)
            self.assertEqual(reading["text"], expected)
        for cid, source in before.items():
            self.assertEqual(server.book_or_audio_card(cid), source)

    def test_model_cannot_supply_future_question_or_sixth_turn(self):
        context=curriculum.build(server,dict(self.snapshot,chapter=7),"en")
        remaining={q["id"]:q for q in context["questions"]}
        self.assertGreaterEqual(len(remaining),5)
        valid={"understood":True,"reply":"Ευχαριστώ.","correction":"","explanation":"",
               "nextQuestionId":next(iter(remaining)),"finalNote":""}
        with self.assertRaisesRegex(ValueError,"invalid_next_question"):
            curriculum.validate_dialogue(dict(valid,nextQuestionId="outside-scope"),context,remaining)
        with self.assertRaisesRegex(ValueError,"extra_turn"):
            curriculum.validate_dialogue(valid,context,remaining,True)
        answer=curriculum.validate_dialogue(dict(valid,nextQuestionId="",reply="Πώς σε λένε;"),context,remaining,True)
        self.assertNotIn(";",answer["reply"])
    def test_unsupported_model_greek_is_removed_without_penalizing_learner(self):
        context=self.context
        value={"understood":True,"reply":"Θα εξερευνήσουμε το σύμπαν.",
               "correction":"Θα πάω αύριο.","explanation":"Unsupported future tense.",
               "nextQuestionId":"","finalNote":""}
        result=curriculum.validate_dialogue(value,context,{},True)
        self.assertTrue(result["understood"])
        self.assertEqual(result["correction"],"")
        self.assertEqual(result["explanation"],"")
        self.assertEqual(result["reply"],curriculum.SAFE_REPLIES[0])
    def test_locale_validation_and_schema_enums(self):
        for lang in ("ru","en","zh","ar","es","pt"):
            context=curriculum.build(server,self.snapshot,lang)
            self.assertEqual(context["interfaceLanguage"],lang)
        with self.assertRaises(ValueError):curriculum.build(server,self.snapshot,"de")
        schema=curriculum.legacy_summary_schema(self.context)
        self.assertEqual(schema["properties"]["observation"]["properties"]["evidenceIds"]["items"]["enum"],["e0"])
        self.assertIn(self.card["id"],schema["properties"]["targetCardId"]["enum"])



class SummaryTeachingTests(unittest.TestCase):
    def setUp(self):
        base = CurriculumTests()
        base.setUp()
        self.card, self.snapshot, self.context = base.card, base.snapshot, base.context
        self.context["teachingSupport"] = {
            "references": [],
            "examples": [{"id": "ex0", "sourceId": self.card["id"],
                          "evidenceIds": ["e0"], "greek": self.card["gr"],
                          "translation": self.card["en"]}],
            "checks": [{"id": "check0", "question": "Which meaning fits?",
                        "choices": [self.card["en"], "A different meaning"],
                        "answerIndex": 0, "explanation": "Compare the two meanings.",
                        "evidenceIds": ["e0"]}],
            "constraints": {},
        }

    def value(self):
        return {
            "takeaway": {"text": "The selected meaning differs in this item.",
                         "evidenceIds": ["e0"]},
            "focus": {"mode": "repair", "title": "Distinguish the meanings",
                      "explanation": "The supplied word has a different meaning from the selected option.",
                      "evidenceIds": ["e0"], "exampleIds": ["ex0"]},
            "quickCheckId": "check0", "targetCardId": self.card["id"],
        }

    def test_materializes_source_examples_and_answer_key_without_mutation(self):
        before = copy.deepcopy(self.context)
        result = curriculum.validate_summary(self.value(), self.context)
        self.assertEqual(set(result), {"takeaway", "focus", "quickCheck", "targetCardId"})
        self.assertEqual(result["focus"]["examples"],
                         [{"greek": self.card["gr"], "translation": self.card["en"]}])
        self.assertEqual(result["quickCheck"]["answerIndex"], 0)
        self.assertEqual(result["quickCheck"]["choices"][0], self.card["en"])
        self.assertNotIn("exampleIds", result["focus"])
        self.assertNotIn("quickCheckId", result)
        self.assertEqual(self.context, before)

    def test_untrusted_response_cannot_supply_example_or_answer_key(self):
        cases = [
            ("invented example", lambda v: v["focus"].update(exampleIds=["invented"]),
             "unsupported_example"),
            ("invented check", lambda v: v.update(quickCheckId="invented"),
             "unsupported_check"),
            ("authored answer key", lambda v: v.update(quickCheck={"answerIndex": 1}),
             "invalid_summary"),
            ("no teaching example", lambda v: v["focus"].update(exampleIds=[]),
             "missing_teaching_example"),
            ("no check", lambda v: v.update(quickCheckId=""),
             "missing_comprehension_check"),
            ("unknown evidence", lambda v: v["focus"].update(evidenceIds=["invented"]),
             "unsupported_evidence"),
            ("duplicate evidence", lambda v: v["takeaway"].update(evidenceIds=["e0", "e0"]),
             "unsupported_evidence"),
            ("foreign Greek", lambda v: v["focus"].update(explanation="Θα εξερευνήσουμε το σύμπαν."),
             "unsupported_greek"),
            ("URL", lambda v: v["focus"].update(explanation="Read https://example.com"),
             "invalid_summary"),
        ]
        for name, mutate, error in cases:
            with self.subTest(name=name):
                value = self.value()
                mutate(value)
                with self.assertRaisesRegex(ValueError, error):
                    curriculum.validate_summary(value, self.context)

    def test_valid_but_unrelated_candidates_and_targets_are_rejected(self):
        self.context["evidence"].append(dict(self.context["evidence"][0],
                                           evidenceId="e1", cardId="other-card"))
        self.context["eligibleTargets"].append(
            {"cardId": "other-card", "evidenceId": "e1", "chapter": 1})
        support = self.context["teachingSupport"]
        support["examples"].append(dict(support["examples"][0], id="ex1", evidenceIds=["e1"]))
        support["checks"].append(dict(support["checks"][0], id="check1", evidenceIds=["e1"]))
        for mutate, code in (
                (lambda v: v["focus"].update(exampleIds=["ex1"]), "unsupported_example"),
                (lambda v: v.update(quickCheckId="check1"), "unsupported_check"),
                (lambda v: v.update(targetCardId="other-card"), "invalid_target")):
            value = self.value()
            mutate(value)
            with self.assertRaisesRegex(ValueError, code):
                curriculum.validate_summary(value, self.context)

    def test_verified_state_controls_repair_reinforce_and_limited_modes(self):
        for flag in ("correct", "skipped", "unverified"):
            context = copy.deepcopy(self.context)
            context["evidence"][0][flag] = True
            with self.subTest(flag=flag):
                with self.assertRaisesRegex(ValueError, "unsupported_correction"):
                    curriculum.validate_summary(self.value(), context)
        correct = copy.deepcopy(self.context)
        correct["evidence"][0]["correct"] = True
        value = self.value()
        value["focus"]["mode"] = "reinforce"
        curriculum.validate_summary(value, correct)
        with self.assertRaisesRegex(ValueError, "unsupported_reinforcement"):
            curriculum.validate_summary(value, self.context)
        value["focus"]["mode"] = "limited"
        with self.assertRaisesRegex(ValueError, "unsupported_limitation"):
            curriculum.validate_summary(value, correct)
        limited = copy.deepcopy(self.context)
        limited["evidence"][0]["unverified"] = True
        limited["teachingSupport"]["examples"] = []
        limited["teachingSupport"]["checks"] = []
        value["focus"]["exampleIds"] = []
        value["quickCheckId"] = ""
        curriculum.validate_summary(value, limited)

    def test_empty_material_pool_is_honest_and_still_has_bounded_schema(self):
        self.context["teachingSupport"]["examples"] = []
        self.context["teachingSupport"]["checks"] = []
        value = self.value()
        value["focus"]["exampleIds"] = []
        value["quickCheckId"] = ""
        result = curriculum.validate_summary(value, self.context)
        self.assertEqual(result["focus"]["examples"], [])
        self.assertIsNone(result["quickCheck"])
        schema = curriculum.summary_schema(self.context)
        self.assertEqual(schema["properties"]["quickCheckId"]["enum"], [""])
        self.assertEqual(schema["properties"]["takeaway"]["properties"]
                         ["evidenceIds"]["items"]["enum"], ["e0"])

    def test_feedback_and_question_provenance_reaches_tutor(self):
        snapshot = copy.deepcopy(self.snapshot)
        item = snapshot["evidence"][0]
        item["question"].update(kind="word", type="choice", direction="gr-ru", promptLang="gr")
        item["result"].update(acceptedAnswers=["first accepted", "second accepted"],
                              alternatives=["another"], grammarTip="Authoritative form rule.",
                              clozeGreek="Το βιβλίο.", clozeTranslation="The book.",
                              clozeTranslationLang="en", answerErrorType="meaning",
                              orthographyNote="Preserve accepted spelling.")
        fact = curriculum.build(server, snapshot, "en")["evidence"][0]
        self.assertEqual(fact["acceptedAnswers"], ["first accepted", "second accepted"])
        self.assertEqual(fact["type"], "choice")
        self.assertEqual(fact["direction"], "gr-ru")
        self.assertEqual(fact["clozeTranslationLang"], "en")
        self.assertEqual(fact["grammarTip"], "Authoritative form rule.")
        self.assertIsNone(fact["assisted"])
        self.assertFalse(fact["hintUsageKnown"])

    def test_tonos_is_semantic_in_tutor_quotes(self):
        self.assertNotEqual(curriculum._greek_tokens("πότε"), curriculum._greek_tokens("ποτέ"))
        self.assertEqual(curriculum._greek_tokens("ΠΟΤΈ"), curriculum._greek_tokens("ποτέ"))
        with self.assertRaisesRegex(ValueError, "unsupported_greek"):
            curriculum._summary_prose("πότε", 20, curriculum._greek_tokens("ποτέ"))

if __name__=="__main__":
    unittest.main(verbosity=2)
