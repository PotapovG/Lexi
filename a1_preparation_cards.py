"""Independently authored drills for the supplied A1 preparation objectives.

Uses the established grammar_fill kind, first-attempt marking, receipts and
SRS. Page numbers are curriculum anchors, not copied textbook exercises.
"""
import json
import re
import unicodedata
from pathlib import Path

import pedagogy_rules
from textbook_alignment import INDEX

LANGS = ("ru", "en", "zh", "ar", "es", "pt")
DATA = json.loads((Path(__file__).parent / "content" / "grammar" /
                   "a1_preparation_20261209.json").read_text(encoding="utf-8"))
CARDS = []
for raw in DATA:
    cid = raw["id"]
    chapter = raw["chapter"]
    if not re.fullmatch(r"cm0[6789]_9[0-9]{3}", cid) or int(cid[2:4]) != chapter:
        raise ValueError(f"Invalid preparation card ID: {cid}")
    page = raw["page"]
    if not INDEX[chapter]["start"] <= page <= INDEX[chapter]["end"]:
        raise ValueError(f"Invalid preparation page anchor: {cid}")
    prompt, answer = raw["prompt"], raw["correct"]
    if prompt.count("___") != 1 or not answer:
        raise ValueError(f"Invalid preparation cloze: {cid}")
    options = [answer, *raw["wrong"]]
    if len(options) != 4 or len(set(options)) != 4:
        raise ValueError(f"Invalid preparation contrasts: {cid}")
    accepted = raw["acceptedForms"]
    if not accepted or accepted[0] != answer or len(set(accepted)) != len(accepted):
        raise ValueError(f"Invalid preparation accepted forms: {cid}")
    for field in ("fullTranslations", "fullTips", "instructions"):
        if set(raw[field]) != set(LANGS):
            raise ValueError(f"Incomplete preparation locales: {cid}/{field}")
        for value in raw[field].values():
            if not isinstance(value, str) or not value.strip() or value != unicodedata.normalize("NFC", value):
                raise ValueError(f"Invalid preparation localization: {cid}/{field}")
    for text in [prompt, *options, *accepted]:
        if text != unicodedata.normalize("NFC", text):
            raise ValueError(f"Preparation Greek must be NFC: {cid}")
    card = dict(
        id=cid, kind="grammar", chapter=chapter, unit=chapter, page=page,
        topic="Προετοιμασία Α1", group="a1_preparation",
        source="independent_a1_preparation_20261209",
        book_page_verified=False, page_anchor_approximate=True,
        gr=prompt, prompt=prompt, correct=answer, options=options,
        typedAnswer=True, acceptedForms=accepted,
        fullTranslations=raw["fullTranslations"], fullTips=raw["fullTips"],
        grammar_tags=[],
        **raw["instructions"])
    pedagogy_rules.tag(card)
    if card["curriculum_ready_unit"] > chapter:
        raise ValueError(f"Premature preparation grammar: {cid}")
    CARDS.append(card)

if len({c["id"] for c in CARDS}) != len(CARDS) or len({c["prompt"] for c in CARDS}) != len(CARDS):
    raise ValueError("Duplicate preparation ID or prompt")
BY_ID = {card["id"]: card for card in CARDS}
