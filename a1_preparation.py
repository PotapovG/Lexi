"""Teacher-defined A1 preparation over Lexi's authoritative catalogue.

The handout is a coverage plan, not an official exam specification. All scored
practice is delegated to the existing Weak Points engine. This read model adds
no grade/SRS tables, no provider calls, and no inferred exam-readiness score.
"""
from __future__ import annotations

import collections
import copy
import datetime as dt
import functools
import json
from pathlib import Path

import adaptive_practice as adaptive

LANGUAGES = adaptive.LANGUAGES
MAX_CHAPTER = 9
ALL_TITLE = {
    "ru": "Все темы подготовки", "en": "All preparation topics",
    "zh": "全部备考主题", "ar": "جميع موضوعات التحضير",
    "es": "Todos los temas de preparación", "pt": "Todos os temas de preparação",
}
PREPARATION_TITLE = {
    "ru": "Подготовка к А1", "en": "A1 preparation", "zh": "A1 备考",
    "ar": "التحضير للمستوى A1", "es": "Preparación para A1",
    "pt": "Preparação para A1",
}


@functools.lru_cache(maxsize=1)
def source():
    data = json.loads((Path(__file__).parent / "content" / "a1_preparation.json").read_text())
    sections = data.get("topics", []) + data.get("dialogues", [])
    ids = {"all"}
    for section in sections:
        if not isinstance(section.get("id"), str) or section["id"] in ids:
            raise ValueError("invalid_preparation_catalogue")
        ids.add(section["id"])
        for objective in section.get("objectives", []):
            if (not isinstance(objective.get("id"), str) or objective["id"] in ids
                    or not isinstance(objective.get("cardIds"), list)):
                raise ValueError("invalid_preparation_catalogue")
            ids.add(objective["id"])
    return data


def localize(value, lang):
    """Select authored translations without substituting another locale."""
    if isinstance(value, dict):
        if any(key in LANGUAGES for key in value):
            translated = value.get(lang)
            if not isinstance(translated, str):
                raise ValueError("missing_preparation_translation")
            return translated
        return {key: localize(item, lang) for key, item in value.items()
                if key != "cardIds"}
    if isinstance(value, list):
        return [localize(item, lang) for item in value]
    return copy.deepcopy(value)


def sections():
    data = source()
    return data.get("topics", []) + data.get("dialogues", [])


def _ids(item):
    return set(item.get("cardIds", [])) | {
        cid for objective in item.get("objectives", []) for cid in objective.get("cardIds", [])
    }


def _resolve(identifier):
    if not isinstance(identifier, str) or not 1 <= len(identifier) <= 100:
        raise ValueError("invalid_preparation_objective")
    if identifier == "all":
        return {"id": "all", "title": ALL_TITLE,
                "cardIds": sorted({cid for item in sections() for cid in _ids(item)}),
                "chapters": list(range(1, MAX_CHAPTER + 1)), "pages": []}, None
    for section in sections():
        if section["id"] == identifier:
            return section, section
        for objective in section.get("objectives", []):
            if objective["id"] == identifier:
                return objective, section
    raise ValueError("invalid_preparation_objective")


def coverage_groups(identifier):
    """Finite queues for breadth within a teacher-selected plan."""
    item, _ = _resolve(identifier)
    groups = sections() if identifier == "all" else item.get("objectives", []) or [item]
    return [(group["id"], _ids(group)) for group in groups]


def _eligible(materials):
    cards, _, _, ready, listening_on, _ = materials
    result = {}
    for card in cards:
        chapter = card.get("chapter")
        if type(chapter) is not int or not 1 <= chapter <= MAX_CHAPTER:
            continue
        if not adaptive.classify(card):
            continue
        if card["kind"] == "listening" and (not listening_on or not card.get("audioVariants")):
            continue
        if card["kind"] == "verb" and card.get("introducedUnit", 99) > MAX_CHAPTER:
            continue
        if ready(card) > MAX_CHAPTER:
            continue
        result[card["id"]] = card
    return result


def plan(identifier, materials, *, eligible=None):
    item, section = _resolve(identifier)
    eligible = _eligible(materials) if eligible is None else eligible
    allowed = _ids(item)
    cards = [eligible[cid] for cid in sorted(allowed) if cid in eligible]
    skills = ("reading", "words", "listening", "grammar", "writing", "dialogue")
    selected = {adaptive.classify(card)[2] for card in cards}
    return {
        "objectiveId": identifier, "item": item, "section": section,
        "cards": cards, "skills": [skill for skill in skills if skill in selected],
        "chapters": sorted({card["chapter"] for card in cards}),
        "unavailableCardCount": len(allowed - set(eligible)),
    }


def pool(identifier, materials):
    eligible = _eligible(materials)
    chosen = plan(identifier, materials, eligible=eligible)
    items = [dict(id=card["id"], type="quiz", card=card, chapter=card["chapter"],
                  skill=adaptive.classify(card)[2]) for card in chosen["cards"]]
    maximum = max(chosen["chapters"], default=0)
    # Distractors may use earlier known material but cannot cross this named
    # preparation's ceiling or reintroduce a prerequisite from a later chapter.
    scoped = [card for card in eligible.values()
              if card["chapter"] <= maximum and materials[3](card) <= maximum]
    return items, scoped


def navigation(identifier, lang, materials):
    item, section = _resolve(identifier)
    return {
        "objectiveId": identifier,
        "title": localize(item["title"], lang),
        "sectionId": section["id"] if section else "all",
        "sectionTitle": localize(section["title"], lang) if section else ALL_TITLE[lang],
        "sourcePages": copy.deepcopy(item.get("pages", (section or {}).get("pages", []))),
        "sourceChapters": copy.deepcopy(item.get("chapters", (section or {}).get("chapters", []))),
        "returnAvailable": True,
    }


def _dialogue_events(db, uid, catalog, cutoff, until):
    # A dialogue's gaps ask for different words. Existing aggregate adaptive
    # priorities collapse a card into one target; coverage must preserve a
    # later wrong gap instead of hiding it behind the first correct gap.
    rows = db.execute("""SELECT id,card_key,correct,created_at FROM attempts
        WHERE user_id=? AND kind='dialogue' AND assisted=0
        AND created_at>=? AND created_at<=?
        ORDER BY id DESC LIMIT ?""",
        (uid, cutoff.isoformat(timespec="seconds"), adaptive._stamp(until),
         adaptive.MAX_SOURCE_EVENTS + 1)).fetchall()
    result, last_seen = [], {}
    for row in reversed(rows[:adaptive.MAX_SOURCE_EVENTS]):
        cid, _, direction = row["card_key"].partition(":")
        card = catalog.get(cid)
        if not card or card.get("kind") != "dialogue" or not direction.startswith("gap"):
            continue
        index = direction[3:]
        if not index.isdigit() or int(index) >= len(card.get("gaps", [])):
            continue
        moment = adaptive._moment(row["created_at"])
        target = adaptive._target(card) + ":" + direction
        previous = last_seen.get(target)
        last_seen[target] = moment.timestamp()
        if previous is not None and moment.timestamp() - previous < adaptive.REPEAT_SECONDS:
            continue
        result.append(dict(card=card, correct=bool(row["correct"]),
                           time=moment.timestamp(), source="quiz:" + str(row["id"]).zfill(20),
                           responseType="choice", target=adaptive._target(card), responseTarget=target))
    return result, len(rows) > adaptive.MAX_SOURCE_EVENTS


def _history(db, uid, materials):
    """Existing bounded independent first responses, not duplicated ledgers."""
    now = adaptive._moment()
    catalog, aliases, lexical = adaptive._catalog(materials, list(range(1, MAX_CHAPTER + 1)))
    cutoff = now - dt.timedelta(days=adaptive.DAYS)
    events, truncated = adaptive._histories(db, uid, catalog, aliases, lexical, cutoff, now)
    dialogue_events, dialogue_truncated = _dialogue_events(db, uid, catalog, cutoff, now)
    events = [event for event in events if event["card"].get("kind") != "dialogue"] + dialogue_events
    truncated = truncated or dialogue_truncated
    by_target = collections.defaultdict(list)
    for event in events:
        by_target[event["target"]].append(event)
    durable, due = set(), set()
    for row in db.execute("SELECT card_key,attempts,miss_debt FROM progress WHERE user_id=?", (uid,)):
        cid = row["card_key"].split(":", 1)[0]
        if row["attempts"] > 0:
            durable.add(cid)
        if row["miss_debt"] > 0:
            due.add(cid)
    return by_target, durable, due, truncated


def _progress(cards, history):
    by_target, durable, due, truncated = history
    ids = {card["id"] for card in cards}
    targets = {adaptive._target(card) for card in cards}
    events = sorted((event for target in targets for event in by_target.get(target, [])),
                    key=lambda event: (event["time"], event["source"]))
    # Retained answers are bounded per objective while card coverage remains
    # durable. A rapid retry cannot turn a revealed answer into new evidence.
    latest = {}
    for event in events:
        latest[(event.get("responseTarget", event["target"]), event["responseType"])] = event
    observed_targets = {event["target"] for event in events}
    recent_cards = {card["id"] for card in cards if adaptive._target(card) in observed_targets}
    practiced = (ids & durable) | recent_cards
    recent_errors = {event["target"] for event in latest.values() if not event["correct"]}
    error_cards = {card["id"] for card in cards if adaptive._target(card) in recent_errors}
    result = dict(
        availableCards=len(ids), practicedCards=len(practiced), unseenCards=len(ids - practiced),
        answers=len(events), correctAnswers=sum(event["correct"] for event in events),
        recentCards=len(recent_cards), errorCards=len(error_cards), dueCards=len(ids & due),
        typedAnswers=sum(event["responseType"] == "typed" for event in events),
        typedCorrect=sum(event["responseType"] == "typed" and event["correct"] for event in events),
        choiceAnswers=sum(event["responseType"] == "choice" for event in events),
        choiceCorrect=sum(event["responseType"] == "choice" and event["correct"] for event in events),
        windowDays=adaptive.DAYS, truncated=truncated,
        recentAccuracy=round(100 * sum(event["correct"] for event in events) / len(events)) if events else None,
    )
    result["status"] = ("unavailable" if not ids else "not_started" if not practiced else
                        "needs_practice" if error_cards or ids & due else "practising")
    return result


def get(db, uid, lang, materials):
    if lang not in LANGUAGES:
        raise ValueError("invalid_language")
    data = source()
    eligible = _eligible(materials)
    history = _history(db, uid, materials)
    result = localize(data, lang)
    result.update(id=data.get("id", "teacher-a1-2026-12"),
                  title=localize(data.get("title", PREPARATION_TITLE), lang),
                  lang=lang, progressWindowDays=adaptive.DAYS, practiceId="all",
                  maxChapter=MAX_CHAPTER)
    objectives_seen = 0
    objectives_count = 0
    for group in ("topics", "dialogues"):
        for section in result.get(group, []):
            chosen = plan(section["id"], materials, eligible=eligible)
            section.update(practiceId=section["id"], cardCount=len(chosen["cards"]),
                           unavailableCardCount=chosen["unavailableCardCount"],
                           progress=_progress(chosen["cards"], history))
            for objective in section.get("objectives", []):
                chosen = plan(objective["id"], materials, eligible=eligible)
                objective.update(practiceId=objective["id"], cardCount=len(chosen["cards"]),
                                 unavailableCardCount=chosen["unavailableCardCount"],
                                 progress=_progress(chosen["cards"], history))
                objectives_count += 1
                objectives_seen += objective["progress"]["practicedCards"] > 0
    all_cards = plan("all", materials, eligible=eligible)["cards"]
    result["summary"] = dict(_progress(all_cards, history), objectivesTotal=objectives_count,
                             practicedObjectives=objectives_seen)
    return result


def validate(materials):
    """Structural coverage check; does not certify Greek or exam readiness."""
    eligible = _eligible(materials)
    counts = collections.Counter()
    for lang in LANGUAGES:
        localize(source(), lang)
    for section in sections():
        if not section.get("objectives"):
            raise ValueError("empty_preparation_section:" + section["id"])
        for objective in section["objectives"]:
            ids = objective["cardIds"]
            if not ids or len(ids) != len(set(ids)) or not set(ids) <= set(eligible):
                raise ValueError("unavailable_preparation_cards:" + objective["id"])
            counts["objectives"] += 1
            counts["assignments"] += len(ids)
    counts["cards"] = len(plan("all", materials, eligible=eligible)["cards"])
    counts["topics"] = len(source().get("topics", []))
    counts["dialogues"] = len(source().get("dialogues", []))
    return dict(counts)
