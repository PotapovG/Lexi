#!/usr/bin/env python3
"""Real curriculum prerequisites with synthetic learner state and original examples."""
from __future__ import annotations
import copy
from pathlib import Path
import sys
import unicodedata
import unittest
from uuid import uuid4
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import board_course as board
import chapter_scope
import grammar2_cards as grammar
import grammar_scope_guard as guard
import pedagogy_rules
import mixed_review_cards as scenarios
import server
import verb_gamma_cards as gamma
import weak_practice as weak
from test_learning_reliability import IsolatedDatabase

FAMILY_IDS={f"g2261021_{number:03d}" for number in range(509,514)}
LANGS={"ru","en","zh","ar","es","pt"}


def card(text,kind="sentence",chapter=3,**fields):
    return dict(id="synthetic",kind=kind,chapter=chapter,gr=text,**fields)


def pool(chapters,skill="grammar"):
    state=weak._initial()
    state.update(skill=skill,selectedSkills=[skill],selectedChapters=chapters)
    return weak._pool(state,server._board_materials())


class PrerequisiteRules(unittest.TestCase):
    def test_noun_and_name_genitives_are_deferred_in_every_text_kind(self):
        examples=(
            "Ο Νίκος είναι ο αδελφός της Μαρίας.",
            "Το σπίτι του φίλου μου είναι μικρό.",
            "Το σπίτι της φίλης μου είναι μικρό.",
            "Το βιβλίο της Ελένης είναι εδώ.",
            "Τα ονόματα των παιδιών είναι εδώ.",
            "Η διεύθυνση του μαγαζιού είναι εδώ.",
        )
        for text in examples:
            for kind in ("sentence","phrase","order","grammar","listening","dialogue"):
                with self.subTest(text=text,kind=kind):
                    sample=card(text,kind=kind)
                    if kind=="dialogue":sample["lines"]=[text]
                    self.assertTrue(guard.requires_noun_genitive(sample))
                    self.assertGreaterEqual(guard.milestone(sample),11)
        normalized=card(unicodedata.normalize("NFD",examples[0]))
        self.assertTrue(guard.requires_noun_genitive(normalized))

    def test_cloze_answer_is_inserted_before_prerequisite_check(self):
        examples=(
            card("Ο Νίκος είναι ο αδελφός ___ Μαρίας.",kind="grammar",correct="της"),
            card("Ο Νίκος είναι ο αδελφός της ___.",kind="grammar",correct="Μαρίας"),
            card("Το σπίτι ___ φίλου μου.",kind="grammar",correct="του"),
        )
        for sample in examples:
            with self.subTest(sample=sample["gr"]):
                self.assertNotIn("___",guard.completed_greek(sample))
                self.assertEqual(guard.milestone(sample),11)
        # Wrong options must not push an otherwise elementary question later.
        sample=card("___ Μαρία είναι εδώ.",kind="grammar",correct="Η",
                    options=["Η","της","του","των"])
        self.assertFalse(guard.requires_noun_genitive(sample))
        self.assertEqual(guard.milestone(sample),3)

    def test_clitics_and_accusatives_are_not_mistaken_for_noun_genitives(self):
        for text in (
            "Ο αδελφός της είναι εδώ.", "Ο αδελφός της.",
            "Της αρέσει το βιβλίο.", "Δεν της αρέσουν τα παπούτσια.",
            "Της μιλάς;", "Του μιλάω.", "Η γυναίκα του είναι γιατρός.",
            "Το τηλέφωνό της είναι εδώ.", "Βλέπω τη Μαρία.",
        ):
            with self.subTest(text=text):
                self.assertFalse(guard.requires_noun_genitive(card(text)))
        sample=card("Ο αδελφός ___.",kind="grammar",correct="της")
        self.assertFalse(guard.requires_noun_genitive(sample))

    def test_fixed_polite_shopping_request_is_available_from_chapter_eight(self):
        for text in ("Θα ήθελα ένα νερό, παρακαλώ.",
                     "ΘΑ ήθελα δύο εισιτήρια.",
                     "Θα  ήθελα μισό κιλό τυρί."):
            with self.subTest(text=text):
                sample=card(text,chapter=7)
                tagged=pedagogy_rules.tag(copy.deepcopy(sample))
                self.assertEqual(guard.milestone(sample),8)
                self.assertEqual(tagged["curriculum_ready_unit"],8)
                self.assertIn("polite_shopping_request",tagged["grammar_tags"])
                self.assertNotIn("future_tense",tagged["grammar_tags"])
                self.assertEqual(guard.filter_ready([sample],7)[0],[])
                self.assertEqual(guard.filter_ready([sample],8)[0],[sample])
        cloze=card("Θα ___ δύο χυμούς.",kind="grammar",chapter=8,
                   correct="ήθελα")
        self.assertEqual(guard.milestone(cloze),8)

    def test_polite_chunk_does_not_open_future_or_subjunctive_grammar(self):
        examples=(
            ("Θα πάρω δύο χυμούς.",14),
            ("Θα ήθελες ένα νερό;",14),
            ("Θα ήθελα έναν καφέ και θα πάρω ένα νερό.",14),
            ("Θα ήθελα να πληρώσω.",16),
            ("Θα ήθελα το βιβλίο της Μαρίας.",11),
        )
        for text,required in examples:
            with self.subTest(text=text):
                sample=card(text,chapter=8)
                self.assertEqual(guard.milestone(sample),required)
                self.assertFalse(guard.filter_ready([sample],9)[0])
                if required in (14,16):
                    tagged=pedagogy_rules.tag(copy.deepcopy(sample))
                    self.assertGreaterEqual(tagged["curriculum_ready_unit"],required)

    def test_routing_copies_without_mutating_sources_or_grading_fields(self):
        source=[
            card("Ο Νίκος είναι ο αδελφός ___ Μαρίας.",kind="grammar",
                 correct="της",options=["της","τη"],scenarioId="synthetic-scene"),
            dict(card("Η Μαρία ___ εδώ.",kind="grammar",correct="είναι",
                      scenarioId="synthetic-scene"),id="synthetic-second"),
            dict(card("Ο αδελφός μου είναι εδώ."),id="safe"),
        ]
        before=copy.deepcopy(source)
        result=guard.align_prerequisites(source)
        self.assertEqual(source,before)
        self.assertEqual([x["id"] for x in result],[x["id"] for x in source])
        self.assertEqual([x["chapter"] for x in result],[11,11,3])
        for old,new in zip(source,result):
            for field in ("gr","correct","options","scenarioId"):
                self.assertEqual(old.get(field),new.get(field))
        self.assertIsNot(result[0],source[0])
        self.assertEqual(result[0]["curriculum_original_chapter"],3)

    def test_chapter_metadata_has_twenty_localized_learning_scopes(self):
        catalog=chapter_scope.catalog()
        self.assertEqual([c["id"] for c in catalog],list(range(1,21)))
        for item in catalog:
            self.assertTrue(item["title"])
            self.assertEqual(set(item["names"]),LANGS)
            self.assertEqual(set(item["topics"]),LANGS)
            self.assertTrue(all(item["names"].values()))
            self.assertTrue(all(item["topics"].values()))
            self.assertEqual(item["en"],item["names"]["en"])
            self.assertLessEqual(*item["pages"])
        self.assertNotEqual(catalog[2]["names"]["ru"],catalog[8]["names"]["ru"])
        self.assertIn("цвет",catalog[8]["topics"]["ru"].lower())
        self.assertIn("родительн",catalog[10]["topics"]["ru"].lower())


class RealCurriculumPrerequisites(IsolatedDatabase):
    def test_original_scenario_and_gamma_modules_keep_historical_data(self):
        originals={c["id"]:c for c in scenarios.CARDS if c["id"] in FAMILY_IDS}
        self.assertEqual(set(originals),FAMILY_IDS)
        self.assertEqual({c["chapter"] for c in originals.values()},{3})
        self.assertEqual(originals["g2261021_510"]["correct"],"της")
        for identifier,original in originals.items():
            routed=grammar.BY_ID[identifier]
            self.assertEqual(routed["chapter"],11)
            self.assertEqual(routed["unit"],11)
            self.assertEqual(routed["curriculum_original_chapter"],3)
            self.assertIsNot(routed,original)
            for field in ("gr","prompt","correct","options","acceptedForms","scenarioId","scenarioStep"):
                self.assertEqual(routed.get(field),original.get(field))
        moved_gamma=[c for c in gamma.CARDS if grammar.BY_ID[c["id"]]["chapter"]==11]
        self.assertEqual(len(moved_gamma),4)
        self.assertTrue(all(c["chapter"]==9 for c in moved_gamma))
        self.assertTrue(all(grammar.BY_ID[c["id"]]["correct"]==c["correct"]
                            for c in moved_gamma))

    def test_no_scenario_member_enters_early_guided_or_weak_grammar(self):
        materials=server._board_materials()
        for maximum in range(1,11):
            with self.subTest(maximum=maximum):
                chapters=list(range(1,maximum+1))
                eligible=board._candidates("grammar",maximum,materials[0],
                                            materials[3],materials[4])
                self.assertFalse(FAMILY_IDS & {c["id"] for c in eligible})
                weak_pool,scoped=pool(chapters)
                self.assertFalse(FAMILY_IDS & {c["id"] for c in weak_pool})
                self.assertFalse(any(guard.requires_noun_genitive(c)
                                     for c in scoped))

    def test_real_early_lesson_generation_does_not_restore_filtered_scenario(self):
        for chapter in (3,4,8,9,10):
            with self.subTest(chapter=chapter):
                state=copy.deepcopy(board.DEFAULT)
                state.update(chapterLimit=chapter,selectedChapters=list(range(1,chapter+1)),
                             position=(chapter-1)*8+board.FAMILIES.index("grammar"))
                lesson=board._build_lesson(state,self.uid,"ru",*server._board_materials())
                self.assertTrue(lesson["items"])
                self.assertFalse(FAMILY_IDS & {q["id"] for q in lesson["items"]})

    def test_same_complete_scenario_is_available_at_chapter_eleven(self):
        weak_pool,scoped=pool([11])
        self.assertTrue(FAMILY_IDS <= {c["id"] for c in weak_pool})
        state=copy.deepcopy(board.DEFAULT)
        state.update(chapterLimit=11,selectedChapters=[11],
                     position=10*8+board.FAMILIES.index("grammar"))
        lesson=board._build_lesson(state,self.uid,"ru",*server._board_materials())
        family=[q for q in lesson["items"] if q["id"] in FAMILY_IDS]
        self.assertEqual([q["id"] for q in family],
                         [f"g2261021_{number:03d}" for number in range(509,514)])
        self.assertTrue(all(q["chapter"]==11 for q in family))
        target=next(p for p in weak_pool if p["id"]=="g2261021_510")
        question,=weak._questions(target,scoped,self.uid,0,0,"ru",server._board_materials())
        self.assertEqual(question["id"],"g2261021_510")
        self.assertEqual(question["direction"],"grammar_fill")
        self.assertEqual(server.shape(server.book_or_audio_card(question["id"]),
                                      question["direction"],"ru")[1],"της")

    def test_legacy_answer_key_still_scores_to_the_same_progress_namespace(self):
        identifier="g2261021_510"
        source=next(c for c in scenarios.CARDS if c["id"]==identifier)
        server.mark(self.uid,dict(id=identifier,direction="grammar_fill",
                                 lang="ru",selected=source["correct"]))
        with server.conn() as db:
            rows=db.execute(
                "SELECT card_key,attempts,correct FROM progress WHERE user_id=? AND card_key LIKE ?",
                (self.uid,identifier+":%")).fetchall()
        self.assertTrue(rows)
        self.assertTrue(all(r["card_key"].startswith(identifier+":") for r in rows))
        self.assertEqual(sum(r["attempts"] for r in rows),1)
        self.assertEqual(sum(r["correct"] for r in rows),1)

    def test_plural_article_answers_are_only_available_from_chapter_eight(self):
        identifiers={"g2261021_005","g2261021_006"}
        before,_=pool([4])
        after,_=pool([8])
        self.assertFalse(identifiers & {c["id"] for c in before})
        self.assertTrue(identifiers <= {c["id"] for c in after})
        self.assertEqual(grammar.BY_ID["g2261021_005"]["correct"],"τα")
        self.assertEqual(grammar.BY_ID["g2261021_006"]["correct"],"τις")



class WeakPrerequisiteMigration(IsolatedDatabase):
    def read(self):
        with server.conn() as db:
            return server.board_read(db,self.uid,"ru","weak")

    def write(self,body):
        with server.conn() as db:
            return server.board_write(db,self.uid,body,"weak")

    def saved(self):
        with server.conn() as db:
            return weak._load(db,self.uid)

    def save(self,state,revision):
        with server.conn() as db:
            weak.tracks._save(db,self.uid,"weak","shared",state,revision)
        return revision+1

    def seed(self,version=2):
        """A pre-fix question snapshot, without any real learner records."""
        state=weak._initial()
        chapters=list(range(1,11))
        state.update(skill="grammar",selectedSkills=["grammar"],selectedChapters=chapters)
        source={c["id"]:c for c in scenarios.CARDS}
        items=[]
        for slot,number in enumerate((510,509,511)):
            original=source[f"g2261021_{number:03d}"]
            item=dict(id=original["id"],type="quiz",card=original,chapter=3,skill="grammar")
            question,=weak._questions(item,list(source.values()),self.uid,1,slot,"ru",
                                     server._board_materials())
            question.update(cardIndex=slot,practiceSkill="grammar",review=False)
            items.append(question)
        stamp=board._stamp()
        current=dict(index=1,runId="synthetic-frozen-run",name="grammar",family="grammar",
                     chapter=10,selectedSkills=["grammar"],selectedChapters=chapters[:],
                     lang="ru",items=items,at=0,attempts=0,errors=0,correct=0,skips=0,
                     activeSeconds=0,startedAt=stamp,lastAt=stamp,paused=False,
                     generatorVersion=version,repeat=False)
        context=weak._context(state)
        context.update(seen=["synthetic-prior-seen"]+[q["id"] for q in items],
                       cycle=2,active=current)
        state["results"]=[dict(index=0,runId="synthetic-completed",context=weak._key(state),
                               attempts=2,errors=0,correct=2,total=2)]
        state["backlog"]={"grammar:synthetic-prior-error":
                          dict(id="synthetic-prior-error",errors=1,due=True,chapter=3)}
        return copy.deepcopy(state),self.save(state,0)

    def test_cold_weak_get_initializes_capabilities_before_migration_write_lock(self):
        _,revision=self.seed()
        with patch.object(server,"_lexi_ai_engine",None,create=True):
            try:
                view=self.read()
                self.assertIsNone(view["lesson"])
                self.assertEqual(view["revision"],revision+1)
                self.assertIsNotNone(server._lexi_ai_engine)
                self.assertNotIn("speech",view["skills"])
                self.assertEqual(self.read()["revision"],revision+1)
            finally:
                if server._lexi_ai_engine:
                    server._lexi_ai_engine.close()

    def test_reload_discards_only_unanswered_old_contexts_and_persists_once(self):
        state,revision=self.seed()
        current=weak.active(state)
        self.assertEqual(current["items"][0]["id"],"g2261021_510")
        state["contexts"]["grammar:3"]=copy.deepcopy(weak._context(state))
        state["contexts"]["grammar:4"]=copy.deepcopy(weak._context(state))
        state["contexts"]["grammar:4"]["active"].update(at=1,attempts=1,correct=1)
        state["contexts"]["grammar:11"]=copy.deepcopy(weak._context(state))
        state["contexts"]["grammar:11"]["active"]["generatorVersion"]=3
        revision=self.save(state,revision)
        expected=copy.deepcopy(state)
        expected["contexts"][weak._key(state)]["active"]=None
        expected["contexts"]["grammar:3"]["active"]=None

        view=self.read()
        self.assertIsNone(view["lesson"])
        self.assertEqual(view["revision"],revision+1)
        stored,stored_revision=self.saved()
        self.assertEqual(stored,expected)
        self.assertEqual(stored_revision,revision+1)
        self.assertEqual(self.read()["revision"],stored_revision)

        started=self.write(dict(action="lesson_start",revision=stored_revision,
                                requestId=str(uuid4()),lang="ru"))
        self.assertIsNotNone(started["lesson"])
        stored,_=self.saved()
        self.assertEqual(weak.active(stored)["generatorVersion"],3)
        self.assertFalse(FAMILY_IDS & {q["id"] for q in weak.active(stored)["items"]})
        previous_seen=weak._context(state)["seen"]
        self.assertEqual(weak._context(stored)["seen"][:len(previous_seen)],previous_seen)
        self.assertEqual(stored["results"],state["results"])
        self.assertEqual(stored["backlog"],state["backlog"])

    def test_direct_start_migrates_in_one_revision_and_receipt_replay_is_idempotent(self):
        original,revision=self.seed()
        stale=dict(action="lesson_start",revision=revision-1,
                   requestId=str(uuid4()),lang="ru")
        with self.assertRaisesRegex(ValueError,"stale_track"):
            self.write(stale)
        self.assertEqual(self.saved(),(original,revision))

        body=dict(stale,revision=revision,requestId=str(uuid4()))
        started=self.write(body)
        self.assertEqual(started["revision"],revision+1)
        stored,new_revision=self.saved()
        self.assertEqual(new_revision,revision+1)
        self.assertEqual(weak.active(stored)["generatorVersion"],3)
        self.assertFalse(FAMILY_IDS & {q["id"] for q in weak.active(stored)["items"]})
        replayed=self.write(body)
        self.assertTrue(replayed["replayed"])
        self.assertEqual(replayed["revision"],new_revision)
        self.assertEqual(replayed["lesson"]["runId"],started["lesson"]["runId"])
        self.assertEqual(self.saved(),(stored,new_revision))

    def test_answered_legacy_run_grade_and_pending_receipt_are_unchanged(self):
        # Create a genuine historical grade/receipt, then emulate a saved v2 run.
        state,revision=self.seed(version=3)
        original=weak.active(state)
        body=dict(action="answer",revision=revision,requestId=str(uuid4()),lang="ru",
                  questionId="g2261021_510",lessonIndex=original["index"],selected="της")
        answer=self.write(body)
        self.assertTrue(answer["feedback"]["correct"])
        state,revision=self.saved()
        weak.active(state)["generatorVersion"]=2
        revision=self.save(state,revision)
        frozen=copy.deepcopy(state)

        view=self.read()
        self.assertEqual(view["revision"],revision)
        self.assertEqual(view["lesson"]["runId"],original["runId"])
        self.assertEqual(view["lesson"]["at"],1)
        self.assertEqual(view["lesson"]["attempts"],1)
        self.assertEqual(view["lastReceipt"]["requestId"],body["requestId"])
        self.assertEqual(self.saved(),(frozen,revision))
        replayed=self.write(body)
        self.assertTrue(replayed["replayed"])
        self.assertEqual(replayed["feedback"],answer["feedback"])
        self.assertEqual(replayed["lesson"]["at"],1)
        self.assertEqual(self.saved(),(frozen,revision))
        with server.conn() as db:
            count=db.execute("SELECT SUM(attempts) FROM progress WHERE user_id=?",
                             (self.uid,)).fetchone()[0]
        self.assertEqual(count,1)

    def test_answer_from_a_stale_unanswered_snapshot_cannot_create_a_grade(self):
        state,revision=self.seed()
        body=dict(action="answer",revision=revision,requestId=str(uuid4()),lang="ru",
                  questionId="g2261021_510",lessonIndex=weak.active(state)["index"],selected="της")
        with self.assertRaisesRegex(ValueError,"no_active_lesson"):
            self.write(body)
        self.assertEqual(self.saved(),(state,revision))
        with server.conn() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM progress WHERE user_id=?",
                                        (self.uid,)).fetchone()[0],0)
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM learning_action_receipts WHERE user_id=? AND namespace='weak'",
                (self.uid,)).fetchone()[0],0)
        self.assertIsNone(self.read()["lesson"])


if __name__=="__main__":unittest.main()
