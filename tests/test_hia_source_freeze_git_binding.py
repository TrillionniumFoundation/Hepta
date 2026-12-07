"""The freeze base must match Git bytes even when status hides worktree changes.

These tests use observation fixtures only. They do not claim native execution.
"""
from pathlib import Path
import copy
import json
import shutil
import stat
import struct
import unittest

from tests import test_hia_source_freeze as fixture
from tools import build_hia_source_freeze as subject
from tools import capture_hia_native_preparation_products as capture


class FreezeGitBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.FreezeTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        fixture.FreezeTests.tearDownClass.__func__(cls)

    @classmethod
    def git(cls, *arguments):
        return fixture.FreezeTests.git.__func__(cls, *arguments)

    def run_freeze(self, derivation=None):
        return fixture.FreezeTests.run_freeze(self, derivation)

    @staticmethod
    def put(path, raw):
        if path.exists():
            path.chmod(0o600)
        path.write_bytes(raw)

    def test_core_filemode_cannot_hide_a_changed_committed_base_mode(self):
        path = self.source / subject.PROTECTED[0]
        original_mode = stat.S_IMODE(path.stat().st_mode)
        original_setting = self.git("config", "--get", "core.filemode").decode().strip()
        try:
            self.git("config", "core.filemode", "false")
            path.chmod(original_mode | stat.S_IXUSR)
            self.assertEqual(self.git("status", "--porcelain=v1", "--untracked-files=no"), b"")
            with self.assertRaisesRegex(ValueError, "committed base bytes or Git mode"):
                self.run_freeze()
            self.assertFalse((self.root / ("export-" + self._testMethodName)).exists())
        finally:
            path.chmod(original_mode)
            self.git("config", "core.filemode", original_setting)

    def test_hidden_stale_journal_cannot_be_restamped_as_committed_before_bytes(self):
        name = subject.PROTECTED[0]
        path = self.source / name
        original = path.read_bytes()
        destination = self.root / ("mutation-" + self._testMethodName)
        shutil.copytree(self.derivation, destination)
        preparation, saved, inputs = (destination / part for part in
                                       ("preparation", "preparation-products", "source-input"))
        stale = b"uncommitted stale journal bytes hidden by assume-unchanged\n"
        try:
            self.git("update-index", "--assume-unchanged", name)
            path.write_bytes(stale)
            self.assertEqual(self.git("status", "--porcelain=v1", "--untracked-files=no"), b"")

            before = json.loads((preparation / "before-source-pins.json").read_bytes())
            after = json.loads((preparation / "after-source-pins.json").read_bytes())
            before[name] = after[name] = subject.pin(stale)

            # Keep the real HEAD Git blob field, but restamp its unrelated SHA.
            # A reader must verify the deterministic byte->Git-blob relationship
            # rather than trust the capture's success flag.
            original_input = json.loads((inputs / "report.json").read_bytes())
            for row in original_input["files"]:
                if row["path"] == name:
                    self.assertNotEqual(row["git_blob"], subject.blob(stale))
                    row.update(subject.pin(stale))
            manifest = b"HIASXM01" + struct.pack("<3Q", len(self.paths), 1, 0) + b"".join(
                struct.pack("<2Q", len(row["path"].encode()), row["bytes"])
                + bytes.fromhex(row["sha256"]) + row["path"].encode()
                for row in original_input["files"])
            original_input["manifest"] = subject.pin(manifest)
            self.put(inputs / "source-manifest.hiasxm", manifest)
            self.put(inputs / "report.json", subject.encoded(original_input))

            contract = json.loads((self.source / subject.CONTRACT).read_bytes())
            contract["source_identity"]["files"] = {
                entry: after[entry]["sha256"] for entry in self.paths
                if entry != subject.CONTRACT}
            native = subject.encoded(contract)
            after[subject.CONTRACT] = subject.pin(native)
            metadata = (self.source / subject.METADATA).read_bytes()
            inventory = b"HIASPI01" + struct.pack("<Q", len(self.paths)) + b"".join(
                struct.pack("<Q", len(entry.encode()))
                + bytes.fromhex(before[entry]["sha256"] if entry == subject.CONTRACT
                                else after[entry]["sha256"])
                + entry.encode() for entry in self.paths)
            wire = b"HIASCG01" + struct.pack("<3Q", len(metadata), len(inventory), 0) + metadata + inventory

            prepared = json.loads((preparation / "report.json").read_bytes())
            prepared["native_contract"] = subject.pin(native)
            call = next(row for row in prepared["calls"] if row["label"] == "native-contract-producer")
            call["input"], call["stdout"] = subject.pin(wire), subject.pin(native)
            capture_report = json.loads((saved / "report.json").read_bytes())
            for row in capture_report["files"]:
                if row["path"] == subject.CONTRACT:
                    self.put(saved / row["member"], native)
                    row.update(subject.pin(native), git_blob=subject.blob(native))
            for filename, value in (("before-source-pins.json", before),
                                    ("after-source-pins.json", after), ("report.json", prepared)):
                raw = subject.encoded(value)
                self.put(preparation / filename, raw)
                self.put(saved / ("preparation-" + filename), raw)
                capture_report["receipts"][filename] = subject.pin(raw)
            observed = subject.encoded(after)
            self.put(saved / "observed-source-pins.json", observed)
            capture_report["observed_source_pins"] = subject.pin(observed)
            self.put(saved / "report.json", subject.encoded(capture_report))
            self.put(preparation / "native-contract-producer.stdout", native)
            self.put(preparation / "contract-producer-input.hiascg", wire)

            self.assertEqual(before[name], after[name])
            self.assertEqual(prepared["changed_sources"], [subject.CONTRACT])
            with self.assertRaisesRegex(ValueError, "committed base bytes or Git mode"):
                self.run_freeze(destination)
            self.assertFalse((self.root / ("export-" + self._testMethodName)).exists())
        finally:
            path.write_bytes(original)
            self.git("update-index", "--no-assume-unchanged", name)

        # Restoration must still admit the original fully bound observation.
        result = subject.freeze(self.source, self.derivation, self.head,
                                self.root / ("restored-" + self._testMethodName))
        self.assertTrue(result["passed"])
        self.assertEqual([row["path"] for row in result["files"]], [subject.CONTRACT])
        self.assertFalse(result["whole_cold_qualified"])


if __name__ == "__main__":
    unittest.main()
