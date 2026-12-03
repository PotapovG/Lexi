"""Printed-chapter views and objective selection for newly generated practice.

Historical catalogue records and saved questions remain immutable. These small
views correct eligibility at the point where a new lesson or practice pool is
built, without renaming answer/progress keys or rewriting completed work.
"""
from collections import defaultdict


REVIEW_BLOCKS = {5: range(1, 5), 10: range(6, 10),
                 15: range(11, 15), 20: range(16, 20)}

# These authored legacy questions require noun genitive (chapter 11) or noun
# plurals (chapter 8). Do not confuse noun genitive with early possessive μου.
_FIRST_CHAPTER = {
    **{f"g2261021_{n:03}": 11 for n in (3, 7, 8, 10)},
    **{f"g2261021_{n:03}": 8 for n in (5, 6)},
    # The five linked questions include της Μαρίας. Move the entire scenario
    # together so an incomplete early block cannot be offered as a lesson.
    **{f"g2261021_{n:03}": 11 for n in range(509, 514)},
}

_VERB_GROUPS = {"verb_A", "verb_B1", "verb_B2", "verb_core", "past", "future", "subjunctive"}
_VERB_OBJECTIVES = {"early_be", "present_omai", "amai_present", "aorist_formation",
                    "aorist_irregular_biography", "future_clitic_order", "tense_transfer",
                    "subjunctive_subjects", "imperative_forms", "imperative_clitics"}


def verb_exercise(card):
    return (card.get("kind") == "verb" or
            card.get("kind") == "grammar" and
            (card.get("group") in _VERB_GROUPS or card.get("grammarObjective") in _VERB_OBJECTIVES))


def chapter(card):
    """Effective chapter for new practice, never an update to the source card."""
    value = int(card.get("chapter", 0))
    if card.get("kind") == "verb" and card.get("curriculum") == "verb":
        value = int(card.get("introducedUnit", 99))
    if card.get("group") == "likes" and 0 < value < 9:
        value = 9
    return max(value, _FIRST_CHAPTER.get(card.get("id"), value))


def views(cards):
    """Return safe copied views where required; preserve every answer and ID."""
    stages = {}
    for card in cards:
        if card.get("scenarioId"):
            key = card["scenarioId"]
            stages[key] = max(stages.get(key, 0), chapter(card))
    result = []
    for card in cards:
        target = chapter(card)
        if card.get("scenarioId"):
            target = max(target, stages[card["scenarioId"]])
        if target != card.get("chapter"):
            card = dict(card, chapter=target, unit=target,
                        curriculumSourceChapter=card.get("chapter"),
                        curriculum_ready_unit=max(target, int(card.get("curriculum_ready_unit", 0))))
        result.append(card)
    return result


def chapter_cards(cards, current, selected=None):
    """Exact selection first; review chapters revisit only their own block."""
    selected = set(selected) if selected is not None else None
    allowed = set(REVIEW_BLOCKS[current]) | {current} if current in REVIEW_BLOCKS else None
    return [card for card in views(cards)
            if (selected is None or card.get("chapter") in selected)
            and (allowed is None or card.get("chapter") in allowed)]


def objective_count(cards, current):
    return len({c["grammarObjective"] for c in cards
                if c.get("chapter") == current and c.get("grammarObjective")})


def objective_cards(cards, current, limit, rng):
    """Cover every current objective, then vary examples evenly across them."""
    groups = defaultdict(list)
    for card in cards:
        if card.get("chapter") == current and card.get("grammarObjective"):
            groups[card["grammarObjective"]].append(card)
    if len(groups) > limit:
        raise ValueError("too_many_chapter_objectives")
    keys = sorted(groups)
    rng.shuffle(keys)
    for group in groups.values():
        rng.shuffle(group)
    chosen = []
    while len(chosen) < limit and any(groups.values()):
        for key in keys:
            if groups[key] and len(chosen) < limit:
                chosen.append(groups[key].pop())
    return chosen


def scenario_chapters(current):
    """Earlier scenarios belong in their review block, not every later lesson."""
    return set(REVIEW_BLOCKS.get(current, ())) | {current}
