"""Bounded tutoring sources for optional lesson feedback; no I/O or grading.

Only existing loaded card catalogues and authoritative completed-lesson evidence
are read. The small time/frequency family below is independently authored for
the summary, not copied from a textbook or added to the course/SRS catalogue.
Translations are author-reviewed candidates, not native-speaker certification.

Meaning references checked against the Centre for the Greek Language's
Triantafyllidis entries for ποτέ, χτες/χθες and συχνός. The notes distinguish
never in negative/standalone use from ever in other contexts.
"""
import hashlib
import json
import re
import unicodedata
from collections.abc import Mapping

import accepted_glosses
import grammar_scope_guard

LANGUAGES = ("ru", "en", "zh", "ar", "es", "pt")
VERSION = "lexi-teaching-support-1"
MAX_ANCHORS, MAX_REFERENCES, MAX_EXAMPLES, MAX_CHECKS = 6, 18, 8, 8
MAX_SUPPORT_BYTES = 18000
_MAPS = ("BY_ID", "EXTRA_BY_ID", "SYLLABLE_BY_ID", "ENCLITIC_BY_ID",
         "GRAMMAR2_BY_ID", "ORDER2_BY_ID", "CLOCK_BY_ID", "LISTEN_BY_ID")
_LEXICAL = {"word", "number", "phrase", "sentence", "accent", "order", "listening"}
_WORDS = {"word", "number"}
_TIME_IDS = ("x06w016", "x06w018", "x06w019", "x06w010",
             "x06w006", "x06w023", "x06p003")
_TIME_KEY = {key.casefold(): value for key, value in {
    "ποτέ": "never", "συχνά": "often", "χτες": "yesterday", "χθες": "yesterday"}.items()}
_TIME_NOTES = {
    "never": "ποτέ means never in negative clauses or a standalone negative answer. "
             "Ever in questions/other contexts is a different use, not this lesson focus. "
             "Do not confuse the accent with πότε (when).",
    "often": "συχνά describes frequency/repetition, not a particular day.",
    "yesterday": "χτες and χθες are valid spelling variants. Keep χτες as in this source. "
                 "It identifies the day before today, not frequency. The short phrase "
                 "χτες το πρωί introduces no past-tense verb.",
}
# All learner-facing text is explicit in the six supported locales.
_LABELS = {
    "ru": {
        "toGreek": "Какое греческое слово означает «{meaning}»?",
        "toMeaning": "Что означает «{greek}»?",
        "answer": "«{greek}» означает «{meaning}».",
        "never": "Это не происходит ни разу. Какое слово передаёт такой смысл?",
        "often": "Это происходит много раз. Какое слово передаёт такой смысл?",
        "yesterday": "Речь о дне перед сегодняшним. Какое слово подходит?",
        "neverWhy": "Ποτέ здесь означает «никогда»: ни одного раза. Συχνά — «часто», а χτες — «вчера».",
        "oftenWhy": "Συχνά — «часто»: речь о повторении. Ποτέ здесь — «никогда», а χτες — «вчера».",
        "yesterdayWhy": "Χτες — «вчера», конкретный день. Συχνά — «часто», а ποτέ здесь — «никогда».",
    },
    "en": {
        "toGreek": 'Which Greek word means “{meaning}”?',
        "toMeaning": 'What does “{greek}” mean?',
        "answer": '“{greek}” means “{meaning}”.',
        "never": "It does not happen even once. Which word conveys that meaning?",
        "often": "It happens many times. Which word conveys that meaning?",
        "yesterday": "You mean the day before today. Which word fits?",
        "neverWhy": "Ποτέ means “never” here: not even once. Συχνά means “often”; χτες means “yesterday”.",
        "oftenWhy": "Συχνά means “often”: repeated occurrence. Ποτέ means “never” here; χτες means “yesterday”.",
        "yesterdayWhy": "Χτες means “yesterday”, a particular day. Συχνά means “often”; ποτέ means “never” here.",
    },
    "zh": {
        "toGreek": "哪个希腊语词表示“{meaning}”？",
        "toMeaning": "“{greek}”是什么意思？",
        "answer": "“{greek}”表示“{meaning}”。",
        "never": "一件事一次也不发生。哪个词表达这个意思？",
        "often": "一件事经常反复发生。哪个词表达这个意思？",
        "yesterday": "你指的是今天的前一天。哪个词合适？",
        "neverWhy": "Ποτέ 在这里表示“从不”，即一次也没有。Συχνά 表示“经常”，χτες 表示“昨天”。",
        "oftenWhy": "Συχνά 表示“经常”，强调反复发生。Ποτέ 在这里表示“从不”，χτες 表示“昨天”。",
        "yesterdayWhy": "Χτες 表示“昨天”，指具体的一天。Συχνά 表示“经常”，ποτέ 在这里表示“从不”。",
    },
    "ar": {
        "toGreek": "ما الكلمة اليونانية التي تعني «{meaning}»؟",
        "toMeaning": "ما معنى «{greek}»؟",
        "answer": "«{greek}» تعني «{meaning}».",
        "never": "هذا لا يحدث ولو مرة واحدة. ما الكلمة التي تعبّر عن هذا المعنى؟",
        "often": "هذا يحدث مرات كثيرة. ما الكلمة التي تعبّر عن هذا المعنى؟",
        "yesterday": "المقصود هو اليوم الذي يسبق اليوم الحالي. ما الكلمة المناسبة؟",
        "neverWhy": "Ποτέ تعني هنا «أبدًا» في النفي، أي ولا مرة واحدة. Συχνά تعني «غالبًا»، وχτες تعني «أمس».",
        "oftenWhy": "Συχνά تعني «غالبًا»، أي تكرار الحدث. Ποτέ تعني هنا «أبدًا» في النفي، وχτες تعني «أمس».",
        "yesterdayWhy": "Χτες تعني «أمس»، وهو يوم محدد. Συχνά تعني «غالبًا»، وποτέ تعني هنا «أبدًا» في النفي.",
    },
    "es": {
        "toGreek": "¿Qué palabra griega significa «{meaning}»?",
        "toMeaning": "¿Qué significa «{greek}»?",
        "answer": "«{greek}» significa «{meaning}».",
        "never": "No ocurre ni una sola vez. ¿Qué palabra expresa ese significado?",
        "often": "Ocurre muchas veces, con frecuencia. ¿Qué palabra expresa ese significado?",
        "yesterday": "Te refieres al día anterior a hoy. ¿Qué palabra corresponde?",
        "neverWhy": "Ποτέ significa aquí «nunca»: ni una sola vez. Συχνά significa «a menudo» y χτες, «ayer».",
        "oftenWhy": "Συχνά significa «a menudo»: expresa repetición. Ποτέ significa aquí «nunca» y χτες, «ayer».",
        "yesterdayWhy": "Χτες significa «ayer», un día concreto. Συχνά significa «a menudo» y ποτέ significa aquí «nunca».",
    },
    "pt": {
        "toGreek": "Que palavra grega significa «{meaning}»?",
        "toMeaning": "O que significa «{greek}»?",
        "answer": "«{greek}» significa «{meaning}».",
        "never": "Isso não acontece nem uma única vez. Que palavra transmite esse sentido?",
        "often": "Isso acontece muitas vezes, com frequência. Que palavra transmite esse sentido?",
        "yesterday": "Referes-te ao dia anterior ao de hoje. Que palavra se aplica?",
        "neverWhy": "Ποτέ significa aqui «nunca»: nem uma única vez. Συχνά significa «frequentemente» e χτες, «ontem».",
        "oftenWhy": "Συχνά significa «frequentemente»: indica repetição. Ποτέ significa aqui «nunca» e χτες, «ontem».",
        "yesterdayWhy": "Χτες significa «ontem», um dia específico. Συχνά significa «frequentemente» e ποτέ significa aqui «nunca».",
    },
}
_TIME_EXAMPLES = (
    ("often", "Δουλεύω συχνά το Σάββατο.", {
        "ru": "Я часто работаю по субботам.", "en": "I often work on Saturdays.",
        "zh": "我经常在星期六工作。", "ar": "أعمل غالبًا يوم السبت.",
        "es": "A menudo trabajo los sábados.", "pt": "Trabalho frequentemente aos sábados."}),
    ("never", "Δεν δουλεύω ποτέ το Σάββατο.", {
        "ru": "Я никогда не работаю по субботам.", "en": "I never work on Saturdays.",
        "zh": "我从不在星期六工作。", "ar": "لا أعمل أبدًا يوم السبت.",
        "es": "Nunca trabajo los sábados.", "pt": "Nunca trabalho aos sábados."}),
    ("yesterday", "χτες το πρωί", {
        "ru": "вчера утром", "en": "yesterday morning", "zh": "昨天早上",
        "ar": "أمس صباحًا", "es": "ayer por la mañana", "pt": "ontem de manhã"}),
)


def _text(value, limit=240):
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value if 0 < len(value) <= limit else None


def _norm(value):
    # Tonos is semantic: πότε and ποτέ MUST remain distinct.
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def _tokens(value):
    return set(re.findall(r"[α-ωάέήίόύώϊϋΐΰ]+", _norm(value)))


def _identifier(prefix, *parts):
    raw = json.dumps(parts, ensure_ascii=False, separators=(",", ":")).encode()
    return prefix + "-" + hashlib.sha256(raw).hexdigest()[:16]


def _eligible(card, chapter):
    if not isinstance(card, Mapping) or str(card.get("id", "")).startswith("cyq_"):
        return False
    try:
        return 0 < int(card.get("chapter", 0)) <= chapter and \
            grammar_scope_guard.milestone(card) <= chapter
    except (TypeError, ValueError, KeyError):
        return False


def _catalog(app, evidence, chapter):
    cards = {}
    for name in _MAPS:
        mapping = getattr(app, name, {})
        if isinstance(mapping, Mapping):
            for card in mapping.values():
                if _eligible(card, chapter) and _text(card.get("id"), 96):
                    cards.setdefault(card["id"], card)
    # Tests/adapters may expose only the existing single-card accessor.
    lookup = getattr(app, "book_or_audio_card", None)
    if callable(lookup):
        ids = [e.get("cardId") for e in evidence] + list(_TIME_IDS)
        for cid in ids:
            if not isinstance(cid, str):
                continue
            card = lookup(cid)
            if _eligible(card, chapter) and _text(card.get("id"), 96):
                cards.setdefault(card["id"], card)
    return sorted(cards.values(), key=lambda c: (
        c.get("kind") not in _WORDS, int(c["chapter"]), c["id"]))


def _meaning(card, lang, full=False, english=False):
    translations = card.get("fullTranslations", {}) if full else card
    if not isinstance(translations, Mapping):
        return None, None
    meaning = _text(translations.get(lang))
    if meaning:
        return meaning, lang
    meaning = _text(translations.get("en")) if english else None
    return (meaning, "en") if meaning else (None, None)


def _cloze(card, evidence, lang, english=False):
    greek = _text(evidence.get("clozeGreek"))
    prompt = card.get("prompt", "")
    forms = [card.get("correct")] + list(card.get("acceptedForms") or [])
    forms += list(evidence.get("acceptedAnswers") or [])
    if not greek or not isinstance(prompt, str) or "___" not in prompt:
        return None
    if not any(isinstance(form, str) and
               _norm(prompt.replace("___", form)) == _norm(greek) for form in forms):
        return None
    # Even for grammar-kind cards, check the actual filled sentence's scope.
    if grammar_scope_guard.milestone(
            {"kind": "sentence", "chapter": card["chapter"], "gr": greek}) > evidence["_chapter"]:
        return None
    translation = _text(evidence.get("clozeTranslation"))
    if translation and evidence.get("clozeTranslationLang") == lang:
        return greek, translation, lang
    translation, language = _meaning(card, lang, full=True, english=english)
    return (greek, translation, language) if translation else None


def _pair(card, evidence, lang, english=False):
    if card.get("kind") in ("grammar", "article"):
        return _cloze(card, evidence, lang, english)
    if card.get("kind") not in _LEXICAL:
        return None
    greek = _text(card.get("gr") or card.get("accented"))
    meaning, language = _meaning(card, lang, english=english)
    return (greek, meaning, language) if greek and meaning else None


def _variants(card, direction, lang, value):
    # Existing reviewed aliases prevent synonyms/spelling variants becoming
    # competing "wrong" choices. This helper never changes accepted answers.
    return {_norm(x) for x in accepted_glosses.accepted(card, direction, lang, value)
            if isinstance(x, str)}


def _merge(items, candidate, limit):
    existing = next((x for x in items if x["id"] == candidate["id"]), None)
    if existing:
        existing["evidenceIds"] = list(dict.fromkeys(
            existing["evidenceIds"] + candidate["evidenceIds"]))[:MAX_ANCHORS]
    elif len(items) < limit:
        items.append(candidate)


def _reference(card, evidence, lang):
    pair = _pair(card, evidence, lang, english=True)
    if not pair:
        return None
    greek, meaning, language = pair
    item = {"id": _identifier("ref", card["id"], greek, language),
            "sourceId": card["id"], "evidenceIds": [evidence["evidenceId"]],
            "greek": greek, "meaning": meaning, "meaningLanguage": language}
    family = _TIME_KEY.get(_norm(greek))
    if family:
        item["notes"] = _TIME_NOTES[family]
    return item


def _selected_cards(cards, evidence, lang):
    selected = _text(evidence.get("selected"))
    if not selected:
        return []
    normalized = _norm(selected)
    matches = []
    for card in cards:
        if card.get("kind") not in _LEXICAL:
            continue
        greek = _text(card.get("gr") or card.get("accented"))
        meaning, _ = _meaning(card, lang)
        if greek and (normalized == _norm(greek) or
                      meaning and normalized == _norm(meaning)):
            matches.append(card)
    return matches[:2]


def _example(card, evidence, lang):
    if card.get("kind") in ("grammar", "article"):
        pair = _cloze(card, evidence, lang)
    elif card.get("kind") in ("phrase", "sentence", "order"):
        pair = _pair(card, evidence, lang)
    else:
        return None
    if not pair:
        return None
    greek, translation, language = pair
    if language != lang:
        return None
    return {"id": _identifier("ex", card["id"], greek, lang),
            "sourceId": card["id"], "evidenceIds": [evidence["evidenceId"]],
            "greek": greek, "translation": translation}


def _check(source_id, question, choices, correct, explanation, evidence_ids):
    # Stable rotation, rather than always exposing the correct first choice.
    offset = int(_identifier("check", source_id, question)[-4:], 16) % len(choices)
    rotated = choices[offset:] + choices[:offset]
    return {"id": _identifier("check", source_id, question, rotated),
            "question": question, "choices": rotated, "answerIndex": rotated.index(correct),
            "explanation": explanation, "evidenceIds": evidence_ids}


def _word_check(card, evidence, cards, lang):
    direction = evidence.get("direction")
    if card.get("kind") not in _WORDS or direction not in ("gr-ru", "ru-gr"):
        return None
    pair = _pair(card, evidence, lang)
    if not pair:
        return None
    greek, meaning, _ = pair
    expected = greek if direction == "ru-gr" else meaning
    if _norm(str(evidence.get("answer") or "")) not in _variants(card, direction, lang, expected):
        return None  # A stale/current catalogue mismatch is not a new answer key.
    reverse = "gr-ru" if direction == "ru-gr" else "ru-gr"
    correct = meaning if reverse == "gr-ru" else greek
    correct_greek = _variants(card, "ru-gr", lang, greek)
    correct_meanings = _variants(card, "gr-ru", lang, meaning)
    choices = [correct]
    selected = _selected_cards(cards, evidence, lang)
    pool = selected + sorted(cards, key=lambda c: (
        c.get("chapter") != card.get("chapter"),
        c.get("topic") != card.get("topic"), c["id"]))
    for other in pool:
        if other.get("kind") not in _WORDS or other["id"] == card["id"]:
            continue
        other_pair = _pair(other, evidence, lang)
        if not other_pair:
            continue
        other_greek, other_meaning, _ = other_pair
        if (correct_greek & _variants(other, "ru-gr", lang, other_greek) or
                correct_meanings & _variants(other, "gr-ru", lang, other_meaning)):
            continue
        candidate = other_meaning if reverse == "gr-ru" else other_greek
        if _norm(candidate) not in {_norm(x) for x in choices}:
            choices.append(candidate)
        if len(choices) == 4:
            break
    if len(choices) < 2:
        return None
    label = "toMeaning" if reverse == "gr-ru" else "toGreek"
    return _check(card["id"], _LABELS[lang][label].format(greek=greek, meaning=meaning),
                  choices, correct, _LABELS[lang]["answer"].format(greek=greek, meaning=meaning),
                  [evidence["evidenceId"]])


def _time_support(cards, anchors, lang, chapter, result):
    if chapter < 7:
        return
    members = {}
    for card in cards:
        if card.get("kind") in _WORDS:
            family = _TIME_KEY.get(_norm(card.get("gr", "")))
            if family:
                # The current corpus uses χτες, retaining χθες as a valid variant.
                if family not in members or card.get("gr") == "χτες":
                    members[family] = card
    relevant = []
    for evidence, card in anchors:
        own = _TIME_KEY.get(_norm(card.get("gr", "")))
        if own:
            relevant.append((evidence, own))
    if not relevant:
        return
    evidence_ids = [e["evidenceId"] for e, _ in relevant]
    for family, card in members.items():
        ref = _reference(card, relevant[0][0], lang)
        if ref:
            ref["evidenceIds"] = evidence_ids[:]
            _merge(result["references"], ref, MAX_REFERENCES)
    vocabulary = set().union(*(_tokens(c.get("gr", "")) for c in cards
                              if c.get("kind") in _LEXICAL))
    for family, greek, translations in _TIME_EXAMPLES:
        if family not in members or not _tokens(greek) <= vocabulary:
            continue
        # In particular, πρωί must actually occur in taught source material.
        _merge(result["examples"], {
            "id": _identifier("ex", "authored-summary-time-1", greek, lang),
            "sourceId": "authored-summary-time-1", "evidenceIds": evidence_ids[:],
            "greek": greek, "translation": translations[lang]}, MAX_EXAMPLES)
    # Contextual checks use exactly the three known meanings and a single
    # spelling of yesterday. A variant is never a competing wrong option.
    if set(members) != {"never", "often", "yesterday"}:
        return
    choices = [members[key]["gr"] for key in ("never", "often", "yesterday")]
    for evidence, family in relevant:
        if not family:
            continue
        item = _check("authored-summary-time-1:" + family, _LABELS[lang][family],
                      choices, members[family]["gr"], _LABELS[lang][family + "Why"],
                      [evidence["evidenceId"]])
        _merge(result["checks"], item, MAX_CHECKS)


def build(app, snapshot, evidence, lang, chapter):
    """Return source-bound tutoring candidates; never call a provider or grade."""
    if lang not in LANGUAGES or type(chapter) is not int or not 1 <= chapter <= 20:
        raise ValueError("invalid_teaching_scope")
    result = {"references": [], "examples": [], "checks": [], "constraints": {
        "version": VERSION, "chapter": chapter, "authoredTimeEarliestChapter": 7,
        "scope": "Only current or earlier eligible printed chapters. Quote provided Greek; "
                 "do not invent new Greek sentences or extend grammar from a word alone.",
        "evidence": "Choices are evidence, not causes or mastery. Never correct an accepted "
                    "answer or treat skipped/unverified work as a verified error.",
        "locales": "English fallback references are labelled en and are model support only; "
                   "learner examples/checks are in the requested interface language.",
        "checks": "One optional comprehension check inside completion; no lesson-grade or SRS change.",
    }}
    verified = [dict(e, _chapter=chapter) for e in evidence[:64]
                if isinstance(e, dict) and type(e.get("correct")) is bool and
                not e.get("skipped") and not e.get("unverified") and
                _text(e.get("evidenceId"), 80)]
    verified.sort(key=lambda e: e["correct"])
    selected=set(snapshot.get("summary",{}).get("selectedChapters",range(1,chapter+1)))
    cards = [c for c in _catalog(app, verified, chapter) if c.get("chapter") in selected]
    by_id = {c["id"]: c for c in cards}
    anchors = []
    seen = set()
    for item in verified:
        card = by_id.get(item.get("cardId"))
        if card and item["evidenceId"] not in seen:
            anchors.append((item, card))
            seen.add(item["evidenceId"])
        if len(anchors) == MAX_ANCHORS:
            break
    for item, card in anchors:
        for source in [card] + _selected_cards(cards, item, lang):
            ref = _reference(source, item, lang)
            if ref:
                _merge(result["references"], ref, MAX_REFERENCES)
    # Reserve useful time/frequency examples before generic matches fill the cap.
    _time_support(cards, anchors, lang, chapter, result)
    for item, card in anchors:
        example = _example(card, item, lang)
        if example:
            _merge(result["examples"], example, MAX_EXAMPLES)
        if card.get("kind") in _WORDS:
            target = _tokens(card.get("gr", "")) - {"ο", "η", "το", "οι", "τα"}
            related = 0
            for source in cards:
                if target and target <= _tokens(source.get("gr", "")):
                    example = _example(source, item, lang)
                    if example:
                        _merge(result["examples"], example, MAX_EXAMPLES)
                        related += 1
                    if related == 2:
                        break
    # Contextual checks precede another bare translation when available.
    for item, card in anchors:
        check = _word_check(card, item, cards, lang)
        if check:
            _merge(result["checks"], check, MAX_CHECKS)
    # Bounds apply to UTF-8 bytes as well as counts; retain the highest-priority
    # verified-error candidates first. No arbitrary text is silently truncated.
    while len(json.dumps(result, ensure_ascii=False).encode()) > MAX_SUPPORT_BYTES:
        for key in ("checks", "examples", "references"):
            if len(result[key]) > 1:
                result[key].pop()
                break
        else:
            raise ValueError("teaching_support_too_large")
    return result
