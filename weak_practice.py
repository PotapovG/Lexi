"""Finite, account-owned skill practice over existing Lexi materials.

Uses the lesson first-response engine, receipts and learning_tracks storage.
Practice never completes a guided lesson or an exam. Catalog IDs stay intact.
"""
import copy
import datetime as dt
import json
import uuid
from collections import deque

import board_course as board
import chapter_scope
import exam_content
import greek_life
import study_tracks as tracks
import ai_insights_rules
import adaptive_practice
import a1_preparation
from learning_locales import scene_text

SKILLS = ("reading", "words", "listening", "grammar", "writing", "dialogue")
BATCH = 12


def _initial():
    return {"skill": None, "selectedSkills": [], "selectedChapters": None,
            "contexts": {}, "results": [], "backlog": {}}


def selected_skills(state):
    # Old saved runs keep their single-skill keys and frozen question/receipt IDs.
    values = state.get("selectedSkills")
    return list(values) if values is not None else ([state["skill"]] if state.get("skill") else [])


def _validate_skills(values):
    if (not isinstance(values, list) or len(values) > len(SKILLS) or
            any(not isinstance(s, str) or s not in SKILLS for s in values) or
            len(set(values)) != len(values)):
        raise ValueError("invalid_skill")
    return [s for s in SKILLS if s in values]


def _load(db, uid):
    state, revision = tracks._load(db, uid, "weak", "shared", _initial)
    state["selectedSkills"] = selected_skills(state)
    if state["selectedChapters"] is None:
        course, _, _ = board._load(db, uid)
        state["selectedChapters"] = chapter_scope.selected(course)
    return state, revision


def _migrate_unanswered(state):
    """Discard obsolete prebuilt questions; keep every answered run frozen."""
    changed = False
    for context in state["contexts"].values():
        current = context.get("active")
        if current and current.get("generatorVersion", 1) < 3 and current.get("at", 0) == 0:
            context["active"] = None
            changed = True
    return changed


def _key(state):
    key=("+".join(selected_skills(state)) or "None") + ":" + ",".join(map(str, state["selectedChapters"]))
    key += ":preparation:" + state["preparationObjective"] if state.get("preparationObjective") else ""
    key += ":"+state["focus"] if state.get("focus") else ""
    return key+(":"+state["focusResponse"] if state.get("focusResponse") else "")


def _context(state):
    return state["contexts"].setdefault(_key(state), {"seen": [], "cycle": 1, "active": None})


def active(state):
    return _context(state).get("active")


def _pool(state, materials):
    if state.get("preparationObjective"):
        return a1_preparation.pool(state["preparationObjective"], materials)
    cards, _, _, ready, listening_on, _ = materials
    selected = state["selectedChapters"]
    maximum = max(selected, default=0)
    scoped = [c for c in cards if c.get("chapter") in selected and ready(c) <= maximum]
    pool = []
    for skill in selected_skills(state):
        pool.extend(_skill_pool(skill, scoped, selected, maximum, listening_on))
    if state.get("focus"):
        if state["focus"]=="meaning_context" and "reading" in selected_skills(state):
            pool += [dict(id=c["id"],type="quiz",card=c,chapter=c["chapter"],skill="reading")
                     for c in scoped if c["kind"] in ("phrase","sentence")]
        pool=[p for p in pool if
              (p["type"]=="reading" and state["focus"]=="reading") or
              (p.get("card") and
               (ai_insights_rules.classify(dict(p["card"],kind="life") if p["type"]=="life" else p["card"]) or (None,))[0]==state["focus"])]
    if state.get("focusResponse"):
        pool=[p for p in pool if _response(p)==state["focusResponse"]]
    return pool, scoped


def _skill_pool(skill, scoped, selected, maximum, listening_on):
    kinds = {"words": {"word", "number"},
             "grammar": {"verb", "grammar", "article", "plural", "accent", "syllable", "enclitic", "clock"},
             "writing": {"order"}, "dialogue": {"dialogue"},
             "listening": {"listening"} if listening_on else set()}.get(skill, set())
    pool = [{"id": c["id"], "type": "quiz", "card": c, "chapter": c["chapter"]}
            for c in scoped if c["kind"] in kinds and
            (c["kind"] != "verb" or c.get("introducedUnit", 99) <= maximum)]
    if skill == "writing":
        pool += [{"id": s["id"], "type": "life", "card": s, "chapter": s["chapter"]}
                 for s in greek_life.SCENES if s["chapter"] in selected]
    if skill == "reading":
        # These independently authored connected texts declare ALL 1–10 as
        # their scope. Do not invent a narrower chapter assignment.
        for n in range(1, 21):
            paper = exam_content.get_paper(f"a1-{n:02}")
            if not set(paper["chapters"]) <= set(selected):
                continue
            for fact in paper["reading"][0]["facts"]:
                pool.append({"id": paper["id"] + ":" + fact["id"], "type": "reading",
                             "chapter": 10, "paper": paper["id"], "fact": fact["id"]})
    return [dict(item, skill=skill) for item in pool]


def _response(item):
    if item["type"]=="reading":return "choice"
    return adaptive_practice.response_type(dict(item["card"],kind="life")
        if item["type"]=="life" else item["card"])


def _topic_priority(profile, item):
    card=(dict(item["card"],kind="life") if item["type"]=="life" else
          item.get("card") or dict(id=item["id"],kind="reading",chapter=item["chapter"]))
    return adaptive_practice.card_priority(profile,card,_response(item))


def _balanced_batch(eligible, skills, seen, debts, profile=None):
    """Prioritize within each skill, then rotate so small pools are represented."""
    queues = []
    for skill in skills:
        items = [p for p in eligible if p["skill"] == skill]
        def rank(item):
            priority=_topic_priority(profile,item) if profile else 0
            debt=debts.get(item["id"],0)
            ordinary=((item["id"] in seen,-debt) if skill=="words" and not priority
                      else (-debt,item["id"] in seen))
            return (-priority,)+ordinary+(item["chapter"],item["id"])
        items.sort(key=rank)
        queues.append(deque(items))
    result = []
    while len(result) < BATCH and any(queues):
        for queue in queues:
            if queue and len(result) < BATCH:
                result.append(queue.popleft())
    return result


def _preparation_batch(eligible, state, skills, seen, debts, profile):
    # A mixed exam-preparation pass must not fill with the earliest chapter or
    # a single grammatical skill. Reserve one available card per source topic
    # (or per objective inside one topic), then continue the same round-robin.
    # Debt/adaptive priority still ranks candidates within each source group.
    groups = a1_preparation.coverage_groups(state["preparationObjective"])
    queues = [deque(_balanced_batch([item for item in eligible if item["id"] in ids],
                                    skills, seen, debts, profile)) for _, ids in groups]
    result, chosen = [], set()
    while len(result) < BATCH and any(queues):
        for queue in queues:
            while queue and queue[0]["id"] in chosen:
                queue.popleft()
            if queue and len(result) < BATCH:
                item = queue.popleft()
                result.append(item)
                chosen.add(item["id"])
    return result


def _priority(db, uid, state, materials):
    seen, debts = set(), {}
    for row in db.execute("SELECT card_key,attempts,miss_debt FROM progress WHERE user_id=?", (uid,)):
        cid = row["card_key"].split(":", 1)[0]
        if row["attempts"]: seen.add(cid)
        debts[cid] = max(debts.get(cid, 0), row["miss_debt"])
    course, _, _ = board._load(db, uid)
    for source in (course.get("backlog", {}), state["backlog"]):
        for entry in source.values():
            if entry.get("due"):
                debts[entry["id"]] = max(debts.get(entry["id"], 0), entry["errors"])
    for context in state["contexts"].values():
        seen.update(context["seen"])
    for row in db.execute("SELECT data FROM learning_tracks WHERE user_id=? AND name='life'", (uid,)):
        for cid, value in json.loads(row["data"]).get("results", {}).items():
            if value.get("attempts"): seen.add(cid)
            debts[cid] = max(debts.get(cid, 0), value.get("errors", 0))
    # Recognize vocabulary already practised through the existing atlas or
    # Flashcards even when those activities use different stable IDs.
    word_ids = {r["word_id"] for r in db.execute(
        "SELECT word_id FROM vocab_progress WHERE user_id=? AND attempts>0", (uid,))}
    for row in db.execute("SELECT data FROM learning_tracks WHERE user_id=? AND name='anki'", (uid,)):
        data=json.loads(row["data"])
        word_ids.update(data.get("mastered", []))
        word_ids.update(data.get("known", []))
    known_greek={tracks._normalized(w["gr"]) for w in materials[1] if w["id"] in word_ids}
    known_greek.update(tracks._normalized(c["gr"]) for c in materials[0]
                       if c["id"] in seen and c.get("kind") in ("word","number"))
    seen.update(c["id"] for c in materials[0] if c.get("kind") in ("word","number")
                and tracks._normalized(c["gr"]) in known_greek)
    return seen, debts


def _questions(item, scoped, uid, index, slot, lang, materials):
    _, _, fmt, _, _, audio = materials
    if item["type"] == "life":
        scene = item["card"]
        return [dict(type="life", kind="life", id=scene["id"], chapter=scene["chapter"],
                     family="life", prompt=scene_text(scene, "prompt", lang),
                     promptLang=lang, lang=lang, typedAnswer=True)]
    if item["type"] == "reading":
        paper = exam_content.get_paper(item["paper"])
        task = paper["reading"][0]
        fact = next(f for f in task["facts"] if f["id"] == item["fact"])
        return [dict(type="reading", kind="reading", id=item["id"], paperId=paper["id"],
                     itemId=fact["id"], chapter=10, requiredChapters=paper["chapters"],
                     family="reading", prompt=fact["text"], promptLang="el", lang=lang,
                     passages=task["people"], choices=[p["name"] for p in task["people"]])]
    card = item["card"]
    directions = ([f"gap{i}" for i in range(len(card["gaps"]))] if card["kind"] == "dialogue"
                  else ["gr-ru"] if card["kind"] in ("word", "number")
                  else ["conjugate"] if card["kind"] == "verb" else [None])
    questions = []
    for direction in directions:
        q = board._as_question(card, uid, index, slot, lang, fmt, audio,
                               max(c["chapter"] for c in scoped), scoped, direction)
        if card["kind"] == "dialogue":
            q["dialogueGroup"] = card["id"]
        q.update(chapter=card["chapter"], family=card["kind"])
        questions.append(q)
    return questions


def reading_score(q, selected):
    paper = exam_content.get_paper(q["paperId"])
    people = paper["reading"][0]["people"]
    choice = next((p["id"] for p in people if p["name"] == selected), None)
    if not choice: raise ValueError("invalid_choice")
    result = exam_content.objective_score(paper, {q["itemId"]: choice})
    detail = next(d for d in result["details"] if d["itemId"] == q["itemId"])
    return {"correct": detail["correct"],
            "answer": next(p["name"] for p in people if p["id"] == detail["expected"]),
            "explanation": detail["evidence"]}


def _view(state, revision, lang, materials):
    context = _context(state)
    current = context["active"]
    pool, _ = _pool(state, materials)
    seen = set(context["seen"])
    remaining = sum(item["id"] not in seen for item in pool)
    task = board._public_question(current) if current else None
    lesson = None
    if current:
        lesson = {k: current[k] for k in ("index", "runId", "name", "family", "lang", "chapter",
                  "at", "activeSeconds", "attempts", "errors", "correct", "paused", "selectedChapters")}
        lesson.update(count=len(current["items"]), question=task,
                      selectedSkills=current.get("selectedSkills", [current["family"]]),
                      cardAt=task.get("cardIndex", current["at"]) if task else 0,
                      cardCount=len({q["cardIndex"] for q in current["items"]}),
                      adaptiveCount=current.get("adaptiveCount",0))
    relevant = [r for r in state["results"] if r["context"] == _key(state)]
    ids = {item["id"] for item in pool}
    due = sum(bool(x.get("due")) and x["id"] in ids for x in state["backlog"].values())
    return {"revision": revision, "skill": state["skill"], "skills": list(SKILLS),
            "preparation": a1_preparation.navigation(state["preparationObjective"], lang, materials)
                           if state.get("preparationObjective") else None,
            "focus":state.get("focus"),"focusTitle":adaptive_practice.focus_title(state["focus"],lang,materials) if state.get("focus") else None,
            "selectedSkills": selected_skills(state),
            "unavailableSkills": [s for s in selected_skills(state) if s in SKILLS
                                  and not any(p["skill"] == s for p in pool)],
            "selectedChapters": state["selectedChapters"], "chapters": chapter_scope.catalog(),
            "emptyScope": not state["selectedChapters"], "poolSize": len(pool),
            "remaining": remaining, "exhausted": bool(pool) and remaining == 0 and not current,
            "cycle": context["cycle"], "lesson": lesson, "backlog": {"due": due},
            "lastCompletedLesson": relevant[-1] if relevant else None,
            "roundStats": {"lessons": relevant[-20:]}, "nodes": [], "roundReady": False,
            "progressScope": "weak_points", "finished": not current and remaining == 0}


def speech_runs(db, uid, chapters):
    result=[]
    cutoff=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=30)).isoformat(timespec="seconds")
    for row in db.execute("SELECT completed_snapshot FROM lesson_evidence_runs WHERE user_id=? AND completed_at>? ORDER BY completed_at DESC LIMIT 100", (uid,cutoff)):
        snapshot=json.loads(row[0]); summary=snapshot["summary"]
        scope=summary.get("selectedChapters", list(range(1, snapshot["chapter"]+1)))
        if set(scope)<=set(chapters):
            result.append(summary)
        if len(result)==12:break
    return result


def get(db, uid, lang, materials):
    if lang not in tracks.LANGUAGES: raise ValueError("invalid_language")
    if not db.in_transaction: db.execute("BEGIN IMMEDIATE")
    state, revision = _load(db, uid)
    if _migrate_unanswered(state):
        tracks._save(db, uid, "weak", "shared", state, revision)
        revision += 1
    return _view(state, revision, lang, materials)


_PLAN_FIELDS = ("skill", "selectedSkills", "selectedChapters", "focus", "focusResponse")


def _restore_preparation(state):
    previous = state.pop("preparationReturn", None)
    state.pop("preparationObjective", None)
    if previous is not None:
        for key in _PLAN_FIELDS:
            state.pop(key, None)
        state.update(copy.deepcopy(previous))


def action(db, uid, lang, body, scorer, materials):
    if lang not in tracks.LANGUAGES: raise ValueError("invalid_language")
    if not db.in_transaction: db.execute("BEGIN IMMEDIATE")
    state, revision = _load(db, uid)
    if body.get("revision") != revision: raise ValueError("stale_track")
    # Fold migration into this action's single revision/receipt transaction.
    _migrate_unanswered(state)
    command = body.get("action")
    context = _context(state)
    current = context["active"]
    feedback = None
    # Preparation has its own context, but uses this track's existing revision,
    # receipt and first-answer engine. Its source-defined scope never overwrites
    # the learner's saved ordinary practice choices.
    if command in ("scope", "skill", "skills", "plan", "clear_focus", "recommendation_start") and state.get("preparationObjective"):
        if current:
            board._update_time(current)
            current["paused"] = True
        _restore_preparation(state)
        context = _context(state)
        current = context["active"]
    if command == "preparation_start":
        chosen = a1_preparation.plan(body.get("objectiveId"), materials)
        if not chosen["cards"] or not chosen["skills"]:
            raise ValueError("preparation_unavailable")
        if current:
            board._update_time(current)
            current["paused"] = True
        if not state.get("preparationObjective"):
            state["preparationReturn"] = {
                key: copy.deepcopy(state[key]) for key in _PLAN_FIELDS if key in state
            }
        state.update(preparationObjective=chosen["objectiveId"],
                     selectedChapters=chosen["chapters"],
                     selectedSkills=chosen["skills"],
                     skill=chosen["skills"][0] if len(chosen["skills"]) == 1 else "mixed")
        state.pop("focus", None)
        state.pop("focusResponse", None)
        context = _context(state)
        current = context["active"]
        pool, _ = _pool(state, materials)
        if not current and pool and all(item["id"] in context["seen"] for item in pool):
            context["seen"] = []
            context["cycle"] += 1
        command = "lesson_start"
    elif command == "preparation_end":
        if not state.get("preparationObjective"):
            raise ValueError("no_preparation")
        if current:
            board._update_time(current)
            current["paused"] = True
        _restore_preparation(state)
        context = _context(state)
        current = context["active"]
        command = "preparation_restored"
    if command=="recommendation_start":
        chapters=chapter_scope.validate(body.get("chapters"))
        report=adaptive_practice.recommendations(db,uid,materials,chapters,lang)
        recommended=next((item for item in report["items"]
                          if item["id"]==body.get("recommendationId")),None)
        if not recommended:raise ValueError("recommendation_unavailable")
        if current:
            board._update_time(current)
            current["paused"]=True
        state.update(selectedChapters=recommended["chapters"][:],
            selectedSkills=[recommended["skill"]],skill=recommended["skill"],
            focus=recommended["focus"],focusResponse=recommended["responseType"])
        if not _pool(state,materials)[0]:raise ValueError("recommendation_unavailable")
        context=_context(state)
        current=context["active"]
        # A fresh finite pass is available only through an explicitly chosen
        # recommendation; ordinary practice keeps its existing cycle boundary.
        pool,_=_pool(state,materials)
        if not current and pool and all(p["id"] in context["seen"] for p in pool):
            context["seen"]=[]
            context["cycle"]+=1
        command="lesson_start"
    if command in ("scope", "skill", "skills", "plan", "clear_focus"):
        if current:
            board._update_time(current)
            current["paused"] = True
        if command=="plan":
            skills=_validate_skills(body.get("skills"))
            if len(skills)!=1:raise ValueError("invalid_skill")
            focus=body.get("focus")
            if not isinstance(focus,str) or not 1<=len(focus)<=80:raise ValueError("invalid_focus")
            state.update(selectedChapters=chapter_scope.validate(body.get("chapters")),selectedSkills=skills,skill=skills[0],focus=focus)
            state.pop("focusResponse",None)
            if not _pool(state,materials)[0]:raise ValueError("focus_unavailable")
        elif command=="clear_focus":state.pop("focus",None)
        elif command == "scope": state["selectedChapters"] = chapter_scope.validate(body.get("chapters"))
        elif command == "skill":
            if body.get("skill") not in (*SKILLS, "speech"): raise ValueError("invalid_skill")
            state["skill"] = body["skill"]
            state["selectedSkills"] = [body["skill"]]
        else:
            values = _validate_skills(body.get("skills"))
            state["selectedSkills"] = values
            state["skill"] = values[0] if len(values) == 1 else "mixed" if values else None
        if command in ("scope","skill","skills"):state.pop("focus",None)
        state.pop("focusResponse",None)
    elif command in ("lesson_start", "repeat_errors", "new_cycle"):
        skills = selected_skills(state)
        if not skills or any(s not in SKILLS for s in skills): raise ValueError("invalid_skill")
        if not state["selectedChapters"]: raise ValueError("empty_chapter_scope")
        pool, scoped = _pool(state, materials)
        if command == "new_cycle":
            if current or any(p["id"] not in context["seen"] for p in pool):
                raise ValueError("cycle_not_finished")
            context["seen"] = []
            context["cycle"] += 1
        if current:
            current.update(paused=False, lastAt=board._stamp())
        else:
            seen, debts = _priority(db, uid, state, materials)
            profile=adaptive_practice.profile(db,uid,materials,state["selectedChapters"],lang)
            # Recent first responses supersede stale, mode-local sort debt.
            # This changes selection only; historic grades/backlogs/SRS remain authoritative.
            debts.update(profile.get("cardScores",{}))
            if command == "repeat_errors":
                due = {e["id"] for e in state["backlog"].values() if e.get("due")}
                eligible = [p for p in pool if p["id"] in due]
            else: eligible = [p for p in pool if p["id"] not in context["seen"]]
            if eligible:
                items = []
                batch = (_preparation_batch(eligible, state, skills, seen, debts, profile)
                         if state.get("preparationObjective") else
                         _balanced_batch(eligible, skills, seen, debts, profile))
                for slot, item in enumerate(batch):
                    questions = _questions(item, scoped, uid, len(state["results"]), slot, lang, materials)
                    for q in questions:
                        q.update(cardIndex=slot, practiceSkill=item["skill"], review=bool(debts.get(item["id"])),
                                 adaptive=bool(_topic_priority(profile,item)))
                    items.extend(questions)
                    if item["id"] not in context["seen"]: context["seen"].append(item["id"])
                stamp = board._stamp()
                context["active"] = dict(index=len(state["results"]), runId=uuid.uuid4().hex,
                    name=state["skill"], family=state["skill"], chapter=max(state["selectedChapters"]),
                    selectedSkills=skills[:],
                    selectedChapters=state["selectedChapters"][:], lang=lang, items=items, at=0,
                    attempts=0, errors=0, correct=0, skips=0, activeSeconds=0, startedAt=stamp,
                    lastAt=stamp, paused=False, generatorVersion=3, repeat=command == "repeat_errors",
                    adaptiveCount=len({q["cardIndex"] for q in items if q.get("adaptive")}))
    elif command == "preparation_restored":
        pass
    elif command == "pause":
        if not current: raise ValueError("no_active_lesson")
        board._update_time(current)
        current["paused"] = True
    elif command in ("answer", "skip"):
        shared = {"active": current, "backlog": state["backlog"]}
        feedback = board.answer_active(db, uid, shared, body, scorer, reading_score)
        if current["at"] == len(current["items"]):
            result = {k: copy.deepcopy(current[k]) for k in ("index", "runId", "name", "family", "chapter",
                "selectedChapters", "lang", "attempts", "errors", "correct", "skips", "activeSeconds", "startedAt")}
            result.update(context=_key(state), finishedAt=board._stamp(), total=len(current["items"]),
                          selectedSkills=current.get("selectedSkills", [current["family"]]),
                          progressScope="weak_points", cycle=context["cycle"], repeat=current["repeat"])
            state["results"].append(result)
            context["active"] = None
            feedback["lessonComplete"] = result
    else: raise ValueError("invalid_practice_action")
    tracks._save(db, uid, "weak", "shared", state, revision)
    result = _view(state, revision + 1, lang, materials)
    result["feedback"] = feedback
    return result
