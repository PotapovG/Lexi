"""Real isolated HTTP exam boundary tests; no network/provider or learner data."""
import copy
import http.client
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server
import exam_content
import exam_routes
import exam_service
from test_exam_service import fixture_paper, Provider, audio_bytes


class RoutesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = (server.DB, server.ORIGIN, server.auth.SECRET_FILE, getattr(server, "_lexi_exam_engine", None))
        server.DB = str(Path(self.tmp.name) / "exam.sqlite3")
        server.auth.SECRET_FILE = Path(self.tmp.name) / "pepper"
        server.init_db()
        with server.conn() as db:
            self.account = server.auth.register(db, "synthetic-exam-anonymous", "Exam HTTP fixture", "exam-fixture")
            self.uid = server.auth.current(db, self.account["token"])["user_id"]
            self.owner = server.profile_owner_key(self.uid)
            self.other = server.auth.register(db, "synthetic-exam-other", "Exam other fixture", "other-fixture")
            self.other_uid = server.auth.current(db, self.other["token"])["user_id"]
        self.config = exam_service.Config(stage="internal", key="synthetic-not-a-secret", cohort=frozenset({self.uid}),
            speech_validated=True, day_limit=10_000_000, month_limit=10_000_000)
        self.provider = Provider()
        server._lexi_exam_engine = exam_service.Service(server.conn, server, self.tmp.name, self.config, self.provider)
        self.patch_paper = patch.object(exam_content, "get_paper", side_effect=lambda value: copy.deepcopy(fixture_paper()))
        self.patch_catalog = patch.object(exam_content, "papers", side_effect=lambda: [copy.deepcopy(fixture_paper())])
        self.patch_media = patch.object(exam_service.exam_media, "paper_ready", return_value=True)
        self.patch_decoder = patch.object(exam_service.ai_audio, "available", return_value=True)
        for p in (self.patch_paper, self.patch_catalog, self.patch_decoder, self.patch_media): p.start()
        self.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        server.ORIGIN = f"http://127.0.0.1:{self.httpd.server_port}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown(); self.httpd.server_close(); self.thread.join(timeout=2)
        server._lexi_exam_engine.close()
        for p in (self.patch_paper, self.patch_catalog, self.patch_decoder, self.patch_media): p.stop()
        server.DB, server.ORIGIN, server.auth.SECRET_FILE, server._lexi_exam_engine = self.saved
        self.tmp.cleanup()

    def request(self, method, path, body=None, authorized=True, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=3)
        hdr = {"Origin": server.ORIGIN, "Content-Type": "application/json"}
        if authorized:
            hdr.update({"Cookie": server.COOKIE + "=" + self.account["token"], "X-Lexi-Owner": self.owner})
        if headers: hdr.update(headers)
        raw = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else None
        conn.request(method, "/greek" + path, body=raw, headers=hdr)
        response = conn.getresponse()
        result = response.status, response.read(), dict(response.headers)
        conn.close()
        return result

    def start(self):
        body = {"action": "start", "paperId": "a1-01", "lang": "ru", "requestId": str(uuid.uuid4())}
        status, raw, _ = self.request("POST", "/api/exam", body)
        self.assertEqual(status, 200, raw)
        return json.loads(raw)

    def test_auth_origin_and_displayed_owner_precede_audio_body(self):
        self.assertEqual(self.request("GET", "/api/exam", authorized=False)[0], 401)
        headers = {"Content-Type": "audio/wav", "Content-Length": str(11 * 1024 * 1024)}
        self.assertEqual(self.request("POST", "/api/exam/audio", b"{}", False, headers)[0], 401)
        self.assertEqual(self.request("POST", "/api/exam/audio", b"{}", headers={**headers, "Origin": "https://foreign.invalid"})[0], 403)
        self.assertEqual(self.request("POST", "/api/exam/audio", b"{}", headers={**headers, "X-Lexi-Owner": "old-account"})[0], 409)
        self.assertEqual(self.provider.audio_calls, 0)

    def test_body_and_query_are_strict_and_bounded(self):
        self.assertEqual(self.request("POST", "/api/exam", b"{}", headers={"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.request("POST", "/api/exam", b"[]")[0], 400)
        self.assertEqual(self.request("POST", "/api/exam", b"xx", headers={"Content-Length": str(exam_routes.MAX_JSON_BYTES + 1)})[0], 413)
        self.assertEqual(self.request("POST", "/api/exam", b"{}", headers={"Transfer-Encoding": "chunked"})[0], 400)
        self.assertEqual(self.request("POST", "/api/exam/audio", b"xx", headers={"Content-Type": "application/zip"})[0], 415)
        self.assertEqual(self.request("GET", "/api/exam?runId=x&runId=y")[0], 400)
        self.assertEqual(self.request("GET", "/api/exam?unexpected=x")[0], 400)
        self.assertEqual(self.request("POST", "/api/exam?unexpected=x", {})[0], 400)
        self.assertEqual(self.request("POST", "/api/exam/unknown", {})[0], 404)

    def test_catalog_start_draft_replay_and_cross_owner_access(self):
        status, raw, _ = self.request("GET", "/api/exam")
        catalog = json.loads(raw)
        self.assertEqual(status, 200)
        self.assertEqual(len(catalog["papers"]), 1)
        self.assertNotIn("writing", catalog["papers"][0])
        run = self.start()
        self.assertNotIn("turns", run["paper"]["listening"][0])
        self.assertNotIn("answer", run["paper"]["reading"][0]["facts"][0])
        self.assertEqual(self.request("GET", "/api/exam?runId=" + run["id"], headers={
            "Cookie": server.COOKIE + "=" + self.other["token"]})[0], 404)
        body = {"action": "save", "runId": run["id"], "revision": run["revision"], "requestId": str(uuid.uuid4()),
                "answers": {"ld1": "p1"}, "essays": {"writing1": "Οι φίλοι μου.", "writing2": ""}}
        first = self.request("POST", "/api/exam", body)
        second = self.request("POST", "/api/exam", body)
        self.assertEqual(first[0], 200); self.assertEqual(second[0], 200)
        self.assertEqual(json.loads(first[1])["revision"], json.loads(second[1])["revision"])
        self.assertEqual(self.provider.text_calls, 0)

    def test_independent_feature_off_rejects_before_missing_large_audio(self):
        self.config.speech_validated = False
        query = "?runId=" + str(uuid.uuid4()) + "&revision=0&requestId=" + str(uuid.uuid4())
        headers = {"Content-Type": "audio/wav", "Content-Length": str(10 * 1024 * 1024)}
        begun = time.monotonic()
        status, raw, _ = self.request("POST", "/api/exam/audio" + query, b"{}", headers=headers)
        self.assertEqual((status, json.loads(raw)["error"]), (503, "exam_speech_unavailable"))
        self.assertLess(time.monotonic() - begun, 2)
        status, raw, _ = self.request("GET", "/api/board?lang=en")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["progressScope"], "guided_lessons")

    def test_shared_audio_preparation_limit_rejects_without_body_read(self):
        acquired = 0
        try:
            for _ in range(2):
                self.assertTrue(exam_routes._audio_preparations.acquire(blocking=False)); acquired += 1
            query = "?runId=" + str(uuid.uuid4()) + "&revision=0&requestId=" + str(uuid.uuid4())
            begun = time.monotonic()
            status, raw, _ = self.request("POST", "/api/exam/audio" + query, b"{}", headers={
                "Content-Type": "audio/wav", "Content-Length": str(10 * 1024 * 1024)})
            self.assertEqual((status, json.loads(raw)["error"]), (429, "ai_preparation_busy"))
            self.assertLess(time.monotonic() - begun, 2)
        finally:
            for _ in range(acquired): exam_routes._audio_preparations.release()

    def test_valid_recording_queues_without_calling_provider_on_http_thread(self):
        run = self.start()
        query = "?runId=" + run["id"] + "&revision=" + str(run["revision"]) + "&requestId=" + str(uuid.uuid4())
        status, raw, _ = self.request("POST", "/api/exam/audio" + query, audio_bytes(), headers={"Content-Type": "audio/wav"})
        self.assertEqual(status, 200, raw)
        self.assertEqual(json.loads(raw)["jobs"][-1]["status"], "queued")
        self.assertEqual(self.provider.audio_calls, 0)
        self.assertEqual(self.request("GET", "/api/board?lang=en")[0], 200)

    def test_public_assets_do_not_expose_server_keys_or_source_papers(self):
        for path in ("/exam_ui.js", "/exam_ui.css"):
            status, _, headers = self.request("GET", path)
            self.assertEqual(status, 200, path)
            self.assertIn("media-src 'self' blob:", headers["Content-Security-Policy"])
            self.assertEqual(self.request("HEAD", path)[0], 200)
        for path in ("/exam_service.py", "/exam_ai.py", "/content/exams/a1/a1-01.json", "/content/exams/../a1/a1-01.json"):
            self.assertEqual(self.request("GET", path)[0], 404, path)

    def test_three_listening_plays_and_private_automatic_speaking_over_http(self):
        run = self.start()
        for used in range(1, 4):
            body = {"action":"listen_start","runId":run["id"],"revision":run["revision"],
                    "requestId":str(uuid.uuid4()),"taskId":"listen_pictures"}
            status, raw, _ = self.request("POST", "/api/exam", body)
            self.assertEqual(status, 200, raw)
            run = json.loads(raw)
            self.assertEqual(run["listening"]["listen_pictures"]["used"], used)
        body = {"action":"listen_start","runId":run["id"],"revision":run["revision"],
                "requestId":str(uuid.uuid4()),"taskId":"listen_pictures"}
        status, raw, _ = self.request("POST", "/api/exam", body)
        self.assertEqual((status,json.loads(raw)["error"]), (409,"listening_limit"))
        query = "?runId=" + run["id"] + "&revision=" + str(run["revision"]) + "&requestId=" + str(uuid.uuid4())
        self.assertEqual(self.request("POST", "/api/exam/audio" + query, audio_bytes(),
                         headers={"Content-Type":"audio/wav"})[0], 200)
        server._lexi_exam_engine.process_one()
        server._lexi_exam_engine.process_one()
        status, raw, _ = self.request("GET", "/api/exam?runId=" + run["id"])
        run = json.loads(raw)
        self.assertEqual(status, 200)
        self.assertEqual(run["speaking"]["turn"], 1)
        self.assertNotIn("transcript", json.dumps(run["speaking"]))
        self.assertNotIn("preview", run["speaking"])
        body = {"action":"confirm_turn","runId":run["id"],"revision":run["revision"],
                "requestId":str(uuid.uuid4()),"transcript":"typed bypass"}
        self.assertEqual(self.request("POST", "/api/exam", body)[0], 400)


if __name__ == "__main__":
    unittest.main()
