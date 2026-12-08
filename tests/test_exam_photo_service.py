"""Transactional photo essay regressions, with isolated SQLite and fake paid OCR."""
from concurrent.futures import ThreadPoolExecutor
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ai_service
import exam_photo
import exam_service
import test_exam_service as fixtures
import test_exam_photo as image_fixtures
from ai_provider import ProviderError


class PhotoProvider(fixtures.Provider):
    def __init__(self):
        super().__init__()
        self.photo_calls = 0
        self.on_photo = None
        self.photos = []
        self.photo_result = {"transcript": "Εγω μενω στη Λευκοσια.\nΤο πουκαμισο μου ειναι μπλε.",
                             "legible": True, "uncertain": False}
        self.photo_usage = {"input_tokens": 2000, "output_tokens": 20}

    def read_handwriting(self, image, mime, instructions, schema, **kwargs):
        self.photo_calls += 1
        self.photos.append((image, mime, instructions, copy.deepcopy(schema), kwargs))
        if self.on_photo:
            self.on_photo()
        if self.error:
            raise self.error
        return copy.deepcopy(self.photo_result), copy.deepcopy(self.photo_usage)


@unittest.skipUnless(exam_photo.available(), "optional Pillow image decoder is not installed")
class PhotoServiceTests(unittest.TestCase):
    # Reuse setup helpers, not the existing TestCase's test methods/suite.
    connect = fixtures.ServiceTests.connect
    start = fixtures.ServiceTests.start
    action = fixtures.ServiceTests.action
    refresh = fixtures.ServiceTests.refresh
    save = fixtures.ServiceTests.save
    speak = fixtures.ServiceTests.speak
    prepare = fixtures.ServiceTests.prepare
    assert_error = fixtures.ServiceTests.assert_error

    def setUp(self):
        fixtures.ServiceTests.setUp(self)
        self.provider = PhotoProvider()
        self.service.provider = self.provider
        self.raw = image_fixtures.photo("PNG", size=(600, 400))

    def tearDown(self):
        fixtures.ServiceTests.tearDown(self)

    def upload(self, task="writing1", request_id=None, revision=None, raw=None):
        self.run = self.service.upload_photo(
            "owner", self.run["id"], self.run["revision"] if revision is None else revision,
            request_id or fixtures.rid(), task, self.raw if raw is None else raw, "image/png")
        return self.run

    def recognize(self, task="writing1"):
        self.upload(task)
        self.assertTrue(self.service.process_one())
        return self.refresh()["handwriting"][task]["preview"]

    def accept(self, task="writing1", text=None, append=False):
        preview = self.run["handwriting"][task]["preview"]
        return self.action("accept_photo", taskId=task, jobId=preview["jobId"],
                           text=preview["transcript"] if text is None else text, append=append)

    def jobs(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT * FROM exam_jobs ORDER BY created,rowid")]

    def sibling(self):
        return exam_service.Service(self.connect, SimpleNamespace(), self.tmp.name,
                                    self.config, self.provider, self.clock)

    def test_upload_and_accept_replays_pay_once_and_preserve_handwritten_errors(self):
        request_id, revision = fixtures.rid(), self.run["revision"]
        first = self.upload(request_id=request_id)
        second = self.service.upload_photo("owner", first["id"], revision, request_id,
                                           "writing1", self.raw, "image/png")
        self.assertEqual(second["revision"], first["revision"])
        self.assertEqual(len(self.jobs()), 1)
        self.assertEqual(len(list(self.service.spool.glob("*.photo"))), 1)
        self.assertEqual(self.provider.photo_calls, 0)
        self.assertTrue(self.service.process_one())
        self.refresh()
        self.assertEqual(self.provider.photo_calls, 1)
        self.assertFalse(list(self.service.spool.glob("*.photo")))
        preview = self.run["handwriting"]["writing1"]["preview"]
        literal = self.provider.photo_result["transcript"]
        self.assertEqual(preview["transcript"], literal)
        self.assertFalse(self.run["essays"].get("writing1"))
        self.service.photo_preflight("owner", first["id"], revision, request_id, "writing1")
        replay = self.service.upload_photo("owner", first["id"], revision, request_id,
                                           "writing1", self.raw, "image/png")
        self.assertEqual(replay["handwriting"], self.run["handwriting"])
        self.assertEqual(self.provider.photo_calls, 1)
        operation = {"action": "accept_photo", "runId": self.run["id"], "revision": self.run["revision"],
                     "taskId": "writing1", "jobId": preview["jobId"], "text": literal,
                     "append": False, "requestId": fixtures.rid()}
        accepted = self.service.mutate("owner", operation)
        again = self.service.mutate("owner", operation)
        self.assertEqual(accepted["revision"], again["revision"])
        self.assertEqual(again["essays"]["writing1"], literal)
        self.assertFalse(again["handwriting"]["writing1"]["sources"][0]["edited"])
        self.assertNotIn("Εγώ", again["essays"]["writing1"])
        self.assert_error("request_id_reused", lambda: self.service.mutate(
            "owner", {**operation, "text": "Αλλαγμένο κείμενο."}))
        self.assert_error("request_id_reused", lambda: self.service.upload_photo(
            "owner", first["id"], revision, request_id, "writing1", self.raw + b"changed", "image/png"))

    def test_two_slots_concurrent_replay_reserve_and_call_only_once(self):
        other = self.sibling()
        args = ("owner", self.run["id"], self.run["revision"], fixtures.rid(),
                "writing1", self.raw, "image/png")
        try:
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda service: service.upload_photo(*args), (self.service, other)))
            self.assertEqual(results[0]["revision"], results[1]["revision"])
            self.assertEqual(len(self.jobs()), 1)
            self.assertEqual(len(list(self.service.spool.glob("*.photo"))), 1)
            with ThreadPoolExecutor(max_workers=2) as pool:
                worked = list(pool.map(lambda service: service.process_one(), (self.service, other)))
            self.assertEqual(sum(worked), 1)
            self.assertEqual(self.provider.photo_calls, 1)
            self.assertEqual(self.refresh()["handwriting"]["writing1"]["preview"]["transcript"],
                             self.provider.photo_result["transcript"])
        finally:
            other.close()

    def test_ownership_task_and_preview_binding_cannot_be_forged(self):
        self.config.cohort = frozenset({"owner", "other"})
        self.assert_error("exam_not_found", lambda: self.service.upload_photo(
            "other", self.run["id"], self.run["revision"], fixtures.rid(), "writing1", self.raw, "image/png"))
        self.assert_error("invalid_writing_task", lambda: self.upload("listen_dialogue"))
        preview = self.recognize()
        self.assert_error("stale_photo_preview", lambda: self.action(
            "accept_photo", taskId="writing2", jobId=preview["jobId"], text="Εγω μενω εδω.", append=False))
        self.assert_error("stale_photo_preview", lambda: self.action(
            "accept_photo", taskId="writing1", jobId=fixtures.rid(), text="Εγω μενω εδω.", append=False))
        self.assert_error("exam_not_found", lambda: self.service.mutate("other", {
            "action": "accept_photo", "runId": self.run["id"], "revision": self.run["revision"],
            "requestId": fixtures.rid(), "taskId": "writing1", "jobId": preview["jobId"],
            "text": "Εγω μενω εδω.", "append": False}))
        self.assert_error("invalid_exam_draft", lambda: self.action(
            "accept_photo", taskId="writing1", jobId=preview["jobId"], text="Εγω.", append=1))
        self.assertFalse(self.run["essays"].get("writing1"))
        self.assertEqual(self.provider.photo_calls, 1)

    def test_stale_accept_cannot_replace_a_newer_saved_draft(self):
        preview = self.recognize()
        stale = {"action": "accept_photo", "runId": self.run["id"], "revision": self.run["revision"],
                 "requestId": fixtures.rid(), "taskId": "writing1", "jobId": preview["jobId"],
                 "text": preview["transcript"], "append": False}
        self.action("save", answers={}, essays={"writing1": "Νεότερο κείμενο."})
        self.assert_error("stale_exam_revision", lambda: self.service.mutate("owner", stale))
        self.assertEqual(self.refresh()["essays"]["writing1"], "Νεότερο κείμενο.")
        self.assertIsNotNone(self.run["handwriting"]["writing1"]["preview"])

    def test_editing_during_ocr_keeps_new_draft_until_explicit_accept(self):
        self.upload()
        self.provider.on_photo = lambda: self.action(
            "save", answers={"ld1": "p1"}, essays={"writing1": "Εδώ κρατώ το δικό μου κείμενο."})
        self.assertTrue(self.service.process_one())
        self.refresh()
        self.assertEqual(self.run["essays"]["writing1"], "Εδώ κρατώ το δικό μου κείμενο.")
        self.assertEqual(self.run["answers"], {"ld1": "p1"})
        self.assertIsNotNone(self.run["handwriting"]["writing1"]["preview"])
        self.accept(append=True)
        self.assertEqual(self.run["essays"]["writing1"], "Εδώ κρατώ το δικό μου κείμενο.\n\n" +
                         self.provider.photo_result["transcript"])

    def test_additional_pages_append_or_replace_with_explicit_provenance(self):
        self.action("save", answers={}, essays={"writing1": "Παλαιό πρόχειρο."})
        self.recognize()
        self.accept()
        literal = self.provider.photo_result["transcript"]
        self.assertEqual(self.run["essays"]["writing1"], literal)
        self.provider.photo_result["transcript"] = "Και μενω κοντα στο σχολειο."
        self.recognize()
        self.accept(text="Και μενω διπλα στο σχολειο.", append=True)
        self.assertEqual(self.run["essays"]["writing1"], literal + "\n\nΚαι μενω διπλα στο σχολειο.")
        sources = self.run["handwriting"]["writing1"]["sources"]
        self.assertEqual([x["edited"] for x in sources], [False, True])
        self.action("save", answers={}, essays={"writing1": "Μεταγενέστερη αλλαγή."})
        self.assertTrue(self.run["handwriting"]["writing1"]["textEdited"])

    def test_combined_length_limit_preserves_the_unaccepted_preview(self):
        self.action("save", answers={}, essays={"writing1": "α" * 5990})
        self.recognize()
        self.assert_error("essay_too_long", lambda: self.accept(append=True))
        self.refresh()
        self.assertEqual(len(self.run["essays"]["writing1"]), 5990)
        self.assertIsNotNone(self.run["handwriting"]["writing1"]["preview"])

    def test_invalid_images_never_reserve_budget_or_create_a_receipt(self):
        with self.connect() as db:
            receipts_before = db.execute("SELECT COUNT(*) FROM exam_operations").fetchone()[0]
        self.assert_error("photo_type", lambda: self.upload(raw=b"<html>not an image</html>"))
        self.assertFalse(self.jobs())
        self.assertFalse(list(self.service.spool.glob("*.photo")))
        self.assertEqual(self.provider.photo_calls, 0)
        with self.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM exam_operations").fetchone()[0], receipts_before)

    def test_shared_budget_failure_is_atomic_and_removes_prepared_file(self):
        self.config.month_limit = exam_photo.reservation() + 1
        first = self.upload()
        with self.connect() as db:
            receipts_before = db.execute("SELECT COUNT(*) FROM exam_operations").fetchone()[0]
        self.assert_error("ai_budget_limit", lambda: self.upload("writing2"))
        self.assertEqual(len(self.jobs()), 1)
        self.assertEqual(len(list(self.service.spool.glob("*.photo"))), 1)
        self.assertEqual(self.refresh()["revision"], first["revision"])
        self.assertNotIn("writing2", self.run["handwriting"])
        with self.service.db(True) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM exam_operations").fetchone()[0], receipts_before)
            self.assert_error("ai_budget_limit", lambda: ai_service.check_shared_budget(
                db, "owner", 2, self.config, self.clock()))
        self.assertEqual(self.provider.photo_calls, 0)

    def test_unreadable_result_keeps_cost_but_no_preview_or_automatic_retry(self):
        self.provider.photo_result = {"transcript": "", "legible": False, "uncertain": True}
        self.upload()
        self.service.process_one()
        self.refresh()
        job = self.jobs()[0]
        self.assertEqual((job["status"], job["error_code"]), ("failed", "photo_unreadable"))
        self.assertGreater(job["actual"], 0)
        self.assertIsNone(self.run["handwriting"]["writing1"]["preview"])
        self.assertIsNone(self.run["handwriting"]["writing1"]["pendingJobId"])
        self.assertFalse(list(self.service.spool.glob("*.photo")))
        self.assertFalse(self.run["jobs"][0]["retryable"])
        self.assert_error("job_not_retryable", lambda: self.action("retry", jobId=job["id"]))
        self.assertFalse(self.service.process_one())
        self.assertEqual(self.provider.photo_calls, 1)

    def test_timeout_keeps_reservation_and_explicit_retake_supersedes_ui_error(self):
        self.provider.error = ProviderError("provider_timeout", uncertain=True)
        self.upload()
        self.service.process_one()
        self.refresh()
        old_id = self.jobs()[0]["id"]
        self.assertEqual(self.jobs()[0]["status"], "unknown")
        self.assertIsNone(self.jobs()[0]["actual"])
        self.assertFalse(list(self.service.spool.glob("*.photo")))
        self.provider.error = None
        self.recognize()
        old = next(job for job in self.jobs() if job["id"] == old_id)
        self.assertEqual(old["status"], "superseded")
        self.assertIsNone(old["actual"])
        self.assertGreater(old["reserved"], 0)
        self.assertEqual(self.provider.photo_calls, 2)

    def test_queued_cancel_removes_file_without_payment(self):
        self.upload()
        self.action("discard_photo", taskId="writing1")
        self.assertEqual(self.jobs()[0]["status"], "cancelled")
        self.assertEqual(self.jobs()[0]["actual"], 0)
        self.assertFalse(list(self.service.spool.glob("*.photo")))
        self.assertFalse(self.service.process_one())
        self.assertEqual(self.provider.photo_calls, 0)

    def test_cancel_during_call_cannot_overwrite_a_retake_from_another_slot(self):
        self.upload()
        old_id = self.jobs()[0]["id"]
        other = self.sibling()
        def cancel_and_retake():
            self.provider.on_photo = None
            self.action("discard_photo", taskId="writing1")
            self.run = other.upload_photo("owner", self.run["id"], self.run["revision"],
                                         fixtures.rid(), "writing1", self.raw, "image/png")
        self.provider.on_photo = cancel_and_retake
        try:
            self.assertTrue(self.service.process_one())
            self.refresh()
            pending = self.run["handwriting"]["writing1"]["pendingJobId"]
            self.assertIsNotNone(pending)
            self.assertNotEqual(pending, old_id)
            self.assertIsNone(self.run["handwriting"]["writing1"]["preview"])
            old = next(job for job in self.jobs() if job["id"] == old_id)
            self.assertEqual(old["status"], "cancelled")
            self.assertGreater(old["actual"], 0)
            self.assertEqual(len(list(self.service.spool.glob("*.photo"))), 1)
            self.assertTrue(other.process_one())
            self.assertEqual(self.refresh()["handwriting"]["writing1"]["preview"]["jobId"], pending)
            self.assertFalse(list(self.service.spool.glob("*.photo")))
        finally:
            other.close()

    def test_erase_during_provider_call_cannot_resurrect_text_or_image(self):
        self.upload()
        self.provider.on_photo = lambda: self.action("erase_run")
        self.service.process_one()
        self.assert_error("exam_deleted", lambda: self.service.get("owner", self.run["id"]))
        job = self.jobs()[0]
        self.assertEqual(job["status"], "deleted")
        self.assertIsNone(job["payload"])
        self.assertIsNone(job["result"])
        self.assertGreater(job["actual"], 0)
        with self.connect() as db:
            row = db.execute("SELECT handwriting,essays FROM exam_runs WHERE id=?", (self.run["id"],)).fetchone()
        self.assertEqual((row["handwriting"], row["essays"]), ("{}", "{}"))
        self.assertFalse(list(self.service.spool.glob("*.photo")))

    def test_global_privacy_erase_removes_photo_drafts_and_preserves_ordinary_progress(self):
        import lesson_evidence
        with self.connect() as db:
            lesson_evidence.schema(db)
            db.execute("CREATE TABLE ordinary_progress(id INTEGER PRIMARY KEY, score INTEGER)")
            db.execute("INSERT INTO ordinary_progress VALUES(1,7)")
        self.recognize()
        self.accept()
        self.upload("writing2")
        lesson = ai_service.Service(self.connect, SimpleNamespace(), self.tmp.name, ai_service.Config())
        try:
            self.assertTrue(lesson.erase("owner")["ordinaryProgressPreserved"])
        finally:
            lesson.close()
        with self.connect() as db:
            run = db.execute("SELECT * FROM exam_runs WHERE id=?", (self.run["id"],)).fetchone()
            self.assertEqual((run["status"], run["handwriting"], run["essays"]), ("deleted", "{}", "{}"))
            self.assertEqual(db.execute("SELECT score FROM ordinary_progress").fetchone()[0], 7)
        self.assertTrue(all(job["payload"] is None and job["result"] is None for job in self.jobs()))
        self.assertFalse(list(self.service.spool.glob("*.photo")))

    def test_expired_running_lease_rejects_late_result_from_other_slot(self):
        self.upload()
        other = self.sibling()
        def expire():
            self.clock.value += exam_service.LEASE_SECONDS + 1
            other.collect()
        self.provider.on_photo = expire
        try:
            self.service.process_one()
            self.refresh()
            job = self.jobs()[0]
            self.assertEqual((job["status"], job["error_code"]), ("unknown", "worker_interrupted"))
            self.assertGreater(job["actual"], 0)
            self.assertIsNone(self.run["handwriting"]["writing1"]["preview"])
            self.assertIsNone(self.run["handwriting"]["writing1"]["pendingJobId"])
            self.assertFalse(list(self.service.spool.glob("*.photo")))
            self.assertFalse(other.process_one())
            self.assertEqual(self.provider.photo_calls, 1)
        finally:
            other.close()

    def test_revoked_access_cancels_queued_photo_and_cleans_file(self):
        self.upload()
        self.config.cohort = frozenset()
        self.assertFalse(self.service.process_one())
        self.refresh()
        self.assertEqual(self.jobs()[0]["status"], "cancelled")
        self.assertEqual(self.jobs()[0]["actual"], 0)
        self.assertIsNone(self.run["handwriting"]["writing1"]["pendingJobId"])
        self.assertFalse(list(self.service.spool.glob("*.photo")))
        self.assertEqual(self.provider.photo_calls, 0)

    def test_pending_or_unreviewed_photo_blocks_submission_until_explicit_decision(self):
        self.prepare()
        self.upload()
        before = len(self.jobs())
        self.assert_error("photo_review_required", lambda: self.action("submit"))
        self.assertEqual(len(self.jobs()), before)
        self.service.process_one()
        self.refresh()
        self.assert_error("photo_review_required", lambda: self.action("submit"))
        self.assertEqual(len(self.jobs()), before)
        self.accept()
        self.action("submit")
        self.assertEqual(self.run["status"], "grading")
        self.assertEqual(len(self.jobs()), before + 3)

    def test_public_snapshot_never_contains_raw_image_metadata_or_private_paths(self):
        self.upload()
        public = json.dumps(self.run, ensure_ascii=False)
        self.assertNotIn("photoPath", public)
        self.assertNotIn("photoHash", public)
        self.assertNotIn("image/png", public)
        self.assertNotIn(str(self.service.spool), public)
        path = Path(json.loads(self.jobs()[0]["payload"])["photoPath"])
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.service.spool.stat().st_mode & 0o777, 0o700)
        self.assertNotEqual(path.read_bytes(), self.raw)
        self.assertTrue(path.read_bytes().startswith(b"\xff\xd8\xff"))
        self.service.process_one()
        self.refresh()
        self.assertEqual(self.provider.photos[0][1], "image/jpeg")
        self.assertNotIn("photoPath", json.dumps(self.run))
        self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
