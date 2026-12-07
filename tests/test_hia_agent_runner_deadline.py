"""Preparation and process startup share the caller's original wall budget."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_runner as runner
from hepta.hia_program import verify_program
from tools.hia_agent_native_qualification import add_program


@unittest.skipUnless(sys.platform == "linux", "runner process ownership requires Linux")
class RunnerDeadlineTests(unittest.TestCase):
    def test_expired_serialization_never_starts_a_child_and_removes_preparation(self):
        clock = [100_000_000]
        paths = []
        wire = runner.wire

        def expire(request):
            paths.append(Path(request["artifact"]))
            payload = wire(request)
            clock[0] += 20_000_000
            return payload

        with patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: clock[0])), \
                patch.object(runner, "wire", side_effect=expire), \
                patch.object(runner.subprocess, "Popen", side_effect=AssertionError("expired preparation launched a child")) as launch:
            result = runner.run_native_batch(b"{}", {}, [], _mode="reference", timeout_ms=10)
        launch.assert_not_called()
        self.assertEqual(result["status"], "budget_exceeded")
        self.assertFalse(result["started"])
        self.assertTrue(result["termination_confirmed"])
        self.assertGreaterEqual(int(result["wall_ns"]), 20_000_000)
        self.assertTrue(paths)
        self.assertFalse(paths[0].parent.exists())

    def test_expired_process_startup_terminates_the_original_child(self):
        clock = [100_000_000]
        processes = []
        sent_inputs = []
        popen = subprocess.Popen

        def expire(command, **kwargs):
            process = popen([sys.executable, "-c", "import time; time.sleep(10)"], **kwargs)
            communicate = process.communicate
            def observe(input=None, **options):
                sent_inputs.append(input)
                return communicate(input, **options)
            process.communicate = observe
            processes.append(process)
            clock[0] += 20_000_000
            return process

        with patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: clock[0])), \
                patch.object(runner.subprocess, "Popen", side_effect=expire):
            result = runner.run_native_batch(b"{}", {}, [], _mode="reference", timeout_ms=10)
        self.assertEqual(result["status"], "budget_exceeded")
        self.assertTrue(result["started"])
        self.assertTrue(result["termination_confirmed"])
        self.assertEqual(len(processes), 1)
        self.assertEqual(sent_inputs, [None], "an expired startup must only drain termination")
        self.assertIsNotNone(processes[0].poll())
        with self.assertRaises(ProcessLookupError):
            os.killpg(processes[0].pid, 0)

    def test_request_preparation_is_deducted_from_the_communicate_timeout(self):
        clock = [100_000_000]
        requested_timeouts = []
        wire, popen = runner.wire, subprocess.Popen

        def prepare(request):
            payload = wire(request)
            clock[0] += 8_000_000
            return payload

        def observe_start(command, **kwargs):
            process = popen([sys.executable, "-c", "import time; time.sleep(10)"], **kwargs)
            communicate = process.communicate
            def observe(input=None, **options):
                if input is not None:
                    requested_timeouts.append(options["timeout"])
                return communicate(input, **options)
            process.communicate = observe
            return process

        with patch.object(runner, "time", SimpleNamespace(monotonic_ns=lambda: clock[0])), \
                patch.object(runner, "wire", side_effect=prepare), \
                patch.object(runner.subprocess, "Popen", side_effect=observe_start):
            result = runner.run_native_batch(b"{}", {}, [], _mode="reference", timeout_ms=10)
        self.assertEqual(result["status"], "budget_exceeded")
        self.assertTrue(result["termination_confirmed"])
        self.assertEqual(requested_timeouts, [0.002])

    def test_real_reference_process_completes_under_remaining_budget(self):
        program = verify_program(add_program())
        result = runner.run_reference_batch(program,
            [{"function": "transform", "arguments": [250]}],
            timeout_ms=3000, memory_bytes=256 << 20)
        self.assertEqual(result["status"], "returned", result)
        self.assertTrue(result["report"]["complete"])
        self.assertTrue(result["termination_confirmed"])


if __name__ == "__main__":
    unittest.main()
