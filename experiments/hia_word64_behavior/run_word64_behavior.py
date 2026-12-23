#!/usr/bin/env python3
"""Compile complete fixed HIA sources and execute their admitted classic bridges.

Existing current word64 and classic-bridge drivers perform all compilation and
ABI conversion. This entry adds only fixed finite target behavior observation.
"""
from __future__ import annotations
import argparse
import ctypes
import importlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
import types

HERE = Path(__file__).resolve().parent


def admission_module():
    package = "_hia_current_word64_behavior_profile"
    if package not in sys.modules:
        module = types.ModuleType(package)
        module.__path__ = [str(HERE)]
        module.__package__ = package
        sys.modules[package] = module
    if sys.modules[package].__path__ != [str(HERE)]:
        raise ValueError("word64 behavior package origin differs")
    module = importlib.import_module(package + ".behavior_admission")
    if Path(module.__file__).resolve() != HERE / "behavior_admission.py":
        raise ValueError("word64 behavior admission origin differs")
    return module


def child(compiler_root, path, expected_sha):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    p = admission_module()
    a, folder = p.current(), path.parent
    root, observer, _transport, selection, _pipeline, chain, _behavior = a.bootstrap(compiler_root, folder)
    a.require(folder == Path.cwd() and path.name == "request.json", "private word64 target request required")
    # Suppress pipe-based core handlers as well as file cores. This does not
    # alter the observed SIGILL/SIGSEGV or the original process/stack limits.
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    a.require(libc.prctl(4, 0, 0, 0, 0) == 0, "native behavior dumpability control unavailable")
    request_file = selection.capture_file(path, 65536)
    a.require(a.check_digest(expected_sha) and a.digest(request_file.raw) == expected_sha,
              "explicit word64 target request digest differs")
    value = a.document(request_file.raw)
    p.validate_request(value, root)
    rows, image, origin, captures = p.child_inputs(folder, value, observer, selection, chain)
    observations, status, error = [], "HOLD", None
    try:
        owned = p.sibling("owned_behavior")
        active_pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
        a.require(a.digest(active_pins.raw) == value["source_map_sha256"], "pre-entry compiler source map differs")
        observer.check_import_origins(active_pins.raw)
        probe = owned.AdmittedClassicProbe(folder, value["kind"], value["group"],
            image, origin, expected_sha, value["group_sha256"])
        for index, case in enumerate(rows):
            row, output, workspace = probe.invoke(index)
            observations.append(row)
            a.require(case.expected_signal is None and case.expected is not None
                and (row["core_u32"], output, workspace) == case.expected,
                "actual classic target return differs from the independent complete byte oracle")
        a.require(len(observations) == len(rows), "all fixed native target returns required")
        status = "FIXED_CLASSIC_BEHAVIOR_RETURNS_PASS"
    except BaseException as caught:
        error = {"type": type(caught).__name__, "message": str(caught)}
        raise
    finally:
        # A real signal cannot reach this block. Its parent admits the actual
        # supervisor signal and pre-entry persistent physical allocations.
        for item in (request_file, *captures):
            item.recheck()
        a.require(chain.snapshot(observer, selection)[0] == selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES).raw
            and p.snapshot(selection, observer)[0] == selection.capture_file(folder / "behavior-driver-map.json", 65536).raw,
            "current behavior source inventory changed")
        observer.save(folder / "native-result.json", observer.canonical({"schema": p.CHILD_SCHEMA, "status": status,
            "request_sha256": expected_sha, "kind": value["kind"], "group": value["group"],
            **{key: value[key] for key in p.HASH_FIELDS}, "observations": observations,
            "completed_native_calls": len(observations), "error": error,
            "retained_inputs_unchanged": True, "target_image_executed": bool(observations)}))
        print(json.dumps({"status": status, "completed_native_calls": len(observations)}), flush=True)


def invoke_existing(command, folder, label):
    """Run an existing parent driver; its native child keeps its own 20/10/3."""
    stdout, stderr = folder / (label + ".stdout.raw"), folder / (label + ".stderr.raw")
    print(json.dumps({"stage": label, "status": "EXISTING_DRIVER_STARTED", "folder": str(folder)}), flush=True)
    with stdout.open("xb") as out, stderr.open("xb") as err:
        result = subprocess.run(command, cwd=folder, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
            stdin=subprocess.DEVNULL, stdout=out, stderr=err, check=False)
    if result.returncode != 0:
        raise ValueError("existing complete " + label + " driver failed with exit " + str(result.returncode))


def target_group(prepared, name, folder):
    p, context = admission_module(), prepared["context"]
    a, observer, selection = p.current(), context.observer, context.selection
    folder.mkdir(mode=0o700, exist_ok=False)
    request = p.group_request(prepared, name)
    _rows, group = p.validate_request(request, context.root)
    for filename, raw in {**prepared["files"], "group.json": group}.items():
        observer.save(folder / filename, raw)
    raw = observer.canonical(request)
    observer.save(folder / "request.json", raw)
    from tools.hia_selfhost_process_owner import run_owned
    owner = run_owned([sys.executable, "-I", "-B", str(HERE / "run_word64_behavior.py"),
        "--compiler-root", str(context.root), "--child", str(folder / "request.json"), "--request-sha256", a.digest(raw)],
        cwd=folder, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
            "HIA_COMPILER_MODULE_V4_OUTPUT": str(folder), "HIA_COMPILER_MODULE_V5_OUTPUT": str(folder)},
        stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw", receipt_path=folder / "owner.json",
        qualification_seconds=20, cleanup_seconds=3)
    original = None
    if request["expected_signal"] is None:
        a.require(observer.owner_completed(owner), "fixed classic target failed its original process owner")
        original = selection.capture_file(folder / "native-result.json", 4 << 20)
    declared = {"group": name, "owner": owner, "native_report_sha256": None if original is None else a.digest(original.raw)}
    result, tree, captures = p.reconcile_group(prepared, folder, declared)
    for item in captures:
        item.recheck()
    if original is not None:
        original.recheck()
    tree.recheck()
    del captures
    return {"declared": declared, "result": result}, tree


def run(root, baseline, baseline_sha, generations, generations_sha, object_folder, object_sha, packer_folder, packer_sha, output, *, frontend_folder=None, frontend_sha=None):
    p = admission_module()
    a, cases = p.current(), p.sibling("behavior_cases")
    a.require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated complete behavior driver required")
    root, output = root.resolve(strict=True), output.resolve()
    object_folder, packer_folder = object_folder.resolve(strict=True), packer_folder.resolve(strict=True)
    a.require((frontend_folder is None) == (frontend_sha is None)
        and (frontend_sha is None or a.check_digest(frontend_sha)), "explicit frontend folder and digest required together")
    if frontend_folder is not None:
        frontend_folder = Path(frontend_folder).resolve(strict=True)
    a.require(all(a.check_digest(value) for value in (baseline_sha, generations_sha, object_sha, packer_sha)),
              "all original predecessor report digests are required")
    original_folders = (root, HERE, a.HERE, p.bridge().HERE, p.bridge().word64().HERE,
        baseline.resolve(strict=True), generations.resolve(strict=True), object_folder, packer_folder)
    a.require(all(output != path and path not in output.parents and output not in path.parents for path in original_folders),
              "fresh behavior evidence must be outside every admitted source/predecessor directory")
    if frontend_folder is not None:
        a.require(output != frontend_folder and frontend_folder not in output.parents and output not in frontend_folder.parents,
                  "fresh behavior output must be outside the explicit frontend origin")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    started = time.monotonic_ns()
    context = a.CurrentG3(root, baseline, baseline_sha, generations, generations_sha, output)
    observer, selection = context.observer, context.selection
    driver_raw, driver_caps = p.snapshot(selection, observer)
    observer.save(output / "behavior-driver-map.json", driver_raw)
    saved_driver = selection.capture_file(output / "behavior-driver-map.json", 65536)
    a.require(saved_driver.raw == driver_raw, "saved behavior source map differs")
    source_folder = output / "sources"
    source_folder.mkdir(mode=0o700)
    sources = {}
    for kind in cases.KINDS:
        raw, _core, facts = cases.document(kind)
        path = source_folder / (kind + ".hepta")
        observer.save(path, raw)
        item = selection.capture_file(path, a.LIMIT)
        a.require(item.raw == raw, "saved complete behavior source differs")
        sources[kind] = item, facts
    report = {"schema": p.REPORT_SCHEMA, "status": "HOLD", "source_root": str(root), "driver_root": str(HERE),
        "baseline": {"folder": str(context.baseline), "report_sha256": baseline_sha},
        "generations": {"folder": str(context.generations), "report_sha256": generations_sha},
        "object": {"folder": str(object_folder), "report_sha256": object_sha},
        "slot_packer": {"folder": str(packer_folder), "report_sha256": packer_sha},
        "behavior_driver_source_map_sha256": a.digest(driver_raw), "budgets_per_owned_process": dict(a.BUDGETS),
        "all_160_predecessor_calls_admitted": True, "target_image_executed": None,
        "whole_product_native_complete": False, "full_cold_qualification_passed": False,
        "ordinary_compiler_profile_changed": False, "all_input_termination_proved": False,
        "valid_buffer_extents_above_4_GiB_tested": False, "guard_page_qualification_claimed": False,
        "checked_add_and_void_callee_support_claimed": False, "fixtures": {}, "totals": {}}
    retained = [context, saved_driver, *driver_caps, *(row[0] for row in sources.values())]
    entries = returns = compile_count = bridge_count = 0
    try:
        for kind in cases.KINDS:
            source, facts = sources[kind]
            stage = output / kind
            stage.mkdir(mode=0o700)
            common = ["--compiler-root", str(root), "--baseline", str(context.baseline), "--baseline-report-sha256", baseline_sha,
                "--generations", str(context.generations), "--generations-report-sha256", generations_sha]
            invoke_existing([sys.executable, "-I", "-B", str(p.bridge().word64().HERE / "run_word64_consumer.py"), *common,
                "--object", str(object_folder), "--object-report-sha256", object_sha,
                *([] if frontend_folder is None else ["--frontend", str(frontend_folder), "--frontend-report-sha256", frontend_sha]),
                "--source", str(source.path), "--source-sha256", a.digest(source.raw), "--namespace", p.namespace(kind),
                "--parts", str(facts["parts"]), "--output", str(stage / "consumer")], stage, "consumer")
            compile_report = selection.capture_file(stage / "consumer/report.json", 2 << 20)
            consumer_sha = a.digest(compile_report.raw)
            invoke_existing([sys.executable, "-I", "-B", str(p.bridge_driver().__file__), *common,
                "--consumer", str(stage / "consumer"), "--consumer-report-sha256", consumer_sha,
                "--packer", str(packer_folder), "--packer-report-sha256", packer_sha,
                "--output", str(stage / "bridge")], stage, "bridge")
            bridge_report = selection.capture_file(stage / "bridge/bridge.json", 2 << 20)
            bridge_sha = a.digest(bridge_report.raw)
            prepared = p.prepare_fixture(context, kind, source.path, stage / "consumer", consumer_sha,
                stage / "bridge", bridge_sha, object_folder, object_sha, packer_folder, packer_sha)
            compile_report.recheck()
            bridge_report.recheck()
            fixture = {"source_sha256": a.digest(source.raw), "source_facts": facts,
                "consumer_report_sha256": consumer_sha, "bridge_report_sha256": bridge_sha,
                "image_sha256": a.digest(prepared["image"]), "compile_native_calls": 2 * facts["parts"] + 2,
                "bridge_native_calls": 25, "groups": []}
            report["fixtures"][kind] = fixture
            for name, _rows in cases.groups(kind):
                value, tree = target_group(prepared, name, stage / ("target-" + name))
                fixture["groups"].append(value)
                retained.append(tree)
                entries += value["result"]["native_entries"]
                returns += value["result"]["native_returns"]
                print(json.dumps({"kind": kind, "group": name, **value["result"]}), flush=True)
            p.recheck(prepared)
            retained.extend((compile_report, bridge_report, *prepared["captures"]))
            for name in ("consumer.stdout.raw", "consumer.stderr.raw", "bridge.stdout.raw", "bridge.stderr.raw"):
                retained.append(selection.capture_file(stage / name, 4 << 20))
            compile_count += fixture["compile_native_calls"]
            bridge_count += 25
        totals = {"source_compile_native_calls": compile_count, "classic_bridge_native_calls": bridge_count,
            "target_native_entries": entries, "target_native_returns": returns, "expected_target_signals": entries - returns}
        a.require(totals == {"source_compile_native_calls": 68, "classic_bridge_native_calls": 175,
            "target_native_entries": 1183, "target_native_returns": 1109, "expected_target_signals": 74},
            "every original fixed source, bridge and target entry required")
        for item in retained:
            item.recheck()
        a.require(p.snapshot(selection, observer)[0] == driver_raw, "complete behavior driver source changed")
        report.update(status=p.STATUS, totals=totals, target_image_executed=True)
    except BaseException as caught:
        report["error"] = {"type": type(caught).__name__, "message": str(caught)}
        raise
    finally:
        report["complete_request_wall_ns"] = time.monotonic_ns() - started
        report["scope"] = p.SCOPE
        observer.save(output / "behavior.json", observer.canonical(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-root", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--baseline-report-sha256")
    parser.add_argument("--generations", type=Path)
    parser.add_argument("--generations-report-sha256")
    parser.add_argument("--object", type=Path)
    parser.add_argument("--object-report-sha256")
    parser.add_argument("--frontend", type=Path)
    parser.add_argument("--frontend-report-sha256")
    parser.add_argument("--packer", type=Path)
    parser.add_argument("--packer-report-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.compiler_root, args.child, args.request_sha256)
    else:
        if any(value is None for value in (args.baseline, args.baseline_report_sha256, args.generations,
            args.generations_report_sha256, args.object, args.object_report_sha256, args.packer, args.packer_report_sha256, args.output)):
            parser.error("actual complete current predecessors, object and G3 slot packer with explicit digests required")
        result = run(args.compiler_root, args.baseline, args.baseline_report_sha256, args.generations,
            args.generations_report_sha256, args.object, args.object_report_sha256, args.packer, args.packer_report_sha256, args.output,
            frontend_folder=args.frontend, frontend_sha=args.frontend_report_sha256)
        print(json.dumps({"status": result["status"], "totals": result["totals"]}), flush=True)


if __name__ == "__main__":
    main()
