"""Independent source-only trial of the explicit Core reference input view."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import traceback

CANDIDATE = "05945ffd4750606c52d2512cd2d3e9b358a145ae"
TREE = "eed6e57cfc8ef98fa77eefc971c84d9fb8b8f2d6"
BASE = "93dc38752bc4300664d57aee58086a7c6d92fda8"
PINS = {
 "tools/hia_core_reference_source.py": (48064, "29f4ee7426d1fb6a9bd0c883ec467916fface80b002356d0d2508856a170bf25"),
 "tests/test_hia_core_reference_source.py": (24232, "7f3a26faca3ad7ef4e869ee25e03d7eb52fed8e702e5adf894f88ea2d75d025e"),
 ".github/workflows/hia-core.yml": (251500, "a0a08883c95ae364be8bf471d8e97eaf8acbc1caa6e56bd54e35c3180dc0a0aa"),
 "tools/hia_agent_proof_source_history.py": (4000, "96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7"),
 "tests/test_hia_agent_native_proof_contract.py": (25975, "b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb"),
 "tools/run_hia_unittest_gate.py": (2935, "3adb7e277e8b5b6dbfb4b7225c84b6c1b73fa98ff7fe32f34bf01a46c74b7fa4"),
}
ORIGINAL_FOCUSED_IDS = [
    "tests.test_hia_delivery_source9_history.DeliverySource9HistoryTests.test_all_153_whole_sources_replay_both_directions_and_keep_all_original_controls",
    "tests.test_hia_delivery_source9_history.DeliverySource9HistoryTests.test_complete_physical_and_retained_bytes_modes_reviews_and_late_callback_close",
    "tests.test_hia_delivery_source9_history.DeliverySource9HistoryTests.test_every_changed_or_unchanged_input_rejects_drift_omission_modes_and_mixed_old_bytes",
    "tests.test_hia_delivery_source9_history.DeliverySource9HistoryTests.test_explicit_nine_scope_cannot_mix_other_domains_or_omit_complete_inputs",
    "tests.test_hia_delivery_source9_history.DeliverySource9HistoryTests.test_fixed_authority_executing_reader_and_independent_forward_cannot_be_replaced",
    "tests.test_hia_retained_control_reader_successor.RetainedControlReaderSuccessorTests.test_actual_reader_bytes_modes_and_final_callback_remain_bound",
    "tests.test_hia_retained_control_reader_successor.RetainedControlReaderSuccessorTests.test_complete_reader_inverse_and_forward_keep_both_fixed_endpoints",
    "tests.test_hia_retained_control_reader_successor.RetainedControlReaderSuccessorTests.test_relation_mutation_and_old_current_mixed_group_are_refused",
    "tests.test_hia_emission_native.EmissionSourceTests.test_frozen_complete_originals_and_caller_inventory_are_unchanged",
    "tests.test_hia_store_artifact_profile_native.StoreArtifactProfileSourceTests.test_eight_originals_transaction_fixture_inventory_and_exact_generated_source",
    "tests.test_hia_store_transaction_native.StoreTransactionSourceTests.test_complete_unselected_public_originals_and_lazy_empty_refusal",
    "tests.test_hia_store_transaction_native.StoreTransactionSourceTests.test_frozen_original_actual_public_binding_and_generated_source",
    "tests.test_hia_store_transaction_native.StoreTransactionSourceTests.test_independent_VM_original_exception_cleanup_and_GeneratorExit",
    "tests.test_hia_service_bootstrap_caller_admission.ServiceBootstrapCallerAdmissionTests.test_all_terminal_rereads_source_capture_gaps_and_stale_admissions_reject",
    "tests.test_hia_service_bootstrap_caller_admission.ServiceBootstrapCallerAdmissionTests.test_all_three_original_scopes_and_only_the_exact_reviewed_successor",
    "tests.test_hia_service_bootstrap_caller_admission.ServiceBootstrapCallerAdmissionTests.test_every_consumed_input_missing_changed_or_resigned_is_rejected",
    "tests.test_hia_service_bootstrap_caller_readback.ServiceBootstrapCallerReadbackTests.test_all_late_custody_changes_and_nonexact_raw_splices_are_rejected",
    "tests.test_hia_service_bootstrap_caller_readback.ServiceBootstrapCallerReadbackTests.test_all_original_and_current_scopes_without_importing_any_admission_producer",
    "tests.test_hia_service_bootstrap_caller_readback.ServiceBootstrapCallerReadbackTests.test_every_proof_claim_and_source_capture_gap_is_independently_rejected",
    "tests.test_hia_service_bootstrap_caller_readback.ServiceBootstrapCallerReadbackTests.test_missing_changed_and_resigned_sources_cannot_acquire_authority",
    "tests.test_hia_journal_caller_preparation.JournalCallerPreparationSourceTests.test_01_every_original_scope_current_and_literal_sources_keep_the_complete_plan",
    "tests.test_hia_journal_caller_preparation.JournalCallerPreparationSourceTests.test_02_service_current_sources_reject_missing_drift_and_admission_capture_gaps",
    "tests.test_hia_journal_caller_preparation.JournalCallerPreparationSourceTests.test_03_transaction_separate_61_keeps_whole_inventory_and_rejects_every_capture_drift",
    "tests.test_hia_service_read_native.ServiceReadSourceTests.test_full_original_body_inventory_and_generated_profile",
    "tests.test_hia_service_inspection_native.ServiceInspectionSourceTests.test_all_original_only_observations_and_lazy_selector",
    "tests.test_hia_service_inspection_native.ServiceInspectionSourceTests.test_six_independent_VM_complete_original_paths",
    "tests.test_hia_service_inspection_native.ServiceInspectionSourceTests.test_two_complete_original_bodies_inventory_and_generated_profile"
]


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def held(path, maximum=64 << 20):
    path = Path(path).absolute()
    assert ".." not in path.parts
    fds = []
    parents = []
    try:
        fds.append(os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fds[-1])
            parents.append((fds[-1], part, child, os.fstat(child)))
            fds.append(child)
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fds[-1])
        fds.append(fd)
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid() and before.st_nlink == 1
        assert before.st_size <= maximum
        blocks = []
        count = 0
        while True:
            block = os.read(fd, min(1 << 20, maximum + 1 - count))
            if not block:
                break
            blocks.append(block)
            count += len(block)
            assert count <= maximum
        assert count == before.st_size and stamp(os.fstat(fd)) == stamp(before)
        assert stamp(os.stat(path.name, dir_fd=fds[-2], follow_symlinks=False)) == stamp(before)
        for parent, name, child, old in parents:
            for now in (os.fstat(child), os.stat(name, dir_fd=parent, follow_symlinks=False)):
                assert (now.st_dev, now.st_ino, now.st_mode) == (old.st_dev, old.st_ino, old.st_mode)
        return b"".join(blocks), stat.S_IMODE(before.st_mode)
    finally:
        for fd in reversed(fds):
            os.close(fd)


def publish(path, value):
    raw = value if type(value) is bytes else (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert held(path, max(64 << 20, len(raw)))[0] == raw
    return pin(raw)

def git(source, *arguments):
    return subprocess.check_output(["git", "--no-replace-objects", "--no-optional-locks",
                                    "-C", str(source), *arguments], timeout=60)

def launch(output, label, command, source, timeout):
    row = {"argv": list(map(str, command)), "cwd": str(source), "timeout_seconds": timeout,
           "cleanup_seconds": 3, "timed_out": False, "error": None}
    started = time.monotonic()
    deadline = started + timeout
    child = None
    with (output / (label + ".stdout")).open("xb") as stdout, (output / (label + ".stderr")).open("xb") as stderr:
        os.fchmod(stdout.fileno(), 0o600)
        os.fchmod(stderr.fileno(), 0o600)
        try:
            assert time.monotonic() < deadline
            child = subprocess.Popen(row["argv"], cwd=source,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, start_new_session=True)
            row["pid"] = child.pid
            left = deadline - time.monotonic()
            if left <= 0:
                raise subprocess.TimeoutExpired(row["argv"], timeout)
            child.wait(timeout=left)
        except BaseException as error:
            row["timed_out"] = isinstance(error, subprocess.TimeoutExpired)
            row["error"] = {"type": type(error).__name__, "message": str(error)}
        finally:
            if child is not None:
                cleanup_deadline = time.monotonic() + 3
                if child.poll() is None:
                    try:
                        assert os.getpgid(child.pid) == child.pid
                        os.killpg(child.pid, signal.SIGKILL)
                        row["cleanup_signal"] = "SIGKILL"
                    except ProcessLookupError:
                        pass
                try:
                    child.wait(timeout=max(0, cleanup_deadline - time.monotonic()))
                except BaseException as error:
                    row["cleanup_error"] = {"type": type(error).__name__, "message": str(error)}
                row["returncode"] = child.poll()
                row["owned_child_reaped"] = row["returncode"] is not None
                try:
                    os.killpg(child.pid, 0)
                    row["owned_group_absent"] = False
                except ProcessLookupError:
                    row["owned_group_absent"] = True
        stdout.flush()
        stderr.flush()
        os.fsync(stdout.fileno())
        os.fsync(stderr.fileno())
    row["elapsed_seconds"] = time.monotonic() - started
    for suffix in ("stdout", "stderr"):
        row[suffix] = pin(held(output / (label + "." + suffix))[0])
    publish(output / (label + ".command.json"), row)
    return row

def source_pins(source):
    rows = {}
    for name, expected in PINS.items():
        raw, mode = held(source / name)
        assert pin(raw) == {"bytes": expected[0], "sha256": expected[1]}, name
        assert mode == 0o644, name
        if name.endswith(".py"):
            ast.parse(raw, filename=name)
        rows[name] = {**pin(raw), "mode": mode}
    return rows

def main():
    assert sys.dont_write_bytecode and not sys.flags.optimize
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.absolute()
    output = args.output.absolute()
    output.mkdir(mode=0o700)
    started = time.monotonic()
    report = {"schema": "hepta.core-reference-source-probe.v1", "status": "HOLD",
              "candidate": CANDIDATE, "tree": TREE, "base": BASE, "commands": [],
              "original_core_full_suite_executed": False, "original_inspect_step_executed": False,
              "current_product_execution_qualified": False, "whole_native_stack_qualified": False}
    try:
        assert git(source, "rev-parse", "HEAD").decode().strip() == CANDIDATE
        assert git(source, "rev-parse", "HEAD^{tree}").decode().strip() == TREE
        assert not git(source, "status", "--porcelain=v1", "--untracked-files=all")
        before = source_pins(source)
        report["source_pins_before"] = before
        controls = launch(output, "boundary-controls",
            [sys.executable, "-B", "tools/run_hia_unittest_gate.py",
             "tests.test_hia_core_reference_source", "tests.test_hia_agent_proof_source_history"],
             source, 180)
        report["commands"].append(controls)
        raw = held(output / "boundary-controls.stderr")[0]
        matches = re.findall(rb"^Ran ([0-9]+) tests? in ([0-9.]+)s$", raw, re.M)
        report["controls"] = {"expected": 36, "actual": int(matches[-1][0]) if matches else None,
                              "complete_original_stderr": pin(raw)}
        assert controls["returncode"] == 0 and not controls["timed_out"]
        assert controls["owned_child_reaped"] and controls["owned_group_absent"]
        assert report["controls"]["actual"] == 36 and re.search(rb"^OK$", raw, re.M)
        actual = launch(output, "original-proof-related-subset",
            [sys.executable, "-B", "tools/hia_core_reference_source.py",
             "--source", str(source), "--scope", "proof-focused",
             "--output", str(output / "actual-reference")], source, 903)
        report["commands"].append(actual)
        inner_path = output / "actual-reference/report.json"
        if inner_path.is_file():
            inner_raw = held(inner_path)[0]
            inner = json.loads(inner_raw)
            report["reference_report"] = {"pin": pin(inner_raw), "value": inner}
            selected = [row for row in inner.get("commands", []) if row.get("scope") == "proof-focused"]
            if selected and selected[0].get("suite"):
                observed = selected[0]["suite"]["observations"]
                assert len(observed) == 1
                assert observed[0]["planned_test_ids"] == ORIGINAL_FOCUSED_IDS
                assert observed[0]["actual_test_ids"] == ORIGINAL_FOCUSED_IDS
                report["same_original_27_method_ids_in_order"] = True
        else:
            inner = {}
        after = source_pins(source)
        assert before == after and not git(source, "status", "--porcelain=v1", "--untracked-files=all")
        report["source_pins_after"] = after
        report["exact_candidate_source_unchanged"] = True
        if (actual["returncode"] == 0 and not actual["timed_out"]
                and actual["owned_child_reaped"] and actual["owned_group_absent"]
                and inner.get("status") == "CURRENT_PROOF_AND_REVIEWED_REFERENCE_CONTROLS_PASS"
                and inner.get("current_proof_controls_passed") is True
                and inner.get("reviewed_reference_controls_passed") is True
                and inner.get("physical_source_full_readback_identical") is True
                and inner.get("reviewed_source_full_readback_identical") is True
                and not (output / "actual-reference/late-outcome.json").exists()):
            report["status"] = "BOUND_SOURCE_CONTROLS_AND_ORIGINAL_PROOF_SUBSET_PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    report["elapsed_seconds"] = time.monotonic() - started
    report_pin = publish(output / "observer-report.json", report)
    for relative in ("boundary-controls.stdout", "boundary-controls.stderr",
                     "original-proof-related-subset.stdout", "original-proof-related-subset.stderr",
                     "actual-reference/physical-current-proof.stdout",
                     "actual-reference/physical-current-proof.stderr",
                     "actual-reference/original-reference.stdout",
                     "actual-reference/original-reference.stderr"):
        path = output / relative
        if path.is_file():
            raw = held(path)[0]
            print("CORE_REFERENCE_CAPTURE " + json.dumps({"path": relative, **pin(raw),
                "text": raw.decode("utf-8", errors="strict")}, sort_keys=True), flush=True)
    print("CORE_REFERENCE_PROBE_RESULT " + json.dumps(
        {"report_pin": report_pin, "report": report}, sort_keys=True), flush=True)
    return 0 if report["status"] == "BOUND_SOURCE_CONTROLS_AND_ORIGINAL_PROOF_SUBSET_PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
