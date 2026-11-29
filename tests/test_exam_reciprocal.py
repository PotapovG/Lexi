"""Reciprocal exam dialogue integration and semantic safeguards; synthetic/offline."""
import copy
import json
import itertools
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_exam_service as legacytests
from test_exam_service import (Provider, fixture_paper, audio_bytes, rid)
import exam_ai
import exam_content
import exam_service


def reciprocal_paper():
    paper = fixture_paper()
    facts = [
        {"id":"name","topic":"όνομα","statement":"Με λένε Άννα."},
        {"id":"origin","topic":"καταγωγή","statement":"Είμαι από την Ισπανία."},
        {"id":"residence","topic":"πόλη","statement":"Μένω στη Λευκωσία."},
        {"id":"job","topic":"δουλειά","statement":"Είμαι δασκάλα."},
        {"id":"languages","topic":"γλώσσες","statement":"Μιλάω ισπανικά και αγγλικά."},
        {"id":"routine","topic":"μάθημα","statement":"Έχω μάθημα κάθε Τρίτη στις έξι."},
    ]
    prompts = ["Πώς σε λένε και από πού είσαι;", "Πού μένεις;", "Τι δουλειά κάνεις;",
               "Ποιες γλώσσες μιλάς;", "Τι κάνεις το πρωί;", "Τι κάνεις στο διάλειμμα;",
               "Πες τρεις πληροφορίες για μένα που έμαθες στη συζήτησή μας."]
    paper["version"] = 2
    paper["speaking"] = {"id":"speaking","format":"reciprocal_v2","turns":7,"conversationTurns":6,
        "minQuestions":2,"minRecallFacts":3,"role":"Μιλάς με μια νέα φίλη στο μάθημα.",
        "opening":"Με λένε Άννα. " + prompts[0], "openingFactIds":["name"],
        "persona":{"name":"Άννα","facts":facts},
        "goals":[{"id":"s"+str(i+1),"prompt":p,"expected":"Σχετική απάντηση και ερώτηση."} for i,p in enumerate(prompts)]}
    return paper


GOOD_ANSWERS = [
    "Με λένε Πέτρο και είμαι από την Ελλάδα. Από πού είσαι;",
    "Μένω στην Αθήνα. Πού μένεις;",
    "Είμαι δάσκαλος. Τι δουλειά κάνεις;",
    "Μιλάω ελληνικά. Ποιες γλώσσες μιλάς;",
    "Το πρωί δουλεύω. Πότε έχεις μάθημα;",
    "Στο διάλειμμα πίνω καφέ.",
    "Σε λένε Άννα. Είσαι από την Ισπανία. Μένεις στη Λευκωσία."
]
QUESTION_QUOTES = ["Από πού είσαι;", "Πού μένεις;", "Τι δουλειά κάνεις;",
                   "Ποιες γλώσσες μιλάς;", "Πότε έχεις μάθημα;"]
QUESTION_FACTS = ["origin", "residence", "job", "languages", "routine"]


def reciprocal_assessment(context):
    return {"criteria":dict(exam_ai.RECIPROCAL_WEIGHTS),
        "turns":[{"ordinal":i+1,"fulfilled":True,"evidence":t["transcript"],"comment":"Σχετική απάντηση."}
                 for i,t in enumerate(context["history"][:6])],
        "questions":[{"ordinal":i+1,"factId":QUESTION_FACTS[i],"relevant":True,
                      "evidence":QUESTION_QUOTES[i],"comment":"Σχετική ερώτηση."} for i in range(5)],
        "recall":[{"factId":f["id"],"accurate":i<3,
                  "evidence":["Σε λένε Άννα.","Είσαι από την Ισπανία.","Μένεις στη Λευκωσία."][i] if i<3 else "",
                  "comment":"Ακριβές στοιχείο." if i<3 else "Δεν αναφέρεται."}
                  for i,f in enumerate(context["persona"]["facts"])],
        "corrections":[],"summary":"Η συζήτηση και η ανάκληση είναι σαφείς.","nextSteps":["Συνέχισε την εξάσκηση."]}


class ReciprocalProvider(Provider):
    def transcribe(self, audio, mime, extension):
        answer = GOOD_ANSWERS[self.audio_calls]
        self.audio_calls += 1
        if self.on_audio:
            self.on_audio()
        return {"transcript":answer,"origin":"asr","edited":False}, {"type":"duration","seconds":.5}

    def text(self, instructions, context, schema, **kwargs):
        if "acknowledgement" not in schema["properties"] and "recall" not in schema["properties"]:
            return super().text(instructions, context, schema, **kwargs)
        self.text_calls += 1
        self.requests.append(copy.deepcopy(context))
        if self.on_text:
            self.on_text()
        if self.error:
            raise self.error
        if "acknowledgement" in schema["properties"]:
            i = len(context["history"])
            value = {"acknowledgement":"Μάλιστα.",
                "factAnswers":[{"factId":QUESTION_FACTS[i],"questionEvidence":QUESTION_QUOTES[i]}] if i<5 else [],
                "advanceGoal":True,
                "nextPrompt":"" if context["lastConversationTurn"] else context["nextGoal"]["prompt"]}
            if "introEvidence" in schema["properties"]:
                value["introEvidence"] = {"name":"Με λένε Πέτρο","origin":"είμαι από την Ελλάδα"}
        else:
            value = reciprocal_assessment(context)
        return value, {"input_tokens":10,"output_tokens":10}


class ReciprocalServiceTests(unittest.TestCase):
    connect = legacytests.ServiceTests.connect
    start = legacytests.ServiceTests.start
    action = legacytests.ServiceTests.action
    refresh = legacytests.ServiceTests.refresh
    save = legacytests.ServiceTests.save
    assert_error = legacytests.ServiceTests.assert_error
    tearDown = legacytests.ServiceTests.tearDown

    def setUp(self):
        legacytests.ServiceTests.setUp(self)
        self.paper = reciprocal_paper()
        self.provider = ReciprocalProvider()
        self.service.provider = self.provider
        self.run = self.start()

    def test_seven_recordings_auto_progress_and_private_recall_assessment(self):
        self.save()
        for index in range(7):
            self.run = self.service.upload("owner", self.run["id"], self.run["revision"], rid(), audio_bytes(), "audio/wav")
            self.assertTrue(self.service.process_one())
            self.refresh()
            if index < 6:
                self.assertTrue(self.run["speaking"]["busy"])
                self.assertTrue(self.service.process_one())
                self.refresh()
            self.assertEqual(self.run["speaking"]["turn"], index + 1)
            self.assertNotIn("transcript", json.dumps(self.run["speaking"]))
            self.assertNotIn("preview", self.run["speaking"])
            self.assertFalse(self.run["speaking"]["needsContinuation"])
            if index == 5:
                self.assertEqual(self.run["speaking"]["phase"], "recall")
                self.assertEqual(self.run["speaking"]["prompt"], self.paper["speaking"]["goals"][6]["prompt"])
        self.assertEqual(self.run["speaking"]["phase"], "complete")
        self.assertEqual(self.provider.audio_calls, 7)
        self.assertEqual(self.provider.text_calls, 6)
        self.action("submit")
        for _ in range(3):
            self.service.process_one()
        self.refresh()
        spoken = self.run["result"]["speaking"]
        self.assertEqual(spoken["score"], 100)
        self.assertEqual(spoken["meaningfulQuestions"], 5)
        self.assertEqual(spoken["recalledFacts"], 3)
        self.assertTrue(self.run["result"]["passed"])
        self.assertNotIn("evidence", json.dumps(spoken))
        self.assertNotIn("transcript", json.dumps(self.run["speaking"]))
        self.assertEqual(self.run["result"]["assessmentBasis"], "private_asr")
        self.assertEqual(self.run["result"]["rubricVersion"], exam_ai.RECIPROCAL_VERSION)

    def test_oversized_asr_does_not_advance_and_shorter_rerecord_succeeds(self):
        prompt = self.run["speaking"]["prompt"]
        oversized = "α" * 1001
        recognized = {"transcript":oversized,"origin":"asr","edited":False}
        with patch.object(self.provider, "transcribe", return_value=(recognized, {"type":"duration","seconds":.5})):
            self.run = self.service.upload("owner", self.run["id"], self.run["revision"], rid(), audio_bytes(), "audio/wav")
            self.assertTrue(self.service.process_one())
        self.refresh()
        failed = next(j for j in self.run["jobs"] if j["status"] == "failed")
        self.assertEqual((failed["kind"],failed["error"],failed["retryable"]),("asr","answer_too_long",False))
        self.assertEqual(self.run["speaking"]["turn"],0)
        self.assertEqual(self.run["speaking"]["prompt"],prompt)
        self.assertFalse(self.run["speaking"]["busy"])
        self.assertFalse(self.run["speaking"]["needsContinuation"])
        with self.service.db() as db:
            job = db.execute("SELECT result,actual FROM exam_jobs WHERE id=?",(failed["id"],)).fetchone()
            self.assertIsNone(job["result"])
            self.assertEqual(job["actual"],38)
        self.assertFalse(list(self.service.spool.glob("*.audio")))
        self.run = self.service.upload("owner", self.run["id"], self.run["revision"], rid(), audio_bytes(), "audio/wav")
        self.assertTrue(self.service.process_one())
        self.assertTrue(self.service.process_one())
        self.refresh()
        self.assertEqual(self.run["speaking"]["turn"],1)
        self.assertEqual(next(j for j in self.run["jobs"] if j["id"]==failed["id"])["status"],"superseded")
        self.assertNotIn("transcript",json.dumps(self.run["speaking"]))

    def test_oversized_final_recall_can_be_rerecorded(self):
        history = ReciprocalRubricTests().payload()["history"][:6]
        with self.service.db(True) as db:
            state = json.loads(db.execute("SELECT speaking FROM exam_runs WHERE id=?",(self.run["id"],)).fetchone()[0])
            state.update(history=history,prompt=self.paper["speaking"]["goals"][6]["prompt"])
            db.execute("UPDATE exam_runs SET speaking=? WHERE id=?",(json.dumps(state),self.run["id"]))
        self.refresh()
        for index, answer in enumerate(["α" * 1001, GOOD_ANSWERS[6]]):
            with patch.object(self.provider,"transcribe",return_value=(
                    {"transcript":answer,"origin":"asr","edited":False},{"type":"duration","seconds":.5})):
                self.run = self.service.upload("owner",self.run["id"],self.run["revision"],rid(),audio_bytes(),"audio/wav")
                self.assertTrue(self.service.process_one())
            self.refresh()
            self.assertEqual(self.run["speaking"]["turn"],6+index)
            self.assertFalse(self.run["speaking"]["busy"])
            self.assertEqual(self.run["speaking"]["phase"],"recall" if index==0 else "complete")
        self.assertEqual(self.provider.text_calls,0)

    def test_asr_bound_uses_normalized_bytes_and_json_escaping_only_for_v2(self):
        for transcript in ["α" + '"' * 1000, "α" + "\\" * 1000, "α" + "\x00" * 334]:
            with self.subTest(escaped=repr(transcript[:3])):
                self.run = self.start()
                with patch.object(self.provider,"transcribe",return_value=(
                        {"transcript":transcript,"origin":"asr","edited":False},{"type":"duration","seconds":.5})):
                    self.run = self.service.upload("owner",self.run["id"],self.run["revision"],rid(),audio_bytes(),"audio/wav")
                    self.assertTrue(self.service.process_one())
                self.refresh()
                self.assertEqual(self.run["jobs"][-1]["error"],"answer_too_long")
                self.assertEqual(self.run["speaking"]["turn"],0)
        # Exactly2000bytes after NFC succeeds, despite decomposed input taking3000bytes.
        self.run = self.start()
        with patch.object(self.provider,"transcribe",return_value=(
                {"transcript":"α\u0301" * 1000,"origin":"asr","edited":False},{"type":"duration","seconds":.5})):
            self.run = self.service.upload("owner",self.run["id"],self.run["revision"],rid(),audio_bytes(),"audio/wav")
            self.assertTrue(self.service.process_one())
        self.refresh()
        self.assertTrue(self.run["speaking"]["busy"])
        with self.service.db() as db:
            result = json.loads(db.execute("SELECT result FROM exam_jobs WHERE run_id=? AND kind='asr'",
                                          (self.run["id"],)).fetchone()[0])
        self.assertEqual(result["transcript"],"ά" * 1000)
        # Frozenv1 attempts keep their existing accepted transcript range.
        self.paper = fixture_paper()
        self.run = self.start()
        with patch.object(self.provider,"transcribe",return_value=(
                {"transcript":"α" * 1001,"origin":"asr","edited":False},{"type":"duration","seconds":.5})):
            self.run = self.service.upload("owner",self.run["id"],self.run["revision"],rid(),audio_bytes(),"audio/wav")
            # A previous synthetic dialogue may be first in the queue; mark it terminal.
            with self.service.db(True) as db:
                db.execute("UPDATE exam_jobs SET status='cancelled' WHERE run_id!=? AND status='queued'",(self.run["id"],))
            self.assertTrue(self.service.process_one())
        self.refresh()
        self.assertTrue(self.run["speaking"]["busy"])
        self.assertEqual(next(j for j in self.run["jobs"] if j["kind"]=="asr")["status"],"succeeded")


class ReciprocalRubricTests(unittest.TestCase):
    def payload(self):
        p = reciprocal_paper()["speaking"]
        facts = {f["id"]:f for f in p["persona"]["facts"]}
        history = []
        for i, answer in enumerate(GOOD_ANSWERS):
            ids = [QUESTION_FACTS[i]] if i < 5 else []
            history.append({"prompt":p["opening"] if i==0 else p["goals"][i]["prompt"],
                "transcript":answer,"reply":" ".join(facts[k]["statement"] for k in ids),
                "edited":False,"phase":"recall" if i==6 else "conversation","disclosedFactIds":ids})
        return {"lang":"ru",**p,"history":history}

    def evaluate(self, payload):
        _, context, _, _ = exam_ai.request("speaking", payload)
        return reciprocal_assessment(context)

    def test_generic_nonanswers_are_capped_even_with_optimistic_provider(self):
        payload = self.payload()
        for item in payload["history"]:
            item["transcript"] = "Δεν ξέρω."
        value = self.evaluate(self.payload())
        for item in value["turns"]:
            item["evidence"] = "Δεν ξέρω."
        value["questions"] = []
        for item in value["recall"]:
            item.update(accurate=False,evidence="")
        result = exam_ai.validate("speaking", value, payload)
        self.assertEqual(result["fulfilledTurns"], 0)
        self.assertEqual(result["score"], 59)
        self.assertCountEqual(result["caps"], ["insufficient_answers","insufficient_questions","insufficient_recall"])
        self.assertTrue(exam_ai.nonanswer("Μξέρα"))
        self.assertTrue(exam_ai.nonanswer("Δεν ξέρω. Δεν ξέρω."))
        self.assertFalse(exam_ai.nonanswer("Δεν ξέρω, αλλά μένω στην Αθήνα."))
        self.assertFalse(exam_ai.nonanswer("6"))
        self.assertFalse(exam_ai.nonanswer("18:30"))

    def test_repeated_known_questions_and_undisclosed_recall_do_not_pass(self):
        payload = self.payload()
        value = self.evaluate(payload)
        value["questions"] = value["questions"][:1] * 3
        result = exam_ai.validate("speaking", value, payload)
        self.assertEqual(result["meaningfulQuestions"], 1)
        self.assertIn("insufficient_questions", result["caps"])
        payload = self.payload()
        payload["history"][1]["disclosedFactIds"] = []
        value = self.evaluate(payload)
        result = exam_ai.validate("speaking", value, payload)
        self.assertEqual(result["recalledFacts"], 2)
        self.assertIn("insufficient_recall", result["caps"])
        self.assertFalse(next(f for f in result["recall"] if f["factId"]=="residence")["credited"])

    def test_unsupported_or_fabricated_recall_is_not_credited(self):
        payload = self.payload()
        payload["history"][6]["transcript"] = "Σε λένε Άννα. Είσαι από την Ισπανία. Μένεις στη Ρώμη."
        value = self.evaluate(self.payload())
        value["recall"][2].update(accurate=False,evidence="Μένεις στη Ρώμη.")
        result = exam_ai.validate("speaking", value, payload)
        self.assertEqual(result["recalledFacts"], 2)
        self.assertLess(result["score"], 60)
        value["turns"][0]["evidence"] = "Είμαι από την Ισπανία."
        with self.assertRaisesRegex(ValueError,"ungrounded"):
            exam_ai.validate("speaking", value, payload)

    def test_reply_is_canonical_and_cannot_praise_or_invent_biography(self):
        paper = reciprocal_paper()["speaking"]
        payload = {"lang":"ru",**paper,"history":[],"prompt":paper["opening"],
            "transcript":GOOD_ANSWERS[0],"goal":paper["goals"][0],"nextGoal":paper["goals"][1],
            "lastConversationTurn":False}
        value = {"acknowledgement":"Μάλιστα.","factAnswers":[{"factId":"origin","questionEvidence":"Από πού είσαι;"}],
                 "advanceGoal":True,"nextPrompt":"Πού μένεις;"}
        result = exam_ai.validate("dialogue", value, payload)
        self.assertEqual(result["reply"], "Μάλιστα. Είμαι από την Ισπανία.")
        self.assertEqual(result["disclosedFactIds"], ["origin"])
        with self.assertRaises(ValueError):
            exam_ai.validate("dialogue", {**value,"acknowledgement":"Μπράβο!"}, payload)
        with self.assertRaises(ValueError):
            exam_ai.validate("dialogue", {**value,"nextPrompt":"Εγώ μένω στη Ρώμη. Εσύ;"}, payload)
        with self.assertRaisesRegex(ValueError,"ungrounded"):
            exam_ai.validate("dialogue", {**value,"factAnswers":[{"factId":"origin","questionEvidence":"Πού δουλεύεις;"}]}, payload)
        nonanswer_payload = {**payload,"transcript":"Δεν ξέρω. Δεν ξέρω."}
        nonanswer_value = {**value,"acknowledgement":"Καταλαβαίνω.","factAnswers":[]}
        result = exam_ai.validate("dialogue", nonanswer_value, nonanswer_payload)
        self.assertFalse(result["advanceGoal"])
        self.assertEqual(result["acknowledgement"], "Ας το πούμε πιο απλά.")

    def test_compound_introduction_uses_grounded_missing_facts(self):
        paper = exam_content.get_paper("a1-02")["speaking"]
        policy = exam_ai.DIALOGUE_COVERAGE_POLICY
        payload = {"lang":"ru",**paper,"history":[],"prompt":paper["opening"],
            "transcript":"Με λένε Γιώργο και είμαι από τη Ρωσία. Εσύ από πού είσαι;",
            "goal":paper["goals"][0],"nextGoal":paper["goals"][1],
            "lastConversationTurn":False,"dialoguePolicy":policy}
        value = {"acknowledgement":"Μάλιστα.","factAnswers":[{"factId":"origin","questionEvidence":"Εσύ από πού είσαι;"}],
                 "advanceGoal":False,"nextPrompt":"Από πού είσαι;",
                 "introEvidence":{"name":"Με λένε Γιώργο","origin":"είμαι από τη Ρωσία"}}
        _, context, schema, _ = exam_ai.request("dialogue", payload)
        self.assertIn("introEvidence",schema["properties"])
        self.assertEqual(context["knownIntroduction"],[])
        result = exam_ai.validate("dialogue",value,payload)
        self.assertEqual(result["reply"],"Μάλιστα. Είμαι από την Ιταλία.")
        self.assertTrue(result["advanceGoal"])
        self.assertEqual(result["nextPrompt"],paper["goals"][1]["prompt"])
        partial = {**payload,"transcript":"Με λένε Γιώργο. Εσύ από πού είσαι;"}
        partial_value = {**value,"advanceGoal":True,"introEvidence":{"name":"Με λένε Γιώργο","origin":""}}
        result = exam_ai.validate("dialogue",partial_value,partial)
        self.assertFalse(result["advanceGoal"])
        self.assertEqual(result["introCovered"],["name"])
        self.assertEqual(result["nextPrompt"],"Από πού είσαι;")
        with self.assertRaisesRegex(ValueError,"ungrounded"):
            exam_ai.validate("dialogue",{**partial_value,"introEvidence":{"name":"Με λένε Γιώργο","origin":"Εσύ από πού είσαι;"}},partial)
        followup = {**partial,"prompt":result["nextPrompt"],"transcript":"Από τη Ρωσία.",
                    "history":[{"transcript":partial["transcript"],"prompt":partial["prompt"],
                                "reply":result["reply"],"introCovered":result["introCovered"]}]}
        result = exam_ai.validate("dialogue",{**partial_value,"factAnswers":[],
                    "introEvidence":{"name":"","origin":"Από τη Ρωσία"}},followup)
        self.assertTrue(result["advanceGoal"])
        self.assertEqual(result["nextPrompt"],paper["goals"][1]["prompt"])
        later = {**payload,"goal":paper["goals"][1],"nextGoal":paper["goals"][2],
                 "transcript":"Μένω στο κέντρο."}
        result = exam_ai.validate("dialogue",{"acknowledgement":"Μάλιστα.","factAnswers":[],
                    "advanceGoal":True,"nextPrompt":"Από πού είσαι;"},later)
        self.assertEqual(result["nextPrompt"],paper["goals"][2]["prompt"])

    def test_next_prompt_allows_one_question_and_brief_invitation(self):
        paper = reciprocal_paper()["speaking"]
        payload = {"lang":"ru",**paper,"history":[],"prompt":paper["opening"],
            "transcript":GOOD_ANSWERS[0],"goal":paper["goals"][0],"nextGoal":paper["goals"][1],
            "lastConversationTurn":False}
        valid = "Τι άλλο θέλεις να μάθεις για μένα; Κάνε μου μια ερώτηση."
        value = {"acknowledgement":"","factAnswers":[],"advanceGoal":True,"nextPrompt":valid}
        result = exam_ai.validate("dialogue", value, payload)
        self.assertEqual(result["nextPrompt"], valid)
        for invalid in ["Πού μένεις; Τι δουλειά κάνεις;",
                        "Πού μένεις? Ποιες γλώσσες μιλάς;",
                        "Πολύ καλά. Πού μένεις;",
                        "Εγώ μένω στη Ρώμη. Εσύ;",
                        "Πού μένεις; Πες μου. Μίλησε λίγο.",
                        "α" + "\x00" * 120, "α" + "😀" * 239]:
            with self.subTest(prompt=invalid), self.assertRaises(ValueError):
                exam_ai.validate("dialogue", {**value,"nextPrompt":invalid}, payload)

    def test_question_only_response_fulfils_explicit_question_goal(self):
        payload = self.payload()
        prompt = "Τι άλλο θέλεις να μάθεις για μένα; Κάνε μου μια ερώτηση."
        question = "Πότε έχεις μάθημα;"
        payload["history"][4].update(transcript="Το πρωί δουλεύω.", reply="", disclosedFactIds=[])
        payload["history"][5].update(prompt=prompt, transcript=question,
            reply=payload["persona"]["facts"][5]["statement"], disclosedFactIds=["routine"])
        value = self.evaluate(self.payload())
        value["turns"][4]["evidence"] = "Το πρωί δουλεύω."
        value["turns"][5]["evidence"] = question
        value["questions"][4].update(ordinal=6,evidence=question)
        result = exam_ai.validate("speaking", value, payload)
        self.assertTrue(result["turns"][5]["fulfilled"])
        self.assertEqual(result["fulfilledTurns"], 6)
        self.assertTrue(result["questions"][4]["credited"])
        paper = reciprocal_paper()["speaking"]
        dialogue = {"lang":"ru",**paper,"history":payload["history"][:5],"prompt":prompt,
            "transcript":question,"goal":{**paper["goals"][5],"prompt":prompt},
            "nextGoal":paper["goals"][5],"lastConversationTurn":True}
        reply = exam_ai.validate("dialogue", {"acknowledgement":"",
            "factAnswers":[{"factId":"routine","questionEvidence":question}],
            "advanceGoal":True,"nextPrompt":""}, dialogue)
        self.assertTrue(reply["advanceGoal"])
        self.assertEqual(reply["disclosedFactIds"], ["routine"])


class ReciprocalBudgetEnvelopeTests(unittest.TestCase):
    def test_all_papers_fit_current_per_job_cap_with_max_accepted_speech(self):
        # Every accepted v2 ASR contributes at most2000serializedUTF-8bytes.
        # The next prompt independently contributes at most720serializedbytes.
        # Test ordinary polytonic Greek and escaped controls/emoji at that boundary.
        transcript = "α" * (exam_service.MAX_RECIPROCAL_TRANSCRIPT_BYTES // 2)
        limit = exam_service.Config().per_job_limit
        for ordinal in range(1,21):
            paper = exam_content.get_paper("a1-"+str(ordinal).zfill(2))
            speaking = paper["speaking"]
            common = {"lang":"ru",**speaking}
            facts = speaking["persona"]["facts"]
            largest = max(itertools.combinations(facts,3), key=lambda selected:
                len(json.dumps({"reply":"Ας το πούμε πιο απλά. "+" ".join(f["statement"] for f in selected),
                                "disclosedFactIds":[f["id"] for f in selected]},ensure_ascii=False).encode()))
            ids = [fact["id"] for fact in largest]
            reply = "Ας το πούμε πιο απλά. "+" ".join(fact["statement"] for fact in largest)
            for prompt in ["ἀ"*240,"α"+"\x00"*119+"αα","α"+"😀"*179+"α"]:
                self.assertEqual(len(json.dumps(prompt,ensure_ascii=False).encode())-2,exam_ai.RECIPROCAL_PROMPT_BYTES)
                exam_ai._safe_next_prompt(prompt)
                history = [{"prompt":speaking["opening"] if i==0 else speaking["goals"][6]["prompt"] if i==6 else prompt,
                            "transcript":transcript,"reply":reply if i<6 else "",
                            "edited":False,"phase":"recall" if i==6 else "conversation",
                            "disclosedFactIds":ids if i<6 else []} for i in range(7)]
                with self.subTest(paper=paper["id"],prompt_bytes=len(prompt.encode()),kind="speaking"):
                    self.assertLessEqual(exam_ai.reservation("speaking",{**common,"history":history}),limit)
                for turn in range(6):
                    for goal in range(6):
                        payload = {**common,"history":history[:turn],"prompt":history[turn]["prompt"],
                            "transcript":transcript,"goal":speaking["goals"][goal],
                            "nextGoal":speaking["goals"][min(goal+1,5)],"lastConversationTurn":turn==5,
                            "dialoguePolicy":exam_ai.DIALOGUE_COVERAGE_POLICY}
                        with self.subTest(paper=paper["id"],kind="dialogue",turn=turn,goal=goal):
                            self.assertLessEqual(exam_ai.reservation("dialogue",payload),limit)


if __name__ == "__main__":
    unittest.main()
