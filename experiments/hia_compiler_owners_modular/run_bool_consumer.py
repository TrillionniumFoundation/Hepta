#!/usr/bin/env python3
"""Compile a complete consumer using qualified bool frontend and recursive bool object owners.

The graph and linker retain original admitted G3 identities. Each replacement
comes from a complete current HIA source compiled by that original G3 chain.
Whole Core, SCCs, original capacities, physical custody and 20/10/3 remain.
Targets stay unexecuted; ordinary V5 defaults and refusal sets remain unchanged.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "hepta.audit.recursive-bool-consumer-request.v1"

def bootstrap(output):
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_owners_modular import run_chain, run_behavior
    observer, transport, selection, pipeline = run_chain.bootstrap(output)
    from experiments.hia_compiler_owners_modular import bool_pipeline as pipeline
    return observer, transport, selection, pipeline, run_chain, run_behavior

def partition(raw, namespace, parts):
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_compiler_owners_modular.bool_consumer_partition import partition_document
    from experiments.hia_compiler_owners_modular.bool_workspace_protocol import wire
    core = assemble_program(raw).as_dict()
    workspace, facts = partition_document(core, namespace=namespace, parts=parts)
    return wire(workspace), wire(facts)

def bind_partition(workspace_raw, facts_raw, namespace, parts):
    from experiments.hia_compiler_owners_modular.run_consumer import bind_partition as complete_binding
    return complete_binding(workspace_raw, facts_raw, namespace, parts)

def reconcile_bool_products(*args):
    from experiments.hia_compiler_owners_modular.bool_products import reconcile_compiled_result
    return reconcile_compiled_result(*args)

def child(request_path, expected_sha):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = request_path.parent
    observer, transport, selection, pipeline, chain, behavior = bootstrap(folder)
    from experiments.hia_compiler_owners_modular import boolean_selection
    require = observer.require
    require(folder == Path.cwd() and request_path.name == "request.json", "private consumer request required")
    request = selection.capture_file(request_path, 65536)
    require(observer.digest(request.raw) == expected_sha, "consumer request digest differs")
    value = json.loads(request.raw)
    require(set(value) == {"schema", "source_root", "source_map_sha256", "corpus_sha256", "chain_report_sha256",
            "selection_sha256", "source_sha256", "workspace_sha256", "partition_sha256",
            "namespace", "parts", "entry", "budgets", "baseline_selection_sha256", "source_owner_report_sha256"}
            and value["schema"] == SCHEMA and value["source_root"] == str(ROOT)
            and value["entry"] == "f0" and value["budgets"] == chain.BUDGETS,
            "closed consumer request required")
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    pin_raw, sources = chain.snapshot(observer, selection)
    require(pins.raw == pin_raw and observer.digest(pin_raw) == value["source_map_sha256"],
            "consumer compiler source inventory differs")
    source = selection.capture_file(folder / "input.hepta", 1 << 20)
    workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
    facts = selection.capture_file(folder / "partition.json", 2 << 20)
    require(observer.digest(source.raw) == value["source_sha256"]
            and observer.digest(workspace.raw) == value["workspace_sha256"]
            and observer.digest(facts.raw) == value["partition_sha256"],
            "consumer source/workspace identity differs")
    bind_partition(workspace.raw, facts.raw, value["namespace"], value["parts"])
    corpus_value, captures = chain.read_corpus(folder, value["corpus_sha256"], observer, selection)
    images, selected_captures = boolean_selection.read_selection(folder, value["selection_sha256"],
        value["baseline_selection_sha256"], value["source_owner_report_sha256"], value["chain_report_sha256"],
        corpus_value, observer, selection, chain)
    retained = [request, pins, source, workspace, facts, *captures, *selected_captures]
    observations, events, result, error, status = [], [], None, None, "HOLD"
    try:
        from experiments.hia_compiler_owners_modular.owned_successor import AdmittedOwner
        result = pipeline._compile_with_owner_factory(workspace.raw, "f0", folder, transport, observations, events,
            lambda: {row["role"]: AdmittedOwner(folder, row, image, observations, value["selection_sha256"])
                     for row, image in images})
        require(len(observations) == 2 * value["parts"] + 2, "complete consumer native call count differs")
        status = "COMPLETE_RECURSIVE_BOOL_CONSUMER_COMPILED_UNEXECUTED"
    except pipeline.CompilationRefused as refused:
        status = "WORKSPACE_REJECTED"
        error = {"phase": refused.phase, "code": refused.status, "message": str(refused)}
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for item in (*sources, *retained):
            item.recheck()
        require(chain.snapshot(observer, selection)[0] == pin_raw, "consumer compiler source inventory changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": "hepta.audit.recursive-bool-consumer-child.v1", "status": status,
            "request_sha256": expected_sha, "source_map_sha256": value["source_map_sha256"],
            "corpus_sha256": value["corpus_sha256"], "selection_sha256": value["selection_sha256"],
            "source_owner_report_sha256": value["source_owner_report_sha256"],
            "chain_report_sha256": value["chain_report_sha256"],
            "baseline_selection_sha256": value["baseline_selection_sha256"],
            "source_sha256": value["source_sha256"], "workspace_sha256": value["workspace_sha256"],
            "partition_sha256": value["partition_sha256"], "completed_native_calls": len(observations),
            "observations": observations, "events": events, "result": result, "error": error,
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False}))
        print(json.dumps({"status": status, "completed_native_calls": len(observations)}), flush=True)

def run(chain_folder, chain_sha, source_path, source_sha, namespace, parts, output, owner_folder, owner_sha):
    run_started_ns, parent_started_cpu_ns = time.monotonic_ns(), time.process_time_ns()
    waited_children_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("consumer output must be outside the repository")
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_modules_v5_workspace import owner_selection
    selected_source = owner_selection.capture_file(source_path.resolve(strict=True), 1 << 20)
    if type(source_sha) is not str or len(source_sha) != 64 or sha256(selected_source.raw).hexdigest() != source_sha:
        raise ValueError("explicit consumer source SHA-256 differs")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer, transport, selection, pipeline, chain, behavior = bootstrap(output)
    pins, sources = chain.snapshot(observer, selection)
    corpus, base_selected, base_images = behavior.admit_chain(chain_folder.resolve(strict=True), chain_sha, pins,
        observer, transport, selection, chain)
    from experiments.hia_compiler_owners_modular import boolean_selection, run_consumer as consumer
    from experiments.hia_compiler_owners_modular import generate_slot_bridge as bridge
    owner_folder = owner_folder.resolve(strict=True)
    selected, images, extra_files, recursive_captures = boolean_selection.prepare(base_selected, base_images,
        owner_folder, owner_sha, chain_folder.resolve(strict=True), chain_sha, pins,
        observer, transport, selection, chain, behavior, consumer, bridge)
    (output / "baseline").mkdir(mode=0o700)
    partition_started_ns, partition_started_cpu_ns = time.monotonic_ns(), time.process_time_ns()
    workspace, facts = partition(selected_source.raw, namespace, parts)
    partition_finished_ns, partition_finished_cpu_ns = time.monotonic_ns(), time.process_time_ns()
    require, digest, save, canonical = observer.require, observer.digest, observer.save, observer.canonical
    request = {"schema": SCHEMA, "source_root": str(ROOT), "source_map_sha256": digest(pins),
        "corpus_sha256": digest(corpus), "selection_sha256": digest(selected), "source_sha256": source_sha,
        "workspace_sha256": digest(workspace), "partition_sha256": digest(facts),
        "namespace": namespace, "parts": parts, "entry": "f0", "budgets": chain.BUDGETS,
        "baseline_selection_sha256": digest(base_selected), "source_owner_report_sha256": owner_sha,
        "chain_report_sha256": chain_sha}
    files = {"source-map.json": pins, "corpus.json": corpus, "selected-owners.json": selected,
        "input.hepta": selected_source.raw, "workspace.json": workspace, "partition.json": facts, **images, **extra_files}
    for name, raw in files.items():
        save(output / name, raw)
    request_raw = canonical(request)
    save(output / "request.json", request_raw)
    report = {"schema": boolean_selection.REPORT_SCHEMA, "status": "HOLD",
        "source_owner_folder": str(owner_folder), "source_owner_report_sha256": owner_sha,
        "baseline_selection_sha256": digest(base_selected), "selected_object_profile": boolean_selection.PROFILE,
        "chain_report_sha256": chain_sha, "source_map_sha256": digest(pins), "source_sha256": source_sha,
        "workspace_sha256": digest(workspace), "partition_sha256": digest(facts),
        "selection_sha256": digest(selected), "request_sha256": digest(request_raw),
        "partition": json.loads(facts), "budgets_per_owned_process": chain.BUDGETS,
        "target_image_loaded": False, "target_image_executed": False,
        "classic_six_argument_entry_provided": False, "full_cold_qualification_passed": False,
        "source_partition_derived_before_original_owner": True,
        "first_source_analysis": {
            "scope": "parent assemble_program, complete Core verification and SCC partition before freezing the child request",
            "already_outside_original_native_owner_in_source_f8a87d5": True,
            "wall_ns": partition_finished_ns - partition_started_ns,
            "parent_CPU_ns": partition_finished_cpu_ns - partition_started_cpu_ns,
            "source_sha256": source_sha, "source_bytes": len(selected_source.raw),
            "workspace_sha256": digest(workspace), "workspace_bytes": len(workspace),
            "partition_sha256": digest(facts), "partition_bytes": len(facts)},
        "whole_Core_admission_retained_in_original_owner": True,
        "all_input_machine_refinement_proved": False, "ordinary_compiler_profile_changed": False}
    try:
        from tools.hia_selfhost_process_owner import run_owned
        owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
            "--child", str(output / "request.json"), "--request-sha256", digest(request_raw)],
            cwd=output, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
                "HIA_COMPILER_MODULE_V4_OUTPUT": str(output), "HIA_COMPILER_MODULE_V5_OUTPUT": str(output)},
            stdout_path=output / "child.stdout.raw", stderr_path=output / "child.stderr.raw",
            receipt_path=output / "owner.json", qualification_seconds=20, cleanup_seconds=3)
        report["owner"] = owner
        require(observer.owner_completed(owner), "consumer process did not complete under original 20/10/3")
        captured = selection.capture_file(output / "native-result.json", 2 << 20)
        observed = json.loads(captured.raw)
        report.update(child=observed, native_report_sha256=digest(captured.raw))
        require(observed["request_sha256"] == digest(request_raw)
                and all(observed[key] == request[key] for key in ("source_map_sha256", "corpus_sha256",
                    "selection_sha256", "source_sha256", "workspace_sha256", "partition_sha256",
                    "source_owner_report_sha256", "baseline_selection_sha256", "chain_report_sha256"))
                and observed["retained_inputs_unchanged"] is True
                and observed["target_image_loaded"] is False and observed["target_image_executed"] is False,
                "consumer child input/custody binding differs")
        metadata = json.loads(selected)["owners"]
        calls = behavior.call_selection(selection, {row["role"]: row["image_sha256"] for row in metadata})
        report["mutable_files_reconciled"] = observer.reconcile_mutable_files(output, observed, calls)
        for row in observed["observations"]:
            selected_owner = next(item for item in metadata if item["role"] == row["role"])
            require(row["ABI"] == "three-logical-16-byte-slots-and-result" and row["C_status"] == 0
                    and row["RAX_meaning"] == "C_wrapper_status" and row["owner_selection_sha256"] == digest(selected)
                    and row["entry_offset"] == selected_owner["entry_offset"]
                    and all(row[key] is True for key in ("Core_result_zero_extended_u32", "slots_unchanged",
                        "result_slot_guards_unchanged")), "consumer selected G3 and recursive object call binding differs")
        require(observed["status"] == "COMPLETE_RECURSIVE_BOOL_CONSUMER_COMPILED_UNEXECUTED"
                and observed["error"] is None and observed["completed_native_calls"] == 2 * parts + 2,
                "complete consumer compilation refused or incomplete")
        report["native_products_bound_to_actual_outputs"] = reconcile_bool_products(
            output, observed, calls, transport, "f0", workspace)
        for name, initial in files.items():
            require(selection.capture_file(output / name, 8 << 20).raw == initial, "retained consumer input changed")
        for item in (*sources, selected_source, *recursive_captures):
            item.recheck()
        require(chain.snapshot(observer, selection)[0] == pins, "consumer source closure changed")
        report.update(status="COMPLETE_RECURSIVE_BOOL_CONSUMER_COMPILED_UNEXECUTED",
            completed_native_calls=observed["completed_native_calls"],
            entry=observed["result"]["entry"], linked_image_sha256=observed["result"]["linked_image_sha256"],
            linked_payload_sha256=observed["result"]["linked_payload_sha256"])
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        waited_children_end = resource.getrusage(resource.RUSAGE_CHILDREN)
        parent_cpu_ns = time.process_time_ns() - parent_started_cpu_ns
        child_user = waited_children_end.ru_utime - waited_children_start.ru_utime
        child_system = waited_children_end.ru_stime - waited_children_start.ru_stime
        report["complete_request_observation"] = {
            "scope": "run entry before source capture through final reconciliation; excludes interpreter and CLI startup",
            "wall_ns": time.monotonic_ns() - run_started_ns, "parent_CPU_ns": parent_cpu_ns,
            "waited_children_user_seconds": child_user, "waited_children_system_seconds": child_system,
            "parent_plus_waited_children_CPU_seconds": parent_cpu_ns / 1e9 + child_user + child_system,
            "same_as_original_native_owner_budget": False}
        save(output / "report.json", canonical(report))
    return report

def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated Python without bytecode writes required")
    if any(key.startswith("HEPTA_HIA_") for key in os.environ):
        raise ValueError("consumer compiler refuses ambient native selectors")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", type=Path)
    parser.add_argument("--chain-report-sha256")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--source-sha256")
    parser.add_argument("--namespace", default="consumer")
    parser.add_argument("--parts", type=int, default=4)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--source-owner", type=Path)
    parser.add_argument("--source-owner-report-sha256")
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
    else:
        if any(value is None for value in (args.chain, args.chain_report_sha256, args.source,
                args.source_sha256, args.output, args.source_owner, args.source_owner_report_sha256)):
            parser.error("original chain and digest, complete source and digest, fresh output required")
        result = run(args.chain, args.chain_report_sha256, args.source, args.source_sha256,
                     args.namespace, args.parts, args.output, args.source_owner, args.source_owner_report_sha256)
        print(json.dumps({key: result[key] for key in ("status", "source_sha256", "completed_native_calls",
              "entry", "linked_image_sha256", "linked_payload_sha256")}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
