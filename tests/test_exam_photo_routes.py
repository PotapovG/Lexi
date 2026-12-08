"""Real isolated HTTP tests for photo admission, account binding and private OCR."""
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exam_photo
import exam_routes
import server
import test_exam_routes as fixtures
import test_exam_service as service_fixtures
import test_exam_photo as image_fixtures
import test_exam_photo_service as photo_fixtures


@unittest.skipUnless(exam_photo.available(), "optional Pillow image decoder is not installed")
class PhotoRoutesTests(unittest.TestCase):
    request = fixtures.RoutesTests.request
    start = fixtures.RoutesTests.start

    def setUp(self):
        fixtures.RoutesTests.setUp(self)
        self.provider = photo_fixtures.PhotoProvider()
        server._lexi_exam_engine.provider = self.provider
        self.raw = image_fixtures.photo("PNG", size=(600, 400))
        self.run = self.start()

    def tearDown(self):
        fixtures.RoutesTests.tearDown(self)

    def query(self, **overrides):
        fields = {"runId": self.run["id"], "revision": str(self.run["revision"]),
                  "requestId": service_fixtures.rid(), "taskId": "writing1"}
        fields.update(overrides)
        return "/api/exam/photo?" + urlencode(fields)

    def early_rejection(self, path, status, code, *, headers=None, authorized=True):
        # If the server reads before rejecting, it waits for an absent 8 MiB body
        # and this request times out. All failures below must happen from headers.
        begun = time.monotonic()
        result, raw, _ = self.request("POST", path, b"xx", authorized=authorized, headers={
            "Content-Type": "image/png", "Content-Length": str(exam_photo.MAX_BYTES),
            **(headers or {})})
        self.assertEqual((result, json.loads(raw)["error"]), (status, code), raw)
        self.assertLess(time.monotonic() - begun, 2)

    def test_auth_origin_and_displayed_owner_reject_before_photo_body(self):
        path = self.query()
        self.early_rejection(path, 401, "login_required", authorized=False)
        self.early_rejection(path, 403, "bad origin", headers={"Origin": "https://foreign.invalid"})
        self.early_rejection(path, 409, "account_changed", headers={"X-Lexi-Owner": "previous-account"})
        self.assertEqual(self.provider.photo_calls, 0)
        self.assertFalse(server._lexi_exam_engine.spool.exists())

    def test_disabled_feature_or_missing_decoder_rejects_before_photo_body(self):
        self.config.stage = "disabled"
        self.early_rejection(self.query(), 503, "exam_unavailable")
        self.config.stage = "internal"
        with patch.object(exam_photo, "available", return_value=False):
            self.early_rejection(self.query(), 503, "photo_decoder_unavailable")
            status, raw, _ = self.request("GET", "/api/exam/capabilities")
            self.assertEqual(status, 200)
            self.assertFalse(json.loads(raw)["photo"])
        self.assertEqual(self.provider.photo_calls, 0)
        self.assertEqual(self.request("GET", "/api/board?lang=en")[0], 200)

    def test_content_length_type_query_and_transfer_encoding_are_bounded(self):
        path = self.query()
        self.early_rejection(path, 413, "photo_size",
                             headers={"Content-Length": str(exam_photo.MAX_BYTES + 1)})
        self.early_rejection(path, 413, "photo_size", headers={"Content-Length": "1"})
        self.early_rejection(path, 415, "photo_type", headers={"Content-Type": "image/heic"})
        self.early_rejection(path, 400, "body_encoding", headers={"Transfer-Encoding": "chunked"})
        self.early_rejection(path + "&taskId=writing2", 400, "invalid_exam_request")
        self.early_rejection(path + "&extra=1", 400, "invalid_exam_request")
        self.early_rejection(self.query(revision="-1"), 400, "invalid_exam_request")
        self.early_rejection(self.query(revision="00"), 400, "invalid_exam_request")
        self.early_rejection(self.query(requestId="not-a-uuid"), 400, "invalid_request_id")
        self.assertEqual(self.provider.photo_calls, 0)

    def test_foreign_task_stale_or_frozen_attempt_is_rejected_before_body(self):
        self.early_rejection(self.query(taskId="listen_dialogue"), 400, "invalid_writing_task")
        self.early_rejection(self.query(revision="99"), 409, "stale_exam_revision")
        self.config.cohort = frozenset({self.uid, self.other_uid})
        self.early_rejection(self.query(), 404, "exam_not_found", headers={
            "Cookie": server.COOKIE + "=" + self.other["token"],
            "X-Lexi-Owner": server.profile_owner_key(self.other_uid)})
        with server.conn() as db:
            db.execute("UPDATE exam_runs SET status='grading' WHERE id=?", (self.run["id"],))
        self.early_rejection(self.query(), 409, "exam_frozen")
        with server.conn() as db:
            db.execute("UPDATE exam_runs SET status='deleted' WHERE id=?", (self.run["id"],))
        self.early_rejection(self.query(), 410, "exam_deleted")

    def test_saturated_preparation_slots_reject_before_reading_and_release(self):
        acquired = 0
        try:
            for _ in range(1):
                self.assertTrue(exam_routes._photo_preparations.acquire(blocking=False))
                acquired += 1
            self.early_rejection(self.query(), 429, "photo_preparation_busy")
        finally:
            for _ in range(acquired):
                exam_routes._photo_preparations.release()
        self.assertEqual(self.provider.photo_calls, 0)
        status, raw, _ = self.request("POST", self.query(), self.raw, headers={"Content-Type": "image/png"})
        self.assertEqual(status, 200, raw)

    def test_mime_spoof_creates_no_jobs_and_returns_preparation_slot(self):
        for raw, mime in ((b"<svg>not a photo</svg>", "image/png"),
                          (self.raw, "image/jpeg"),
                          (image_fixtures.photo(), "image/png")):
            status, body, _ = self.request("POST", self.query(), raw, headers={"Content-Type": mime})
            self.assertEqual((status, json.loads(body)["error"]), (400, "photo_type"))
        with server.conn() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM exam_jobs").fetchone()[0], 0)
        acquired = 0
        try:
            for _ in range(1):
                self.assertTrue(exam_routes._photo_preparations.acquire(blocking=False))
                acquired += 1
        finally:
            for _ in range(acquired):
                exam_routes._photo_preparations.release()
        self.assertEqual(self.provider.photo_calls, 0)
        self.assertFalse(list(server._lexi_exam_engine.spool.glob("*.photo")))

    def test_upload_replay_async_review_and_accept_over_real_http(self):
        path = self.query()
        first_status, first_raw, _ = self.request("POST", path, self.raw, headers={"Content-Type": "image/png"})
        second_status, second_raw, _ = self.request("POST", path, self.raw, headers={"Content-Type": "image/png"})
        self.assertEqual((first_status, second_status), (200, 200), (first_raw, second_raw))
        first, second = json.loads(first_raw), json.loads(second_raw)
        self.assertEqual(first["revision"], second["revision"])
        self.assertEqual(len(second["jobs"]), 1)
        self.assertEqual(self.provider.photo_calls, 0)
        self.assertIsNotNone(second["handwriting"]["writing1"]["pendingJobId"])
        server._lexi_exam_engine.process_one()
        status, raw, _ = self.request("GET", "/api/exam?runId=" + self.run["id"])
        self.assertEqual(status, 200)
        run = json.loads(raw)
        preview = run["handwriting"]["writing1"]["preview"]
        self.assertEqual(preview["transcript"], self.provider.photo_result["transcript"])
        self.assertFalse(run["essays"].get("writing1"))
        self.assertEqual(self.provider.photo_calls, 1)
        accepted = {"action": "accept_photo", "runId": run["id"], "revision": run["revision"],
                    "requestId": service_fixtures.rid(), "taskId": "writing1", "jobId": preview["jobId"],
                    "text": preview["transcript"], "append": False}
        first_status, first_raw, _ = self.request("POST", "/api/exam", accepted)
        second_status, second_raw, _ = self.request("POST", "/api/exam", accepted)
        self.assertEqual((first_status, second_status), (200, 200))
        self.assertEqual(json.loads(first_raw)["revision"], json.loads(second_raw)["revision"])
        self.assertEqual(json.loads(second_raw)["essays"]["writing1"], self.provider.photo_result["transcript"])
        self.assertEqual(self.provider.photo_calls, 1)

    def test_pending_photo_rejects_new_upload_but_original_request_can_replay(self):
        path = self.query()
        status, raw, _ = self.request("POST", path, self.raw, headers={"Content-Type": "image/png"})
        self.assertEqual(status, 200, raw)
        self.run = json.loads(raw)
        self.early_rejection(self.query(), 409, "photo_busy")
        status, raw, _ = self.request("POST", path, self.raw, headers={"Content-Type": "image/png"})
        self.assertEqual(status, 200, raw)
        self.assertEqual(len(json.loads(raw)["jobs"]), 1)
        self.assertEqual(self.provider.photo_calls, 0)

    def test_private_spool_paths_images_and_server_source_are_not_public(self):
        status, raw, _ = self.request("POST", self.query(), self.raw, headers={"Content-Type": "image/png"})
        self.assertEqual(status, 200, raw)
        self.assertNotIn(b"photoPath", raw)
        self.assertNotIn(b"photoHash", raw)
        with server.conn() as db:
            payload = json.loads(db.execute("SELECT payload FROM exam_jobs WHERE kind='ocr'").fetchone()[0])
        basename = Path(payload["photoPath"]).name
        for path in ("/exam_photo.py", "/exam-spool/" + basename, "/api/exam/photo",
                     "/exam-media/../exam-spool/" + basename):
            self.assertEqual(self.request("GET", path)[0], 404, path)
        self.assertEqual(self.provider.photo_calls, 0)


if __name__ == "__main__":
    unittest.main()
