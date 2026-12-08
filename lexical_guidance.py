"""Post-score teaching notes for explicitly reviewed family vocabulary.

No new grades, no fuzzy matching and no historical-attempt changes. The
semantic atlas owns eligibility; this module only explains a valid answer.
"""
import lexical_overlap

NOTES = {
    "father": {
        "ru": "Оба слова обозначают отца: ο πατέρας — нейтральное «отец», ο μπαμπάς — разговорное «папа». В этом задании подходят оба варианта.",
        "en": "Both words refer to a father: ο πατέρας is neutral “father”; ο μπαμπάς is familiar “dad”. Both are accepted in this task.",
        "zh": "两个词都指父亲：ο πατέρας 是较中性的“父亲”，ο μπαμπάς 是日常口语中的“爸爸”。本题接受这两种说法。",
        "ar": "الكلمتان تدلان على الأب: «ο πατέρας» لفظ محايد بمعنى «الأب»، و«ο μπαμπάς» لفظ مألوف في الحديث العائلي بمعنى «بابا». يُقبل اللفظان في هذا السؤال.",
        "es": "Ambas palabras se refieren al padre: ο πατέρας es la forma neutra «padre» y ο μπαμπάς es la forma familiar «papá». En este ejercicio se aceptan ambas.",
        "pt": "Ambas as palavras designam o pai. ο πατέρας é o termo neutro; ο μπαμπάς é o termo mais familiar. Ambas são aceites neste exercício."
    },
    "mother": {
        "ru": "Оба слова обозначают мать: η μητέρα — нейтральное «мать», η μαμά — разговорное «мама». В этом задании подходят оба варианта.",
        "en": "Both words refer to a mother: η μητέρα is neutral “mother”; η μαμά is familiar “mum/mom”. Both are accepted in this task.",
        "zh": "两个词都指母亲：η μητέρα 是较中性的“母亲”，η μαμά 是日常口语中的“妈妈”。本题接受这两种说法。",
        "ar": "الكلمتان تدلان على الأم: «η μητέρα» لفظ محايد بمعنى «الأم»، و«η μαμά» لفظ مألوف في الحديث العائلي بمعنى «ماما». يُقبل اللفظان في هذا السؤال.",
        "es": "Ambas palabras se refieren a la madre: η μητέρα es la forma neutra «madre» y η μαμά es la forma familiar «mamá». En este ejercicio se aceptan ambas.",
        "pt": "Ambas as palavras designam a mãe. η μητέρα é o termo neutro; η μαμά é o termo mais familiar. Ambas são aceites neste exercício."
    }
}


def after_score(result, card, direction, lang, selected, expected):
    """Preserve an accepted answer and explain its lexical register."""
    if not result.get("correct"):
        return result
    family = lexical_overlap.parent_family(card, direction, lang)
    if family is None:
        return result
    alternatives = lexical_overlap.alternatives(card, direction, lang)
    result.update(
        answer=selected,
        preferredAnswer=expected,
        acceptedVariant=selected != expected,
        lexicalEquivalent=selected != expected and selected in alternatives,
        explanation=NOTES[family][lang],
    )
    result.setdefault("acceptedAnswers", list(dict.fromkeys([expected] + alternatives)))
    return result
