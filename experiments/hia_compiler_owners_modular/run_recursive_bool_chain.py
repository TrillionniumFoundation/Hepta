#!/usr/bin/env python3
"""Bootstrap all recursive/bool owners, then reproduce three equal successors.

The independently admitted original current-cold G3 produces all four G0 owners.
G0 then produces G1, G1 produces G2, and G2 produces G3. Every complete owner is
split into four modules. All 160 actual calls and all predecessor outputs are
retained; G1/G2/G3 images and linked payloads must be identical. G0 belongs to
the explicit cross-profile bootstrap and is never counted as a fixed-point
successor. No classic image is selected.
Original V5/default pins, capacities and process budgets remain unchanged.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import resource
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BUDGETS = {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3}
SCHEMA = "hepta.audit.recursive-bool-modular-owner-request.v2"
PROFILE = "hia.recursive-bool-four-owner-modules-development-v2"
GENERATIONS = (0, 1, 2, 3)
FIXED_POINT_GENERATIONS = (1, 2, 3)
BASELINE_GENERATION = -1
BOOTSTRAP_NATIVE_CALLS = 40
SUCCESSOR_NATIVE_CALLS = 120
TOTAL_NATIVE_CALLS = 160
REPORT_SCHEMA = "hepta.audit.recursive-bool-complete-modular-owners.v2"
PASS_STATUS = "RECURSIVE_BOOL_MODULAR_OWNERS_BOOTSTRAP_AND_THREE_GENERATIONS_PASS"
COMPILER_SCOPE = "ADMITTED_CURRENT_SOURCE_COLD_G3_THROUGH_G0_AND_THREE_RECURSIVE_BOOL_SUCCESSORS"
LIMIT = 1 << 20


def bootstrap(output):
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
    transport, selection, pipeline = observer.bootstrap(output)
    return observer, transport, selection, pipeline


def snapshot(observer, selection):
    original, captures = observer.source_snapshot(selection)
    values = json.loads(original)
    extra = tuple(selection.capture_file(path, 4 << 20)
                  for path in sorted(HERE.iterdir()) if path.suffix in (".py", ".hepta", ".json"))
    for item in extra:
        values["files"][str(item.path.relative_to(ROOT))] = {
            "bytes": len(item.raw), "sha256": observer.digest(item.raw)}
    raw = observer.canonical(values)
    observer.require(len(raw) <= observer.MAX_PIN_BYTES, "source map exceeds the original bound")
    observer.check_import_origins(raw)
    return raw, captures + extra


def corpus(observer, selection, output, baseline_selected, baseline_chain_sha):
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_compiler_owners_modular import boolean_selection
    from experiments.hia_compiler_owners_modular.owner_partition import source_document, partition_document
    from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire
    replacement, retained = boolean_selection.current_sources(observer, selection, regenerate=True)
    output.mkdir(mode=0o700)
    rows = {}
    for role in selection.ROLES:
        if role in replacement:
            source, _facts, _metadata = replacement[role]
            raw, core = source.raw, assemble_program(source.raw).as_dict()
        else:
            raw, core = source_document(role)
        workspace, facts = partition_document(core, role=role, parts=4)
        workspace_raw = wire(workspace)
        observer.save(output / (role + ".source.hepta"), raw)
        observer.save(output / (role + ".workspace.json"), workspace_raw)
        rows[role] = {"source_sha256": observer.digest(raw), "source_bytes": len(raw),
            "workspace_sha256": observer.digest(workspace_raw), "partition": facts}
    for captured in retained:
        captured.recheck()
    observer.save(output / "baseline-selected-owners.json", baseline_selected)
    raw = observer.canonical({"schema": "hepta.audit.recursive-bool-modular-owner-corpus.v2",
        "profile": PROFILE, "roles": list(selection.ROLES), "owners": rows,
        "replacement_sources": {role: value[2] for role, value in replacement.items()},
        "baseline_selection_sha256": observer.digest(baseline_selected),
        "baseline_chain_report_sha256": baseline_chain_sha,
        "host_partition_and_Core_admission_retained": True, "cold_qualification_passed": False})
    observer.save(output / "corpus.json", raw)
    return raw


def read_corpus(folder, expected, observer, selection):
    from experiments.hia_compiler_owners_modular import boolean_selection
    item = selection.capture_file(folder / "corpus.json", 1 << 20)
    observer.require(observer.digest(item.raw) == expected, "exact current owner corpus differs")
    value = json.loads(item.raw)
    observer.require(set(value) == {"schema", "profile", "roles", "owners", "replacement_sources",
            "baseline_selection_sha256", "baseline_chain_report_sha256",
            "host_partition_and_Core_admission_retained", "cold_qualification_passed"}
            and value["schema"] == "hepta.audit.recursive-bool-modular-owner-corpus.v2"
            and value["profile"] == PROFILE and value["roles"] == list(selection.ROLES)
            and set(value["owners"]) == set(selection.ROLES)
            and value["cold_qualification_passed"] is False
            and value["host_partition_and_Core_admission_retained"] is True,
            "closed current recursive/bool owner corpus required")
    baseline = selection.capture_file(folder / "baseline-selected-owners.json", 65536)
    observer.require(observer.digest(baseline.raw) == value["baseline_selection_sha256"],
                     "initial admitted G3 selection differs")
    replacements, captures = boolean_selection.current_sources(observer, selection, regenerate=False)
    observer.require(value["replacement_sources"] == {role: row[2] for role, row in replacements.items()},
                     "current complete replacement metadata differs")
    retained = [item, baseline, *captures]
    for role in selection.ROLES:
        if role in replacements:
            original = replacements[role][0]
        else:
            original = selection.capture_file(ROOT / selection.ROLES[role][0], LIMIT)
            observer.require(observer.digest(original.raw) == selection.ROLES[role][1],
                             "fixed graph/linker source differs")
        row = value["owners"][role]
        observer.require(observer.digest(original.raw) == row["source_sha256"]
                and len(original.raw) == row["source_bytes"], "complete current owner source changed")
        retained.append(original)
    return value, tuple(retained)


def selected_images(folder, expected, generation, corpus_value, observer, selection):
    from experiments.hia_compiler_owners_modular import run_cold_chain as original_chain
    captured = selection.capture_file(folder / "selected-owners.json", 65536)
    baseline = selection.capture_file(folder / "baseline-selected-owners.json", 65536)
    observer.require(observer.digest(captured.raw) == expected
            and observer.digest(baseline.raw) == corpus_value["baseline_selection_sha256"],
            "selected current or original G3 manifest differs")
    value, initial = json.loads(captured.raw), json.loads(baseline.raw)
    observer.require(set(value) == {"schema", "profile", "generation", "owners", "cold_qualified"}
            and value["schema"] == "hepta.audit.recursive-bool-modular-owner-selection.v2"
            and value["profile"] == PROFILE and type(value["generation"]) is int
            and value["generation"] == generation and generation in (BASELINE_GENERATION, *GENERATIONS)
            and value["cold_qualified"] is False and type(value["owners"]) is list
            and [row["role"] for row in value["owners"]] == list(selection.ROLES),
            "closed preceding recursive/bool generation selection required")
    if generation == BASELINE_GENERATION:
        observer.require(initial["schema"] == "hepta.audit.modular-owner-selection.v1"
                and initial["profile"] == original_chain.PROFILE and initial["generation"] == 3
                and initial["cold_qualified"] is False and value["owners"] == initial["owners"],
                "initial owners must equal the independently admitted original G3")
    rows, retained = [], [captured, baseline]
    for row in value["owners"]:
        role = row["role"]
        observer.require(row["kind"] == "modular_successor", "every generation must use actual slot owner images")
        if generation != BASELINE_GENERATION:
            observer.require(row["source_sha256"] == corpus_value["owners"][role]["source_sha256"]
                    and row["workspace_sha256"] == corpus_value["owners"][role]["workspace_sha256"],
                    "successor does not bind its complete current source/workspace")
        image = selection.capture_file(folder / (role + ".selected.bin"), 8 << 20)
        observer.require(len(image.raw) == row["image_bytes"]
                and observer.digest(image.raw) == row["image_sha256"]
                and type(row["entry_offset"]) is int and 256 <= row["entry_offset"] <= len(image.raw) - 13,
                "current owner image or callable slot differs")
        rows.append((row, image.raw))
        retained.append(image)
    return rows, tuple(retained)





def child(path, expected):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = path.parent
    observer, transport, selection, pipeline = bootstrap(folder)
    observer.require(folder == Path.cwd() and path.name == "request.json", "private child request required")
    request = selection.capture_file(path, 65536)
    observer.require(observer.digest(request.raw) == expected, "request digest differs")
    value = json.loads(request.raw)
    observer.require(set(value) == {"schema", "profile", "kind", "source_root", "source_map_sha256",
                "corpus_sha256", "selection_sha256", "compiler_sha256", "workspace_sha256",
                "role", "generation", "budgets"} and value["schema"] == SCHEMA and value["profile"] == PROFILE
            and value["source_root"] == str(ROOT) and value["budgets"] == BUDGETS
            and value["kind"] == "compile", "closed modular owner request required")
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    pin_raw, sources = snapshot(observer, selection)
    observer.require(pins.raw == pin_raw and observer.digest(pin_raw) == value["source_map_sha256"],
                     "current source map differs")
    corpus_value, retained = read_corpus(folder, value["corpus_sha256"], observer, selection)
    retained = list(retained) + [request, pins]
    observed, events, result, status, error = [], [], None, "HOLD", None
    try:
        from experiments.hia_compiler_owners_modular.owned_successor import AdmittedOwner
        role, generation = value["role"], value["generation"]
        observer.require(role in selection.ROLES and type(generation) is int and generation in GENERATIONS
                         and value["compiler_sha256"] is None, "fixed owner generation required")
        images, captures = selected_images(folder, value["selection_sha256"], generation - 1,
                                           corpus_value, observer, selection)
        retained.extend(captures)
        workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
        retained.append(workspace)
        observer.require(observer.digest(workspace.raw) == value["workspace_sha256"]
                == corpus_value["owners"][role]["workspace_sha256"], "complete owner workspace differs")
        result = pipeline._compile_with_owner_factory(workspace.raw, "f0", folder, transport, observed, events,
            lambda: {row["role"]: AdmittedOwner(folder, row, image, observed, value["selection_sha256"])
                     for row, image in images})
        status = "NATIVE_WORKSPACE_COMPILED_UNEXECUTED"
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for item in (*sources, *retained):
            item.recheck()
        observer.require(snapshot(observer, selection)[0] == pin_raw, "source inventory changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": "hepta.audit.recursive-bool-modular-owner-child.v2", "status": status,
            "request_sha256": expected, "source_map_sha256": observer.digest(pin_raw),
            "corpus_sha256": value["corpus_sha256"], "selection_sha256": value["selection_sha256"],
            "observations": observed, "completed_native_calls": len(observed), "events": events,
            "result": result, "error": error, "retained_inputs_unchanged": True,
            "new_product_loaded_or_executed_in_this_process": False}))
        print(json.dumps({"status": status, "completed_native_calls": len(observed)}), flush=True)


def stage(output, kind, generation, role, pin_raw, corpus_raw, inputs, observer, transport, selection):
    from tools.hia_selfhost_process_owner import run_owned
    output.mkdir(mode=0o700)
    files = {"source-map.json": pin_raw, "corpus.json": corpus_raw, **inputs}
    for name, raw in files.items():
        observer.save(output / name, raw)
    corpus_value = json.loads(corpus_raw)
    selected = inputs.get("selected-owners.json")
    compiler = inputs.get("compiler.image.bin")
    workspace = inputs.get("workspace.json")
    request = {"schema": SCHEMA, "profile": PROFILE, "kind": kind, "source_root": str(ROOT),
        "source_map_sha256": observer.digest(pin_raw), "corpus_sha256": observer.digest(corpus_raw),
        "selection_sha256": None if selected is None else observer.digest(selected),
        "compiler_sha256": None if compiler is None else observer.digest(compiler),
        "workspace_sha256": None if workspace is None else observer.digest(workspace),
        "role": role, "generation": generation, "budgets": BUDGETS}
    raw = observer.canonical(request)
    observer.save(output / "request.json", raw)
    owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--child",
        str(output / "request.json"), "--request-sha256", observer.digest(raw)], cwd=output,
        env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
             "HIA_COMPILER_MODULE_V4_OUTPUT": str(output), "HIA_COMPILER_MODULE_V5_OUTPUT": str(output)},
        stdout_path=output / "child.stdout.raw", stderr_path=output / "child.stderr.raw",
        receipt_path=output / "owner.json", qualification_seconds=20, cleanup_seconds=3)
    report = {"schema": "hepta.audit.recursive-bool-modular-owner-stage.v2", "status": "HOLD", "kind": kind,
        "generation": generation, "role": role, "owner": owner, "request_sha256": observer.digest(raw),
        "source_map_sha256": observer.digest(pin_raw), "corpus_sha256": observer.digest(corpus_raw),
        "selection_sha256": request["selection_sha256"], "cold_qualified": False}
    products = {}
    try:
        observer.require(observer.owner_completed(owner), "owned stage did not complete under original 20/10/3")
        child_file = selection.capture_file(output / "native-result.json", 2 << 20)
        observed = json.loads(child_file.raw)
        observer.require(observed["request_sha256"] == observer.digest(raw)
                and observed["source_map_sha256"] == observer.digest(pin_raw)
                and observed["corpus_sha256"] == observer.digest(corpus_raw)
                and observed["selection_sha256"] == request["selection_sha256"]
                and observed["retained_inputs_unchanged"] is True
                and observed["new_product_loaded_or_executed_in_this_process"] is False,
                "owned stage observation binding differs")
        observer.require(kind == "compile" and compiler is None, "only current modular successor compilation is allowed")
        hashes = {row["role"]: row["image_sha256"] for row in json.loads(selected)["owners"]}
        class CallSelection:
            capture_file = staticmethod(selection.capture_file)
            ROLES = {name: ("", "", value, 0) for name, value in hashes.items()}
        report["owned_mutable_files_reconciled"] = observer.reconcile_mutable_files(output, observed, CallSelection)
        observer.require(observed["status"] == "NATIVE_WORKSPACE_COMPILED_UNEXECUTED"
                    and observed["completed_native_calls"] == len(observed["observations"]) == 10,
                         "complete modular owner compilation required")
        for row in observed["observations"]:
            metadata = next(item for item in json.loads(selected)["owners"] if item["role"] == row["role"])
            expected_abi = "three-logical-16-byte-slots-and-result"
            observer.require(row["ABI"] == expected_abi and row["owner_selection_sha256"] == observer.digest(selected)
                    and row["entry_offset"] == metadata["entry_offset"]
                    and row["C_status"] == 0
                    and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                        "slots_unchanged", "result_slot_guards_unchanged"))
                    and row["RAX_meaning"] == "C_wrapper_status",
                    "successor slot or classic return binding differs")
        report["native_products_bound_to_actual_outputs"] = observer.reconcile_compiled_result(
            output, observed, CallSelection, transport, "f0", workspace)
        product = selection.capture_file(output / "compiled.elf", 8 << 20).raw
        products[role] = (product, observed["result"]["entry"]["callable_offset"],
                          selection.capture_file(output / "compiled.linked", 8 << 20).raw)
        for name, captured_raw in files.items():
            observer.require(selection.capture_file(output / name, 8 << 20).raw == captured_raw,
                             "stage retained input changed")
        observer.require(snapshot(observer, selection)[0] == pin_raw, "current source map changed")
        report.update(status="PASS", native_report_sha256=observer.digest(child_file.raw),
                      completed_native_calls=observed["completed_native_calls"],
                      products={name: {"image_sha256": observer.digest(value[0]), "image_bytes": len(value[0]),
                                       "entry_offset": value[1],
                                       "linked_payload_sha256": None if value[2] is None else observer.digest(value[2])}
                                for name, value in products.items()})
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(output / "report.json", observer.canonical(report))
    return report, products


def run(baseline_folder, baseline_sha, output):
    started, started_cpu = time.monotonic_ns(), time.process_time_ns()
    children_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("output must be outside the repository")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer, transport, selection, _pipeline = bootstrap(output)
    from experiments.hia_compiler_owners_modular import run_cold_behavior as initial_behavior, run_cold_chain as initial_chain
    baseline_folder = baseline_folder.resolve(strict=True)
    pin_raw, sources = snapshot(observer, selection)
    _original_corpus, baseline_selected, baseline_images = initial_behavior.admit_chain(
        baseline_folder, baseline_sha, pin_raw, observer, transport, selection, initial_chain)
    baseline_report = selection.capture_file(baseline_folder / "chain.json", 1 << 20)
    observer.require(observer.digest(baseline_report.raw) == baseline_sha, "original G3 chain report differs")
    corpus_raw = corpus(observer, selection, output / "corpus", baseline_selected, baseline_sha)
    observer.save(output / "baseline-selected-owners.json", baseline_selected)
    observer.require(snapshot(observer, selection)[0] == pin_raw, "source changed during complete corpus construction")
    observer.save(output / "source-map.json", pin_raw)
    corpus_value = json.loads(corpus_raw)
    report = {"schema": REPORT_SCHEMA, "status": "HOLD",
        "profile": PROFILE, "compiler_scope": COMPILER_SCOPE,
        "baseline_chain_report_sha256": baseline_sha,
        "baseline_selection_sha256": observer.digest(baseline_selected),
        "historical_classic_compiler_selected": False, "source_map_sha256": observer.digest(pin_raw),
        "corpus_sha256": observer.digest(corpus_raw), "budgets_per_owned_stage": BUDGETS,
        "stages": [], "bootstrap": None, "generations": [], "cold_qualification_passed": False,
        "fixed_point_generations": list(FIXED_POINT_GENERATIONS),
        "bootstrap_is_fixed_point_successor": False,
        "ordinary_compiler_profile_changed": False, "all_input_machine_refinement_proved": False,
        "host_partition_Core_and_process_bridge_retained": True,
        "new_owner_images_executed_in_later_generations": False}
    try:
        metadata = json.loads(baseline_selected)["owners"]
        previous = {row["role"]: (baseline_images[row["role"] + ".selected.bin"], row["entry_offset"], None)
                    for row in metadata}
        for generation in GENERATIONS:
            selected = observer.canonical({"schema": "hepta.audit.recursive-bool-modular-owner-selection.v2",
                "profile": PROFILE, "generation": generation - 1, "owners": metadata, "cold_qualified": False})
            next_products, next_metadata, values = {}, [], {}
            for role in selection.ROLES:
                name = "G" + str(generation) + "-" + role
                inputs = {"selected-owners.json": selected, "baseline-selected-owners.json": baseline_selected,
                          "workspace.json": selection.capture_file(output / "corpus" / (role + ".workspace.json"), 8 << 20).raw}
                inputs.update({key + ".selected.bin": item[0] for key, item in previous.items()})
                current, products = stage(output / name, "compile", generation, role, pin_raw, corpus_raw,
                                          inputs, observer, transport, selection)
                current_sha = observer.digest(observer.canonical(current))
                report["stages"].append({"path": name, "report_sha256": current_sha,
                                         "native_calls": current["completed_native_calls"]})
                product = products[role]
                next_products[role] = product
                next_metadata.append({"role": role, "kind": "modular_successor",
                    "image_sha256": observer.digest(product[0]), "image_bytes": len(product[0]),
                    "entry_offset": product[1], "source_sha256": corpus_value["owners"][role]["source_sha256"],
                    "origin_report_sha256": current_sha, "workspace_sha256": corpus_value["owners"][role]["workspace_sha256"]})
                values[role] = current["products"][role]
                print(json.dumps({"stage": name, "status": current["status"], "product": values[role]}), flush=True)
            if generation == 0:
                report["bootstrap"] = {"generation": 0, "owners": values}
            else:
                report["generations"].append({"generation": generation, "owners": values})
            previous, metadata = next_products, next_metadata
            if generation >= 1:
                report["new_owner_images_executed_in_later_generations"] = True
        observer.require(all(row["owners"] == report["generations"][0]["owners"]
                             for row in report["generations"][1:]), "three successor owner generations differ")
        observer.require(report["bootstrap"] is not None and len(report["stages"]) == 16
                and sum(row["native_calls"] for row in report["stages"]) == TOTAL_NATIVE_CALLS,
                         "all four G0 owners and all twelve successor stages required")
        _corpus_again, selected_again, images_again = initial_behavior.admit_chain(
            baseline_folder, baseline_sha, pin_raw, observer, transport, selection, initial_chain)
        observer.require(selected_again == baseline_selected and images_again == baseline_images,
                         "original admitted G3 custody changed during successor qualification")
        for item in (*sources, baseline_report):
            item.recheck()
        observer.require(snapshot(observer, selection)[0] == pin_raw, "source inventory changed")
        report.update(status=PASS_STATUS,
                      completed_native_calls=sum(row["native_calls"] for row in report["stages"]),
                      all_four_complete_sources_in_explicit_modules=True,
                      all_successor_products_equal=True,
                      generation_3_owner_execution_not_yet_observed=True,
                      finite_behavior_boundary_probes_pending=True)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        children_end = resource.getrusage(resource.RUSAGE_CHILDREN)
        report["whole_request_observation"] = {
            "scope": "includes complete-source generation and initial/final original G3 admission; separate from every native owner",
            "wall_ns": time.monotonic_ns() - started, "parent_CPU_ns": time.process_time_ns() - started_cpu,
            "waited_children_user_seconds": children_end.ru_utime - children_start.ru_utime,
            "waited_children_system_seconds": children_end.ru_stime - children_start.ru_stime}
        report["completed_admitted_native_calls"] = sum(row["native_calls"] for row in report["stages"])
        report["bootstrap_completed_native_calls"] = sum(
            row["native_calls"] for row in report["stages"] if row["path"].startswith("G0-"))
        report["successor_completed_native_calls"] = sum(
            row["native_calls"] for row in report["stages"] if not row["path"].startswith("G0-"))
        report["retained_attempted_native_requests"] = len(list(output.glob("*/call-*.request.json")))
        observer.save(output / "chain.json", observer.canonical(report))
    return report


def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated Python without bytecode writes required")
    if any(key.startswith("HEPTA_HIA_") for key in os.environ):
        raise ValueError("current successor chain refuses ambient native selectors")
    sys.path.insert(0, str(ROOT))
    from hepta.hia_module_import_scope import select_repository_namespaces
    select_repository_namespaces()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-chain", type=Path)
    parser.add_argument("--baseline-report-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
    else:
        if any(x is None for x in (args.baseline_chain, args.baseline_report_sha256, args.output)):
            parser.error("independently admitted original G3, its report digest and fresh output required")
        report = run(args.baseline_chain, args.baseline_report_sha256, args.output)
        print(json.dumps({k: report[k] for k in ("status", "completed_native_calls", "generations")}, sort_keys=True))


if __name__ == "__main__":
    main()
