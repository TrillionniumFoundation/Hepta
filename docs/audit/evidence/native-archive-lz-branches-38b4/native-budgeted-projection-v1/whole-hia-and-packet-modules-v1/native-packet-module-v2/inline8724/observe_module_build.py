"""Observe the complete 8724-operation compiler build; never call the produced entry."""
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

INPUTS_PIN = {'bytes': 235847, 'sha256': '0431f429f102e92f41d83f470a5c671d1790955636104757939f8c47c6da2ccc', 'git_blob': 'ef3ac889d373ba1300d1b797564d6fdcb6cffd61'}
PHASES = ('prepare', 'frontend0', 'frontend1', 'object0', 'object1', 'link', 'inspect')
OBSERVER_FILES = {"INPUTS.json", "prepare_observer_inputs.py", "observation_io.py",
                  "component_phase.py", "observe_module_build.py", "HOST_INTERPRETER.json", "native_packet_lineage.py"}


def bound(path):
    raw, observed = capture(path)
    return {"path": str(path), **pin(raw)}, observed


HOST_INTERPRETER_PIN = {'bytes': 981, 'sha256': '3599289f602723bf7a8a570ea650ebee9d22776cfaa622f45ae349d15dc7b134', 'git_blob': '52128a4c99eac1bcdc2b8b1a99271ad80b636166'}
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
    row = {"schema": "hepta.current-budgeted-module-process.v1", "phase": phase,
           "budget_seconds": cap, "term_seconds": 3, "kill_seconds": 3,
           "success": False, "target_execution_requested": False,
           "installed_entry_requested": False, "historical_descendant_inventory_complete": False}
    process = None
    started = time.monotonic_ns()
    dynamic_paths = [out / "SPEC.json"]
    for key in ("source_requests", "manifest", "component_image", "input", "payload"):
        if key in spec:
            dynamic_paths.append(Path(spec[key]["path"]))
    dynamic_paths.extend(Path(item["path"]) for item in spec.get("objects", []))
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
                        and child["target_executed"] is False
                        and child["installed_entry_executed"] is False)
                    row["completed_native_component_calls"] = child["native_component_calls"]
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


def verify_producers(config):
    """Read existing receipts and actual raw dataflow; do not rerun any emitter."""
    files = {}
    for row in config["producer_files"]:
        raw, observed = capture(Path(row["path"]))
        require_pin(raw, row)
        if observed["mode"] != row["mode"]:
            raise ValueError("producer original mode changed")
        files[row["path"]] = raw
    groups = {}
    for row in config["producer_files"]:
        if Path(row["path"]).name == "RESULT.json":
            report = parse_json(files[row["path"]])
            group = row["group"]
            if report["status"] != config["original_report_status"][group]:
                raise ValueError("original emission terminal changed")
            root = Path(row["path"]).parent
            by_label = {}
            for call in report["calls"]:
                label = call["label"]
                if label in by_label:
                    raise ValueError("duplicate original call label")
                by_label[label] = call
                for suffix, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
                    path = str(root / "calls" / (label + "." + suffix + ".bin"))
                    require_pin(files[path], call[field])
            for image_name, image in report["images"].items():
                require_pin(files[str(root / "images" / image_name)], image["pin"])
            groups[group] = (root, report, by_label)
    if set(groups) != {"initial", "div_assembly", "div_continuation"}:
        raise ValueError("the three real emission observations are required")
    initial, initial_report, initial_calls = groups["initial"]
    div_assembly, div_assembly_report, div_assembly_calls = groups["div_assembly"]
    continuation, continuation_report, continuation_calls = groups["div_continuation"]

    def stream(root, label, suffix):
        return files[str(root / "calls" / (label + "." + suffix + ".bin"))]

    for role in ("frontend", "object", "linker"):
        core = stream(initial, role + "-core", "stdout")
        if stream(initial, role + "-project", "stdin") != b"[" + core + b',"f0",1]':
            raise ValueError("original Core/projector full dataflow differs")
        if stream(initial, role + "-flat", "stdin") != stream(initial, role + "-project", "stdout"):
            raise ValueError("original projector/compiler full dataflow differs")
        source_raw, _ = capture(Path(config["source_root"]) /
                                ("examples/hia_bootstrap/current_budgeted_word_" + role + ".hepta"))
        if stream(initial, role + "-core", "stdin") != source_raw:
            raise ValueError("actual component source differs from its producer input")
    seed_core = stream(div_assembly, "seed-div-core", "stdout")
    if stream(continuation, "seed-div-project", "stdin") != b"[" + seed_core + b',"f0",1]':
        raise ValueError("retained successful seed assembly was not the next input")
    seed_flat = stream(continuation, "seed-div-flat-v1", "stdout")
    if stream(continuation, "seed-div-flat-v1", "stdin") != stream(continuation, "seed-div-project", "stdout"):
        raise ValueError("normal div projector/backend dataflow differs")
    if stream(continuation, "seed-div-transport", "stdin") != b"HIAFLT01" + struct.pack("<Q", len(seed_flat)) + seed_flat:
        raise ValueError("normal product packer framing differs")
    if stream(continuation, "seed-div-transport", "stdout") != files[str(continuation / "images" / "div")]:
        raise ValueError("derived compiler bytes differ from the real packed output")
    if stream(continuation, "linker-flat-div", "stdin") != stream(initial, "linker-project", "stdout"):
        raise ValueError("linker continuation did not use the same original wire")
    selected = {}
    for role, value in config["roles"].items():
        report_raw = files[value["producer_report"]]
        require_pin(report_raw, value["producer_report_pin"])
        report = parse_json(report_raw)
        call = [row for row in report["calls"] if row["label"] == value["producer_label"]]
        if (len(call) != 1 or call[0]["returncode"] != 0 or call[0]["timed_out"] is not False
                or call[0]["root_reaped"] is not True or call[0]["group_present_after_cleanup"] is not False):
            raise ValueError("selected component did not have a successful owned producer call")
        require_pin(files[value["image_original"]], value["image_pin"])
        require_pin(files[value["compiler_original"]], value["compiler_pin"])
        if call[0]["stdout"] != value["image_pin"]:
            raise ValueError("selected image is not that actual producer output")
        if role in ("frontend", "object"):
            expected_root, expected_label, image_key = initial, role + "-flat", "backend"
            expected_origin = {"kind": "declared_report_image", "image_key": image_key}
            if report["images"][image_key]["pin"] != value["compiler_pin"]:
                raise ValueError("actual producer report compiler image differs")
        elif role == "linker":
            expected_root, expected_label, image_key = continuation, "linker-flat-div", "div"
            expected_origin = {"kind": "constructed_div_image", "image_key": image_key,
                               "construction_label": "seed-div-transport"}
            transport = continuation_calls["seed-div-transport"]
            if (report["constructed_div_image"] != value["compiler_pin"]
                    or transport["stdout"] != value["compiler_pin"]
                    or transport["returncode"] != 0 or transport["timed_out"] is not False
                    or transport["root_reaped"] is not True
                    or transport["group_present_after_cleanup"] is not False):
                raise ValueError("linker compiler is not the actual normally constructed div image")
        else:
            raise ValueError("component producer role is outside the fixed three roles")
        if (value["producer_report"] != str(expected_root / "RESULT.json")
                or value["producer_label"] != expected_label
                or call[0]["image"] != image_key
                or value["compiler_origin"] != expected_origin
                or value["compiler_original"] != str(expected_root / "images" / image_key)
                or value["image_original"] != str(expected_root / "calls" / (expected_label + ".stdout.bin"))
                or value["manifest"]["compiler_sha256"] != value["compiler_pin"]["sha256"]):
            raise ValueError("selected role/call/compiler provenance does not form the fixed relation")
        selected[role] = {"producer_report": value["producer_report_pin"],
                          "producer_label": value["producer_label"],
                          "component_image": value["image_pin"], "compiler": value["compiler_pin"],
                          "actual_call_image": image_key, "compiler_origin": expected_origin,
                          "producer_compiler_relation_checked": True}
    return {"original_report_status_preserved": config["original_report_status"],
            "all_original_streams_match_receipts": True,
            "exact_original_dataflow_checked": True, "selected": selected,
            "original_emission_repeated": False,
            "complete_failed_observations_promoted_to_pass": False}


def verify_current_producers(config):
    """Keep the three retained origins and bind all nine new actual calls."""
    retained = verify_producers({
        "source_root": config["source_root"],
        "producer_files": [row for row in config["producer_files"]
                           if row["group"] in ("initial", "div_assembly", "div_continuation")],
        "original_report_status": config["original_report_status"],
        "roles": config["retained_roles"],
    })
    files = {}
    for row in config["producer_files"]:
        raw, observed = capture(Path(row["path"]))
        require_pin(raw, row)
        if observed["mode"] != row["mode"]:
            raise ValueError("complete actual producer mode differs")
        files[row["path"]] = raw
    root = Path(config["roles"]["frontend"]["producer_report"]).parent
    raw = files[str(root / "RESULT.json")]
    report = parse_json(raw)
    if (report["status"] != "NATIVE_CORE_OWNER_EMISSION_PASS"
            or report["source_candidate"] != config["component_producer_source_candidate"]
            or report["source_tree"] != config["component_producer_source_tree"]
            or report["source_unchanged"] is not True or report["frozen_unchanged"] is not True
            or report["images_unchanged"] is not True or report["finally_errors"]
            or report["generated_target_executed"] is not False):
        raise ValueError("new actual owner production receipt differs")
    labels = [role + suffix for role in ("frontend", "object", "linker")
              for suffix in ("-core", "-project", "-flat")]
    if [call["label"] for call in report["calls"]] != labels:
        raise ValueError("nine actual producer calls differ")
    calls = {call["label"]: call for call in report["calls"]}
    def stream(label, suffix):
        return files[str(root / "calls" / (label + "." + suffix + ".bin"))]
    for call in report["calls"]:
        if (call["returncode"] != 0 or call["timed_out"] is not False
                or call["root_reaped"] is not True or call["group_present_after_cleanup"] is not False
                or call["stderr"]["bytes"] != 0):
            raise ValueError("actual Core owner producer call did not complete cleanly")
        for suffix, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
            require_pin(stream(call["label"], suffix), call[field])
    if set(report["images"]) != {"assembly", "projector", "v1", "div"}:
        raise ValueError("actual compiler image set differs")
    for name, value in report["images"].items():
        require_pin(files[str(root / "images" / name)], value["pin"])
    original_path = config["retained_roles"]["linker"]["producer_report"]
    original = parse_json(files[original_path])
    for name, old_name in (("assembly", "assembly"), ("projector", "projector"), ("v1", "base")):
        if report["images"][name]["pin"] != original["images"][old_name]["pin"]:
            raise ValueError("new compiler image differs from the existing normal seed")
    if report["images"]["div"]["pin"] != original["constructed_div_image"]:
        raise ValueError("new div image differs from the actual normal construction")
    selected = {}
    for role in ("frontend", "object", "linker"):
        current = config["roles"][role]
        profile = "div" if role == "linker" else "v1"
        label = role + "-flat"
        source_raw, _ = capture(Path(config["source_root"]) / current["source_path"])
        require_pin(source_raw, current["source_pin"])
        if stream(role + "-core", "stdin") != source_raw:
            raise ValueError("new producer input differs from its complete actual source")
        core = stream(role + "-core", "stdout")
        canonical_row = config["canonical_core"][role]
        canonical = files[canonical_row["path"]]
        require_pin(canonical, canonical_row)
        if core != canonical:
            raise ValueError("actual native Core differs from the complete normal author Core")
        if stream(role + "-project", "stdin") != b"[" + core + b',"f0",1]':
            raise ValueError("new actual complete Core/project dataflow differs")
        if stream(label, "stdin") != stream(role + "-project", "stdout"):
            raise ValueError("new actual project/compiler dataflow differs")
        if (calls[role + "-core"]["image"] != "assembly"
                or calls[role + "-core"]["arguments"] != ["--agent-compact"]
                or calls[role + "-project"]["image"] != "projector"
                or calls[role + "-project"]["arguments"] != []
                or calls[label]["image"] != profile or calls[label]["arguments"] != []):
            raise ValueError("new producer normal API/profile binding differs")
        origin = {"kind": "retained_normal_profile_image", "image_key": profile,
                  "normal_profile": profile, "original_report": config["retained_roles"]["linker"]["producer_report_pin"]}
        require_pin(raw, current["producer_report_pin"])
        require_pin(stream(label, "stdout"), current["image_pin"])
        require_pin(files[str(root / "images" / profile)], current["compiler_pin"])
        if (current["producer_report"] != str(root / "RESULT.json")
                or current["producer_label"] != label
                or current["image_original"] != str(root / "calls" / (label + ".stdout.bin"))
                or current["compiler_original"] != str(root / "images" / profile)
                or current["compiler_origin"] != origin
                or current["compiler_pin"] != report["images"][profile]["pin"]
                or current["image_pin"] != calls[label]["stdout"]
                or current["manifest"]["compiler_sha256"] != current["compiler_pin"]["sha256"]
                or report["programs"][role]["actual_compiler_image"] != current["compiler_pin"]
                or report["programs"][role]["flat_machine_code"] != current["image_pin"]
                or report["programs"][role]["selected_normal_profile"] != profile):
            raise ValueError("actual source/role/call/compiler/output relation differs")
        selected[role] = {"producer_report": current["producer_report_pin"],
                          "producer_label": label, "component_image": current["image_pin"],
                          "compiler": current["compiler_pin"], "actual_call_image": profile,
                          "canonical_core": pin(canonical), "compiler_origin": origin,
                          "producer_compiler_relation_checked": True}
    return {"retained_original_provenance": retained,
            "new_nine_owned_producer_calls_checked": True,
            "all_original_streams_match_receipts": True,
            "exact_original_dataflow_checked": True, "selected": selected,
            "original_emission_repeated": False,
            "complete_failed_observations_promoted_to_pass": False}


def verify_generic_source_data(config):
    """Bind the actual six source/data results to the entire inline compiler."""
    if (config['schema'] != 'hepta.audit.generic-inline-compiler-inputs.v1'
            or config['source_profile'] != 'hepta.hia.generic-budgeted-complete-modules.v1'
            or config['input_kind'] != 'hia-source' or config['public_entry'] != 'f0'):
        raise ValueError('explicit whole inline-compiler configuration differs')
    files = {}
    for name, row in config['source_data'].items():
        raw, observed = capture(Path(row['path']))
        require_pin(raw, row)
        if observed['mode'] != row['mode']:
            raise ValueError('normal source/data original mode differs')
        files[name] = raw
    report, custody, peer = (parse_json(files[key]) for key in ('result', 'readback', 'peer'))
    if (report['schema'] != 'hepta.audit.private-header-inline-source-data.v1'
            or report['passed'] is not True or report['before'] != report['after']
            or len(report['before']) != 171 or report['forbidden_events'] or report['unexpected_project_files']
            or any(report[key] != 0 for key in ('native_component_calls', 'vm_calls', 'external_assembler_calls'))
            or report['elapsed_ns'] >= 180 * 10**9
            or custody['status'] != 'COMPLETE_ORIGINAL_CUSTODY_READBACK_PASS'
            or custody['observation_passed'] is not True
            or custody['original_result'] != pin(files['result']) or custody['members'] != 194
            or custody['archive'] != pin(files['capsule']) or custody['manifest'] != pin(files['manifest'])
            or custody['native_calls'] != 0 or custody['new_product_executions'] != 0
            or custody['all_original_bytes_read'] is not True
            or custody['all_zip_members_read_and_crc_checked'] is not True
            or peer['status'] != 'SOURCE_AND_COMPLETE_DATA_PEER_PASS'
            or peer['original_result'] != pin(files['result'])
            or peer['actual_source_commit'] != config['source_candidate']
            or peer['complete_forward_and_inverse_byte_equal'] is not True
            or peer['project_imports'] != 0 or peer['native_calls'] != 0
            or peer['source_data_operations_repeated'] != 0):
        raise ValueError('complete actual inline author and independent original-data receipts differ')
    names = ['generate', 'check', 'hia-requests', 'hia-requests-check',
             'core-requests', 'core-requests-check']
    if ([row['name'] for row in report['calls']] != names
            or any(row['returncode'] != 0 for row in report['calls'])
            or report['tests'] != {'new_test_methods': 0, 'complete_source_relation_checks': 179,
                                   'failures': 0, 'skips': 0}):
        raise ValueError('actual six normal source/data calls differ')
    for row in report['calls']:
        for stream in ('stdout', 'stderr'):
            raw = files[row['name'] + '.' + stream]
            if pin(raw) != row[stream] or (stream == 'stderr' and raw != b''):
                raise ValueError('normal author/request complete original stream differs')
    input_record = parse_json(files['inputs'])
    if (len(input_record['inputs']) != 169 or input_record['retained_source_files'] != 165
            or input_record['new_source_files'] != 2 or input_record['native_calls'] != 0):
        raise ValueError('complete original inline input inventory differs')
    original_source = Path(config['source_data_original_source_root'])
    current_source = Path(config['source_root'])
    input_names, external_names = set(), set()
    external = {config['source_data'][name]['path']: name for name in ('parent_core', 'relation_reader')}
    for row in input_record['inputs']:
        path = Path(row['path'])
        if report['before'][row['path']]['pin'] != row['pin']:
            raise ValueError('actual original fixed-input record differs')
        if path.is_relative_to(original_source):
            relative = path.relative_to(original_source).as_posix()
            actual = config['source_files'][relative]
            if ({key: actual[key] for key in ('bytes', 'sha256', 'git_blob')} != row['pin']
                    or actual['mode'] != row['mode'] or relative in input_names):
                raise ValueError('current source differs from the original inline author input')
            input_names.add(relative)
        else:
            label = external.get(row['path'])
            if label is None or pin(files[label]) != row['pin'] or label in external_names:
                raise ValueError('unbound non-source original author input')
            external_names.add(label)
    if len(input_names) != 167 or external_names != {'parent_core', 'relation_reader'}:
        raise ValueError('complete author source and external-input closure differs')
    for label in ('observer', 'inputs'):
        row = config['source_data'][label]
        if report['before'][row['path']]['pin'] != pin(files[label]):
            raise ValueError('actual normal observation code/config binding differs')
    targets = {'hia': config['actual_program_source'], 'partition': config['actual_partition'],
               'core': 'examples/hia_bootstrap/selfhost_private_header_inline.core.json'}
    if set(config['source_files']) != input_names | set(targets.values()):
        raise ValueError('current complete closure contains an unbound file')
    for label, relative in targets.items():
        actual, _ = capture(current_source / relative)
        if (actual != files[label] or report['products']['generated/' + Path(relative).name] != pin(actual)
                or report['generated_after'][str(original_source / relative)]['pin'] != pin(actual)):
            raise ValueError('complete generated inline compiler bytes differ')
    for label in ('projection', 'requests'):
        if report['products']['hia-requests/' + label + '.json'] != pin(files[label]):
            raise ValueError('actual whole-source request differs from original preparation')
    relation = parse_json(files['relation'])
    if (report['products']['INLINE_RELATION.json'] != pin(files['relation'])
            or relation['status'] != 'COMPLETE_INLINE_SOURCE_RELATION_PASS'
            or len(relation['edits']) != 179 or relation['whole_predecessor_restored'] is not True
            or relation['finite_budget_equivalence_claimed'] is not False
            or relation['stack_frame_equivalence_claimed'] is not False
            or peer['full_parent'] != pin(files['parent_core']) or peer['full_current'] != pin(files['core'])):
        raise ValueError('complete actual inline source relation differs')
    expected = {'functions': 128, 'ordinary_operations': 8724, 'module_operations': [4917, 3807],
                'module_definitions': [64, 64], 'module_imports': [52, 0],
                'module_function_records': [116, 64], 'cross_module_calls': 1017,
                'retained_monolithic_input_instruction_limit': 8192}
    if (config['expected_capacity'] != expected
            or [row['ordinary_operations'] for row in peer['modules']] != [4917, 3807]
            or [row['external_call_sites'] for row in peer['modules']] != [1017, 0]):
        raise ValueError('the complete frozen inline compiler capacity relation differs')
    return {'actual_source_data_result': pin(files['result']), 'complete_original_custody': pin(files['readback']),
            'independent_complete_source_peer': pin(files['peer']),
            'source': pin(files['hia']), 'core': pin(files['core']), 'partition': pin(files['partition']),
            'source_profile': config['source_profile'], 'new_author_calls': 0,
            'normal_component_production_claimed': False,
            'whole_8724_source_accepted_by_its_monolithic_entry_claimed': False}

def verify_retained_author(config):
    """Read the old author in its real source domain, then compare full bytes."""
    row = config["retained_author_config"]
    raw, observed = capture(Path(row["path"]))
    require_pin(raw, row)
    if observed["mode"] != row["mode"]:
        raise ValueError("retained author configuration mode differs")
    retained = parse_json(raw)
    for key in ("source_profile", "actual_program_source", "actual_program_source_pin",
                "actual_partition", "actual_partition_pin", "expected_capacity",
                "source_data", "roles", "retained_roles", "limits", "public_entry"):
        if retained[key] != config[key]:
            raise ValueError("current source/producer relation differs from the original author: " + key)
    for relative, expected in retained["source_files"].items():
        if config["source_files"].get(relative) != expected:
            raise ValueError("retained source is not an exact subset of the current source")
        old, old_observed = capture(Path(retained["source_root"]) / relative)
        current, current_observed = capture(Path(config["source_root"]) / relative)
        require_pin(old, expected)
        require_pin(current, expected)
        if old != current or old_observed["mode"] != expected["mode"] or current_observed["mode"] != expected["mode"]:
            raise ValueError("complete current and immutable author bytes or modes differ")
    original = verify_generic_source_data(retained)
    return {"original_author_relation": original,
            "original_author_config": pin(raw), "original_source_commit": retained["source_candidate"],
            "current_source_commit": config["source_candidate"],
            "retained_source_files": len(retained["source_files"]),
            "current_source_files": len(config["source_files"]),
            "complete_retained_source_bytes_and_modes_equal": True,
            "original_source_or_physical_identity_relabelled": False,
            "old_native_build_qualification_inherited": False}


def verify_reference_products(config):
    """Bind full retained ordinary products; they are comparison data only."""
    refs = config["reference_build"]
    raw, _ = capture(Path(refs["result"]["path"]))
    require_pin(raw, refs["result"])
    old = parse_json(raw)
    expected_config, _ = capture(Path(config["retained_author_config"]["path"]))
    if (old["status"] != "FINITE_COMPONENT_BUILD_OBSERVED" or old["success"] is not True
            or old["inputs_pin"] != pin(expected_config)
            or old["completed_native_component_calls"] != 5 or old["limits"] != config["limits"]
            or old["target_executed"] is not False or old["installed_entry_executed"] is not False
            or old["source_unchanged"] is not True or old["frozen_inputs_unchanged"] is not True
            or old["finally_errors"] or old["complete_output_read_errors"]
            or [r["phase"] for r in old["phases"]] != list(PHASES)):
        raise ValueError("complete retained five-call build result differs")
    for i, name in enumerate(PHASES):
        row = refs["phases"][name]
        process_raw, _ = capture(Path(row["process"]["path"]))
        child_raw, _ = capture(Path(row["child"]["path"]))
        require_pin(process_raw, row["process"])
        require_pin(child_raw, row["child"])
        process, child = parse_json(process_raw), parse_json(child_raw)
        count = 0 if name in ("prepare", "inspect") else 1
        if (old["phases"][i] != process or process["success"] is not True
                or process["returncode"] != 0 or process["timed_out"] is not False
                or process["root_reaped"] is not True or process["echild_after_reap"] is not True
                or process["group_absent_after_cleanup"] is not True
                or process["completed_native_component_calls"] != count
                or process["budget_seconds"] != (60 if count == 0 else 30)
                or process["term_seconds"] != 3 or process["kill_seconds"] != 3
                or {k: process["CHILD_RESULT.json"][k] for k in ("bytes", "sha256", "git_blob")} != pin(child_raw)
                or process["finally_errors"] or child["finally_errors"]
                or child["success"] is not True or child["native_component_calls"] != count
                or child["target_executed"] is not False or child["installed_entry_executed"] is not False):
            raise ValueError("retained reference phase or actual call differs: " + name)
        for filename, target in row["products"].items():
            data, observed = capture(Path(target["path"]))
            require_pin(data, target)
            if observed["mode"] != target["mode"]:
                raise ValueError("complete retained product mode differs")
            key = {"output.bin": "output_pin", "packet-assembly.hepta": "packet_assembly_pin",
                   "normal-link-frame.bin": "frame_pin", "linked-image.elf": "image_pin",
                   "descriptor.bin": "descriptor_pin"}.get(filename)
            if key and child[key] != pin(data):
                raise ValueError("complete actual reference product/receipt differs")
            if filename == "ENTRY.json" and parse_json(data) != child["entry"]:
                raise ValueError("complete retained entry metadata differs")
        if count:
            role = "frontend" if name.startswith("frontend") else "object" if name.startswith("object") else "linker"
            if child["actual_component_producer"] != {
                    key: config["roles"][role][key] for key in
                    ("source_path", "source_pin", "image_pin", "compiler_pin", "producer_report_pin", "producer_label")}:
                raise ValueError("actual old and current component producer relation differs")
    return {"original_result": pin(raw), "actual_reference_phases": 7,
            "actual_reference_native_calls": 5, "all_complete_reference_products_read": True,
            "old_build_qualification_inherited": False}


def compare_complete_reference_outputs(config, phase, stage):
    comparisons = {}
    for filename, row in config["reference_build"]["phases"][phase]["products"].items():
        expected, expected_observed = capture(Path(row["path"]))
        require_pin(expected, row)
        actual, actual_observed = capture(stage / filename)
        if (actual != expected or expected_observed["mode"] != row["mode"]
                or actual_observed["mode"] != row["mode"]):
            raise ValueError("complete actual/reference output bytes or mode differ: " + phase + "/" + filename)
        comparisons[filename] = {"actual": pin(actual), "reference": pin(expected),
                                 "complete_bytes_equal": True, "mode": actual_observed["mode"]}
    return comparisons


def main():
    out = HERE / "attempt001"
    out.mkdir(mode=0o700)
    os.umask(0o077)
    result = {"schema": "hepta.audit.native-packet-module-build.v1",
              "status": "FAIL", "success": False, "phases": [],
              "native_calls_requested": 5, "target_execution_requested": False,
              "target_executed": False, "installed_entry_executed": False,
              "whole_compiler_qualified": False, "cold_qualification_inherited": False,
              "general_recursive_modules_qualified": False,
              "component_manifests_prove_compiler_correctness": False,
              "executed_python_code_attested": False,
              "physical_source_is_complete_repository": False,
              "observation_domain": "actual-native-packet-inline8724-hosted-whole-core-admission",
              "normal_component_production_created": False,
              "normal_generic_program_publication_created": False}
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
        if observer_manifest["schema"] != "hepta.current-budgeted-observer-files.v1" or set(observer_manifest["files"]) != OBSERVER_FILES:
            raise ValueError("observer file manifest differs")
        for path, expected in observer_manifest["files"].items():
            full = HERE / path
            raw, _ = capture(full)
            require_pin(raw, expected)
            frozen_paths.append(full)
        result["observer_manifest"] = pin(observer_raw)
        result["inputs_pin"] = INPUTS_PIN
        result["limits"] = config["limits"]
        result["environment_recovery"] = config["recovery"]
        if config["limits"] != {
                "prepare_seconds": 60, "native_call_seconds": 30, "inspect_seconds": 60,
                "term_seconds": 3, "kill_seconds": 3, "native_calls": 5, "module_count": 2,
                "json_bytes": 8 << 20, "json_nodes": 1 << 20, "json_depth": 128,
                "object_bytes": 1 << 20, "link_bytes": 8 << 20, "link_workspace_bytes": 16 << 20}:
            raise ValueError("fixed process and representation bounds differ")
        frozen_paths.extend(Path(row["path"]) for row in config["producer_files"])
        source = Path(config["source_root"])
        baseline_source = snapshot_tree(source)
        save_json(out / "SOURCE_INITIAL.json", baseline_source)
        require_source(baseline_source, config["source_files"])
        author_verification = verify_retained_author(config)
        save_json(out / "GENERIC_SOURCE_DATA.json", author_verification)
        reference_verification = verify_reference_products(config)
        save_json(out / "REFERENCE_PRODUCERS.json", reference_verification)
        producer_verification = verify_current_producers(config)
        save_json(out / "PRODUCER_DATA.json", producer_verification)
        selected_dir = out / "selected-components"
        selected_dir.mkdir(mode=0o700)
        selections = {}
        for role, value in config["roles"].items():
            raw, _ = capture(Path(value["image_original"]))
            require_pin(raw, value["image_pin"])
            image_path = selected_dir / (role + ".flat")
            save_raw(image_path, raw)
            manifest_path = selected_dir / (role + ".manifest.json")
            manifest_raw = json_bytes(value["manifest"])
            require_pin(manifest_raw, value["manifest_pin"])
            save_raw(manifest_path, manifest_raw)
            frozen_paths.extend((image_path, manifest_path))
            selections[role] = {"manifest": bound(manifest_path)[0], "component_image": bound(image_path)[0]}
        baseline_frozen = snapshot_frozen(frozen_paths)
        save_json(out / "FROZEN_INITIAL.json", baseline_frozen)
        if baseline_frozen["errors"]:
            raise ValueError("fixed observer/producer input capture failed")
        stage_paths = {}
        reference_comparisons = {}
        for index, phase in enumerate(PHASES):
            stage = out / (str(index).zfill(2) + "-" + phase)
            stage.mkdir(mode=0o700)
            spec = {"schema": "hepta.current-budgeted-module-phase-inputs.v1",
                    "phase": phase, "inputs_pin": INPUTS_PIN}
            if phase != "prepare":
                spec["source_requests"] = bound(stage_paths["prepare"] / "requests.json")[0]
            if phase.startswith("frontend"):
                module_index = int(phase[-1])
                spec.update(selections["frontend"])
                spec["input"] = bound(stage_paths["prepare"] / ("module" + str(module_index) + ".json"))[0]
            elif phase.startswith("object"):
                module_index = int(phase[-1])
                spec.update(selections["object"])
                previous = stage_paths["frontend" + str(module_index)]
                spec["input"] = bound(previous / "output.bin")[0]
                spec["input_producer"] = {"phase": "frontend" + str(module_index),
                                           "process": bound(previous / "PROCESS.json")[0],
                                           "child_result": bound(previous / "CHILD_RESULT.json")[0]}
            elif phase in ("link", "inspect"):
                spec["objects"] = [bound(stage_paths["object" + str(i)] / "output.bin")[0] for i in range(2)]
                spec["object_producers"] = [
                    {"phase": "object" + str(i),
                     "process": bound(stage_paths["object" + str(i)] / "PROCESS.json")[0],
                     "child_result": bound(stage_paths["object" + str(i)] / "CHILD_RESULT.json")[0]}
                    for i in range(2)]
                if phase == "link":
                    spec.update(selections["linker"])
                else:
                    spec["payload"] = bound(stage_paths["link"] / "output.bin")[0]
                    spec["payload_producer"] = {
                        "process": bound(stage_paths["link"] / "PROCESS.json")[0],
                        "child_result": bound(stage_paths["link"] / "CHILD_RESULT.json")[0]}
            save_json(stage / "SPEC.json", spec)
            cap = 60 if phase in ("prepare", "inspect") else 30
            row = run_stage(phase, stage, spec, cap, source, frozen_paths, baseline_source, baseline_frozen)
            result["phases"].append(row)
            stage_paths[phase] = stage
            if not row["success"]:
                raise ValueError("first failed phase: " + phase)
            reference_comparisons[phase] = compare_complete_reference_outputs(config, phase, stage)
        count = sum(row["completed_native_component_calls"] for row in result["phases"])
        if count != 5:
            raise ValueError("actual completed component call count differs")
        result["completed_native_component_calls"] = count
        result["complete_reference_output_comparisons"] = reference_comparisons
        result["hosted_whole_core_body_ssa_resource_admission"] = True
        result["actual_native_packet_slices_to_frontends"] = True
        result["dataflow"] = {
            "actual_source_to_two_frontend_inputs": True,
            "complete_frontend_packets_to_two_object_inputs": True,
            "two_actual_objects_to_normal_linker_tuple": True,
            "actual_linker_output_to_data_only_descriptor_check": True,
            "native_frame_intercepted": False,
            "final_elf_mapped_or_executed": False,
        }
        result["success"] = True
        result["status"] = "FINITE_COMPONENT_BUILD_OBSERVED"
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
                       "source_unchanged", "frozen_inputs_unchanged", "first_exception")}, sort_keys=True))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
