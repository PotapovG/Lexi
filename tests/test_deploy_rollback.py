#!/usr/bin/env python3
"""Run the real deploy script against disposable slots, never live services.

Run as root inside a read-only, network-disabled container with /tmp as tmpfs.
Only fixed host paths are relocated. Real archive validation, locking, SQLite
backup, pointer replacement and Unix permissions run unchanged; systemctl,
curl and sleep are replaced by deterministic local fixtures.
"""
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import unittest


REPO = Path(__file__).resolve().parents[1]
SCRIPT = (REPO / "ops" / "lexi-core-deploy.sh").read_text()
OLD_SHA = "1" * 40
NEW_SHA = "2" * 40


@unittest.skipUnless(os.geteuid() == 0, "run in the root disposable test container")
class DeployRollbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lexi-deploy-test-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.base.chmod(0o755)  # Allow the independent UID to reach slot pointers.
        self.root = self.base / "releases-root"
        self.state = self.base / "state"
        self.data = self.base / "learner-data"
        self.media = self.base / "media"
        self.bin = self.base / "bin"
        self.events = self.base / "events.jsonl"
        for path in (
            self.root / "releases" / OLD_SHA,
            self.state / "slots",
            self.state / "incoming",
            self.data,
            self.bin,
        ):
            path.mkdir(parents=True)
        for slot in ("primary", "secondary"):
            pointer = self.state / "slots" / slot
            pointer.write_text(OLD_SHA + "\n")
            pointer.chmod(0o644)
        self.deployed = self.state / "deployed.sha"
        self.deployed.write_text(OLD_SHA + "\n")
        for group in ("pocket-listening", "pocket-pronunciation"):
            (self.media / group / "wav").mkdir(parents=True)
        self.ready = self.base / "ready"
        self.ready.write_text("armed\n")
        self.caddy = self.base / "Caddyfile"
        self.caddy.write_text("reverse_proxy 127.0.0.1:18560 127.0.0.1:18561\n")
        self.db = self.data / "progress.sqlite3"
        with sqlite3.connect(self.db) as connection:
            connection.execute("CREATE TABLE learner_progress (value TEXT)")
            connection.execute("INSERT INTO learner_progress VALUES ('retained')")
        self.pepper = self.data / "login-pepper"
        self.pepper.write_text("synthetic-test-pepper\n")
        self.pepper.chmod(0o600)
        self.original_db = self.db.read_bytes()

        self.archive = self.state / "incoming" / f"lexi-{NEW_SHA}.tar.gz"
        with tarfile.open(self.archive, "w:gz") as archive:
            for name in ("server.py", "catalog_v2.py"):
                data = b"# synthetic release fixture\n"
                member = tarfile.TarInfo(name)
                member.size = len(data)
                member.mode = 0o644
                archive.addfile(member, io.BytesIO(data))
            for name in ("pocket-listening", "pocket-pronunciation"):
                member = tarfile.TarInfo(name)
                member.type = tarfile.DIRTYPE
                member.mode = 0o755
                archive.addfile(member)
        self.digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()

        relocated = SCRIPT
        replacements = {
            "/opt/lexi-deploy": self.root,
            "/var/lib/lexi-deploy": self.state,
            "/etc/lexi-deploy/ready": self.ready,
            "/opt/potapov-family/core/generated/Caddyfile": self.caddy,
            "/opt/greek-trainer": self.media,
            "/var/lib/greek-trainer": self.data,
            "/usr/bin/python3": Path(sys.executable),
        }
        for original, replacement in replacements.items():
            self.assertIn(original, relocated, "host-path fixture needs updating")
            relocated = relocated.replace(original, str(replacement))
        self.script = self.base / "deploy.sh"
        self.script.write_text(relocated)

        fixture = textwrap.dedent("""
            import json, os, pathlib, sys
            state = pathlib.Path(os.environ["TEST_DEPLOY_STATE"])
            command = pathlib.Path(sys.argv[0]).name
            def record(**event):
                with open(os.environ["TEST_DEPLOY_EVENTS"], "a") as output:
                    output.write(json.dumps(event) + "\\n")
            if command == "systemctl":
                if sys.argv[1] == "cat":
                    print("ExecStart=/usr/local/libexec/lexi-instance")
                    raise SystemExit(0)
                if sys.argv[1] == "restart":
                    unit = sys.argv[2]
                    if unit not in ("greek-trainer.service", "greek-trainer-secondary.service"):
                        raise SystemExit("unexpected service")
                    slot = "secondary" if "secondary" in unit else "primary"
                    pointers = {s: (state / "slots" / s).read_text().strip()
                                for s in ("primary", "secondary")}
                    record(action="restart", slot=slot, pointers=pointers)
                    raise SystemExit(0)
                raise SystemExit("unexpected systemctl operation")
            if command == "curl":
                url = sys.argv[-1]
                ports = {"http://127.0.0.1:18561/health": "secondary",
                         "http://127.0.0.1:18560/health": "primary"}
                if url in ports:
                    slot = ports[url]
                    sha = (state / "slots" / slot).read_text().strip()
                    record(action="health", slot=slot, sha=sha)
                    if slot == os.environ["TEST_DEPLOY_FAIL_SLOT"] and sha == os.environ["TEST_DEPLOY_NEW_SHA"]:
                        raise SystemExit(22)
                    print('{"ok":true}')
                    raise SystemExit(0)
                if url in ("https://potapovfamily.com/greek/",
                           "https://potapovfamily.com/greek/api/catalog"):
                    record(action="public", url=url)
                    print("{}")
                    raise SystemExit(0)
                raise SystemExit("unexpected URL; network is never used")
            if command == "sleep":
                raise SystemExit(0)
            raise SystemExit("unexpected fixture command")
        """).lstrip()
        for name in ("systemctl", "curl", "sleep"):
            executable = self.bin / name
            executable.write_text(f"#!{sys.executable}\n" + fixture)
            executable.chmod(0o755)

    def run_deploy(self, failed_slot=""):
        environment = {
            "PATH": f"{self.bin}:{Path(sys.executable).parent}:/usr/bin:/bin",
            "LC_ALL": "C",
            "TEST_DEPLOY_STATE": str(self.state),
            "TEST_DEPLOY_EVENTS": str(self.events),
            "TEST_DEPLOY_FAIL_SLOT": failed_slot,
            "TEST_DEPLOY_NEW_SHA": NEW_SHA,
        }
        return subprocess.run(
            ["bash", str(self.script), NEW_SHA, self.digest],
            env=environment,
            text=True,
            capture_output=True,
            timeout=25,
        )

    def read_events(self):
        if not self.events.exists():
            return []
        return [json.loads(line) for line in self.events.read_text().splitlines()]

    def assert_pointers(self, expected_sha):
        for slot in ("primary", "secondary"):
            pointer = self.state / "slots" / slot
            self.assertEqual(pointer.read_text(), expected_sha + "\n")
            info = pointer.stat()
            self.assertEqual(stat.S_IMODE(info.st_mode), 0o644, slot)
            self.assertEqual((info.st_uid, info.st_gid), (0, 0), slot)
            # An actual unprivileged read catches both file and traversal issues.
            read = subprocess.run(
                [sys.executable, "-c",
                 "import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_text(), end='')",
                 str(pointer)],
                user=65534,
                group=65534,
                extra_groups=(),
                capture_output=True,
                text=True,
                timeout=5,
            )
            self.assertEqual(read.returncode, 0, read.stderr)
            self.assertEqual(read.stdout, expected_sha + "\n")
            self.assertFalse(pointer.with_suffix(".tmp").exists())

    def assert_backup_preserved(self):
        self.assertEqual(self.db.read_bytes(), self.original_db)
        self.assertEqual(self.pepper.read_text(), "synthetic-test-pepper\n")
        backups = list((self.state / "backups").iterdir())
        self.assertEqual(len(backups), 1)
        backup = backups[0]
        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o700)
        for name in ("progress.sqlite3", "login-pepper"):
            self.assertEqual(stat.S_IMODE((backup / name).stat().st_mode), 0o600)
        with sqlite3.connect(backup / "progress.sqlite3") as connection:
            self.assertEqual(
                connection.execute("SELECT value FROM learner_progress").fetchall(),
                [("retained",)],
            )

    def assert_failure_rollback(self, failed_slot):
        result = self.run_deploy(failed_slot)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Restoring prior slot pointers", result.stderr)
        self.assert_pointers(OLD_SHA)
        self.assert_backup_preserved()
        self.assertEqual(self.deployed.read_text(), OLD_SHA + "\n")
        self.assertTrue(self.archive.exists(), "keep failed artifact for investigation")
        events = self.read_events()
        restarts = [event for event in events if event["action"] == "restart"]
        expected = ["secondary", "secondary"]
        if failed_slot == "primary":
            expected = ["secondary", "primary", "secondary", "primary"]
        self.assertEqual([event["slot"] for event in restarts], expected)
        # Both pointers are restored before either recovery restart.
        recovery = restarts[-(2 if failed_slot == "primary" else 1):]
        for event in recovery:
            self.assertEqual(event["pointers"], {"primary": OLD_SHA, "secondary": OLD_SHA})
        first = restarts[0]
        self.assertEqual(first["pointers"], {"primary": OLD_SHA, "secondary": NEW_SHA})
        failed_health = [
            event for event in events
            if event["action"] == "health" and event["slot"] == failed_slot
        ]
        self.assertEqual(len(failed_health), 35, "health gate must exhaust before rollback")
        self.assertFalse(any(event["action"] == "public" for event in events))
        if failed_slot == "secondary":
            self.assertFalse(any(
                event["action"] == "health" and event["slot"] == "primary"
                for event in events
            ))
        else:
            secondary_health = next(
                i for i, event in enumerate(events)
                if event["action"] == "health" and event["slot"] == "secondary"
            )
            primary_restart = next(
                i for i, event in enumerate(events)
                if event["action"] == "restart" and event["slot"] == "primary"
            )
            self.assertLess(secondary_health, primary_restart)

    def test_secondary_health_failure_restores_readable_old_release(self):
        self.assert_failure_rollback("secondary")

    def test_primary_health_failure_restores_both_readable_old_releases(self):
        self.assert_failure_rollback("primary")

    def test_success_publishes_readable_pointers_in_secondary_first_order(self):
        result = self.run_deploy()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_pointers(NEW_SHA)
        self.assert_backup_preserved()
        events = self.read_events()
        self.assertEqual(
            [(event["action"], event.get("slot")) for event in events],
            [("restart", "secondary"), ("health", "secondary"),
             ("restart", "primary"), ("health", "primary"),
             ("public", None), ("public", None)],
        )
        self.assertEqual(self.deployed.read_text(), NEW_SHA + "\n")
        self.assertFalse(self.archive.exists())
        self.assertTrue((self.root / "releases" / OLD_SHA).is_dir())

    def test_deploy_lock_rejects_concurrent_release_before_slot_changes(self):
        with (self.state / "deploy.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = self.run_deploy()
        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertIn("deploy locked", result.stderr)
        self.assert_pointers(OLD_SHA)
        self.assertEqual(self.read_events(), [])
        self.assertEqual(self.db.read_bytes(), self.original_db)
        self.assertEqual(self.deployed.read_text(), OLD_SHA + "\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
