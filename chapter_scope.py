"""Shared, catalog-backed chapter selection for guided and focused practice."""
from catalog_v2 import CHAPTERS


def catalog():
    return [{"id": c["id"], "title": c["title"], "en": c["en"]}
            for c in CHAPTERS if 1 <= c["id"] <= 20]


def validate(value):
    allowed = {c["id"] for c in catalog()}
    if (not isinstance(value, list) or len(value) > len(allowed)
            or any(type(c) is not int or c not in allowed for c in value)
            or len(set(value)) != len(value)):
        raise ValueError("invalid_chapters")
    return sorted(value)


def selected(state):
    # Old saved state keeps its original cursor, grades and in-flight items.
    return state.get("selectedChapters", [c["id"] for c in catalog()
                                         if c["id"] <= state["chapterLimit"]])
