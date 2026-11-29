"""Statistics report operations using the existing durable AI service/ledger."""
import json
import ai_insights as insights
from ai_provider import reserve_text_cost


def rows(service, db, uid, lang):
    found = db.execute("""SELECT * FROM ai_jobs WHERE owner=? AND kind='insights'
        AND status!='deleted' AND created>? ORDER BY created DESC,rowid DESC LIMIT 100""",
        (uid, service.clock()-insights.DAYS*86400)).fetchall()
    return [r for r in found if not service._expired(r) and json.loads(r["payload"])["lang"]==lang]


def options(service, uid, lang):
    from ai_service import AIError
    if lang not in insights.rules.LANGUAGES:
        raise AIError("invalid_locale")
    with service.db() as db:
        if not service._permitted(uid,"insights",db):
            return {"enabled":False,"accessRequests":bool(service.config.approvers)}
        current=insights.build(db,uid,service.app,lang,service.clock())
        saved_rows=rows(service,db,uid,lang)
    latest=saved_rows[0] if saved_rows else None
    saved=next((r for r in saved_rows if r["status"]=="succeeded"),None)
    payload=json.loads(latest["payload"]) if latest else {}
    new=len(set(current["boardRunIds"])-set(payload.get("boardRunIds",[])))
    follow=[]
    if saved:
        previous=json.loads(saved["payload"])
        previous["priorityIds"]=[p["id"] for p in json.loads(saved["result"])["priorities"]]
        follow=insights.followup(previous,current)
    active=bool(latest and latest["status"] in ("queued","running"))
    return {"enabled":True,"ready":current["ready"],"reason":current["reason"],
            "period":current["context"]["period"],"requiredLessons":insights.MIN_LESSONS,
            "refreshLessons":insights.REFRESH_LESSONS,"newLessons":new,
            "fingerprint":current["fingerprint"],
            "canGenerate":current["ready"] and not active and (not latest or new>=insights.REFRESH_LESSONS),
            "canRetry":current["ready"] and bool(latest and latest["status"] in ("failed","unknown","cancelled")),
            "job":service._public_job(latest) if latest else None,
            "report":service._public_job(saved) if saved else None,"followup":follow}


def generate(service, uid, lang, operation_id, fingerprint, retry_of=None):
    from ai_service import AIError, _id, _dump
    service._permission(uid,"insights")
    operation_id=_id(operation_id)
    if lang not in insights.rules.LANGUAGES or not isinstance(fingerprint,str) or len(fingerprint)!=64:
        raise AIError("invalid_insights_request")
    if retry_of is not None:
        retry_of=_id(retry_of)
    replay=service._replay(uid,operation_id,"insights",None,
                          {"lang":lang,"evidenceHash":fingerprint,"retryOf":retry_of})
    if replay:
        return replay
    generation=service._owner_generation(uid)
    with service.db() as db:
        current=insights.build(db,uid,service.app,lang,service.clock())
    if not current["ready"]:
        raise AIError("insights_insufficient_evidence",422)
    if fingerprint!=current["fingerprint"]:
        raise AIError("insights_changed",409)
    payload={k:current[k] for k in ("context","sources","boardRunIds","expiresAt")}
    payload.update(lang=lang,evidenceHash=fingerprint,retryOf=retry_of,
                   promptVersion=insights.VERSION,model=service.config.text_model,
                   seenTargets={p["id"]:sorted({e["target"] for e in current["events"] if e["pattern"]==p["id"]})
                                for p in current["context"]["patterns"]})
    reserve=reserve_text_cost(len((_dump(payload["context"])+insights.INSTRUCTIONS+
                                  _dump(insights.response_schema(payload["context"]))).encode())+512,
                              max_output_tokens=insights.MAX_OUTPUT_TOKENS)
    cache_key="insights-retry:"+retry_of if retry_of else "insights:"+fingerprint
    return service._enqueue(uid,operation_id,"insights","stats-"+fingerprint,payload,reserve,
                            cache_key=cache_key,expected_generation=generation)


def admission(service, db, uid, payload, operation_id):
    from ai_service import AIError
    if not insights.sources_live(db,uid,payload,service.clock()):
        raise AIError("insights_changed",409)
    latest=next(iter(rows(service,db,uid,payload["lang"])),None)
    retry=payload.get("retryOf")
    if retry:
        if not latest or latest["id"]!=retry or latest["status"] not in ("failed","cancelled","unknown"):
            raise AIError("insights_changed",409)
    elif latest:
        old=json.loads(latest["payload"])
        new=len(set(payload["boardRunIds"])-set(old["boardRunIds"]))
        if latest["status"] in ("queued","running") or new<insights.REFRESH_LESSONS:
            # Same-fingerprint requests already reuse the cache in _enqueue.
            # Do not alias a changed request onto a different payload: its replay
            # would no longer have a consistent operation identity.
            raise AIError("insights_refresh_locked",409)
    return None
