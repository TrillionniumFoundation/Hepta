"""Observe the complete 8724-operation compiler on one valid full HIA input."""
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

INPUTS_PIN = {"bytes":197165,"git_blob":"b4e734800704a4e1d4ad8ff357e7ea1f96fe73a2","sha256":"09a39e42cdebdcb3371e6760556ca830cef45027d1e6ba178e8bed77d8ea6b69"}
PHASES = ('prepare', 'compile', 'inspect')
OBSERVER_FILES = {"INPUTS.json", "DECLARED_INPUTS.json", "prepare_local_inputs.py", "observation_io.py",
                  "component_phase.py", "observe_compiler.py", "HOST_INTERPRETER.json"}


def bound(path):
    raw, observed = capture(path)
    return {"path": str(path), **pin(raw)}, observed


HOST_INTERPRETER_PIN = {"bytes":966,"git_blob":"00e6bc8435cd1b21694556b1738a1787dd8d5c19","sha256":"c61a85ef2348ae84e031298a26165bf77d3d402a8522e48665386ebf690f8231"}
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
    for key in ("source_requests", "manifest", "component_image", "input", "payload", "reference", "reference_workspace"):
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
    """Reconstruct the selected finite reference from actual retained streams."""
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
    build_review = parse_json(build_review_raw)
    if (build_review['status'] != 'COMPLETE_ORIGINAL_DATA_READBACK_PASS'
            or build_review['component_result'] != originals['RESULT.json']
            or build_review['original_phases'] != 7 or build_review['original_component_calls'] != 5
            or build_review['complete_source_files'] != 170
            or build_review['image'] != config['expected_build_image']
            or build_review['native_calls_run'] != 0 or build_review['project_imported'] is not False
            or build_review['complete_object_text_with_only_real_relocations_matches_final_image'] is not True
            or build_review['normal_component_production_or_cold_qualification_claimed'] is not False
            or build_review['source_relation']['functions'] != 128
            or build_review['source_relation']['blocks'] != 1527
            or build_review['source_relation']['operations'] != 8724
            or build_review['source_relation']['all_1017_external_relocations_in_exact_source_call_order'] is not True):
        raise ValueError('actual isolated two-object construction data relation differs')
    reference_review_raw, _ = capture(Path(config['reference_readback_path']))
    require_pin(reference_review_raw, config['reference']['prior_data_readback']['pin'])
    reference_review = parse_json(reference_review_raw)
    source_raw, _ = capture(Path(config['source_root']) / config['actual_input']['path'])
    require_pin(source_raw, config['actual_input'])
    predecessor_source, _ = capture(Path(config['source_root']) / config['predecessor_input']['path'])
    require_pin(predecessor_source, config['predecessor_input'])
    predecessor_compiler, _ = capture(Path(config['predecessor_compiler_path']))
    require_pin(predecessor_compiler, config['reference']['predecessor_expected'])
    reference, _ = capture(Path(config['reference_path']))
    require_pin(reference, config['reference']['expected'])
    workspace, _ = capture(Path(config['reference_workspace_path']))
    require_pin(workspace, config['reference']['expected_workspace'])
    if (reference_review['passed'] is not True
            or reference_review['complete_prefix_records'] != 147
            or reference_review['new_product_calls'] != 0
            or reference_review['original_overall_cold_passed'] is not False
            or reference_review['complete_plan_or_cold_qualification_claimed'] is not False
            or reference_review['actual_full_source_and_core_equal_current_939ff'] is not True
            or reference_review['retained_B1_B2_B3_complete_bytes_equal'] is not True
            or reference_review['input_before']['source']['pin'] != pin(predecessor_source)):
        raise ValueError('retained predecessor reference source relation differs')
    for name in ('B1.flat', 'B2.flat', 'B3.flat'):
        rows = [row for row in reference_review['publications'] if row['name'] == name]
        if (len(rows) != 1 or rows[0]['actual_bytes_equal_retained_file'] is not True
                or {key: rows[0][key] for key in ('bytes', 'sha256', 'git_blob')} != pin(predecessor_compiler)):
            raise ValueError('predecessor compiler is not the original B-chain output')
    previous = {}
    for label, expected in config['monolithic_originals'].items():
        raw, observed = capture(Path(expected['path']))
        require_pin(raw, expected)
        if observed['mode'] != expected['mode']:
            raise ValueError('retained finite reference member mode differs: ' + label)
        previous[label] = raw
    phase = parse_json(previous['phase'])
    outer = parse_json(previous['outer'])
    review = parse_json(previous['readback'])
    if (phase['schema'] != 'hepta.private-header-word.ordinary-compiler-phase.v1'
            or phase['status'] != 'ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS'
            or phase['whole_cold_qualified'] is not False
            or phase['default_enabled'] is not False
            or phase['performance_claimed'] is not False
            or outer['phase_result'] != pin(previous['phase'])
            or outer['status'] != 'ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS'
            or outer['complete_input_bytes_and_physical_identity_unchanged'] is not True
            or outer['installed_entry_execution'] is not False
            or review['status'] != 'COMPLETE_ORIGINAL_READBACK_PASS'
            or review['phase'] != pin(previous['phase']) or review['outer'] != pin(previous['outer'])
            or review['native_calls_observed'] != 4 or review['reader_product_calls'] != 0
            or review['project_imports'] != 0 or review['whole_cold_qualified'] is not False):
        raise ValueError('retained monolithic finite observations differ')
    owner = outer['owner']
    if (owner['qualification_seconds'] != 180 or owner['cleanup_seconds'] != 3
            or owner['returncode'] != 0 or owner['timed_out'] is not False
            or owner['cleanup']['complete'] is not True
            or owner['cleanup']['observed_echild'] is not True
            or owner['cleanup']['remaining_direct_children'] != []):
        raise ValueError('retained finite reference owner did not complete')
    labels = ['01-reference-original', '02-reference-candidate', '03-candidate-original', '04-candidate-candidate']
    if [row['label'] for row in phase['calls']] != labels:
        raise ValueError('retained four-call finite reference sequence differs')
    cases = {'original': 0, 'candidate': 1}
    index = cases[config['case']]
    row = phase['calls'][index]
    call = parse_json(previous['call_result'])
    semantics = parse_json(previous['call_semantics'])
    if row != {**call, 'compiler_semantics': semantics}:
        raise ValueError('reference producer process and complete semantic receipt differ')
    if (call['label'] != labels[index] or call['returncode'] != 0 or call['timed_out'] is not False
            or call['timeout_seconds'] != 20 or call['term_seconds'] != 3 or call['kill_seconds'] != 3
            or call['root_reaped'] is not True or call['group_present_after_wait'] is not False
            or call['group_present_after_cleanup'] is not False or call['observation_error'] != {}
            or call['stdin'] != pin(previous['stdin']) or call['stdout'] != pin(previous['stdout'])
            or call['stderr'] != pin(previous['stderr']) or previous['stderr'] != b''):
        raise ValueError('selected original normal compiler call did not complete')
    expected_frame = (b'HIAOBS02' + struct.pack('<6Q', len(predecessor_compiler), len(source_raw),
                      1 << 20, 1 << 20, 0, (1 << 64) - 1) + predecessor_compiler + source_raw)
    if previous['stdin'] != expected_frame:
        raise ValueError('reference call did not receive this complete HIA and predecessor compiler')
    response = previous['stdout']
    if (len(response) != 24 + len(source_raw) + 2 * (1 << 20)
            or response[:8] != b'HIAOBR02'):
        raise ValueError('complete original response extent or header differs')
    returned, elapsed = struct.unpack_from('<QQ', response, 8)
    offset = 24 + len(source_raw)
    full_output = response[offset:offset + (1 << 20)]
    full_workspace = response[offset + (1 << 20):]
    if (returned != len(reference) or response[24:offset] != source_raw
            or full_output != reference + b'\xa5' * ((1 << 20) - len(reference))
            or full_output != previous['output']
            or full_workspace != workspace or workspace != previous['workspace']
            or len(workspace) != 1 << 20):
        raise ValueError('complete original source, output or workspace differs from bound reference')
    if (semantics['compiler'] != pin(predecessor_compiler)
            or semantics['source'] != pin(source_raw) or semantics['frame'] != pin(previous['stdin'])
            or semantics['stdout'] != pin(response) or semantics['produced_image'] != pin(reference)
            or semantics['full_output'] != pin(full_output) or semantics['full_workspace'] != pin(workspace)
            or semantics['abi_status'] != 0 or semantics['return_u64'] != returned
            or semantics['native_elapsed_ns'] != elapsed or semantics['elapsed_exact_byte_range'] != [16, 24]
            or semantics['workspace_fill'] != 0 or semantics['normal_wall_seconds'] != 20
            or semantics['shared_output'] is not False or semantics['complete_source_unchanged'] is not True
            or phase['original_compiler'] != pin(predecessor_compiler)):
        raise ValueError('reference semantic fields do not describe the complete original stream')
    if index == 0:
        if source_raw != predecessor_source or reference != predecessor_compiler:
            raise ValueError('original finite case is not the complete predecessor fixed-point input/output')
    elif (phase['candidate_compiler_producer_call'] != labels[index]
            or phase['candidate_compiler'] != pin(reference)):
        raise ValueError('candidate finite reference is not the actual retained producer output')
    return {'source': pin(source_raw), 'reference': pin(reference), 'workspace': pin(workspace),
            'predecessor_source': pin(predecessor_source), 'predecessor_compiler': pin(predecessor_compiler),
            'original_build_files': originals, 'complete_build_data_readback': pin(build_review_raw),
            'original_predecessor_data_readback': pin(reference_review_raw),
            'original_monolithic_phase': pin(previous['phase']), 'selected_reference_call': labels[index],
            'complete_HIAOBS02_request_and_HIAOBR02_reply_reconstructed': True,
            'reference_wire_selected_as_input': False, 'original_overall_cold_passed': False,
            'new_native_calls_by_this_verification': 0,
            'manifest_or_previous_readback_is_general_compiler_proof': False}




def main():
    out = Path("/tmp/hia-generic-budgeted-core-001/inline-ordinary-v1/candidate/attempt001")
    out.mkdir(mode=0o700)
    os.umask(0o077)
    result = {"schema": "hepta.audit.generic-inline.compiler-semantic-observation.v1",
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
              "normal_component_production_created": False,
              "normal_compiler_selection_consumed": False,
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
        if (observer_manifest["schema"] != "hepta.audit.generic-inline.compiler-observer-files.v1"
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
        if (config["schema"] != "hepta.audit.generic-inline.compiler-observation-inputs.v1"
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
                            ("build_readback_path", "reference_readback_path", "reference_path",
                             "predecessor_compiler_path", "reference_workspace_path"))
        frozen_paths.extend(Path(row["path"]) for row in config["monolithic_originals"].values())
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
                spec["reference_workspace"] = bound(Path(config["reference_workspace_path"]))[0]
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
        if (inspected["finite_complete_output_equal_bound_reference"] is not True
                or inspected["finite_complete_workspace_equal_bound_reference"] is not True
                or inspected["actual_input"] != {key: config["actual_input"][key]
                                                for key in ("bytes", "sha256", "git_blob")}
                or inspected["actual_output"] != config["reference"]["expected"]):
            raise ValueError("complete finite comparison result differs")
        result["finite_complete_output_equal_bound_reference"] = True
        result["finite_complete_workspace_equal_bound_reference"] = True
        result["dataflow"] = {
            "actual_existing_two_object_build_to_explicit_experiment_selection": True,
            "complete_bound_HIA_source_to_current_compiler": True,
            "reference_wire_selected_as_input": False,
            "complete_bound_reference_and_workspace_comparison": True,
            "complete_input_output_tail_slots_result_retained": True,
            "reference_image_executed": False,
            "emitted_machine_code_mapped_or_executed": False,
            "os_entry_or_installed_entry_called": False}
        result["success"] = True
        result["status"] = "FINITE_EXPERIMENTAL_COMPILATION_OBSERVED"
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

