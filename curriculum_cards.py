"""Independent chapter objectives and practice in the existing grammar renderer.

No publisher passages or exercises. Historic catalog records stay untouched.
Rules are available before answering; completed sentences/tips stay server-side.
"""
import json
import re
import unicodedata
from pathlib import Path

import pedagogy_rules
from textbook_alignment import INDEX

LANGS = ("ru", "en", "zh", "ar", "es", "pt")
ROOT = Path(__file__).resolve().parent
FILES = ("curriculum_early_20261203.json", "curriculum_late_20261203.json")
SOURCE = "independent_curriculum_20261203"
CUES = dict(zip(LANGS, (
    "Выбери или впиши греческую форму по контексту. Правило можно открыть ниже.",
    "Choose or type the Greek form in context. You can open the rule below.",
    "根据语境选择或输入希腊语形式。可以展开下面的规则。",
    "اختر أو اكتب الصيغة اليونانية وفق السياق. يمكنك فتح القاعدة أدناه.",
    "Elige o escribe la forma griega según el contexto. Puedes abrir la regla debajo.",
    "Escolhe ou escreve a forma grega no contexto. Podes abrir a regra abaixo.",
)))
ANSWER_LABELS = dict(zip(LANGS, ("В этом контексте", "In this context", "在这个语境中", "في هذا السياق", "En este contexto", "Neste contexto")))


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and unicodedata.normalize("NFC", value) == value


def _locales(value):
    return isinstance(value, dict) and set(value) == set(LANGS) and all(_text(v) for v in value.values())


def load():
    objectives, raw_cards, cards = {}, [], []
    for filename in FILES:
        data = json.loads((ROOT / "content" / "grammar" / filename).read_text(encoding="utf-8"))
        assert data["version"] == 1, filename
        for key, objective in data["objectives"].items():
            assert re.fullmatch(r"[a-z][a-z0-9_]+", key) and key not in objectives, key
            assert objective["chapter"] in range(1, 21), key
            assert _locales(objective["titles"]) and _locales(objective["rule"]), key
            objectives[key] = objective
        raw_cards.extend(data["cards"])
    seen, prompts = set(), set()
    for raw in raw_cards:
        cid, chapter = raw["id"], raw["chapter"]
        assert re.fullmatch(r"cm\d{2}_\d{4}", cid) and cid not in seen, cid
        assert cid.startswith(f"cm{chapter:02}_") and chapter in range(1, 21), cid
        objective = objectives[raw["objective"]]
        assert objective["chapter"] <= chapter, cid
        assert INDEX[chapter]["start"] <= raw["page"] <= INDEX[chapter]["end"], cid
        prompt, correct = raw["prompt"], raw["correct"]
        assert _text(prompt) and prompt.count("___") == 1 and prompt not in prompts, cid
        assert _text(correct) and _locales(raw["translations"]), cid
        accepted = raw.get("accepted", [correct])
        assert accepted and accepted[0] == correct and len(set(accepted)) == len(accepted), cid
        assert all(_text(x) for x in accepted), cid
        wrong = raw["wrong"]
        assert len(wrong) == len(set(wrong)) == 3 and not set(wrong) & set(accepted), cid
        assert all(_text(x) for x in wrong), cid
        if "tips" in raw:
            assert _locales(raw["tips"]), cid
        if "fullSentence" in raw:
            assert _text(raw["fullSentence"]) and "___" not in raw["fullSentence"], cid
        tips = raw.get("tips") or {
            lang: objective["rule"][lang] + " " + ANSWER_LABELS[lang] + ": «" + correct + "»."
            for lang in LANGS
        }
        card = dict(id=cid, kind="grammar", chapter=chapter, unit=chapter,
                    page=raw["page"], topic="Γραμματική", group="curriculum",
                    source=SOURCE, book_page_verified=False, page_anchor_approximate=True,
                    grammarObjective=raw["objective"], grammarGuide=objective["rule"],
                    grammarGuideTitle=objective["titles"], gr=prompt, prompt=prompt,
                    correct=correct, options=[correct, *wrong], acceptedForms=accepted,
                    typedAnswer=bool(raw.get("typed", False)), fullTranslations=raw["translations"],
                    fullTips=tips, grammar_tags=[], **CUES)
        if raw.get("fullSentence"):
            card["fullSentence"] = raw["fullSentence"]
        pedagogy_rules.tag(card)
        assert card["curriculum_ready_unit"] <= chapter, (cid, card["grammar_tags"])
        cards.append(card)
        seen.add(cid)
        prompts.add(prompt)
    return objectives, cards


OBJECTIVES, CARDS = load()
BY_ID = {card["id"]: card for card in CARDS}
