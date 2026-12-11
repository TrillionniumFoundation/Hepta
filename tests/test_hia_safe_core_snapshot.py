"""Untrusted artifact paths must reject before waiting on nonregular input."""
from __future__ import annotations

import json
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_safe_core import SafeCoreRejected
from tools.check_hia_safe_core import MAX_INPUT_BYTES, _snapshot, check
from tests.test_hia_program import arithmetic


ROOT = Path(__file__).resolve().parents[1]


class SafeCoreSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-safe-core-snapshot-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_regular_snapshot_preserves_binary_bytes_and_short_reads(self):
        source = self.root / "input.o"
        data = b"\x00\xff\r\n" * 32768
        source.write_bytes(data)
        read = os.read
        with patch("tools.check_hia_safe_core.os.read",
                   side_effect=lambda descriptor, count: read(descriptor, min(count, 31))):
            self.assertEqual(_snapshot(source), data)

    def test_rejected_empty_or_oversized_file_closes_its_descriptor(self):
        source = self.root / "invalid.o"
        for size in (0, MAX_INPUT_BYTES + 1):
            with self.subTest(size=size):
                with source.open("wb") as stream:
                    stream.truncate(size)
                closed = []
                close = os.close

                def record_close(descriptor):
                    close(descriptor)
                    closed.append(descriptor)

                with patch("tools.check_hia_safe_core.os.close", side_effect=record_close):
                    with self.assertRaisesRegex(SafeCoreRejected, "nonempty regular file"):
                        _snapshot(source)
                self.assertEqual(len(closed), 1)
                with self.assertRaises(OSError):
                    os.fstat(closed[0])

    def test_read_failure_closes_its_descriptor(self):
        source = self.root / "input.o"
        source.write_bytes(b"input")
        descriptors = []

        def fail_read(descriptor, count):
            descriptors.append(descriptor)
            raise OSError("injected read failure")

        with patch("tools.check_hia_safe_core.os.read", side_effect=fail_read):
            with self.assertRaisesRegex(OSError, "injected read failure"):
                _snapshot(source)
        self.assertEqual(len(descriptors), 1)
        with self.assertRaises(OSError):
            os.fstat(descriptors[0])

    def test_rejected_attempt_retains_partial_proof_without_approval(self):
        source, obj, image = (self.root / name for name in ("core.hepta", "candidate.o", "candidate.so"))
        source.write_text(json.dumps(arithmetic("int.add.wrap", "u32")))
        obj.write_bytes(b"test object snapshot")
        image.write_bytes(b"test image snapshot")
        identities = {name: sha256(path.read_bytes()).hexdigest()
                      for name, path in (("source", source), ("object", obj), ("image", image))}
        for status in ("unknown", "refuted"):
            with self.subTest(status=status):
                partial = {
                    "status": status, "ok": False, "complete": False, "claims": {},
                    "subject": dict(identities), "profile": "diagnostic-test-profile",
                    "checker": {"name": "injected_checker_failure"},
                    "assumptions": ["test assumption"],
                    "unproved_obligations": [{"property": "whole_language", "status": "unproved"}],
                    "obligations": [{"name": "caller_contract_nonvacuous", "result": "sat", "expected": "sat"}],
                }
                counterexample = None if status == "unknown" else {"obligation": "test_obligation"}
                failure = SafeCoreRejected("injected " + status, counterexample=counterexample,
                                           validation=partial)
                output = self.root / ("attempt-" + status)
                with patch("tools.check_hia_safe_core.validate_safe_core_artifact", side_effect=failure):
                    result = check(source, obj, image, output)
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "rejected")
                self.assertEqual(result["validation"], partial)
                self.assertEqual(result["error"]["counterexample"], counterexample)
                self.assertEqual({name: row["sha256"] for name, row in result["inputs"].items()}, identities)
                self.assertEqual(json.loads((output / "attempt.json").read_bytes()), result)
                self.assertFalse(result["compiler_invoked"])
                self.assertFalse(result["native_execution_observed"])
                self.assertFalse(result["adopted"])

    def test_in_place_file_growth_is_rejected(self):
        source = self.root / "input.o"
        source.write_bytes(b"input")
        read = os.read
        changed = False

        def grow_then_read(descriptor, count):
            nonlocal changed
            if not changed:
                changed = True
                with source.open("ab") as stream:
                    stream.write(b"changed")
            return read(descriptor, count)

        with patch("tools.check_hia_safe_core.os.read", side_effect=grow_then_read):
            with self.assertRaisesRegex(SafeCoreRejected, "changed while capturing"):
                _snapshot(source)

    @unittest.skipUnless(hasattr(os, "symlink"), "symbolic links are unavailable")
    def test_symlink_to_regular_file_preserves_capture_compatibility(self):
        source, link = self.root / "input.o", self.root / "input-link.o"
        source.write_bytes(b"exact supplied bytes")
        try:
            link.symlink_to(source.name)
        except OSError as error:
            self.skipTest("symbolic links are unavailable: " + str(error))
        self.assertEqual(_snapshot(link), source.read_bytes())

    @unittest.skipUnless(hasattr(os, "mkfifo") and hasattr(os, "O_NONBLOCK"),
                         "POSIX nonblocking FIFOs are unavailable")
    def test_fifo_without_writer_rejects_and_retains_terminal_attempt(self):
        fifo, output = self.root / "input.fifo", self.root / "attempt"
        os.mkfifo(fifo)
        # Bound the regression itself: a return to blocking open must fail the
        # test, rather than hanging the entire verifier/CI process indefinitely.
        script = """
import json
import sys
from tools.check_hia_safe_core import check
report = check(sys.argv[1], 'unused.o', 'unused.so', sys.argv[2])
print(json.dumps(report))
"""
        child = subprocess.run([sys.executable, "-B", "-c", script, str(fifo), str(output)],
                               cwd=ROOT, capture_output=True, text=True, timeout=5)
        self.assertEqual(child.returncode, 0, child.stdout + child.stderr)
        report = json.loads(child.stdout)
        self.assertFalse(report["ok"])
        self.assertEqual(report["status"], "rejected")
        self.assertEqual(report["error"]["type"], "SafeCoreRejected")
        self.assertIn("nonempty regular file", report["error"]["message"])
        self.assertEqual(report["inputs"], {})
        self.assertFalse(report["compiler_invoked"])
        self.assertFalse(report["native_execution_observed"])
        self.assertEqual(json.loads((output / "attempt.json").read_bytes()), report)
        self.assertFalse((output / "queries").exists())


if __name__ == "__main__":
    unittest.main()
