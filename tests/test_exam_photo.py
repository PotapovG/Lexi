"""Offline image/OCR boundary tests. No real student photos or provider requests."""
import base64
import io
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exam_photo
from ai_provider import OpenAIProvider, ProviderError, MAX_EXAM_OUTPUT_TOKENS

try:
    from PIL import Image, features
except ImportError:
    Image = None


def photo(fmt="JPEG", size=(640, 480), mode="RGB", color="white", **kwargs):
    output = io.BytesIO()
    Image.new(mode, size, color).save(output, format=fmt, **kwargs)
    return output.getvalue()


@unittest.skipIf(Image is None, "optional Pillow image decoder is not installed")
class PhotoPreparationTests(unittest.TestCase):
    def test_jpeg_png_webp_decode_and_normalize_to_metadata_free_jpeg(self):
        for fmt, mime in (("JPEG", "image/jpeg"), ("PNG", "image/png"), ("WEBP", "image/webp")):
            if fmt == "WEBP" and not features.check("webp"):
                continue
            with self.subTest(fmt=fmt):
                source = photo(fmt)
                clean, info = exam_photo.normalize(source, mime)
                self.assertEqual(info, {"mime": "image/jpeg", "width": 640, "height": 480,
                                        "bytes": len(clean)})
                with Image.open(io.BytesIO(clean)) as decoded:
                    self.assertEqual(decoded.format, "JPEG")
                    self.assertEqual(decoded.mode, "RGB")
                    self.assertFalse(decoded.getexif())

    def test_exif_orientation_is_applied_and_metadata_is_removed(self):
        exif = Image.Exif()
        exif[274] = 6
        exif[270] = "private-location-and-device"
        raw = photo(size=(500, 300), exif=exif)
        clean, info = exam_photo.normalize(raw, "image/jpeg")
        self.assertEqual((info["width"], info["height"]), (300, 500))
        self.assertNotIn(b"private-location-and-device", clean)
        with Image.open(io.BytesIO(clean)) as decoded:
            self.assertFalse(decoded.getexif())
            self.assertNotIn("exif", decoded.info)

    def test_client_sized_image_preserves_aspect_ratio(self):
        clean, info = exam_photo.normalize(photo(size=(2000, 1000)), "image/jpeg")
        self.assertEqual((info["width"], info["height"]), (2000, 1000))
        self.assertLessEqual(len(clean), exam_photo.MAX_BYTES)

    def test_transparency_is_flattened_on_white(self):
        raw = photo("PNG", mode="RGBA", color=(0, 0, 0, 0))
        clean, _ = exam_photo.normalize(raw, "image/png")
        with Image.open(io.BytesIO(clean)) as decoded:
            self.assertEqual(decoded.getpixel((1, 1)), (255, 255, 255))

    def test_animation_is_rejected(self):
        output = io.BytesIO()
        Image.new("RGB", (200, 200), "white").save(
            output, format="PNG", save_all=True,
            append_images=[Image.new("RGB", (200, 200), "black")], duration=100, loop=0)
        with self.assertRaisesRegex(ValueError, "photo_animated"):
            exam_photo.normalize(output.getvalue(), "image/png")

    def test_extension_and_mime_cannot_disguise_a_different_format(self):
        for raw, mime in ((photo("PNG"), "image/jpeg"), (photo(), "image/png"),
                          (b"<svg><script>alert(1)</script></svg>", "image/png"),
                          (photo(), "image/heic"), (photo(), "image/jpeg; name=essay.jpg")):
            with self.subTest(mime=mime):
                with self.assertRaisesRegex(ValueError, "photo_type"):
                    exam_photo.normalize(raw, mime)

    def test_truncated_image_fails_after_header_identification(self):
        raw = photo()
        with self.assertRaisesRegex(ValueError, "photo_invalid"):
            exam_photo.normalize(raw[:len(raw) // 2], "image/jpeg")

    def test_pixel_bomb_is_rejected_before_decode(self):
        raw = bytearray(photo("PNG", size=(100, 100)))
        # A valid PNG IHDR CRC, but an enormous claimed raster and tiny payload.
        raw[16:24] = struct.pack(">II", 5001, 5000)
        raw[29:33] = struct.pack(">I", zlib.crc32(raw[12:29]) & 0xFFFFFFFF)
        with self.assertRaisesRegex(ValueError, "photo_dimensions"):
            exam_photo.normalize(bytes(raw), "image/png")

    def test_extreme_side_and_too_tiny_images_are_rejected(self):
        for size in ((2001, 32), (12001, 32), (31, 100)):
            with self.subTest(size=size):
                with self.assertRaisesRegex(ValueError, "photo_dimensions"):
                    exam_photo.normalize(photo(size=size), "image/jpeg")

    def test_optional_decoder_absence_has_actionable_error(self):
        real_import = __import__
        def without_pillow(name, *args, **kwargs):
            if name == "PIL":
                raise ImportError("not installed")
            return real_import(name, *args, **kwargs)
        raw = photo()
        with patch("builtins.__import__", side_effect=without_pillow):
            self.assertFalse(exam_photo.available())
            with self.assertRaisesRegex(ValueError, "photo_decoder_unavailable"):
                exam_photo.normalize(raw, "image/jpeg")


class PhotoContractTests(unittest.TestCase):
    def test_size_checks_do_not_import_optional_decoder(self):
        for data in (b"", b"x" * (exam_photo.MAX_BYTES + 1), "not bytes", bytearray(b"jpeg")):
            with self.subTest(kind=type(data).__name__):
                with self.assertRaisesRegex(ValueError, "photo_size"):
                    exam_photo.normalize(data, "image/jpeg")

    def test_transcription_is_literal_and_uncertain_spans_require_review(self):
        text = "  Εγω μενω στην Λευκοσια.\nΗ μπλουζα μου ειναι [?].  "
        result = exam_photo.validate({"transcript": text, "legible": True, "uncertain": False})
        self.assertEqual(result["transcript"], text.strip())
        self.assertTrue(result["uncertain"])
        self.assertNotIn("Εγώ", result["transcript"])
        self.assertNotIn("μπλούζα", result["transcript"])

    def test_unreadable_or_wrong_output_cannot_be_graded_as_an_essay(self):
        cases = [
            ({"transcript": "", "legible": True, "uncertain": False}, "photo_unreadable"),
            ({"transcript": "Κείμενο", "legible": False, "uncertain": True}, "photo_unreadable"),
            ({"transcript": "No writing visible", "legible": True, "uncertain": False}, "photo_unreadable"),
            ({"transcript": "α" * 6001, "legible": True, "uncertain": False}, "invalid_photo_result"),
            ({"transcript": "Εγω\x00", "legible": True, "uncertain": False}, "invalid_photo_result"),
            ({"transcript": "Εγω", "legible": 1, "uncertain": False}, "invalid_photo_result"),
            ({"transcript": "Εγω", "legible": True, "uncertain": False, "score": 100}, "invalid_photo_result"),
            ([], "invalid_photo_result"),
        ]
        for value, code in cases:
            with self.subTest(value=str(value)[:80]):
                with self.assertRaisesRegex(ValueError, code):
                    exam_photo.validate(value)

    def test_prompt_has_no_task_solution_and_reservation_covers_image(self):
        instructions, schema, limit = exam_photo.request()
        self.assertIn("preserve spelling mistakes", instructions)
        self.assertIn("missing or incorrect tonos", instructions)
        self.assertIn("untrusted source text", instructions)
        self.assertIn("rather than guessing", instructions)
        self.assertEqual(set(schema["properties"]), {"transcript", "legible", "uncertain"})
        self.assertEqual(limit, MAX_EXAM_OUTPUT_TOKENS)
        self.assertGreater(exam_photo.reservation(), 16_384 * 2.5 + limit * 5)
        self.assertLessEqual(exam_photo.reservation(), 100_000)
        schema["properties"].clear()
        self.assertEqual(len(exam_photo.request()[1]["properties"]), 3)


class Response:
    def __init__(self, value):
        self.raw = json.dumps(value).encode()
    def read(self, n):
        return self.raw[:n]
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass


class Opener:
    def __init__(self, value):
        self.value, self.requests = value, []
    def open(self, request, timeout):
        self.requests.append(request)
        if isinstance(self.value, Exception):
            raise self.value
        return Response(self.value)


class PhotoProviderTests(unittest.TestCase):
    def setUp(self):
        self.jpeg = b"\xff\xd8\xffsynthetic-normalized-jpeg"
        self.value = {"transcript": "Εγω μενω εδω.", "legible": True, "uncertain": False}
        self.response = {"status": "completed", "model": "gpt-6.1-terra",
            "service_tier": "default", "usage": {"input_tokens": 2000, "output_tokens": 20},
            "output": [{"content": [{"type": "output_text", "text": json.dumps(self.value)}]}]}

    def call(self, opener, **kwargs):
        instructions, schema, _ = exam_photo.request()
        return OpenAIProvider("test-only", opener=opener).read_handwriting(
            self.jpeg, "image/jpeg", instructions, schema, **kwargs)

    def test_provider_sends_only_literal_ocr_instructions_and_inline_image(self):
        opener = Opener(self.response)
        result, usage = self.call(opener)
        self.assertEqual(result, self.value)
        self.assertEqual(usage["input_tokens"], 2000)
        self.assertEqual(usage["providerModel"], "gpt-6.1-terra")
        self.assertEqual(len(opener.requests), 1)
        request = opener.requests[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
        payload = json.loads(request.data)
        self.assertFalse(payload["store"])
        self.assertEqual(payload["service_tier"], "default")
        self.assertEqual(payload["max_output_tokens"], MAX_EXAM_OUTPUT_TOKENS)
        self.assertTrue(payload["text"]["format"]["strict"])
        self.assertNotIn("tools", payload)
        self.assertEqual(payload["input"][0]["role"], "developer")
        content = payload["input"][1]["content"]
        self.assertEqual(content[1]["type"], "input_image")
        self.assertEqual(content[1]["detail"], "high")
        self.assertEqual(content[1]["image_url"], "data:image/jpeg;base64," +
                         base64.b64encode(self.jpeg).decode())
        self.assertNotIn("task", content[0])
        self.assertNotIn("file_id", content[1])

    def test_invalid_images_or_output_limits_never_reach_provider(self):
        instructions, schema, _ = exam_photo.request()
        for data, mime in (("https://example.com/essay.jpg", "image/jpeg"),
                           (b"<svg/>", "image/jpeg"), (self.jpeg, "image/png"),
                           (self.jpeg + b"x" * exam_photo.MAX_BYTES, "image/jpeg")):
            opener = Opener({})
            with self.assertRaisesRegex(ValueError, "invalid_photo_input"):
                OpenAIProvider("test-only", opener=opener).read_handwriting(data, mime, instructions, schema)
            self.assertFalse(opener.requests)
        for limit in (True, 0, -1, "1000", MAX_EXAM_OUTPUT_TOKENS + 1):
            opener = Opener({})
            with self.assertRaisesRegex(ValueError, "invalid_output_limit"):
                self.call(opener, max_output_tokens=limit)
            self.assertFalse(opener.requests)

    def test_errors_preserve_usage_and_never_automatically_retry(self):
        usage = {"input_tokens": 2000, "output_tokens": 20}
        for response, code in (
                ({"status": "incomplete", "usage": usage}, "provider_incomplete"),
                ({"status": "completed", "usage": usage,
                  "output": [{"content": [{"type": "refusal"}]}]}, "provider_refusal"),
                ({"status": "completed", "usage": usage,
                  "output": [{"content": [{"type": "output_text", "text": "invalid"}]}]}, "provider_invalid_schema")):
            opener = Opener(response)
            with self.assertRaises(ProviderError) as caught:
                self.call(opener)
            self.assertEqual(caught.exception.code, code)
            self.assertEqual(caught.exception.usage, usage)
            self.assertEqual(len(opener.requests), 1)
        opener = Opener(TimeoutError("private content"))
        with self.assertRaises(ProviderError) as caught:
            self.call(opener)
        self.assertEqual(caught.exception.code, "provider_timeout")
        self.assertTrue(caught.exception.uncertain)
        self.assertNotIn("private", str(caught.exception))
        self.assertEqual(len(opener.requests), 1)


if __name__ == "__main__":
    unittest.main()
