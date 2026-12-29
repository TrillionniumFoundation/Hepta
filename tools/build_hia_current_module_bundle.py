"""Build complete current-module installations in one retained original directory.

This entry orchestrates the existing native builders. It neither relocates
their evidence nor replaces their selectors. The result is an index of exact
outer manifests, not a new producer authority or a Worker qualification.
"""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout, redirect_stderr
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_current_module_sources import (
    current_module_profiles, MODULE_CORE_SOURCE_COUNT_V3,
)
from hepta import hia_module_compiler_v9_producer as module
from hepta import hia_module_compiler_v9_core_producer as core
from hepta import hia_module_compiler_v9_generation_producer as m3
from hepta import hia_module_compiler_v9_generation_core_producer as m3_core
from hepta import hia_module_compiler_v9_generation_json_producer as m3_json
from experiments.hia_compiler_modules_v5_workspace.owner_selection import capture_file
from experiments.hia_compiler_modules_v5_workspace.owner_build import compiler_inputs
from experiments.hia_compiler_modules_v9_generations import run as generation
from tools.hia_selfhost_process_owner import run_owned

SCHEMA = "hepta.hia.current-module-bundle-result.v1"
# Five complete builder CLIs use the original source owner's 180-second cap.
# Generations reuse their own controller's full 180/3 without a second owner.
# Every inner native 20/3 budget remains unchanged.
STAGE_OBSERVATION_SECONDS = 180
CLEANUP_SECONDS = 3
_PROFILE_STAGE = {
    "classic-v9": "m0",
    "classic-v9-native-core": "m0-core",
    "classic-v9-generational": "m3",
    "classic-v9-generational-native-core": "m3-core",
    "classic-v9-generational-native-json-core": "m3-json",
}
_STAGE_ORDER = ("m0", "m0-core", "generations", "m3", "m3-core", "m3-json")
_DEPENDENCIES = {
    "m0": (), "m0-core": ("m0",), "generations": ("m0",),
    "m3": ("generations",), "m3-core": ("m3",), "m3-json": ("m3-core",),
}
_BUILDERS = {
    "m0": "experiments/hia_compiler_modules_v9_worker/build.py",
    "m0-core": "experiments/hia_compiler_modules_v9_worker/build_core_profile.py",
    "generations": "experiments/hia_compiler_modules_v9_generations/run.py",
    "m3": "experiments/hia_compiler_modules_v9_generations/build_installation.py",
    "m3-core": "experiments/hia_compiler_modules_v9_generations/build_core_profile.py",
    "m3-json": "experiments/hia_compiler_modules_v9_generations/build_json_core_profile.py",
}
_INSTALLATIONS = {
    "m0": ("module-manifest.json", "CURRENT_V9_MODULE_WORKER_INSTALLATION_PUBLISHED",
           module.ModuleV9Selection),
    "m0-core": ("module-core-manifest.json", "CURRENT_V9_NATIVE_CORE_COMPOSITION_PUBLISHED",
                core.ModuleV9CoreSelection),
    "m3": (m3.MANIFEST_NAME, "CURRENT_V9_GENERATION_INSTALLATION_PUBLISHED",
           m3.ModuleV9GenerationSelection),
    "m3-core": (m3_core.MANIFEST_NAME, "CURRENT_M3_NATIVE_CORE_COMPOSITION_PUBLISHED",
                m3_core.ModuleV9GenerationCoreSelection),
    "m3-json": (m3_json.MANIFEST_NAME, "CURRENT_M3_NATIVE_JSON_CORE_COMPOSITION_PUBLISHED",
                m3_json.ModuleV9GenerationJsonSelection),
}
require, wire, save = generation.require, generation.wire, generation.save


def digest(raw):
    return sha256(raw).hexdigest()


def exact_hex(value, length):
    return type(value) is str and len(value) == length and all(c in "0123456789abcdef" for c in value)


def requested_profiles(profiles, all_profiles):
    require(type(all_profiles) is bool, "explicit all-profiles boolean required")
    rows = current_module_profiles()
    require(tuple(row["key"] for row in rows) == tuple(_PROFILE_STAGE),
            "current-module build routes need an explicit source review")
    require(type(profiles) in (list, tuple) and
            all(type(value) is str for value in profiles), "explicit current-module profiles required")
    require((all_profiles and not profiles) or (not all_profiles and bool(profiles)),
            "choose explicit profiles or all-profiles")
    require(len(set(profiles)) == len(profiles), "duplicate current-module profile")
    by_profile = {row["profile"]: row for row in rows}
    require(all(value in by_profile for value in profiles), "unknown current-module profile")
    return tuple(rows if all_profiles else (by_profile[value] for value in profiles))


def stage_plan(rows):
    needed = set()
    def add(stage):
        for dependency in _DEPENDENCIES[stage]:
            add(dependency)
        needed.add(stage)
    for row in rows:
        require(row["key"] in _PROFILE_STAGE, "undeclared current-module build route")
        add(_PROFILE_STAGE[row["key"]])
    return tuple(stage for stage in _STAGE_ORDER if stage in needed)


def preflight(args):
    rows = requested_profiles(args.profile, args.all_profiles)
    require(exact_hex(args.expected_head, 40), "exact lowercase expected-head required")
    require(exact_hex(args.cold_report_sha256, 64), "exact cold-report-sha256 required")
    require(sys.platform == "linux" and platform.machine() == "x86_64",
            "current-module installation requires Linux x86_64")
    require(not any(name.startswith(("HEPTA_", "HIA_")) for name in os.environ),
            "ambient HIA selections are not installation inputs")
    output, cold = args.output, args.cold_report
    require(output.is_absolute() and output.resolve() == output and
            output.parent.resolve(strict=True) == output.parent and
            not os.path.lexists(output), "fresh canonical external output required")
    require(output != ROOT and ROOT not in output.parents and output not in ROOT.parents,
            "bundle output must not overlap its source checkout")
    require(cold.is_absolute() and cold.resolve(strict=True) == cold and
            output != cold and output not in cold.parents,
            "original external cold report required")
    require(all(policy.ROOT == ROOT for policy in (module, core, m3, m3_core, m3_json)) and
            generation.EXPERIMENT_ROOT == ROOT, "bundle implementations belong to another checkout")
    generation.ordinary_git(ROOT)
    checkout = generation.git_identity(ROOT, clean=True, expected_head=args.expected_head)
    source_raw, source_captures = module.capture_sources()
    cold_capture = capture_file(cold, 8 << 20)
    require(digest(cold_capture.raw) == args.cold_report_sha256, "cold report differs from operator pin")
    document = json.loads(cold_capture.raw)
    require(type(document) is dict and type(document.get("nested_report")) is str,
            "complete original cold report required")
    nested = Path(document["nested_report"])
    require(nested.is_absolute() and nested.resolve(strict=True) == nested and
            output not in nested.parents, "original cold qualification path required")
    compiler = nested.parent / "qualification.evidence/B3.image.bin"
    seed, seed_captures = compiler_inputs(compiler, cold)
    require(seed["cold-report.json"] == cold_capture.raw, "cold input changed during admission")
    for item in (cold_capture, *seed_captures):
        item.recheck()
    return rows, checkout, source_raw, source_captures, (cold_capture, *seed_captures), digest(seed["compiler.image.bin"])


def stage_argv(stage, args, output, admitted):
    require(stage in _STAGE_ORDER, "undeclared installation stage")
    flags = ("-I", "-B") if stage == "m0" else ("-I", "-S", "-B")
    argv = [sys.executable, *flags, str(ROOT / _BUILDERS[stage])]
    folder = output / "builds" / stage
    if stage == "m0":
        argv += ["--root", str(ROOT), "--cold", str(args.cold_report),
                 "--expected-head", args.expected_head]
    elif stage == "generations":
        previous = admitted["m0"]
        argv += ["--baseline-root", str(ROOT), "--expected-baseline-head", args.expected_head,
                 "--module-manifest", previous["manifest"],
                 "--module-manifest-sha256", previous["manifest_sha256"]]
    elif stage == "m3":
        previous, generation_record = admitted["m0"], admitted["generations"]
        argv += ["--generation-root", str(output / "builds/generations"),
                 "--expected-generation-inputs-sha256", generation_record["inputs_sha256"],
                 "--expected-generation-result-sha256", generation_record["result_sha256"],
                 "--module-manifest", previous["manifest"],
                 "--module-manifest-sha256", previous["manifest_sha256"],
                 "--expected-head", args.expected_head]
    else:
        previous = admitted[{"m0-core": "m0", "m3-core": "m3", "m3-json": "m3-core"}[stage]]
        flag = "--core-manifest" if stage == "m3-json" else "--module-manifest"
        argv += [flag, previous["manifest"], flag + "-sha256", previous["manifest_sha256"],
                 "--expected-head", args.expected_head]
        if stage == "m0-core":
            row = next(row for row in current_module_profiles() if row["key"] == "classic-v9-native-core")
            contract_args = row["current_native_core_build_arguments"]
            require(contract_args == ["--source-count-contract", MODULE_CORE_SOURCE_COUNT_V3],
                    "current native Core requires its explicit complete-capture contract")
            argv += contract_args
    return argv + ["--output", str(folder)]


def capture_stage_owner(owner, paths, argv, cwd):
    generation.validate_owner(owner, seconds=STAGE_OBSERVATION_SECONDS)
    captures = tuple(capture_file(path, 8 << 20) for path in paths)
    receipt, request = (json.loads(captured.raw) for captured in captures[:2])
    require(type(receipt) is dict and type(request) is dict and
            not ({"supervisor_returncode", "receipt_sha256"} & receipt.keys()) and
            receipt.get("request_sha256") == digest(captures[1].raw) and
            wire(owner) == wire({**receipt, "supervisor_returncode": 0,
                                "receipt_sha256": digest(captures[0].raw)}),
            "stage owner receipt differs")
    expected_request = {
        "command": argv, "cwd": str(cwd.absolute()), "env": dict(generation.CLEAN_ENV),
        "receipt_path": str(paths[0].absolute()), "stdout_path": str(paths[2].absolute()),
        "stderr_path": str(paths[3].absolute()),
        "qualification_seconds": STAGE_OBSERVATION_SECONDS, "cleanup_seconds": CLEANUP_SECONDS,
    }
    require(wire({key: request.get(key) for key in expected_request}) == wire(expected_request),
            "stage original owner request differs")
    return captures


def run_generation_stage(argv, output, process):
    # Reuse the original orchestration in this already isolated CLI. An outer
    # 180-second process would shorten its existing controller's full 180/3.
    require(argv[:5] == [sys.executable, "-I", "-S", "-B",
                        str(ROOT / _BUILDERS["generations"])],
            "original generation entry required")
    folder = output / "builds" / "generations"
    paths = (folder / "controller-owner.json", folder / "controller-owner.json.request.json",
             folder / "controller.stdout.raw", folder / "controller.stderr.raw")
    entry_paths = (process / "entry.stdout", process / "entry.stderr")
    saved_path_object, saved_path = sys.path, list(sys.path)
    environment_names = ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")
    saved_environment = {name: os.environ.get(name) for name in environment_names}
    runtime_restored = False
    try:
        try:
            with entry_paths[0].open("x", encoding="utf-8") as stdout:
                with entry_paths[1].open("x", encoding="utf-8") as stderr:
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        returncode = generation.main(argv[5:])
        finally:
            # Standalone CLI exit used to discard these bootstrap-local values.
            # Do not clear ambient selectors before the original main guard.
            sys.path = saved_path_object
            sys.path[:] = saved_path
            for name, value in saved_environment.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
            runtime_restored = True
        require(type(returncode) is int and returncode == 0, "original generation entry failed")
        result = capture_file(folder / "result.json", 1 << 20)
        value = json.loads(result.raw)
        require(type(value) is dict and value.get("status") == "EXPERIMENT_COMPLETED"
                and type(value.get("owner")) is dict, "original generation result required")
        owner = value["owner"]
        captures = capture_stage_owner(owner, paths, argv + ["--controller"], folder)
        captures += (result, *(capture_file(path, 8 << 20) for path in entry_paths))
        return {"stage": "generations", "argv": argv, "owner": owner,
                "owner_scope": "original-generation-controller", "outer_owner_added": False,
                "entry_returncode": returncode, "entry_runtime_restored": runtime_restored,
                "observation_seconds": STAGE_OBSERVATION_SECONDS,
                "original_generation_seconds": 180,
                "original_native_seconds": 20, "original_cleanup_seconds": 3}, captures
    except BaseException as error:
        retained, capture_errors = {}, []
        for path in (*entry_paths, *paths, folder / "result.json"):
            if os.path.lexists(path):
                try:
                    item = capture_file(path, 8 << 20)
                    retained[str(path)] = generation.file_pin(item)
                except BaseException as closing:
                    capture_errors.append({"path": str(path), "error": type(closing).__name__ + ": " + str(closing)})
        save(process / "generation-entry-failure.json", wire({
            "schema": SCHEMA, "stage": "generations", "status": "HOLD",
            "error": type(error).__name__ + ": " + str(error),
            "outer_owner_added": False, "original_controller_seconds": 180,
            "original_cleanup_seconds": 3, "entry_runtime_restored": runtime_restored,
            "retained": retained, "capture_errors": capture_errors}))
        raise


def run_stage(stage, args, output, admitted):
    argv = stage_argv(stage, args, output, admitted)
    process = output / "processes" / stage
    process.mkdir(mode=0o700)
    if stage == "generations":
        return run_generation_stage(argv, output, process)
    owner = run_owned(argv, cwd=output, env=dict(generation.CLEAN_ENV),
        stdout_path=process / "stdout", stderr_path=process / "stderr",
        receipt_path=process / "owner.json",
        qualification_seconds=STAGE_OBSERVATION_SECONDS, cleanup_seconds=CLEANUP_SECONDS)
    paths = tuple(process / name for name in ("owner.json", "owner.json.request.json", "stdout", "stderr"))
    captures = capture_stage_owner(owner, paths, argv, output)
    return {"stage": stage, "argv": argv, "owner": owner,
            "owner_scope": "complete-builder-cli", "outer_owner_added": True,
            "observation_seconds": STAGE_OBSERVATION_SECONDS,
            "original_generation_seconds": None,
            "original_native_seconds": 20, "original_cleanup_seconds": 3}, captures


def admit_generation(folder):
    inputs = capture_file(folder / "inputs.json", 1 << 20)
    result = capture_file(folder / "result.json", 1 << 20)
    report = capture_file(folder / "report.json", 8 << 20)
    value, observed = json.loads(result.raw), json.loads(report.raw)
    require(type(value) is dict and value.get("status") == "EXPERIMENT_COMPLETED" and
            value.get("report_sha256") == digest(report.raw) and
            type(observed) is dict and observed.get("status") == "PASS" and
            observed.get("completed_transitions") == 3 and observed.get("completed_native_calls") == 175,
            "complete original M0-to-M3 result required")
    return {"inputs_sha256": digest(inputs.raw), "result_sha256": digest(result.raw),
            "report_sha256": digest(report.raw)}, (inputs, result, report)


def admit_installation(stage, folder, checkout, admitted):
    name, status, selection_type = _INSTALLATIONS[stage]
    result = capture_file(folder / "installation-result.json", 1 << 20)
    value = json.loads(result.raw)
    manifest = folder / "installation-files" / name
    require(type(value) is dict and value.get("status") == status and
            value.get("manifest") == str(manifest) and exact_hex(value.get("manifest_sha256"), 64),
            "original complete outer installation result required")
    captured = capture_file(manifest, module.MANIFEST_LIMIT)
    require(digest(captured.raw) == value["manifest_sha256"], "outer manifest result binding differs")
    selected = selection_type(manifest, value["manifest_sha256"])
    if stage in ("m0", "m0-core"):
        base = selected if stage == "m0" else selected.module_selection
        require(base.proof["head"] == checkout["head"] and
                base.proof["source_checkout"]["head"] == checkout["head"] and
                base.proof["source_checkout"]["tree"] == checkout["tree"],
                "installed M0 belongs to another source HEAD/tree")
        if stage == "m0-core":
            require(base.sha256 == admitted["m0"]["manifest_sha256"] and
                    core.source_count_contract_for_manifest(selected.value) == MODULE_CORE_SOURCE_COUNT_V3,
                    "native Core must retain this M0 and the declared v3 capture")
    elif stage == "m3":
        require(selected.checkout == checkout and
                selected.value["baseline_module_manifest"] == admitted["m0"]["manifest"] and
                selected.baseline.sha256 == admitted["m0"]["manifest_sha256"] and
                selected.value["generation_inputs_sha256"] == admitted["generations"]["inputs_sha256"] and
                selected.value["generation_result_sha256"] == admitted["generations"]["result_sha256"],
                "M3 installation belongs to another original build or source")
    elif stage == "m3-core":
        require(selected.module_selection.checkout == checkout and
                str(selected.module_path) == admitted["m3"]["manifest"] and
                selected.module_selection.sha256 == admitted["m3"]["manifest_sha256"],
                "native Core must retain this original M3 outer manifest")
    else:
        require(selected.module_selection.checkout == checkout and
                str(selected.core_path) == admitted["m3-core"]["manifest"] and
                selected.core_selection.sha256 == admitted["m3-core"]["manifest_sha256"],
                "private JSON must retain this original M3 Core outer manifest")
    selected.check()
    return {"manifest": str(manifest), "manifest_sha256": value["manifest_sha256"],
            "installation": selected.identity()}, selected, (result, captured)


def close_inputs(checkout, source_raw, source_captures, held, selections):
    for selected in selections:
        selected.check()
    for item in held:
        item.recheck()
    m3.check_snapshots([(item, module.SOURCE_FILE_LIMIT) for item in source_captures])
    require(module.capture_sources()[0] == source_raw and
            generation.git_identity(ROOT, clean=True, expected_head=checkout["head"]) == checkout,
            "bundle source, original checkout or retained input changed")


def build_bundle(args):
    rows, checkout, source_raw, source_captures, seed_captures, compiler_sha = preflight(args)
    output = args.output
    output.mkdir(mode=0o700)
    (output / "builds").mkdir(mode=0o700)
    (output / "processes").mkdir(mode=0o700)
    held, selections, admitted, stages = list(seed_captures), [], {}, []
    try:
        save(output / "source-before.json", source_raw)
        for stage in stage_plan(rows):
            record, captures = run_stage(stage, args, output, admitted)
            stages.append(record)
            held.extend(captures)
            folder = output / "builds" / stage
            if stage == "generations":
                admitted[stage], captures = admit_generation(folder)
            else:
                admitted[stage], selected, captures = admit_installation(stage, folder, checkout, admitted)
                selections.append(selected)
            held.extend(captures)
        close_inputs(checkout, source_raw, source_captures, held, selections)
        save(output / "source-after.json", source_raw)
        result = {"schema": SCHEMA, "status": "CURRENT_MODULE_BUNDLE_BUILT",
            "checkout": checkout, "cold_report": str(args.cold_report),
            "cold_report_sha256": args.cold_report_sha256, "cold_b3_sha256": compiler_sha,
            "source_map_sha256": digest(source_raw), "stages": stages,
            "profiles": [{"profile": row["profile"], "backend": "current-module",
                          **admitted[_PROFILE_STAGE[row["key"]]]} for row in rows],
            "scope": {"qualification": "development", "index_is_producer_authority": False,
                "physical_custody_restored_by_copy": False, "default_selected": False,
                "worker_qualified": False, "mcp_qualified": False, "execution_authority": False,
                "release_qualified": False, "general_refinement_proved": False},
            "source_and_inputs_unchanged": True}
        save(output / "bundle-result.json", wire(result))
        return result
    except BaseException as error:
        closure_error = None
        try:
            close_inputs(checkout, source_raw, source_captures, held, selections)
        except BaseException as closing:
            closure_error = type(closing).__name__ + ": " + str(closing)
        save(output / "bundle-failure.json", wire({"schema": SCHEMA, "status": "HOLD",
            "error": type(error).__name__ + ": " + str(error), "closure_error": closure_error,
            "completed_stages": stages, "bundle_published": False}))
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--profile", action="append", default=[],
                       help="exact declared current-module profile; repeat for an explicit subset")
    group.add_argument("--all-profiles", action="store_true")
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--cold-report-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    require(sys.flags.isolated and sys.flags.no_site and sys.flags.optimize == 0 and
            sys.dont_write_bytecode, "run the bundle builder with -I -S -B")
    try:
        result = build_bundle(args)
    except (ValueError, OSError, RuntimeError) as error:
        print(type(error).__name__ + ": " + str(error), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
