"""Current consumer boundaries; no parent, task, model or private audit run.

Two controls own short ordinary Python callers solely to produce real empty
original streams. They cannot mint a terminal-measurement, current submission
or parent capability. All other controls read source/files or test refusal.
"""
from copy import deepcopy
from hashlib import sha1, sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_current_audit as audit
from tools import hia_maintenance_current_caller_costs as costs
from tools import hia_maintenance_current_submissions as submissions
from tools import hia_maintenance_current_runner as runner

ROOT = Path(audit.__file__).resolve().parents[1]


def interval(duration=180_000_000_000):
    start = time.monotonic_ns()-1_000_000
    return {"origin_ns": start, "deadline_ns": start+duration, "boot_id": runner.boot_id()}


def source_rows():
    # A source-reading fixture only, not runner.Study or a frozen Git inventory.
    names = set(submissions.SHARED_GIT_BLOBS) | set(audit.SHARED_GIT_BLOBS) | set(costs.SHARED_GIT_BLOBS) | {
        submissions.SELF, audit.SELF, costs.SELF, costs.pipe_boundary.SELF, runner.SELF,
        submissions.parent_reader.SELF, "tools/hia_maintenance_current_sources.py",
        "tools/hia_maintenance_current_support.py", submissions.provider_reader.SELF,
        "tools/hia_maintenance_app_server_readback.py"}
    rows = {}
    for name in names:
        raw = (ROOT/name).read_bytes()
        rows[name] = {**runner.pin(raw), "mode": (ROOT/name).stat().st_mode & 0o777,
            "git_blob": sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
    return rows


class CurrentAuditBoundaryControls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-current-audit-neutral-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def test_serialized_and_historical_submissions_never_open_private_input(self):
        historical = object.__new__(submissions.shared.ClosedSubmissionSet)
        for value in ({"all_four_original_submissions_closed": True}, None, historical,
                      SimpleNamespace(check_files=lambda: {"closed": True})):
            with self.subTest(type=type(value).__name__), patch.object(
                    runner, "read_reference", side_effect=AssertionError("private input opened")) as opened:
                with self.assertRaisesRegex(ValueError, "actual current four-submission"):
                    audit.read_private(value, {}, {}, {}, interval=interval(), evidence=None)
                self.assertEqual(opened.call_count, 0)

    def test_broken_current_capability_stays_unknown_before_private_read(self):
        original = interval()
        broken = object.__new__(submissions.ClosedSubmissionSet)
        broken._binding, broken._broken = {"audit_deadline_ns": original["deadline_ns"]}, True
        with patch.object(runner, "read_reference", side_effect=AssertionError("private input opened")) as opened:
            with self.assertRaisesRegex(submissions.UnsettledSubmissions, "already unsettled"):
                audit.read_private(broken, {}, {}, {}, interval=original, evidence=None)
            self.assertEqual(opened.call_count, 0)

    def test_current_private_gate_cannot_renew_or_shorten_original_owner_clock(self):
        original = interval()
        broken = object.__new__(submissions.ClosedSubmissionSet)
        broken._binding, broken._broken = {"audit_deadline_ns": original["deadline_ns"]}, True
        for changes in ({"deadline_ns": original["deadline_ns"]+1},
                        {"origin_ns": original["origin_ns"]+1}, {"deadline_ns": True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                audit._closed(broken, {**original, **changes})

    def test_old_or_fake_parent_cannot_start_current_audit_or_create_output(self):
        for parent in ({"status": "PASS"}, None, object.__new__(submissions.shared.ParentAdmission)):
            output = self.root/"never-created"
            with self.subTest(type=type(parent).__name__), self.assertRaisesRegex(ValueError, "actual current"):
                audit.run_audit(plan_path=self.root/"no-plan", expected_plan_sha256="a"*64,
                    task_id="neutral", audit_id="neutral-audit", owner_interval=interval(),
                    admission=parent, support=None, commitment_reference={}, private_reference={}, output=output)
            self.assertFalse(output.exists())

    def test_same_deadline_different_parent_origin_is_not_an_original_owner(self):
        original = interval()
        parent = object.__new__(audit.parent_reader.CurrentParentAdmission)
        parent._request = {"owner_interval": {**original, "origin_ns": original["origin_ns"]+1}}
        support = object.__new__(audit.support_reader.SupportedPackage)
        with self.assertRaisesRegex(ValueError, "full owner interval"):
            audit.run_audit(plan_path=self.root/"no-plan", expected_plan_sha256="a"*64,
                task_id="neutral", audit_id="neutral-audit", owner_interval=original,
                admission=parent, support=support, commitment_reference={}, private_reference={},
                output=self.root/"never-created")
        self.assertFalse((self.root/"never-created").exists())

    def test_current_parent_registration_requires_original_live_readback(self):
        for value in ({"status": "PASS"}, object.__new__(submissions.shared.ParentAdmission)):
            with self.subTest(type=type(value).__name__), self.assertRaisesRegex(ValueError, "actual current parent"):
                audit.parent_registration(value)
        broken = object.__new__(audit.parent_reader.CurrentParentAdmission)
        broken._failed, broken._request = True, {"owner_interval": interval()}
        with patch.object(runner, "read_regular", side_effect=AssertionError("parent report opened")) as opened:
            with self.assertRaisesRegex(ValueError, "invalidated"):
                audit.parent_registration(broken)
            self.assertEqual(opened.call_count, 0)

    def test_absent_private_path_cannot_publish_readiness_without_real_closed_set(self):
        reference = {"path": str(self.root/"private.json"), "bytes": 1, "sha256": "a"*64, "mode": 0o400}
        absent = audit.private_input_absent(reference)
        evidence = audit.Evidence(self.root/"evidence")
        with self.assertRaisesRegex(ValueError, "actual current four-submission"):
            audit.receive_private(absent, {"closed": True}, interval=interval(), evidence=evidence)
        self.assertFalse((evidence.root/"PRIVATE-INPUT-READY.json").exists())
        self.assertFalse(absent.received)

    def test_audit_and_cost_source_admission_capture_all_shared_original_bytes(self):
        files = source_rows()
        for module in (audit, costs):
            with self.subTest(module=module.SELF):
                module._source_admission(SimpleNamespace(root=ROOT, files=deepcopy(files)))
                missing = deepcopy(files); missing.pop(module.SELF)
                with self.assertRaises(ValueError):
                    module._source_admission(SimpleNamespace(root=ROOT, files=missing))
                changed = deepcopy(files)
                shared_name = next(iter(module.SHARED_GIT_BLOBS))
                changed[shared_name]["git_blob"] = "0"*40
                with self.assertRaises(ValueError):
                    module._source_admission(SimpleNamespace(root=ROOT, files=changed))


@unittest.skipUnless(sys.platform == "linux", "actual original direct-child terminal requires Linux")
class CurrentCallerCostBoundaryControls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-current-cost-neutral-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def real_empty_streams(self, code=0):
        namespace = self.root/"original-callers"; namespace.mkdir(mode=0o700)
        source = self.root/"neutral.py"; source.write_text("raise SystemExit("+str(code)+")\n")
        executable = Path("/usr/bin/python3")
        executable = (executable if executable.exists() else Path(sys.executable)).resolve(strict=True)
        if executable.stat().st_uid not in {0, os.geteuid()}:
            # Keep actual executable bytes in this test's private directory.
            # No system-file ownership rule or measurement primitive changes.
            owned = self.root/executable.name
            shutil.copyfile(executable, owned); owned.chmod(0o500)
            self.assertEqual(sha256(owned.read_bytes()).digest(), sha256(executable.read_bytes()).digest())
            executable = owned
        started = time.monotonic_ns()
        with (namespace/"stdout").open("xb") as stdout, (namespace/"stderr").open("xb") as stderr:
            result = subprocess.run([str(executable), "-I", "-S", "-B", str(source)],
                cwd=self.root, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, timeout=2, check=False)
        ended = time.monotonic_ns()
        reader = submissions.Readback(interval(30_000_000_000)["deadline_ns"])
        references = {}
        for name in ("stdout", "stderr"):
            path = namespace/name; path.chmod(0o600)
            _, references[name] = reader.observed(path, maximum=0, mode=0o600)

        class CapturedStreamFiles:
            # This is only a physical-file protocol adapter. The public cost
            # entry point refuses it; it is not a measurement/submission cap.
            def ref_bytes(self, ref):
                reader.terminal()
                expected = references.get(Path(ref["path"]).name)
                if runner.encoded(ref) != runner.encoded(expected):
                    raise ValueError("unknown original stream")
                raw, actual = reader.observed(ref["path"], maximum=0, mode=0o600)
                if runner.encoded(actual) != runner.encoded(ref):
                    raise ValueError("changed original stream")
                return raw

        return CapturedStreamFiles(), references, {"returncode": result.returncode,
            "elapsed_ns": ended-started, "terminal_capability_minted": False}

    def test_real_empty_stdout_stderr_remain_physical_originals_with_failed_cost(self):
        cap, references, observation = self.real_empty_streams(code=7)
        reader = costs._Read(interval(30_000_000_000))
        self.assertEqual(observation["returncode"], 7)
        self.assertGreater(observation["elapsed_ns"], 0)
        for name in ("stdout", "stderr"):
            ref = references[name]
            self.assertEqual(ref["bytes"], 0)
            with self.assertRaises(ValueError):
                costs.shared.reference(ref)
            self.assertEqual(reader.raw(cap, ref), b"")
            self.assertEqual(reader.inventory[ref["path"]], ref)
        self.assertFalse(observation["terminal_capability_minted"])
        with self.assertRaisesRegex(ValueError, "actual caller terminal"):
            costs.read_caller_cost(cap, None, expected_request_sha256="a"*64,
                                  arm="ordinary", observer_interval=interval())

    def test_missing_original_empty_stream_is_not_invented_or_recreated(self):
        cap, references, _ = self.real_empty_streams()
        ref = references["stdout"]
        path = Path(ref["path"]); path.unlink()
        reader = costs._Read(interval(30_000_000_000))
        with self.assertRaises((ValueError, OSError)):
            reader.raw(cap, ref)
        path.write_bytes(b""); path.chmod(0o600)
        with self.assertRaises(ValueError):
            reader.raw(cap, ref)

    def test_boolean_or_forged_zero_extent_cannot_substitute_for_an_original(self):
        empty = {"path": str(self.root/"empty"), "bytes": 0, "sha256": sha256(b"").hexdigest(), "mode": 0o600}
        self.assertEqual(costs.reference(empty), empty)
        for changes in ({"bytes": False}, {"bytes": -1}, {"bytes": 0.0}, {"mode": True},
                        {"bytes": (512 << 20)+1}, {"path": "relative"}, {"sha256": "summary"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                costs.reference({**empty, **changes})

    def test_only_explicit_current_cli_can_join_the_original_learner(self):
        plan = {"path": str(self.root/"plan.json"), "sha256": "a"*64}
        executable = str(Path(sys.executable).resolve())
        argv = [executable, "-I", "-B", str(ROOT/runner.SELF), "--plan", plan["path"],
                "--plan-sha256", plan["sha256"], "--cell-id", "neutral-ordinary"]
        request = {"argv": argv, "executable": {"path": executable}, "cwd": str(ROOT)}
        arguments = dict(arm="ordinary", cell_id="neutral-ordinary", plan_reference=plan, study_root=str(ROOT))
        self.assertEqual(costs.command_projection(request, **arguments), runner.SELF)
        variants = [argv + ["--wall-ns", "360000000000"], argv + ["--cell-id", "neutral-ordinary"],
                    argv[:-1]+["other-cell"], argv[:3]+[str(ROOT/submissions.shared.runner.SELF)]+argv[4:],
                    argv+ ["--replace-current-clock"]]
        for changed in variants:
            with self.subTest(argv=changed), self.assertRaises(ValueError):
                costs.command_projection({**request, "argv": changed}, **arguments)

    def test_serialized_terminal_or_old_submission_type_cannot_mint_current_cost_join(self):
        for fake in ({"caller_final_serialization_closed": True}, None, SimpleNamespace(binding={})):
            with self.subTest(type=type(fake).__name__), self.assertRaisesRegex(ValueError, "actual caller terminal"):
                costs.read_caller_cost(fake, None, expected_request_sha256="a"*64, arm="ordinary",
                                       observer_interval=interval())
        with self.assertRaisesRegex(ValueError, "actual current four-submission"):
            costs._target_capability(object.__new__(submissions.shared.ClosedSubmissionSet))
        with self.assertRaisesRegex(ValueError, "actual original caller"):
            costs.CallerCostReadback(None, None, None, "a"*64, "ordinary", interval())

    def test_unqualified_current_parent_is_refused_before_any_terminal_reread(self):
        # An unusable uninitialized measurement object has the exact type but
        # no terminal binding. The broken parent/submission gate must be first.
        cap = object.__new__(costs.boundary.TerminalCallerMeasurement)
        observer = interval()
        broken = object.__new__(submissions.ClosedSubmissionSet)
        broken._binding, broken._broken = {"audit_deadline_ns": observer["deadline_ns"]}, True
        with patch("subprocess.Popen", side_effect=AssertionError("cost join cannot restart")):
            with self.assertRaisesRegex(submissions.UnsettledSubmissions, "already unsettled"):
                costs.read_caller_cost(cap, broken, expected_request_sha256="a"*64,
                                      arm="ordinary", observer_interval=observer)


if __name__ == "__main__":
    unittest.main()
