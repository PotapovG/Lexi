"""Deterministic, account-owned recommendations inside existing Lexi practice.

This is a read model over authoritative outcomes, not grading or SRS. Quiz
outcomes come from attempts; lesson evidence contributes only types which do
not call mark(), so an answer is never counted twice. Auxiliary outcomes begin
at deployment for Flashcards, vocabulary and legacy Life. No historical
per-item Flashcard errors or missing answer text are reconstructed.
"""
from __future__ import annotations

import collections
import datetime as dt
import functools
import json
import unicodedata

import ai_insights_rules as rules

DAYS = 30
MAX_SOURCE_EVENTS = 3000
MAX_AUX_EVENTS = 3000
TOPIC_WINDOW = 20
REPEAT_SECONDS = 600
LANGUAGES = tuple(rules.LANGUAGES)
EXCLUDED_PREFIXES = ("cyq_", "cyv_")
AUX_ACTIVITIES = frozenset(("anki", "flashcards", "vocab", "vocabulary", "life"))

# Authored navigation titles; the established rule classifier remains the
# source of focus IDs. These labels make grammar recommendations actionable.
TITLES = {
    "meaning": ("Значения слов", "Word meanings", "词义", "معاني الكلمات", "Significados de palabras", "Significados das palavras"),
    "meaning_context": ("Смысл предложений", "Sentence meaning", "句意", "معنى الجمل", "Significado de las frases", "Significado das frases"),
    "reading": ("Чтение и поиск фактов", "Reading for facts", "阅读与查找事实", "القراءة واستخراج المعلومات", "Lectura y búsqueda de datos", "Leitura e identificação de factos"),
    "article": ("Род и падеж артикля", "Article gender and case", "冠词的性与格", "جنس أداة التعريف وحالتها", "Género y caso del artículo", "Género e caso do artigo"),
    "case": ("Артикли и падежные формы", "Articles and case forms", "冠词与格形式", "أدوات التعريف وصيغ الحالات", "Artículos y formas de caso", "Artigos e formas de caso"),
    "gender": ("Артикли по роду", "Articles by gender", "按性选择冠词", "أدوات التعريف حسب الجنس", "Artículos según el género", "Artigos por género"),
    "agreement": ("Согласование прилагательных", "Adjective agreement", "形容词的一致关系", "مطابقة الصفات", "Concordancia de adjetivos", "Concordância dos adjetivos"),
    "possessive": ("Притяжательные местоимения", "Possessive pronouns", "物主代词", "ضمائر الملكية", "Pronombres posesivos", "Pronomes possessivos"),
    "likes": ("μου αρέσει и μου αρέσουν", "μου αρέσει and μου αρέσουν", "μου αρέσει 与 μου αρέσουν", "μου αρέσει وμου αρέσουν", "μου αρέσει y μου αρέσουν", "μου αρέσει e μου αρέσουν"),
    "comparison": ("Сравнение и согласование", "Comparatives and agreement", "比较级与一致关系", "المقارنة والمطابقة", "Comparativos y concordancia", "Comparativos e concordância"),
    "past": ("Формы прошедшего времени", "Past-tense forms", "过去时形式", "صيغ الماضي", "Formas del pasado", "Formas do passado"),
    "future": ("Будущее время с θα", "Future forms with θα", "带 θα 的将来时", "المستقبل مع θα", "Futuro con θα", "Futuro com θα"),
    "subjunctive": ("Конструкции с να", "Constructions with να", "带 να 的结构", "تراكيب مع να", "Construcciones con να", "Construções com να"),
    "schedule": ("Время и расписание", "Time and schedules", "时间与日程", "الوقت والجداول", "Horas y horarios", "Horas e horários"),
    "clock": ("Как сказать время", "Telling the time", "表达时间", "التعبير عن الوقت", "Decir la hora", "Dizer as horas"),
    "duration": ("Продолжительность действий", "Duration of activities", "活动的持续时间", "مدة الأنشطة", "Duración de las actividades", "Duração das atividades"),
    "weather": ("Описание погоды", "Describing the weather", "描述天气", "وصف الطقس", "Describir el tiempo", "Descrever o tempo"),
    "phonetic": ("Буквы и слоги", "Letters and syllables", "字母与音节", "الحروف والمقاطع", "Letras y sílabas", "Letras e sílabas"),
    "consonant": ("Сочетания согласных", "Consonant combinations", "辅音组合", "تركيبات الحروف الساكنة", "Combinaciones de consonantes", "Combinações de consoantes"),
    "review_scenario": ("Грамматика в коротких историях", "Grammar in short stories", "短篇故事中的语法", "القواعد في قصص قصيرة", "Gramática en historias breves", "Gramática em histórias breves"),
    "gamma_review": ("Глаголы, одежда и цвета", "Verbs, clothing and colours", "动词、服装与颜色", "الأفعال والملابس والألوان", "Verbos, ropa y colores", "Verbos, roupa e cores"),
    "plural": ("Единственное и множественное число", "Singular and plural", "单数与复数", "المفرد والجمع", "Singular y plural", "Singular e plural"),
    "enclitic": ("Ударение с короткими местоимениями", "Stress with short pronouns", "短代词与重音", "النبرة مع الضمائر القصيرة", "Acento con pronombres breves", "Acento com pronomes breves"),
    "stress": ("Ударение и слоги", "Stress and syllables", "重音与音节", "النبرة والمقاطع", "Acento y sílabas", "Acento e sílabas"),
    "order": ("Порядок слов", "Word order", "词序", "ترتيب الكلمات", "Orden de palabras", "Ordem das palavras"),
    "life": ("Построение фраз", "Building sentences", "组织句子", "بناء الجمل", "Construcción de frases", "Construção de frases"),
    "verb_core": ("Формы частых глаголов", "Common verb forms", "常用动词形式", "صيغ الأفعال الشائعة", "Formas de verbos frecuentes", "Formas de verbos frequentes"),
}
VERB_TITLES = (
    "Спряжение глаголов {group}", "Verb conjugation {group}", "{group} 类动词变位",
    "تصريف الأفعال {group}", "Conjugación de verbos {group}", "Conjugação de verbos {group}",
)


def _moment(now=None):
    if now is None:
        return dt.datetime.now(dt.timezone.utc)
    if isinstance(now, (int, float)):
        return dt.datetime.fromtimestamp(now, dt.timezone.utc)
    value = dt.datetime.fromisoformat(now) if isinstance(now, str) else now
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt.timezone.utc)
    return value.astimezone(dt.timezone.utc)


def _stamp(now=None):
    return _moment(now).isoformat(timespec="microseconds")


def _normal(value):
    return unicodedata.normalize("NFC", " ".join(str(value).casefold().split()))


def _has_table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS adaptive_aux_outcomes (
        user_id TEXT NOT NULL, event_key TEXT NOT NULL,
        card_id TEXT NOT NULL, kind TEXT NOT NULL, greek TEXT NOT NULL,
        chapter INTEGER, response_type TEXT NOT NULL, activity TEXT NOT NULL,
        context_key TEXT NOT NULL, created_at TEXT NOT NULL, correct INTEGER NOT NULL,
        PRIMARY KEY(user_id,event_key)
    )""")
    db.execute("""CREATE INDEX IF NOT EXISTS ix_adaptive_aux_recent
        ON adaptive_aux_outcomes(user_id,created_at)""")


def record_aux(db, uid, event_key, card, correct, activity, *,
               response_type="choice", direction="", context_key="", now=None):
    """Record a new server-scored non-quiz outcome in its existing transaction.

    card is catalogue metadata, never a submitted answer. Vocabulary/Flashcards
    can pass a word without a printed chapter; it is later matched to currently
    eligible book words by Greek. direction is accepted for integration symmetry,
    but no source text or answer is retained. The source receipt/revision owns
    replay protection; the unique event key also makes this insert idempotent.
    """
    if type(correct) is not bool or activity not in AUX_ACTIVITIES:
        raise ValueError("invalid_adaptive_outcome")
    if response_type not in ("choice", "typed") or not isinstance(event_key, str) or not 1 <= len(event_key) <= 200:
        raise ValueError("invalid_adaptive_outcome")
    cid = card.get("id")
    if not isinstance(cid, str) or not cid or len(cid) > 160:
        raise ValueError("invalid_adaptive_card")
    if cid.startswith(EXCLUDED_PREFIXES + ("a1-",)) or card.get("kind") == "culture":
        return False
    if not isinstance(context_key, str) or len(context_key) > 200:
        raise ValueError("invalid_adaptive_context")
    schema(db)
    chapter = card.get("chapter")
    if type(chapter) is not int or not 1 <= chapter <= 20:
        chapter = None
    kind = card.get("kind") or ("life" if activity == "life" else "word")
    greek = str(card.get("gr", ""))[:500] if kind in ("word", "number", "lexicon") else ""
    inserted = db.execute("""INSERT OR IGNORE INTO adaptive_aux_outcomes
        (user_id,event_key,card_id,kind,greek,chapter,response_type,activity,context_key,created_at,correct)
        VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
        (uid, event_key, cid, kind, greek, chapter, response_type, activity, context_key,
         _stamp(now), int(correct))).rowcount == 1
    cutoff = _stamp(_moment(now) - dt.timedelta(days=DAYS))
    db.execute("DELETE FROM adaptive_aux_outcomes WHERE user_id=? AND created_at<?", (uid, cutoff))
    db.execute("""DELETE FROM adaptive_aux_outcomes WHERE user_id=? AND event_key NOT IN (
        SELECT event_key FROM adaptive_aux_outcomes WHERE user_id=?
        ORDER BY created_at DESC,event_key DESC LIMIT ?)""", (uid, uid, MAX_AUX_EVENTS))
    return inserted


def response_type(card):
    """The actual response form, shared by recommendation and lesson filters."""
    return "typed" if card.get("typedAnswer") is True or card.get("kind") == "life" or card.get("type") == "life" else "choice"


def classify(card):
    # Reading exercises borrowed by Weak Points are practice, not exam results.
    if card.get("kind") == "reading":
        return "reading", "meaning", "reading"
    return rules.classify(card)


def _title(card, focus, guide, lang):
    index = LANGUAGES.index(lang)
    group = str(card.get("group", ""))
    verb_group = group.removeprefix("verb_")
    if focus.startswith("verb:") and verb_group in ("A", "B1", "B2", "G1", "G2", "Α", "Β1", "Β2", "Γ1", "Γ2"):
        visible = {"A": "Α", "B1": "Β1", "B2": "Β2", "G1": "Γ1", "G2": "Γ2"}.get(verb_group, verb_group)
        return VERB_TITLES[index].format(group=visible)
    labels = TITLES.get(focus) or TITLES.get(group) or TITLES.get(card.get("kind"))
    if labels:
        return labels[index]
    # Existing localized guidance is a safe fallback, never an internal group ID.
    return rules.guidance(guide, lang)["title"]


def title_for(card, lang):
    """Localized concrete rule title for the existing practice screen."""
    if lang not in LANGUAGES:
        raise ValueError("invalid_language")
    classified = classify(card)
    return _title(card, classified[0], classified[1], lang) if classified else None


def focus_title(focus, lang, materials=None):
    """Resolve the same title from a validated existing Weak Points focus."""
    if materials:
        card = next((c for c in materials[0] if classify(c) and classify(c)[0] == focus), None)
        if card:
            return title_for(card, lang)
    kind = {"meaning": "word", "meaning_context": "sentence", "stress": "accent"}.get(focus, focus.split(":", 1)[0])
    card = dict(kind=kind, group=focus.split(":", 1)[1] if ":" in focus else kind)
    return title_for(card, lang)


def _life_cards():
    import greek_life
    return [dict(card, kind="life") for card in greek_life.SCENES]


@functools.lru_cache(maxsize=1)
def _reading_cards():
    import exam_content
    cards = []
    for n in range(1, 21):
        paper = exam_content.get_paper(f"a1-{n:02}")
        for fact in paper["reading"][0]["facts"]:
            cards.append(dict(id=paper["id"] + ":" + fact["id"], kind="reading",
                              chapter=10, requiredChapters=paper["chapters"]))
    return cards


def _catalog(materials, chapters):
    cards, vocabulary, _, ready, listening_on, _ = materials
    maximum = max(chapters, default=0)
    eligible = {}
    for card in cards:
        cid = str(card.get("id", ""))
        if (not cid or cid.startswith(EXCLUDED_PREFIXES + ("a1-",)) or
                card.get("chapter") not in chapters or not classify(card)):
            continue
        if card.get("kind") == "listening" and (not listening_on or not card.get("audioVariants")):
            continue
        if card.get("kind") == "verb" and card.get("introducedUnit", 99) > maximum:
            continue
        try:
            if ready(card) > maximum:
                continue
        except (KeyError, TypeError, ValueError):
            continue
        eligible[cid] = card
    for card in _life_cards():
        if card.get("chapter") in chapters:
            eligible[card["id"]] = card
    if set(range(1, 11)) <= set(chapters):
        for card in _reading_cards():
            if set(card["requiredChapters"]) <= set(chapters):
                eligible[card["id"]] = card
    lexical = collections.defaultdict(list)
    for card in eligible.values():
        if card.get("kind") in ("word", "number", "lexicon") and card.get("gr"):
            lexical[_normal(card["gr"])].append(card)
    aliases = {}
    for word in vocabulary:
        matches = lexical.get(_normal(word.get("gr", "")))
        if matches:
            aliases[word["id"]] = matches[0]
    return eligible, aliases, lexical


def _target(card):
    if card.get("kind") in ("word", "number", "lexicon"):
        return "lex:" + _normal(card.get("gr", card["id"]))
    return str((card.get("sourceId") or card.get("semanticId") or card["id"])
               if card.get("kind") == "listening" else card.get("semanticId") or card["id"])


def _histories(db, uid, catalog, aliases, lexical, cutoff, until):
    events = []
    truncated = False

    def add(card, correct, stamp, source, response=None):
        if card is None or type(correct) is not bool:
            return
        try:
            moment = _moment(stamp)
        except (ValueError, TypeError, AttributeError):
            return
        if not cutoff <= moment <= until:
            return
        focus, guide, skill = classify(card)
        form = response or response_type(card)
        if form not in ("typed", "choice"):
            return
        events.append(dict(card=card, correct=correct, time=moment.timestamp(),
                           source=source, responseType=form, focus=focus,
                           guide=guide, skill=skill, target=_target(card)))

    if _has_table(db, "attempts"):
        rows = db.execute("""SELECT id,card_key,correct,created_at,assisted FROM attempts
            WHERE user_id=? AND created_at>=? AND created_at<=? AND assisted=0
            AND kind!='culture' ORDER BY id DESC LIMIT ?""",
            (uid, cutoff.isoformat(timespec="seconds"), _stamp(until), MAX_SOURCE_EVENTS + 1)).fetchall()
        truncated |= len(rows) > MAX_SOURCE_EVENTS
        for row in reversed(rows[:MAX_SOURCE_EVENTS]):
            cid = row["card_key"].split(":", 1)[0]
            card = catalog.get(cid)
            # Actual exams never feed this read model.
            if cid.startswith(EXCLUDED_PREFIXES + ("a1-",)):
                continue
            add(card, bool(row["correct"]), row["created_at"], "quiz:" + str(row["id"]).zfill(20))

    if _has_table(db, "lesson_evidence_answers") and _has_table(db, "lesson_evidence_runs"):
        rows = db.execute("""SELECT a.evidence,a.created_at,a.run_id,a.ordinal
            FROM lesson_evidence_answers a JOIN lesson_evidence_runs r
              ON r.user_id=a.user_id AND r.run_id=a.run_id
            WHERE a.user_id=? AND a.created_at>=? AND a.created_at<=?
            ORDER BY a.created_at DESC,a.run_id DESC,a.ordinal DESC LIMIT ?""",
            (uid, cutoff.isoformat(timespec="seconds"), _stamp(until), MAX_SOURCE_EVENTS + 1)).fetchall()
        truncated |= len(rows) > MAX_SOURCE_EVENTS
        for row in reversed(rows[:MAX_SOURCE_EVENTS]):
            try:
                item = json.loads(row["evidence"])
            except (TypeError, ValueError):
                continue
            q, result = item.get("question", {}), item.get("result", {})
            # Quiz evidence duplicates attempts. Only these bypass mark().
            if (q.get("type") not in ("life", "lexicon", "reading") or
                    item.get("firstSubmission") is not True or item.get("skipped") or
                    item.get("unverified") or item.get("assisted") is True or
                    result.get("skipped") or result.get("unverified")):
                continue
            cid = item.get("cardId")
            card = catalog.get(cid) or aliases.get(cid)
            add(card, result.get("correct"), row["created_at"],
                "lesson:" + row["run_id"] + ":" + str(row["ordinal"]).zfill(6),
                "typed" if q.get("type") == "life" or q.get("typedAnswer") is True else "choice")

    if _has_table(db, "adaptive_aux_outcomes"):
        rows = db.execute("""SELECT rowid AS insertion_order,* FROM adaptive_aux_outcomes
            WHERE user_id=? AND created_at>=? AND created_at<=?
            ORDER BY created_at DESC,event_key DESC LIMIT ?""",
            (uid, cutoff.isoformat(timespec="seconds"), _stamp(until), MAX_AUX_EVENTS + 1)).fetchall()
        truncated |= len(rows) > MAX_AUX_EVENTS
        for row in reversed(rows[:MAX_AUX_EVENTS]):
            if row["activity"] not in AUX_ACTIVITIES:
                continue
            card = catalog.get(row["card_id"]) or aliases.get(row["card_id"])
            if not card and row["kind"] in ("word", "number", "lexicon"):
                matches = lexical.get(_normal(row["greek"]))
                card = matches[0] if matches else None
            add(card, bool(row["correct"]), row["created_at"], "aux:" + str(row["insertion_order"]).zfill(20), row["response_type"])
    events.sort(key=lambda e: (e["time"], e["source"]))

    # A just-revealed answer is neither another independent error nor proof of
    # recovery. Keep the first response to a semantic target in each short block,
    # even if it is repeated in another mode/direction or under a vocabulary ID.
    independent, last_seen, first_in_block = [], {}, {}
    for event in events:
        key = (event["focus"], event["responseType"], event["target"])
        previous = last_seen.get(key)
        last_seen[key] = event["time"]
        if previous is not None and event["time"] - previous < REPEAT_SECONDS:
            # Different ledgers can have only second-precision timestamps.
            # When their order is unknowable, do not let an immediate copied
            # correct response hide a simultaneous recorded error.
            index = first_in_block[key]
            first = independent[index]
            if (event["time"] == first["time"] and first["correct"] and not event["correct"]
                    and event["source"].split(":", 1)[0] != first["source"].split(":", 1)[0]):
                independent[index] = event
            continue
        first_in_block[key] = len(independent)
        independent.append(event)
    return independent, truncated


def _debt(events):
    value = 0
    for event in events:
        value = max(0, value - 1) if event["correct"] else min(7, value + 2)
    return value


def profile(db, uid, materials, selected_chapters, lang, now=None):
    """Return bounded internal priorities and public recommendation data.

    cardScores includes canonical IDs only when recent independent outcomes
    exist. A value of zero deliberately overrides obsolete local backlog debt.
    byKey/topics have separate typed/choice denominators; topic score promotes
    different eligible cards practicing the same observed requirement.
    """
    if lang not in LANGUAGES:
        raise ValueError("invalid_language")
    chapters = sorted(set(c for c in selected_chapters if type(c) is int and 1 <= c <= 20))
    base = dict(status="empty_scope" if not chapters else "collecting", items=[],
                topics=[], byKey={}, cardScores={}, observedAnswers=0,
                windowDays=DAYS, truncated=False)
    if not chapters:
        return base
    until = _moment(now)
    catalog, aliases, lexical = _catalog(materials, chapters)
    events, truncated = _histories(db, uid, catalog, aliases, lexical,
                                  until - dt.timedelta(days=DAYS), until)
    groups, direct, availability = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    for card in catalog.values():
        focus, _, _ = classify(card)
        availability[focus + ":" + response_type(card)].append(card)
    for event in events:
        key = event["focus"] + ":" + event["responseType"]
        groups[key].append(event)
        direct[(event["target"], event["responseType"])].append(event)
    target_cards = collections.defaultdict(list)
    for card in catalog.values():
        target_cards[_target(card)].append(card)
    for (target, form), values in direct.items():
        debt = _debt(values[-TOPIC_WINDOW:])
        for card in target_cards[target]:
            # Vocabulary aliases share semantic targets. The two response
            # forms still remain distinct when a card can occur under both.
            cid = card["id"]
            base["cardScores"][cid] = max(base["cardScores"].get(cid, 0), debt)
    topics = []
    for key, history in groups.items():
        values = history[-TOPIC_WINDOW:]
        sample = values[-1]
        errors = [event for event in values if not event["correct"]]
        counts = dict(answers=len(values), correct=len(values)-len(errors), errors=len(errors),
                      targets=len({e["target"] for e in values}),
                      errorTargets=len({e["target"] for e in errors}))
        debt = _debt(values)
        candidates = availability.get(key, [])
        # Two different failed contexts are the minimum to suggest a pattern.
        qualified = counts["errors"] >= 2 and counts["errorTargets"] >= 2
        score = round(debt * (1 + counts["errors"] / counts["answers"]), 3) if qualified and candidates else 0
        topic = dict(id=key, focus=sample["focus"], title=_title(sample["card"], sample["focus"], sample["guide"], lang),
                     skill=sample["skill"], responseType=sample["responseType"], counts=counts,
                     chapters=sorted({chapter for c in candidates for chapter in c.get("requiredChapters", [c["chapter"]])}),
                     availableCount=len(candidates), debt=debt, score=score,
                     reasonKey="repeated_errors", lastObservedAt=_stamp(sample["time"]),
                     activities=sorted({e["source"].split(":", 1)[0] for e in values}))
        topics.append(topic)
    topics.sort(key=lambda x: (-x["score"], -x["counts"]["errorTargets"], x["id"]))
    base["topics"] = topics
    base["byKey"] = {topic["id"]: topic for topic in topics}
    base["items"] = [{k: topic[k] for k in ("id", "focus", "title", "skill", "responseType",
                    "counts", "chapters", "availableCount", "reasonKey")}
                     for topic in topics if topic["score"] > 0][:3]
    base.update(observedAnswers=len(events), truncated=truncated)
    base["status"] = "ready" if base["items"] else "clear" if len(events) >= 4 else "collecting"
    return base


def recommendations(db, uid, materials, chapters, lang, now=None):
    return public(profile(db, uid, materials, chapters, lang, now))


def public(value):
    """Do not expose internal debt, catalogue objects, or learner answer text."""
    return {key: value[key] for key in ("status", "items", "observedAnswers", "windowDays", "truncated")}


def card_priority(value, card, response_type=None):
    classified = classify(card)
    if not classified:
        return 0
    form = response_type or globals()["response_type"](card)
    topic = value.get("byKey", {}).get(classified[0] + ":" + form)
    return topic["score"] if topic else 0
