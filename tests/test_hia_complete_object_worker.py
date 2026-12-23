"""Controls for the private complete-object compiler installation boundary."""
from __future__ import annotations

from contextlib import contextmanager, redirect_stdout
from copy import deepcopy
import errno
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

from experiments.hia_compiler_object_closure import run as fixture
from experiments.hia_compiler_object_closure import build_worker_installation as builder
from hepta import hia_object_compiler_producer as policy
from hepta import hia_agent_worker
from hepta.hia_program_selfhost import SelfhostBuildRejected


def valid_report():
    return {"schema": fixture.SCHEMA, "profile": fixture.PROFILE, "status": "PASS",
        "completed_native_calls": 34, "object_derived_compiler_calls": 11,
        "actual_candidate_flat_compiler_calls": 3, "reference_compiler_calls": 14,
        "native_hia_packer_calls": 6, "original_worker_generated_object_invocations": 0,
        "admitted_object_regenerations": 2, "admitted_flat_regenerations": 3,
        "interrupted_object_regenerations_not_admitted": 1,
        "all_products_reconciled_after_ECHILD": True, "reference_products_used_as_candidates": False,
        "scope": {"public_worker_changed": False, "public_resource_exports_enabled": False,
            "scalar_exports": list(fixture.EXPORTS), "host_services_self_hosted": False,
            "all_input_refinement_proved": False, "production_activated": False,
            "operator_pin_is_correctness_proof": False, "new_public_execution_authority": False,
            "wall_seconds_per_stage": 20, "cpu_seconds_per_stage": 10,
            "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20, "cleanup_seconds": 3},
        "stages": [{"stage": name, "status": "INTERRUPTED_NOT_ADMITTED" if name == "interruption" else "ADMITTED",
            "native_calls": count, "native_calls_reconciled": True} for name, count, _files in fixture.PLAN]}


class CompleteObjectClosureSelectionControls(unittest.TestCase):
    def test_complete_original_roster_is_accepted(self):
        policy.check_closure_counts(valid_report())

    def test_one_successful_stage_cannot_stand_for_full_closure(self):
        value = valid_report()
        value["stages"] = value["stages"][:1]
        with self.assertRaises(SelfhostBuildRejected):
            policy.check_closure_counts(value)

    def test_correct_total_cannot_hide_reordered_or_duplicate_stages(self):
        for mode in ("duplicate", "reorder"):
            with self.subTest(mode=mode):
                value = valid_report()
                if mode == "duplicate":
                    value["stages"][-1] = deepcopy(value["stages"][-2])
                else:
                    value["stages"][0], value["stages"][1] = value["stages"][1], value["stages"][0]
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_closure_counts(value)

    def test_interrupted_output_cannot_become_admitted(self):
        value = valid_report()
        value["stages"][2]["status"] = "ADMITTED"
        with self.assertRaises(SelfhostBuildRejected):
            policy.check_closure_counts(value)

    def test_boolean_cannot_substitute_for_native_count(self):
        value = valid_report()
        value["stages"][0]["native_calls"] = True
        with self.assertRaises(SelfhostBuildRejected):
            policy.check_closure_counts(value)

    def test_extended_budget_or_public_resource_authority_is_rejected(self):
        for field, replacement in (("wall_seconds_per_stage", 21), ("cpu_seconds_per_stage", 11),
                                   ("public_resource_exports_enabled", True), ("new_public_execution_authority", True)):
            with self.subTest(field=field):
                value = valid_report()
                value["scope"][field] = replacement
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_closure_counts(value)

    def test_reference_substitution_claim_is_rejected(self):
        value = valid_report()
        value["reference_products_used_as_candidates"] = True
        with self.assertRaises(SelfhostBuildRejected):
            policy.check_closure_counts(value)

    def test_private_scope_stays_bounded_object_only(self):
        value = policy.scope()
        self.assertEqual(value["primitive_schemas"], ["hepta.hia.program.v8", "hepta.hia.program.v9"])
        self.assertEqual((value["complete_compiler_functions"], value["complete_compiler_blocks"],
                          value["complete_compiler_operations"]), (126, 1520, 8057))
        for key in ("execution_authority", "public_resource_exports_enabled", "arbitrary_object_loading",
                    "host_services_self_hosted", "all_input_refinement_proved", "operator_pin_is_correctness_proof"):
            self.assertIs(value[key], False, key)

    def test_explicit_private_worker_selector_uses_only_operator_pins(self):
        calls = []
        @contextmanager
        def selected(path, pin):
            calls.append((path, pin))
            yield object()
        with mock.patch.object(policy, "complete_object_compiler_scope", selected), \
             mock.patch.object(hia_agent_worker, "_reference_run", return_value=23):
            result = hia_agent_worker.main(["--installation-manifest", "--selfhost-module-profile", policy.WORKER_PROFILE,
                "--selfhost-compiler-manifest", "/private/object-compiler-manifest.json",
                "--selfhost-compiler-sha256", "a" * 64])
        self.assertEqual(result, 23)
        self.assertEqual(calls, [("/private/object-compiler-manifest.json", "a" * 64)])

    def test_private_worker_selector_refuses_other_execution_selection(self):
        with mock.patch.object(policy, "complete_object_compiler_scope") as selected, redirect_stdout(io.StringIO()):
            result = hia_agent_worker.main(["--installation-manifest", "--selfhost-module-profile", policy.WORKER_PROFILE,
                "--selfhost-compiler-manifest", "/private/object-compiler-manifest.json",
                "--selfhost-compiler-sha256", "a" * 64,
                "--selfhost-delivery-profile", "selfhost-scalar-shared-v1"])
        self.assertEqual(result, 2)
        selected.assert_not_called()

    def test_new_producer_inherits_v9_core_and_resource_export_refusal(self):
        from tools.hia_word_memory_cases import owned_program
        from hepta.hia_program import verify_program, HIAProgramRejected
        program = owned_program()
        checked = policy.CompleteObjectProducer.require_core(verify_program(program))
        self.assertEqual(checked.as_dict()["schema"], "hepta.hia.program.v9")
        from hepta.hia_agent_assembly import assemble_program
        complete = assemble_program((policy.ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()).as_dict()
        self.assertEqual(len(complete["functions"]), 126)
        complete["exports"] = ["f0"]
        with self.assertRaisesRegex(HIAProgramRejected, "public exports cannot carry resource descriptors"):
            verify_program(complete)


class ReadonlyStageReconciliationControls(unittest.TestCase):
    def exercise(self, *, publish=False, wrong_product=False):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            image, source, product = b"image", b"source", b"data"
            row = {"name": "compile-packer", "core_u32": 4, "C_status": 0,
                "native_started_ns": 1, "native_finished_ns": 2,
                "output_storage": "owned-cfg-compile-packer-output.bin",
                "workspace_storage": "owned-cfg-compile-packer-workspace.bin"}
            before = {"name": row["name"], "source_sha256": policy.digest(source), "source_bytes": len(source),
                "image_sha256": policy.digest(image), "output_bytes": 4, "workspace_bytes": 8,
                "output_initial_sha256": policy.digest(b"\xa5" * 4),
                "workspace_initial_sha256": policy.digest(bytes(8)), "slot_abi": False}
            raw_files = {"case-compile-packer.source.bin": source,
                "invoke-compile-packer.request.json": policy.wire(before),
                "invoke-compile-packer.observation.json": policy.wire(row),
                row["output_storage"]: b"\xa7" * 16 + product + b"z" * 16,
                row["workspace_storage"]: b"\xa7" * 16 + bytes(8) + b"z" * 16}
            if not publish:
                raw_files["packer.image.bin"] = b"evil" if wrong_product else product
            for name, raw in raw_files.items():
                (folder / name).write_bytes(raw)
            class Captures:
                def take(self, path, pin=None, maximum=1 << 20):
                    raw = path.read_bytes()
                    if len(raw) > maximum:
                        raise ValueError("test input over bound")
                    return raw
            native = {"schema": fixture.SCHEMA, "profile": fixture.PROFILE, "stage": "packer",
                "native_calls": 1, "products": {"packer.image.bin": row["name"]}, "observations": [row]}
            real_save = fixture.save
            with mock.patch.object(fixture, "expected_invocations",
                    return_value=([(row["name"], image, source, 4, 8, "positive")], native["products"])), \
                 mock.patch.object(fixture, "save", wraps=real_save) as save:
                result = fixture.reconcile_stage(folder, native, "packer", {}, {},
                    SimpleNamespace(reconcile_calls=mock.Mock()),
                    SimpleNamespace(check_classic_call=mock.Mock()), object(), Captures(), publish_products=publish)
                self.assertEqual((folder / "packer.image.bin").read_bytes(), product)
                self.assertEqual(save.call_count, 1 if publish else 0)
                return result

    def test_readonly_reconciliation_does_not_republish_products(self):
        self.exercise()

    def test_readonly_reconciliation_rejects_wrong_retained_product(self):
        with self.assertRaisesRegex(ValueError, "retained product differs"):
            self.exercise(wrong_product=True)

    def test_original_default_publication_behavior_remains(self):
        self.exercise(publish=True)


@unittest.skipUnless(sys.platform == "linux" and hasattr(os, "O_NOFOLLOW"), "original Linux descriptor boundary")
class CompleteObjectPublicationControls(unittest.TestCase):
    def fixtures(self, output):
        source = {"files": {name: {"bytes": 1, "sha256": "a" * 64} for name in policy.module.LEGACY_SOURCES}}
        files = {name: b"retained" for name in policy.FILES}
        files["source-map.json"] = policy.wire(source)
        baseline = SimpleNamespace(base_path=output / "old" / "compiler-manifest.json", sha256="b" * 64)
        return files, {"source": {"head": "c" * 40}}, baseline

    def run_publish(self, output, check=lambda: None):
        files, lineage, baseline = self.fixtures(output)
        selected = SimpleNamespace(lineage=lineage, identity=lambda: {"test_identity": "private"})
        with mock.patch("hepta.hia_program_selfhost.manifest_value",
                        return_value={"test": "manifest is separately bound by production selection"}), \
             mock.patch.object(policy, "CompleteObjectSelection", return_value=selected), \
             mock.patch.object(policy, "check_controller_binding", return_value={}):
            return builder.publish(output, files, lineage, baseline, output / "old-closure", "d" * 64,
                                   output / "old-worker" / "report.json", "e" * 64, {}, check)

    def test_complete_manifest_is_published_after_all_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "output"
            output.mkdir()
            result = self.run_publish(output)
            manifest = Path(result["path"])
            self.assertEqual(policy.digest(manifest.read_bytes()), result["sha256"])
            self.assertEqual(set(json.loads(manifest.read_bytes())["files"]), set(policy.FILES))
            self.assertFalse((manifest.parent / ".object-manifest.pending").exists())

    def test_final_directory_fsync_failure_withdraws_own_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "output"
            output.mkdir()
            original, failed = os.fsync, False
            def fsync(fd):
                nonlocal failed
                if not failed and stat.S_ISDIR(os.fstat(fd).st_mode):
                    failed = True
                    raise OSError(errno.EIO, "injected final directory failure")
                return original(fd)
            with mock.patch.object(os, "fsync", side_effect=fsync):
                with self.assertRaises(OSError):
                    self.run_publish(output)
            self.assertTrue(failed)
            self.assertFalse((output / "installation-files" / policy.MANIFEST_NAME).exists())

    def test_parent_directory_fsync_failure_withdraws_own_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "output"
            output.mkdir()
            inode = output.stat().st_ino
            original, failed = os.fsync, False
            def fsync(fd):
                nonlocal failed
                if not failed and stat.S_ISDIR(os.fstat(fd).st_mode) and os.fstat(fd).st_ino == inode:
                    failed = True
                    raise OSError(errno.EIO, "injected final parent failure")
                return original(fd)
            with mock.patch.object(os, "fsync", side_effect=fsync):
                with self.assertRaises(OSError):
                    self.run_publish(output)
            self.assertTrue(failed)
            self.assertFalse((output / "installation-files" / policy.MANIFEST_NAME).exists())

    def test_output_rebinding_before_or_after_marker_cannot_report_success(self):
        for at in (1, 2):
            with self.subTest(check=at), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary) / "output"
                displaced = Path(temporary) / "displaced"
                output.mkdir()
                calls = 0
                def check():
                    nonlocal calls
                    calls += 1
                    if calls == at:
                        output.rename(displaced)
                        output.mkdir()
                with self.assertRaises(SelfhostBuildRejected):
                    self.run_publish(output, check)
                self.assertFalse((output / "installation-files" / policy.MANIFEST_NAME).exists())
                self.assertFalse((displaced / "installation-files" / policy.MANIFEST_NAME).exists())



class CompleteObjectControllerCustodyControls(unittest.TestCase):
    def fixture(self, output):
        files = {name: ("retained:" + name).encode() for name in policy.FILES}
        native_owner = {"test": "the native owner is separately reconciled by check_native_build",
                        "parent_pid": os.getpid() + 1}
        files["build-observations.json"] = policy.wire({"owner": native_owner})
        lineage = {"source": {"root": str(output / "source"), "head": "c" * 40},
            "closure_directory": str(output / "old-closure"),
            "worker_report": str(output / "old-worker" / "report.json"), "worker_report_sha256": "e" * 64}
        files["build-request.json"] = policy.wire({"baseline_manifest": str(output / "old" / "module-manifest.json"),
                                                  "baseline_manifest_sha256": "b" * 64})
        prepared = builder.stage_files(output, files, lambda: None)
        owner = {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0, "supervisor_returncode": 0,
            "timed_out": False, "exit_observed_before_deadline": True, "qualification_seconds": 180,
            "cleanup_seconds": 3, "event_overflow": False, "interrupted_signals": [],
            "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                        "remaining_direct_children": [], "errors": []}}
        from tools import hia_selfhost_process_owner as process_owner
        implementation = policy.digest((policy.ROOT / "tools/hia_selfhost_process_owner.py").read_bytes())
        command = [sys.executable, "-I", "-S", "-B",
            str(policy.ROOT / "experiments/hia_compiler_object_closure/build_worker_installation.py"),
            "--expected-head", "c" * 40, "--module-manifest", str(output / "old" / "module-manifest.json"),
            "--module-manifest-sha256", "b" * 64, "--closure-root", lineage["closure_directory"],
            "--closure-result-sha256", "d" * 64, "--worker-report", lineage["worker_report"],
            "--worker-report-sha256", "e" * 64, "--output", str(output), "--controller"]
        lineage["closure_result_sha256"] = "d" * 64
        request = {"schema": process_owner.SCHEMA, "command": command, "cwd": str(output),
            "env": builder.generation.CLEAN_ENV, "stdout_path": str(output / "controller.stdout.raw"),
            "stderr_path": str(output / "controller.stderr.raw"), "receipt_path": str(output / "controller-owner.json"),
            "parent_pid": os.getpid(), "started_ns": 1000000, "deadline_ns": 180001000000,
            "qualification_seconds": 180, "cleanup_seconds": 3, "implementation_sha256": implementation}
        request_raw = process_owner.wire(request)
        (output / "controller-owner.json.request.json").write_bytes(request_raw)
        owner.update(schema=process_owner.SCHEMA, request_sha256=policy.digest(request_raw),
                     implementation_sha256=implementation, parent_pid=os.getpid(), qualification_started=True,
                     qualification_pid=native_owner["parent_pid"])
        raw_owner = policy.wire({k: v for k, v in owner.items() if k != "supervisor_returncode"})
        (output / "controller-owner.json").write_bytes(raw_owner)
        owner["receipt_sha256"] = policy.digest(raw_owner)
        (output / "controller.stderr.raw").write_bytes(b"")
        report = {"schema": policy.BUILD_SCHEMA, "profile": policy.PROFILE,
            "status": "COMPLETE_OBJECT_COMPILER_WORKER_INSTALLATION_PREPARED", "native_calls": 3,
            "production_activated": False, "public_resource_exports_enabled": False,
            "owner": native_owner, "lineage": lineage,
            "original_owned_storage_reconciled_after_ECHILD": True, "installed": False,
            "prepared_files": prepared}
        raw_report = policy.wire(report)
        (output / "report.json").write_bytes(raw_report)
        binding = {"directory": str(output), "owner": owner, "report_sha256": policy.digest(raw_report)}
        return files, lineage, binding, report

    def test_controller_staging_never_creates_a_selectable_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            files, lineage, binding, report = self.fixture(output)
            self.assertEqual(set(report["prepared_files"]), set(policy.FILES))
            self.assertFalse((output / "installation-files").exists())
            captures = policy.Captures()
            self.assertEqual(policy.check_controller_binding(files, lineage, binding, captures), report)
            captures.recheck()

    def test_cancelled_timed_out_late_or_unreaped_controller_cannot_start_publication(self):
        failures = ({"status": "QUALIFICATION_FAILED", "returncode": -15, "supervisor_returncode": 1},
                    {"timed_out": True}, {"exit_observed_before_deadline": False},
                    {"cleanup": {"complete": False, "observed_echild": False, "leader_reaped": True,
                                 "remaining_direct_children": [], "errors": []}})
        for failure in failures:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary)
                _files, _lineage, binding, _report = self.fixture(output)
                owner = deepcopy(binding["owner"])
                owner.update(failure)
                with mock.patch.object(builder, "publish") as publish, \
                     mock.patch.object(policy.module, "_read") as read:
                    with self.assertRaisesRegex(ValueError, "original process budget"):
                        builder.finish_publication(SimpleNamespace(output=output, interrupt_after_native=False), owner)
                    publish.assert_not_called()
                    read.assert_not_called()
                self.assertFalse((output / "installation-files").exists())

    def test_completed_controller_cannot_relabel_partial_or_already_published_report(self):
        for failure in ({"native_calls": 2}, {"native_calls": True}, {"installed": True},
                        {"status": "COMPLETE_OBJECT_COMPILER_WORKER_INSTALLATION_PUBLISHED"},
                        {"prepared_files": {}}):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary)
                files, lineage, binding, report = self.fixture(output)
                report.update(failure)
                raw = policy.wire(report)
                (output / "report.json").write_bytes(raw)
                binding["report_sha256"] = policy.digest(raw)
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_controller_binding(files, lineage, binding, policy.Captures())
                self.assertFalse((output / "installation-files").exists())

    def test_completed_controller_original_owner_and_prepared_bytes_remain_bound(self):
        for changed in ("controller-owner.json", "prepared-files/hia-core-json"):
            with self.subTest(file=changed), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary)
                files, lineage, binding, _report = self.fixture(output)
                target = output / changed
                target.write_bytes(target.read_bytes() + b"changed")
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_controller_binding(files, lineage, binding, policy.Captures())

    def test_original_controller_request_is_required_not_just_a_completed_receipt(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            files, lineage, binding, _report = self.fixture(output)
            (output / "controller-owner.json.request.json").unlink()
            with self.assertRaises((ValueError, OSError)):
                policy.check_controller_binding(files, lineage, binding, policy.Captures())
            self.assertFalse((output / "installation-files").exists())

    def test_another_self_consistent_completed_invocation_cannot_replace_controller(self):
        from tools import hia_selfhost_process_owner as process_owner
        for changed in ("command", "cwd", "env", "stdout_path", "deadline_ns", "implementation_sha256", "qualification_pid"):
            with self.subTest(field=changed), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary)
                files, lineage, binding, _report = self.fixture(output)
                path = output / "controller-owner.json.request.json"
                request = json.loads(path.read_bytes())
                if changed == "qualification_pid":
                    binding["owner"][changed] += 1
                elif changed == "command":
                    request[changed] = [sys.executable, "-c", "pass"]
                elif changed == "env":
                    request[changed] = {**request[changed], "HIA_ALTERNATE": "true"}
                elif changed == "deadline_ns":
                    request[changed] += 1
                else:
                    request[changed] = "0" * 64 if changed == "implementation_sha256" else str(output / "other")
                raw = process_owner.wire(request)
                path.write_bytes(raw)
                binding["owner"]["request_sha256"] = policy.digest(raw)
                if changed == "implementation_sha256":
                    binding["owner"][changed] = request[changed]
                owner_raw = policy.wire({k: v for k, v in binding["owner"].items()
                    if k not in ("receipt_sha256", "supervisor_returncode")})
                (output / "controller-owner.json").write_bytes(owner_raw)
                binding["owner"]["receipt_sha256"] = policy.digest(owner_raw)
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_controller_binding(files, lineage, binding, policy.Captures())
                self.assertFalse((output / "installation-files").exists())

    def test_boolean_or_float_owner_pid_cannot_match_integer_request_pid(self):
        from tools import hia_selfhost_process_owner as process_owner
        for owner_pid in (True, 1.0):
            with self.subTest(owner_pid=owner_pid), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary)
                files, lineage, binding, _report = self.fixture(output)
                path = output / "controller-owner.json.request.json"
                request = json.loads(path.read_bytes())
                request["parent_pid"] = 1
                raw = process_owner.wire(request)
                path.write_bytes(raw)
                binding["owner"].update(parent_pid=owner_pid, request_sha256=policy.digest(raw))
                owner_raw = policy.wire({k: v for k, v in binding["owner"].items()
                    if k not in ("receipt_sha256", "supervisor_returncode")})
                (output / "controller-owner.json").write_bytes(owner_raw)
                binding["owner"]["receipt_sha256"] = policy.digest(owner_raw)
                with self.assertRaises(SelfhostBuildRejected):
                    policy.check_controller_binding(files, lineage, binding, policy.Captures())
                self.assertFalse((output / "installation-files").exists())

    def test_same_bytes_replacement_of_original_controller_receipt_is_stale(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            files, lineage, binding, _report = self.fixture(output)
            captures = policy.Captures()
            policy.check_controller_binding(files, lineage, binding, captures)
            target = output / "controller-owner.json"
            replacement = output / "replacement"
            replacement.write_bytes(target.read_bytes())
            replacement.replace(target)
            with self.assertRaises(ValueError):
                captures.recheck()


class CompleteObjectWorkerOwnerControls(unittest.TestCase):
    @staticmethod
    def completed_owner():
        return {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
            "supervisor_returncode": 0, "timed_out": False,
            "exit_observed_before_deadline": True, "qualification_seconds": 45,
            "cleanup_seconds": 3, "event_overflow": False, "interrupted_signals": [],
            "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                        "remaining_direct_children": [], "errors": []}}

    def run_first_owned_call(self, owner, expected_error, message=None):
        from experiments.hia_compiler_object_closure import run_object_worker_qualification as observer
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "observation"
            def owned(_command, **kwargs):
                # An invalid response must not obscure an earlier owner HOLD.
                kwargs["stdout_path"].write_bytes(b"not a worker JSON response")
                kwargs["stderr_path"].write_bytes(b"")
                return deepcopy(owner)
            with mock.patch.object(policy, "CompleteObjectSelection"), \
                 mock.patch.object(policy, "capture_sources", return_value=(b"{}", ())), \
                 mock.patch.object(observer, "run_owned", side_effect=owned) as run_owned, \
                 redirect_stdout(io.StringIO()):
                context = (self.assertRaisesRegex(expected_error, message) if message
                           else self.assertRaises(expected_error))
                with context:
                    observer.run(Path(temporary) / policy.MANIFEST_NAME, "a" * 64, output)
                run_owned.assert_called_once()
            report = json.loads((output / "report.json").read_bytes())
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(len(report["worker_calls"]), 1)
            self.assertEqual(report["worker_calls"][0]["owner"], owner)

    def test_worker_owner_hold_is_rejected_before_consuming_response(self):
        failures = ({"status": "OWNER_EXIT_MISMATCH_HOLD", "supervisor_returncode": 1},
                    {"status": "QUALIFICATION_FAILED"}, {"supervisor_returncode": True},
                    {"qualification_seconds": 46}, {"cleanup_seconds": 4},
                    {"event_overflow": True}, {"interrupted_signals": [15]})
        for failure in failures:
            with self.subTest(failure=failure):
                owner = self.completed_owner()
                owner.update(failure)
                self.run_first_owned_call(owner, ValueError, "original process budget")

    def test_complete_worker_owner_still_requires_a_valid_response(self):
        self.run_first_owned_call(self.completed_owner(), json.JSONDecodeError)


class CompleteObjectMCPProfileControls(unittest.TestCase):
    def fixture(self):
        from experiments.hia_compiler_modules_v9_worker import run_mcp_qualification as mcp
        composition = {"schema": policy.SCHEMA, "profile": policy.PROFILE,
            "manifest_sha256": "f" * 64, "source_map_sha256": "a" * 64,
            "compiler_source_sha256": policy.module.SOURCE_SHA,
            "baseline_module_manifest_sha256": "b" * 64, "qualification": "development",
            "scope": policy.scope(), "complete_object_lineage":
                {"construction_native_calls": 34, "selected_image_sha256": policy.OBJECT_IMAGE_SHA}}
        producer = {"module_installation": composition, "compiler_cold_report_sha256": None,
                    "compiler_provenance": {"compiler_sha256": policy.OBJECT_IMAGE_SHA}}
        compiler = {"backend": "hia-selfhost", "producer": producer}
        backend = {"producer": producer, "output_kinds": ["object"],
            "core_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
            **{name: False for name in ("evaluate_supported", "adopt_supported", "rollback_supported",
                                      "slot_status_supported", "slot_invocation_supported")}}
        session = SimpleNamespace(manifest={"profile_manifests": {"compiler": "compiler", "backend": "backend"}},
            read_json=lambda ref: {"compiler": compiler, "backend": backend}[ref])
        return mcp, session, composition, producer

    def test_current_mcp_profile_binds_the_actual_complete_object_image(self):
        mcp, session, composition, producer = self.fixture()
        observed = mcp.selected_profile(session, policy.module, "f" * 64, object_composition=composition)
        self.assertEqual(observed["producer"], producer)

    def test_current_mcp_profile_cannot_claim_extra_execution_authority(self):
        mcp, session, composition, _producer = self.fixture()
        composition["scope"]["execution_authority"] = True
        with self.assertRaises(RuntimeError):
            mcp.selected_profile(session, policy.module, "f" * 64, object_composition=composition)

    def test_current_mcp_profile_rejects_a_reference_compiler_substitution(self):
        mcp, session, composition, producer = self.fixture()
        producer["compiler_provenance"]["compiler_sha256"] = policy.module.COLD_IMAGE_SHA
        with self.assertRaises(RuntimeError):
            mcp.selected_profile(session, policy.module, "f" * 64, object_composition=composition)

    def test_current_mcp_profile_is_exclusive_with_m3_or_native_core(self):
        mcp, session, composition, _producer = self.fixture()
        for fields in ({"generation": {}}, {"composition": {}}, {"generation_core": True}):
            with self.subTest(fields=fields), self.assertRaises(RuntimeError):
                mcp.selected_profile(session, policy.module, "f" * 64, object_composition=composition, **fields)

if __name__ == "__main__":
    unittest.main()
