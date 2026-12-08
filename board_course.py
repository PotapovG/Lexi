"""Lexi lessons v2: eight stable multi-question lesson slots per chapter.

Existing board v1 steps are archived without pretending they represent
completed 5–10 minute lessons. The unchanged Classic API owns quiz scoring;
new lessons store separate, server-authoritative progress and error backlog.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import random
import time
import copy
import uuid
import mixed_review_selection
import distractor_quality
import accepted_glosses
import lexical_guidance
import chapter_scope
import adaptive_practice
from learning_locales import text as _text, scene_text, TEXT

import greek_life
import life_answer_check
import study_tracks as tracks

FAMILIES=("book","lexicon","verb","grammar","listening","dialogue","clock","life")
PER_CHAPTER=8
MAX_CHAPTER=20
TARGETS=(14,14,12,12,12,12,12,10)
TITLE={lang:{family:labels[family] for family in FAMILIES}
       for lang,labels in TEXT.items()}
DEFAULT={"schema":2,"chapterLimit":6,"position":0,"lessons":[],"backlog":{},
         "skips":0,"hasStarted":False,"active":None,"legacyBoard":None,"roundSeen":[]}

def _now():
    return dt.datetime.now(dt.timezone.utc)

def _stamp(now=None):
    return (now or _now()).isoformat(timespec="seconds")

def _elapsed(start,end):
    try:
        return max(0,int((dt.datetime.fromisoformat(end)-dt.datetime.fromisoformat(start)).total_seconds()))
    except (TypeError,ValueError):return 0

def _load(db,uid):
    s,revision=tracks._load(db,uid,"board","shared",lambda:copy.deepcopy(DEFAULT))
    if s.get("schema")==2:
        s.setdefault("roundSeen",[])
        # An unanswered pre-fix lesson is safe to rebuild. Retain sessions
        # with recorded answers to avoid rewriting an in-progress score.
        changed=False
        active=s.get("active")
        if active and active.get("at",0)==0 and active.get("generatorVersion",0)<5:
            s["active"]=None
            changed=True
        for key,saved in list(s.get("parkedLessons",{}).items()):
            if saved.get("at",0)==0 and saved.get("generatorVersion",0)<5:
                del s["parkedLessons"][key]
                changed=True
        # A saved chapter selection adopts the new schedule without changing
        # any completed slot or interrupting an answered active lesson.
        if _interleaved(s) and not s.get("active"):
            before=s["position"]
            _select_position(s)
            changed=changed or before!=s["position"] or bool(s.get("active"))
        active=s.get("active")
        if active and not active.get("runId"):
            active["runId"]=uuid.uuid5(uuid.NAMESPACE_URL,
                f"lexi:board:{uid}:{active['index']}:{active.get('startedAt','')}").hex
            changed=True
        return s,revision,changed
    # v1's one-question board moves are not the equivalent of full lessons.
    # Archive all old counters and choose the chapter previously reached.
    old=dict(s)
    chapter=min(int(old.get("chapterLimit",6)),MAX_CHAPTER,
                max(1,int(old.get("position",0))//PER_CHAPTER+1))
    fresh=copy.deepcopy(DEFAULT)
    fresh.update(chapterLimit=int(old.get("chapterLimit",6)),
                 position=(chapter-1)*PER_CHAPTER,skips=(chapter-1)*PER_CHAPTER,
                 legacyBoard=old,hasStarted=False)
    return fresh,revision,True

def _cap(s):
    return max(1,min(MAX_CHAPTER,int(s["chapterLimit"])))

def _interleaved(s):
    return "selectedChapters" in s and len(chapter_scope.selected(s))>1

def _schedule(s):
    """Keep immutable chapter/skill indices while alternating selected topics."""
    selected=chapter_scope.selected(s)
    if _interleaved(s):
        return [(ch-1)*PER_CHAPTER+slot
                for slot in range(PER_CHAPTER) for ch in selected]
    return [i for ch in selected
            for i in range((ch-1)*PER_CHAPTER,ch*PER_CHAPTER)]

def _resolved(s):
    # Missing material is skipped for navigation, never counted as completion.
    return {x["index"] for x in s["lessons"]}|set(s.get("unavailableLessons",[]))

def _remaining_positions(s):
    resolved=_resolved(s)
    remaining=[i for i in _schedule(s) if i not in resolved]
    active=s.get("active")
    if active and active["chapter"] in chapter_scope.selected(s):
        remaining=[active["index"]]+[i for i in remaining if i!=active["index"]]
    return remaining

def _chapter_resolved(s,chapter):
    return set(range((chapter-1)*PER_CHAPTER,chapter*PER_CHAPTER))<=_resolved(s)

def _select_position(s):
    """Find actual unfinished work; selecting chapters never awards completion."""
    selected=chapter_scope.selected(s)
    if s.get("active") and s["active"]["chapter"] in selected:
        s["position"]=s["active"]["index"]
        return
    remaining=_remaining_positions(s)
    s["position"]=remaining[0] if remaining else MAX_CHAPTER*PER_CHAPTER
    saved=s.setdefault("parkedLessons",{}).pop(str(s["position"]),None)
    if saved:s["active"]=saved

def _change_scope(s,chapters):
    active=s.get("active")
    if active and active["chapter"] not in chapters:
        _update_time(active)
        active["paused"]=True
        s.setdefault("parkedLessons",{})[str(active["index"])]=active
        s["active"]=None
    s["selectedChapters"]=chapters
    # Availability can change when earlier selected material is included.
    s["unavailableLessons"]=[]
    s["chapterLimit"]=max(chapters,default=1)
    s.pop("pendingRound",None)
    _select_position(s)

def _rng(uid,pos,slot,tag):
    digest=hashlib.sha256(f"lexi-lessons-2:{uid}:{pos}:{slot}:{tag}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8],"big"))

def _pick(pool,rng,seen):
    options=[card for card in pool if card["id"] not in seen]
    if not options:return None
    return options[rng.randrange(len(options))]

def _goal_key(family,chapter):
    # Early fallback slots practise existing words/phrases; they must not
    # promise untaught conjugation or clock reading.
    if (family=="verb" and chapter<2) or (family=="clock" and chapter<6):
        return "goal_book"
    return "goal_"+family

def _meta(s,pos,lang):
    chapter=pos//PER_CHAPTER+1
    family=FAMILIES[pos%PER_CHAPTER]
    key=family
    if chapter==5 and family=="book":key="review_chapters"
    if chapter==5 and family=="lexicon":key="review_words"
    if family=="clock" and chapter<6:key="phrase_practice"
    if family=="grammar" and chapter<4:key="language_review"
    if family=="verb" and chapter<2:key="word_review"
    return dict(index=pos,chapter=chapter,family=family,nameKey=key,
                name=_text(lang,key),goal=_text(lang,_goal_key(family,chapter)),
                target=TARGETS[pos%PER_CHAPTER])


def _book_base(chapter,cards,ready):
    """Textbook-path candidates, not the unrelated A1/A2 vocabulary atlas.

    Printed-book chapter anchors are editorial estimates; only independently
    authored, chapter-scoped catalog items are eligible by default. Unreviewed
    community additions are not automatically treated as taught vocabulary.
    """
    return [c for c in cards
            if c.get("kind") in ("word","number","phrase","sentence")
            and 1 <= c.get("chapter",0) <= chapter
            and ready(c) <= chapter
            and (chapter > 7 or c.get("source","original") in
                 ("original","original-from-book-syllabus","review-original"))]


def _candidates(family,chapter,cards,ready,listening_on):
    base=_book_base(chapter,cards,ready)
    if family=="book":
        return base
    if family=="lexicon":
        return [c for c in base if c["kind"] in ("word","number")]
    if family=="verb":
        if chapter<2:
            return [c for c in base if c["kind"] in ("word","number")]
        return [c for c in cards
                if ((c["kind"] == "verb" and c.get("introducedUnit", 99) <= chapter
                     and c.get("level") == "A1")
                    or (c["kind"] == "grammar" and c.get("group") in ("verb_G1", "verb_G2")))
                and 1 <= c.get("chapter", 0) <= chapter and ready(c) <= chapter]
    if family=="grammar":
        return [c for c in cards if c["kind"] in
                ("grammar","article","accent","syllable","enclitic","order")
                and 1<=c.get("chapter",0)<=chapter and ready(c)<=chapter]
    if family=="listening":
        if not listening_on:
            return [c for c in base if c["kind"] in ("phrase","sentence")]
        return [c for c in cards if c["kind"]=="listening"
                and 1<=c.get("chapter",0)<=chapter and ready(c)<=chapter]
    if family=="dialogue":
        return [c for c in cards if c["kind"]=="dialogue"
                and 1<=c.get("chapter",0)<=chapter and ready(c)<=chapter]
    if family=="clock":
        if chapter<6:
            return [c for c in base if c["kind"] in ("phrase","sentence")]
        return [c for c in cards if c["kind"]=="clock"
                and 1<=c.get("chapter",0)<=chapter and ready(c)<=chapter]
    return []  # life scenes have their own chapter-aware generator


def _scoped_quiz_options(q,card,chapter,cards,uid,pos,slot):
    """Never display a future/unseen word as a supposedly wrong answer.

    Normal scoring remains owned by the existing quiz engine. Only its
    distractors are replaced with options from previously introduced chapters.
    """
    if card["kind"] not in ("word","number","phrase","sentence","listening"):
        return q
    direction=q["direction"]
    if direction not in ("gr-ru","ru-gr","listen"):return q
    kinds=({"word","number"} if card["kind"] in ("word","number")
           else {"listening"} if card["kind"]=="listening"
           else {"phrase","sentence"})
    answer=card[q["lang"]] if direction in ("gr-ru","listen") else card["gr"]
    rng=_rng(uid,pos,slot,"distractors")
    pool=[c for c in cards if c["kind"] in kinds and c["id"]!=card["id"]
          and c.get("chapter",99)<=chapter and c.get("chapter",0)>0
          and (chapter>7 or c.get("source","original") in
               ("original","original-from-book-syllabus","review-original"))]
    accepted = accepted_glosses.accepted(
        distractor_quality.source_card(card), "gr-ru" if direction == "listen" else direction,
        q["lang"], answer)
    pairs = distractor_quality.select_pairs(
        card, pool, direction, answer, q["lang"], chapter, rng,
        lambda other: other[q["lang"]] if direction in ("gr-ru", "listen") else other["gr"],
        accepted=accepted)
    q["choices"] = [p[0] for p in pairs]
    if sum(value in accepted for value in q["choices"]) > 1:
        q["multipleValid"] = True
    else:
        q.pop("multipleValid", None)
    if direction in ("gr-ru", "listen") and q["lang"] != "en":
        q["choicesEn"] = [p[1] for p in pairs]
    return q


def _direction(card,rng):
    kind=card["kind"]
    if kind=="dialogue":return "gap0"
    if kind=="listening":return "listen"
    if kind=="clock":return "read"
    if kind=="verb":return "conjugate"
    if kind=="grammar":return "grammar_fill"
    if kind=="article":return "fill"
    if kind=="accent":return "accent"
    if kind=="syllable":return "stress_syllable"
    if kind=="enclitic":return "stress_enclitic"
    if kind=="order":return "arrange"
    return rng.choice(("gr-ru","ru-gr"))

def _lexicon(vocab,uid,pos,slot,lang,audio,seen,allowed_words,fixed_id=None,focus=None):
    """Use only words explicitly introduced by this chapter's book catalog."""
    words=[w for w in vocab if w.get(lang) and w["gr"] in allowed_words
           and w["id"] not in seen]
    if not words:return None
    rng=_rng(uid,pos,slot,"vocab")
    word=(next((w for w in words if w["id"]==fixed_id),None) if fixed_id else
          next((w for w in words if w["gr"]==focus),None) if focus else None)
    if word is None:word=_pick(words,rng,seen)
    if word is None:return None
    chapter = pos // PER_CHAPTER + 1
    target = dict(word, kind="word", chapter=chapter)
    candidates = [dict(w, kind="word", chapter=chapter) for w in words if w["id"] != word["id"]]
    try:
        pairs = distractor_quality.select_pairs(
            target, candidates, "gr-ru", word[lang], lang, chapter, rng,
            lambda other: other[lang],
            accepted=accepted_glosses.accepted(target, "gr-ru", lang, word[lang]),
            include_accepted_variants=False)
    except ValueError:
        return None
    opts = [p[0] for p in pairs]
    return dict(type="lexicon",id=word["id"],kind="lexicon",chapter=pos//PER_CHAPTER+1,
                family="lexicon",direction="gr-ru",prompt=word["gr"],choices=opts,
                lang=lang,note="Ελληνικά → ?",wordAudio=audio(word["gr"]))


def _life_scene(uid,pos,slot,chapter,lang,seen,chapters=None):
    choices=[s for s in greek_life.SCENES if s["chapter"]<=chapter and s["id"] not in seen
             and (chapters is None or s["chapter"] in chapters)]
    if not choices:return None
    current=[s for s in choices if s["chapter"]==chapter]
    rng=_rng(uid,pos,slot,"life")
    scene=_pick(current or choices,rng,seen)
    return dict(type="life",id=scene["id"],kind="life",chapter=scene["chapter"],
                family="life",prompt=scene_text(scene,"prompt",lang),
                promptLang=lang,lang=lang,typedAnswer=True)

def _as_question(card,uid,pos,slot,lang,fmt,audio,chapter=None,cards=None,direction=None):
    direction=direction or _direction(card,_rng(uid,pos,slot,"direction"))
    q=fmt(card,direction,lang)
    if chapter is not None and cards is not None:
        q=_scoped_quiz_options(q,card,chapter,cards,uid,pos,slot)
    if card["kind"]=="word" and direction=="gr-ru":
        q["wordAudio"]=audio(card["gr"])
    if card["kind"]=="dialogue":
        # The classic formatter has all gaps for local sequencing. Guided
        # lessons sequence on the server, so no future answer key is public.
        q.pop("dialogueGaps",None)
        q.update(activeGap=int(direction[3:]),gapCount=len(card["gaps"]),
                 gapIndices=[int(direction[3:])],filledGaps={},
                 note=_text(lang,"dialogue_instruction"))
    q["type"]="quiz"
    return q


def _review_candidates(s,chapter,cards,vocab,lang,fmt,audio):
    by_id={c["id"]:c for c in cards}
    word_by_id={w["id"]:w for w in vocab}
    choices=[]
    for key,info in s["backlog"].items():
        if not info.get("due") or info.get("chapter",99)>chapter:continue
        if info["kind"]=="lexicon" and info["id"] in word_by_id:
            choices.append((info["id"],info))
        elif info["kind"]=="life" and info["id"] in greek_life.BY_ID and greek_life.BY_ID[info["id"]]["chapter"]<=chapter:
            choices.append((info["id"],info))
        elif info["id"] in by_id:
            choices.append((info["id"],info))
    choices.sort(key=lambda x:(-x[1]["errors"],x[1]["lastWrong"],x[0]))
    return choices

def _build_lesson(s,uid,lang,cards,vocab,fmt,ready,listening_on,audio,adaptive_profile=None):
    pos=s["position"]
    meta=_meta(s,pos,lang)
    chapter=meta["chapter"];family=meta["family"];target=meta["target"]
    scope_chapters=chapter_scope.selected(s) if "selectedChapters" in s else None
    if scope_chapters is not None:
        cards=[c for c in cards if c.get("chapter") in scope_chapters]
    base=_book_base(chapter,cards,ready)
    pool=_candidates(family,chapter,cards,ready,listening_on)
    name_key=meta["nameKey"]
    if not pool and family!="life":
        pool=[c for c in base if c["kind"] in ("phrase","sentence")] or base
        name_key="chapter_practice";family="book"
    elif family=="listening" and not listening_on:
        name_key="phrase_practice";family="book"
    allowed_words={c["gr"] for c in base if c["kind"]=="word"}
    scoped_vocab=[w for w in vocab if w.get("gr") in allowed_words]
    by_id={c["id"]:c for c in cards}
    eligible_ids={c["id"] for c in pool}
    by_vocab={w["id"]:w for w in scoped_vocab}

    def question(card,slot,direction=None):
        return _as_question(card,uid,pos,slot,lang,fmt,audio,chapter,
            cards if card["kind"]=="listening" else base,direction)

    # Reserve due responses before normal material is chosen. Only the same
    # named skill and verified chapter scope can take up to 20% of the lesson.
    reviews=[]
    if adaptive_profile:
        # Keep the scheduled subject and chapter. One failed item plus one
        # different example of its rule is useful transfer without replacing
        # the ordinary lesson or breaking a five-step linked scenario.
        adaptive_pool=([dict(scene,kind="life") for scene in greek_life.SCENES
                        if scene["chapter"]<=chapter and
                        (scope_chapters is None or scene["chapter"] in scope_chapters)]
                       if family=="life" else
                       [c for c in pool if c.get("kind")!="dialogue" and
                        c.get("group")!="review_scenario"])
        ranked=[c for c in adaptive_pool
                if adaptive_practice.card_priority(adaptive_profile,c)>0]
        _rng(uid,pos,0,"adaptive").shuffle(ranked)
        debt=adaptive_profile.get("cardScores",{})
        ranked.sort(key=lambda c:(-adaptive_practice.card_priority(adaptive_profile,c),
                                   -debt.get(c["id"],0)))
        chosen=[]
        if ranked:
            chosen.append(ranked[0])
            others=[c for c in ranked if c["id"]!=chosen[0]["id"]]
            others.sort(key=lambda c:(c["id"] in debt,
                                      -adaptive_practice.card_priority(adaptive_profile,c)))
            if others:chosen.append(others[0])
        for card in chosen:
            try:
                if card["kind"]=="life":
                    q=dict(type="life",id=card["id"],kind="life",chapter=card["chapter"],
                           prompt=scene_text(card,"prompt",lang),promptLang=lang,
                           lang=lang,typedAnswer=True)
                else:q=question(card,len(reviews))
                q.update(family=family,review=True,adaptive=True)
                reviews.append(q)
            except (ValueError,KeyError,IndexError):
                continue
    for rid,info in _review_candidates(s,chapter,cards,scoped_vocab,lang,fmt,audio):
        if len(reviews)>=2:break
        if info.get("family")!=family or any(q["id"]==rid for q in reviews):continue
        if (adaptive_profile and rid in adaptive_profile.get("cardScores",{}) and
                adaptive_profile["cardScores"][rid]<=0):continue
        try:
            if info["kind"]=="lexicon":
                if rid not in by_vocab:continue
                q=_lexicon(scoped_vocab,uid,pos,len(reviews),lang,audio,set(),
                           allowed_words,fixed_id=rid)
                candidates=[q] if q else []
            elif info["kind"]=="life":
                scene=greek_life.BY_ID.get(rid)
                if not scene or scene["chapter"]>chapter or (scope_chapters is not None and scene["chapter"] not in scope_chapters):continue
                candidates=[dict(type="life",id=rid,kind="life",chapter=scene["chapter"],
                    family=family,prompt=scene_text(scene,"prompt",lang),
                    promptLang=lang,lang=lang,typedAnswer=True)]
            else:
                card=by_id.get(rid)
                if not card or rid not in eligible_ids or ready(card)>chapter:continue
                if card["kind"]=="listening" and not listening_on:continue
                if card["kind"]=="dialogue":
                    # Historical guided dialogues only assessed gap0. New
                    # errors preserve their exact slot without renaming IDs.
                    directions=info.get("dueDirections") or ["gap0"]
                    candidates=[question(card,len(reviews),direction)
                                for direction in directions
                                if direction in {f"gap{i}" for i in range(len(card["gaps"]))}]
                else:
                    candidates=[question(card,len(reviews))]
            for q in candidates:
                q.update(family=family,review=True)
                if q["kind"]=="dialogue":q["dialogueGroup"]=f"{pos}:review:{rid}"
                reviews.append(q)
                if len(reviews)==2:break
        except (ValueError,KeyError,IndexError):continue
        if len(reviews)==2:break

    def normal_questions(limit,reserved):
        used=set(reserved);items=[]
        if family=="life":
            for slot in range(limit):
                q=_life_scene(uid,pos,slot,chapter,lang,used,scope_chapters)
                if not q:break
                q.update(review=False,cardIndex=len(items))
                items.append(q);used.add(q["id"])
            return items
        available=[c for c in pool if c["id"] not in used]
        # Reuse the existing complete-block selector. A filtered/partial
        # scenario never reappears in the ordinary random pool.
        linked,ordinary=mixed_review_selection.select_block(
            [(c,None,100 if c.get("chapter")==chapter else c.get("chapter",0))
             for c in available],limit,_rng(uid,pos,0,"scenario"))
        if linked:
            block=[]
            try:
                for card,_,_ in linked:
                    q=question(card,len(block))
                    q.update(family=family,review=False,cardIndex=len(block))
                    block.append(q)
            except (ValueError,KeyError,IndexError):block=[]
            if len(block)==5:
                items.extend(block);used.update(q["id"] for q in block)
        available=[c for c,_,_ in ordinary if c["id"] not in used]
        card_index=len(items)
        while available and len(items)<limit:
            local=[c for c in available if c.get("chapter")==chapter]
            card=_pick(local or available,_rng(uid,pos,len(used),family),used)
            if not card:break
            used.add(card["id"])
            available=[c for c in available if c["id"] not in used]
            try:
                if family=="lexicon":
                    q=_lexicon(scoped_vocab,uid,pos,len(items),lang,audio,used,
                               allowed_words,focus=card["gr"])
                    block=[q or question(card,len(items))]
                elif card["kind"]=="dialogue":
                    block=[question(card,len(items)+i,f"gap{i}")
                           for i in range(len(card["gaps"]))]
                    for q in block:q["dialogueGroup"]=f"{pos}:{card_index}:{card['id']}"
                else:block=[question(card,len(items))]
            except (ValueError,KeyError,IndexError):continue
            if not block or len(items)+len(block)>limit:continue
            for q in block:
                q.update(family=family,review=False,cardIndex=card_index)
                items.append(q);used.add(q["id"])
            card_index+=1
        return items

    review_count=min(2,len(reviews),target//5)
    while True:
        selected=reviews[:review_count]
        items=normal_questions(target-review_count,{q["id"] for q in selected})
        if review_count==0 or len(items)>=4*review_count:break
        review_count-=1
    if not items:raise ValueError("not_enough_lesson_material")
    next_card=max((q.get("cardIndex",i) for i,q in enumerate(items)),default=-1)+1
    groups={}
    for q in selected:
        group=q.get("dialogueGroup") or (q["id"],q.get("direction"))
        if group not in groups:groups[group]=next_card;next_card+=1
        q["cardIndex"]=groups[group];items.append(q)
    stamp=_stamp()
    return dict(index=pos,chapter=chapter,family=family,nameKey=name_key,
                name=_text(lang,name_key),goal=_text(lang,_goal_key(family,chapter)),
                generatorVersion=5,runId=uuid.uuid4().hex,lang=lang,
                items=items,at=0,startedAt=stamp,lastAt=stamp,activeSeconds=0,
                attempts=0,errors=0,correct=0,skips=0,paused=False,
                adaptiveCount=sum(bool(q.get("adaptive")) for q in items))


def _backlog_view(s):
    due=[{k:v for k,v in item.items() if k in ("id","kind","chapter","prompt","errors","lastWrong","family")}
         for item in s["backlog"].values() if item.get("due")]
    due.sort(key=lambda x:(-x["errors"],x["lastWrong"]),reverse=False)
    by_family={}
    for x in due:by_family[x["family"]]=by_family.get(x["family"],0)+1
    return {"due":len(due),"byFamily":by_family,"items":due[:12],
            "totalMistakes":sum(x["errors"] for x in s["backlog"].values())}

def _summary(s,lang):
    chapter=s["position"]//PER_CHAPTER+1
    prior=(s["position"]>0 and s["position"]%PER_CHAPTER==0 and
           any(x["index"]==s["position"]-1 for x in s["lessons"]) and
           (s["position"]//PER_CHAPTER not in s.get("roundSeen",[])))
    shown=(s["position"]//PER_CHAPTER if prior else min(_cap(s),chapter))
    shown=max(1,min(_cap(s),shown))
    if "selectedChapters" in s:
        selected=s["selectedChapters"]
        latest=next((x["chapter"] for x in reversed(s["lessons"])
                     if x["chapter"] in selected),selected[-1] if selected else 1)
        shown=s.get("pendingRound") or (chapter if chapter in selected else latest)
    floor=(shown-1)*PER_CHAPTER
    results=[x for x in s["lessons"] if floor<=x["index"]<floor+PER_CHAPTER]
    finished=len(results)==8
    attempts=sum(x["attempts"] for x in results)
    errors=sum(x["errors"] for x in results)
    spent=sum(x["activeSeconds"] for x in results)
    elapsed=_elapsed(results[0]["startedAt"],results[-1]["finishedAt"]) if results else 0
    return {"chapter":shown,"finished":finished,"lessonsCompleted":len(results),
            "scope":"completed_lessons_in_chapter","includesActiveLesson":False,
             "activeSeconds":spent,"elapsedSeconds":elapsed,"attempts":attempts,"errors":errors,
            "accuracy":round(100*(attempts-errors)/attempts) if attempts else None,
            "lessons":results}

def _public_question(active):
    if active["at"]>=len(active["items"]):return None
    q=copy.deepcopy(active["items"][active["at"]])
    q.pop("revealedAnswer",None)
    q.pop("dialogueGaps",None)
    if q["kind"]=="dialogue":
        q.setdefault("activeGap",int(q.get("direction","gap0")[3:]))
        q.setdefault("gapCount",len(active["items"][active["at"]].get("dialogueGaps",[])) or 1)
        group=q.get("dialogueGroup")
        filled={}
        if group:
            for prior in active["items"][:active["at"]]:
                if prior.get("dialogueGroup")==group and "revealedAnswer" in prior:
                    filled[str(prior["activeGap"])]=prior["revealedAnswer"]
        q["filledGaps"]=filled
        q["gapIndices"]=[q["activeGap"]]
        if not q.get("allowRepeatChoices"):
            q["choices"]=[value for value in q.get("choices",[]) if value not in filled.values()]
    return q

def _view(s,rev,lang):
    cap=_cap(s)
    finished=s["position"]>=cap*PER_CHAPTER
    shown_ch=_summary(s,lang)["chapter"]
    waiting_round=(s["position"]>0 and s["position"]%PER_CHAPTER==0 and
        any(x["index"]==s["position"]-1 for x in s["lessons"]) and
        s["position"]//PER_CHAPTER not in s.get("roundSeen",[]) and
        s["position"]<cap*PER_CHAPTER)
    if "selectedChapters" in s:
        waiting_round=bool(s.get("pendingRound")) and not finished
    done={x["index"]:x for x in s["lessons"]}
    nodes=[]
    upcoming=_interleaved(s) and not waiting_round and not finished
    indices=(_remaining_positions(s)[:PER_CHAPTER] if upcoming else
             range((shown_ch-1)*PER_CHAPTER,shown_ch*PER_CHAPTER))
    for sequence,i in enumerate(indices,1):
        chapter=i//PER_CHAPTER+1
        status=("completed" if i in done else
                "current" if i==s["position"] and not finished else
                "unavailable" if i in s.get("unavailableLessons",[]) else
                "skipped" if i<s.get("jumpedThrough",0) else "locked")
        family=FAMILIES[i%PER_CHAPTER]
        node={"index":i,"number":i%PER_CHAPTER+1,"chapter":chapter,
              "sequence":sequence,"state":status}
        if status in ("completed","current") or upcoming:
            if status=="completed" and i in done:node["name"]=_text(lang,done[i]["nameKey"]) if done[i].get("nameKey") else done[i]["name"]
            else:node["name"]=_meta(s,i,lang)["name"]
            node["family"]=family
            if status=="current" or upcoming:node["goal"]=_text(lang,_goal_key(family,chapter))
        if status=="completed":
            info=done[i]
            node["stats"]={k:info[k] for k in ("attempts","errors","activeSeconds","correct")}
        nodes.append(node)
    active=s.get("active")
    task=_public_question(active) if active else None
    card_count=(len({q.get("cardIndex",i) for i,q in enumerate(active["items"])})
                if active else 0)
    card_at=(task.get("cardIndex",active["at"]) if task else card_count)
    parked=list(s.get("parkedLessons",{}).values())
    progress_active=([active] if active else [])+parked
    return {"schema":2,"revision":rev,"position":s["position"],"chapterLimit":cap,
            "selectedChapters":chapter_scope.selected(s),"chapters":chapter_scope.catalog(),
            "emptyScope":not chapter_scope.selected(s),
            "parkedChapters":sorted({x["chapter"] for x in parked}),
            "unavailableLessons":list(s.get("unavailableLessons",[])),
            "round":shown_ch,"finished":finished,"nodes":nodes,
            "pathMode":"interleaved" if _interleaved(s) else "chapter",
            "nodesScope":"upcoming_lessons" if upcoming else "chapter",
            "hasStarted":s["hasStarted"],"canJump":"selectedChapters" not in s and s["position"]==0 and not s["lessons"] and not s.get("active"),
        "roundReady":waiting_round,
            "lesson":({"index":active["index"],"runId":active.get("runId"),
                       "name":_text(lang,active["nameKey"]) if active.get("nameKey") else active["name"],
                       "family":active["family"],"goal":_text(lang,_goal_key(active["family"],active["chapter"])),
                       "lang":active.get("lang",task.get("lang") if task else lang),
                       "cardAt":card_at,"cardCount":card_count,"progressUnit":"responses",
                       "chapter":active["chapter"],"at":active["at"],"count":len(active["items"]),
                       "activeSeconds":active["activeSeconds"],"attempts":active["attempts"],
                       "errors":active["errors"],"correct":active["correct"],
                       "paused":active["paused"],"question":task,
                       "adaptiveCount":active.get("adaptiveCount",0)}
                      if active and not finished else None),
            "roundStats":_summary(s,lang),"backlog":_backlog_view(s),
            "lastCompletedLesson":copy.deepcopy(s["lessons"][-1]) if s["lessons"] else None,
            "progressScope":"guided_lessons","timeEstimate":True,
            "totals":{"scope":"guided_lessons","includesActiveLesson":bool(active),
                      "includesParkedLessons":bool(parked),
                      "answerUnit":"graded_responses","lessons":len(s["lessons"]),
                      "activeSeconds":sum(x["activeSeconds"] for x in s["lessons"]+progress_active),
                      "answers":sum(x["attempts"] for x in s["lessons"]+progress_active),
                      "errors":sum(x["errors"] for x in s["lessons"]+progress_active)}}

def _retitle_current(view,lang,materials):
    """Preview scheduled lesson families without generating future questions.

    No generation or DB mutation: the preview reads only candidate availability.
    """
    if not materials:return view
    cards,_,_,ready,listening_on,_=materials
    cards=[c for c in cards if c.get("chapter") in view["selectedChapters"]]
    for node in view["nodes"]:
        if node["state"]!="current" and not (
                view.get("nodesScope")=="upcoming_lessons" and node["state"]=="locked"):continue
        meta=_meta(None,node["index"],lang)
        family=meta["family"]
        if not _candidates(family,meta["chapter"],cards,ready,listening_on) and family!="life":
            node["name"]=_text(lang,"chapter_practice")
            node["family"]="book"
        elif family=="listening" and not listening_on:
            node["name"]=_text(lang,"phrase_practice")
            node["family"]="book"
        node["goal"]=_text(lang,_goal_key(node["family"],meta["chapter"]))
    return view


def board_get(db,uid,lang,*_ignored):
    if lang not in tracks.LANGUAGES:raise ValueError("invalid_language")
    if not db.in_transaction:db.execute("BEGIN IMMEDIATE")
    s,rev,migrate=_load(db,uid)
    if migrate:
        tracks._save(db,uid,"board","shared",s,rev);rev+=1
    # Do NOT generate future lessons on GET. Locked lesson content is unknown.
    return _retitle_current(_view(s,rev,lang),lang,_ignored)

def _record_error(s,q,chapter):
    key=q["kind"]+":"+q["id"]
    row=s["backlog"].setdefault(key,{"id":q["id"],"kind":q["kind"],
        "chapter":chapter,"family":q.get("family",q["kind"]),"prompt":q["prompt"],
        "errors":0,"due":True,"lastWrong":_stamp()})
    row["errors"]+=1;row["due"]=True;row["lastWrong"]=_stamp()
    if q["kind"]=="dialogue":
        due=row.setdefault("dueDirections",[])
        if q["direction"] not in due:due.append(q["direction"])
    return key

def _review_success(s,q):
    key=q["kind"]+":"+q["id"]
    if q.get("review") and key in s["backlog"]:
        row=s["backlog"][key]
        if q["kind"]=="dialogue" and row.get("dueDirections"):
            row["dueDirections"]=[d for d in row["dueDirections"] if d!=q["direction"]]
            row["due"]=bool(row["dueDirections"])
        else:row["due"]=False

def _update_time(active):
    now=_stamp()
    if not active["paused"]:
        # Active engagement time is capped to avoid treating a night with a
        # browser left open as an 8-hour learning session.
        active["activeSeconds"]+=min(120,_elapsed(active["lastAt"],now))
    active["lastAt"]=now

def answer_active(db,uid,s,body,scorer,extra_scorer=None):
    """Shared first-response scoring, time and backlog contract for lessons/practice."""
    action=body.get("action")
    active=s.get("active")
    if not active or active["paused"]:raise ValueError("no_active_lesson")
    q=active["items"][active["at"]]
    if body.get("questionId")!=q["id"] or body.get("lessonIndex")!=active["index"]:
        raise ValueError("stale_track")
    _update_time(active)
    if action=="skip":
        if not s.get("canSkip"):raise ValueError("skip_not_allowed")
        feedback={"correct":False,"skipped":True,"unverified":True}
        active["skips"]+=1
        s["canSkip"]=False
        active["at"]+=1
    else:
        selected=body.get("selected")
        if not isinstance(selected,str) or len(selected)>500:raise ValueError("invalid_answer")
        if q["type"]=="reading" and extra_scorer:
            feedback=extra_scorer(q,selected)
            s["canSkip"]=False
        elif q["type"]=="life":
            scene=greek_life.BY_ID[q["id"]]
            result=life_answer_check.evaluate(selected,scene["accepted"],q["lang"])
            feedback={"correct":result["correct"],"unverified":result["unverified"],
                      "answer":result["closest"],"closestAnswer":result["closest"],
                      "explanation":result["explanation"],"orthographyNote":result["orthographyNote"],
                      "alternatives":list(life_answer_check.reviewed_answers(scene["accepted"])),
                      "translation":scene_text(scene,"translation",q["lang"]),
                      "translationLang":q["lang"]}
            s["canSkip"]=bool(result["unverified"])
        elif q["type"]=="lexicon":
            if selected not in q["choices"]:raise ValueError("invalid_choice")
            import vocab_lessons as vocab_mod
            original=vocab_mod.VOCAB_BY_ID[q["id"]]
            expected=original[q["lang"]]
            accepted=accepted_glosses.accepted(original,"gr-ru",q["lang"],expected)
            correct=tracks._normalized(selected) in {tracks._normalized(value) for value in accepted}
            feedback={"correct":correct,"answer":expected,"acceptedAnswers":accepted,
                      "explanation":None if correct else
                      _text(q["lang"],"lexicon_review")}
            lexical_guidance.after_score(feedback,original,"gr-target",q["lang"],selected,expected)
            s["canSkip"]=False
        else:
            # Grammar-fill cards may use an authored free-text answer,
            # with no multiple-choice options at all.
            if (not q.get("typedAnswer") and q["kind"] not in ("order","accent")
                    and selected not in _public_question(active).get("choices",[])):
                raise ValueError("invalid_choice")
            feedback=scorer(uid,{"id":q["id"],"direction":q["direction"],"lang":q["lang"],
                          "selected":selected},injected_db=db)
            s["canSkip"]=False
        if q["kind"]=="dialogue":
            q["revealedAnswer"]=feedback.get("answer",selected)
            if q.get("activeGap",0)<q.get("gapCount",1)-1:
                for key in ("dialogueFullTemplate","dialogueFullGlosses","dialogueFullLang"):
                    feedback.pop(key,None)
            feedback.update(activeGap=q.get("activeGap",0),gapCount=q.get("gapCount",1))
        # One submission = one finalized question. The learner sees the
        # correction, then moves on with Next; repeating the just-shown
        # correct option is not evidence of learning. Incorrect items
        # enter the durable review backlog for a *later* lesson.
        if feedback["correct"]:
            active["attempts"]+=1
            active["correct"]+=1
            _review_success(s,q)
        elif feedback.get("unverified"):
            # A creative phrasing may be valid Greek; neither score nor
            # mistake debt is assigned to a verdict we cannot justify.
            active["skips"]+=1
        else:
            active["attempts"]+=1
            active["errors"]+=1
            _record_error(s,q,active["chapter"])
        active["at"]+=1
        s["canSkip"]=False
    return feedback


def board_action(db,uid,lang,body,scorer,materials=None):
    if lang not in tracks.LANGUAGES:raise ValueError("invalid_language")
    if not db.in_transaction:db.execute("BEGIN IMMEDIATE")
    s,rev,migrate=_load(db,uid)
    if body.get("revision")!=rev:raise ValueError("stale_track")
    action=body.get("action")
    feedback=None
    if action=="scope":
        if "chapters" in body:
            _change_scope(s,chapter_scope.validate(body["chapters"]))
        else:
            value=body.get("chapterLimit")
            if isinstance(value,bool) or not isinstance(value,int) or not 1<=value<=MAX_CHAPTER:
                raise ValueError("invalid_chapter")
            if "selectedChapters" in s:
                _change_scope(s,chapter_scope.validate(list(range(1,value+1))))
            else:
                s["chapterLimit"]=value
    elif action=="continue_round":
        if "selectedChapters" in s:
            n=s.pop("pendingRound",None)
            if not n:raise ValueError("round_not_complete")
        else:
            if not s["position"] or s["position"]%PER_CHAPTER or s["position"]>=_cap(s)*PER_CHAPTER:
                raise ValueError("round_not_complete")
            n=s["position"]//PER_CHAPTER
        if n not in s["roundSeen"]:s["roundSeen"].append(n)
    elif action=="jump":
        value=body.get("chapter")
        if "selectedChapters" in s or not isinstance(value,int) or isinstance(value,bool) or not 1<=value<=_cap(s) or s["lessons"] or s.get("active") or s["position"]!=0:
            raise ValueError("invalid_jump")
        s["skips"]+=(value-1)*PER_CHAPTER
        s["jumpedThrough"]=(value-1)*PER_CHAPTER
        s["position"]=(value-1)*PER_CHAPTER
    elif action=="lesson_start":
        if not chapter_scope.selected(s):raise ValueError("empty_chapter_scope")
        if s.get("pendingRound"):raise ValueError("round_report_not_seen")
        if s["position"]>=_cap(s)*PER_CHAPTER:raise ValueError("chapter_limit_reached")
        if ("selectedChapters" not in s and s["position"]>0 and
            s["position"]%PER_CHAPTER==0 and
            any(x["index"]==s["position"]-1 for x in s["lessons"]) and
            s["position"]//PER_CHAPTER not in s["roundSeen"]):
            raise ValueError("round_report_not_seen")
        if s["active"] is None:
            if not materials:raise ValueError("missing_materials")
            while s["position"]<_cap(s)*PER_CHAPTER:
                try:
                    chapter=_meta(s,s["position"],lang)["chapter"]
                    adaptive=adaptive_practice.profile(db,uid,materials,
                        [c for c in chapter_scope.selected(s) if c<=chapter],lang)
                    s["active"]=_build_lesson(s,uid,lang,*materials,adaptive_profile=adaptive)
                    s["active"]["selectedChapters"]=chapter_scope.selected(s)
                    s["hasStarted"]=True
                    break
                except ValueError as error:
                    if str(error)!="not_enough_lesson_material" or "selectedChapters" not in s:
                        raise
                    unavailable=s["position"]
                    s.setdefault("unavailableLessons",[]).append(unavailable)
                    chapter=unavailable//PER_CHAPTER+1
                    chapter_resolved=_chapter_resolved(s,chapter)
                    _select_position(s)
                    if (chapter_resolved and s["position"]<MAX_CHAPTER*PER_CHAPTER
                            and chapter not in s["roundSeen"]):
                        s["pendingRound"]=chapter
                        break
                    if s.get("active"):break
        elif s["active"]["paused"]:
            s["active"]["paused"]=False;s["active"]["lastAt"]=_stamp()
        elif s["active"]["items"][s["active"]["at"]].get("lang")!=lang:
            # Changing UI language cannot silently rewrite already scored
            # cards. Keep unfinished lesson's source language unchanged.
            pass
    elif action=="pause":
        active=s.get("active")
        if not active:raise ValueError("no_active_lesson")
        _update_time(active);active["paused"]=True
    elif action in ("answer","skip"):
        feedback=answer_active(db,uid,s,body,scorer)
        active=s["active"]
        if active["at"]>=len(active["items"]):
            complete=dict(index=active["index"],chapter=active["chapter"],family=active["family"],
                          name=active["name"],nameKey=active.get("nameKey"),
                          selectedChapters=active.get("selectedChapters",list(range(1,active["chapter"]+1))),
                          runId=active.get("runId"),lang=active.get("lang",lang),
                          attempts=active["attempts"],errors=active["errors"],
                          correct=active["correct"],skips=active["skips"],
                          activeSeconds=active["activeSeconds"],startedAt=active["startedAt"],
                          finishedAt=_stamp(),total=len(active["items"]),
                          cardCount=len({q.get("cardIndex",i) for i,q in enumerate(active["items"])}),
                          progressUnit="responses",adaptiveCount=active.get("adaptiveCount",0))
            s["lessons"].append(complete)
            s["position"]+=1
            s["active"]=None;s["canSkip"]=False
            feedback["lessonComplete"]=complete
            round_finished=s["position"]%PER_CHAPTER==0
            if "selectedChapters" in s:
                round_finished=_chapter_resolved(s,complete["chapter"])
                _select_position(s)
                if (round_finished and s["position"]<MAX_CHAPTER*PER_CHAPTER
                        and complete["chapter"] not in s["roundSeen"]):
                    s["pendingRound"]=complete["chapter"]
            if round_finished:
                feedback["roundFinished"]=True
    else:raise ValueError("invalid_board_action")
    tracks._save(db,uid,"board","shared",s,rev)
    out=_retitle_current(_view(s,rev+1,lang),lang,materials)
    out["feedback"]=feedback
    return out
