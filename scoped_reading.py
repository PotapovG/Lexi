"""Original chapter readings in the existing Weak Points reading exercise.

Public questions contain only passages, prompts and choices. Answer keys and
evidence stay in this server-side register until the existing scorer is called.
The legacy exam-based reading IDs and grading path remain separate and valid.
"""
import json
from pathlib import Path

LANGUAGES = ("ru", "en", "zh", "ar", "es", "pt")
SOURCE = Path(__file__).parent / "content/reading/chapter_reading_20261203.json"


def load(path=SOURCE):
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == 1
    passages = data["passages"]
    ids = set()
    for passage in passages:
        assert passage["id"] not in ids
        ids.add(passage["id"])
        assert 1 <= passage["chapter"] <= 20 and passage["text"].strip()
        assert all(passage["title"].get(lang) for lang in LANGUAGES)
        questions = set()
        assert passage["questions"]
        for item in passage["questions"]:
            assert item["id"] not in questions
            questions.add(item["id"])
            assert all(item[field].get(lang) for field in ("prompt", "explanation")
                       for lang in LANGUAGES)
            assert 2 <= len(item["options"]) <= 8
            assert all(isinstance(value, str) and value.strip() for value in item["options"])
            assert len(set(item["options"])) == len(item["options"])
            assert item["correct"] in item["options"]
    return passages


PASSAGES = load()
BY_ID = {passage["id"]: passage for passage in PASSAGES}


def pool(chapters):
    selected = set(chapters)
    return [dict(id=passage["id"] + ":" + item["id"], type="reading",
                 chapter=passage["chapter"], readingSource="chapter",
                 passageId=passage["id"], itemId=item["id"])
            for passage in PASSAGES if passage["chapter"] in selected
            for item in passage["questions"]]


def _item(passage_id, item_id):
    passage = BY_ID.get(passage_id)
    if not passage:
        raise ValueError("unknown_reading_passage")
    item = next((q for q in passage["questions"] if q["id"] == item_id), None)
    if not item:
        raise ValueError("unknown_reading_question")
    return passage, item


def question(entry, lang):
    if lang not in LANGUAGES:
        raise ValueError("invalid_language")
    passage, item = _item(entry["passageId"], entry["itemId"])
    return dict(type="reading", kind="reading", id=passage["id"] + ":" + item["id"],
                readingSource="chapter", passageId=passage["id"], itemId=item["id"],
                chapter=passage["chapter"], requiredChapters=[passage["chapter"]],
                family="reading", prompt=item["prompt"][lang], promptLang=lang, lang=lang,
                passages=[dict(id=passage["id"], name=passage["title"][lang], text=passage["text"])],
                choices=list(item["options"]))


def score(question, selected):
    passage, item = _item(question["passageId"], question["itemId"])
    if question["id"] != passage["id"] + ":" + item["id"]:
        raise ValueError("invalid_reading_question")
    if selected not in item["options"]:
        raise ValueError("invalid_choice")
    return dict(correct=selected == item["correct"], answer=item["correct"],
                explanation=item["explanation"][question["lang"]])
