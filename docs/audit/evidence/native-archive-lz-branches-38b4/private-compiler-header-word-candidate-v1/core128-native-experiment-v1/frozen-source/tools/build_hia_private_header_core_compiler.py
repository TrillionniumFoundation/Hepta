"""Construct the private-header compiler with ordinary batch-produced owners.

This command reads a completed matching cold producer, then runs the retained
seven phases / five component calls. It never maps or executes the linked
compiler or its OS entry. The final compiler-selection manifest is published
only after the original process owners and complete output checks succeed.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from tools.hia_current_core_build_io import (
    capture, error_record, json_bytes, parse_json, pin, require_pin,
    save_json, save_raw, snapshot_paths, snapshot_tree, parent_identity, stamp,
)

PHASES = ('prepare', 'frontend0', 'frontend1', 'object0', 'object1', 'link', 'inspect')
LIMITS = {
    "prepare_seconds": 60, "native_call_seconds": 30, "inspect_seconds": 60,
    "term_seconds": 3, "kill_seconds": 3, "native_calls": 5, "module_count": 2,
    "json_bytes": 8 << 20, "json_nodes": 1 << 20, "json_depth": 128,
    "object_bytes": 1 << 20, "link_bytes": 8 << 20, "link_workspace_bytes": 16 << 20,
}
HOST_INTERPRETER_PATH = Path(sys.executable).resolve(strict=True)
_HOST_INTERPRETER = None


def require(condition, message):
    if not condition:
        raise ValueError(message)


def capture_host_interpreter():
    """Observe only the real interpreter already running this command.

    This closed tool observation does not alter source/image capture rules.
    Actual uid/gid/mode/link count are retained; no arbitrary path is admitted.
    """
    path = Path(sys.executable).resolve(strict=True)
    require(path == HOST_INTERPRETER_PATH, "running interpreter realpath changed")
    parents = parent_identity(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and not before.st_mode & 0o022 and 0 < before.st_size <= 64 << 20,
            "running interpreter is not a bounded non-writable ordinary file")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stamp(os.fstat(fd)) == stamp(before), "interpreter changed before open")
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
    require(len(raw) == before.st_size and stamp(before) == stamp(after)
            and stamp(after) == stamp(path.lstat()) and parents == parent_identity(path),
            "running interpreter changed during complete capture")
    observed = {
        "path": str(path), **pin(raw), "mode": stat.S_IMODE(after.st_mode),
        "physical": stamp(after), "parents": parents,
        "observation_kind": "actual-running-interpreter",
        "project_input_ownership_exception": False,
        "executed_python_code_attested": False,
    }
    require(_HOST_INTERPRETER is None or observed == _HOST_INTERPRETER,
            "running interpreter differs from this invocation's complete initial capture")
    return observed


def snapshot_frozen(paths):
    target = str(HOST_INTERPRETER_PATH)
    require(sum(str(Path(path)) == target for path in paths) == 1,
            "the frozen inventory requires its one running interpreter")
    result = snapshot_paths([path for path in paths if str(Path(path)) != target])
    try:
        result["files"][target] = capture_host_interpreter()
    except BaseException as error:
        result["errors"][target] = error_record(error)
    result["files"] = dict(sorted(result["files"].items()))
    return result


def snapshot_source(root):
    """Capture the entire physical source tree, excluding only root Git metadata.

    This is a physical input observation, not Git ancestry or code attestation.
    Every encountered non-Git file retains the unchanged 64 MiB capture bound.
    A distribution without Git metadata is treated in the same way.
    """
    root = Path(root)
    files, directories, errors = {}, {}, {}

    def onerror(error):
        errors[str(error.filename)] = error_record(error)

    try:
        first = root.lstat()
        require(stat.S_ISDIR(first.st_mode), "source root is not an ordinary directory")
        parent_identity(root)
        directories["."] = stamp(first)
    except BaseException as error:
        errors["."] = error_record(error)
        return {"files": files, "directories": directories, "errors": errors}
    for directory, dirs, names in os.walk(root, topdown=True, onerror=onerror, followlinks=False):
        directory = Path(directory)
        if directory == root:
            if ".git" in dirs or ".git" in names:
                try:
                    info = (root / ".git").lstat()
                    require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode),
                            "excluded root Git metadata is not an ordinary file or directory")
                except BaseException as error:
                    errors[".git"] = error_record(error)
                dirs[:] = [name for name in dirs if name != ".git"]
                names[:] = [name for name in names if name != ".git"]
        dirs.sort()
        for name in list(dirs):
            path = directory / name
            relative = path.relative_to(root).as_posix()
            try:
                value = path.lstat()
                require(stat.S_ISDIR(value.st_mode), "source directory is not ordinary")
                directories[relative] = stamp(value)
            except BaseException as error:
                errors[relative] = error_record(error)
                dirs.remove(name)
        for name in sorted(names):
            path = directory / name
            relative = path.relative_to(root).as_posix()
            try:
                _, files[relative] = capture(path)
            except BaseException as error:
                errors[relative] = error_record(error)
    return {"files": dict(sorted(files.items())),
            "directories": dict(sorted(directories.items())), "errors": errors}


def bound(path):
    raw, observed = capture(path)
    return {"path": str(path), **pin(raw)}, observed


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
    row = {"schema": "hepta.private-header-module-process.v1", "phase": phase,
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
        source_before = snapshot_source(source)
        frozen_before = snapshot_frozen(frozen_paths)
        save_json(out / "SOURCE_BEFORE.json", source_before)
        save_json(out / "FROZEN_BEFORE.json", frozen_before)
        if source_before != baseline_source or frozen_before != baseline_frozen:
            raise ValueError("fixed source or producer bytes/physical identity changed before phase")
        spec_raw, _ = capture(out / "SPEC.json")
        argv = [sys.executable, "-I", "-S", "-B", str(HERE / "hia_private_header_core_build_phase.py"),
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
                ("SOURCE_AFTER.json", lambda: snapshot_source(source)),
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

def build_from_components(production_path, expected_sha256, output):
    """Build two objects and link them through the fixed normal component API."""
    global _HOST_INTERPRETER
    from tools.hia_current_core_component_inputs import NormalCoreComponentInputs
    from hepta.hia_private_header_core_contract import CURRENT_SOURCE, PREDECESSOR_SOURCE, CURRENT_PROFILE
    from tools.hia_private_header_core_build_phase import no_ambient_selection

    require(sys.platform == "linux", "the retained component process owner requires Linux")
    require(no_ambient_selection(), "ordinary Core build cannot inherit another native selection")
    out = Path(output).absolute()
    production_path = Path(production_path)
    require(production_path.is_absolute(), "the component production path must be explicit")
    require(not out.is_relative_to(ROOT) and not ROOT.is_relative_to(out)
            and not out.is_relative_to(production_path.parent)
            and not production_path.parent.is_relative_to(out)
            and not production_path.is_relative_to(ROOT),
            "source, original components and fresh build outputs must be disjoint")
    # Refuse incomplete or mismatched cold provenance before creating output.
    selected = NormalCoreComponentInputs(production_path, expected_sha256)
    parent_identity(out)
    out.mkdir(mode=0o700)
    os.umask(0o077)
    result = {
        "schema": "hepta.private-header-module-build-observation.v1",
        "status": "FAIL", "success": False, "phases": [],
        "native_calls_requested": 5, "target_execution_requested": False,
        "target_executed": False, "installed_entry_executed": False,
        "whole_compiler_qualified": False, "cold_qualification_inherited": False,
        "general_recursive_modules_qualified": False,
        "component_manifests_prove_compiler_correctness": False,
        "executed_python_code_attested": False,
        "physical_source_is_complete_repository": False,
        "source_observation_scope": "all physical source files excluding only root Git metadata",
        "ordinary_component_production": selected.identity,
        "ordinary_component_production_rechecked_current_cold": True,
    }
    started = time.monotonic_ns()
    baseline_source = baseline_frozen = None
    frozen_paths = []
    source = ROOT
    try:
        _HOST_INTERPRETER = capture_host_interpreter()
        save_json(out / "HOST_INTERPRETER.json", _HOST_INTERPRETER)
        baseline_source = snapshot_source(source)
        save_json(out / "SOURCE_INITIAL.json", baseline_source)
        require(not baseline_source["errors"], "complete physical source capture failed")
        for path, digest in selected.source_identity.items():
            require(baseline_source["files"].get(path, {}).get("sha256") == digest,
                    "admitted native source is absent or changed in the physical source tree: " + path)
        source_path = source / CURRENT_SOURCE["path"]
        source_raw, _ = capture(source_path)
        require_pin(source_raw, CURRENT_SOURCE)
        predecessor_path = source / PREDECESSOR_SOURCE["path"]
        predecessor_raw, _ = capture(predecessor_path)
        require_pin(predecessor_raw, PREDECESSOR_SOURCE)
        roles = selected.build_roles()
        require(set(roles) == {"frontend", "object", "linker"}, "exact three normal component roles required")
        config = {
            "schema": "hepta.hia.private-header-core-normal-module-inputs.v1",
            "source_root": str(source),
            "source_files": {path: {key: row[key] for key in ("bytes", "sha256", "git_blob", "mode")}
                             for path, row in baseline_source["files"].items()},
            "component_production": {"path": str(production_path), **selected.identity["production"]},
            "component_production_identity": selected.identity,
            "roles": roles, "limits": LIMITS,
            "actual_compiler_source": CURRENT_SOURCE["path"],
            "actual_compiler_source_pin": pin(source_raw),
            "predecessor_compiler_source": PREDECESSOR_SOURCE["path"],
            "predecessor_compiler_source_pin": pin(predecessor_raw),
            "source_profile": CURRENT_PROFILE,
            "host_interpreter": _HOST_INTERPRETER,
            "new_actual_observation": True,
            "historical_physical_stamps_inherited": False,
            "executed_python_code_attested": False,
        }
        config_raw = json_bytes(config)
        save_raw(out / "INPUTS.json", config_raw)
        config_pin = pin(config_raw)
        result["inputs_pin"] = config_pin
        result["limits"] = LIMITS
        save_json(out / "PRODUCER_DATA.json", selected.identity)
        frozen_paths = list(selected.paths())
        frozen_paths.extend((out / "INPUTS.json", out / "HOST_INTERPRETER.json",
                             HOST_INTERPRETER_PATH))
        # Selected originals are not copied into alternate role manifests.
        selections = {
            short: {"manifest": bound(Path(value["manifest_original"]))[0],
                    "component_image": bound(Path(value["image_original"]))[0]}
            for short, value in roles.items()
        }
        frozen_paths = list(dict.fromkeys(frozen_paths))
        baseline_frozen = snapshot_frozen(frozen_paths)
        save_json(out / "FROZEN_INITIAL.json", baseline_frozen)
        require(not baseline_frozen["errors"], "complete normal producer input capture failed")
        stage_paths = {}
        for index, phase in enumerate(PHASES):
            selected.check()
            stage = out / (str(index).zfill(2) + "-" + phase)
            stage.mkdir(mode=0o700)
            spec = {"schema": "hepta.private-header-module-phase-inputs.v1",
                    "phase": phase, "inputs_pin": config_pin,
                    "config": {"path": str(out / "INPUTS.json"), **config_pin}}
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
        count = sum(row["completed_native_component_calls"] for row in result["phases"])
        if count != 5:
            raise ValueError("actual completed component call count differs")
        result["completed_native_component_calls"] = count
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
        try:
            selected.check()
            result["ordinary_component_production_unchanged"] = True
        except BaseException as error:
            errors["normal_component_production"] = error_record(error)
            result["ordinary_component_production_unchanged"] = False
        if source is not None:
            try:
                after = snapshot_source(source)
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
                                 and result.get("frozen_inputs_unchanged") is True
                                 and result.get("ordinary_component_production_unchanged") is True)
        if not result["success"]:
            result["status"] = "FAIL"
        try:
            save_json(out / "RESULT.json", result)
        except BaseException as error:
            result["success"] = False
            result["status"] = "FAIL"
            print(json.dumps({"unwritten_result": result, "write_error": error_record(error)}, sort_keys=True))
    if not result["success"]:
        return result, None

    # Selection only parses the actual source, objects, payload and receipts.
    # The completed construction observation stays separate from publication.
    publication = {"schema": "hepta.hia.private-header-core-compiler-build-publication.v1",
                   "success": False, "target_executed": False,
                   "default_provider_activated": False}
    manifest_path = out / "compiler-manifest.json"
    try:
        from hepta.hia_private_header_core_compiler import prepare_compiler_manifest
        manifest_raw = prepare_compiler_manifest(out)
        publication["manifest"] = save_raw(manifest_path, manifest_raw)
        selected.check()
        require(snapshot_source(source) == baseline_source, "source changed during final manifest publication")
        publication["success"] = True
    except BaseException as error:
        publication["first_exception"] = {**error_record(error), "traceback": traceback.format_exc()}
    try:
        save_json(out / "BUILD_PUBLICATION.json", publication)
    except BaseException as error:
        publication["success"] = False
        print(json.dumps({"unwritten_publication": publication, "write_error": error_record(error)}, sort_keys=True))
    return result, manifest_path if publication["success"] else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--components-record", type=Path, required=True)
    parser.add_argument("--components-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result, manifest = build_from_components(args.components_record, args.components_sha256, args.output)
    print(json.dumps({"success": result["success"] and manifest is not None,
                      "construction_success": result["success"],
                      "compiler_manifest": str(manifest) if manifest is not None else None,
                      "target_executed": False, "default_provider_activated": False}, sort_keys=True))
    return 0 if result["success"] and manifest is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
