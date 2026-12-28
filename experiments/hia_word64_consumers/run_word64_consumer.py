#!/usr/bin/env python3
"""Compile a complete v8/v9 source with current G3 and an admitted word64 object.

All target functions, SCCs, operations, original capacities and physical output
checks remain. Only the explicit object owner changes; graph, frontend and
linker are the actual final recursive/bool G3 images. The target is unexecuted.
"""
from __future__ import annotations
import argparse
import importlib
import importlib.util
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
            "schema": w.CHILD_SCHEMA, "status": status, "request_sha256": expected_sha,
            **{key: value[key] for key in w.binding_fields()},
            "completed_native_calls": len(observations), "observations": observations, "events": events,
            "result": result, "error": error, "retained_inputs_unchanged": True,
            "target_image_loaded": False, "target_image_executed": False}))
        print(json.dumps({"status": status, "completed_native_calls": len(observations)}), flush=True)


def native_workspace_programs(selection, a, planner, writer):
    """Capture only the two reviewed executable profiles and their adapters."""
    base = HERE.parent
    program = base / "hia_workspace_writer"
    graph = base / "hia_native_partition"
    paths = (
        (program / "writer.py", "ab89cab998419425538e8492749534d10631e97f81b52cfb5e134086c8665a5d"),
        (program / "writer.hepta", "58b65a2ff34eeb7bfc7986fc0d731c3c004a9d4e09dc70e91577f36bbb64289c"),
        (graph / "native_partition.py", "ead5751901c99695945b993e2842debedc7a44b16449dfb89f10e710b778212c"),
        (graph / "partition.hepta", "6043d84a68df495c0bbdcc1fbead863460708230054c4161e2fe0ac247d060a8"),
        (planner, "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f"),
        (writer, "f50a33c484fe5aaf5580334900dbb5da45da70ef8618a8f78c5cbc29e34fbef9"),
    )
    captures = []
    for path, pin in paths:
        a.require(path == path.resolve(strict=True), "canonical absolute native workspace path required")
        item = selection.capture_file(path, a.LIMIT)
        a.require(a.digest(item.raw) == pin, "native workspace source or executable differs")
        captures.append(item)
    spec = importlib.util.spec_from_file_location("_hia_workspace_writer", paths[0][0])
    module = importlib.util.module_from_spec(spec)
    old_path = sys.path[:]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = old_path
    a.require(Path(module.planner.__file__).resolve() == paths[2][0], "native planner adapter origin")
    for item in captures:
        item.recheck()
    return module, captures


def native_function_records(selection, a, reader, records):
    base = HERE.parent / "hia_workspace_frontend"
    paths = (
        (base / "producer.py", "564bcd3a18a7027b6022ac3ac237eaf7c058035304a0e27318c5dc6ee38b8685"),
        (base / "batch.hepta", "bea68b98eca276771d245dd48a216ed0b7155da6e7b1c0d1c9d8d72540692585"),
        (reader, "5991f1fedfa9c249f2812dcde5be0ac75b6a5c11e2143e86e6a2779c3ea47631"),
        (records, "918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135"),
    )
    files = []
    for path, pin in paths:
        a.require(path == path.resolve(strict=True), "canonical absolute function-record path required")
        item = selection.capture_file(path, a.LIMIT)
        a.require(a.digest(item.raw) == pin, "native function-record input differs")
        files.append(item)
    module = types.ModuleType("_hia_record_producer")
    exec(compile(files[0].raw, str(paths[0][0]), "exec"), module.__dict__)
    return module, files


def run(compiler_root, baseline, baseline_sha, generations, generations_sha,
        object_folder, object_sha, source_path, source_sha, namespace, parts, output, *,
        native_planner=None, native_writer=None, native_reader=None, native_records=None):
    started, parent_cpu = time.monotonic_ns(), time.process_time_ns()
    children_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    w = admission_module()
    a = w.current()
    a.require((native_planner is None) == (native_writer is None), "supply both native workspace commands")
    a.require((native_reader is None) == (native_records is None) and
              (native_reader is None or (native_planner is not None and parts == 4)),
              "supply both record commands with the planner and writer for four parts")
    root, output = compiler_root.resolve(strict=True), output.resolve()
    a.require(output != root and root not in output.parents and output != HERE and HERE not in output.parents,
              "fresh word64 evidence must be outside compiler and driver sources")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    context = a.CurrentG3(root, baseline, baseline_sha, generations, generations_sha, output)
    observer, selection = context.observer, context.selection
    word64_pins, drivers = w.snapshot(selection, observer)
    selected, files, original = w.prepare(context, object_folder, object_sha)
    source = selection.capture_file(source_path.resolve(strict=True), a.LIMIT)
    a.require(a.check_digest(source_sha) and a.digest(source.raw) == source_sha, "complete v8/v9 source digest differs")
    analysis_wall, analysis_cpu = time.monotonic_ns(), time.process_time_ns()
    binding = w.sibling("word64_partition_binding")
    extra = {}
    workspace_inputs = []
    if native_planner is None:
        workspace, facts = binding.partition(source.raw, namespace, parts)
    else:
        writer, workspace_inputs = native_workspace_programs(selection, a, native_planner, native_writer)
        if native_reader is None:
            workspace, facts, graph, fragments = writer.partition(native_planner, native_writer, source.raw,
                                                                 namespace, parts, binding=binding,
                                                                 protocol=w.sibling("word64_workspace_protocol"))
            a.require(binding.partition(source.raw, namespace, parts) == (workspace, facts),
                      "native workspace differs from complete Word64 partition")
        else:
            frontend, captures = native_function_records(selection, a, native_reader, native_records)
            workspace_inputs.extend(captures)
            workspace, graph, frames, fragments = frontend.produce(
                source.raw, namespace, native_planner, native_reader, native_records, native_writer)
            # Keep the independently admitted metadata. Only the HIA output is supplied to the owner.
            reference, facts = binding.partition(source.raw, namespace, parts)
            a.require(reference == workspace, "native function stream differs from original Word64 workspace")
            checked = writer.partition(native_planner, native_writer, source.raw, namespace, parts,
                                       binding=binding, protocol=w.sibling("word64_workspace_protocol"))
            a.require(checked == (workspace, facts, graph, fragments), "original segment or graph binding")
            extra["native_records"] = {
                "schema": "hepta.audit.hia-workspace-records.v1", "reader": frontend.READER,
                "records": frontend.BATCH, "batches": frames, "independent_reference_equal": True,
            }
        extra["native_workspace"] = {
            "schema": "hepta.audit.hia-workspace-stream.v1", "planner": writer.planner.IMAGE,
            "writer": writer.WRITER, "graph_sha256": a.digest(graph),
            "segment_sha256": a.digest(json.dumps(fragments, separators=(",", ":")).encode()),
            "segments": len(fragments), "bytes": len(workspace), "reference_equal": True,
        }
        for item in workspace_inputs:
            item.recheck()
    analysis_wall, analysis_cpu = time.monotonic_ns() - analysis_wall, time.process_time_ns() - analysis_cpu
    files.update({"word64-source-map.json": word64_pins,
                  "input.hepta": source.raw, "workspace.json": workspace, "partition.json": facts})
    request = {"schema": w.REQUEST_SCHEMA, "source_root": str(root), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "source_map_sha256": a.digest(context.pins),
        "driver_source_map_sha256": a.digest(context.driver_pins), "word64_driver_source_map_sha256": a.digest(word64_pins),
        "corpus_sha256": a.digest(context.corpus), "selection_sha256": a.digest(selected),
        "current_g3_selection_sha256": a.digest(context.selected), "object_report_sha256": object_sha,
        "object_source_metadata_sha256": a.digest(files["object-source.json"]),
        "baseline_selection_sha256": a.digest(files["current-g3/baseline-selected-owners.json"]),
        "baseline_chain_report_sha256": baseline_sha, "generations_report_sha256": generations_sha,
        "source_sha256": source_sha, "workspace_sha256": a.digest(workspace), "partition_sha256": a.digest(facts),
        "namespace": namespace, "parts": parts, "entry": "f0", "budgets": a.BUDGETS}
    w.validate_request(request, root)
    for name, raw in files.items():
        (output / name).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        observer.save(output / name, raw)
    request_raw = observer.canonical(request)
    observer.save(output / "request.json", request_raw)
    report = {**extra, "schema": w.REPORT_SCHEMA, "status": "HOLD", "source_root": str(root), "driver_root": str(HERE),
        **{key: request[key] for key in w.binding_fields()},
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
        for item in (*original, *drivers, source, captured, *workspace_inputs):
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
    parser.add_argument("--source", type=Path)
    parser.add_argument("--source-sha256")
    parser.add_argument("--native-planner", type=Path)
    parser.add_argument("--native-writer", type=Path)
    parser.add_argument("--native-reader", type=Path)
    parser.add_argument("--native-records", type=Path)
    parser.add_argument("--namespace", default="consumer")
    parser.add_argument("--parts", type=int, default=4)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        if any(v is not None for v in (args.native_planner, args.native_writer, args.native_reader, args.native_records)):
            parser.error("native workspace construction belongs to the parent")
        child(args.compiler_root, args.child, args.request_sha256)
    else:
        if any(value is None for value in (args.baseline, args.baseline_report_sha256, args.generations,
                args.generations_report_sha256, args.object, args.object_report_sha256,
                args.source, args.source_sha256, args.output)):
            parser.error("complete baseline, current G3, object origin, source and explicit digests and fresh output required")
        result = run(args.compiler_root, args.baseline, args.baseline_report_sha256,
            args.generations, args.generations_report_sha256, args.object, args.object_report_sha256,
            args.source, args.source_sha256, args.namespace, args.parts, args.output,
            native_planner=args.native_planner, native_writer=args.native_writer,
            native_reader=args.native_reader, native_records=args.native_records)
        print(json.dumps({key: result[key] for key in ("status", "source_sha256", "completed_native_calls",
            "entry", "linked_image_sha256", "linked_payload_sha256")}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
