"""Source-only descriptor lifetime controls; no native image is executed.

Actual private regular descriptors stand in for the two acquired resources.
Injected acquisition, metadata and evidence failures exercise the production
process_call body without claiming a memfd/seal or standalone qualification.
"""
from __future__ import annotations

import ast
import errno
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from types import SimpleNamespace
import unittest

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission

HERE = Path(__file__).resolve().parent


class ProcessAcquisitionSourceControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-stdio-resource-source-")
        self.root = Path(self.temporary.name)
        self.executable = self.root / "component"
        self.executable.write_bytes(b"source-only-component")
        self.created = []
        self.acquisitions = 0
        self.keep_calls = 0
        self.queries = 0
        self.calls = []
        self.acquire_failure = None
        self.keep_failure = None
        self.run_failure = None
        self.query_failure = None
        self.read_count = 0
        self.changed_after = False
        source = Path(os.environ.get("HIA_STDIO_PROCESS_SOURCE", HERE / "build_stdio.py")).read_bytes()
        nodes = ast.parse(source).body
        selected = []
        for name in ("require", "process_call"):
            definitions = [node for node in nodes if isinstance(node, ast.FunctionDef) and node.name == name]
            self.assertEqual(len(definitions), 1)
            selected.extend(definitions)
        scope = {
            "admission": SimpleNamespace(read_regular=self.read_regular, pin=admission.pin,
                                         SourceRefused=admission.SourceRefused),
            "sealed": self.sealed,
            "subprocess": SimpleNamespace(run=self.run_process, TimeoutExpired=subprocess.TimeoutExpired),
            "fcntl": SimpleNamespace(fcntl=self.query, F_GET_SEALS=1034),
            "os": os, "time": time, "json": json, "SEALS": 15,
        }
        exec(compile(ast.Module(body=selected, type_ignores=[]), "original-process_call", "exec"), scope)
        self.call = scope["process_call"]
        self.log = SimpleNamespace(output=self.root, keep=self.keep)

    def tearDown(self):
        for fd in self.created:
            try:
                os.close(fd)
            except OSError as exc:
                if exc.errno != errno.EBADF:
                    raise
        self.temporary.cleanup()

    def read_regular(self, path):
        self.read_count += 1
        raw = admission.read_regular(path)
        return b"changed-after" if self.changed_after and self.read_count > 1 else raw

    def sealed(self, raw, label):
        self.acquisitions += 1
        if self.acquire_failure is not None and self.acquisitions == 2:
            raise self.acquire_failure
        path = self.root / (label + "-" + str(self.acquisitions))
        path.write_bytes(raw)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        self.created.append(fd)
        return fd

    def query(self, fd, operation):
        self.queries += 1
        self.assertEqual(operation, 1034)
        os.fstat(fd)
        if self.query_failure is not None and self.queries == 1:
            raise self.query_failure
        return 15

    def keep(self, raw):
        self.keep_calls += 1
        if self.keep_failure is not None and self.keep_calls == 1:
            raise self.keep_failure
        return admission.pin(raw)

    def run_process(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        self.assertEqual(kwargs["timeout"], 5)
        self.assertEqual(kwargs["env"], {"PATH": ""})
        self.assertTrue(kwargs["capture_output"])
        self.assertFalse(kwargs["check"])
        if self.run_failure is not None:
            raise self.run_failure
        return SimpleNamespace(returncode=0, stdout=b"ordinary-source-control", stderr=b"")

    def invoke(self, **kwargs):
        return self.call(self.executable, admission.pin(self.executable.read_bytes()),
                         b"original-input", self.log, **kwargs)

    def assert_closed(self, expected):
        self.assertEqual(len(self.created), expected)
        for fd in self.created:
            with self.assertRaises(OSError) as raised:
                os.fstat(fd)
            self.assertEqual(raised.exception.errno, errno.EBADF)

    def test_second_acquisition_failure_closes_first_descriptor_and_preserves_cause(self):
        original = OSError(errno.EMFILE, "injected second acquisition")
        self.acquire_failure = original
        with self.assertRaises(OSError) as raised:
            self.invoke()
        self.assertIs(raised.exception, original)
        self.assert_closed(1)
        self.assertEqual(self.calls, [])

    def test_input_evidence_failure_closes_both_descriptors_and_preserves_cause(self):
        original = OSError(errno.ENOSPC, "injected input evidence")
        self.keep_failure = original
        with self.assertRaises(OSError) as raised:
            self.invoke()
        self.assertIs(raised.exception, original)
        self.assert_closed(2)
        self.assertEqual(self.calls, [])

    def test_failed_post_seal_query_cannot_skip_either_close(self):
        self.query_failure = OSError(errno.EIO, "injected metadata observation")
        with self.assertRaises(admission.SourceRefused) as raised:
            self.invoke()
        self.assertIs(raised.exception.__cause__, self.query_failure)
        self.assert_closed(2)
        self.assertEqual(self.queries, 2)

    def test_original_process_failure_wins_over_cleanup_observation_failure(self):
        original = RuntimeError("injected original process failure")
        self.run_failure = original
        self.query_failure = OSError(errno.EIO, "injected post failure")
        with self.assertRaises(RuntimeError) as raised:
            self.invoke()
        self.assertIs(raised.exception, original)
        self.assertTrue(any("executable-observation" in note
                            for note in raised.exception.__notes__))
        self.assert_closed(2)

    def test_process_evidence_failure_occurs_after_both_descriptors_close(self):
        self.log.output = self.root / "absent"
        with self.assertRaises(admission.SourceRefused):
            self.invoke()
        self.assert_closed(2)

    def test_changed_original_executable_is_refused_after_descriptors_close(self):
        self.changed_after = True
        with self.assertRaises(admission.SourceRefused):
            self.invoke()
        self.assert_closed(2)

    def test_success_keeps_original_process_response_and_closed_identity_record(self):
        result, row = self.invoke()
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, b"ordinary-source-control", b""))
        self.assert_closed(2)
        self.assertTrue(row["executable_descriptor_closed"])
        self.assertTrue(row["input_descriptor_closed"])
        self.assertEqual(row["observation_errors"], [])
        saved = json.loads((self.root / "processes.jsonl").read_bytes())
        self.assertEqual(saved, row)

    def test_unsealed_input_does_not_acquire_a_second_descriptor(self):
        _, row = self.invoke(sealed_input=False)
        self.assert_closed(1)
        self.assertNotIn("input_descriptor_closed", row)
        self.assertEqual(self.calls[0][1]["input"], b"original-input")


if __name__ == "__main__":
    unittest.main()
