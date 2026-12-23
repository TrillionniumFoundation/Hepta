"""Execution scratch follows the service store even when ambient tmp is unusable."""
from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_runner as runner
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_program import verify_program
from hepta.hia_program_native import build_program_machine
from tools.qualify_hia_agent_scalar_call_execution import run_case

NATIVE = (sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
          and shutil.which("cc") is not None and hasattr(os, "memfd_create"))
SOURCE = """hia-asm.v2 hepta.hia.program.v8 owned_scratch
fn answer(input:u64) -> (u64) effects() entry(entry)
block entry(*)
  result:u64 = const() {"value":7}
  ret(result)
end
"""
SIGNATURES = {"answer": {"params": ["u64"], "returns": ["u64"]}}
CASES = [{"function": "answer", "arguments": [0]}]


@unittest.skipUnless(NATIVE, "Linux x86-64, memfd and a shared linker are required")
class OwnedExecutionScratchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-owned-scratch-controls-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name).resolve()
        cls.program = verify_program(assemble_program(SOURCE))
        image = cls.root / "answer.so"
        build_program_machine(cls.program, image)
        cls.image = image.read_bytes()

    def test_native_and_reference_complete_with_unusable_ambient_temporary_parent(self):
        private = self.root / "private"
        private.mkdir(mode=0o700)
        blocked = self.root / "ambient-is-an-ordinary-file"
        blocked.write_bytes(b"not a temporary directory")
        with patch.object(tempfile, "tempdir", str(blocked)):
            native = runner.run_native_batch(self.image, SIGNATURES, CASES,
                timeout_ms=3000, memory_bytes=256 << 20, _temporary_root=private)
            reference = runner.run_reference_batch(self.program, CASES,
                timeout_ms=3000, memory_bytes=256 << 20, _temporary_root=private)
        for outcome in (native, reference):
            self.assertEqual(outcome["status"], "returned", outcome)
            self.assertTrue(outcome["termination_confirmed"])
            self.assertEqual(outcome["report"]["observations"][0]["values"], [7])
        self.assertFalse(reference["report"]["native_code_executed"])
        self.assertEqual(list(private.iterdir()), [])
        self.assertEqual(blocked.read_bytes(), b"not a temporary directory")

    def test_unsafe_or_noncanonical_parent_rejects_before_child_start(self):
        ordinary = self.root / "ordinary"
        ordinary.write_bytes(b"file")
        writable = self.root / "group-writable"
        writable.mkdir(mode=0o700)
        writable.chmod(0o770)
        owner = self.root / "safe-owner"
        owner.mkdir(mode=0o700)
        linked = self.root / "symlink"
        linked.symlink_to(owner, target_is_directory=True)
        (owner / "child").mkdir(mode=0o700)
        paths = (ordinary, writable, linked, linked / "child",
                 self.root / "absent", Path("relative-scratch"))
        with patch.object(runner.subprocess, "Popen",
                          side_effect=AssertionError("unsafe scratch launched a child")) as launch:
            for root in paths:
                with self.subTest(root=root), self.assertRaises(AgentRejected) as error:
                    runner.run_reference_batch(self.program, CASES,
                        timeout_ms=3000, memory_bytes=256 << 20, _temporary_root=root)
                self.assertEqual(error.exception.code, "E_HIA_EXECUTION_STORAGE")
        launch.assert_not_called()
        self.assertEqual(list((owner / "child").iterdir()), [])
        self.assertEqual(list(writable.iterdir()), [])

    def test_foreign_owned_parent_rejects_before_child_start(self):
        private = self.root / "foreign-owner-control"
        private.mkdir(mode=0o700)
        with patch.object(runner.os, "geteuid", return_value=os.geteuid() + 1), \
                patch.object(runner.subprocess, "Popen",
                             side_effect=AssertionError("foreign scratch launched a child")) as launch:
            with self.assertRaises(AgentRejected) as error:
                runner.run_reference_batch(self.program, CASES,
                    timeout_ms=3000, memory_bytes=256 << 20, _temporary_root=private)
        self.assertEqual(error.exception.code, "E_HIA_EXECUTION_STORAGE")
        launch.assert_not_called()
        self.assertEqual(list(private.iterdir()), [])

    def test_parent_validation_consumes_original_deadline_and_cleanup(self):
        private = self.root / "expired-parent"
        private.mkdir(mode=0o700)
        clock = [100_000_000]
        original = runner._execution_temporary_root
        def expire(root):
            value = original(root)
            clock[0] += 20_000_000
            return value
        with patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: clock[0])), \
                patch.object(runner, "_execution_temporary_root", side_effect=expire), \
                patch.object(runner.subprocess, "Popen",
                             side_effect=AssertionError("expired validation launched a child")) as launch:
            result = runner.run_reference_batch(self.program, CASES,
                timeout_ms=10, memory_bytes=256 << 20, _temporary_root=private)
        launch.assert_not_called()
        self.assertEqual(result["status"], "budget_exceeded")
        self.assertFalse(result["started"])
        self.assertTrue(result["termination_confirmed"])
        self.assertGreaterEqual(int(result["wall_ns"]), 20_000_000)
        self.assertEqual(list(private.iterdir()), [])

    def test_scalar_evaluation_and_reopened_lease_keep_all_original_queries(self):
        output = self.root / "scalar-service"
        output.mkdir(mode=0o700)
        blocked = self.root / "service-ambient-file"
        blocked.write_bytes(b"ambient scratch unavailable")
        evaluate = HIAAgentService._hia_evaluate
        invoke = HIAAgentService.invoke_lease
        def owned_evaluate(service, arguments):
            with patch.object(tempfile, "tempdir", str(blocked)):
                return evaluate(service, arguments)
        def owned_invoke(service, lease, function, arguments):
            with patch.object(tempfile, "tempdir", str(blocked)):
                return invoke(service, lease, function, arguments)
        with patch.object(HIAAgentService, "_hia_evaluate", owned_evaluate), \
                patch.object(HIAAgentService, "invoke_lease", owned_invoke):
            result = run_case(output, "repeated", transport="direct")
        self.assertTrue(result["complete"])
        self.assertFalse(result["runtime_mcp_qualified"])
        self.assertEqual(result["actual_owned_children"], 3)
        measurements = json.loads((output / "measurements.json").read_text())
        lease = json.loads((output / "lease-execution.json").read_text())
        outcomes = [measurements["native_runs"][label]["normal"]
                    for label in ("baseline", "candidate")] + [lease["outcome"]]
        self.assertEqual([len(row["execution_queries"]) for row in outcomes], [15, 15, 15])
        self.assertEqual(len({row["report"]["worker_pid"] for row in outcomes}), 3)
        self.assertTrue(all(row["termination_confirmed"] for row in outcomes))
        self.assertEqual(list((output / "state").glob("hia-agent-run-*")), [])
        self.assertEqual(blocked.read_bytes(), b"ambient scratch unavailable")


if __name__ == "__main__":
    unittest.main()

