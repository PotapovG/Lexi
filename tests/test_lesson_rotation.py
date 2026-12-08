#!/usr/bin/env python3
"""Chapter-range variety and stable saved progress; all records are synthetic."""
from __future__ import annotations
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import board_course as board
from test_learning_reliability import IsolatedDatabase
import server


def selected_state(chapters):
    state=copy.deepcopy(board.DEFAULT)
    board._change_scope(state,list(chapters))
    return state


def completion(index,errors=0):
    return dict(index=index,chapter=index//8+1,family=board.FAMILIES[index%8],
                name="Synthetic lesson",nameKey="book",runId=f"saved-{index}",
                attempts=3,errors=errors,correct=3-errors,skips=0,activeSeconds=12,
                startedAt="2026-01-01T10:00:00+00:00",
                finishedAt="2026-01-01T10:01:00+00:00",total=3)


def active(index,at=1,version=5):
    return dict(index=index,chapter=index//8+1,family="book",name="Saved lesson",
                nameKey="book",runId=f"active-{index}",generatorVersion=version,
                at=at,lang="ru",items=[dict(id=f"card-{index}-{n}",kind="word",
                    type="quiz",lang="ru",chapter=index//8+1,prompt="λέξη",
                    direction="gr-ru",choices=["слово"]) for n in range(3)],
                attempts=at,correct=at,errors=0,skips=0,paused=True,
                activeSeconds=7,startedAt="2026-01-01T10:00:00+00:00",
                lastAt="2026-01-01T10:00:07+00:00")


class RotationStateTests(unittest.TestCase):
    def test_selected_range_reaches_eight_topics_in_first_eight_lessons(self):
        state=selected_state(range(2,11));visited=[]
        for _ in range(8):
            visited.append(state["position"]//8+1)
            state["lessons"].append(completion(state["position"]))
            board._select_position(state)
        self.assertEqual(visited,list(range(2,10)))
        self.assertEqual(state["position"]//8+1,10)
        self.assertEqual([x["index"] for x in state["lessons"]],
                         [(chapter-1)*8 for chapter in range(2,10)])

    def test_sparse_selection_and_every_slot_keep_exact_chapter_scope(self):
        state=selected_state([1,3,6]);visited=[]
        while state["position"]<160:
            index=state["position"];visited.append(index)
            state["lessons"].append(completion(index))
            board._select_position(state)
        self.assertEqual([index//8+1 for index in visited],[1,3,6]*8)
        self.assertEqual(len(set(visited)),24)
        self.assertEqual({index%8 for index in visited},set(range(8)))

    def test_single_chapter_and_legacy_cursor_keep_original_order(self):
        state=selected_state([3])
        self.assertFalse(board._interleaved(state))
        for index in range(16,24):
            self.assertEqual(state["position"],index)
            state["lessons"].append(completion(index))
            board._select_position(state)
        self.assertTrue(board._view(state,0,"ru")["finished"])
        legacy=copy.deepcopy(board.DEFAULT);legacy["position"]=18
        with patch.object(board.tracks,"_load",return_value=(legacy,2)):
            result,revision,changed=board._load(None,"synthetic")
        self.assertFalse(changed)
        self.assertEqual((result["position"],revision),(18,2))

    def test_upcoming_board_matches_actual_next_positions_without_questions(self):
        state=selected_state([2,4,9]);view=board._view(state,4,"ru")
        self.assertEqual(view["pathMode"],"interleaved")
        self.assertEqual(view["nodesScope"],"upcoming_lessons")
        nodes=view["nodes"];expected=[];future=copy.deepcopy(state)
        for _ in range(8):
            expected.append(future["position"])
            future["lessons"].append(completion(future["position"]))
            board._select_position(future)
        self.assertEqual([item["index"] for item in nodes],expected)
        self.assertEqual([item["chapter"] for item in nodes],
                         [index//8+1 for index in expected])
        self.assertEqual(sum(item["state"]=="current" for item in nodes),1)
        self.assertEqual(nodes[0]["state"],"current")
        self.assertTrue(all(item.get("name") for item in nodes))
        self.assertNotIn("question",nodes[1])
        self.assertIsNone(view["lesson"])

    def test_included_active_run_precedes_schedule_and_preserves_identity(self):
        state=selected_state([2,3,6]);state["active"]=active(17)
        original=copy.deepcopy(state["active"]);board._select_position(state)
        self.assertEqual(state["position"],17)
        self.assertEqual(state["active"],original)
        nodes=board._view(state,0,"ru")["nodes"]
        self.assertEqual(nodes[0]["index"],17)
        self.assertEqual(len({n["index"] for n in nodes}),len(nodes))

    def test_saved_multi_scope_cursor_migrates_without_rewriting_history(self):
        state=selected_state([2,3,4]);state["lessons"]=[completion(8,errors=1)]
        state["position"]=9
        state["backlog"]={"old":{"due":True,"errors":1}}
        original=copy.deepcopy(state["lessons"])
        with patch.object(board.tracks,"_load",return_value=(state,5)):
            result,revision,changed=board._load(None,"synthetic")
        self.assertTrue(changed)
        self.assertEqual((result["position"],revision),(16,5))
        self.assertEqual(result["lessons"],original)
        self.assertEqual(result["backlog"],{"old":{"due":True,"errors":1}})

    def test_unanswered_pre_fix_runs_refresh_but_answered_runs_survive(self):
        for at in (0,1):
            with self.subTest(at=at):
                state=selected_state([2,3]);state["active"]=active(8,at=at,version=4)
                state["parkedLessons"]={"16":active(16,at=at,version=4)}
                state["backlog"]={"preserved":{"due":True,"errors":2}}
                original=copy.deepcopy(state["active"])
                with patch.object(board.tracks,"_load",return_value=(state,8)):
                    result,_,changed=board._load(None,"synthetic")
                if at:
                    self.assertFalse(changed);self.assertEqual(result["active"],original)
                    self.assertEqual(result["parkedLessons"]["16"]["at"],1)
                else:
                    self.assertTrue(changed);self.assertIsNone(result["active"])
                    self.assertEqual(result["parkedLessons"],{})
                self.assertEqual(result["backlog"]["preserved"]["errors"],2)

    def test_resolved_missing_slots_never_grant_completion(self):
        state=selected_state([2,3]);state["unavailableLessons"]=[8]
        board._select_position(state)
        self.assertEqual(state["position"],16)
        self.assertEqual(board._view(state,0,"ru")["totals"]["lessons"],0)
        self.assertEqual(state["lessons"],[])
        self.assertFalse(board._chapter_resolved(state,2))

    def test_pending_report_and_final_report_use_the_completed_chapter(self):
        state=selected_state([3,6])
        state["lessons"]=[completion(index) for index in range(16,24)]
        state["pendingRound"]=3;board._select_position(state)
        view=board._view(state,0,"ru")
        self.assertTrue(view["roundReady"])
        self.assertEqual(view["nodesScope"],"chapter")
        self.assertEqual({n["chapter"] for n in view["nodes"]},{3})
        self.assertEqual(view["roundStats"]["lessonsCompleted"],8)
        state["lessons"]=[completion(i) for i in range(40,48)]+state["lessons"]
        state.pop("pendingRound");board._select_position(state)
        view=board._view(state,0,"ru")
        self.assertTrue(view["finished"])
        self.assertEqual(view["roundStats"]["chapter"],3)


class RotationRealCatalogTests(IsolatedDatabase):
    def read(self):
        with server.conn() as db:return server.board_read(db,self.uid,"ru")

    def action(self,action,**fields):
        body=dict(action=action,revision=self.read()["revision"],
                  requestId=str(uuid4()),lang="ru",**fields)
        with server.conn() as db:return server.board_write(db,self.uid,body)

    def finish_lesson(self):
        for _ in range(80):
            view=self.read();lesson=view["lesson"]
            if not lesson:return view
            question=lesson["question"]
            if question["kind"]=="life":
                answer=server._life.BY_ID[question["id"]]["accepted"][0]
            elif question["kind"]=="lexicon":
                answer=server.vocab.VOCAB_BY_ID[question["id"]]["ru"]
            elif question["kind"]=="accent":
                answer=str(server.book_or_audio_card(question["id"])["accent_index"])
            else:
                answer=server.shape(server.book_or_audio_card(question["id"]),
                                    question["direction"],question["lang"])[1]
            self.action("answer",questionId=question["id"],
                        lessonIndex=lesson["index"],selected=answer)
        self.fail("Synthetic lesson did not finish in bounded response count")

    def test_actual_eight_lesson_range_visits_eight_chapters_and_next_is_tenth(self):
        self.action("scope",chapters=list(range(2,11)));visited=[]
        for _ in range(8):
            view=self.action("lesson_start")
            self.assertIsNotNone(view["lesson"])
            visited.append(view["lesson"]["chapter"])
            self.assertEqual(view["nodes"][0]["chapter"],view["lesson"]["chapter"])
            self.finish_lesson()
        self.assertEqual(visited,list(range(2,10)))
        view=self.read()
        self.assertEqual(view["totals"]["lessons"],8)
        self.assertEqual(view["nodes"][0]["chapter"],10)
        self.assertFalse(view["roundReady"])
        with server.conn() as db:saved,_,_=board._load(db,self.uid)
        self.assertTrue(all(2<=q["chapter"]<=10 for q in saved["lessons"]))
        self.assertEqual(len({q["runId"] for q in saved["lessons"]}),8)

    def test_completed_previous_chapter_does_not_trigger_false_round_gate(self):
        with server.conn() as db:
            state,revision,_=board._load(db,self.uid)
            state["lessons"]=[completion(i) for i in range(8)]
            board.tracks._save(db,self.uid,"board","shared",state,revision)
        self.action("scope",chapters=[2,4])
        view=self.action("lesson_start")
        self.assertEqual(view["lesson"]["chapter"],2)
        self.assertFalse(view["roundReady"])


if __name__=="__main__":unittest.main()
