#!/usr/bin/env python3
"""Parent vocabulary equivalence: real scorers, stored choices and strict boundaries."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_learning_reliability import IsolatedDatabase
import accepted_glosses as glosses
import board_course as board
import distractor_quality as distractors
import lexical_overlap as overlap
import personalized
import server
import study_tracks as tracks
import vocab_lessons as vocab
import weak_practice as weak

LANGS = ("ru", "en", "zh", "ar", "es", "pt")
REVIEWED = ("ru", "en", "zh", "es", "pt")
PAIRS = (("w083", "w085"), ("w084", "w086"))
PARENTS = tuple(cid for pair in PAIRS for cid in pair)


class ParentEquivalents(IsolatedDatabase):
    def counterpart(self, cid):
        return next(other for a, b in PAIRS for source, other in ((a, b), (b, a))
                    if source == cid)

    def word(self, card):
        return next(w for w in vocab.VOCAB if w["gr"] == card["gr"])

    def assert_feedback(self, result, source, other, selected, expected):
        self.assertTrue(result["correct"])
        self.assertEqual(result["answer"], selected)
        self.assertEqual(result["preferredAnswer"], expected)
        self.assertTrue(result["acceptedVariant"])
        self.assertTrue(result["lexicalEquivalent"])
        self.assertIn(source["gr"], result["explanation"])
        self.assertIn(other["gr"], result["explanation"])

    def test_four_canonical_targets_and_bidirectional_scoring(self):
        expected = {
            "w083": ("ο πατέρας", "отец"),
            "w084": ("η μητέρα", "мать"),
            "w085": ("ο μπαμπάς", "папа"),
            "w086": ("η μαμά", "мама"),
        }
        original = {cid: copy.deepcopy(server.BY_ID[cid]) for cid in PARENTS}
        for cid in PARENTS:
            source, other = server.BY_ID[cid], server.BY_ID[self.counterpart(cid)]
            self.assertEqual((source["gr"], source["ru"]), expected[cid])
            word = self.word(source)
            personal = personalized.to_card(word)
            for lang in REVIEWED:
                for direction, vd, field in (("ru-gr", "target-gr", "gr"),
                                              ("gr-ru", "gr-target", lang)):
                    with self.subTest(card=cid, lang=lang, direction=direction):
                        selected, canonical = other[field], source[field]
                        result = server.mark(self.uid, dict(id=cid, direction=direction,
                                                            lang=lang, selected=selected))
                        self.assert_feedback(result, source, other, selected, canonical)
                        self.assertIn(selected, result["acceptedAnswers"])
                        self.assertIn(selected, glosses.accepted(personal, direction, lang, canonical))
                        with server.conn() as db:
                            result = vocab.answer(db, self.uid, dict(id=word["id"],
                                direction=vd, lang=lang, selected=selected))
                        self.assert_feedback(result, source, other, selected, canonical)
                        self.assertIn(selected, result["acceptedAnswers"])
        self.assertEqual({cid: server.BY_ID[cid] for cid in PARENTS}, original)

    def test_new_choices_do_not_offer_an_equivalent_as_wrong(self):
        cards = server.PRACTICE_ALL
        words = [self.word(server.BY_ID[cid]) for cid in PARENTS]
        for cid in PARENTS:
            source, other = server.BY_ID[cid], server.BY_ID[self.counterpart(cid)]
            for lang in LANGS:
                for direction, field in (("gr-ru", lang), ("ru-gr", "gr")):
                    with self.subTest(card=cid, lang=lang, direction=direction):
                        choices, _ = server.generate_options(source, direction, source[field], lang)
                        self.assertIn(source[field], choices)
                        self.assertNotIn(other[field], choices)
                        q = board._as_question(source, self.uid, 16, 0, lang,
                            server.format_question, lambda text: None, 3, cards, direction)
                        self.assertNotIn(other[field], q["choices"])
                        self.assertNotIn("acceptedAnswers", q)
                word = self.word(source)
                q = board._lexicon(words, self.uid, 17, 0, lang, lambda text: None,
                    set(), {w["gr"] for w in words}, fixed_id=word["id"])
                self.assertIsNotNone(q)
                self.assertNotIn(other[lang], q["choices"])
                self.assertNotIn(other[lang], tracks._options(word, lang, 0))
            heard = dict(source, id="listen_" + cid, kind="listening",
                         sourceId=cid, sourceKind="word")
            counterpart = dict(other, id="listen_" + other["id"], kind="listening",
                               sourceId=other["id"], sourceKind="word")
            self.assertTrue(distractors.same_sense_or_variant(heard, counterpart))
        # Pin the real vocabulary lesson batch, including both exercise directions.
        for lang in LANGS:
            uid = self.uid + "-batch-" + lang
            with server.conn() as db:
                db.execute("INSERT INTO vocab_batches(user_id,scope,words_json,created_at) VALUES(?,?,?,?)",
                           (uid, "all:A1", json.dumps([w["id"] for w in words]), "2026-12-08"))
                lesson = vocab.lesson(db, uid, "all", "A1", lang)
            self.assertEqual(len(lesson["words"]), 4)
            for q in lesson["words"]:
                source = next(server.BY_ID[cid] for cid in PARENTS if server.BY_ID[cid]["gr"] == q["gr"])
                other = server.BY_ID[self.counterpart(source["id"])]
                field = lang if q["direction"] == "gr-target" else "gr"
                self.assertNotIn(other[field], q["choices"])

    def test_identity_sense_register_and_grammar_boundaries(self):
        source, other = server.BY_ID["w085"], server.BY_ID["w083"]
        for updates in (
            {"id": "cm03_9999"}, {"kind": "phrase"}, {"kind": "grammar"},
            {"kind": "article"}, {"en": "Father (religious)"},
            {"ru": "папа (разговорное слово)"}, {"context": "religious"},
            {"requiredRegister": "formal"}, {"contextless": False},
            {"es": "padre (formal)"},
        ):
            changed = dict(source, **updates)
            lang = "es" if "es" in updates else "ru"
            self.assertEqual(overlap.alternatives(changed, "ru-gr", lang), [], updates)
        for direction in ("sg-pl", "pl-sg", "conjugate", "grammar_fill", "fill", "dictation"):
            self.assertNotIn(other["gr"], overlap.alternatives(source, direction, "ru"))
        for selected in ("η πατέρας", "τον πατέρα", "οι πατέρες", "ο πατερας",
                         "η μητέρα", "η μαμά"):
            result = server.mark(self.uid, dict(id="w085", direction="ru-gr",
                                                lang="ru", selected=selected))
            self.assertFalse(result["correct"], selected)
            self.assertFalse(result.get("lexicalEquivalent", False), selected)
        # Existing Arabic dad/mum glosses contain possession; do not extend that
        # distinction into a new broad synonym rule in either direction.
        for cid in PARENTS:
            source, other = server.BY_ID[cid], server.BY_ID[self.counterpart(cid)]
            self.assertEqual(overlap.alternatives(source, "ru-gr", "ar"), [])
            self.assertEqual(overlap.alternatives(source, "gr-ru", "ar"), [])
            self.assertNotIn(other["gr"], glosses.accepted(source, "ru-gr", "ar", source["gr"]))
            self.assertNotIn(other["ar"], glosses.accepted(source, "gr-ru", "ar", source["ar"]))

    def test_listening_meaning_restores_the_parent_source(self):
        source, other = server.BY_ID["w085"], server.BY_ID["w083"]
        heard = dict(source, id="listen-parent-regression", kind="listening",
                     sourceId=source["id"], sourceKind="word")
        # No audio provider or WAV is required to exercise the scoring branch.
        with patch.object(server, "book_or_audio_card", return_value=heard), \
             patch.object(server, "LISTENING_ENABLED", True):
            result = server.mark(self.uid, dict(id=heard["id"], direction="listen",
                                                lang="ru", selected=other["ru"]))
        self.assert_feedback(result, source, other, other["ru"], source["ru"])
        self.assertIn(other["ru"], result["acceptedAnswers"])
        self.assertEqual(result["transcript"], source["gr"])

    def action(self, uid, namespace, action, **fields):
        with server.conn() as db:
            view = server.board_read(db, uid, "ru", namespace)
        body = dict(action=action, revision=view["revision"], requestId=str(uuid4()),
                    lang="ru", **fields)
        with server.conn() as db:
            return server.board_write(db, uid, body, namespace)

    def frozen_question(self, uid, namespace, q):
        if namespace == "weak":
            self.action(uid, namespace, "skills", skills=["words"])
        self.action(uid, namespace, "scope", chapters=[3])
        self.action(uid, namespace, "lesson_start")
        with server.conn() as db:
            if namespace == "weak":
                state, revision = weak._load(db, uid)
                current = weak.active(state)
            else:
                state, revision, _ = board._load(db, uid)
                current = state["active"]
            q = dict(q, cardIndex=current["items"][0]["cardIndex"],
                     family=current["items"][0]["family"], review=False)
            if namespace == "weak":
                q["practiceSkill"] = "words"
            current["items"][0] = q
            tracks._save(db, uid, namespace, "shared", state, revision)
        with server.conn() as db:
            return server.board_read(db, uid, "ru", namespace)

    def test_pending_old_choices_and_receipts_in_lessons_and_weak_points(self):
        source, other = server.BY_ID["w085"], server.BY_ID["w083"]
        for namespace in ("board", "weak"):
            uid = self.uid + "-" + namespace
            q = board._as_question(source, uid, 16, 0, "ru",
                server.format_question, lambda text: None, 3, server.PRACTICE_ALL, "ru-gr")
            q["choices"].append(other["gr"])  # Frozen choice served before the fix.
            view = self.frozen_question(uid, namespace, q)
            body = dict(action="answer", revision=view["revision"], requestId=str(uuid4()),
                        lang="ru", questionId=source["id"],
                        lessonIndex=view["lesson"]["index"], selected=other["gr"])
            with server.conn() as db:
                first = server.board_write(db, uid, body, namespace)
            with server.conn() as db:
                replay = server.board_write(db, uid, body, namespace)
                resumed = server.board_read(db, uid, "ru", namespace)
                rows = db.execute("SELECT attempts,correct,miss_debt FROM progress WHERE user_id=?",
                                  (uid,)).fetchall()
            feedback = first["lastReceipt"]["feedback"]
            self.assert_feedback(feedback, source, other, other["gr"], source["gr"])
            self.assertTrue(replay["replayed"])
            self.assertEqual(replay["lastReceipt"]["feedback"], feedback)
            self.assertEqual(resumed["lastReceipt"]["feedback"], feedback)
            self.assertEqual(sum(r["attempts"] for r in rows), 1)
            self.assertEqual(sum(r["correct"] for r in rows), 1)
            self.assertEqual(sum(r["miss_debt"] for r in rows), 0)

    def test_old_lexicon_and_flashcard_choices_are_also_fair(self):
        source, other = server.BY_ID["w085"], server.BY_ID["w083"]
        word, counterpart = self.word(source), self.word(other)
        q = board._lexicon(vocab.VOCAB, self.uid, 17, 0, "ru", lambda text: None,
                           set(), {c["gr"] for c in server.PRACTICE_ALL if c["kind"] == "word"},
                           fixed_id=word["id"])
        q["choices"].append(other["ru"])
        view = self.frozen_question(self.uid, "board", q)
        result = self.action(self.uid, "board", "answer",
            questionId=q["id"], lessonIndex=view["lesson"]["index"], selected=other["ru"])
        self.assert_feedback(result["lastReceipt"]["feedback"], source, other, other["ru"], source["ru"])
        state = {"phase": "quiz", "batch": 0, "at": 0, "mastered": [], "known": [],
                 "queue": [word["id"]], "nextPhase": None, "reviewRound": 0, "misses": 0}
        with server.conn() as db:
            tracks._save(db, self.uid, "anki", "ru", state, 0)
        with server.conn() as db:
            view = tracks.anki_get(db, self.uid, "ru")
        with server.conn() as db:
            result = tracks.anki_action(db, self.uid, "ru", dict(action="answer",
                revision=view["revision"], cardId=word["id"], selected=counterpart["ru"]))
        self.assert_feedback(result["feedback"], source, other, other["ru"], source["ru"])
        self.assertEqual(result["misses"], 0)


if __name__ == "__main__":
    unittest.main()
