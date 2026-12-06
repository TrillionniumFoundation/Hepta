"""Negative controls for the external complete committed CLI source fixture."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.hia_cli_installed_source_fixture import (
    CommittedSourceFixture, capture_committed_source,
)


class CommittedCliSourceFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-cli-source-fixture-")
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.source = self.folder / "source"
        self.source.mkdir(mode=0o700)
        (self.source / "input.txt").write_bytes(b"complete original input\n")
        (self.source / "command").write_bytes(b"test-only executable bytes\n")
        (self.source / "command").chmod(0o700)
        self.environment = {k: v for k, v in os.environ.items()
                            if not k.startswith(("GIT_", "PYTHON"))}
        self.environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
                                GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
        self.git("init", "--quiet")
        self.git("add", "--all")
        self.git("-c", "user.name=CLI fixture control",
                 "-c", "user.email=cli-fixture-control@example.invalid",
                 "commit", "--quiet", "-m", "complete independent fixture input")
        self.head = self.git("rev-parse", "HEAD").decode().strip()
        self.tree = self.git("rev-parse", "HEAD^{tree}").decode().strip()
        self.receipt = self.folder / "capture.json"
        self.pin = capture_committed_source(self.source, self.head, self.tree, self.receipt)

    def git(self, *args):
        return subprocess.check_output(
            ["/usr/bin/git", "--no-replace-objects", "-C", str(self.source), *args],
            env=self.environment, stderr=subprocess.PIPE, timeout=30)

    def admit(self, receipt=None, digest=None):
        return CommittedSourceFixture(
            self.source, receipt or self.receipt,
            digest or self.pin["sha256"])

    def altered(self, change):
        value = json.loads(self.receipt.read_bytes())
        change(value)
        raw = (json.dumps(value, sort_keys=True) + "\n").encode()
        path = self.folder / "altered.json"
        path.write_bytes(raw)
        return path, sha256(raw).hexdigest()

    def test_complete_committed_inventory_clones_without_shared_objects(self):
        fixture = self.admit()
        destination = self.folder / "copy"
        selected = fixture.clone(destination)
        self.assertEqual(selected["head"], self.head)
        self.assertEqual(selected["tree"], self.tree)
        self.assertEqual(selected["tracked_count"], 2)
        self.assertFalse((destination / ".git/objects/info/alternates").exists())
        for name in ("input.txt", "command"):
            self.assertEqual((destination / name).read_bytes(), (self.source / name).read_bytes())
            self.assertEqual((destination / name).stat().st_nlink, 1)
        self.assertEqual((destination / "input.txt").stat().st_mode & 0o777, 0o400)
        self.assertEqual((destination / "command").stat().st_mode & 0o777, 0o500)
        self.assertEqual(fixture.verify(), self.pin)

    def test_missing_or_wrong_external_digest_is_refused(self):
        for digest in ("", "0" * 64, "g" * 64):
            with self.subTest(digest=digest), self.assertRaises(ValueError):
                self.admit(digest=digest if digest else "invalid")

    def test_rehashed_partial_inventory_is_still_refused(self):
        def change(value):
            del value["files"]["input.txt"]
            value["tracked_count"] -= 1
        path, digest = self.altered(change)
        with self.assertRaises(ValueError):
            self.admit(path, digest)

    def test_rehashed_extra_member_is_refused(self):
        def change(value):
            value["files"]["extra.txt"] = dict(value["files"]["input.txt"])
            value["tracked_count"] += 1
        path, digest = self.altered(change)
        with self.assertRaises(ValueError):
            self.admit(path, digest)

    def test_dirty_source_is_not_recaptured_as_new_authority(self):
        (self.source / "input.txt").write_bytes(b"replacement\n")
        with self.assertRaises(ValueError):
            self.admit()
        with self.assertRaises(ValueError):
            capture_committed_source(self.source, self.head, self.tree, self.folder / "recapture.json")
        self.assertFalse((self.folder / "recapture.json").exists())

    def test_changed_executable_mode_is_refused(self):
        (self.source / "input.txt").chmod(0o700)
        with self.assertRaises(ValueError):
            self.admit()

    def test_hardlinked_source_is_refused_without_a_git_content_change(self):
        os.link(self.source / "input.txt", self.folder / "other-link")
        self.assertEqual(self.git("status", "--porcelain=v1", "--untracked-files=no"), b"")
        with self.assertRaises(ValueError):
            self.admit()

    def test_redirected_receipt_is_refused(self):
        link = self.folder / "receipt-link"
        link.symlink_to(self.receipt)
        with self.assertRaises((ValueError, OSError)):
            self.admit(link)

    def test_duplicate_receipt_keys_are_refused_even_with_matching_digest(self):
        raw = self.receipt.read_bytes()
        changed = b'{"schema":"duplicate",' + raw.lstrip()[1:]
        path = self.folder / "duplicate.json"
        path.write_bytes(changed)
        with self.assertRaises(ValueError):
            self.admit(path, sha256(changed).hexdigest())

    def test_capture_cannot_be_self_referential(self):
        with self.assertRaises(ValueError):
            capture_committed_source(self.source, self.head, self.tree,
                                     self.source / "inside-capture.json")
        self.assertFalse((self.source / "inside-capture.json").exists())

    def test_terminal_readback_rejects_post_admission_mutation(self):
        fixture = self.admit()
        (self.source / "input.txt").write_bytes(b"changed after admission\n")
        with self.assertRaises(ValueError):
            fixture.verify()

    def test_rehashed_wrong_git_blob_is_refused(self):
        def change(value):
            value["files"]["input.txt"]["git_blob"] = "0" * 40
        path, digest = self.altered(change)
        with self.assertRaises(ValueError):
            self.admit(path, digest)


if __name__ == "__main__":
    unittest.main()
