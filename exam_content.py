"""Independent A1 practice papers; no learner records, provider calls or course mutation.

Only public_paper() may be sent before an attempt is finished. The full files
contain authored answer keys and listening scripts and are server-side assets.
"""
from copy import deepcopy
from fractions import Fraction
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parent / "content" / "exams" / "a1"
VOICES = {"eleni", "kostas", "athina"}
ATLASES = {"daily", "city", "leisure", "home"}
PAPER_ID = re.compile(r"a1-(?:0[1-9]|1[0-9]|20)\Z")
SCENE_IDS = {
    "daily": ["woman_reading", "man_cooking", "woman_jogging", "man_cycling",
              "woman_coffee", "man_television", "woman_phone", "man_sleeping"],
    "city": ["man_bus_stop", "woman_bakery", "man_supermarket", "woman_red_shirt",
             "man_pharmacy", "woman_directions", "man_teaching", "woman_office"],
    "leisure": ["woman_swimming", "man_football", "woman_guitar", "man_headphones",
                "woman_painting", "man_vegetables", "woman_dog", "man_gym"],
    "home": ["family_meal", "man_dishes", "woman_flowers", "man_vacuum",
             "woman_ironing", "man_newspaper", "woman_letter", "man_packing"],
}


def word_count(text):
    """Unicode word count, excluding cloze markers and punctuation."""
    text = re.sub(r"\{\{g\d+\}\}", " ", str(text))
    return len(re.findall(r"[^\W\d_]+(?:[’'][^\W\d_]+)?", unicodedata.normalize("NFC", text)))


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_paper(p):
    pid = p.get("id", "")
    _require(bool(PAPER_ID.fullmatch(pid)), "invalid paper id")
    _require(type(p.get("version")) is int and p["version"] in (1, 2), pid + ": version")
    _require(bool(p.get("title")), pid + ": title")
    _require(p.get("chapters") == list(range(1, 11)), pid + ": printed chapter scope")
    listening, reading = p.get("listening", []), p.get("reading", [])
    _require([t["id"] for t in listening] == ["listen_dialogue", "listen_profiles", "listen_pictures"], pid + ": listening tasks")
    _require([t["id"] for t in reading] == ["reading_people", "reading_cloze"], pid + ": reading tasks")
    all_ids = []
    for task, prefix in zip(listening[:2], ("ld", "lm")):
        _require(task.get("kind") == "matrix", pid + ": listening kind")
        speakers = task.get("speakers", [])
        _require([s["id"] for s in speakers] == ["p1", "p2", "p3"], pid + ": speaker ids")
        _require({s["voice"] for s in speakers} == VOICES, pid + ": three distinct voices")
        _require(len({s["name"] for s in speakers}) == 3, pid + ": distinct names")
        turns = task.get("turns", [])
        _require((6 <= len(turns) <= 9) if prefix == "ld" else len(turns) == 3, pid + ": turn count")
        _require(all(t.get("speaker") in {"p1", "p2", "p3"} and t.get("text") for t in turns), pid + ": turns")
        _require({t["speaker"] for t in turns} == {"p1", "p2", "p3"}, pid + ": silent speaker")
        if prefix == "lm":
            _require(all(35 <= word_count(t["text"]) <= 55 for t in turns), pid + ": profile length")
        facts = task.get("facts", [])
        _require([f["id"] for f in facts] == [prefix + str(i) for i in range(1, 7)], pid + ": fact count/ids")
        for f in facts:
            source = " ".join(t["text"] for t in turns if t["speaker"] == f["answer"])
            _require(bool(f.get("evidence")) and f["evidence"] in source, pid + ": ungrounded " + f["id"])
        _require(task.get("audioId") == pid + ("-dialogue" if prefix == "ld" else "-profiles"), pid + ": audio id")
        all_ids.extend(f["id"] for f in facts)
    pictures = listening[2]
    _require(pictures.get("kind") == "pictures" and pictures.get("atlas") in ATLASES, pid + ": picture atlas")
    items = pictures.get("items", [])
    _require([i["id"] for i in items] == ["img" + str(n) for n in range(1, 9)], pid + ": picture ids")
    _require([i["tile"] for i in items] == list(range(8)), pid + ": picture tiles")
    _require([i["scene"] for i in items] == SCENE_IDS[pictures["atlas"]], pid + ": scene mismatch")
    if p["version"] == 2:
        _require(pictures.get("audioId") == pid + "-pictures", pid + ": combined picture audio")
    questions = pictures.get("questions", [])
    _require([q["id"] for q in questions] == ["lp" + str(n) for n in range(1, 6)], pid + ": picture question ids")
    _require(len({q["answer"] for q in questions}) == 5, pid + ": image answers must differ")
    for n, q in enumerate(questions, 1):
        _require(q.get("answer") in {i["id"] for i in items} and q.get("text") and q.get("evidence"), pid + ": image clue")
        _require(q.get("voice") in VOICES and q.get("audioId") == pid + "-picture-" + str(n), pid + ": clue audio")
    all_ids.extend(q["id"] for q in questions)
    people = reading[0].get("people", [])
    _require(reading[0].get("kind") == "matrix" and [x["id"] for x in people] == ["r" + str(n) for n in range(1, 7)], pid + ": reading people")
    _require(all(35 <= word_count(x["text"]) <= 50 for x in people), pid + ": reading paragraph length")
    facts = reading[0].get("facts", [])
    _require([f["id"] for f in facts] == ["rf" + str(n) for n in range(1, 7)], pid + ": reading facts")
    lookup = {x["id"]: x["text"] for x in people}
    for f in facts:
        _require(f.get("answer") in lookup and bool(f.get("evidence")) and f["evidence"] in lookup[f["answer"]], pid + ": reading provenance")
    all_ids.extend(f["id"] for f in facts)
    cloze = reading[1]
    _require(cloze.get("kind") == "cloze", pid + ": cloze kind")
    _require(120 <= word_count(cloze.get("text", "")) <= 160, pid + ": cloze length")
    _require(sorted(re.findall(r"\{\{(g\d+)\}\}", cloze["text"])) == ["g" + str(n) for n in range(1, 9)], pid + ": cloze markers")
    options, gaps = cloze.get("options", []), cloze.get("gaps", [])
    _require([o["id"] for o in options] == ["o" + str(n) for n in range(1, 12)], pid + ": eleven cloze options")
    _require(len({o["text"] for o in options}) == 11, pid + ": duplicate options")
    _require([g["id"] for g in gaps] == ["g" + str(n) for n in range(1, 9)], pid + ": eight gaps")
    _require(len({g["answer"] for g in gaps}) == 8, pid + ": each answer used once")
    _require(all(g.get("answer") in {o["id"] for o in options} and g.get("evidence") for g in gaps), pid + ": gap keys")
    all_ids.extend(g["id"] for g in gaps)
    _require(len(set(all_ids)) == len(all_ids), pid + ": duplicate item ids")
    writings = p.get("writing", [])
    _require(isinstance(writings, list) and [w.get("id") for w in writings] == ["writing1", "writing2"], pid + ": two writing tasks")
    for writing in writings:
        _require(writing.get("prompt") and writing.get("minWords") == 100 and writing.get("maxWords") == 250, pid + ": writing")
        _require([r["id"] for r in writing.get("requirements", [])] == ["w1", "w2", "w3", "w4"], pid + ": writing requirements")
        _require(all(r.get("text") and isinstance(r.get("critical"), bool) for r in writing["requirements"]), pid + ": writing criteria")
    speaking = p.get("speaking", {})
    total_turns = 7 if p["version"] == 2 else 5
    _require(speaking.get("id") == "speaking" and speaking.get("turns") == total_turns and speaking.get("opening") and speaking.get("role"), pid + ": speaking")
    _require([g["id"] for g in speaking.get("goals", [])] == ["s" + str(n) for n in range(1, total_turns + 1)], pid + ": speaking goals")
    _require(all(g.get("prompt") and g.get("expected") for g in speaking["goals"]), pid + ": semantic goals")
    _require(speaking["opening"] == speaking["goals"][0]["prompt"], pid + ": opening must match first goal")
    if p["version"] == 2:
        _require(speaking.get("format") == "reciprocal_v2" and speaking.get("conversationTurns") == 6, pid + ": reciprocal format")
        _require(speaking.get("minQuestions") == 2 and speaking.get("minRecallFacts") == 3, pid + ": reciprocal requirements")
        persona = speaking.get("persona", {})
        _require(isinstance(persona, dict) and isinstance(persona.get("name"), str) and 1 <= len(persona["name"]) <= 80, pid + ": persona name")
        facts = persona.get("facts", [])
        expected = {"name", "origin", "residence", "job", "languages", "routine"}
        _require(isinstance(facts, list) and len(facts) == 6 and all(isinstance(f, dict) for f in facts), pid + ": persona facts")
        _require({f.get("id") for f in facts} == expected, pid + ": persona fact ids")
        for fact in facts:
            _require(isinstance(fact.get("topic"), str) and 1 <= len(fact["topic"]) <= 80, pid + ": persona topic")
            statement = fact.get("statement")
            _require(isinstance(statement, str) and 1 <= len(statement) <= 240 and bool(re.search(r"[\u0370-\u03ff\u1f00-\u1fff]", statement)), pid + ": persona statement")
        _require(len({f["statement"] for f in facts}) == 6, pid + ": distinct persona statements")
        _require(speaking.get("openingFactIds") == ["name"], pid + ": opening disclosure ids")
        name_fact = next(f["statement"] for f in facts if f["id"] == "name")
        _require(name_fact in speaking["opening"], pid + ": grounded opening disclosure")
    return p


@lru_cache(maxsize=1)
def _loaded():
    found = []
    for path in sorted(ROOT.glob("a1-*.json")):
        paper = json.loads(path.read_text(encoding="utf-8"))
        _require(path.stem == paper.get("id"), "paper filename mismatch")
        found.append(validate_paper(paper))
    _require([p["id"] for p in found] == ["a1-%02d" % n for n in range(1, 21)],
             "A1 paper catalog must contain exactly twenty papers")
    return tuple(found)


def papers():
    """Full, server-only papers as fresh copies."""
    return deepcopy(list(_loaded()))


def get_paper(paper_id):
    """Full server-only paper. Reject arbitrary paths and unknown IDs."""
    if not isinstance(paper_id, str) or not PAPER_ID.fullmatch(paper_id):
        raise KeyError("unknown exam paper")
    for paper in _loaded():
        if paper["id"] == paper_id:
            return deepcopy(paper)
    raise KeyError("unknown exam paper")


def public_paper(paper_or_id, reveal=False):
    """Return a fresh candidate view; reveal only for a finished owned attempt."""
    paper = get_paper(paper_or_id) if isinstance(paper_or_id, str) else deepcopy(paper_or_id)
    if reveal:
        return paper
    def strip(value):
        if isinstance(value, dict):
            return {k: strip(v) for k, v in value.items() if k not in {"answer", "evidence", "expected", "scene"}}
        if isinstance(value, list):
            return [strip(v) for v in value]
        return value
    paper = strip(paper)
    for task in paper["listening"]:
        task.pop("turns", None)
        if task.get("kind") == "pictures":
            task["audioId"] = paper["id"] + "-pictures"
        for question in task.get("questions", []):
            question.pop("text", None)
            question.pop("audioId", None)
    for key in ("goals", "persona", "openingFactIds"):
        paper["speaking"].pop(key, None)
    return paper


def objective_score(paper_or_id, answers):
    """Equal task weights per skill; exact fractions before final serialization.

    Answers may be flat by item ID, or nested by task ID. Missing, malformed and
    out-of-vocabulary selections receive zero; extra keys never add points.
    """
    paper = get_paper(paper_or_id) if isinstance(paper_or_id, str) else paper_or_id
    answers = answers if isinstance(answers, dict) else {}
    details, task_results, skill_scores = [], [], {}
    complete = True
    for section in ("listening", "reading"):
        scores = []
        for task in paper[section]:
            items = task.get("facts", task.get("questions", task.get("gaps", [])))
            nested = answers.get(task["id"], {})
            nested = nested if isinstance(nested, dict) else {}
            correct = 0
            for item in items:
                chosen = answers.get(item["id"], nested.get(item["id"]))
                chosen = chosen if isinstance(chosen, str) else None
                ok = chosen == item["answer"]
                correct += int(ok)
                complete = complete and chosen is not None
                details.append({"section": section, "taskId": task["id"], "itemId": item["id"],
                                "answer": chosen, "expected": item["answer"], "correct": ok,
                                "evidence": item["evidence"]})
            score = Fraction(correct * 100, len(items))
            scores.append(score)
            task_results.append({"id": task["id"], "section": section, "correct": correct,
                                 "total": len(items), "score": float(score)})
        exact = sum(scores, Fraction()) / len(scores)
        skill_scores[section] = float(exact)
        skill_scores[section + "Passed"] = exact >= 60
    return {**skill_scores, "complete": complete, "tasks": task_results, "details": details}
