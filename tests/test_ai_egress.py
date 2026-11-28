"""Offline regressions for narrow Core AI egress drop-ins; no real DNS/API calls."""
import importlib.util
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("lexi_ai_egress",
    Path(__file__).resolve().parents[1] / "ops/lexi-ai-egress.py")
egress = importlib.util.module_from_spec(spec)
spec.loader.exec_module(egress)


class EgressTests(unittest.TestCase):
    def test_dns_parsing_and_additive_dropin(self):
        dns = egress.dns_addresses("# comment\nnameserver 127.0.0.53\nnameserver 1.1.1.1 # DNS\n")
        content = egress.dropin(["162.159.140.245"], dns)
        self.assertIn("IPAddressAllow=1.1.1.1 127.0.0.53 162.159.140.245", content)
        self.assertIn("EnvironmentFile=/etc/lexi-deploy/ai.env", content)
        self.assertNotIn("IPAddressDeny=", content)
        self.assertNotIn("IPAddressAllow=\n", content)
        self.assertNotIn("API_KEY", content)

    def test_api_resolution_rejects_private_or_invalid_destinations(self):
        for address in ("127.0.0.1", "10.0.0.1", "169.254.169.254", "0.0.0.0", "224.0.0.1", "::1"):
            with self.subTest(address=address):
                with patch.object(egress.socket, "getaddrinfo",
                    return_value=[(None, None, None, None, (address, 443))]):
                    with self.assertRaises(ValueError):
                        egress.api_addresses()
        with patch.object(egress.socket, "getaddrinfo", return_value=[]):
            with self.assertRaises(ValueError):
                egress.api_addresses()

    def test_api_resolution_is_fixed_host_ipv4_and_unique(self):
        answer = (None, None, None, None, ("162.159.140.245", 443))
        with patch.object(egress.socket, "getaddrinfo", return_value=[answer, answer]) as resolve:
            self.assertEqual(egress.api_addresses(), ["162.159.140.245"])
            self.assertEqual(resolve.call_args.args[:2], ("api.openai.com", 443))
            self.assertEqual(resolve.call_args.args[2], egress.socket.AF_INET)

    def test_no_empty_or_unsafe_dns_or_directive_injection(self):
        for text in ("", "nameserver ::1", "nameserver 0.0.0.0",
                     "nameserver 224.0.0.1", "nameserver 1.1.1.1 extra"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    egress.dns_addresses(text)
        with self.assertRaises(ValueError):
            egress.dropin(["1.1.1.1\nIPAddressDeny="], ["1.1.1.1"])

    def test_install_modes_backups_and_symlink_rejection(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            targets = [root / "first.d/lexi-ai.conf", root / "second.d/lexi-ai.conf"]
            for path in targets:
                path.parent.mkdir()
                path.write_text("old")
            old_umask = os.umask(0o077)
            try:
                backup = egress.install("new", targets, root / "backups")
            finally:
                os.umask(old_umask)
            for path in targets:
                self.assertEqual(path.read_text(), "new")
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)
            self.assertEqual((backup / "0.conf").read_text(), "old")
            self.assertEqual(stat.S_IMODE((backup / "0.conf").stat().st_mode), 0o600)
            targets[1].unlink()
            targets[1].symlink_to(targets[0])
            with self.assertRaises(ValueError):
                egress.install("unsafe", targets, root / "backups")

    def test_second_write_failure_restores_first(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            targets = [root / "first.d/lexi-ai.conf", root / "second.d/lexi-ai.conf"]
            for path in targets:
                path.parent.mkdir()
                path.write_text("old")
            original = egress._atomic
            def failing(path, data, mode=0o644):
                if path == targets[1] and data == b"new":
                    raise OSError("synthetic write failure")
                return original(path, data, mode)
            with patch.object(egress, "_atomic", side_effect=failing):
                with self.assertRaises(OSError):
                    egress.install("new", targets, root / "backups")
            self.assertEqual([p.read_text() for p in targets], ["old", "old"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
