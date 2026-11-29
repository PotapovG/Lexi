"""Selected chapter contracts on real catalog and disposable account state."""
import copy
from pathlib import Path
import sys
import unittest
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import board_course as board
import chapter_scope
import server
import study_tracks as tracks


class ChapterScopes(IsolatedDatabase):
    def read(self, uid=None):
        with server.conn() as db:
            return server.board_read(db, uid or self.uid, "ru")

    def action(self, action, uid=None, **fields):
        uid = uid or self.uid
        body = dict(action=action, revision=self.read(uid)["revision"],
                    requestId=str(uuid4()), lang="ru", **fields)
        with server.conn() as db:
            return server.board_write(db, uid, body)

    def answer(self):
        view=self.read(); lesson=view["lesson"]; q=lesson["question"]
        if q["kind"] == "life": answer=server._life.BY_ID[q["id"]]["accepted"][0]
        elif q["kind"] == "lexicon": answer=server.vocab.VOCAB_BY_ID[q["id"]]["ru"]
        elif q["kind"] == "accent": answer=str(server.book_or_audio_card(q["id"])["accent_index"])
        else: answer=server.shape(server.book_or_audio_card(q["id"]),q["direction"],q["lang"])[1]
        return self.action("answer", questionId=q["id"], lessonIndex=lesson["index"], selected=answer)

    def test_legacy_read_and_scope_validation(self):
        old=self.read()
        self.assertEqual(old["selectedChapters"],list(range(1,7)))
        for bad in (None, "1,3", [True], [0], [21], [1,1], [1.0]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError,"invalid_chapters"):
                self.action("scope",chapters=bad)
        self.assertEqual(self.read()["revision"],old["revision"])
        for selection in ([3],list(range(1,8)),list(range(4,8)),[6,1,3],[]):
            result=self.action("scope",chapters=selection)
            self.assertEqual(result["selectedChapters"],sorted(selection))
            self.assertEqual(result["totals"]["lessons"],0)
        self.assertTrue(result["emptyScope"])
        with self.assertRaisesRegex(ValueError,"empty_chapter_scope"):
            self.action("lesson_start")

    def test_parked_run_and_grades_survive_scope_switch_and_reconnect(self):
        self.action("scope",chapters=[3])
        start=self.action("lesson_start")
        self.answer()
        paused=self.action("pause")
        identity=paused["lesson"]["runId"]
        at=paused["lesson"]["at"]
        changed=self.action("scope",chapters=[1,6])
        self.assertIsNone(changed["lesson"])
        self.assertEqual(changed["parkedChapters"],[3])
        self.assertEqual(changed["totals"]["answers"],paused["totals"]["answers"])
        self.assertEqual(changed["totals"]["lessons"],0)
        self.action("lesson_start"); self.answer(); self.action("pause")
        restored=self.action("scope",chapters=[3,6])
        self.assertEqual(restored["lastReceipt"]["runId"],identity)
        self.assertEqual(restored["lesson"]["runId"],identity)
        self.assertEqual(restored["lesson"]["at"],at)
        self.assertTrue(restored["lesson"]["paused"])
        self.assertEqual(self.read()["lesson"],restored["lesson"])
        self.assertEqual(self.read("other")["position"],0)
        with server.conn() as db:
            count=db.execute("SELECT COUNT(*) FROM attempts WHERE user_id=?",(self.uid,)).fetchone()[0]
        self.assertEqual(count,2)
        self.assertEqual(start["lesson"]["lang"],restored["lesson"]["lang"])

    def test_current_included_run_keeps_identity(self):
        self.action("scope",chapters=[3]); original=self.action("lesson_start")["lesson"]
        changed=self.action("scope",chapters=[1,3,6])
        self.assertEqual(changed["lesson"]["runId"],original["runId"])
        self.assertEqual(changed["position"],16)

    def test_selected_round_completion_and_final_chapter(self):
        self.action("scope",chapters=[3,6])
        # Play actual catalog through both complete chapter rounds.
        visited=[]
        for _ in range(500):
            view=self.read()
            if view["finished"]:break
            if view["roundReady"]:
                self.assertEqual(view["roundStats"]["chapter"],3)
                self.action("continue_round");continue
            if not view["lesson"]:
                view=self.action("lesson_start");visited.append(view["lesson"]["chapter"])
            self.answer()
        else:self.fail("selected chapter path did not finish")
        self.assertEqual(visited,[3]*8+[6]*8)
        self.assertEqual(view["totals"]["lessons"],16)
        self.assertEqual(view["roundStats"]["chapter"],6)
        self.assertEqual(self.action("scope",chapters=[3])["totals"],view["totals"])

    def test_sparse_single_chapter_never_blocks_or_awards_missing_lessons(self):
        self.action("scope",chapters=[5])
        for _ in range(250):
            view=self.read()
            if view["finished"]:break
            if not view["lesson"]:
                view=self.action("lesson_start")
            if view["lesson"]:self.answer()
        else:self.fail("sparse chapter is blocked")
        self.assertTrue(view["unavailableLessons"])
        self.assertLess(view["totals"]["lessons"],8)
        with server.conn() as db:
            state,_,_=board._load(db,self.uid)
        completed={x["index"] for x in state["lessons"]}
        self.assertFalse(completed.intersection(state["unavailableLessons"]))
        self.action("scope",chapters=list(range(1,6)))
        self.assertEqual(self.read()["unavailableLessons"],[])

    def test_real_catalog_never_uses_unselected_chapters(self):
        for selected in ([3],[1,3,6],list(range(4,8))):
            for chapter in selected:
                for family in board.FAMILIES:
                    with self.subTest(selected=selected,chapter=chapter,family=family):
                        state=copy.deepcopy(board.DEFAULT)
                        state.update(selectedChapters=selected,chapterLimit=max(selected),
                                     position=(chapter-1)*8+board.FAMILIES.index(family))
                        lesson=board._build_lesson(state,self.uid,"ru",*server._board_materials())
                        self.assertTrue(lesson["items"])
                        for q in lesson["items"]:
                            if q["kind"]=="lexicon":continue # matched by scoped authored Greek word
                            self.assertIn(q["chapter"],selected)
                            self.assertLessEqual(q["chapter"],chapter)

if __name__ == "__main__":unittest.main()
