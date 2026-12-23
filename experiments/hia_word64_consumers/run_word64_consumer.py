#!/usr/bin/env python3
"""Compile a complete v8/v9 source with current G3 and an admitted word64 object.

All target functions, SCCs, operations, original capacities and physical output
checks remain. The original profile replaces only the object owner. Supplying
both explicit frontend arguments selects the separately admitted import-effects
frontend profile; graph/linker and the original G3 lineage stay unchanged.
The target is unexecuted.
"""
from __future__ import annotations
import argparse
import importlib
import json
import os
from pathlib import Path
import resource
import sys
import time
import traceback
import types

HERE = Path(__file__).resolve().parent


def admission_module():
    package = "_hia_word64_consumer_profile"
    if package not in sys.modules:
        module = types.ModuleType(package)
        module.__path__ = [str(HERE)]
        module.__package__ = package
        sys.modules[package] = module
    if sys.modules[package].__path__ != [str(HERE)]:
        raise ValueError("word64 independent package origin differs")
    module = importlib.import_module(package + ".word64_admission")
    if Path(module.__file__).resolve() != HERE / "word64_admission.py":
        raise ValueError("word64 admission origin differs")
    return module


def child(compiler_root, request_path, expected_sha):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    w = admission_module()
    a, folder = w.current(), request_path.parent
    root, observer, transport, selection, _old, chain, _behavior = a.bootstrap(compiler_root, folder)
    pipeline, binding = w.sibling("word64_pipeline"), w.sibling("word64_partition_binding")
    a.require(folder == Path.cwd() and request_path.name == "request.json", "private word64 consumer request required")
    request = selection.capture_file(request_path, 65536)
    a.require(a.check_digest(expected_sha) and a.digest(request.raw) == expected_sha, "word64 request digest differs")
    value = a.document(request.raw)
    w.validate_request(value, root)
    pins = selection.capture_file(folder / "current-g3/source-map.json", observer.MAX_PIN_BYTES)
    drivers = selection.capture_file(folder / "current-g3/driver-source-map.json", 65536)
    word64_pins = selection.capture_file(folder / "word64-source-map.json", 65536)
    pin_raw, sources = chain.snapshot(observer, selection)
    driver_raw, current_drivers = a.driver_snapshot(selection, observer)
    word64_raw, word64_drivers = w.snapshot(selection, observer)
    a.require(pins.raw == pin_raw and a.digest(pin_raw) == value["source_map_sha256"]
        and drivers.raw == driver_raw and a.digest(driver_raw) == value["driver_source_map_sha256"]
        and word64_pins.raw == word64_raw and a.digest(word64_raw) == value["word64_driver_source_map_sha256"],
        "compiler, final-G3 driver or complete word64 driver source inventory differs")
    source = selection.capture_file(folder / "input.hepta", a.LIMIT)
    workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
    facts = selection.capture_file(folder / "partition.json", 2 << 20)
    a.require(a.digest(source.raw) == value["source_sha256"]
        and a.digest(workspace.raw) == value["workspace_sha256"]
        and a.digest(facts.raw) == value["partition_sha256"], "complete word64 consumer inputs differ")
    binding.bind_partition(workspace.raw, facts.raw, value["namespace"], value["parts"])
    images, captures = w.read_selection(folder, value, observer, selection, chain)
    retained = (request, pins, drivers, word64_pins, source, workspace, facts,
                *sources, *current_drivers, *word64_drivers, *captures)
    observations, events, result, error, status = [], [], None, None, "HOLD"
    try:
        from experiments.hia_compiler_owners_modular.owned_successor import AdmittedOwner
        result = pipeline._compile_with_owner_factory(workspace.raw, "f0", folder, transport, observations, events,
            lambda: {row["role"]: AdmittedOwner(folder, row, image, observations, value["selection_sha256"])
                     for row, image in images})
        a.require(len(observations) == 2 * value["parts"] + 2, "complete word64 native call count differs")
        status = w.STATUS
    except pipeline.CompilationRefused as refused:
        status = "WORKSPACE_REJECTED"
        error = {"phase": refused.phase, "code": refused.status, "message": str(refused)}
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for capture in retained:
            capture.recheck()
        a.require(chain.snapshot(observer, selection)[0] == pin_raw
            and a.driver_snapshot(selection, observer)[0] == driver_raw
            and w.snapshot(selection, observer)[0] == word64_raw, "complete source inventories changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": w.child_schema(value), "status": status, "request_sha256": expected_sha,
            **{key: value[key] for key in w.binding_fields(value)},
            "completed_native_calls": len(observations), "observations": observations, "events": events,
            "result": result, "error": error, "retained_inputs_unchanged": True,
            "target_image_loaded": False, "target_image_executed": False}))
        print(json.dumps({"status": status, "completed_native_calls": len(observations)}), flush=True)


def run(compiler_root, baseline, baseline_sha, generations, generations_sha,
        object_folder, object_sha, source_path, source_sha, namespace, parts, output, *,
        frontend_folder=None, frontend_sha=None):
    started, parent_cpu = time.monotonic_ns(), time.process_time_ns()
    children_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    w = admission_module()
    a = w.current()
    root, output = compiler_root.resolve(strict=True), output.resolve()
    a.require(output != root and root not in output.parents and output != HERE and HERE not in output.parents,
              "fresh word64 evidence must be outside compiler and driver sources")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    context = a.CurrentG3(root, baseline, baseline_sha, generations, generations_sha, output)
    observer, selection = context.observer, context.selection
    word64_pins, drivers = w.snapshot(selection, observer)
    selected, files, original = w.prepare(context, object_folder, object_sha,
        frontend_folder=frontend_folder, frontend_sha=frontend_sha)
    source = selection.capture_file(source_path.resolve(strict=True), a.LIMIT)
    a.require(a.check_digest(source_sha) and a.digest(source.raw) == source_sha, "complete v8/v9 source digest differs")
    analysis_wall, analysis_cpu = time.monotonic_ns(), time.process_time_ns()
    workspace, facts = w.sibling("word64_partition_binding").partition(source.raw, namespace, parts)
    analysis_wall, analysis_cpu = time.monotonic_ns() - analysis_wall, time.process_time_ns() - analysis_cpu
    files.update({"word64-source-map.json": word64_pins,
                  "input.hepta": source.raw, "workspace.json": workspace, "partition.json": facts})
    request = {"schema": w.request_schema(frontend_sha), "source_root": str(root), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "source_map_sha256": a.digest(context.pins),
        "driver_source_map_sha256": a.digest(context.driver_pins), "word64_driver_source_map_sha256": a.digest(word64_pins),
        "corpus_sha256": a.digest(context.corpus), "selection_sha256": a.digest(selected),
        "current_g3_selection_sha256": a.digest(context.selected), "object_report_sha256": object_sha,
        "object_source_metadata_sha256": a.digest(files["object-source.json"]),
        "baseline_selection_sha256": a.digest(files["current-g3/baseline-selected-owners.json"]),
        "baseline_chain_report_sha256": baseline_sha, "generations_report_sha256": generations_sha,
        "source_sha256": source_sha, "workspace_sha256": a.digest(workspace), "partition_sha256": a.digest(facts),
        "namespace": namespace, "parts": parts, "entry": "f0", "budgets": a.BUDGETS}
    if frontend_sha is not None:
        request.update(frontend_report_sha256=frontend_sha,
            frontend_source_metadata_sha256=a.digest(files["frontend-source.json"]))
    w.validate_request(request, root)
    for name, raw in files.items():
        (output / name).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        observer.save(output / name, raw)
    request_raw = observer.canonical(request)
    observer.save(output / "request.json", request_raw)
    report = {"schema": w.report_schema(request), "status": "HOLD", "source_root": str(root), "driver_root": str(HERE),
        **{key: request[key] for key in w.binding_fields(request)},
        "baseline_folder": str(context.baseline), "generations_folder": str(context.generations),
        "object_folder": str(Path(object_folder).resolve(strict=True)), "request_sha256": a.digest(request_raw),
        "partition": a.document(facts), "budgets_per_owned_process": a.BUDGETS,
        "all_160_predecessor_calls_admitted": True, "complete_object_origin_products_admitted": True,
        "target_image_loaded": False, "target_image_executed": False, "classic_six_argument_entry_provided": False,
        "full_cold_qualification_passed": False, "whole_product_native_complete": False,
        "ordinary_compiler_profile_changed": False, "source_partition_derived_before_original_owner": True,
        "whole_Core_admission_retained_in_original_owner": True,
        "first_source_analysis": {"scope": "parent complete Core verification and SCC partition before original owner",
            "wall_ns": analysis_wall, "parent_CPU_ns": analysis_cpu, "source_sha256": source_sha,
            "source_bytes": len(source.raw), "workspace_bytes": len(workspace), "partition_bytes": len(facts)}}
    if frontend_sha is not None:
        report["frontend_folder"] = str(Path(frontend_folder).resolve(strict=True))
    try:
        from tools.hia_selfhost_process_owner import run_owned
        owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
            "--compiler-root", str(root), "--child", str(output / "request.json"),
            "--request-sha256", a.digest(request_raw)], cwd=output,
            env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
                 "HIA_COMPILER_MODULE_V4_OUTPUT": str(output), "HIA_COMPILER_MODULE_V5_OUTPUT": str(output)},
            stdout_path=output / "child.stdout.raw", stderr_path=output / "child.stderr.raw",
            receipt_path=output / "owner.json", qualification_seconds=20, cleanup_seconds=3)
        report["owner"] = owner
        a.require(observer.owner_completed(owner), "word64 consumer failed original 20/10/3 process owner")
        a.bind_owner(output, owner, observer, selection, command_tail=[
            str(Path(__file__).resolve()), "--compiler-root", str(root), "--child", str(output / "request.json"),
            "--request-sha256", a.digest(request_raw)])
        captured = selection.capture_file(output / "native-result.json", 2 << 20)
        observed = a.document(captured.raw)
        report.update(child=observed, native_report_sha256=a.digest(captured.raw))
        w.validate_child(observed, request, request_raw)
        mutable, products = w.reconcile(output, observed, selected, workspace, context)
        report.update(mutable_files_reconciled=mutable, native_products_bound_to_actual_outputs=products)
        for name, initial in files.items():
            bound = observer.MAX_PIN_BYTES if name.endswith("source-map.json") else 8 << 20
            a.require(selection.capture_file(output / name, bound).raw == initial, "retained word64 handoff changed")
        for item in (*original, *drivers, source, captured):
            item.recheck()
        context.recheck()
        a.require(w.snapshot(selection, observer)[0] == word64_pins, "complete word64 driver source changed")
        report.update(status=w.STATUS, completed_native_calls=observed["completed_native_calls"],
            entry=observed["result"]["entry"], linked_image_sha256=observed["result"]["linked_image_sha256"],
            linked_payload_sha256=observed["result"]["linked_payload_sha256"])
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        end = resource.getrusage(resource.RUSAGE_CHILDREN)
        parent_elapsed_cpu = time.process_time_ns() - parent_cpu
        child_user, child_system = end.ru_utime - children_start.ru_utime, end.ru_stime - children_start.ru_stime
        report["complete_request_observation"] = {
            "scope": "run entry through complete current lineage, object origin and final physical reconciliation",
            "wall_ns": time.monotonic_ns() - started, "parent_CPU_ns": parent_elapsed_cpu,
            "waited_children_user_seconds": child_user, "waited_children_system_seconds": child_system,
            "parent_plus_waited_children_CPU_seconds": parent_elapsed_cpu / 1e9 + child_user + child_system,
            "same_as_original_native_owner_budget": False}
        observer.save(output / "report.json", observer.canonical(report))
    return report


def main():
    w = admission_module()
    a = w.current()
    a.require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated Python without bytecode writes required")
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
    parser.add_argument("--source", type=Path)
    parser.add_argument("--source-sha256")
    parser.add_argument("--namespace", default="consumer")
    parser.add_argument("--parts", type=int, default=4)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.compiler_root, args.child, args.request_sha256)
    else:
        if any(value is None for value in (args.baseline, args.baseline_report_sha256, args.generations,
                args.generations_report_sha256, args.object, args.object_report_sha256,
                args.source, args.source_sha256, args.output)):
            parser.error("complete baseline, current G3, object origin, source and explicit digests and fresh output required")
        result = run(args.compiler_root, args.baseline, args.baseline_report_sha256,
            args.generations, args.generations_report_sha256, args.object, args.object_report_sha256,
            args.source, args.source_sha256, args.namespace, args.parts, args.output,
            frontend_folder=args.frontend, frontend_sha=args.frontend_report_sha256)
        print(json.dumps({key: result[key] for key in ("status", "source_sha256", "completed_native_calls",
            "entry", "linked_image_sha256", "linked_payload_sha256")}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
