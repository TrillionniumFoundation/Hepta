"""Two complete positive requests under the retained ordinary process owners."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import platform
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import (capture, error_record, json_bytes, parent_identity, parse_json,
    pin, require_pin, require_source, save_json, save_raw, snapshot_paths, snapshot_tree, stamp)

INPUTS_PIN = {'bytes': 256565, 'sha256': '4e77c992600289e0e1def6500483923a3c27d562bc248c09a3dfe77fe2bf43c2', 'git_blob': 'c255ea821c330c9cb0d62ef89fedcdcc6c264209'}
HOST_INTERPRETER_PIN = {'bytes': 615, 'sha256': '41974bb63fa97fffe1ea716cd13741c43c7cde22ed6b1f105fc4aa32d640f43a', 'git_blob': '87b08d0f9a0518c2566a4d48ba2470a74685be62'}
HOST_INTERPRETER_PATH = Path('/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12')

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



def verify_actual_build(config, read_bound):
    build = config['build']
    phase_raw = read_bound('build_phase', build['phase_result'])
    phase = parse_json(phase_raw)
    outer_raw = read_bound('build_outer', build['outer_result'])
    outer = parse_json(outer_raw)
    owner_raw = read_bound('build_owner', build['owner'])
    owner = parse_json(owner_raw)
    readback = parse_json(read_bound('build_readback', build['readback']))
    flat = read_bound('build_flat', build['flat'])
    core = read_bound('build_core', build['core'])
    projected = read_bound('build_projected', build['projected'])
    if (phase['status'] != 'NATIVE_BUDGETED_PROJECTOR_BUILD_PASS'
            or phase['source_head'] != config['producer_source_commit']
            or phase['products'] != {'core': pin(core), 'projected': pin(projected), 'flat': pin(flat)}
            or phase['complete_core_and_wire_equal_reference'] is not True
            or phase['actual_source_to_core_to_wire_to_flat'] is not True
            or phase['complete_input_bytes_and_physical_identity_unchanged'] is not True
            or len(phase['calls']) != 3
            or phase['generated_projector_executed'] is not False):
        raise ValueError('complete actual normal build provenance differs')
    for item in phase['calls']:
        if (item['returncode'] != 0 or item['timed_out'] is not False
                or item['timeout_seconds'] != 30 or item['term_seconds'] != 3 or item['kill_seconds'] != 3
                or item['root_reaped'] is not True or item['group_present_after_cleanup'] is not False):
            raise ValueError('original native compiler call did not retain its full ordinary result')
        for stream in ('stdin', 'stdout', 'stderr'):
            actual = read_bound('build:' + item['label'] + ':' + stream,
                                build['streams'][item['label']][stream])
            if item[stream] != pin(actual):
                raise ValueError('complete original compiler stream differs')
    if phase['inputs_before'] != phase['inputs_after'] or phase['inputs_before']['errors']:
        raise ValueError('original complete build inventory differs')
    for path, expected in config['producer_sources'].items():
        old = phase['inputs_before']['files'][str(Path(config['source_root']) / path)]
        current = config['source_files'][path]
        if any(old[key] != expected[key] or current[key] != expected[key]
               for key in ('bytes', 'sha256', 'git_blob', 'mode')):
            raise ValueError('original normal producer source differs from the retained current source')
    actual_returned_owner = dict(outer['owner'])
    if (actual_returned_owner.pop('receipt_sha256') != hashlib.sha256(owner_raw).hexdigest()
            or actual_returned_owner.pop('supervisor_returncode') != 0 or actual_returned_owner != owner
            or owner['status'] != 'OWNED_PROCESS_COMPLETED' or owner['returncode'] != 0
            or owner['timed_out'] is not False or owner['qualification_seconds'] != 180
            or owner['cleanup_seconds'] != 3 or owner['cleanup']['complete'] is not True
            or owner['cleanup']['observed_echild'] is not True
            or outer['status'] != 'NATIVE_BUDGETED_PROJECTOR_BUILD_PASS'
            or outer['phase_result'] != pin(phase_raw)):
        raise ValueError('actual build owner or its exact original receipt differs')
    if (readback['passed'] is not True or readback['phase_result'] != pin(phase_raw)
            or readback['outer_result'] != pin(outer_raw) or readback['products'] != phase['products']
            or readback['original_calls'] != 3 or readback['native_calls'] != 0):
        raise ValueError('independent build data readback differs')
    return {'producer_source_commit': phase['source_head'], 'phase': pin(phase_raw),
            'outer': pin(outer_raw), 'owner': pin(owner_raw), 'products': phase['products'],
            'old_generated_image_execution_qualification_inherited': False}


def admit_complete_input(name, case, out, read_bound):
    from hepta.hia_generic_budgeted_core_contract import (
        project_generic_budgeted_core, prepare_generic_budgeted_core_requests)
    from hepta.hia_native_budgeted_projection_wire import decode_native_budgeted_projection_wire
    raw = {key: read_bound(name + ':' + key, case[key]) for key in
           ('input', 'core', 'partition', 'original_requests', 'expected_packet')}
    envelope = parse_json(raw['input'])
    if (set(envelope) != {'schema', 'core', 'partition', 'public_entry'}
            or envelope['schema'] != 'hepta.hia.native-budgeted-core-projection.v1'
            or envelope['core'] != parse_json(raw['core'])
            or envelope['partition'] != parse_json(raw['partition'])
            or envelope['public_entry'] != 'f0'):
        raise ValueError('the complete native request is not exactly the admitted original input')
    started = time.monotonic_ns()
    projection = project_generic_budgeted_core(raw['core'], raw['partition'], 'f0', input_kind='linked-core')
    requests = prepare_generic_budgeted_core_requests(raw['core'], raw['partition'], 'f0',
        projection.projection_bytes, input_kind='linked-core')
    if requests != raw['original_requests']:
        raise ValueError('complete retained hosted admission requests differ from the original reference')
    original = parse_json(requests)
    if (original['whole_core_admitted'] is not True or original['all_source_functions_projected_once'] is not True
            or original['target_executed'] is not False or original['native_abi_qualified'] is not False):
        raise ValueError('hosted complete-input admission contract differs')
    canonical = lambda x: json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    wanted = tuple(canonical(item['json_input']) for item in original['module_requests'])
    module_bytes = tuple(read_bound(name + ':module%d' % i, item) for i, item in enumerate(case['modules']))
    decoded = decode_native_budgeted_projection_wire(raw['expected_packet'])
    if (wanted != module_bytes or decoded.requests != wanted
            or decoded.public_module_index != case['public_module_index']
            or list(decoded.output_profiles) != case['output_profiles']
            or [item['output_profile'] for item in original['module_requests']] != case['output_profiles']):
        raise ValueError('complete expected packet does not retain all actual source-module requests')
    record = {'schema': 'hepta.native-budgeted-projector.hosted-admission.v1',
        'status': 'HOST_COMPLETE_CORE_AND_BODY_ADMISSION_PASS', 'case_name': name,
        'input_pins': {key: pin(value) for key, value in raw.items()},
        'complete_requests_equal_original': True, 'all_functions_body_resource_ssa_checked': True,
        'input_kind': 'linked-core', 'admission_implementation': 'hosted retained complete Core and budgeted body checkers',
        'native_projector_replaces_full_core_verifier': False,
        'host_projection_used_as_native_input': False, 'native_input': pin(raw['input']),
        'projection': pin(projection.projection_bytes), 'requests': pin(requests),
        'module_requests': [pin(x) for x in wanted], 'elapsed_ns': time.monotonic_ns() - started,
        'module_count': len(wanted), 'public_module_index': decoded.public_module_index,
        'target_executed': False, 'native_calls': 0}
    location = out / (name + '.HOST_ADMISSION.json')
    observed = save_json(location, record)
    return {'path': str(location), **{key: observed[key] for key in ('bytes', 'sha256', 'git_blob')}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('inputs_sha256')
    args = parser.parse_args()
    out = args.out.absolute()
    out.mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hepta.native-budgeted-projector.ordinary-observation.v1', 'status': 'STARTED',
        'cases': [], 'completed_native_component_calls': 0, 'generated_module_requests_executed': False,
        'installed_entry_executed': False, 'whole_cold_qualified': False,
        'normal_component_production': False, 'whole_hia_closure_claimed': False,
        'hosted_whole_core_admission': True, 'machine_code_safety_proved': False,
        'performance_claimed': False, 'executed_python_code_attested': False}
    source = None
    baseline_source = baseline_frozen = None
    retained = {}
    errors = {}
    frozen_paths = []

    def read_bound(label, row):
        path = Path(row['path'])
        raw, observed = capture(path)
        require_pin(raw, row)
        retained[label] = {'path': str(path), 'before': observed}
        return raw

    try:
        if INPUTS_PIN is None or HOST_INTERPRETER_PIN is None:
            raise ValueError('unbound positive projector observation')
        config_raw, _ = capture(HERE / 'INPUTS.json')
        require_pin(config_raw, INPUTS_PIN)
        if hashlib.sha256(config_raw).hexdigest() != args.inputs_sha256:
            raise ValueError('configuration argument differs')
        config = parse_json(config_raw)
        if platform.system() != 'Linux' or platform.machine() != 'x86_64':
            raise ValueError('actual image target differs')
        if config['case_order'] != ['inline8724', 'capacity8262'] or set(config['cases']) != set(config['case_order']):
            raise ValueError('the closed two-positive-input scope differs')
        source = Path(config['source_root'])
        baseline_source = snapshot_tree(source)
        require_source(baseline_source, config['source_files'])
        save_json(out / 'SOURCE_BEFORE.json', baseline_source)
        frozen_paths = [Path(row['path']) for row in config['inputs'].values()]
        frozen_paths += [HERE / name for name in ('INPUTS.json', 'phase.py', 'component_phase.py',
            'observe.py', 'phase_entry.py', 'process_owner.py', 'observation_io.py', 'HOST_INTERPRETER.json')]
        frozen_paths.append(HOST_INTERPRETER_PATH)
        frozen_paths = sorted(set(frozen_paths))
        baseline_frozen = snapshot_frozen(frozen_paths)
        save_json(out / 'FROZEN_BEFORE.json', baseline_frozen)
        if baseline_frozen['errors']:
            raise ValueError('complete fixed input capture failed')
        for label, row in config['inputs'].items():
            read_bound(label, row)
        result['producer'] = verify_actual_build(config, read_bound)
        sys.path.insert(0, str(source))
        for name in config['case_order']:
            case = config['cases'][name]
            admission = admit_complete_input(name, case, out, read_bound)
            stage_out = out / name
            stage_out.mkdir(mode=0o700)
            spec = {'phase': 'compile', 'actual_component': 'native whole-Core projector',
                'case_name': name, 'inputs_pin': INPUTS_PIN, 'input': case['input'],
                'payload': config['build']['flat'], 'reference': case['expected_packet'],
                'observations': {'source_admission': admission}}
            save_json(stage_out / 'SPEC.json', spec)
            row = run_stage('compile', stage_out, spec, 30, source,
                            frozen_paths, baseline_source, baseline_frozen)
            result['cases'].append(row)
            result['completed_native_component_calls'] += row.get('completed_native_component_calls', 0)
            if row['success'] is not True:
                raise RuntimeError('the one ordinary whole-input projector observation did not complete: ' + name)
        if len(result['cases']) != 2 or result['completed_native_component_calls'] != 2:
            raise ValueError('the closed positive call count differs')
        result['status'] = 'NATIVE_BUDGETED_PROJECTOR_TWO_INPUTS_PASS'
    except BaseException as error:
        result['first_exception'] = {**error_record(error), 'traceback': traceback.format_exc()}
        result['status'] = 'FAIL'
    finally:
        for label, row in retained.items():
            try:
                _, after = capture(Path(row['path']))
                row['after'] = after
                row['unchanged'] = row['before'] == after
                if not row['unchanged']:
                    errors[label] = {'type': 'InputChanged', 'message': row['path']}
            except BaseException as error:
                errors[label] = error_record(error)
        for name, getter, expected in (
                ('SOURCE_AFTER.json', lambda: snapshot_tree(source), baseline_source),
                ('FROZEN_AFTER.json', lambda: snapshot_frozen(frozen_paths), baseline_frozen)):
            try:
                observed = getter()
                save_json(out / name, observed)
                if expected is None or observed != expected or observed['errors']:
                    raise ValueError('complete retained input bytes or physical identity changed')
            except BaseException as error:
                errors[name] = error_record(error)
        result['retained_inputs'] = retained
        result['finally_errors'] = errors
        result['complete_input_bytes_and_physical_identity_unchanged'] = not errors and baseline_frozen is not None
        if errors:
            result['status'] = 'FAIL'
        result['wall_ns'] = time.monotonic_ns() - started
        save_json(out / 'RESULT.json', result)
    print(json.dumps({key: result.get(key) for key in ('status', 'completed_native_component_calls',
        'wall_ns', 'first_exception', 'finally_errors')}, sort_keys=True))
    return 0 if result['status'] == 'NATIVE_BUDGETED_PROJECTOR_TWO_INPUTS_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
