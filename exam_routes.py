"""Authenticated, bounded HTTP boundary for optional A1 practice exams."""
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json
import secrets
import threading

import ai_audio
import exam_photo
from ai_routes import _audio_preparations
from exam_service import Service, ExamError

_lock = threading.Lock()
_photo_preparations = threading.BoundedSemaphore(1)
MAX_JSON_BYTES = 64 * 1024


def engine(app):
    with _lock:
        if not getattr(app, "_lexi_exam_engine", None):
            app._lexi_exam_engine = Service(app.conn, app, Path(app.DB).parent, start_workers=True)
        return app._lexi_exam_engine


def _query(handler):
    query = parse_qs(urlparse(handler.path).query, keep_blank_values=True)
    if any(len(values) != 1 for values in query.values()):
        raise ExamError("invalid_exam_request")
    return {key: values[0] for key, values in query.items()}


def get(handler, app, uid, path, new=False, token=None):
    try:
        service, query = engine(app), _query(handler)
        if path == "/api/exam":
            if set(query) - {"runId"}:
                raise ExamError("invalid_exam_request")
            result = service.get(uid, query["runId"]) if "runId" in query else service.catalog(uid)
        elif path == "/api/exam/capabilities" and not query:
            result = service.capabilities(uid)
        else:
            raise ExamError("not_found", 404)
        return handler.send_json(200, result, new, token)
    except ExamError as error:
        return handler.send_json(error.status, {"error": error.code}, new, token)
    except (ValueError, TypeError, KeyError):
        return handler.send_json(400, {"error": "invalid_exam_request"}, new, token)


def post(handler, app, path):
    # Origin, account and displayed-owner checks precede reading a recording.
    if handler.headers.get("Origin") != app.ORIGIN:
        handler.close_connection = True
        return handler.send_json(403, {"error": "bad origin"})
    token, new = handler.identity()
    with app.conn() as db:
        account = app.auth.current(db, token)
    if not account:
        handler.close_connection = True
        return handler.send_json(401, {"error": "login_required"}, new, token)
    uid = account["user_id"]
    expected = handler.headers.get("X-Lexi-Owner", "")
    if not secrets.compare_digest(expected.encode(), app.profile_owner_key(uid).encode()):
        handler.close_connection = True
        return handler.send_json(409, {"error": "account_changed"}, new, token)
    old_timeout = handler.connection.gettimeout()
    preparation = False
    photo_preparation = False
    try:
        service = engine(app)
        if path not in ("/api/exam", "/api/exam/audio", "/api/exam/photo"):
            raise ExamError("not_found", 404)
        audio = path == "/api/exam/audio"
        photo = path == "/api/exam/photo"
        if handler.headers.get("Transfer-Encoding"):
            raise ExamError("body_encoding")
        length = int(handler.headers.get("Content-Length", "0"))
        maximum = ai_audio.MAX_BYTES if audio else exam_photo.MAX_BYTES if photo else MAX_JSON_BYTES
        if not 2 <= length <= maximum:
            raise ExamError("audio_size" if audio else "photo_size" if photo else "body_size", 413)
        mime = handler.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        query = _query(handler)
        if audio:
            if mime not in ai_audio.MIMES:
                raise ExamError("audio_type", 415)
            if set(query) != {"runId", "revision", "requestId"}:
                raise ExamError("invalid_exam_request")
            service._permission(uid, audio=True)
            revision = int(query["revision"])
            if revision < 0 or str(revision) != query["revision"]:
                raise ExamError("invalid_exam_request")
            # Fail fast while other requests are buffering or decoding recordings.
            if not _audio_preparations.acquire(blocking=False):
                raise ExamError("ai_preparation_busy", 429)
            preparation = True
        elif photo:
            if mime not in exam_photo.MIMES:
                raise ExamError("photo_type", 415)
            if set(query) != {"runId", "revision", "requestId", "taskId"}:
                raise ExamError("invalid_exam_request")
            revision = int(query["revision"])
            if revision < 0 or str(revision) != query["revision"]:
                raise ExamError("invalid_exam_request")
            service.photo_preflight(uid, query["runId"], revision, query["requestId"], query["taskId"])
            if not _photo_preparations.acquire(blocking=False):
                raise ExamError("photo_preparation_busy", 429)
            photo_preparation = True
        elif mime != "application/json":
            raise ExamError("json_required", 415)
        elif query:
            raise ExamError("invalid_exam_request")
        handler.connection.settimeout(15)
        raw = handler.rfile.read(length)
        if len(raw) != length:
            raise ExamError("incomplete_body")
        if audio:
            result = service.upload(uid, query["runId"], revision, query["requestId"], raw, mime)
        elif photo:
            result = service.upload_photo(uid, query["runId"], revision, query["requestId"], query["taskId"], raw, mime)
        else:
            body = json.loads(raw)
            if not isinstance(body, dict):
                raise ExamError("body_type")
            result = service.mutate(uid, body)
        return handler.send_json(200, result, new, token)
    except ExamError as error:
        handler.close_connection = True
        return handler.send_json(error.status, {"error": error.code}, new, token)
    except (ValueError, TypeError, KeyError, TimeoutError, UnicodeError):
        handler.close_connection = True
        return handler.send_json(400, {"error": "invalid_exam_request"}, new, token)
    finally:
        if preparation:
            _audio_preparations.release()
        if photo_preparation:
            _photo_preparations.release()
        handler.connection.settimeout(old_timeout)
