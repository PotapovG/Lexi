#!/usr/bin/env python3
"""Exact-media integrity, URL allowlist, Range and readiness boundaries."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exam_media as media

class Handler:
    def __init__(self, headers=None):
        self.headers = headers or {}
        self.wfile = io.BytesIO()
        self.response_headers = {}
    def send_response(self, code): self.status = code
    def send_header(self, name, value): self.response_headers[name] = value
    def end_headers(self): pass

class MediaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "audio").mkdir()
        (self.root / "images").mkdir()
        self.data = b"ID3" + bytes(range(200))
        self.name = "a1-01-dialogue.mp3"
        (self.root / "audio" / self.name).write_bytes(self.data)
        self.info = {"bytes": len(self.data), "sha256": hashlib.sha256(self.data).hexdigest()}
        self.value = {"schema": 1, "audio": {self.name: self.info}, "images": {}, "papers": {}}
        self.env = patch.dict(os.environ, {"LEXI_EXAM_MEDIA_ROOT": str(self.root)})
        self.manifest = patch.object(media, "manifest", return_value=self.value)
        self.env.start(); self.manifest.start(); media._status_cached.cache_clear()
    def tearDown(self):
        self.env.stop(); self.manifest.stop(); media._status_cached.cache_clear(); self.temp.cleanup()
    def test_allowlist_and_corrupt_bytes(self):
        self.assertIsNotNone(media.asset("audio", self.name))
        for name in ("../a1-01-dialogue.mp3", "a1-01-dialogue.mp3/anything",
                     "a1-21-dialogue.mp3", "%2e%2e/a1-01-dialogue.mp3", self.name + "?x"):
            self.assertIsNone(media.asset("audio", name))
        (self.root / "audio" / self.name).write_bytes(b"x" * len(self.data))
        self.assertIsNone(media.asset("audio", self.name))
    def test_full_head_and_audio_range(self):
        h = Handler(); media.serve(h, "/exam-media/" + self.name)
        self.assertEqual(h.status, 200)
        self.assertEqual(h.wfile.getvalue(), self.data)
        self.assertEqual(h.response_headers["Content-Type"], "audio/mpeg")
        h = Handler(); media.serve(h, "/exam-media/" + self.name, head=True)
        self.assertEqual(h.status, 200); self.assertEqual(h.wfile.getvalue(), b"")
        for header, expected in [("bytes=3-12", self.data[3:13]),
                                 ("bytes=-9", self.data[-9:]),
                                 ("bytes=190-", self.data[190:])]:
            h = Handler({"Range": header}); media.serve(h, "/exam-media/" + self.name)
            self.assertEqual(h.status, 206); self.assertEqual(h.wfile.getvalue(), expected)
    def test_invalid_and_multi_ranges(self):
        for value in ("bytes=300-", "bytes=10-9", "bytes=-0", "bytes=-",
                      "bytes=1-3,5-7", "items=1-3"):
            h = Handler({"Range": value}); media.serve(h, "/exam-media/" + self.name)
            self.assertEqual(h.status, 416, value); self.assertEqual(h.wfile.getvalue(), b"")
    def test_missing_asset_is_not_cached_success(self):
        h = Handler(); media.serve(h, "/exam-media/a1-02-dialogue.mp3")
        self.assertEqual(h.status, 404)
        self.assertEqual(h.response_headers["Cache-Control"], "no-store")
    def test_content_version_required_and_all_assets_present(self):
        paper = {"id": "a1-01", "listening": [
            {"audioId": "a1-01-dialogue"}, {"audioId": "a1-01-profiles"},
            {"atlas": "daily", "questions": [{"audioId": "a1-01-picture-" + str(n)}
                                           for n in range(1, 6)]}]}
        with patch.object(media, "asset", return_value=True):
            self.assertFalse(media.paper_ready(paper))
            self.value["papers"]["a1-01"] = media.script_hash(paper)
            self.assertTrue(media.paper_ready(paper))
            paper["listening"][0]["changed"] = "new source requires regenerated audio"
            self.assertFalse(media.paper_ready(paper))
        self.assertEqual(media.status()["audio"], 1)
        self.assertEqual(media.status()["images"], 0)

if __name__ == "__main__":
    unittest.main()
