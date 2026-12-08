"""Original Γ1/Γ2 present practice in the existing typed grammar kind.

The Γ labels name conjugation patterns, not proficiency levels. The data is
isolated from the simple community-word loader, but uses new immutable cm IDs.
Verb and noun prompts cue a meaning in the learner's language, including the
first singular. Adjective agreement prompts give a citation form and meaning;
the required inflected answer and completed sentence appear only after grading.
"""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pedagogy_rules
from textbook_alignment import INDEX

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "content/grammar/verb_gamma_present_20261208.json").read_text(encoding="utf-8"))
SOURCE = "independent_gamma_present_20261208"
LANGS = ("ru", "en", "zh", "ar", "es", "pt")
GROUPS = ("verb_G1", "verb_G2", "gamma_review")
PERSON = ("εγώ", "εσύ", "αυτός / αυτή / αυτό", "εμείς", "εσείς", "αυτοί / αυτές / αυτά")
PERSON_LABELS = {
    "ru": ("я", "ты", "он / она / оно", "мы", "вы", "они"),
    "en": ("I", "you (singular)", "he / she / it", "we", "you (plural or polite)", "they"),
    "zh": ("我", "你（单数）", "他／她／它", "我们", "你们／您", "他们／她们／它们"),
    "ar": ("أنا", "أنت (المفرد)", "هو / هي", "نحن", "أنتم أو صيغة الاحترام", "هم / هن"),
    "es": ("yo", "tú", "él / ella", "nosotros / nosotras", "vosotros / vosotras / ustedes", "ellos / ellas"),
    "pt": ("eu", "tu", "ele / ela", "nós", "vocês", "eles / elas"),
}
VERB_CUE = {
    "ru": "Впиши в настоящем времени греческий глагол со значением «{meaning}» (тип {group}). Ударение важно.",
    "en": "Type the Greek present-tense verb meaning “{meaning}” (pattern {group}). Accents matter.",
    "zh": "填写意思是“{meaning}”的希腊语动词现在时形式（{group} 类）。注意重音。",
    "ar": "اكتب صيغة المضارع اليوناني للفعل الذي يعني «{meaning}» (النمط {group}). انتبه إلى النبر.",
    "es": "Escribe el presente del verbo griego que significa «{meaning}» (tipo {group}). Respeta el acento.",
    "pt": "Escreve o presente do verbo grego que significa «{meaning}» (tipo {group}). Respeita a acentuação.",
}
ADJECTIVE_CUE = {
    "ru": "Согласуй греческое прилагательное «{lemma}» («{meaning}») с существительным и впиши нужную форму.",
    "en": "Type the form of the Greek adjective “{lemma}” (“{meaning}”) that agrees with the noun.",
    "zh": "填写希腊语形容词“{lemma}”（{meaning}）与名词一致的形式。",
    "ar": "اكتب صيغة الصفة اليونانية «{lemma}» («{meaning}») التي تطابق الاسم.",
    "es": "Escribe la forma del adjetivo griego «{lemma}» («{meaning}») que concuerda con el sustantivo.",
    "pt": "Escreve a forma do adjetivo grego «{lemma}» («{meaning}») que concorda com o nome.",
}
VOCABULARY_CUE = {
    "ru": "Впиши по-гречески «{meaning}» в форме, которая подходит к предложению.",
    "en": "Type the Greek word for “{meaning}” in the form that fits the sentence.",
    "zh": "填写“{meaning}”的希腊语单词，使用符合句子的形式。",
    "ar": "اكتب الكلمة اليونانية التي تعني «{meaning}» بالصيغة المناسبة للجملة.",
    "es": "Escribe la palabra griega para «{meaning}» con la forma adecuada para la frase.",
    "pt": "Escreve a palavra grega para «{meaning}» na forma adequada à frase.",
}
VERB_TIP = {
    "ru": "«{lemma}», тип {group}; лицо «{person}»: «{correct}». Формы настоящего времени по порядку лиц: {forms}. {extra}",
    "en": "“{lemma}”, pattern {group}; person “{person}”: “{correct}”. Present forms in person order: {forms}. {extra}",
    "zh": "动词“{lemma}”属于 {group} 类；人称“{person}”对应“{correct}”。按人称顺序排列的现在时形式：{forms}。{extra}",
    "ar": "الفعل «{lemma}» من النمط {group}؛ صيغة «{person}» هي «{correct}». صيغ المضارع حسب ترتيب الضمائر: {forms}. {extra}",
    "es": "«{lemma}», tipo {group}; persona «{person}»: «{correct}». Formas del presente por orden de persona: {forms}. {extra}",
    "pt": "«{lemma}», tipo {group}; pessoa «{person}»: «{correct}». Formas do presente por ordem de pessoa: {forms}. {extra}",
}
VARIANT_TIP = {
    "ru": "Также принимается: {variants}.",
    "en": "Also accepted: {variants}.",
    "zh": "也接受：{variants}。",
    "ar": "تُقبل أيضاً: {variants}.",
    "es": "También se acepta: {variants}.",
    "pt": "Também se aceita: {variants}.",
}
FORMAL_TIP = {
    "ru": "Вариант на -ούμαι имеет более официальный стиль; в обычной речи здесь используется форма на -άμαι.",
    "en": "The -ούμαι variant is formal; the -άμαι form is usual in everyday speech.",
    "zh": "-ούμαι 形式偏正式；日常表达通常使用 -άμαι 形式。",
    "ar": "الصيغة المنتهية بـ -ούμαι رسمية؛ والصيغة المنتهية بـ -άμαι هي المعتادة في الكلام اليومي.",
    "es": "La variante en -ούμαι es formal; en el habla cotidiana es habitual la forma en -άμαι.",
    "pt": "A variante em -ούμαι é formal; na fala quotidiana é habitual a forma em -άμαι.",
}
LONG_G1_TIP = {
    "ru": "Вариант на -όσαστε характерен для разговорной речи.",
    "en": "The -όσαστε variant is conversational.",
    "zh": "-όσαστε 形式常见于口语。",
    "ar": "الصيغة المنتهية بـ -όσαστε شائعة في الحديث غير الرسمي.",
    "es": "La variante en -όσαστε es propia del habla coloquial.",
    "pt": "A variante em -όσαστε é própria da linguagem coloquial.",
}
FEATURES = {
    "f_acc_sg": {
        "ru": "женский род, винительный падеж, единственное число",
        "en": "feminine, accusative singular",
        "zh": "阴性、宾格、单数",
        "ar": "مؤنث، مفرد، في حالة النصب",
        "es": "femenino, acusativo singular",
        "pt": "feminino, acusativo singular",
    },
    "f_acc_pl": {
        "ru": "женский род, винительный падеж, множественное число",
        "en": "feminine, accusative plural",
        "zh": "阴性、宾格、复数",
        "ar": "مؤنث، جمع، في حالة النصب",
        "es": "femenino, acusativo plural",
        "pt": "feminino, acusativo plural",
    },
    "n_acc_sg": {
        "ru": "средний род, винительный падеж, единственное число",
        "en": "neuter, accusative singular",
        "zh": "中性、宾格、单数",
        "ar": "محايد، مفرد، في حالة النصب",
        "es": "neutro, acusativo singular",
        "pt": "neutro, acusativo singular",
    },
    "n_acc_pl": {
        "ru": "средний род, винительный падеж, множественное число",
        "en": "neuter, accusative plural",
        "zh": "中性、宾格、复数",
        "ar": "محايد، جمع، في حالة النصب",
        "es": "neutro, acusativo plural",
        "pt": "neutro, acusativo plural",
    },
    "m_acc_sg": {
        "ru": "мужской род, винительный падеж, единственное число",
        "en": "masculine, accusative singular",
        "zh": "阳性、宾格、单数",
        "ar": "مذكر، مفرد، في حالة النصب",
        "es": "masculino, acusativo singular",
        "pt": "masculino, acusativo singular",
    },
}
ADJECTIVE_TIP = {
    "ru": "«{anchor}»: {feature}. Прилагательное «{lemma}» принимает форму «{correct}». {extra}",
    "en": "“{anchor}”: {feature}. The adjective “{lemma}” takes the form “{correct}”. {extra}",
    "zh": "“{anchor}”是{feature}。形容词“{lemma}”使用“{correct}”这一形式。{extra}",
    "ar": "«{anchor}»: {feature}. تأخذ الصفة «{lemma}» الصيغة «{correct}». {extra}",
    "es": "«{anchor}»: {feature}. El adjetivo «{lemma}» toma la forma «{correct}». {extra}",
    "pt": "«{anchor}»: {feature}. O adjetivo «{lemma}» assume a forma «{correct}». {extra}",
}
VOCABULARY_TIP = {
    "ru": "«{lemma}» означает «{meaning}». Слова «{anchor}» требуют формы «{correct}»: {feature}.",
    "en": "“{lemma}” means “{meaning}”. With “{anchor}”, use “{correct}”: {feature}.",
    "zh": "“{lemma}”的意思是“{meaning}”。与“{anchor}”搭配时，使用“{correct}”：{feature}。",
    "ar": "«{lemma}» تعني «{meaning}». مع «{anchor}» تُستخدم الصيغة «{correct}»: {feature}.",
    "es": "«{lemma}» significa «{meaning}». Con «{anchor}» se usa «{correct}»: {feature}.",
    "pt": "«{lemma}» significa «{meaning}». Com «{anchor}», usa-se «{correct}»: {feature}.",
}


def _localized(values, where):
    assert set(values) == set(LANGS), where
    assert all(isinstance(v, str) and v.strip() == v and v
               and unicodedata.normalize("NFC", v) == v
               for v in values.values()), where


PARADIGMS = {}
assert DATA["version"] == 1 and DATA["source"] == SOURCE
assert len(DATA["verbs"]) == 9
for row in DATA["verbs"]:
    lemma = row["lemma"]
    forms = row["forms"]
    assert lemma not in PARADIGMS and lemma == forms[0]
    assert row["group"] in ("G1", "G2")
    assert len(forms) == len(set(forms)) == 6
    assert all(v == unicodedata.normalize("NFC", v) for v in forms)
    assert lemma.endswith("ομαι" if row["group"] == "G1" else "άμαι")
    assert set(row["alternatives"]) <= {"0", "3", "4"}
    # Accepted alternatives are explicit records, never generated by a grader.
    for person, alternatives in row["alternatives"].items():
        assert int(person) in range(6) and alternatives
        assert len(set(alternatives)) == len(alternatives)
        assert not set(alternatives) & set(forms)
        assert all(v == unicodedata.normalize("NFC", v) for v in alternatives)
    _localized(row["meanings"], lemma)
    PARADIGMS[lemma] = row


def _variant_note(accepted, lang):
    return VARIANT_TIP[lang].format(variants=" / ".join(accepted[1:])) if len(accepted) > 1 else ""


def _card(raw, index, review=False):
    chapter = 10 if review else 9
    cid = raw["id"]
    assert cid == f"cm{chapter:02d}_{index:04d}" and raw["chapter"] == chapter
    prompt = raw["prompt"]
    assert prompt.count("___") == 1 and prompt == unicodedata.normalize("NFC", prompt), cid
    assert not re.search(r"\b(?:θα|να|χθες|πήγα|ήρθα|είδα|ήμουν)\b", prompt, re.I), cid
    correct = raw["correct"]
    accepted = raw["accepted"]
    assert accepted and accepted[0] == correct and len(set(accepted)) == len(accepted), cid
    assert all(v and v == unicodedata.normalize("NFC", v) for v in accepted), cid
    # Nothing in the visible prompt gives away the answer, including 1sg.
    assert not any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", prompt, re.I) for v in accepted), cid
    translations = raw["translations"]
    _localized(translations, cid)
    skill = raw["skill"]
    assert skill in ("verb", "agreement", "vocabulary")
    assert review or skill == "verb"
    hints = {}
    tips = {}
    extra_fields = {}
    if skill == "verb":
        spec = PARADIGMS[raw["lemma"]]
        person = raw["person"]
        assert person in range(6) and correct == spec["forms"][person], cid
        assert accepted == [correct, *spec["alternatives"].get(str(person), [])], cid
        group = "verb_" + spec["group"]
        visible_group = "Γ" + spec["group"][-1]
        options = [correct, *[form for form in spec["forms"] if form not in accepted][:3]]
        extra_fields.update(lemma=spec["lemma"], person=person, personName=PERSON[person],
                            verbGroup=spec["group"])
        for lang in LANGS:
            hints[lang] = VERB_CUE[lang].format(meaning=spec["meanings"][lang], group=visible_group)
            extra = _variant_note(accepted, lang)
            if spec["group"] == "G2" and person == 0:
                extra += " " + FORMAL_TIP[lang]
            if spec["group"] == "G1" and person == 4:
                extra += " " + LONG_G1_TIP[lang]
            tips[lang] = VERB_TIP[lang].format(
                lemma=spec["lemma"], group=visible_group, person=PERSON_LABELS[lang][person],
                correct=correct, forms=" · ".join(spec["forms"]), extra=extra.strip()
            ).strip()
    else:
        _localized(raw["meanings"], cid)
        assert raw["feature"] in FEATURES
        assert raw["anchor"] in prompt
        options = [correct, *raw["wrong"]]
        group = "gamma_review"
        extra_fields.update(lemma=raw["lemma"], agreementFeature=raw["feature"],
                            agreementAnchor=raw["anchor"])
        for lang in LANGS:
            meaning = raw["meanings"][lang]
            hints[lang] = (ADJECTIVE_CUE if skill == "agreement" else VOCABULARY_CUE)[lang].format(meaning=meaning, lemma=raw["lemma"])
            tips[lang] = (ADJECTIVE_TIP if skill == "agreement" else VOCABULARY_TIP)[lang].format(
                anchor=raw["anchor"], feature=FEATURES[raw["feature"]][lang],
                lemma=raw["lemma"], correct=correct, meaning=meaning,
                extra=_variant_note(accepted, lang)
            ).strip()
    assert len(options) == len(set(options)) == 4, cid
    assert not set(options[1:]) & set(accepted), cid
    for lang in LANGS:
        # This checks the 1sg leak which existed in older lemma-based cues.
        assert not any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", hints[lang], re.I)
                       for v in accepted), (cid, lang)
    card = dict(
        id=cid, kind="grammar", chapter=chapter, unit=chapter,
        page=INDEX[chapter]["start"] + (index - 1) % min(4, INDEX[chapter]["end"] - INDEX[chapter]["start"] + 1),
        topic="Γραμματική · " + ("Γ1 / Γ2 · Ρούχα και χρώματα" if review else visible_group),
        group="gamma_review" if review else group, reviewSkill=skill,
        source=SOURCE, book_page_verified=False, page_anchor_approximate=True,
        gr=prompt, prompt=prompt, correct=correct, acceptedForms=accepted,
        options=options, typedAnswer=True, fullTranslations=translations, fullTips=tips,
        question=prompt.endswith(";"), polarity="negative" if re.search(r"\bδεν\b", prompt) else "positive",
        grammar_tags=[], **extra_fields, **hints
    )
    pedagogy_rules.tag(card)
    assert card["curriculum_ready_unit"] == chapter, cid
    return card


assert len(DATA["cards"]) == 54 and len(DATA["review"]) == 18
FORM_CARDS = [_card(row, index) for index, row in enumerate(DATA["cards"], 1)]
REVIEW_CARDS = [_card(row, index, review=True) for index, row in enumerate(DATA["review"], 1)]
CARDS = FORM_CARDS + REVIEW_CARDS
assert len({c["id"] for c in CARDS}) == len(CARDS) == 72
assert len({c["prompt"] for c in CARDS}) == 72
assert Counter(c["group"] for c in CARDS) == {"verb_G1": 36, "verb_G2": 18, "gamma_review": 18}
assert Counter(c["reviewSkill"] for c in REVIEW_CARDS) == {"verb": 9, "agreement": 6, "vocabulary": 3}
assert all(Counter(c["person"] for c in FORM_CARDS if c["lemma"] == lemma) == dict.fromkeys(range(6), 1)
           for lemma in PARADIGMS)
BY_ID = {c["id"]: c for c in CARDS}
