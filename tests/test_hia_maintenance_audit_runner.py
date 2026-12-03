"""Real file/pipe/owner refusal controls, never a qualified maintenance study.

The small frozen-plan fixture deliberately has no Git or admitted parent.
Its actual captured child must be refused by the unchanged 180+3 supervisor
before any audit, model or private input. No successful parent is fabricated.
"""
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module


audit = load("_audit_runner_controls", ROOT / "tools/hia_maintenance_audit_runner.py")
runner = load("_audit_common_runner_controls", ROOT / "tools/hia_maintenance_runner.py")


class Controls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-audit-owner-controls-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.counter = 0

    def file(self, raw, *, path=None, mode=0o400):
        self.counter += 1
        path = path or self.root / ("input-" + str(self.counter))
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_bytes(raw); path.chmod(mode)
        return {"path": str(path), **audit.pin(raw), "mode": mode}

    def document(self, value, **kwargs):
        return self.file(audit.encoded(value), **kwargs)

    def pipe_read(self, raw, expected, *, deadline=None):
        read_fd, write_fd = os.pipe()
        os.write(write_fd, raw); os.close(write_fd)
        try:
            return audit.read_stream(read_fd, audit.pin(expected),
                time.monotonic_ns() + 1_000_000_000 if deadline is None else deadline)
        finally:
            os.close(read_fd)

    def frozen_refusal_plan(self):
        study = self.root / "study"
        files = {}
        for name in (audit.SELF, audit.RUNNER, runner.OWNER, runner.PROTOCOL):
            raw = (ROOT / name).read_bytes()
            self.file(raw, path=study / name, mode=0o644)
            files[name] = {**audit.pin(raw), "mode": 0o644,
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        inventory = self.document({"schema": runner.STUDY_SCHEMA, "commit": "a" * 40,
            "tree": "b" * 40, "files": files})
        public = [self.document({"id": "neutral-refusal-fixture." + str(index)}) for index in range(10)]
        private_raw = b'{"neutral_not_a_maintenance_task":true}'
        manifest = {"schema": "hepta.hia.maintenance-audit-commitment.v3",
            "protocol_sha256": files[runner.PROTOCOL]["sha256"], "tasks": [
                {"task_id": "neutral-refusal-fixture." + str(index),
                 "phase": "calibration" if index < 2 else "heldout",
                 "public_sha256": public[index]["sha256"], "private_bundle": audit.pin(private_raw)}
                for index in range(10)]}
        commitment = self.document(manifest)
        commitment_reference = self.document(commitment)
        support = self.root / "support"
        support_reference = self.document({}, path=support / "SUPPORT.json")
        cells_root = self.root / "cells"
        cells_root.mkdir(mode=0o700)
        plan = {"schema": runner.PLAN_SCHEMA, "audit_commitment_sha256": commitment["sha256"],
            "study": {"root": str(study), "commit": "a" * 40, "tree": "b" * 40, "inventory": inventory},
            "parent": {"runtime_source": str(self.root / "runtime"), "hepta_source": str(self.root / "hepta"),
                "campaign": str(self.root / "campaign"), "outer_sha256": "c" * 64, "binding_sha256": "d" * 64},
            "provider": {"binary": self.file(b"neutral-nonexecuted-provider", mode=0o500), "model": "fixture",
                "version_observation": self.document({})}, "grammar": self.file(b"neutral-nonexecuted-grammar"),
            "support": {"output": str(support), "manifest": support_reference,
                "binding_sha256": support_reference["sha256"]},
            "cells": [{"id": "task." + str(index) + "." + arm, "arm": arm,
                "phase": "calibration" if index < 2 else "heldout", "public": public[index],
                "calibration": [] if index < 2 else ["task.0." + arm, "task.1." + arm]}
                for index in range(10) for arm in runner.ARMS],
            "budget": deepcopy(runner.BUDGET), "output_root": str(cells_root),
            "shared_preparation": self.document({})}
        reference = self.document(plan)
        return plan, reference, commitment_reference

    def test_complete_bootstrap_refuses_byte_change_symlink_hardlink_and_writable_mode(self):
        raw = b"complete original source"
        reference = self.file(raw)
        path = Path(reference["path"])
        actual, before = audit.initial_read(path)
        self.assertEqual(actual, raw)
        alias = self.root / "alias"
        alias.symlink_to(path)
        with self.assertRaises(ValueError):
            audit.initial_read(alias)
        alias.unlink(); os.link(path, alias)
        with self.assertRaises(ValueError):
            audit.initial_read(path)
        alias.unlink(); path.chmod(0o666)
        with self.assertRaises(ValueError):
            audit.initial_read(path)
        path.chmod(0o600); path.write_bytes(b"changed complete source"); path.chmod(0o400)
        self.assertNotEqual(audit.initial_read(path)[1], before)

    def test_bootstrap_requires_complete_canonical_pin_and_duplicate_fields_refuse(self):
        raw = b'{"one":1}'
        self.assertEqual(audit.initial_json(raw, sha256(raw).hexdigest()), {"one": 1})
        for changed in (b'{"one":1,"one":2}', b'{"one": 1}', b'{"one":NaN}'):
            with self.subTest(raw=changed), self.assertRaises(ValueError):
                audit.initial_json(changed, sha256(changed).hexdigest())
        with self.assertRaises(ValueError):
            audit.initial_json(raw + b" ", sha256(raw).hexdigest())

    def test_private_stream_requires_full_pin_and_eof(self):
        self.assertEqual(self.pipe_read(b"neutral", b"neutral"), b"neutral")
        for raw in (b"neutra", b"neutral-extra", b"changed", b""):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.pipe_read(raw, b"neutral")

    def test_expired_stream_reads_no_private_byte(self):
        descriptor, write_fd = os.pipe()
        os.write(write_fd, b"neutral"); os.close(write_fd)
        try:
            with self.assertRaises(ValueError):
                audit.read_stream(descriptor, audit.pin(b"neutral"), time.monotonic_ns() - 1)
            self.assertEqual(os.read(descriptor, 64), b"neutral")
        finally:
            os.close(descriptor)

    def test_atomic_publication_exposes_only_complete_immutable_bytes(self):
        path = self.root / "INPUT.json"
        raw = b"neutral-complete-private-stream"
        audit.atomic_private(path, raw)
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o400)
        self.assertEqual(path.stat().st_nlink, 1)
        self.assertFalse((self.root / "PUBLISHING.json").exists())

    def test_atomic_publication_never_overwrites_existing_file_or_symlink(self):
        target = self.root / "INPUT.json"
        self.file(b"original", path=target)
        before = audit.initial_read(target)
        with self.assertRaises(OSError):
            audit.atomic_private(target, b"replacement")
        self.assertEqual(audit.initial_read(target), before)
        target.unlink(); outside = self.root / "outside"
        self.file(b"outside", path=outside)
        target.symlink_to(outside)
        with self.assertRaises(OSError):
            audit.atomic_private(target, b"replacement")
        self.assertEqual(outside.read_bytes(), b"outside")
        self.assertTrue(target.is_symlink())

    def test_publication_capability_cannot_be_created_from_report_flag(self):
        with self.assertRaisesRegex(ValueError, "physical four-submission gate"):
            audit.PublicationAdmission({"all_four_original_submissions_closed": True},
                runner=runner, launch={}, launch_raw=b"{}", command=[], interval={}, closed=None, ready_raw=b"{}")

    def test_long_original_task_uses_bounded_fixed_audit_identity(self):
        task_id = "t" * 128
        identity = audit.audit_identity(task_id)
        self.assertEqual(len(identity), 70)
        self.assertNotEqual(identity, audit.audit_identity(task_id[:-1] + "u"))
        self.assertEqual(identity, audit.audit_identity(task_id))

    def test_publication_time_outside_original_owner_allowance_is_retained(self):
        interval = {"origin_ns": 10, "deadline_ns": 10 + audit.WORK_NS}
        ended = interval["deadline_ns"] + 3_000_000_007
        value = audit.publication_timing(2, ended, interval)
        self.assertEqual(value["before_allowed_work_window_ns"], 8)
        self.assertEqual(value["within_allowed_work_window_ns"], 180_000_000_000)
        self.assertEqual(value["within_allowed_cleanup_window_ns"], 3_000_000_000)
        self.assertEqual(value["after_allowed_cleanup_window_ns"], 7)
        self.assertEqual(value["outer_observed_wall_ns"], ended - 2)
        self.assertTrue(value["actual_owner_end_is_not_assumed"])
        self.assertNotIn("publication_overlaps_original_audit_wall", value)
        for start, end in ((0, 1), (11, 13), (ended, ended + 6)):
            piece = audit.publication_timing(start, end, interval)
            self.assertEqual(sum(piece[key] for key in piece if key.endswith("window_ns")), end - start)
        with self.assertRaises(ValueError):
            audit.publication_timing(True, ended, interval)

    def test_real_original_supervisor_refuses_unadmitted_source_once_without_private_input(self):
        plan, reference, commitment_reference = self.frozen_refusal_plan()
        task_id = "neutral-refusal-fixture.2"
        argv = [sys.executable, "-I", "-B", str(Path(plan["study"]["root"]) / audit.SELF), "launch",
            "--plan", reference["path"], "--plan-sha256", reference["sha256"], "--task-id", task_id,
            "--commitment-reference", commitment_reference["path"]]
        actual = subprocess.run(argv, capture_output=True, env=runner.ENVIRONMENT, timeout=10)
        self.assertEqual(actual.returncode, 1, (actual.stdout, actual.stderr))
        summary = json.loads(actual.stdout)
        self.assertEqual(summary["status"], "refused", (actual.stdout, actual.stderr))
        output = Path(plan["output_root"]) / "audits" / task_id
        result = json.loads((output / "AUDIT-RUNNER-RESULT.json").read_bytes())
        child = json.loads((output / "CHILD-RESULT.json").read_bytes())
        request_raw = (output / "owner.json.request.json").read_bytes()
        owner_raw = (output / "owner.json").read_bytes()
        request, owner = json.loads(request_raw), json.loads(owner_raw)
        self.assertTrue(runner.complete_owner(owner, request_raw))
        self.assertEqual(request["qualification_seconds"], 180)
        self.assertEqual(request["cleanup_seconds"], 3)
        self.assertEqual(request["deadline_ns"] - request["started_ns"], 180_000_000_000)
        self.assertFalse(child["audit_entered"])
        self.assertEqual(child["actual_model_calls"], 0)
        self.assertFalse((output / "private" / "INPUT.json").exists())
        self.assertFalse((output / "audit").exists())
        self.assertFalse(result["whole_study_qualified"])
        repeated = subprocess.run(argv, capture_output=True, env=runner.ENVIRONMENT, timeout=10)
        self.assertNotEqual(repeated.returncode, 0)
        self.assertIn(b"FileExistsError", repeated.stderr)
        self.assertEqual((output / "owner.json").read_bytes(), owner_raw)
        publish = [sys.executable, "-I", "-B", str(Path(plan["study"]["root"]) / audit.SELF), "publish",
            "--plan", reference["path"], "--plan-sha256", reference["sha256"], "--task-id", task_id,
            "--launch-sha256", result["launch_sha256"]]
        refused = subprocess.run(publish, input=b"neutral", capture_output=True, env=runner.ENVIRONMENT, timeout=10)
        self.assertNotEqual(refused.returncode, 0)
        self.assertFalse((output / "private" / "INPUT.json").exists())
        self.assertFalse((output / "PUBLISHER-ATTEMPT.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
