"""Meaningful contrast and scope checks over the real catalogue; no learner DB."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import random
import re
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# A catalogue/render audit must never open production or a learner database.
def forbid_db(*args, **kwargs):
    raise AssertionError("This test is catalogue-only; SQLite access is forbidden")
sqlite3.connect = forbid_db

import server
import board_course as board
import distractor_quality as dq
import accepted_glosses
import lexical_overlap

LANGS = ("ru", "en", "zh", "ar", "es", "pt")
assert server.CONTEXTUAL_CHOICE_COUNTS == {"targets": 42, "alternatives": 93}
materials = server._board_materials()
cards, ready = materials[0], materials[3]
checks = 0

for cid, editorial in dq.CONTEXTUAL.items():
    card = server.book_or_audio_card(cid)
    before = deepcopy(card)
    stage = max(card["chapter"], ready(card))
    scoped = [c for c in cards if 1 <= c.get("chapter", 99) <= stage and ready(c) <= stage]
    # The named person cannot identify one answer; nor can simply matching
    # the complete ordered sequence of names/places in the Greek prompt.
    source_anchors = dq.anchors(card["gr"])
    assert all(sorted(dq.anchors(row["gr"])) == sorted(source_anchors) for row in editorial), cid
    assert any(dq.anchors(row["gr"]) == source_anchors for row in editorial), cid
    for lang in LANGS:
        for direction in ("gr-ru", "ru-gr"):
            answer = server.shape(card, direction, lang)[1]
            allowed = accepted_glosses.accepted(card, direction, lang, answer)
            expected = {answer, *(row["gr"] if direction == "ru-gr" else row[lang] for row in editorial)}
            canonical = server.format_question(card, direction, lang)
            lesson = board._as_question(card, "synthetic", 0, 0, lang, server.format_question,
                                        lambda text: None, stage, scoped, direction)
            for question in (canonical, lesson):
                values = question["choices"]
                assert set(values) == expected and 3 <= len(values) <= 4, (cid, lang, direction)
                assert len(set(map(dq.norm, values))) == len(values)
                assert question["id"] == cid and question["direction"] == direction
                assert not question.get("multipleValid"), (cid, "only one visible correct answer")
                assert all(choice == answer or choice not in allowed for choice in values)
                assert all(dq.question_form(choice) == dq.question_form(answer) for choice in values), (cid, lang)
                if "choicesEn" in question:
                    assert len(question["choicesEn"]) == len(values)
            expected_key = cid + ":" + direction + ("" if lang == "ru" else ":" + lang)
            assert server.card_key(card, direction, lang) == expected_key
            checks += 1
    assert card == before, cid

# The exact user-reported issue: source and every displayed answer retain
# Maria/Andreas; only the linguistic relationship differentiates them.
c = server.BY_ID["patk02_001"]
for lang, maria, andreas in (("ru", "Мария", "Андреас"), ("en", "Maria", "Andreas"),
                            ("zh", "玛丽亚", "安德烈亚斯"), ("ar", "ماريا", "أندرياس"),
                            ("es", "María", "Andreas"), ("pt", "Maria", "Andreas")):
    q = board._as_question(c, "synthetic", 8, 0, lang, server.format_question,
                           lambda text: None, 2, cards, "gr-ru")
    assert all(maria in value and andreas in value for value in q["choices"]), lang

# Listening reaches the same bank by sourceId, even in a clean clone without
# provisioned audio assets. No WAV generation or network is needed.
listen = dict(c, id="listen-synthetic", kind="listening", sourceId=c["id"],
              sourceKind="sentence", audioVariants=[dict(file="synthetic.wav", voice="test", style="test")]*2)
for lang in LANGS:
    q = server.format_question(listen, "listen", lang)
    q = board._scoped_quiz_options(q, listen, 2, [listen], "synthetic", 8, 0)
    assert len(q["choices"]) == 4 and c[lang] in q["choices"]

# Catalogue quality regression: a unique question mark and outlier lengths
# no longer reveal the correct translation in the observed examples.
for cid in ("s006", "cm03_0508", "cm03_0001", "cm03_0002", "cm04_0001", "cm04_0002",
            "s011", "cm02_0603", "cm02_0606", "cm02_0501", "cm02_0502"):
    c = server.book_or_audio_card(cid)
    stage = max(c["chapter"], ready(c))
    scoped = [x for x in cards if 1 <= x.get("chapter", 99) <= stage and ready(x) <= stage]
    q = board._scoped_quiz_options(dict(direction="gr-ru", lang="ru"), c, stage, scoped, "synthetic", 0, 0)
    others = [x for x in q["choices"] if x != c["ru"]]
    assert others and any(dq.question_form(x) == dq.question_form(c["ru"]) for x in others), cid
    assert any(dq.comparable_length(c["ru"], x, "ru") for x in others), cid

# Exact same digits remain among plausible wrong statements; future material,
# equal meanings, approved synonyms and duplicate display forms are excluded.
def fixture(cid, gr, ru, en, chapter=2, kind="sentence"):
    return dict(id=cid, gr=gr, ru=ru, en=en, chapter=chapter, kind=kind)
target = fixture("digit_target", "Το λεωφορείο 12 είναι εδώ.", "Автобус 12 здесь.", "Bus 12 is here.")
close = fixture("digit_close", "Το λεωφορείο 12 είναι εκεί.", "Автобус 12 там.", "Bus 12 is there.")
other_digit = fixture("digit_other", "Το λεωφορείο 57 είναι εδώ.", "Автобус 57 здесь.", "Bus 57 is here.")
future = fixture("digit_future", "Το λεωφορείο 12 είναι κοντά.", "Автобус 12 рядом.", "Bus 12 is near.", chapter=14)
pairs = dq.select_pairs(target, [close, other_digit, future], "gr-ru", target["ru"], "ru", 2,
                        random.Random(1), lambda c: c["ru"])
assert {v for v, _ in pairs} == {target["ru"], close["ru"]}

target = fixture("word_target", "ελεύθερος", "холостой / свободный", "single / free (man)", 3, "word")
synonym = fixture("word_alias", "ανύπαντρος", "неженатый", "unmarried (man)", 3, "word")
wrong = fixture("word_wrong", "παντρεμένος", "женатый", "married (man)", 3, "word")
q = board._scoped_quiz_options(dict(direction="gr-ru", lang="ru"), target, 3,
                              [target, synonym, wrong], "synthetic", 0, 0)
assert synonym["ru"] not in q["choices"] and set(q["choices"]) == {target["ru"], wrong["ru"]}
# The secondary lexicon renderer uses the same semantic exclusion.
for word in (target, synonym, wrong):
    word["topics"] = ["test"]
q = board._lexicon([target, synonym, wrong], "synthetic", 16, 0, "ru", lambda text: None,
                   set(), {target["gr"], synonym["gr"], wrong["gr"]}, fixed_id=target["id"])
assert q and synonym["ru"] not in q["choices"]

# Audio cards retain the original word identity and kind for synonym guards.
# The accepted unmarried/single counterpart must not become a wrong choice.
listens = [dict(word, id="listen_" + word["id"], sourceId=word["id"],
                sourceKind="word", kind="listening") for word in (target, synonym, wrong)]
q = board._scoped_quiz_options(dict(direction="listen", lang="ru"), listens[0], 3,
                              listens, "synthetic", 0, 0)
assert synonym["ru"] not in q["choices"] and set(q["choices"]) == {target["ru"], wrong["ru"]}
assert dq.same_sense_or_variant(listens[0], listens[1])
# A distinct approved source gloss remains valid when displayed for listening.
c = server.BY_ID["w003"]
heard = dict(c, id="listen_w003", sourceId=c["id"], sourceKind="word", kind="listening")
heard_wrong = dict(listens[2], chapter=c["chapter"])
q = board._scoped_quiz_options(dict(direction="listen", lang="ru"), heard, c["chapter"],
                              [heard, heard_wrong], "synthetic", 0, 0)
source_aliases = accepted_glosses.accepted(c, "gr-ru", "ru", c["ru"])
assert any(value != c["ru"] and value in source_aliases for value in q["choices"])
assert q.get("multipleValid")
# The compatibility quiz/listening renderer must display the same honest hint
# before the board can replace its options.
heard["audioVariants"] = [dict(file="synthetic.wav", voice="test", style="test")]*2
previous_listening = server.LISTEN_CARDS
try:
    server.LISTEN_CARDS = [heard, heard_wrong]
    q = server.format_question(heard, "listen", "ru")
    assert any(value != c["ru"] and value in source_aliases for value in q["choices"])
    assert q.get("multipleValid")
finally:
    server.LISTEN_CARDS = previous_listening

# Lexicon has a separate historical exact-translation grader. It may filter
# approved aliases as ambiguous decoys but must not offer them as correct.
lex_wrong = dict(wrong, chapter=c["chapter"])
lex_alias = dict(lex_wrong, id="lex_alias", gr="καλησπέρα", ru=source_aliases[1], en="different fixture gloss")
q = board._lexicon([c, lex_wrong, lex_alias], "synthetic", 0, 0, "ru", lambda text: None,
                   set(), {c["gr"], lex_wrong["gr"], lex_alias["gr"]}, fixed_id=c["id"])
assert q and set(q["choices"]) == {c["ru"], lex_wrong["ru"]}
assert not (set(q["choices"]) - {c["ru"]}).intersection(source_aliases)

# Negative-chapter atlas rows cannot leak into a positive book chapter even
# as fallback. Negative-chapter source targets retain their peer pool.
early = fixture("early", "Το σπίτι είναι εδώ.", "Дом здесь.", "The house is here.")
close = fixture("early_close", "Το σπίτι είναι εκεί.", "Дом там.", "The house is there.")
negative = fixture("atlas_negative", "Το σπίτι είναι κοντά.", "Дом рядом.", "The house is near.", -1)
pairs = dq.select_pairs(early, [close, negative], "gr-ru", early["ru"], "ru", 2,
                        random.Random(1), lambda c: c["ru"])
assert {v for v, _ in pairs} == {early["ru"], close["ru"]}
negative_target = dict(early, chapter=-1)
pairs = dq.select_pairs(negative_target, [negative], "gr-ru", negative_target["ru"], "ru", 0,
                        random.Random(1), lambda c: c["ru"])
assert {v for v, _ in pairs} == {negative_target["ru"], negative["ru"]}

# Visible alternate answers still use the existing accepted-answer contract;
# the multi-answer hint is based on actual displayed choices.
c = server.BY_ID["w003"]
q = server.format_question(c, "gr-ru", "ru")
assert q.get("multipleValid")
assert sum(accepted_glosses.is_accepted(c, "gr-ru", "ru", value, c["ru"])
           for value in q["choices"]) > 1

# Real kind/direction coverage guards compatibility renderers that keep their
# own grammar, ordering, stress or morphology-specific answer mechanisms.
directions = {
    "plural": ("sg-pl", "pl-sg"), "verb": ("conjugate", "translate"),
    "dialogue": ("gap0",), "grammar": ("grammar_fill",), "article": ("fill",),
    "order": ("arrange",), "accent": ("accent",), "syllable": ("stress_syllable",),
    "enclitic": ("stress_enclitic",), "clock": ("read",)
}
covered = Counter()
for kind in sorted({c["kind"] for c in server.PRACTICE_ALL}):
    c = next(c for c in server.PRACTICE_ALL if c["kind"] == kind)
    for lang in LANGS:
        for direction in directions.get(kind, ("gr-ru", "ru-gr")):
            q = server.format_question(c, direction, lang)
            assert q["id"] == c["id"] and q["kind"] == kind
            if q.get("choices"):
                assert 2 <= len(q["choices"]) <= 8
                assert len(set(map(dq.norm, q["choices"]))) == len(q["choices"])
                assert server.shape(c, direction, lang)[1] in q["choices"]
            covered[kind] += 1

print("PASS", checks, "six-locale bidirectional contextual banks; 42 targets / 93 contrasts")
print("PASS actual lesson, Weak Points renderer, listening, lexicon, synonym/scope/number guards; immutable IDs/answers")
print("PASS kind/direction render coverage", dict(covered))
