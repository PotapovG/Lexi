"""Reviewed semantic overlap for *contextless word translation* questions.

ελεύθερος means free/available and may mean single, whereas ανύπαντρος
specifically means unmarried. Neither is a synonym of the other in all
contexts. In an isolated vocabulary prompt, however, the unmarried/single
sense overlaps, so neither should be a wrong multiple-choice distractor.

Do not apply this atlas to dialogues, contextualized sentences, or grammar
questions. Do not mix grammatical gender or divorced/married categories.
"""
PAIRS={
    "ελεύθερος":"ανύπαντρος",
    "ανύπαντρος":"ελεύθερος",
    "ελεύθερη":"ανύπαντρη",
    "ανύπαντρη":"ελεύθερη",
}
# Exact English/Russian source glosses from the existing authored word cards.
# Only reviewed language aliases are accepted; other locales still benefit
# from avoiding near-synonymous distractors.
GLOSSES={
    "ru":{
        "ελεύθερος":"холостой / свободный",
        "ανύπαντρος":"неженатый",
        "ελεύθερη":"незамужняя / свободная",
        "ανύπαντρη":"незамужняя",
    },
    "en":{
        "ελεύθερος":"single / free (man)",
        "ανύπαντρος":"unmarried (man)",
        "ελεύθερη":"single / free (woman)",
        "ανύπαντρη":"unmarried (woman)",
    },
    "zh":{
        "ελεύθερος":"单身／自由的（男性）",
        "ανύπαντρος":"未婚（男）",
        "ελεύθερη":"单身／自由的（女性）",
        "ανύπαντρη":"未婚（女）",
    },
    "ar":{
        "ελεύθερος":"أعزب / حر (رجل)",
        "ανύπαντρος":"غير متزوج (رجل)",
        "ελεύθερη":"عازبة / حرة (امرأة)",
        "ανύπαντρη":"غير متزوج (امرأة)",
    },
    "es":{
        "ελεύθερος":"soltero / libre (hombre)",
        "ανύπαντρος":"soltero (hombre)",
        "ελεύθερη":"soltera/libre (mujer)",
        "ανύπαντρη":"soltera (mujer)",
    },
    "pt":{
        "ελεύθερος":"solteiro/livre (homem)",
        "ανύπαντρος":"solteiro (homem)",
        "ελεύθερη":("solteiro/livre (mulher)","solteira / livre (mulher)"),
        "ανύπαντρη":"solteira (mulher)",
    },
}


# Parent-register overlap is a separate, deliberately bounded policy.
# Greek surface text alone is insufficient: πατέρας/μητέρα can have religious
# or figurative senses, and a future exercise may explicitly test register.
# These exact snapshots cover the four existing textbook cards, their frozen
# vocabulary identities and learned-personalized copies. Current catalogue
# review clones contain none of these four targets.
_PARENT_WORDS = {
    "ο πατέρας": {
        "gr": "ο πατέρας",
        "ids": [
            "w083",
            "book_2e2a454f30b54e",
            "personal_book_2e2a454f30b54e"
        ],
        "family": "father",
        "pair": "ο μπαμπάς",
        "glosses": {
            "ru": "отец",
            "en": "the father",
            "zh": "父亲",
            "ar": "الأب",
            "es": "el padre",
            "pt": "o pai"
        }
    },
    "ο μπαμπάς": {
        "gr": "ο μπαμπάς",
        "ids": [
            "w085",
            "book_67d8ba867eaf30",
            "personal_book_67d8ba867eaf30"
        ],
        "family": "father",
        "pair": "ο πατέρας",
        "glosses": {
            "ru": "папа",
            "en": "dad",
            "zh": "爸爸",
            "ar": "أبي",
            "es": "papá",
            "pt": "pai"
        }
    },
    "η μητέρα": {
        "gr": "η μητέρα",
        "ids": [
            "w084",
            "book_0ded4263466879",
            "personal_book_0ded4263466879"
        ],
        "family": "mother",
        "pair": "η μαμά",
        "glosses": {
            "ru": "мать",
            "en": "the mother",
            "zh": "母亲",
            "ar": "الأم",
            "es": "la madre",
            "pt": "a mãe"
        }
    },
    "η μαμά": {
        "gr": "η μαμά",
        "ids": [
            "w086",
            "book_dd09d8c3228322",
            "personal_book_dd09d8c3228322"
        ],
        "family": "mother",
        "pair": "η μητέρα",
        "glosses": {
            "ru": "мама",
            "en": "mum",
            "zh": "妈妈",
            "ar": "أمي",
            "es": "mamá",
            "pt": "mãe"
        }
    }
}

_PARENT_BY_ID = {
    cid: entry for entry in _PARENT_WORDS.values() for cid in entry["ids"]
}
_PARENT_DIRECTIONS = frozenset(("ru-gr", "gr-ru", "target-gr", "gr-target"))
_PARENT_LOCALES = frozenset(("ru", "en", "zh", "es", "pt"))
_CONTEXT_FIELDS = (
    "prompt", "context", "register", "requiredRegister", "targetRegister",
    "registerTarget", "sense", "senseId", "translationContext",
    "semanticContext", "exerciseContext",
)


def parent_entry(card, lang=None):
    """Return a reviewed parent-sense snapshot, never a Greek-only guess.

    Listening callers must explicitly restore a word source before calling;
    this function cannot silently turn dictation into meaning translation.
    """
    if card.get("kind", "word") != "word":
        return None
    entry = _PARENT_BY_ID.get(card.get("id"))
    if entry is None or card.get("gr") != entry["gr"]:
        return None
    if card.get("contextless") is False or any(card.get(key) for key in _CONTEXT_FIELDS):
        return None
    if any(card.get(key) != entry["glosses"][key] for key in ("ru", "en")):
        return None
    if lang is not None and (
            lang not in entry["glosses"] or card.get(lang) != entry["glosses"][lang]):
        return None
    return entry


def parent_family(card, direction, lang):
    """Name an approved translation equivalence, or fail closed.

    The legacy Arabic familiar-parent glosses are أبي/أمي ("my father/mother"),
    so this release must not equate them with الأب/الأم. They remain excluded
    as distractors, but receive no new crossgrading alias in either direction.
    """
    if direction not in _PARENT_DIRECTIONS or lang not in _PARENT_LOCALES:
        return None
    entry = parent_entry(card, lang)
    return entry["family"] if entry is not None else None


def eligible(card):
    return (card.get("kind", "word") == "word" and
            (card.get("gr") in PAIRS or parent_entry(card) is not None))


def overlaps(first, second):
    # Excluding a near-equivalent distractor is conservative in every locale,
    # including Arabic; accepting it additionally needs the active-gloss gate.
    a, b = parent_entry(first), parent_entry(second)
    if a is not None and b is not None:
        return a["pair"] == b["gr"]
    return (eligible(first) and eligible(second) and
            PAIRS.get(first["gr"]) == second["gr"])


def alternatives(card, direction, lang):
    """Only exact, curated contextless vocabulary alternatives."""
    entry = parent_entry(card, lang)
    if entry is not None:
        if parent_family(card, direction, lang) is None:
            return []
        other = _PARENT_WORDS[entry["pair"]]
        return ([other["gr"]] if direction in ("ru-gr", "target-gr")
                else [other["glosses"][lang]])
    if card.get("kind", "word") != "word" or card.get("gr") not in PAIRS:
        return []
    counterpart = PAIRS[card["gr"]]
    if direction in ("ru-gr", "target-gr"):
        return [counterpart]
    if direction in ("gr-ru", "gr-target"):
        value = GLOSSES.get(lang, {}).get(counterpart)
        if isinstance(value, tuple):
            return list(value)
        return [value] if value else []
    return []


def is_paired_word(card):
    return eligible(card)
