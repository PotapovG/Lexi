#!/usr/bin/env python3
"""Exact-media integrity, URL allowlist, Range and readiness boundaries."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
import wave
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exam_media as media
from scripts import build_exam_media_manifest as builder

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

    def test_audio_revision_changes_without_mutating_frozen_paper(self):
        paper = {"id": "a1-01", "listening": [{"audioId": "a1-01-dialogue"},
                 {"audioId": "a1-01-profiles"}, {"kind": "pictures"}]}
        frozen = copy.deepcopy(paper)
        self.value["audio"]["a1-01-pictures.mp3"] = {"sha256": "a" * 64}
        first = media.versioned_paper(paper)
        self.assertEqual(first["listening"][0]["audioVersion"], self.info["sha256"])
        self.assertEqual(first["listening"][2]["audioVersion"], "a" * 64)
        self.assertNotIn("audioVersion", first["listening"][1])
        self.value["audio"][self.name] = {"sha256": "b" * 64}
        updated = media.versioned_paper(paper)
        self.assertEqual(updated["listening"][0]["audioVersion"], "b" * 64)
        self.assertEqual(paper, frozen)

    def test_foreign_engine_cannot_be_reused_or_packaged(self):
        generator = builder.generator
        pocket = {"engine": generator.ENGINE, "source": "same-script", "variants": {}}
        self.assertTrue(generator.cached_clip_matches(pocket, "same-script", {}, "sentences"))
        self.assertFalse(generator.cached_clip_matches(pocket, "same-script", {}, "turns"))
        self.assertFalse(generator.cached_clip_matches(pocket, "changed", {}, "sentences"))
        self.assertFalse(generator.cached_clip_matches(pocket, "same-script", {"segment": 1}, "sentences"))
        for engine in ("openai/gpt-4o-mini-tts-2025-12-15", "unknown", None):
            receipt = dict(pocket, engine=engine)
            self.assertFalse(generator.cached_clip_matches(receipt, "same-script", {}, "sentences"))
            with self.assertRaisesRegex(ValueError, "unapproved speech engine"):
                builder.encode_audio(self.root, "a1-01-dialogue", receipt)

    def test_speech_pause_tuning_cannot_rewrite_words_or_questions(self):
        generator = builder.generator
        source = "Με λένε Έλενα και μένω στη Λάρνακα."
        key = generator.digest(generator.PREFIX + "eleni\n" + source)
        tuned = "Με λένε: Έλενα, και μένω στη Λάρνακα."
        self.assertEqual(generator.spoken_text("eleni", source, {key: tuned}), tuned)
        syllables = source.replace("Έλενα", "Έ-λενα")
        self.assertEqual(generator.spoken_text("eleni", source, {key: syllables}), syllables)
        for changed in (source.replace("Έλενα", "Λίνα"), source.replace("μένω", "μενω"), source + ";"):
            with self.assertRaisesRegex(ValueError, "only pause punctuation"):
                generator.spoken_text("eleni", source, {key: changed})
        receipt = {"engine": generator.ENGINE, "source": "same", "renderings": {key: tuned}}
        self.assertFalse(generator.cached_clip_matches(receipt, "same", {}, "sentences"))
        self.assertTrue(generator.cached_clip_matches(receipt, "same", {}, "sentences", {key: tuned}))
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


    def test_combined_audio_has_the_same_hash_and_range_guards(self):
        name = "a1-01-pictures.mp3"
        (self.root / "audio" / name).write_bytes(self.data)
        self.value["audio"][name] = self.info
        self.assertIsNotNone(media.asset("audio", name))
        h = Handler({"Range": "bytes=4-18"})
        media.serve(h, "/exam-media/" + name)
        self.assertEqual(h.status, 206)
        self.assertEqual(h.wfile.getvalue(), self.data[4:19])
        (self.root / "audio" / name).write_bytes(b"x" * len(self.data))
        self.assertIsNone(media.asset("audio", name))
        self.assertIsNone(media.asset("audio", "a1-01-pictures-2.mp3"))

    def test_frozen_v1_and_new_v2_require_their_exact_hashes_and_combined_audio(self):
        legacy = {"id": "a1-01", "version": 1, "listening": [
            {"audioId": "a1-01-dialogue"}, {"audioId": "a1-01-profiles"},
            {"atlas": "daily", "questions": [{"audioId": "a1-01-picture-" + str(n)}
                                           for n in range(1, 6)]}]}
        current = copy.deepcopy(legacy)
        current["version"] = 2
        current["listening"][2]["audioId"] = "a1-01-pictures"
        self.value.update(schema=2, papers={"a1-01": {
            "1": media.script_hash(legacy), "2": media.script_hash(current)}})
        with patch.object(media, "asset", return_value=True):
            self.assertTrue(media.paper_ready(legacy))
            self.assertTrue(media.paper_ready(current))
            changed = copy.deepcopy(legacy)
            changed["listening"][2]["questions"][0]["text"] = "A different source"
            self.assertFalse(media.paper_ready(changed))
            self.value["papers"]["a1-01"]["1"] = media.script_hash(current)
            self.assertFalse(media.paper_ready(legacy))
        self.value["papers"]["a1-01"]["1"] = media.script_hash(legacy)
        with patch.object(media, "asset", side_effect=lambda kind, name: not name.endswith("-pictures.mp3")):
            self.assertFalse(media.paper_ready(current))
            self.assertFalse(media.paper_ready(legacy))

    def test_manifest_keeps_version_one_hash_without_loose_fallback(self):
        paper = {"id": "a1-01", "version": 2, "listening": [{"new": "source"}]}
        old = "a" * 64
        self.assertEqual(builder.version_hashes({"papers": {"a1-01": old}}, paper),
                         {"1": old, "2": media.script_hash(paper)})
        with self.assertRaises(ValueError):
            builder.version_hashes({"papers": {"a1-01": {"1": "not-a-hash"}}}, paper)
        with self.assertRaises(ValueError):
            builder.version_hashes({"papers": {"a1-01": {"future": old}}}, paper)

    def _picture_sources(self):
        (self.root / "wav").mkdir(exist_ok=True)
        questions, encoded, frames = [], {}, []
        for n in range(1, 6):
            audio_id = "a1-01-picture-" + str(n)
            question = {"audioId": audio_id, "voice": "eleni", "text": "Περιγραφή " + str(n)}
            questions.append(question)
            path = self.root / "wav" / (audio_id + ".wav")
            data = bytes([n, 0]) * 6000
            frames.append(data)
            with wave.open(str(path), "wb") as stream:
                stream.setnchannels(1); stream.setsampwidth(2); stream.setframerate(24000)
                stream.writeframes(data)
            source = builder.generator.digest(builder.generator.PREFIX +
                json.dumps([(question["voice"], question["text"])], ensure_ascii=False, separators=(",", ":")))
            path.with_suffix(".json").write_text(json.dumps({"source": source, "engine": builder.generator.ENGINE}))
            encoded[audio_id + ".mp3"] = {"sha256": hashlib.sha256(data).hexdigest()}
        paper = {"id": "a1-01", "listening": [{}, {}, {"questions": questions}]}
        return paper, encoded, frames

    def test_combined_picture_wave_preserves_all_five_clues_and_exact_pauses(self):
        paper, encoded, frames = self._picture_sources()
        audio_id, receipt = builder.compose_picture_wave(paper, self.root, encoded)
        self.assertEqual(audio_id, "a1-01-pictures")
        recipe = receipt["composition"]
        self.assertEqual([x["audioId"] for x in recipe["clips"]],
                         ["a1-01-picture-" + str(n) for n in range(1, 6)])
        self.assertEqual((recipe["leadSeconds"], recipe["gapSeconds"], recipe["tailSeconds"]), (.75, 4.0, 1.0))
        with wave.open(str(self.root / "wav" / (audio_id + ".wav"))) as stream:
            combined = stream.readframes(stream.getnframes())
        expected = b"\0" * (18000 * 2)
        expected += (b"\0" * (96000 * 2)).join(frames)
        expected += b"\0" * (24000 * 2)
        self.assertEqual(combined, expected)
        self.assertEqual(receipt["wavSha256"], builder.file_hash(self.root / "wav" / (audio_id + ".wav")))
        before = receipt["wavSha256"]
        _, repeated = builder.compose_picture_wave(paper, self.root, encoded)
        self.assertEqual(repeated["wavSha256"], before)
        paper["listening"][2]["questions"][0]["text"] = "Διαφορετική περιγραφή"
        with self.assertRaisesRegex(ValueError, "stale picture source"):
            builder.compose_picture_wave(paper, self.root, encoded)

    def test_sequence_order_and_previous_asset_corruption_are_rejected(self):
        paper, encoded, _ = self._picture_sources()
        questions = paper["listening"][2]["questions"]
        questions[0], questions[1] = questions[1], questions[0]
        with self.assertRaisesRegex(ValueError, "clue order"):
            builder.compose_picture_wave(paper, self.root, encoded)
        builder.verify_preserved(self.root, self.value)
        (self.root / "audio" / self.name).write_bytes(b"x" * len(self.data))
        with self.assertRaisesRegex(ValueError, "previous asset changed"):
            builder.verify_preserved(self.root, self.value)

    def test_picture_composition_cannot_hide_foreign_voice(self):
        paper, encoded, _ = self._picture_sources()
        receipt = self.root / "wav/a1-01-picture-1.json"
        data = json.loads(receipt.read_text())
        data["engine"] = "openai/gpt-4o-mini-tts-2025-12-15"
        receipt.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "unapproved picture speech engine"):
            builder.compose_picture_wave(paper, self.root, encoded)

if __name__ == "__main__":
    unittest.main()
