"""Durable A1 exam attempts and bounded asynchronous AI jobs.

Objective grading never calls AI and never touches course grades/SRS.
Provider errors preserve frozen attempts; only explicit learner retry pays again.
"""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass
from fractions import Fraction
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import secrets
import threading
import time
import uuid

import ai_audio
import ai_access
import exam_ai
import exam_content
import exam_media
import exam_photo
from ai_provider import OpenAIProvider, ProviderError, text_cost, reserve_audio_cost, audio_usage_cost
from ai_service import (AIError, Config as LessonConfig, schema as lesson_ai_schema,
                        check_shared_budget, shared_ledger_totals, _usage_metadata)

RETENTION = 30 * 86400
JOB_TTL = 3600
LEASE_SECONDS = 100
MAX_ESSAY_CHARS = 6000
MAX_RECORDINGS = 24
MAX_PHOTOS = 12
MAX_LISTENING_PLAYS = 3
MAX_RECIPROCAL_TRANSCRIPT_BYTES = 2000
BATCH = 100
TERMINAL = {"succeeded", "failed", "unknown", "cancelled", "superseded", "deleted"}
RETRYABLE = {"failed", "unknown"}
ExamError = AIError

def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

def fingerprint(value):
    return hashlib.sha256(dump(value).encode()).hexdigest()

def identifier(value):
    if not isinstance(value, str):
        raise ExamError("invalid_request_id")
    try:
        result = str(uuid.UUID(value))
    except (ValueError, AttributeError):
        raise ExamError("invalid_request_id") from None
    if result != value:
        raise ExamError("invalid_request_id")
    return result

def stamp(value):
    return dt.datetime.fromtimestamp(value, dt.timezone.utc).isoformat(timespec="seconds")

@dataclass
class Config(LessonConfig):
    """Independent exam gate, shared credential/cohort/financial limits."""
    @classmethod
    def environment(cls):
        values = dict(LessonConfig.environment().__dict__)
        values["stage"] = os.getenv("LEXI_EXAM_STAGE", "disabled")
        values["speech_validated"] = os.getenv("LEXI_EXAM_SPEECH_VALIDATED") == "1"
        values["cohort"] = frozenset(filter(None, os.getenv(
            "LEXI_EXAM_COHORT", os.getenv("LEXI_AI_COHORT", "")).split(",")))
        return cls(**values)

    def permits(self, uid, kind="exam", *, approved=False):
        return bool(self.key and self.stage in ("internal", "pilot", "enabled")
                    and ((self.stage == "enabled" and not self.approvers)
                         or uid in self.cohort or self.approvers and approved))

def schema(db):
    lesson_ai_schema(db)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS exam_runs(
      id TEXT PRIMARY KEY,owner TEXT NOT NULL,paper_id TEXT NOT NULL,paper TEXT NOT NULL,
      lang TEXT NOT NULL,status TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 0,
      generation INTEGER NOT NULL DEFAULT 0,answers TEXT NOT NULL DEFAULT '{}',
      essays TEXT NOT NULL DEFAULT '{}',speaking TEXT NOT NULL,objective TEXT,result TEXT,
      created REAL NOT NULL,updated REAL NOT NULL,listening TEXT NOT NULL DEFAULT '{}',
      handwriting TEXT NOT NULL DEFAULT '{}');
    CREATE INDEX IF NOT EXISTS exam_runs_owner ON exam_runs(owner,updated);
    CREATE INDEX IF NOT EXISTS exam_runs_retention ON exam_runs(created,status);
    CREATE TABLE IF NOT EXISTS exam_jobs(
      id TEXT PRIMARY KEY,owner TEXT NOT NULL,run_id TEXT NOT NULL,kind TEXT NOT NULL,
      status TEXT NOT NULL,payload TEXT,result TEXT,error_code TEXT,
      generation INTEGER NOT NULL,owner_generation INTEGER NOT NULL,
      reserved INTEGER NOT NULL,actual INTEGER,usage TEXT,
      created REAL NOT NULL,updated REAL NOT NULL,lease_until REAL,worker_id TEXT,
      replaces_id TEXT);
    CREATE INDEX IF NOT EXISTS exam_jobs_queue ON exam_jobs(status,created);
    CREATE INDEX IF NOT EXISTS exam_jobs_budget ON exam_jobs(created,owner);
    CREATE INDEX IF NOT EXISTS exam_jobs_run ON exam_jobs(run_id,created);
    CREATE TABLE IF NOT EXISTS exam_operations(
      owner TEXT NOT NULL,request_id TEXT NOT NULL,fingerprint TEXT NOT NULL,
      run_id TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(owner,request_id));
    """)
    # Additive migration: frozen papers/results are never rewritten.
    if "listening" not in {row[1] for row in db.execute("PRAGMA table_info(exam_runs)")}:
        db.execute("ALTER TABLE exam_runs ADD COLUMN listening TEXT NOT NULL DEFAULT '{}'")
    if "handwriting" not in {row[1] for row in db.execute("PRAGMA table_info(exam_runs)")}:
        db.execute("ALTER TABLE exam_runs ADD COLUMN handwriting TEXT NOT NULL DEFAULT '{}'")

def _scrub_run(db, row, now):
    """Keep only financial/tombstone metadata; callers delete recorded files."""
    jobs = db.execute("SELECT * FROM exam_jobs WHERE run_id=?", (row["id"],)).fetchall()
    db.execute("""UPDATE exam_runs SET status='deleted',paper='{}',answers='{}',essays='{}',
        speaking='{}',listening='{}',handwriting='{}',objective=NULL,result=NULL,generation=generation+1,
        revision=revision+1,updated=? WHERE id=?""", (now, row["id"]))
    db.execute("""UPDATE exam_jobs SET status='deleted',payload=NULL,result=NULL,error_code=NULL,
        actual=CASE WHEN status='queued' THEN 0 ELSE actual END,updated=? WHERE run_id=?""",
        (now, row["id"]))
    return jobs

def erase_owner(db, uid, now):
    """Optional hook for existing global AI privacy erase, within its transaction."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='exam_runs' AND type='table'").fetchone():
        return []
    rows = []
    for run in db.execute("SELECT * FROM exam_runs WHERE owner=? AND status!='deleted'", (uid,)).fetchall():
        rows.extend(_scrub_run(db, run, now))
    return rows

def delete_audio(row, spool):
    """Delete private queued media, including photographs, without following paths."""
    payload = json.loads(row["payload"] or "{}")
    for key, suffix in (("audioPath", ".audio"), ("photoPath", ".photo")):
        raw = payload.get(key)
        if raw:
            path = Path(raw)
            try:
                if path.name.endswith(suffix) and path.parent.resolve() == Path(spool).resolve():
                    path.unlink(missing_ok=True)
            except OSError:
                pass

class Service:
    def __init__(self, connect, app, data_directory, config=None, provider=None,
                 clock=time.time, start_workers=False):
        self.connect, self.app, self.clock = connect, app, clock
        self.config = config or Config.environment()
        self.provider = provider or OpenAIProvider(self.config.key, self.config.text_model,
                                                   self.config.audio_model, self.config.timeout)
        self.spool = Path(data_directory) / "exam-spool"
        self.stop = threading.Event()
        self.worker_id = secrets.token_hex(16)
        self.threads = []
        with self.db() as db:
            schema(db)
        if start_workers:
            maintenance = threading.Thread(target=self._maintenance, daemon=True)
            maintenance.start()
            self.threads.append(maintenance)
        if start_workers and self.config.stage != "disabled" and self.config.key:
            for _ in range(max(1, min(2, self.config.concurrency))):
                worker = threading.Thread(target=self._loop, daemon=True)
                worker.start()
                self.threads.append(worker)

    @contextmanager
    def db(self, write=False):
        db = self.connect()
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _permitted(self, uid, db=None):
        if db is not None:
            return ai_access.permits(db,self.config,uid,"exam")
        with self.db() as db:
            return ai_access.permits(db,self.config,uid,"exam")

    def _permission(self, uid, audio=False, db=None, photo=False):
        if not self._permitted(uid,db):
            raise ExamError("exam_unavailable", 503)
        if audio and not self.config.speech_validated:
            raise ExamError("exam_speech_unavailable", 503)
        if audio and not ai_audio.available():
            raise ExamError("audio_decoder_unavailable", 503)
        if photo and not exam_photo.available():
            raise ExamError("photo_decoder_unavailable", 503)

    def capabilities(self, uid):
        enabled = self._permitted(uid)
        reason = None if enabled else "exam_unavailable"
        media = exam_media.status()
        media_ready = media["audio"] == media["expectedAudio"] and media["expectedAudio"] >= 60 and media["images"] == media["expectedImages"] == 4
        return {"mediaReady": media_ready, "media": media, "enabled": enabled, "accessRequests": bool(self.config.approvers), "audio": enabled and self.config.speech_validated and ai_audio.available(), "reason": reason,
                "photo": enabled and exam_photo.available(), "maxPhotoBytes": exam_photo.MAX_BYTES,
                "maxPhotoSide": exam_photo.OUTPUT_SIDE, "maxPhotos": MAX_PHOTOS,
                "maxAudioSeconds": 90, "recommendedMaxEssayWords": 250, "minEssayWords": 100,
                "maxEssayChars": MAX_ESSAY_CHARS, "speakingTurns": 7, "conversationTurns": 6,
                "maxListeningPlays": MAX_LISTENING_PLAYS, "minQuestions": 2, "minRecallFacts": 3,
                "pronunciationAssessed": False, "retentionDays": 30, "passThreshold": 60,
                "blocks": ["understanding", "writing", "speaking"],
                "understandingWeights": {"listening": 60, "reading": 40},
                "skills": ["listening", "reading", "writing", "speaking"]}

    def catalog(self, uid):
        self.collect()
        with self.db() as db:
            runs = db.execute("""SELECT id,paper_id,status,updated FROM exam_runs
                WHERE owner=? AND status!='deleted' ORDER BY updated DESC LIMIT 40""", (uid,)).fetchall()
        return {"papers": [{"id": p["id"], "title": p["title"], "chapters": p["chapters"],
                             "version": p["version"], "mediaReady": exam_media.paper_ready(p)} for p in exam_content.papers()],
                "runs": [{"id": r["id"], "paperId": r["paper_id"], "status": r["status"],
                          "updatedAt": stamp(r["updated"])} for r in runs],
                "capabilities": self.capabilities(uid)}

    def _find(self, db, uid, run_id, deleted=False):
        row = db.execute("SELECT * FROM exam_runs WHERE id=? AND owner=?", (identifier(run_id), uid)).fetchone()
        if not row:
            raise ExamError("exam_not_found", 404)
        if row["status"] == "deleted" and not deleted:
            raise ExamError("exam_deleted", 410)
        return row

    def _snapshot(self, db, row):
        deleted = row["status"] == "deleted"
        paper = json.loads(row["paper"]) if not deleted else None
        speaking = json.loads(row["speaking"]) if not deleted else {}
        history = speaking.get("history", [])
        total = paper["speaking"]["turns"] if paper else 0
        conversation = paper["speaking"].get("conversationTurns", total) if paper else 0
        phase = "complete" if len(history) >= total else ("recall" if len(history) >= conversation else "conversation")
        counts = json.loads(row["listening"]) if not deleted else {}
        listening = {task["id"]: {"used": counts.get(task["id"], {}).get("used", 0),
                     "limit": MAX_LISTENING_PLAYS,
                     "remaining": max(0, MAX_LISTENING_PLAYS - counts.get(task["id"], {}).get("used", 0)),
                     "lastPermitId": counts.get(task["id"], {}).get("lastPermitId")}
                     for task in (paper["listening"] if paper else [])}
        jobs = db.execute("""SELECT * FROM exam_jobs WHERE run_id=? AND status!='deleted'
            ORDER BY created DESC,rowid DESC LIMIT 40""", (row["id"],)).fetchall() if not deleted else []
        return {"id": row["id"], "paperId": row["paper_id"],
                "paper": exam_media.versioned_paper(exam_content.public_paper(
                    paper, reveal=row["status"] == "completed")) if paper else None,
                "status": row["status"], "revision": row["revision"],
                "answers": json.loads(row["answers"]), "essays": json.loads(row["essays"]), "lang": row["lang"],
                "listening": listening, "handwriting": json.loads(row["handwriting"]) if not deleted else {},
                "speaking": {"turn": len(history), "totalTurns": total, "conversationTurns": conversation,
                             "phase": phase, "prompt": speaking.get("prompt", ""),
                             "history": [{"prompt": x["prompt"], "reply": x.get("reply", ""),
                                          "submitted": True, "phase": x.get("phase", "conversation")} for x in history],
                             "pendingJobId": speaking.get("pending"),
                             "busy": bool(speaking.get("pending")),
                             "needsContinuation": bool(speaking.get("preview")),
                             "continuationError": speaking.get("continuationError")},
                "jobs": [{"id": j["id"], "kind": j["kind"], "status": j["status"], "error": j["error_code"],
                          "retryable": j["status"] in RETRYABLE and j["kind"] not in ("asr", "ocr"),
                          **({"taskId": json.loads(j["payload"] or "{}").get("taskId")} if j["kind"] == "ocr" else {}),
                          "createdAt": stamp(j["created"])} for j in reversed(jobs)],
                "result": self._public_result(json.loads(row["result"])) if row["result"] and not deleted else None,
                "updatedAt": stamp(row["updated"]), "capabilities": self.capabilities(row["owner"])}

    @staticmethod
    def _public_result(result):
        # Assessment evidence stays server-side; do not return recognized speech even
        # through historical result shapes. Writing/objective feedback is unaffected.
        def clean(value):
            if isinstance(value, dict):
                return {key: clean(item) for key, item in value.items()
                        if key not in {"transcript", "originalTranscript", "evidence", "quote"}}
            if isinstance(value, list):
                return [clean(item) for item in value]
            return value
        if isinstance(result.get("speaking"), dict):
            result = {**result, "speaking": clean(result["speaking"])}
        return result

    def get(self, uid, run_id):
        self.collect()
        with self.db() as db:
            return self._snapshot(db, self._find(db, uid, run_id))

    def _replay(self, db, uid, request_id, body):
        request_id = identifier(request_id)
        prior = db.execute("SELECT * FROM exam_operations WHERE owner=? AND request_id=?",
                           (uid, request_id)).fetchone()
        if not prior:
            return None
        if prior["fingerprint"] != fingerprint(body):
            raise ExamError("request_id_reused", 409)
        return self._find(db, uid, prior["run_id"], deleted=True)

    def _receipt(self, db, uid, request_id, body, run_id):
        db.execute("INSERT INTO exam_operations VALUES(?,?,?,?,?)",
                   (uid, identifier(request_id), fingerprint(body), run_id, self.clock()))

    def _revision(self, row, revision, status="active"):
        if type(revision) is not int or revision != row["revision"]:
            raise ExamError("stale_exam_revision", 409)
        if row["status"] != status:
            raise ExamError("exam_frozen" if row["status"] in ("grading", "completed") else "exam_deleted", 409)

    def _owner_generation(self, db, uid):
        db.execute("INSERT OR IGNORE INTO ai_owner_generation(owner) VALUES(?)", (uid,))
        return db.execute("SELECT generation FROM ai_owner_generation WHERE owner=?", (uid,)).fetchone()[0]

    def _enqueue(self, db, row, kind, payload, reserve, replaces=None):
        self._permission(row["owner"],db=db)
        check_shared_budget(db, row["owner"], reserve, self.config, self.clock(), owner_queue_limit=3)
        jid, now = str(uuid.uuid4()), self.clock()
        db.execute("""INSERT INTO exam_jobs
            (id,owner,run_id,kind,status,payload,generation,owner_generation,reserved,created,updated,replaces_id)
            VALUES(?,?,?,?,'queued',?,?,?,?,?,?,?)""",
            (jid, row["owner"], row["id"], kind, dump(payload), row["generation"],
             self._owner_generation(db, row["owner"]), reserve, now, now, replaces))
        return jid

    def mutate(self, uid, body):
        if not isinstance(body, dict):
            raise ExamError("invalid_exam_request")
        action = body.get("action")
        allowed = {
            "start": {"action", "paperId", "requestId", "lang"},
            "save": {"action", "runId", "revision", "answers", "essays", "requestId"},
            "accept_photo": {"action", "runId", "revision", "taskId", "jobId", "text", "append", "requestId"},
            "discard_photo": {"action", "runId", "revision", "taskId", "requestId"},
            "continue_turn": {"action", "runId", "revision", "requestId"},
            "listen_start": {"action", "runId", "revision", "taskId", "requestId"},
            "retry": {"action", "runId", "revision", "jobId", "requestId"},
            "submit": {"action", "runId", "revision", "requestId"},
            "erase_run": {"action", "runId", "revision", "requestId"},
        }
        if action not in allowed or set(body) - allowed[action]:
            raise ExamError("invalid_exam_request")
        request_id = identifier(body.get("requestId"))
        files_to_delete = []
        with self.db(True) as db:
            prior = self._replay(db, uid, request_id, body)
            if prior:
                return self._snapshot(db, prior)
            if action == "start":
                self._permission(uid,db=db)
                lang = body.get("lang", "ru")
                if lang not in exam_ai.LOCALES:
                    raise ExamError("invalid_language")
                try:
                    paper = exam_content.get_paper(body.get("paperId"))
                except KeyError:
                    raise ExamError("paper_not_found", 404) from None
                if not exam_media.paper_ready(paper):
                    raise ExamError("exam_media_unavailable", 503)
                starts = db.execute("SELECT COUNT(*) FROM exam_runs WHERE owner=? AND created>?",
                                    (uid, self.clock() - 86400)).fetchone()[0]
                if starts >= 10:
                    raise ExamError("exam_start_limit", 429)
                run_id, now = str(uuid.uuid4()), self.clock()
                speaking = {"history": [], "prompt": paper["speaking"]["opening"], "preview": None, "pending": None, "goalIndex": 0, "continuationError": None}
                db.execute("""INSERT INTO exam_runs
                    (id,owner,paper_id,paper,lang,status,speaking,created,updated) VALUES(?,?,?,?,?,'active',?,?,?)""",
                    (run_id, uid, paper["id"], dump(paper), lang, dump(speaking), now, now))
                row = self._find(db, uid, run_id)
            else:
                row = self._find(db, uid, body.get("runId"))
                run_id = row["id"]
                if type(body.get("revision")) is not int or body["revision"] != row["revision"]:
                    raise ExamError("stale_exam_revision", 409)
                if action == "erase_run":
                    files_to_delete = _scrub_run(db, row, self.clock())
                elif action == "save":
                    self._revision(row, body["revision"])
                    answers, essays = self._validate_draft(json.loads(row["paper"]), body.get("answers"), body.get("essays"))
                    handwriting = json.loads(row["handwriting"])
                    old_essays = json.loads(row["essays"])
                    for task_id, entry in handwriting.items():
                        if entry.get("sources") and essays.get(task_id, "") != old_essays.get(task_id, ""):
                            entry["textEdited"] = True
                    db.execute("""UPDATE exam_runs SET answers=?,essays=?,handwriting=?,revision=revision+1,updated=? WHERE id=?""",
                               (dump(answers), dump(essays), dump(handwriting), self.clock(), run_id))
                elif action == "accept_photo":
                    self._accept_photo(db, row, body)
                elif action == "discard_photo":
                    files_to_delete = self._discard_photo(db, row, body)
                elif action == "continue_turn":
                    self._continue(db, row, body)
                elif action == "listen_start":
                    self._listen_start(db, row, body)
                elif action == "retry":
                    self._retry(db, row, body)
                elif action == "submit":
                    self._submit(db, row, body)
            self._receipt(db, uid, request_id, body, run_id)
            result = self._snapshot(db, self._find(db, uid, run_id, deleted=True))
        for job in files_to_delete:
            delete_audio(job, self.spool)
        return result

    def _validate_draft(self, paper, answers, essays):
        writing_ids = {task["id"] for task in paper["writing"]}
        if (not isinstance(answers, dict) or not isinstance(essays, dict)
                or set(essays) - writing_ids
                or any(not isinstance(value, str) or len(value) > MAX_ESSAY_CHARS for value in essays.values())):
            raise ExamError("invalid_exam_draft")
        essays = {key: essays.get(key, "") for key in writing_ids}
        options = {}
        for section in ("listening", "reading"):
            for task in paper[section]:
                choices = task.get("speakers", task.get("people", task.get("items", task.get("options", []))))
                allowed = {choice["id"] for choice in choices}
                for item in task.get("facts", task.get("questions", task.get("gaps", []))):
                    options[item["id"]] = allowed
        clean = {}
        for key, value in answers.items():
            if key not in options or not isinstance(value, str) or (value and value not in options[key]):
                raise ExamError("invalid_exam_answer")
            if value:
                clean[key] = value
        return clean, essays

    def _listen_start(self, db, row, body):
        self._revision(row, body["revision"])
        paper = json.loads(row["paper"])
        task_id = body.get("taskId")
        if task_id not in {task["id"] for task in paper["listening"]}:
            raise ExamError("invalid_listening_task")
        counts = json.loads(row["listening"])
        current = counts.get(task_id, {})
        used = current.get("used", 0)
        if used >= MAX_LISTENING_PLAYS:
            raise ExamError("listening_limit", 409)
        counts[task_id] = {"used": used + 1, "lastPermitId": body["requestId"]}
        db.execute("UPDATE exam_runs SET listening=?,revision=revision+1,updated=? WHERE id=?",
                   (dump(counts), self.clock(), row["id"]))

    @staticmethod
    def _speaking_context(paper):
        speaking = paper["speaking"]
        if speaking.get("format") != "reciprocal_v2":
            return {}
        return {key: speaking[key] for key in ("format", "persona", "opening", "openingFactIds",
                "conversationTurns", "minQuestions", "minRecallFacts")}

    def _continue(self, db, row, body):
        """Advance an existing private ASR result; no client-supplied transcript."""
        self._revision(row, body["revision"])
        self._permission(row["owner"],db=db)
        state, paper = json.loads(row["speaking"]), json.loads(row["paper"])
        preview = state.get("preview")
        total = paper["speaking"]["turns"]
        if state.get("pending") or not preview or len(state["history"]) >= total:
            raise ExamError("stale_speaking_preview", 409)
        source = db.execute("SELECT * FROM exam_jobs WHERE id=? AND owner=? AND run_id=?",
                            (preview["jobId"], row["owner"], row["id"])).fetchone()
        if not source or source["kind"] != "asr" or source["status"] != "succeeded":
            raise ExamError("stale_speaking_preview", 409)
        original = json.loads(source["result"])["transcript"]
        try:
            transcript = exam_ai.validate_transcript({"transcript": original, "origin": "asr", "edited": False})
        except ValueError:
            raise ExamError("invalid_transcript") from None
        turn = len(state["history"])
        context = self._speaking_context(paper)
        conversation = context.get("conversationTurns", total)
        if context and turn == conversation:
            state["history"].append({"prompt": state["prompt"], "transcript": transcript,
                "reply": "", "origin": "asr", "edited": False, "originalTranscript": original,
                "asrJobId": source["id"], "goalId": paper["speaking"]["goals"][turn]["id"],
                "phase": "recall", "disclosedFactIds": []})
            state["prompt"], state["pending"] = "", None
        else:
            goal_index = min(state.get("goalIndex", turn), conversation - 1)
            payload = {"lang": row["lang"], "role": paper["speaking"]["role"],
                       "history": state["history"], "prompt": state["prompt"],
                       "goal": paper["speaking"]["goals"][goal_index],
                       "transcript": transcript, "originalTranscript": original, "edited": False,
                       "turn": turn, "goalIndex": goal_index, "asrJobId": source["id"], **context}
            if context:
                payload.update(nextGoal=paper["speaking"]["goals"][min(goal_index + 1, conversation - 1)],
                               lastConversationTurn=turn == conversation - 1,
                               dialoguePolicy=exam_ai.DIALOGUE_COVERAGE_POLICY)
            state["pending"] = self._enqueue(db, row, "dialogue", payload, exam_ai.reservation("dialogue", payload))
        state["preview"], state["continuationError"] = None, None
        db.execute("UPDATE exam_runs SET speaking=?,revision=revision+1,updated=? WHERE id=?",
                   (dump(state), self.clock(), row["id"]))

    def _submit(self, db, row, body):
        self._revision(row, body["revision"])
        self._permission(row["owner"],db=db)
        state, paper = json.loads(row["speaking"]), json.loads(row["paper"])
        if any(item.get("pendingJobId") or item.get("preview") for item in json.loads(row["handwriting"]).values()):
            raise ExamError("photo_review_required", 409)
        if len(state["history"]) != paper["speaking"]["turns"] or state.get("pending") or state.get("preview"):
            raise ExamError("speaking_incomplete", 409)
        essays = json.loads(row["essays"])
        if any(not essays.get(task["id"], "").strip() for task in paper["writing"]):
            raise ExamError("essay_required")
        for task in paper["writing"]:
            writing = {"lang": row["lang"], "task": task, "essay": essays[task["id"]]}
            self._enqueue(db, row, "writing", writing, exam_ai.reservation("writing", writing))
        speaking = {"lang": row["lang"], "role": paper["speaking"]["role"],
                    "goals": paper["speaking"]["goals"], "history": state["history"], **self._speaking_context(paper)}
        self._enqueue(db, row, "speaking", speaking, exam_ai.reservation("speaking", speaking))
        objective = exam_content.objective_score(paper, json.loads(row["answers"]))
        db.execute("""UPDATE exam_runs SET status='grading',objective=?,revision=revision+1,updated=?
            WHERE id=?""", (dump(objective), self.clock(), row["id"]))

    def _retry(self, db, row, body):
        self._permission(row["owner"],db=db)
        source = db.execute("SELECT * FROM exam_jobs WHERE id=? AND run_id=? AND owner=?",
                            (body.get("jobId"), row["id"], row["owner"])).fetchone()
        if not source or source["status"] not in RETRYABLE or source["kind"] in ("asr", "ocr") or not source["payload"]:
            raise ExamError("job_not_retryable", 409)
        state = json.loads(row["speaking"])
        if (source["kind"] == "dialogue" and (row["status"] != "active" or state.get("pending"))
                or source["kind"] != "dialogue" and row["status"] != "grading"):
            raise ExamError("job_not_retryable", 409)
        payload = json.loads(source["payload"])
        if source["kind"] == "dialogue" and len(state["history"]) != payload["turn"]:
            raise ExamError("job_not_retryable", 409)
        db.execute("UPDATE exam_jobs SET status='superseded' WHERE id=?", (source["id"],))
        jid = self._enqueue(db, row, source["kind"], payload,
                            exam_ai.reservation(source["kind"], payload), replaces=source["id"])
        if source["kind"] == "dialogue":
            state["pending"] = jid
        db.execute("UPDATE exam_runs SET speaking=?,revision=revision+1,updated=? WHERE id=?",
                   (dump(state), self.clock(), row["id"]))

    def _photo_task(self, row, task_id):
        if not isinstance(task_id, str) or task_id not in {t["id"] for t in json.loads(row["paper"])["writing"]}:
            raise ExamError("invalid_writing_task")

    def _photo_ready(self, db, row, revision, task_id):
        self._revision(row, revision)
        self._photo_task(row, task_id)
        handwriting = json.loads(row["handwriting"])
        entry = handwriting.setdefault(task_id, {"pendingJobId": None, "preview": None, "sources": []})
        if entry.get("pendingJobId") or entry.get("preview"):
            raise ExamError("photo_busy", 409)
        count = db.execute("SELECT COUNT(*) FROM exam_jobs WHERE run_id=? AND kind='ocr'", (row["id"],)).fetchone()[0]
        if count >= MAX_PHOTOS:
            raise ExamError("photo_limit", 429)
        return handwriting, entry

    def photo_preflight(self, uid, run_id, revision, request_id, task_id):
        """Reject foreign/frozen/busy attempts before buffering a camera upload."""
        self._permission(uid, photo=True)
        identifier(request_id)
        with self.db() as db:
            row = self._find(db, uid, run_id)
            self._photo_task(row, task_id)
            # A lost response must be replayable with its original revision.
            prior = db.execute("SELECT run_id FROM exam_operations WHERE owner=? AND request_id=?",
                               (uid, request_id)).fetchone()
            if prior:
                if prior["run_id"] != row["id"]:
                    raise ExamError("request_id_reused", 409)
                return
            self._photo_ready(db, row, revision, task_id)

    def upload_photo(self, uid, run_id, revision, request_id, task_id, photo, mime):
        self._permission(uid, photo=True)
        identifier(request_id)
        if type(revision) is not int or not isinstance(photo, bytes) or not isinstance(mime, str):
            raise ExamError("invalid_exam_request")
        mime = mime.split(";", 1)[0].strip().lower()
        if not 2 <= len(photo) <= exam_photo.MAX_BYTES:
            raise ExamError("photo_size", 413)
        if mime not in exam_photo.MIMES:
            raise ExamError("photo_type", 415)
        body = {"action": "photo", "runId": run_id, "revision": revision, "taskId": task_id,
                "photoHash": hashlib.sha256(photo).hexdigest(), "mime": mime}
        with self.db(True) as db:
            prior = self._replay(db, uid, request_id, body)
            if prior:
                return self._snapshot(db, prior)
            row = self._find(db, uid, run_id)
            self._photo_ready(db, row, revision, task_id)
        try:
            normalized, info = exam_photo.normalize(photo, mime)
        except ValueError as error:
            raise ExamError(str(error), 413 if str(error) in ("photo_size", "photo_dimensions") else 400) from None
        self.spool.mkdir(mode=0o700, parents=True, exist_ok=True)
        filename = self.spool / (secrets.token_hex(24) + ".photo")
        kept = False
        try:
            fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as output:
                output.write(normalized)
            with self.db(True) as db:
                prior = self._replay(db, uid, request_id, body)
                if prior:
                    return self._snapshot(db, prior)
                row = self._find(db, uid, run_id)
                handwriting, entry = self._photo_ready(db, row, revision, task_id)
                payload = {"photoPath": str(filename), "photoMime": info["mime"], "taskId": task_id,
                           "photoHash": body["photoHash"]}
                entry["pendingJobId"] = self._enqueue(db, row, "ocr", payload, exam_photo.reservation())
                entry["preview"] = None
                # A deliberate new picture replaces obsolete UI errors, not their cost.
                for old in db.execute("""SELECT id,payload FROM exam_jobs WHERE run_id=?
                    AND kind='ocr' AND status IN ('failed','unknown')""", (row["id"],)).fetchall():
                    if json.loads(old["payload"] or "{}").get("taskId") == task_id:
                        db.execute("UPDATE exam_jobs SET status='superseded' WHERE id=?", (old["id"],))
                db.execute("UPDATE exam_runs SET handwriting=?,revision=revision+1,updated=? WHERE id=?",
                           (dump(handwriting), self.clock(), row["id"]))
                self._receipt(db, uid, request_id, body, row["id"])
                result = self._snapshot(db, self._find(db, uid, run_id))
            kept = True
            return result
        finally:
            if not kept:
                filename.unlink(missing_ok=True)

    def _accept_photo(self, db, row, body):
        self._revision(row, body["revision"])
        self._photo_task(row, body.get("taskId"))
        text = body.get("text")
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_ESSAY_CHARS or type(body.get("append")) is not bool:
            raise ExamError("invalid_exam_draft")
        handwriting = json.loads(row["handwriting"])
        entry = handwriting.get(body["taskId"], {})
        preview = entry.get("preview")
        if entry.get("pendingJobId") or not preview or preview.get("jobId") != body.get("jobId"):
            raise ExamError("stale_photo_preview", 409)
        source = db.execute("SELECT * FROM exam_jobs WHERE id=? AND run_id=? AND owner=? AND kind='ocr' AND status='succeeded'",
                            (body.get("jobId"), row["id"], row["owner"])).fetchone()
        if not source or not source["result"]:
            raise ExamError("stale_photo_preview", 409)
        original = json.loads(source["result"])["transcript"]
        essays = json.loads(row["essays"])
        previous = essays.get(body["taskId"], "").strip()
        final = (previous + "\n\n" + text.strip()) if body["append"] and previous else text.strip()
        if len(final) > MAX_ESSAY_CHARS:
            raise ExamError("essay_too_long")
        essays[body["taskId"]] = final
        provenance = {"jobId": source["id"], "edited": text.strip() != original}
        entry["sources"] = ([*entry.get("sources", []), provenance] if body["append"] else [provenance])
        entry["preview"] = None
        entry["textEdited"] = bool(entry.get("textEdited")) if body["append"] else False
        db.execute("UPDATE exam_runs SET essays=?,handwriting=?,revision=revision+1,updated=? WHERE id=?",
                   (dump(essays), dump(handwriting), self.clock(), row["id"]))

    def _discard_photo(self, db, row, body):
        self._revision(row, body["revision"])
        self._photo_task(row, body.get("taskId"))
        handwriting = json.loads(row["handwriting"])
        entry = handwriting.get(body["taskId"], {})
        job_ids = [value for value in (entry.get("pendingJobId"), (entry.get("preview") or {}).get("jobId")) if value]
        old_files = []
        for job_id in job_ids:
            job = db.execute("SELECT * FROM exam_jobs WHERE id=? AND run_id=? AND owner=? AND kind='ocr'",
                             (job_id, row["id"], row["owner"])).fetchone()
            if job:
                old_files.append(job)
                db.execute("""UPDATE exam_jobs SET status='cancelled',result=NULL,
                    actual=CASE WHEN status='queued' THEN 0 ELSE actual END,updated=? WHERE id=?""",
                    (self.clock(), job_id))
        entry["pendingJobId"], entry["preview"] = None, None
        handwriting[body["taskId"]] = entry
        db.execute("UPDATE exam_runs SET handwriting=?,revision=revision+1,updated=? WHERE id=?",
                   (dump(handwriting), self.clock(), row["id"]))
        return old_files

    def upload(self, uid, run_id, revision, request_id, audio, mime):
        self._permission(uid, audio=True)
        identifier(request_id)
        if type(revision) is not int or not isinstance(audio, bytes):
            raise ExamError("invalid_exam_request")
        mime = mime.split(";", 1)[0].lower()
        body = {"action": "audio", "runId": run_id, "revision": revision,
                "audioHash": hashlib.sha256(audio).hexdigest(), "mime": mime}
        with self.db(True) as db:
            prior = self._replay(db, uid, request_id, body)
            if prior:
                return self._snapshot(db, prior)
            row = self._find(db, uid, run_id)
            self._audio_ready(db, row, revision)
        self.spool.mkdir(mode=0o700, parents=True, exist_ok=True)
        filename = self.spool / (secrets.token_hex(24) + ".audio")
        kept = False
        try:
            fd = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as output:
                output.write(audio)
            try:
                info = ai_audio.validate_file(filename, mime, 90)
            except ValueError as error:
                raise ExamError(str(error)) from None
            with self.db(True) as db:
                prior = self._replay(db, uid, request_id, body)
                if prior:
                    return self._snapshot(db, prior)
                row = self._find(db, uid, run_id)
                state = self._audio_ready(db, row, revision)
                payload = {"audioPath": str(filename), "audioMime": info["mime"],
                           "audioExtension": info["extension"], "audioSeconds": info["seconds"],
                           "turn": len(state["history"]), "audioHash": body["audioHash"]}
                previous = state.get("preview")
                if previous:
                    db.execute("UPDATE exam_jobs SET status='superseded' WHERE id=? AND status='succeeded'",
                               (previous["jobId"],))
                state["pending"] = self._enqueue(db, row, "asr", payload, reserve_audio_cost(info["seconds"]))
                # A deliberate re-recording replaces obsolete errors for this turn.
                # Keep their actual/reserved accounting; only the UI state changes.
                for old in db.execute("""SELECT id,payload FROM exam_jobs WHERE run_id=?
                    AND kind IN ('asr','dialogue') AND status IN ('failed','unknown')""",
                    (row["id"],)).fetchall():
                    if json.loads(old["payload"] or "{}").get("turn") == len(state["history"]):
                        db.execute("UPDATE exam_jobs SET status='superseded' WHERE id=?", (old["id"],))
                state["preview"], state["continuationError"] = None, None
                db.execute("UPDATE exam_runs SET speaking=?,revision=revision+1,updated=? WHERE id=?",
                           (dump(state), self.clock(), row["id"]))
                self._receipt(db, uid, request_id, body, row["id"])
                result = self._snapshot(db, self._find(db, uid, run_id))
            kept = True
            return result
        finally:
            if not kept:
                filename.unlink(missing_ok=True)

    def _audio_ready(self, db, row, revision):
        self._revision(row, revision)
        state = json.loads(row["speaking"])
        if len(state["history"]) >= json.loads(row["paper"])["speaking"]["turns"] or state.get("pending"):
            raise ExamError("speaking_busy", 409)
        count = db.execute("SELECT COUNT(*) FROM exam_jobs WHERE run_id=? AND kind='asr'", (row["id"],)).fetchone()[0]
        if count >= MAX_RECORDINGS:
            raise ExamError("recording_limit", 429)
        return state

    def _live_row(self, db, job):
        current = db.execute("SELECT * FROM exam_jobs WHERE id=?", (job["id"],)).fetchone()
        run = db.execute("SELECT * FROM exam_runs WHERE id=?", (job["run_id"],)).fetchone()
        generation = db.execute("SELECT generation FROM ai_owner_generation WHERE owner=?", (job["owner"],)).fetchone()
        live = bool(current and run and generation and current["status"] == "running"
                    and current["worker_id"] == self.worker_id and current["lease_until"] is not None
                    and current["lease_until"] > self.clock() and run["status"] not in ("deleted", "completed")
                    and run["generation"] == current["generation"] == job["generation"]
                    and generation[0] == current["owner_generation"] == job["owner_generation"]
                    and self._permitted(job["owner"],db))
        if live and job["kind"] in ("asr", "dialogue"):
            state = json.loads(run["speaking"])
            live = state.get("pending") == job["id"] and len(state["history"]) == json.loads(job["payload"])["turn"]
        if live and job["kind"] == "ocr":
            task_id = json.loads(job["payload"])["taskId"]
            entry = json.loads(run["handwriting"]).get(task_id, {})
            live = run["status"] == "active" and entry.get("pendingJobId") == job["id"]
        return (current, run) if live else (None, run)

    def _live(self, job):
        with self.db() as db:
            return bool(self._live_row(db, job)[0])

    def _claim(self):
        self.collect()
        with self.db(True) as db:
            if shared_ledger_totals(db, "", self.clock())["running"] >= self.config.concurrency:
                return None
            row = db.execute("SELECT * FROM exam_jobs WHERE status='queued' ORDER BY created,rowid LIMIT 1").fetchone()
            if not row:
                return None
            if not self._permitted(row["owner"],db):
                db.execute("UPDATE exam_jobs SET status='cancelled',actual=0,error_code='exam_unavailable',updated=? WHERE id=?",
                           (self.clock(), row["id"]))
                self._clear_pending(db, row)
                delete_audio(row, self.spool)
                return None
            db.execute("""UPDATE exam_jobs SET status='running',worker_id=?,lease_until=?,updated=? WHERE id=?""",
                       (self.worker_id, self.clock() + max(LEASE_SECONDS, self.config.timeout + 30), self.clock(), row["id"]))
            return dict(db.execute("SELECT * FROM exam_jobs WHERE id=?", (row["id"],)).fetchone())

    def _clear_pending(self, db, job):
        row = db.execute("SELECT * FROM exam_runs WHERE id=?", (job["run_id"],)).fetchone()
        if row and row["status"] == "active":
            if job["kind"] == "ocr":
                handwriting = json.loads(row["handwriting"])
                task_id = json.loads(job["payload"] or "{}").get("taskId")
                entry = handwriting.get(task_id, {})
                if entry.get("pendingJobId") == job["id"]:
                    entry["pendingJobId"] = None
                    db.execute("UPDATE exam_runs SET handwriting=?,revision=revision+1,updated=? WHERE id=?",
                               (dump(handwriting), self.clock(), row["id"]))
                return
            state = json.loads(row["speaking"])
            if state.get("pending") == job["id"]:
                state["pending"] = None
                db.execute("UPDATE exam_runs SET speaking=?,revision=revision+1,updated=? WHERE id=?",
                           (dump(state), self.clock(), row["id"]))

    def process_one(self):
        job = self._claim()
        if not job:
            return False
        payload = json.loads(job["payload"])
        result, usage, actual, attempted = None, None, None, False
        status, error = "succeeded", None
        try:
            if not self._live(job):
                raise ExamError("cancelled", 409)
            if job["kind"] == "asr":
                audio = Path(payload["audioPath"]).read_bytes()
                if not self._live(job):
                    raise ExamError("cancelled", 409)
                attempted = True
                value, usage = self.provider.transcribe(audio, payload["audioMime"], payload["audioExtension"])
                actual = audio_usage_cost(usage)
                result = {"transcript": exam_ai.validate_transcript(value), "origin": "asr", "edited": False}
            elif job["kind"] == "ocr":
                photo = Path(payload["photoPath"]).read_bytes()
                if not self._live(job):
                    raise ExamError("cancelled", 409)
                instructions, definition, limit = exam_photo.request()
                attempted = True
                value, usage = self.provider.read_handwriting(photo, payload["photoMime"], instructions,
                                                              definition, max_output_tokens=limit)
                actual = text_cost(usage)
                result = exam_photo.validate(value)
            else:
                instructions, context, definition, limit = exam_ai.request(job["kind"], payload)
                attempted = True
                value, usage = self.provider.text(instructions, context, definition, max_output_tokens=limit)
                actual = text_cost(usage)
                result = exam_ai.validate(job["kind"], value, payload)
        except ProviderError as failure:
            usage = failure.usage
            actual = audio_usage_cost(usage) if job["kind"] == "asr" else text_cost(usage)
            if actual is None and failure.code in ("provider_auth", "provider_access", "provider_limit"):
                actual = 0
            error = failure.code
            status = "unknown" if failure.uncertain else "failed"
        except ExamError as failure:
            error, status = failure.code, "cancelled" if failure.code == "cancelled" else "failed"
        except ValueError as failure:
            error = ("photo_unreadable" if str(failure) == "photo_unreadable" else "invalid_photo_result") if job["kind"] == "ocr" else (
                "recognition_uncertain" if str(failure) == "recognition_uncertain" else "invalid_model_result")
            status = "failed"
        except Exception:
            error, status = "exam_processing_error", "unknown" if attempted else "failed"
        finally:
            delete_audio(job, self.spool)
        if not attempted:
            actual = 0
        with self.db(True) as db:
            current, run = self._live_row(db, job)
            if current:
                if status == "succeeded" and job["kind"] == "asr":
                    paper = json.loads(run["paper"])
                    transcript = result["transcript"]  # Already normalized and validated by ASR.
                    # Bound the full later dialogue/assessment without truncating speech.
                    # JSON escaping also counts: controls/quotes must not bypass the cap.
                    if (paper["speaking"].get("format") == "reciprocal_v2" and
                            max(len(transcript.encode("utf-8")),
                                len(json.dumps(transcript, ensure_ascii=False).encode("utf-8")) - 2)
                            > MAX_RECIPROCAL_TRANSCRIPT_BYTES):
                        status, error, result = "failed", "answer_too_long", None
                db.execute("""UPDATE exam_jobs SET status=?,result=?,error_code=?,actual=?,usage=?,
                    lease_until=NULL,updated=? WHERE id=?""",
                    (status, dump(result) if status == "succeeded" else None, error, actual,
                     dump(_usage_metadata(usage)), self.clock(), job["id"]))
                if status == "succeeded" and job["kind"] == "ocr":
                    handwriting = json.loads(run["handwriting"])
                    entry = handwriting[payload["taskId"]]
                    entry["pendingJobId"] = None
                    entry["preview"] = {"jobId": job["id"], "transcript": result["transcript"],
                                        "uncertain": result["uncertain"]}
                    db.execute("UPDATE exam_runs SET handwriting=?,revision=revision+1,updated=? WHERE id=?",
                               (dump(handwriting), self.clock(), run["id"]))
                elif status == "succeeded" and job["kind"] in ("asr", "dialogue"):
                    state, paper = json.loads(run["speaking"]), json.loads(run["paper"])
                    state["pending"] = None
                    if job["kind"] == "asr":
                        state["preview"] = {"jobId": job["id"]}
                        state["continuationError"] = None
                        db.execute("UPDATE exam_runs SET speaking=?,revision=revision+1,updated=? WHERE id=?",
                                   (dump(state), self.clock(), run["id"]))
                        current_run = db.execute("SELECT * FROM exam_runs WHERE id=?", (run["id"],)).fetchone()
                        try:
                            self._continue(db, current_run, {"revision": current_run["revision"]})
                        except ExamError as failure:
                            # Preserve recognized evidence if the next reservation is blocked.
                            # A retry resumes here and never pays for ASR again.
                            state["continuationError"] = failure.code
                            db.execute("UPDATE exam_runs SET speaking=?,revision=revision+1,updated=? WHERE id=?",
                                       (dump(state), self.clock(), run["id"]))
                    else:
                        state["history"].append({"prompt": payload["prompt"], "transcript": payload["transcript"],
                                                 "reply": result["reply"], "origin": "asr", "edited": False,
                                                 "originalTranscript": payload["originalTranscript"],
                                                 "asrJobId": payload["asrJobId"], "goalId": payload["goal"]["id"],
                                                 "phase": "conversation",
                                                 "disclosedFactIds": result.get("disclosedFactIds", []),
                                                 **({"introCovered": result["introCovered"]}
                                                    if "introCovered" in result else {})})
                        turn = len(state["history"])
                        if payload.get("format") == "reciprocal_v2":
                            conversation = paper["speaking"]["conversationTurns"]
                            state["goalIndex"] = min(payload["goalIndex"] + int(result["advanceGoal"]), conversation - 1)
                            state["prompt"] = (paper["speaking"]["goals"][conversation]["prompt"]
                                               if turn == conversation else result["nextPrompt"])
                        else:
                            state["goalIndex"] = turn
                            state["prompt"] = paper["speaking"]["goals"][turn]["prompt"] if turn < paper["speaking"]["turns"] else ""
                        state["preview"], state["continuationError"] = None, None
                        db.execute("UPDATE exam_runs SET speaking=?,revision=revision+1,updated=? WHERE id=?",
                                   (dump(state), self.clock(), run["id"]))
                else:
                    self._clear_pending(db, job)
                    if run["status"] == "grading":
                        self._finalize(db, run)
            else:
                # Accounting survives privacy deletion/cancellation/expired leases.
                db.execute("""UPDATE exam_jobs SET actual=?,usage=?,lease_until=NULL,
                    status=CASE WHEN status='running' THEN 'unknown' ELSE status END,
                    result=CASE WHEN status='running' THEN NULL ELSE result END,
                    error_code=CASE WHEN status='running' THEN 'worker_interrupted' ELSE error_code END
                    WHERE id=?""", (actual, dump(_usage_metadata(usage)), job["id"]))
                self._clear_pending(db, job)
        return True

    def _finalize(self, db, run):
        paper = json.loads(run["paper"])
        writing = {}
        spoken = None
        for job in db.execute("""SELECT kind,payload,result FROM exam_jobs
            WHERE run_id=? AND status='succeeded' AND kind IN ('writing','speaking')
            ORDER BY created,rowid""", (run["id"],)).fetchall():
            if not job["result"] or not job["payload"]:
                continue
            result, payload = json.loads(job["result"]), json.loads(job["payload"])
            if job["kind"] == "writing":
                writing[payload["task"]["id"]] = result
            else:
                spoken = result
        ids = [task["id"] for task in paper["writing"]]
        if spoken is None or any(key not in writing for key in ids):
            return
        objective = json.loads(run["objective"])
        # Rebuild exact ratios from item counts; rounded displays never grant a pass.
        exact = {}
        for section in ("listening", "reading"):
            tasks = [task for task in objective["tasks"] if task["section"] == section]
            exact[section] = sum((Fraction(task["correct"] * 100, task["total"]) for task in tasks), Fraction()) / len(tasks)
        writing_score = sum((Fraction(writing[key]["score"]) for key in ids), Fraction()) / len(ids)
        writing_caps = sorted({cap for key in ids for cap in writing[key]["caps"]})
        # Each required composition must address its task and reach 100 words.
        if writing_caps:
            writing_score = min(writing_score, Fraction(59))
        block_scores = {"understanding": (3 * exact["listening"] + 2 * exact["reading"]) / 5,
                        "writing": writing_score, "speaking": Fraction(spoken["score"])}
        results = {"writing": {"score": float(writing_score), "caps": writing_caps,
                              "essays": [{"id": key, **writing[key]} for key in ids]},
                   "speaking": spoken}
        skills = {**{key: float(value) for key, value in exact.items()},
                  "writing": float(writing_score), "speaking": spoken["score"]}
        history = json.loads(run["speaking"])["history"]
        result = {"blocks": {key: float(value) for key, value in block_scores.items()},
                  "skills": skills, "average": float(sum(block_scores.values(), Fraction()) / 3),
                  "passed": all(value >= 60 for value in block_scores.values()),
                  "blockPassed": {key: value >= 60 for key, value in block_scores.items()},
                  "passThreshold": 60, "understandingWeights": {"listening": 60, "reading": 40},
                  "details": objective["details"], "tasks": objective["tasks"],
                  **results, "pronunciationAssessed": False, "assessmentBasis": "private_asr",
                  "rubricVersion": spoken.get("rubricVersion", exam_ai.VERSION)}
        db.execute("""UPDATE exam_runs SET status='completed',result=?,revision=revision+1,updated=?
            WHERE id=? AND status='grading'""", (dump(result), self.clock(), run["id"]))

    def collect(self):
        now, old_files = self.clock(), []
        with self.db(True) as db:
            expired = db.execute("""SELECT * FROM exam_jobs WHERE
                (status='queued' AND created<?) OR (status='running' AND lease_until<?)
                ORDER BY created LIMIT ?""", (now - JOB_TTL, now, BATCH)).fetchall()
            for row in expired:
                state = "unknown" if row["status"] == "running" else "failed"
                db.execute("""UPDATE exam_jobs SET status=?,result=NULL,error_code=?,
                    actual=CASE WHEN status='queued' THEN 0 ELSE actual END,updated=? WHERE id=?""",
                    (state, "worker_interrupted" if state == "unknown" else "job_expired", now, row["id"]))
                self._clear_pending(db, row)
            old_files.extend(expired)
            for row in db.execute("""SELECT * FROM exam_runs WHERE created<=? AND status!='deleted'
                ORDER BY created LIMIT ?""", (now - RETENTION, BATCH)).fetchall():
                old_files.extend(_scrub_run(db, row, now))
        for row in old_files:
            delete_audio(row, self.spool)
        if self.spool.exists():
            for path in [*self.spool.glob("*.audio"), *self.spool.glob("*.photo")][:1000]:
                try:
                    if path.is_file() and path.stat().st_mtime <= now - JOB_TTL:
                        path.unlink(missing_ok=True)
                except OSError:
                    pass

    def _maintenance(self):
        while not self.stop.is_set():
            try:
                self.collect()
            except Exception:
                pass
            self.stop.wait(60)

    def _loop(self):
        while not self.stop.is_set():
            try:
                worked = self.process_one()
            except Exception:
                worked = False
            self.stop.wait(.15 if worked else 1)

    def close(self):
        self.stop.set()
