"""Observe one fixed normal compiler call; emitted machine code remains data."""
from pathlib import Path
import hashlib
import json
import os
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import (
    capture, error_record, json_bytes, parse_json, pin, require_pin, require_source,
    save_json, save_raw, snapshot_paths, snapshot_tree, parent_identity, stamp,
)

INPUTS_PIN = {"bytes":96573,"git_blob":"19566fc8a9a40ccfc51e1555f6674a36d48617ec","sha256":"33bf5c0c9f3ae9336ed00e790bb32ad8dc975e212fec7705c55dffa682e7cbc0"}
PHASES = ('prepare', 'compile', 'inspect')
OBSERVER_FILES = {"INPUTS.json", "DECLARED_INPUTS.json", "prepare_local_inputs.py", "observation_io.py",
                  "component_phase.py", "observe_compiler.py", "HOST_INTERPRETER.json"}


def bound(path):
    raw, observed = capture(path)
    return {"path": str(path), **pin(raw)}, observed


HOST_INTERPRETER_PIN = {"bytes":1650,"git_blob":"3b666a79a6057d5d3931903910a46403edefa2dc","sha256":"7ae4325e7b7dac99c1a7c64bf2893c7bfd46f6e29178cdc73cea450a6b9cbdc6"}
HOST_INTERPRETER_PATH = Path("/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12")


def capture_host_interpreter():
    """Read only the one configured runtime; ordinary project capture is unchanged."""
    declaration_raw, _ = capture(HERE / "HOST_INTERPRETER.json")
    require_pin(declaration_raw, HOST_INTERPRETER_PIN)
    declaration = parse_json(declaration_raw)
    path = Path(sys.executable).resolve(strict=True)
    if path != HOST_INTERPRETER_PATH or str(path) != declaration["path"]:
        raise ValueError("configured interpreter realpath differs")
    parents = parent_identity(path)
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode)
            or before.st_uid != declaration["expected_uid"]
            or before.st_gid != declaration["expected_gid"]
            or before.st_nlink != declaration["expected_nlink"]
            or stat.S_IMODE(before.st_mode) != declaration["expected_mode"]
            or before.st_mode & 0o022
            or before.st_size != declaration["pin"]["bytes"]
            or not 0 < before.st_size <= 64 << 20
            or stamp(before) != declaration["physical"]):
        raise ValueError("fixed host interpreter physical declaration differs")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if stamp(os.fstat(fd)) != stamp(before):
            raise ValueError("host interpreter changed before open")
        chunks, total = [], 0
        while total <= before.st_size:
            chunk = os.read(fd, min(1 << 16, before.st_size + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    raw = b"".join(chunks)
    require_pin(raw, declaration["pin"])
    if (stamp(before) != stamp(after) or stamp(after) != stamp(path.lstat())
            or parents != parent_identity(path)):
        raise ValueError("host interpreter changed during complete observation")
    return {**pin(raw), "mode": stat.S_IMODE(after.st_mode), "physical": stamp(after),
            "parents": parents, "observation_kind": "fixed-configured-host-interpreter",
            "project_input_ownership_exception": False,
            "executed_python_code_attested": False}


def snapshot_frozen(paths):
    # This closed tool lane does not change capture(), snapshot_paths(), or any
    # source/manifest/image input rule. No other nobody-owned path is selected.
    target = str(HOST_INTERPRETER_PATH)
    if sum(str(Path(path)) == target for path in paths) != 1:
        raise ValueError("frozen inventory must contain its one configured interpreter")
    result = snapshot_paths([path for path in paths if str(Path(path)) != target])
    try:
        result["files"][target] = capture_host_interpreter()
    except BaseException as error:
        result["errors"][target] = error_record(error)
    result["files"] = dict(sorted(result["files"].items()))
    return result


def group_exists(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_group(process, seconds):
    deadline = time.monotonic() + seconds
    while group_exists(process.pid):
        process.poll()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(0.01, remaining))
    process.poll()
    return True


def run_stage(phase, out, spec, cap, source, frozen_paths, baseline_source, baseline_frozen):
    row = {"schema": "hepta.current-core.compiler-semantic-process.v1", "phase": phase,
           "budget_seconds": cap, "term_seconds": 3, "kill_seconds": 3,
           "success": False, "target_execution_requested": phase == "compile",
           "installed_entry_requested": False, "historical_descendant_inventory_complete": False}
    process = None
    started = time.monotonic_ns()
    dynamic_paths = [out / "SPEC.json"]
    for key in ("source_requests", "manifest", "component_image", "input", "payload", "reference"):
        if key in spec:
            dynamic_paths.append(Path(spec[key]["path"]))
    dynamic_paths.extend(Path(item["path"]) for item in spec.get("objects", []))
    dynamic_paths.extend(Path(item["path"]) for item in spec.get("observations", {}).values())
    before = None
    try:
        before = snapshot_paths(dynamic_paths)
        save_json(out / "INPUTS_BEFORE.json", before)
        if before["errors"]:
            raise ValueError("phase input capture failed")
        source_before = snapshot_tree(source)
        frozen_before = snapshot_frozen(frozen_paths)
        save_json(out / "SOURCE_BEFORE.json", source_before)
        save_json(out / "FROZEN_BEFORE.json", frozen_before)
        if source_before != baseline_source or frozen_before != baseline_frozen:
            raise ValueError("fixed source or producer bytes/physical identity changed before phase")
        spec_raw, _ = capture(out / "SPEC.json")
        argv = [sys.executable, "-I", "-S", "-B", str(HERE / "component_phase.py"),
                phase, str(out), hashlib.sha256(spec_raw).hexdigest()]
        row["argv"] = argv
        env = {"PATH": os.defpath, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
               "TZ": "UTC", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1"}
        row["child_environment_keys"] = sorted(env)
        with (out / "stdout").open("xb") as stdout, (out / "stderr").open("xb") as stderr:
            process = subprocess.Popen(
                argv, cwd=str(source), env=env, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, start_new_session=True)
            row["pid"] = process.pid
            try:
                row["returncode"] = process.wait(timeout=cap)
                row["timed_out"] = False
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
            row["group_present_after_wait"] = group_exists(process.pid)
    except BaseException as error:
        row["first_exception"] = {**error_record(error), "traceback": traceback.format_exc()}
    finally:
        if process is not None:
            try:
                if group_exists(process.pid):
                    row["term_sent"] = True
                    try:
                        os.killpg(process.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    if not wait_group(process, 3):
                        row["kill_sent"] = True
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        if not wait_group(process, 3):
                            row["cleanup_timeout"] = True
                row["returncode"] = process.poll()
                row["root_reaped"] = process.returncode is not None
                row["group_absent_after_cleanup"] = not group_exists(process.pid)
                try:
                    row["wait_after_reap"] = list(os.waitpid(-process.pid, os.WNOHANG))
                    row["echild_after_reap"] = False
                except ChildProcessError:
                    row["echild_after_reap"] = True
            except BaseException as error:
                row["cleanup_exception"] = error_record(error)
        errors = {}
        # Each independent observation is attempted even if earlier reads fail.
        for label, getter in (
                ("INPUTS_AFTER.json", lambda: snapshot_paths(dynamic_paths)),
                ("SOURCE_AFTER.json", lambda: snapshot_tree(source)),
                ("FROZEN_AFTER.json", lambda: snapshot_frozen(frozen_paths))):
            try:
                value = getter()
                row[label] = pin(json_bytes(value))
                if label == "INPUTS_AFTER.json":
                    row["phase_inputs_unchanged"] = before is not None and before == value and not value["errors"]
                elif label == "SOURCE_AFTER.json":
                    row["source_unchanged"] = value == baseline_source and not value["errors"]
                else:
                    row["frozen_inputs_unchanged"] = value == baseline_frozen and not value["errors"]
                save_json(out / label, value)
            except BaseException as error:
                errors[label] = error_record(error)
        for name in ("stdout", "stderr", "SPEC.json", "CHILD_RESULT.json"):
            try:
                raw, observed = capture(out / name)
                row[name] = observed
                if name == "CHILD_RESULT.json":
                    child = parse_json(raw)
                    expected_calls = 0 if phase in ("prepare", "inspect") else 1
                    row["child_success"] = (child["success"] is True and child["phase"] == phase
                        and child["native_component_calls"] == expected_calls
                        and child["target_executed"] is (phase == "compile")
                        and child["emitted_output_executed"] is False
                        and child["installed_entry_executed"] is False)
                    row["completed_native_component_calls"] = child["native_component_calls"]
                    row["child_target_executed"] = child["target_executed"]
                    row["child_compiler_api_call_attempted"] = child["compiler_api_call_attempted"]
            except BaseException as error:
                errors[name] = error_record(error)
        try:
            outputs = snapshot_tree(out)
            row["output_read_errors"] = outputs["errors"]
            save_json(out / "OUTPUTS.json", outputs)
        except BaseException as error:
            errors["OUTPUTS.json"] = error_record(error)
        row["finally_errors"] = errors
        row["elapsed_ns"] = time.monotonic_ns() - started
        row["success"] = bool(
            row.get("returncode") == 0 and row.get("timed_out") is False
            and "first_exception" not in row and "cleanup_exception" not in row
            and not row.get("cleanup_timeout") and not errors and not row.get("output_read_errors")
            and row.get("root_reaped") is True and row.get("group_present_after_wait") is False
            and row.get("group_absent_after_cleanup") is True and row.get("echild_after_reap") is True
            and row.get("child_success") is True and row.get("phase_inputs_unchanged") is True
            and row.get("source_unchanged") is True and row.get("frozen_inputs_unchanged") is True)
        try:
            save_json(out / "PROCESS.json", row)
        except BaseException as error:
            row["success"] = False
            row["process_write_error"] = error_record(error)
            print(json.dumps({"unwritten_process": row}, sort_keys=True))
    return row


def verify_originals(config):
    """Check retained full-byte identities, not an implementation proof."""
    originals = {}
    build = Path(config['build_root'])
    for relative, expected in config['build']['selected_files'].items():
        raw, observed = capture(build / relative)
        require_pin(raw, expected)
        if observed['mode'] != expected['mode']:
            raise ValueError('original build member mode differs: ' + relative)
        originals[relative] = pin(raw)
    build_review_raw, _ = capture(Path(config['build_readback_path']))
    require_pin(build_review_raw, config['build']['independent_readback']['pin'])
    reference_review_raw, _ = capture(Path(config['reference_readback_path']))
    require_pin(reference_review_raw, config['reference']['prior_data_readback']['pin'])
    reference_review = parse_json(reference_review_raw)
    source_raw, _ = capture(Path(config['source_root']) / config['actual_input']['path'])
    require_pin(source_raw, config['actual_input'])
    reference, _ = capture(Path(config['reference_path']))
    require_pin(reference, config['reference']['expected'])
    if (reference_review['passed'] is not True
            or reference_review['complete_prefix_records'] != 147
            or reference_review['new_product_calls'] != 0
            or reference_review['original_overall_cold_passed'] is not False
            or reference_review['complete_plan_or_cold_qualification_claimed'] is not False
            or reference_review['actual_full_source_and_core_equal_current_939ff'] is not True
            or reference_review['retained_B1_B2_B3_complete_bytes_equal'] is not True
            or reference_review['input_before']['source']['pin'] != pin(source_raw)):
        raise ValueError('retained original reference source relation differs')
    for name in ('B1.flat', 'B2.flat', 'B3.flat'):
        rows = [row for row in reference_review['publications'] if row['name'] == name]
        if (len(rows) != 1 or rows[0]['actual_bytes_equal_retained_file'] is not True
                or {key: rows[0][key] for key in ('bytes', 'sha256', 'git_blob')} != pin(reference)):
            raise ValueError('actual reference output is not the original B-chain output')
    return {'source': pin(source_raw), 'reference': pin(reference),
            'original_build_files': originals, 'complete_build_data_readback': pin(build_review_raw),
            'original_reference_data_readback': pin(reference_review_raw),
            'reference_wire_selected_as_input': False, 'original_overall_cold_passed': False,
            'new_native_calls_by_this_verification': 0,
            'manifest_or_previous_readback_is_general_compiler_proof': False}




def main():
    out = Path("/tmp/hia-current-core-compiler-observation-001")
    out.mkdir(mode=0o700)
    os.umask(0o077)
    result = {"schema": "hepta.current-core.compiler-semantic-observation.v1",
              "status": "FAIL", "success": False, "phases": [],
              "native_calls_requested": 1, "target_execution_requested": True,
              "target_executed": False, "compiler_api_call_attempted": False,
              "emitted_output_executed": False, "installed_entry_executed": False,
              "whole_compiler_qualified": False, "cold_qualification_inherited": False,
              "general_recursive_modules_qualified": False,
              "component_manifest_is_compiler_correctness_proof": False,
              "executed_python_code_attested": False,
              "physical_source_is_complete_repository": False,
              "previous_eight_data_controls_rerun": False,
              "output_root": str(out)}
    started = time.monotonic_ns()
    source = None
    baseline_source = None
    baseline_frozen = None
    frozen_paths = [HERE / "OBSERVER_FILES.json", HERE / "HOST_INTERPRETER.json",
                    Path(sys.executable).resolve()]
    try:
        config_raw, _ = capture(HERE / "INPUTS.json")
        require_pin(config_raw, INPUTS_PIN)
        config = parse_json(config_raw)
        observer_raw, _ = capture(HERE / "OBSERVER_FILES.json")
        observer_manifest = parse_json(observer_raw)
        if (observer_manifest["schema"] != "hepta.current-core.compiler-observer-files.v1"
                or set(observer_manifest["files"]) != OBSERVER_FILES):
            raise ValueError("observer file manifest differs")
        for path, expected in observer_manifest["files"].items():
            full = HERE / path
            raw, _ = capture(full)
            require_pin(raw, expected)
            frozen_paths.append(full)
        result["observer_manifest"] = pin(observer_raw)
        result["inputs_pin"] = INPUTS_PIN
        result["source_commit"] = config["source_commit"]
        result["source_tree"] = config["source_tree"]
        result["limits"] = config["limits"]
        result["environment_recovery"] = config["recovery"]
        if (config["schema"] != "hepta.current-core.compiler-observation-inputs.v1"
                or config["new_native_component_calls"] != 1
                or config["installed_entry_requested"] is not False
                or config["manifest_is_compiler_correctness_proof"] is not False
                or config["limits"] != {
                    "phase_seconds": {"prepare": 60, "compile": 30, "inspect": 60},
                    "term_seconds": 3, "kill_seconds": 3, "input_bytes": 1 << 20,
                    "output_bytes": 1 << 20, "workspace_bytes": 1 << 20,
                    "result_slot_bytes": 16, "result_write_bytes": 8,
                    "output_fill": 165, "result_fill": 165,
                    "expected_abi_status": 0, "compiled_output_executions": 0}):
            raise ValueError("fixed process, ABI, and representation bounds differ")
        if (config["host_declaration_pin"] != HOST_INTERPRETER_PIN
                or config["host_interpreter_path"] != str(HOST_INTERPRETER_PATH)):
            raise ValueError("fixed interpreter binding differs")
        available = os.statvfs(out)
        result["output_available_bytes_before"] = available.f_bavail * available.f_frsize
        if (config["expected_local_new_evidence_budget_bytes"] != 32 << 20
                or result["output_available_bytes_before"] < (32 + 256) << 20):
            raise ValueError("insufficient actual output capacity for bounded evidence and reserve")
        build_root = Path(config["build_root"])
        frozen_paths.extend(build_root / name for name in config["build"]["selected_files"])
        frozen_paths.extend(Path(config[key]) for key in
                            ("build_readback_path", "reference_readback_path", "reference_path"))
        source = Path(config["source_root"])
        baseline_source = snapshot_tree(source)
        save_json(out / "SOURCE_INITIAL.json", baseline_source)
        require_source(baseline_source, config["source_files"])
        original_verification = verify_originals(config)
        save_json(out / "ORIGINAL_INPUT_DATA.json", original_verification)
        baseline_frozen = snapshot_frozen(frozen_paths)
        save_json(out / "FROZEN_INITIAL.json", baseline_frozen)
        if baseline_frozen["errors"]:
            raise ValueError("fixed observer and original input capture failed")
        stage_paths = {}
        for index, phase in enumerate(PHASES):
            stage = out / (str(index).zfill(2) + "-" + phase)
            stage.mkdir(mode=0o700)
            spec = {"schema": "hepta.current-core.compiler-semantic-inputs.v1",
                    "phase": phase, "inputs_pin": INPUTS_PIN}
            if phase == "compile":
                previous = stage_paths["prepare"]
                spec["manifest"] = bound(previous / "compiler.manifest.json")[0]
                spec["manifest_producer"] = {
                    "process": bound(previous / "PROCESS.json")[0],
                    "child_result": bound(previous / "CHILD_RESULT.json")[0]}
                spec["input"] = bound(source / config["actual_input"]["path"])[0]
                spec["payload"] = bound(build_root / "05-link/output.bin")[0]
            elif phase == "inspect":
                previous = stage_paths["compile"]
                spec["reference"] = bound(Path(config["reference_path"]))[0]
                names = ("source.before.bin", "source.after.bin", "output.bin", "workspace.bin",
                         "slots.before.bin", "slots.after.bin", "result.bin", "OBSERVATION.json",
                         "compiled.bin")
                spec["observations"] = {name: bound(previous / name)[0] for name in names}
                spec["observation_producer"] = {
                    "process": bound(previous / "PROCESS.json")[0],
                    "child_result": bound(previous / "CHILD_RESULT.json")[0]}
            save_json(stage / "SPEC.json", spec)
            cap = config["limits"]["phase_seconds"][phase]
            row = run_stage(phase, stage, spec, cap, source, frozen_paths, baseline_source, baseline_frozen)
            result["phases"].append(row)
            stage_paths[phase] = stage
            if phase == "compile":
                # A killed child without a complete observation is unknown, not zero calls.
                result["compiler_api_call_attempted"] = row.get("child_compiler_api_call_attempted")
                if "child_target_executed" in row:
                    result["target_executed"] = row["child_target_executed"]
                else:
                    result["target_executed"] = None if "pid" in row else False
            result["completed_native_component_calls"] = sum(
                item.get("completed_native_component_calls", 0) for item in result["phases"])
            if not row["success"]:
                raise ValueError("first failed phase: " + phase)
        if (result["completed_native_component_calls"] != 1
                or result["target_executed"] is not True
                or result["compiler_api_call_attempted"] is not True):
            raise ValueError("actual completed normal compiler call differs")
        inspect_raw, _ = capture(stage_paths["inspect"] / "CHILD_RESULT.json")
        inspected = parse_json(inspect_raw)
        if (inspected["finite_complete_output_equal_original_B3"] is not True
                or inspected["actual_input"] != {key: config["actual_input"][key]
                                                for key in ("bytes", "sha256", "git_blob")}
                or inspected["actual_output"] != config["reference"]["expected"]):
            raise ValueError("complete finite comparison result differs")
        result["finite_complete_output_equal_original_B3"] = True
        result["dataflow"] = {
            "actual_existing_two_object_build_to_normal_selection": True,
            "complete_original_477114_byte_HIA_source_to_current_compiler": True,
            "reference_wire_selected_as_input": False,
            "complete_650214_byte_original_B3_comparison": True,
            "complete_input_output_tail_slots_result_retained": True,
            "reference_image_executed": False,
            "emitted_machine_code_mapped_or_executed": False,
            "os_entry_or_installed_entry_called": False}
        result["success"] = True
        result["status"] = "FINITE_NORMAL_COMPILATION_OBSERVED"
    except BaseException as error:
        result["first_exception"] = {**error_record(error), "traceback": traceback.format_exc()}
    finally:
        errors = {}
        if source is not None:
            try:
                after = snapshot_tree(source)
                result["source_unchanged"] = baseline_source is not None and after == baseline_source and not after["errors"]
                save_json(out / "SOURCE_FINAL.json", after)
            except BaseException as error:
                errors["SOURCE_FINAL.json"] = error_record(error)
        try:
            after = snapshot_frozen(frozen_paths)
            result["frozen_inputs_unchanged"] = baseline_frozen is not None and after == baseline_frozen and not after["errors"]
            save_json(out / "FROZEN_FINAL.json", after)
        except BaseException as error:
            errors["FROZEN_FINAL.json"] = error_record(error)
        try:
            actual_outputs = snapshot_tree(out)
            result["complete_output_read_errors"] = actual_outputs["errors"]
            save_json(out / "OUTPUT_MANIFEST.json", actual_outputs)
        except BaseException as error:
            errors["OUTPUT_MANIFEST.json"] = error_record(error)
        result["finally_errors"] = errors
        result["wall_ns"] = time.monotonic_ns() - started
        result["success"] = bool(result["success"] and not errors
                                 and not result.get("complete_output_read_errors")
                                 and result.get("source_unchanged") is True
                                 and result.get("frozen_inputs_unchanged") is True)
        if not result["success"]:
            result["status"] = "FAIL"
        try:
            save_json(out / "RESULT.json", result)
        except BaseException as error:
            result["success"] = False
            result["status"] = "FAIL"
            print(json.dumps({"unwritten_result": result, "write_error": error_record(error)}, sort_keys=True))
    print(json.dumps({key: result.get(key) for key in
                      ("status", "success", "completed_native_component_calls",
                       "target_executed", "emitted_output_executed", "source_unchanged",
                       "frozen_inputs_unchanged", "first_exception")}, sort_keys=True))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

