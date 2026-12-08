#!/usr/bin/env python3
"""Productive Γ1/Γ2 practice: morphology, grading, localization and no answer leaks.

No network, provider calls, learner database or audio generation. Run with the
repo read-only in a disposable harness container; all state lives in /tmp.
"""
import json
import re
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path

import cloze_meanings
import grammar2_cards
import server
import verb_gamma_cards as gamma

EXPECTED = {
    "έρχομαι": ("έρχομαι", "έρχεσαι", "έρχεται", "ερχόμαστε", "έρχεστε", "έρχονται"),
    "χρειάζομαι": ("χρειάζομαι", "χρειάζεσαι", "χρειάζεται", "χρειαζόμαστε", "χρειάζεστε", "χρειάζονται"),
    "ντύνομαι": ("ντύνομαι", "ντύνεσαι", "ντύνεται", "ντυνόμαστε", "ντύνεστε", "ντύνονται"),
    "σηκώνομαι": ("σηκώνομαι", "σηκώνεσαι", "σηκώνεται", "σηκωνόμαστε", "σηκώνεστε", "σηκώνονται"),
    "πλένομαι": ("πλένομαι", "πλένεσαι", "πλένεται", "πλενόμαστε", "πλένεστε", "πλένονται"),
    "κάθομαι": ("κάθομαι", "κάθεσαι", "κάθεται", "καθόμαστε", "κάθεστε", "κάθονται"),
    "κοιμάμαι": ("κοιμάμαι", "κοιμάσαι", "κοιμάται", "κοιμόμαστε", "κοιμάστε", "κοιμούνται"),
    "θυμάμαι": ("θυμάμαι", "θυμάσαι", "θυμάται", "θυμόμαστε", "θυμάστε", "θυμούνται"),
    "φοβάμαι": ("φοβάμαι", "φοβάσαι", "φοβάται", "φοβόμαστε", "φοβάστε", "φοβούνται"),
}
assert set(EXPECTED) == set(gamma.PARADIGMS)
for lemma, forms in EXPECTED.items():
    assert tuple(gamma.PARADIGMS[lemma]["forms"]) == forms
assert [c["id"] for c in grammar2_cards.CARDS[:543]] == [f"g2261021_{i:03d}" for i in range(1,544)]
assert [c["id"] for c in gamma.CARDS] == [
    *[f"cm09_{i:04d}" for i in range(1,55)], *[f"cm10_{i:04d}" for i in range(1,19)]
]
# Unmoved cards retain identity; genitive prerequisites route copies, not source edits.
MOVED_IDS={"cm09_0034","cm09_0044","cm09_0045","cm09_0048"}
RUNTIME_CARDS=[server.GRAMMAR2_BY_ID[c["id"]] for c in gamma.CARDS]
assert {c["id"] for c in gamma.CARDS
        if server.GRAMMAR2_BY_ID[c["id"]]["chapter"]!=c["chapter"]}==MOVED_IDS
for original in gamma.CARDS:
    routed=server.book_or_audio_card(original["id"])
    assert routed is server.GRAMMAR2_BY_ID[original["id"]]
    if original["id"] in MOVED_IDS:
        assert routed is not original
        assert original["chapter"]==routed["curriculum_original_chapter"]==9
        assert routed["chapter"]==routed["unit"]==routed["curriculum_ready_unit"]==11
        for field in ("id","prompt","gr","correct","options","acceptedForms",
                      "fullTranslations","fullTips",*gamma.LANGS):
            assert routed.get(field)==original.get(field),(original["id"],field)
    else:
        assert routed is original
assert len({c["id"] for c in server.PRACTICE_ALL}) == len(server.PRACTICE_ALL)
assert Counter(c["chapter"] for c in gamma.CARDS) == {9:54, 10:18}
assert Counter(c["reviewSkill"] for c in gamma.REVIEW_CARDS) == {"verb":9,"agreement":6,"vocabulary":3}
assert all(c["curriculum_ready_unit"] == c["chapter"] for c in gamma.CARDS)
assert all(c["typedAnswer"] and len(c["options"]) == 4 for c in gamma.CARDS)
assert all(not re.search(r"\b(?:θα|να|χθες)\b", c["prompt"], re.I) for c in gamma.CARDS)


def exact_token(text, value):
    return re.search(rf"(?<!\w){re.escape(value)}(?!\w)", text, re.I) is not None


def without_tonos(word):
    return "".join(ch for ch in unicodedata.normalize("NFD",word)
                   if not unicodedata.combining(ch))


with tempfile.TemporaryDirectory(prefix="lexi-gamma-") as directory:
    old_db = server.DB
    old_secret = server.auth.SECRET_FILE
    server.DB = str(Path(directory)/"progress.sqlite3")
    server.auth.SECRET_FILE = Path(directory)/"login-pepper"
    marks = 0
    variants_scored = 0
    try:
        server.init_db()
        for card in gamma.CARDS:
            for lang in gamma.LANGS:
                question = server.format_question(card,"grammar_fill",lang)
                assert question["typedAnswer"] is True and question["choices"] == []
                assert question["note"] == card[lang]
                assert question["grammarGroup"] == card["group"]
                forbidden_fields = ("correct","acceptedForms","acceptedAnswers","fullTranslations","fullTips","grammarTip")
                assert not any(key in question for key in forbidden_fields), (card["id"],lang)
                for answer in card["acceptedForms"]:
                    assert not exact_token(question["prompt"],answer), (card["id"],lang,"prompt leak")
                    assert not exact_token(question["note"],answer), (card["id"],lang,"hint leak")
                if card["reviewSkill"] == "verb":
                    assert not exact_token(question["note"],card["lemma"]), (card["id"],lang)
                learner = "gamma-" + card["id"] + "-" + lang
                body = dict(id=card["id"],direction="grammar_fill",lang=lang,selected=card["correct"])
                right = server.mark(learner,body)
                marks += 1
                assert right["correct"] and right["answer"] == card["correct"]
                assert right["clozeTranslationLang"] == lang
                assert right["clozeTranslation"] == card["fullTranslations"][lang]
                assert right["clozeGreek"] == card["prompt"].replace("___",card["correct"])
                assert right["grammarTip"] == card["fullTips"][lang] == cloze_meanings.explanation(card,lang)
                assert card["correct"] in right["grammarTip"]
                assert right["acceptedAnswers"] == card["acceptedForms"]
                assert not right["acceptedVariant"]
                # Any accepted spelling/colloquial variant must get normal
                # credit while the immutable canonical answer stays stable.
                for variant in card["acceptedForms"][1:]:
                    result = server.mark(learner,{**body,"selected":" " + variant.upper() + " "})
                    marks += 1
                    variants_scored += 1
                    assert result["correct"] and result["acceptedVariant"], (card["id"],variant)
                    assert result["answer"] == card["correct"]
                    assert variant.casefold() in result["clozeGreek"].casefold()
                wrong_person_or_word = server.mark(learner,{**body,"selected":card["options"][1]})
                marks += 1
                assert not wrong_person_or_word["correct"],card["id"]
                assert wrong_person_or_word["explanation"] == card["fullTips"][lang]
                unaccented = without_tonos(card["correct"])
                assert unaccented != card["correct"]
                wrong_stress = server.mark(learner,{**body,"selected":unaccented})
                marks += 1
                assert not wrong_stress["correct"], (card["id"],unaccented)
        # The same immutable IDs are available only in their assembled chapter.
        for chapter in sorted({c["chapter"] for c in RUNTIME_CARDS}):
            expected={c["id"] for c in RUNTIME_CARDS if c["chapter"]==chapter}
            excluded=",".join(c["id"] for c in server.GRAMMAR2_ALL
                              if c["chapter"]==chapter and c["id"] not in expected)
            quiz=server.make_quiz("fresh",{
                "scope":["chapters"],"chapters":[str(chapter)],"types":["grammar"],
                "count":["60"],"lang":["ru"],"exclude":[excluded]
            })
            got={q["id"] for q in quiz["questions"]}
            assert expected.issubset(got),(chapter,expected-got)
            assert all(q["chapter"]==chapter for q in quiz["questions"])
            if chapter<11:assert not MOVED_IDS & got
            if chapter==11:assert MOVED_IDS<=got
        # Reject actual conjugation confusions rather than accepting arbitrary
        # suffix substitutions just because the lemma belongs to a Γ family.
        for cid, wrong in (
            ("cm09_0004","έρχομαστε"),
            ("cm09_0005","έρχεται"),
            ("cm09_0016","ντυνούμαστε"),
            ("cm09_0039","κοιμέται"),
            ("cm09_0042","κοιμάνται"),
            ("cm09_0048","θυμάνται"),
            ("cm09_0054","φοβόνται"),
        ):
            assert not server.mark("gamma-confusion",{
                "id":cid,"direction":"grammar_fill","lang":"ru","selected":wrong
            })["correct"], (cid,wrong)
            marks += 1
        with server.conn() as db:
            assert db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
            assert db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == marks
        assert variants_scored >= 6 * 15
    finally:
        server.DB = old_db
        server.auth.SECRET_FILE = old_secret

print("PASS Γ1/Γ2: 54 six-person forms + 18 verb/adjective/garment recall cards; old IDs preserved")
print(f"PASS six locales, {marks} isolated grades, {variants_scored} variants, wrong person/tonos rejected")
print("PASS typed prompts expose no answer/variant; full Greek, meaning and grammar tip appear after grading")
