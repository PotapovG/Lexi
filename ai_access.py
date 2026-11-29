"""Owner-approved, persistent AI access. No provider calls or credentials."""
from __future__ import annotations
import datetime as dt
import secrets
import time

REAPPLY_SECONDS = 24 * 3600

class AccessError(ValueError):
    def __init__(self, code, status=400):
        self.code, self.status = code, status
        super().__init__(code)

def schema(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS ai_access_requests(
      owner TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE,
      state TEXT NOT NULL CHECK(state IN ('pending','approved','rejected','revoked')),
      requested REAL NOT NULL, updated REAL NOT NULL,
      decided_by TEXT, revision INTEGER NOT NULL);
    CREATE INDEX IF NOT EXISTS ai_access_state ON ai_access_requests(state,updated);
    CREATE TABLE IF NOT EXISTS ai_access_audit(
      id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL,
      actor TEXT NOT NULL, action TEXT NOT NULL, created REAL NOT NULL,
      revision INTEGER NOT NULL);
    """)

def approved(db, uid):
    return db.execute("SELECT 1 FROM ai_access_requests WHERE owner=? AND state='approved'", (uid,)).fetchone() is not None

def permits(db, config, uid, kind):
    # Keep the original behavior when the feature has not been configured.
    # Dynamic grants never replace the global feature, credential or speech gates.
    grant = bool(config.approvers and uid not in config.cohort and approved(db, uid))
    return config.permits(uid, kind, approved=grant)

def stamp(value):
    return dt.datetime.fromtimestamp(value, dt.timezone.utc).isoformat(timespec="seconds")

def _public(row):
    return {"id":row["request_id"],"state":row["state"],"requestedAt":stamp(row["requested"]),
            "updatedAt":stamp(row["updated"]),"revision":row["revision"]}

def status(db, config, uid, now=None):
    now = time.time() if now is None else now
    configured = bool(config.approvers)
    admin = configured and uid in config.approvers
    row = db.execute("SELECT * FROM ai_access_requests WHERE owner=?", (uid,)).fetchone()
    state = "existing" if uid in config.cohort else row["state"] if row else "none"
    can_request = configured and (state == "none" or
                  state in ("rejected","revoked") and row["updated"] + REAPPLY_SECONDS <= now)
    result = {"configured":configured,"admin":admin,"state":state,"canRequest":bool(can_request)}
    if row:
        result["updatedAt"] = stamp(row["updated"])
    if admin:
        # Paginate in a future version if the private class grows beyond 500.
        rows = db.execute("""SELECT r.*,a.nickname FROM ai_access_requests r
            JOIN accounts a ON a.user_id=r.owner
            ORDER BY CASE r.state WHEN 'pending' THEN 0 ELSE 1 END, r.updated DESC, r.request_id
            LIMIT 501""").fetchall()
        result["requests"] = [{**_public(r),"nickname":r["nickname"]} for r in rows[:500]]
        result["truncated"] = len(rows) > 500
    return result

def mutate(db, config, uid, body, now=None):
    """Call under BEGIN IMMEDIATE; one pending request/account; CAS admin writes."""
    now = time.time() if now is None else now
    if not config.approvers:
        raise AccessError("ai_access_disabled",503)
    action = body.get("action")
    if action == "request" and set(body) == {"action"}:
        row = db.execute("SELECT * FROM ai_access_requests WHERE owner=?", (uid,)).fetchone()
        if uid in config.cohort or row and row["state"] in ("pending","approved"):
            return status(db,config,uid,now)
        if row and row["updated"] + REAPPLY_SECONDS > now:
            raise AccessError("ai_access_cooldown",429)
        rid = row["request_id"] if row else secrets.token_hex(16)
        rev = row["revision"]+1 if row else 1
        db.execute("""INSERT INTO ai_access_requests(owner,request_id,state,requested,updated,decided_by,revision)
            VALUES(?,?,'pending',?,?,NULL,?)
            ON CONFLICT(owner) DO UPDATE SET state='pending',requested=excluded.requested,
            updated=excluded.updated,decided_by=NULL,revision=excluded.revision""",(uid,rid,now,now,rev))
    elif action in ("approve","reject","revoke") and set(body) == {"action","id","revision"}:
        if uid not in config.approvers:
            raise AccessError("ai_access_forbidden",403)
        if not isinstance(body["id"],str) or len(body["id"]) != 32 or type(body["revision"]) is not int:
            raise AccessError("invalid_ai_access_request")
        row = db.execute("SELECT * FROM ai_access_requests WHERE request_id=?", (body["id"],)).fetchone()
        if not row:
            raise AccessError("ai_access_not_found",404)
        target = {"approve":"approved","reject":"rejected","revoke":"revoked"}[action]
        if row["state"] == target and row["revision"] == body["revision"]+1:
            return status(db,config,uid,now)
        required = "approved" if action == "revoke" else "pending"
        if row["revision"] != body["revision"] or row["state"] != required:
            raise AccessError("ai_access_conflict",409)
        rid,rev = row["request_id"],row["revision"]+1
        db.execute("UPDATE ai_access_requests SET state=?,updated=?,decided_by=?,revision=? WHERE request_id=?",
                   (target,now,uid,rev,rid))
    else:
        raise AccessError("invalid_ai_access_request")
    db.execute("INSERT INTO ai_access_audit(request_id,actor,action,created,revision) VALUES(?,?,?,?,?)",
               (rid,uid,action,now,rev))
    return status(db,config,uid,now)
