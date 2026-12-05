"""Actual short pipe/terminal controls, without a model or qualified study."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_current_caller_boundary as current
from tools import hia_maintenance_current_caller_costs as costs
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_audit_runner as publisher
from tests import test_hia_maintenance_current_audit_chain as audit_controls

ROOT = Path(current.__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "linux", "actual Linux pipe/wait lifecycle required")
class CurrentPipeCallerControls(unittest.TestCase):
    def setUp(self):
        retained = os.environ.get("HIA_CURRENT_CONTROL_EVIDENCE")
        if retained:
            self.root = Path(tempfile.mkdtemp(prefix="actual-pipe-caller-", dir=retained)).resolve()
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-current-pipe-caller-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name).resolve()
        self.namespace = self.root / "callers"
        self.namespace.mkdir(mode=0o700)
        self.plan = self.file("PLAN.json", b'{"neutral_measurement_only":true}')
        self.script = self.file("neutral.py",
            b"import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())\n")
        self.executable = str(Path(sys.executable).resolve(strict=True))

    def file(self, name, raw):
        path = self.root / name
        path.write_bytes(raw); path.chmod(0o600)
        return current.shared.reference(path)

    def pipe(self, raw):
        read_fd, write_fd = os.pipe()
        os.write(write_fd, raw); os.close(write_fd)
        self.addCleanup(os.close, read_fd)
        return read_fd

    def arguments(self, episode):
        return {"namespace": self.namespace, "episode_id": episode,
            "argv": [self.executable, "-I", "-S", "-B", self.script["path"]],
            "cwd": self.root, "env": {"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            "plan_reference": self.plan, "source_references": [self.script]}

    def terminal(self, caller, module=current):
        end = time.monotonic_ns() + 3_000_000_000
        while time.monotonic_ns() < end:
            observed = module.observe_original_caller(caller,
                expected_request_sha256=caller.request_sha256, wait_ns=100_000_000)
            if type(observed) is module.TerminalCallerMeasurement:
                observed.check_files()
                return observed
        self.fail("same original short child did not reach actual terminal: " + repr(observed))

    def projection(self, cap):
        binding = cap.binding
        request = json.loads(cap.ref_bytes(binding["request"]))
        launch = json.loads(cap.ref_bytes(binding["launch"]))
        terminal = json.loads(cap.ref_bytes(binding["terminal"]))
        observed = costs.pipe_measurement_projection(binding, request, launch, terminal,
            expected_request_sha256=binding["request"]["sha256"])
        return binding, request, launch, terminal, observed

    def test_actual_original_DEVNULL_loses_payload_and_current_passes_same_unread_pipe(self):
        payload = b"neutral-original-pipe-content-not-a-private-task"
        descriptor = self.pipe(payload)
        old = current.shared.start_original_caller(**self.arguments("old-devnull"))
        old_cap = self.terminal(old, current.shared)
        self.assertEqual(old_cap.ref_bytes(old_cap.document["raw_streams"]["stdout"]), b"")
        original = current.start_original_caller(**self.arguments("current-original-pipe"), stdin_fd=descriptor)
        cap = self.terminal(original)
        self.assertEqual(cap.ref_bytes(cap.document["raw_streams"]["stdout"]), payload)
        self.assertEqual(cap.document["waitpid"]["returncode"], 0)
        self.assertEqual(os.read(descriptor, 1), b"")
        binding, request, launch, terminal, observed = self.projection(cap)
        self.assertFalse(request["stdin_passthrough"]["contents_observed_by_measurement"])
        self.assertEqual(request["stdin_passthrough"], terminal["stdin_passthrough"])
        self.assertEqual(observed["measurement_profile"], current.SCHEMA)
        self.assertFalse(terminal["plan_qualification_authenticated"])
        (self.root / "CONTROL-OBSERVATION.json").write_text(json.dumps({
            "actual_short_processes": 2, "same_original_pipe": True, "historical_stdout_bytes": 0,
            "current_stdout_bytes": len(payload), "current_payload_sha256": sha256(payload).hexdigest(),
            "original_source_unchanged": current.SHARED_GIT_BLOB, "qualified_parent": False,
            "model_calls": 0, "private_task": False}, sort_keys=True) + "\n")

    def test_refusing_actual_child_and_replay_leave_full_input_unread(self):
        self.script = self.file("refuse.py", b"raise SystemExit(7)\n")
        payload = b"neutral-unread-original"
        descriptor = self.pipe(payload)
        caller = current.start_original_caller(**self.arguments("one-original"), stdin_fd=descriptor)
        cap = self.terminal(caller)
        self.assertEqual(cap.document["waitpid"]["returncode"], 7)
        before = cap.ref_bytes(cap.binding["terminal"])
        with self.assertRaises(FileExistsError):
            current.start_original_caller(**self.arguments("one-original"), stdin_fd=descriptor)
        self.assertEqual(cap.ref_bytes(cap.binding["terminal"]), before)
        self.assertEqual(os.read(descriptor, len(payload)+1), payload)
        self.assertEqual(cap.ref_bytes(cap.document["raw_streams"]["stdout"]), b"")
        self.assertEqual(cap.ref_bytes(cap.document["raw_streams"]["stderr"]), b"")

    def test_pipe_descriptor_gate_reads_no_content_and_refuses_regular_or_write_end(self):
        descriptor = self.pipe(b"neutral-unopened")
        with patch.object(current.os, "read", side_effect=AssertionError("measurement read stdin")):
            reference = current.pipe_reference(descriptor)
            self.assertEqual(reference["kind"], "anonymous-read-pipe")
        with open(self.script["path"], "rb") as stream:
            with self.assertRaises(ValueError):
                current.start_original_caller(**self.arguments("invalid-regular"), stdin_fd=stream.fileno())
        read_fd, write_fd = os.pipe()
        try:
            with self.assertRaises(ValueError):
                current.start_original_caller(**self.arguments("invalid-writer"), stdin_fd=write_fd)
        finally:
            os.close(read_fd); os.close(write_fd)
        self.assertEqual(list(self.namespace.iterdir()), [])
        self.assertEqual(os.read(descriptor, 64), b"neutral-unopened")

    def test_current_pipe_projection_refuses_relabelled_pipe_and_unknown_fields(self):
        descriptor = self.pipe(b"neutral")
        cap = self.terminal(current.start_original_caller(**self.arguments("projection"), stdin_fd=descriptor))
        binding, request, launch, terminal, observed = self.projection(cap)
        changed = deepcopy(terminal); changed["stdin_passthrough"]["inode"] += 1
        with self.assertRaises(ValueError):
            costs.pipe_measurement_projection(binding, request, launch, changed,
                expected_request_sha256=binding["request"]["sha256"])
        changed = deepcopy(request); changed["stdin_passthrough"]["future_unreviewed_field"] = True
        with self.assertRaises(ValueError):
            costs.pipe_measurement_projection(binding, changed, launch, terminal,
                expected_request_sha256=binding["request"]["sha256"])
        with self.assertRaises(ValueError):
            costs.shared.measurement_projection(binding, request, launch, terminal,
                expected_request_sha256=binding["request"]["sha256"])

    def test_distinct_current_pipe_type_cannot_become_historical_or_learner_authority(self):
        descriptor = self.pipe(b"neutral")
        cap = self.terminal(current.start_original_caller(**self.arguments("types"), stdin_fd=descriptor))
        with self.assertRaises(ValueError):
            current.shared.reread_terminal(cap, expected_request_sha256=cap.binding["request"]["sha256"])
        with self.assertRaises(ValueError):
            costs.read_caller_cost(cap, {}, expected_request_sha256=cap.binding["request"]["sha256"],
                role="learner", arm="fixed", observer_interval=audit_controls.observation())
        with self.assertRaisesRegex(ValueError, "actual current four-submission"):
            costs.read_caller_cost(cap, {}, expected_request_sha256=cap.binding["request"]["sha256"],
                role="publisher", observer_interval=audit_controls.observation())
        for value in ({}, None, current.shared._LIVE):
            with self.assertRaises(ValueError):
                current.OriginalCaller(value)

    def test_equal_bytes_stream_replacement_breaks_actual_current_terminal_custody(self):
        descriptor = self.pipe(b"neutral-original")
        cap = self.terminal(current.start_original_caller(**self.arguments("custody"), stdin_fd=descriptor))
        ref = cap.document["raw_streams"]["stdout"]
        path = Path(ref["path"])
        before = path.read_bytes()
        moved = path.with_name("displaced-original")
        path.rename(moved); path.write_bytes(before); path.chmod(0o600)
        self.assertEqual(sha256(path.read_bytes()).hexdigest(), ref["sha256"])
        with self.assertRaises(ValueError):
            cap.check_files()

    def test_actual_current_publisher_refusal_has_measured_terminal_and_unread_stdin(self):
        # The actual original audit refuses before Git/parent admission. Its
        # existing terminated owner must not allow a later publisher to read.
        fixture = audit_controls.CurrentOwnedRefusalControls(
            "test_actual_current_owner_refuses_before_private_and_consumes_original_attempt")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        plan, reference, commitment = fixture.frozen_refusal_plan()
        task_id = "neutral-refusal-fixture.2"
        script = str(Path(plan["study"]["root"]) / publisher.SELF)
        launched = subprocess.run([self.executable, "-I", "-B", script, "launch",
            "--plan", reference["path"], "--plan-sha256", reference["sha256"],
            "--task-id", task_id, "--commitment-reference", commitment["path"]],
            capture_output=True, env=runner.ENVIRONMENT, timeout=10)
        self.assertEqual(launched.returncode, 1)
        output = Path(plan["output_root"]) / "audits" / task_id
        result = json.loads((output / "AUDIT-RUNNER-RESULT.json").read_bytes())
        payload = b"neutral-private-publisher-input-left-unread"
        descriptor = self.pipe(payload)
        caller = current.start_original_caller(namespace=self.namespace,
            episode_id="actual-current-publisher", argv=[self.executable, "-I", "-B", script, "publish",
                "--plan", reference["path"], "--plan-sha256", reference["sha256"],
                "--task-id", task_id, "--launch-sha256", result["launch_sha256"]],
            cwd=Path(plan["study"]["root"]), env=runner.ENVIRONMENT, plan_reference=reference,
            source_references=[current.shared.reference(script)], stdin_fd=descriptor)
        cap = self.terminal(caller)
        self.assertNotEqual(cap.document["waitpid"]["returncode"], 0)
        self.assertEqual(os.read(descriptor, len(payload)+1), payload)
        self.assertFalse((output / "private/INPUT.json").exists())
        self.assertFalse((output / "PUBLISHER-ATTEMPT.json").exists())
        binding, request, launch, terminal, observed = self.projection(cap)
        self.assertEqual(costs.command_projection(request, role="publisher", arm=None, cell_id=None,
            plan_reference=reference, study_root=plan["study"]["root"], task_id=task_id,
            audit_launch_sha256=result["launch_sha256"]), publisher.SELF)
        (self.root / "CONTROL-OBSERVATION.json").write_text(json.dumps({
            "actual_current_publisher_process": True, "actual_terminal_measurement": binding,
            "actual_audit_original_root": str(output), "unread_stdin_verified": True,
            "private_input_published": False, "qualified_parent": False, "model_calls": 0,
            "positive_private_audit": False, "whole_study_economics": "UNSETTLED"},
            sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
