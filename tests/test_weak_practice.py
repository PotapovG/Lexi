"""Exercise real catalog practice, isolation, durable receipts and finite cycles."""
from pathlib import Path
import copy
from collections import Counter
import json
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import server
import weak_practice as weak


class WeakPractice(IsolatedDatabase):
    def test_insight_plan_filters_existing_material_and_restores_parked_work(self):
        import ai_insights_rules
        self.action("skill",skill="words");self.action("scope",chapters=[1])
        original=self.action("lesson_start")["lesson"]["runId"]
        self.answer(wrong=True)
        for focus,skill in [("meaning_context","reading"),("life","writing"),("meaning","words"),("dialogue","dialogue")]:
            view=self.action("plan",skills=[skill],chapters=[1],focus=focus)
            self.assertEqual(view["focus"],focus);self.assertTrue(view["focusTitle"])
            self.assertGreater(view["poolSize"],0)
            with server.conn() as db:
                state,_=weak._load(db,self.uid);pool,_=weak._pool(state,server._board_materials())
            self.assertTrue(all(ai_insights_rules.classify(dict(x["card"],kind="life") if x["type"]=="life" else x["card"])[0]==focus for x in pool))
            self.action("lesson_start");self.answer()
        restored=self.action("clear_focus")
        self.assertIsNone(restored["focus"])
        self.action("skill",skill="words")
        self.assertEqual(self.read()["lesson"]["runId"],original)
        self.assertEqual(self.read()["lesson"]["at"],1)
        before=self.read()["revision"]
        with self.assertRaisesRegex(ValueError,"focus_unavailable"):self.action("plan",skills=["words"],chapters=[1],focus="made-up")
        self.assertEqual(self.read()["revision"],before)

    def read(self, uid=None, lang="ru"):
        with server.conn() as db:
            return server.board_read(db, uid or self.uid, lang, "weak")

    def action(self, action, uid=None, **fields):
        uid = uid or self.uid
        body = dict(action=action, revision=self.read(uid)["revision"],
                    requestId=str(uuid4()), lang="ru")
        body.update(fields)
        with server.conn() as db:
            return server.board_write(db, uid, body, "weak")

    def answer(self, wrong=False):
        lesson = self.read()["lesson"]
        q = lesson["question"]
        if q["type"] == "reading":
            if q.get("readingSource") == "chapter":
                _, fact = weak.scoped_reading._item(q["passageId"], q["itemId"])
                answer = fact["correct"]
            else:
                paper = weak.exam_content.get_paper(q["paperId"])
                task = paper["reading"][0]
                fact = next(f for f in task["facts"] if f["id"] == q["itemId"])
                answer = next(p["name"] for p in task["people"] if p["id"] == fact["answer"])
        elif q["type"] == "life": answer = server._life.BY_ID[q["id"]]["accepted"][0]
        elif q["kind"] == "accent": answer = str(server.book_or_audio_card(q["id"])["accent_index"])
        else: answer = server.shape(server.book_or_audio_card(q["id"]), q["direction"], q["lang"])[1]
        if wrong: answer = next((c for c in q.get("choices", []) if c != answer), "λάθος")
        result = self.action("answer", questionId=q["id"], lessonIndex=lesson["index"], selected=answer)
        self.action("ack_feedback", requestId=result["lastReceipt"]["requestId"])
        return result

    def test_each_skill_uses_real_material_with_exact_scope(self):
        for selection in ([3], [1,3,6], list(range(4,8)), list(range(1,11)), []):
            for skill in weak.SKILLS:
                with self.subTest(skill=skill, selection=selection):
                    self.action("skill", skill=skill)
                    self.action("scope", chapters=selection)
                    if not selection:
                        with self.assertRaisesRegex(ValueError,"empty_chapter_scope"): self.action("lesson_start")
                        continue
                    view=self.action("lesson_start")
                    if not view["poolSize"]:
                        self.assertIsNone(view["lesson"])
                        continue
                    self.assertIsNotNone(view["lesson"])
                    with server.conn() as db:
                        state, _ = weak._load(db,self.uid)
                        items=weak.active(state)["items"]
                    self.assertTrue(all(q["chapter"] in selection for q in items))
                    if skill=="reading":
                        self.assertTrue(all(q["passages"] and set(q["requiredChapters"])<=set(selection) for q in items))
                    if skill=="listening":self.assertTrue(all(q["kind"]=="listening" and q.get("audioUrl") for q in items))
                    for _ in range(min(4,len(items))):self.answer()
        with server.conn() as db:
            course=server.board_read(db,self.uid,"ru")
        self.assertEqual(course["totals"]["lessons"],0)
        self.assertEqual(course["totals"]["answers"],0)

    def test_context_resume_receipt_replay_and_account_isolation(self):
        self.action("skill",skill="words");self.action("scope",chapters=[3])
        view=self.action("lesson_start");lesson=view["lesson"];q=lesson["question"]
        body=dict(action="answer",revision=view["revision"],requestId=str(uuid4()),lang="ru",
                  questionId=q["id"],lessonIndex=lesson["index"],selected=q["choices"][0])
        with server.conn() as db:original=server.board_write(db,self.uid,body,"weak")
        self.action("skill",skill="grammar");self.action("scope",chapters=[6]);self.action("lesson_start")
        self.assertIsNone(self.read()["lastReceipt"])
        self.action("skill",skill="words");restored=self.action("scope",chapters=[3])
        self.assertEqual(restored["lesson"]["runId"],lesson["runId"])
        self.assertEqual(restored["lesson"]["at"],1)
        self.assertEqual(restored["lastReceipt"]["requestId"],body["requestId"])
        with server.conn() as db:replayed=server.board_write(db,self.uid,body,"weak")
        self.assertTrue(replayed["replayed"])
        self.assertEqual(replayed["feedback"],original["feedback"])
        self.assertEqual(self.read()["lesson"]["attempts"],1)
        self.assertIsNone(self.read("other")["skill"])
        self.assertIsNone(self.read("other")["lastReceipt"])
        stale=dict(body,requestId=str(uuid4()))
        with server.conn() as db, self.assertRaisesRegex(ValueError,"stale_track"):
            server.board_write(db,self.uid,stale,"weak")

    def test_exhaustion_requires_explicit_cycle_and_repeats_errors(self):
        self.action("skill",skill="words");self.action("scope",chapters=[1])
        original_pool=weak._pool
        def small(*args):
            pool, scoped=original_pool(*args)
            return pool[:2],scoped
        with patch.object(weak,"_pool",side_effect=small):
            view=self.action("lesson_start")
            with self.assertRaisesRegex(ValueError,"cycle_not_finished"):self.action("new_cycle")
            self.answer(wrong=True);self.answer()
            view=self.read()
            self.assertTrue(view["exhausted"]);self.assertEqual(view["backlog"]["due"],1)
            self.assertIsNone(self.action("lesson_start")["lesson"])
            repeated=self.action("repeat_errors")
            self.assertEqual(repeated["lesson"]["count"],1)
            self.answer()
            self.assertEqual(self.read()["backlog"]["due"],0)
            new=self.action("new_cycle")
            self.assertEqual(new["cycle"],2);self.assertIsNotNone(new["lesson"])

    def test_priority_unseen_words_and_known_errors(self):
        self.action("skill",skill="words");self.action("scope",chapters=[3])
        view=self.action("lesson_start")
        first=view["lesson"]["question"]["id"]
        self.answer(wrong=True)
        self.action("scope",chapters=[1,3])
        view=self.action("lesson_start")
        self.assertNotEqual(view["lesson"]["question"]["id"],first)
        # For grammar, a previous error comes before unseen cards.
        self.action("skill",skill="grammar");self.action("scope",chapters=[3])
        view=self.action("lesson_start");first=view["lesson"]["question"]["id"]
        self.answer(wrong=True)
        self.action("scope",chapters=[1,3]);view=self.action("lesson_start")
        self.assertEqual(view["lesson"]["question"]["id"],first)

    def test_no_ai_or_listening_fallback_and_six_locales(self):
        self.assertNotIn("speech",self.read()["skills"])
        with self.assertRaisesRegex(ValueError,"ai_feature_disabled"):self.action("skill",skill="speech")
        self.action("skill",skill="reading");self.action("scope",chapters=[1,3,6])
        reading=self.action("lesson_start")
        self.assertGreater(reading["poolSize"],0)
        self.assertEqual(reading["lesson"]["question"]["readingSource"],"chapter")
        with patch.object(server,"LISTENING_ENABLED",False):
            self.action("skill",skill="listening")
            self.assertEqual(self.action("lesson_start")["poolSize"],0)
        self.action("skill",skill="words")
        for lang in ("ru","en","zh","ar","es","pt"):
            self.assertEqual(self.read(lang=lang)["selectedChapters"],[1,3,6])

    def test_speech_is_gated_owned_and_scoped_without_paid_calls(self):
        self.action("skill",skill="words");self.action("scope",chapters=[3])
        self.action("lesson_start")
        while self.read()["lesson"]:self.answer()
        run=self.read()["lastCompletedLesson"]["runId"]
        service=SimpleNamespace(capabilities=lambda uid:{"features":{"reading":True,"dialogue":True}})
        with patch.object(server._ai_routes,"engine",return_value=service):
            selected=self.action("skill",skill="speech")
            self.assertIn("speech",selected["skills"])
            self.assertEqual(selected["speechRuns"][0]["runId"],run)
            self.assertEqual(self.read("other")["speechRuns"],[])
            selected=self.action("scope",chapters=[1,6])
            self.assertEqual(selected["speechRuns"],[])
        self.assertNotIn("speech",self.read()["skills"])

    def test_available_listening_keeps_audio_and_selected_scope(self):
        source=[c for c in server.ALL if c["kind"]=="word" and c["chapter"] in (1,3)][:30]
        cards=[]
        for c in source:
            cards.append(dict(c,id="listen_"+c["id"],kind="listening",sourceKind="word",sourceId=c["id"],
                audioVariants=[{"file":"a"*32+".wav","voice":"athina","style":"clear"},
                               {"file":"b"*32+".wav","voice":"kostas","style":"lively"}],difficulty=1))
        # Metadata fixtures exercise the real formatter/scorer adapter. Actual
        # Pocket file playback is separately verified in the media environment.
        with patch.object(server,"LISTENING_ENABLED",True),patch.object(server,"LISTEN_CARDS",cards),patch.object(server,"LISTEN_BY_ID",{c["id"]:c for c in cards}):
            self.action("skill",skill="listening");self.action("scope",chapters=[1])
            view=self.action("lesson_start")
            q=view["lesson"]["question"]
            self.assertEqual(q["kind"],"listening");self.assertEqual(q["chapter"],1)
            self.assertRegex(q["audioUrl"],r"/greek/audio/[ab]{32}\.wav")
            self.answer()
            self.action("skills",skills=list(weak.SKILLS))
            self.action("scope",chapters=list(range(1,11)))
            self.action("lesson_start")
            with server.conn() as db:
                state,_=weak._load(db,self.uid)
                items=weak.active(state)["items"]
            cards={q["cardIndex"]:q for q in items}
            self.assertEqual(Counter(q["practiceSkill"] for q in cards.values()),dict.fromkeys(weak.SKILLS,2))
            self.assertTrue(all(q.get("audioUrl") for q in items if q["practiceSkill"]=="listening"))
            self.assertTrue(all(q.get("passages") for q in items if q["practiceSkill"]=="reading"))

    def test_every_single_chapter_formats_its_available_skills(self):
        materials=server._board_materials()
        for chapter in range(1,21):
            for skill in weak.SKILLS:
                with self.subTest(chapter=chapter,skill=skill):
                    pool,scoped=weak._pool({"skill":skill,"selectedChapters":[chapter]},materials)
                    for item in pool[:weak.BATCH]:
                        questions=weak._questions(item,scoped,self.uid,0,0,"ru",materials)
                        self.assertTrue(questions)
                        self.assertTrue(all(q["chapter"]==chapter for q in questions))

    def test_mixed_batch_covers_each_available_skill_without_widening_chapters(self):
        selected=["dialogue","grammar","words","writing"]
        view=self.action("skills",skills=selected)
        self.assertEqual(view["selectedSkills"],["words","grammar","writing","dialogue"])
        self.action("scope",chapters=[1,3,6])
        view=self.action("lesson_start")
        self.assertEqual(view["skill"],"mixed")
        with server.conn() as db:
            state,_=weak._load(db,self.uid)
            questions=weak.active(state)["items"]
        cards={q["cardIndex"]:q for q in questions}
        self.assertEqual(len(cards),weak.BATCH)
        self.assertEqual(Counter(q["practiceSkill"] for q in cards.values()),dict.fromkeys(selected,3))
        self.assertTrue(all(q["chapter"] in (1,3,6) for q in questions))
        self.assertTrue(all(not q["id"].startswith(("cyq_","cyv_")) for q in questions))
        self.assertEqual(len({q["id"] for q in cards.values()}),len(cards))
        first=True
        while self.read()["lesson"]:
            self.answer(wrong=first);first=False
        done=self.read()["lastCompletedLesson"]
        self.assertEqual(done["selectedSkills"],view["selectedSkills"])
        self.assertEqual(done["errors"],1)
        with server.conn() as db:
            snapshot=json.loads(db.execute("SELECT completed_snapshot FROM lesson_evidence_runs WHERE run_id=?",(done["runId"],)).fetchone()[0])
            self.assertTrue(snapshot["evidenceComplete"])
            self.assertEqual(server.board_read(db,self.uid,"ru")["totals"]["answers"],0)
        self.assertEqual(server.stats(self.uid,scope="culture")["attempts"],0)
        repeat=self.action("repeat_errors")
        self.assertEqual(repeat["lesson"]["cardCount"],1)
        self.answer()
        self.assertEqual(self.read()["backlog"]["due"],0)

    def test_selection_order_restores_mixed_run_and_unread_receipt(self):
        self.action("skills",skills=["grammar","words"])
        self.action("scope",chapters=[3])
        view=self.action("lesson_start");lesson=view["lesson"];q=lesson["question"]
        result=self.action("answer",questionId=q["id"],lessonIndex=lesson["index"],selected=q["choices"][0])
        receipt=result["lastReceipt"]["requestId"]
        self.action("skills",skills=["writing"]);self.action("lesson_start")
        self.assertIsNone(self.read()["lastReceipt"])
        restored=self.action("skills",skills=["words","grammar"])
        self.assertEqual(restored["lesson"]["runId"],lesson["runId"])
        self.assertEqual(restored["lesson"]["attempts"],1)
        self.assertEqual(restored["lastReceipt"]["requestId"],receipt)
        self.assertEqual(self.read("other")["selectedSkills"],[])

    def test_pre_multiselect_state_retains_single_run_and_question_ids(self):
        self.action("skill",skill="words");self.action("scope",chapters=[3]);self.action("lesson_start")
        with server.conn() as db:
            state,revision=weak._load(db,self.uid)
            state.pop("selectedSkills")
            old=weak.active(state);old.pop("selectedSkills");old["generatorVersion"]=1
            for q in old["items"]:q.pop("practiceSkill",None)
            frozen=copy.deepcopy(old)
            weak.tracks._save(db,self.uid,"weak","shared",state,revision)
        self.assertEqual(self.read()["selectedSkills"],["words"])
        self.action("skills",skills=["words","grammar"]);self.action("lesson_start")
        restored=self.action("skills",skills=["words"])
        self.assertEqual(restored["lesson"]["runId"],frozen["runId"])
        with server.conn() as db:
            state,_=weak._load(db,self.uid)
            self.assertEqual(weak.active(state)["items"],frozen["items"])
        self.action("lesson_start")
        self.answer()
        self.assertEqual(self.read()["lesson"]["attempts"],1)

    def test_empty_and_invalid_multi_selection_never_falls_back_or_enables_ai(self):
        self.action("skills",skills=["words","grammar"]);self.action("scope",chapters=[3])
        started=self.action("lesson_start")["lesson"]["runId"]
        self.action("skills",skills=[])
        self.assertEqual(self.read()["poolSize"],0)
        self.assertIsNone(self.read()["lesson"])
        self.assertEqual(self.read()["selectedChapters"],[3])
        with self.assertRaisesRegex(ValueError,"invalid_skill"):self.action("lesson_start")
        for invalid in (None,"words",["words","words"],["speech"],["culture"],[True],[{}],["words","speech"]):
            with self.subTest(invalid=invalid):
                revision=self.read()["revision"]
                with self.assertRaisesRegex(ValueError,"invalid_skill"):self.action("skills",skills=invalid)
                self.assertEqual(self.read()["revision"],revision)
        self.assertEqual(self.action("skills",skills=["grammar","words"])["lesson"]["runId"],started)

    def test_partly_unavailable_selection_stays_explicit_and_scoped(self):
        with patch.object(server,"LISTENING_ENABLED",False):
            self.action("skills",skills=["reading","words","listening"])
            self.action("scope",chapters=[3])
            view=self.action("lesson_start")
            self.assertEqual(view["unavailableSkills"],["listening"])
            self.assertEqual(view["selectedSkills"],["reading","words","listening"])
            with server.conn() as db:
                state,_=weak._load(db,self.uid)
                items=weak.active(state)["items"]
                self.assertEqual({q["practiceSkill"] for q in items},{"reading","words"})
                self.assertTrue(all(q["chapter"]==3 for q in items))

    def test_mixed_cycle_remains_finite_and_requires_explicit_restart(self):
        self.action("skills",skills=["words","grammar"]);self.action("scope",chapters=[3])
        original_pool=weak._pool
        def tiny(*args):
            pool,scoped=original_pool(*args)
            return [next(p for p in pool if p["skill"]==s) for s in ("words","grammar")],scoped
        with patch.object(weak,"_pool",side_effect=tiny):
            self.action("lesson_start")
            while self.read()["lesson"]:self.answer()
            self.assertTrue(self.read()["exhausted"])
            self.assertIsNone(self.action("lesson_start")["lesson"])
            self.assertEqual(self.action("new_cycle")["cycle"],2)


if __name__ == "__main__": unittest.main()
