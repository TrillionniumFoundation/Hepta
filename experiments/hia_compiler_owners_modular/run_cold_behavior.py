#!/usr/bin/env python3
"""Run fixed G3 behavior and operation probes under the original 20/10/3 bounds.

Expected zero-divisor SIGILL entries are separate from successful native returns.
No installed profile, cold gate, process limit or original V5 owner is changed.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "hepta.audit.modular-owner-behavior-request.v1"
ORIGINAL_PAYLOADS = {
    "four-modules": "ccab11a744969b609c70be4b34e4bd2530f9d1382597ee02af062d9e7699a44d",
    "scale-140-10296": "0b1776a5d840820a1969c8007addea913633ed10432379daa84f6e5c781649a7",
}

def bootstrap(output):
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_owners_modular import run_cold_chain as chain
    observer, transport, selection, pipeline = chain.bootstrap(output)
    from experiments.hia_compiler_owners_modular import behavior_cases as cases
    return observer, transport, selection, pipeline, chain, cases

def call_selection(selection, hashes):
    return type("CallSelection", (), {"capture_file": staticmethod(selection.capture_file),
        "ROLES": {name: ("", "", value, 0) for name, value in hashes.items()}})

def admit_chain(folder, expected, pins, observer, transport, selection, chain):
    captured = selection.capture_file(folder / "chain.json", 2 << 20)
    observer.require(observer.digest(captured.raw) == expected, "explicit chain report digest differs")
    report = json.loads(captured.raw)
    observer.require(report["status"] == "COMPLETE_MODULAR_OWNERS_THREE_GENERATIONS_PASS"
            and report["profile"] == chain.PROFILE and report["completed_native_calls"] == 124
            and report["retained_attempted_native_requests"] == 124
            and report["all_four_complete_sources_in_explicit_modules"] is True
            and report["all_successor_products_equal"] is True
            and report["new_owner_images_executed_in_later_generations"] is True
            and report["cold_qualification_passed"] is False
            and [row["generation"] for row in report["generations"]] == [1, 2, 3]
            and all(row["owners"] == report["generations"][0]["owners"] for row in report["generations"][1:]),
            "completed exact three-generation owner chain required")
    old_pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    observer.require(observer.digest(old_pins.raw) == report["source_map_sha256"], "chain source map differs")
    current_files = json.loads(pins)["files"]
    observer.require(all(current_files.get(name) == value for name, value in json.loads(old_pins.raw)["files"].items()),
                     "an original chain source changed; only additional behavior sources are admitted")
    corpus_file = selection.capture_file(folder / "corpus/corpus.json", 1 << 20)
    observer.require(observer.digest(corpus_file.raw) == report["corpus_sha256"], "chain corpus differs")
    corpus_value, sources = chain.read_corpus(folder / "corpus", report["corpus_sha256"], observer, selection)
    stage_map = {row["path"]: row for row in report["stages"]}
    expected_names = ["seed"] + ["G" + str(generation) + "-" + role
        for generation in (1, 2, 3) for role in selection.ROLES]
    observer.require(list(stage_map) == expected_names and len(stage_map) == 13, "chain stage inventory differs")
    retained = [captured, old_pins, corpus_file, *sources]
    for name in expected_names:
        stage_file = selection.capture_file(folder / name / "report.json", 2 << 20)
        stage = json.loads(stage_file.raw)
        owner_file = selection.capture_file(folder / name / "owner.json", 1 << 20)
        observer.require(observer.digest(stage_file.raw) == stage_map[name]["report_sha256"]
                and stage["status"] == "PASS" and observer.owner_completed(stage["owner"])
                and observer.digest(owner_file.raw) == stage["owner"]["receipt_sha256"]
                and stage["source_map_sha256"] == report["source_map_sha256"]
                and stage["corpus_sha256"] == report["corpus_sha256"]
                and stage["completed_native_calls"] == stage_map[name]["native_calls"],
                "chain original owner receipt or stage report differs")
        retained.extend((stage_file, owner_file))
    metadata, images = [], {}
    for role in selection.ROLES:
        name = "G3-" + role
        stage_folder = folder / name
        stage_raw = selection.capture_file(stage_folder / "report.json", 2 << 20)
        stage = json.loads(stage_raw.raw)
        child = selection.capture_file(stage_folder / "native-result.json", 2 << 20)
        observed = json.loads(child.raw)
        selected = selection.capture_file(stage_folder / "selected-owners.json", 65536)
        owners = json.loads(selected.raw)["owners"]
        observer.require(observer.digest(child.raw) == stage["native_report_sha256"]
                and observer.digest(selected.raw) == stage["selection_sha256"]
                and observed["selection_sha256"] == stage["selection_sha256"]
                and observed["request_sha256"] == stage["request_sha256"]
                and observed["source_map_sha256"] == report["source_map_sha256"]
                and observed["status"] == "NATIVE_WORKSPACE_COMPILED_UNEXECUTED"
                and observed["completed_native_calls"] == 10, "G3 original child result differs")
        for row in owners:
            original = report["generations"][1]["owners"][row["role"]]
            observer.require(row["origin_report_sha256"] == stage_map["G2-" + row["role"]]["report_sha256"]
                    and row["image_sha256"] == original["image_sha256"]
                    and row["entry_offset"] == original["entry_offset"], "G3 input is not its observed G2 owner")
        selected_calls = call_selection(selection, {row["role"]: row["image_sha256"] for row in owners})
        observer.reconcile_mutable_files(stage_folder, observed, selected_calls)
        for row in observed["observations"]:
            observer.require(row["ABI"] == "three-logical-16-byte-slots-and-result"
                    and row["C_status"] == 0 and row["RAX_meaning"] == "C_wrapper_status"
                    and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                        "slots_unchanged", "result_slot_guards_unchanged")), "G3 slot observations differ")
        workspace = selection.capture_file(stage_folder / "workspace.json", 8 << 20)
        observer.require(observer.digest(workspace.raw) == corpus_value["owners"][role]["workspace_sha256"],
                         "G3 complete source workspace differs")
        observer.reconcile_compiled_result(stage_folder, observed, selected_calls, transport, "f0", workspace.raw)
        image = selection.capture_file(stage_folder / "compiled.elf", 8 << 20)
        payload = selection.capture_file(stage_folder / "compiled.linked", 8 << 20)
        entry = observed["result"]["entry"]["callable_offset"]
        original = report["generations"][2]["owners"][role]
        observer.require(observer.digest(image.raw) == original["image_sha256"]
                and len(image.raw) == original["image_bytes"]
                and observer.digest(payload.raw) == original["linked_payload_sha256"]
                and entry == original["entry_offset"], "G3 original products differ")
        metadata.append({"role": role, "kind": "modular_successor", "image_sha256": observer.digest(image.raw),
            "image_bytes": len(image.raw), "entry_offset": entry,
            "source_sha256": corpus_value["owners"][role]["source_sha256"],
            "origin_report_sha256": observer.digest(stage_raw.raw),
            "workspace_sha256": corpus_value["owners"][role]["workspace_sha256"]})
        images[role + ".selected.bin"] = image.raw
        retained.extend((stage_raw, child, selected, workspace, image, payload))
    manifest = observer.canonical({"schema": "hepta.audit.modular-owner-selection.v1",
        "profile": chain.PROFILE, "generation": 3, "owners": metadata, "cold_qualified": False})
    from experiments.hia_compiler_owners_modular import cold_chain_inputs
    retained.extend(cold_chain_inputs.admit_seed(folder, report, pins, observer, selection, chain))
    for item in retained:
        item.recheck()
    return corpus_file.raw, manifest, images

def probe_selection(folder, expected, kind, workspace_sha, observer, transport, selection):
    selected = selection.capture_file(folder / "probe-selection.json", 65536)
    observer.require(observer.digest(selected.raw) == expected, "finite probe selection differs")
    value = json.loads(selected.raw)
    observer.require(set(value) == {"schema", "case", "workspace_sha256", "image_sha256",
            "payload_sha256", "descriptor_sha256", "objects_sha256", "origin_report_sha256"}
            and value["schema"] == "hepta.audit.known-owner-probe-selection.v1"
            and value["case"] == kind and value["workspace_sha256"] == workspace_sha,
            "closed fixed probe source selection required")
    origin = selection.capture_file(folder / "origin-report.json", 2 << 20)
    report = json.loads(origin.raw)
    observer.require(observer.digest(origin.raw) == value["origin_report_sha256"]
            and report["case"] == kind and report["status"] == "COMPILE_ONLY_PASS"
            and report["workspace_sha256"] == workspace_sha and observer.owner_completed(report["owner"]),
            "completed original probe compilation required")
    product = selection.capture_file(folder / "probe.linked", 8 << 20)
    objects = tuple(selection.capture_file(folder / ("probe-" + str(index) + ".o"), 1 << 20) for index in (0, 1))
    image, descriptor, abi = transport.unpack_linked(product.raw, tuple(item.raw for item in objects),
                                                   transport.public_entry_symbol("f0"))
    observer.require(observer.digest(product.raw) == value["payload_sha256"]
            and observer.digest(image) == value["image_sha256"]
            and observer.digest(descriptor) == value["descriptor_sha256"]
            and [observer.digest(item.raw) for item in objects] == value["objects_sha256"],
            "probe object/output/descriptor binding differs")
    return image, abi, (selected, origin, product, *objects)

def child(path, expected):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = path.parent
    observer, transport, selection, pipeline, chain, cases = bootstrap(folder)
    observer.require(folder == Path.cwd() and path.name == "request.json", "private behavior request required")
    request = selection.capture_file(path, 65536)
    observer.require(observer.digest(request.raw) == expected, "behavior request digest differs")
    value = json.loads(request.raw)
    observer.require(set(value) == {"schema", "mode", "source_root", "source_map_sha256", "corpus_sha256",
            "selection_sha256", "workspace_sha256", "case", "entry", "probe_selection_sha256",
            "operands_hex", "expected_trap", "budgets"} and value["schema"] == SCHEMA
            and value["source_root"] == str(ROOT) and value["mode"] in ("compile", "probe")
            and value["budgets"] == chain.BUDGETS, "closed finite behavior request required")
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    pin_raw, sources = chain.snapshot(observer, selection)
    observer.require(pins.raw == pin_raw and observer.digest(pin_raw) == value["source_map_sha256"],
                     "behavior current source map differs")
    corpus_value, retained = chain.read_corpus(folder, value["corpus_sha256"], observer, selection)
    retained = list(retained) + [pins, request]
    observed, events, result, error, status = [], [], None, None, "HOLD"
    try:
        if value["mode"] == "compile":
            from experiments.hia_compiler_owners_modular.owned_successor import AdmittedOwner
            fixed = {row[0]: row for row in cases.compilation_cases() + cases.refusal_cases()}
            observer.require(value["case"] in fixed and value["probe_selection_sha256"] is None
                    and value["operands_hex"] is None and value["expected_trap"] is False,
                    "fixed behavior compilation case required")
            _name, exact, entry, *_ = fixed[value["case"]]
            workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
            retained.append(workspace)
            observer.require(workspace.raw == exact and observer.digest(exact) == value["workspace_sha256"]
                             and entry == value["entry"], "fixed behavior source differs")
            images, captures = chain.selected_images(folder, value["selection_sha256"], 3,
                                                     corpus_value, observer, selection)
            retained.extend(captures)
            result = pipeline._compile_with_owner_factory(exact, entry, folder, transport, observed, events,
                lambda: {row["role"]: AdmittedOwner(folder, row, image, observed, value["selection_sha256"])
                         for row, image in images})
            status = "COMPILE_ONLY_PASS"
        else:
            from experiments.hia_compiler_owners_modular.owned_probe import KnownProbe
            from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire
            kind = value["case"]
            observer.require(kind in cases.PROBES and value["selection_sha256"] is None and value["entry"] == "f0"
                    and value["workspace_sha256"] == observer.digest(wire(cases.workspace(kind)))
                    and type(value["expected_trap"]) is bool and type(value["operands_hex"]) is list,
                    "fixed known probe request required")
            operands = tuple(bytes.fromhex(raw) for raw in value["operands_hex"])
            if value["expected_trap"]:
                observer.require(len(operands) == 1 and operands[0] in cases.zero_inputs(kind),
                                 "exact single zero-divisor input required")
            else:
                observer.require(operands == cases.normal_inputs(kind), "entire fixed finite input set required")
            image, abi, captures = probe_selection(folder, value["probe_selection_sha256"], kind,
                value["workspace_sha256"], observer, transport, selection)
            retained.extend(captures)
            probe = KnownProbe(folder, kind, image, abi)
            for index, raw in enumerate(operands):
                row, output, scratch = probe.invoke(index, raw)
                observed.append(row)
                expected_result = cases.oracle(kind, raw)
                observer.require(expected_result is not None
                        and (row["core_u32"], output, scratch) == expected_result,
                        "native probe differs from independent unsigned arithmetic")
            status = "FINITE_PROBE_PASS"
    except pipeline.CompilationRefused as refused:
        observer.require(value["mode"] == "compile", "runtime probe cannot be a compilation refusal")
        status = "WORKSPACE_REJECTED"
        error = {"phase": refused.phase, "code": refused.status, "message": str(refused)}
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for item in (*sources, *retained):
            item.recheck()
        observer.require(chain.snapshot(observer, selection)[0] == pin_raw, "behavior source inventory changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": "hepta.audit.modular-owner-behavior-child.v1", "status": status,
            "request_sha256": expected, "source_map_sha256": observer.digest(pin_raw),
            "corpus_sha256": value["corpus_sha256"], "selection_sha256": value["selection_sha256"],
            "workspace_sha256": value["workspace_sha256"], "probe_selection_sha256": value["probe_selection_sha256"],
            "observations": observed, "completed_native_calls": len(observed), "events": events,
            "result": result, "error": error, "retained_inputs_unchanged": True}))
        print(json.dumps({"status": status, "completed_native_calls": len(observed)}), flush=True)

def owned(folder, request, files, observer, chain):
    from tools.hia_selfhost_process_owner import run_owned
    folder.mkdir(mode=0o700)
    for name, raw in files.items():
        observer.save(folder / name, raw)
    raw = observer.canonical(request)
    observer.save(folder / "request.json", raw)
    owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--child",
        str(folder / "request.json"), "--request-sha256", observer.digest(raw)], cwd=folder,
        env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
             "HIA_COMPILER_MODULE_V4_OUTPUT": str(folder), "HIA_COMPILER_MODULE_V5_OUTPUT": str(folder)},
        stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
        receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
    return owner, raw

def base_request(mode, case, pins, corpus, observer, chain):
    return {"schema": SCHEMA, "mode": mode, "case": case, "source_root": str(ROOT),
            "source_map_sha256": observer.digest(pins), "corpus_sha256": observer.digest(corpus),
            "selection_sha256": None, "workspace_sha256": None, "entry": "f0",
            "probe_selection_sha256": None, "operands_hex": None, "expected_trap": False,
            "budgets": chain.BUDGETS}

def validate_child(folder, owner, request_raw, observer, selection):
    observer.require(observer.owner_completed(owner), "owned behavior did not complete under original 20/10/3")
    captured = selection.capture_file(folder / "native-result.json", 2 << 20)
    observed, request = json.loads(captured.raw), json.loads(request_raw)
    observer.require(observed["request_sha256"] == observer.digest(request_raw)
            and all(observed[key] == request[key] for key in ("source_map_sha256", "corpus_sha256",
                "selection_sha256", "workspace_sha256", "probe_selection_sha256"))
            and observed["retained_inputs_unchanged"] is True, "behavior child request binding differs")
    return captured, observed

def compile_case(folder, case, pins, corpus, selected, images, observer, transport, selection, chain):
    name, workspace, entry, expected_status, expected_calls, phase, code = case
    request = base_request("compile", name, pins, corpus, observer, chain)
    request.update(selection_sha256=observer.digest(selected), workspace_sha256=observer.digest(workspace), entry=entry)
    files = {"source-map.json": pins, "corpus.json": corpus, "selected-owners.json": selected,
             "workspace.json": workspace, **images}
    owner, raw = owned(folder, request, files, observer, chain)
    report = {"schema": "hepta.audit.modular-owner-behavior-stage.v1", "status": "HOLD", "case": name,
              "owner": owner, "workspace_sha256": observer.digest(workspace),
              "source_map_sha256": observer.digest(pins), "request_sha256": observer.digest(raw)}
    try:
        captured, observed = validate_child(folder, owner, raw, observer, selection)
        metadata = json.loads(selected)["owners"]
        selected_calls = call_selection(selection, {row["role"]: row["image_sha256"] for row in metadata})
        report["mutable_files_reconciled"] = observer.reconcile_mutable_files(folder, observed, selected_calls)
        observer.require(observed["status"] == expected_status and observed["completed_native_calls"] == expected_calls,
                         "finite behavior result or original native call count differs")
        for row in observed["observations"]:
            expected = next(item for item in metadata if item["role"] == row["role"])
            observer.require(row["ABI"] == "three-logical-16-byte-slots-and-result"
                    and row["C_status"] == 0 and row["RAX_meaning"] == "C_wrapper_status"
                    and row["owner_selection_sha256"] == observer.digest(selected)
                    and row["entry_offset"] == expected["entry_offset"]
                    and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                        "slots_unchanged", "result_slot_guards_unchanged")), "G3 slot call binding differs")
        if expected_status == "COMPILE_ONLY_PASS":
            observer.require(observed["error"] is None, "successful compilation retained an error")
            report["native_products_bound_to_actual_outputs"] = observer.reconcile_compiled_result(
                folder, observed, selected_calls, transport, entry, workspace)
            payload = selection.capture_file(folder / "compiled.linked", 8 << 20)
            report["linked_payload_sha256"] = observer.digest(payload.raw)
            if name in ORIGINAL_PAYLOADS:
                observer.require(report["linked_payload_sha256"] == ORIGINAL_PAYLOADS[name],
                                 "G3 changed the original finite workspace machine output")
                report["equals_original_fixed_owner_payload"] = True
        else:
            observer.require(observed["result"] is None and observed["error"]["phase"] == phase
                    and observed["error"]["code"] == code, "finite refusal phase or code differs")
        report.update(status=expected_status, completed_native_calls=expected_calls,
                      native_report_sha256=observer.digest(captured.raw), child=observed)
        for filename, initial in files.items():
            observer.require(selection.capture_file(folder / filename, 8 << 20).raw == initial,
                             "retained behavior input changed")
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(folder / "report.json", observer.canonical(report))
    return report

def trap_owner_completed(owner):
    cleanup = owner.get("cleanup", {})
    return (owner.get("status") == "QUALIFICATION_FAILED" and owner.get("returncode") == -signal.SIGILL
        and owner.get("supervisor_returncode") == 1 and owner.get("timed_out") is False
        and owner.get("exit_observed_before_deadline") is True
        and owner.get("qualification_seconds") == 20 and owner.get("cleanup_seconds") == 3
        and owner.get("event_overflow") is False and cleanup.get("complete") is True
        and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
        and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == []
        and cleanup.get("deadline_exceeded") is False)

def reconcile_trap(folder, kind, raw, image_sha, entry, observer, selection, cases):
    observer.require(sorted(path.name for path in folder.glob("call-*.request.json")) == ["call-000.request.json"]
            and not (folder / "call-000.observation.json").exists()
            and not (folder / "native-result.json").exists(), "expected trap requires one entry and no return")
    before = json.loads(selection.capture_file(folder / "call-000.request.json", 65536).raw)
    observer.require(before["sequence"] == 0 and before["role"] == kind
            and before["ABI"] == "three-logical-16-byte-slots-and-result"
            and before["RAX_meaning"] == "C_wrapper_status" and before["image_sha256"] == image_sha
            and before["entry_offset"] == entry and before["source_sha256"] == observer.digest(raw)
            and before["source_bytes"] == len(raw) and before["actual_backings_disjoint"] is True
            and selection.capture_file(folder / "call-000.input.bin", 65536).raw == raw,
            "zero-divisor pre-entry input or image binding differs")
    for role, initial in zip(("output", "workspace"), cases.initial_regions(kind), strict=True):
        filename = "owned-workspace-000-" + role + ".bin"
        item = selection.capture_file(folder / filename, 1 << 20)
        dev, ino, mode, uid, gid, nlink, size, _mtime, _ctime = item.identity
        identity = {"dev": dev, "ino": ino, "mode": mode, "uid": uid, "gid": gid, "nlink": nlink, "size": size}
        observer.require(before[role + "_storage"] == filename and identity == before[role + "_identity"]
                and before[role + "_bytes"] == len(initial)
                and before[role + "_initial_sha256"] == observer.digest(initial)
                and item.raw == b"\xa7" * 16 + initial + b"\x7a" * 16,
                "zero-divisor trap changed original guarded output/workspace")

def run_probe(folder, kind, operands, is_trap, compile_folder, pins, corpus,
              observer, transport, selection, chain, cases):
    from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire
    original_report = selection.capture_file(compile_folder / "report.json", 2 << 20)
    report_value = json.loads(original_report.raw)
    observer.require(report_value["status"] == "COMPILE_ONLY_PASS" and report_value["case"] == kind,
                     "completed same-kind probe product required")
    # Original mutable custody is rechecked immediately before loading this probe.
    observed = report_value["child"]
    metadata = json.loads(selection.capture_file(compile_folder / "selected-owners.json", 65536).raw)["owners"]
    selected_calls = call_selection(selection, {row["role"]: row["image_sha256"] for row in metadata})
    observer.reconcile_mutable_files(compile_folder, observed, selected_calls)
    workspace = wire(cases.workspace(kind))
    observer.reconcile_compiled_result(compile_folder, observed, selected_calls, transport, "f0", workspace)
    payload = selection.capture_file(compile_folder / "compiled.linked", 8 << 20)
    objects = tuple(selection.capture_file(compile_folder / ("module-" + str(i).zfill(3) + ".o"), 1 << 20)
                    for i in (0, 1))
    image, descriptor, abi = transport.unpack_linked(payload.raw, tuple(item.raw for item in objects),
                                                   transport.public_entry_symbol("f0"))
    manifest = observer.canonical({"schema": "hepta.audit.known-owner-probe-selection.v1", "case": kind,
        "workspace_sha256": observer.digest(workspace), "image_sha256": observer.digest(image),
        "payload_sha256": observer.digest(payload.raw), "descriptor_sha256": observer.digest(descriptor),
        "objects_sha256": [observer.digest(item.raw) for item in objects],
        "origin_report_sha256": observer.digest(original_report.raw)})
    request = base_request("probe", kind, pins, corpus, observer, chain)
    request.update(workspace_sha256=observer.digest(workspace), probe_selection_sha256=observer.digest(manifest),
                   operands_hex=[item.hex() for item in operands], expected_trap=is_trap)
    files = {"source-map.json": pins, "corpus.json": corpus, "probe-selection.json": manifest,
             "origin-report.json": original_report.raw, "probe.linked": payload.raw,
             **{"probe-" + str(i) + ".o": item.raw for i, item in enumerate(objects)}}
    owner, raw = owned(folder, request, files, observer, chain)
    report = {"schema": "hepta.audit.modular-owner-probe-stage.v1", "status": "HOLD", "case": kind,
              "owner": owner, "request_sha256": observer.digest(raw), "expected_trap": is_trap,
              "image_sha256": observer.digest(image), "operands_hex": request["operands_hex"],
              "post_return_checks_completed": False}
    try:
        if is_trap:
            observer.require(trap_owner_completed(owner) and len(operands) == 1
                    and operands[0] in cases.zero_inputs(kind), "expected checked zero-divisor SIGILL not observed")
            reconcile_trap(folder, kind, operands[0], observer.digest(image), abi["callable_offset"],
                           observer, selection, cases)
            report.update(status="EXPECTED_CHECKED_ZERO_TRAP", native_entries=1, native_returns=0,
                          expected_zero_divisor_traps=1, original_mutable_guards_unchanged_after_ECHILD=True)
        else:
            captured, observed = validate_child(folder, owner, raw, observer, selection)
            observer.require(observed["status"] == "FINITE_PROBE_PASS"
                    and observed["completed_native_calls"] == len(operands), "all finite probe returns required")
            selected_calls = call_selection(selection, {kind: observer.digest(image)})
            observer.reconcile_mutable_files(folder, observed, selected_calls)
            for row, operand in zip(observed["observations"], operands, strict=True):
                expected_result = cases.oracle(kind, operand)
                out = selection.capture_file(folder / row["output_storage"], 1 << 20).raw[16:-16]
                work = selection.capture_file(folder / row["workspace_storage"], 1 << 20).raw[16:-16]
                observer.require(row["role"] == kind and row["source_sha256"] == observer.digest(operand)
                        and row["ABI"] == "three-logical-16-byte-slots-and-result"
                        and row["C_status"] == 0 and row["RAX_meaning"] == "C_wrapper_status"
                        and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                            "slots_unchanged", "result_slot_guards_unchanged"))
                        and expected_result is not None and (row["core_u32"], out, work) == expected_result,
                        "actual full-width probe output differs from unsigned oracle")
            report.update(status="FINITE_PROBE_PASS", native_entries=len(operands), native_returns=len(operands),
                expected_zero_divisor_traps=0, post_return_checks_completed=True,
                native_report_sha256=observer.digest(captured.raw), observations=observed["observations"])
        for filename, initial in files.items():
            observer.require(selection.capture_file(folder / filename, 8 << 20).raw == initial,
                             "retained finite probe input changed")
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(folder / "report.json", observer.canonical(report))
    return report

def original_refusal(folder, kind, raw, owners, owners_sha, observer, selection):
    folder.mkdir(mode=0o700)
    source = folder / "workspace.json"
    observer.save(source, raw)
    command = [sys.executable, "-I", "-B", str(ROOT / "experiments/hia_compiler_modules_v5_workspace/compile_workspace.py"),
        "--workspace", str(source), "--entry", "f0", "--owners-build", str(owners),
        "--owners-build-sha256", owners_sha, "--output", str(folder / "owned")]
    process = subprocess.run(command, cwd=ROOT, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True)
    observer.save(folder / "stdout.raw", process.stdout)
    observer.save(folder / "stderr.raw", process.stderr)
    captured = selection.capture_file(folder / "owned/report.json", 2 << 20)
    value = json.loads(captured.raw)
    error = value["child"]["error"]
    observer.require(process.returncode == 2 and observer.owner_completed(value["owner"])
            and value["status"] == "WORKSPACE_REJECTED" and value["child"]["completed_native_calls"] == 3
            and error["phase"] == "native_object" and error["code"] == 0xffffffff,
            "original fixed producer must refuse the missing operation with unchanged output")
    return {"case": kind, "status": value["status"], "native_entries": 3, "native_returns": 3,
            "report_sha256": observer.digest(captured.raw), "error": error}

def run(chain_folder, chain_sha, owners, owners_sha, output):
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("behavior output must be outside the repository")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer, transport, selection, _pipeline, chain, cases = bootstrap(output)
    pins, sources = chain.snapshot(observer, selection)
    corpus, selected, images = admit_chain(chain_folder.resolve(strict=True), chain_sha, pins,
                                          observer, transport, selection, chain)
    observer.save(output / "source-map.json", pins)
    observer.save(output / "selected-G3-owners.json", selected)
    observer.save(output / "corpus.json", corpus)
    report = {"schema": "hepta.audit.complete-modular-owner-behavior.v1", "status": "HOLD",
        "source_map_sha256": observer.digest(pins), "chain_report_sha256": chain_sha,
        "selected_G3_owners_sha256": observer.digest(selected), "compile_cases": [],
        "original_operation_refusals": [], "probes": [], "budgets_per_owned_process": chain.BUDGETS,
        "cold_qualification_passed": False, "ordinary_compiler_profile_changed": False,
        "all_input_machine_refinement_proved": False, "host_Core_partition_and_process_bridge_retained": True}
    try:
        for case in cases.compilation_cases() + cases.refusal_cases():
            value = compile_case(output / ("compile-" + case[0]), case, pins, corpus, selected, images,
                                 observer, transport, selection, chain)
            report["compile_cases"].append({"case": case[0], "status": value["status"],
                "native_entries": value["completed_native_calls"], "native_returns": value["completed_native_calls"],
                "report_sha256": observer.digest(observer.canonical(value)),
                "equals_original_fixed_owner_payload": value.get("equals_original_fixed_owner_payload")})
            print(json.dumps(report["compile_cases"][-1]), flush=True)
        from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire
        for kind in cases.PROBES:
            value = original_refusal(output / ("original-refusal-" + kind), kind, wire(cases.workspace(kind)),
                                     owners.resolve(strict=True), owners_sha, observer, selection)
            report["original_operation_refusals"].append(value)
            print(json.dumps(value), flush=True)
        for kind in cases.PROBES:
            value = run_probe(output / ("normal-" + kind), kind, cases.normal_inputs(kind), False,
                output / ("compile-" + kind), pins, corpus, observer, transport, selection, chain, cases)
            report["probes"].append({"case": kind, "status": value["status"],
                "native_entries": value["native_entries"], "native_returns": value["native_returns"],
                "expected_zero_divisor_traps": 0, "report_sha256": observer.digest(observer.canonical(value))})
            print(json.dumps(report["probes"][-1]), flush=True)
        for kind in ("checked-div", "checked-rem"):
            for index, operand in enumerate(cases.zero_inputs(kind)):
                value = run_probe(output / (kind + "-zero-" + str(index)), kind, (operand,), True,
                    output / ("compile-" + kind), pins, corpus, observer, transport, selection, chain, cases)
                report["probes"].append({"case": kind + "-zero-" + str(index), "status": value["status"],
                    "native_entries": 1, "native_returns": 0, "expected_zero_divisor_traps": 1,
                    "report_sha256": observer.digest(observer.canonical(value))})
                print(json.dumps(report["probes"][-1]), flush=True)
        for item in sources:
            item.recheck()
        observer.require(chain.snapshot(observer, selection)[0] == pins, "behavior source inventory changed")
        all_rows = report["compile_cases"] + report["original_operation_refusals"] + report["probes"]
        report.update(status="COMPLETE_MODULAR_OWNER_FINITE_BEHAVIOR_PASS",
            native_entries=sum(row["native_entries"] for row in all_rows),
            native_returns=sum(row["native_returns"] for row in all_rows),
            expected_zero_divisor_traps=sum(row.get("expected_zero_divisor_traps", 0) for row in all_rows),
            all_four_G3_owner_images_executed=True, finite_probe_images_executed=True,
            unrelated_target_execution=False)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(output / "behavior.json", observer.canonical(report))
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", type=Path)
    parser.add_argument("--chain-report-sha256")
    parser.add_argument("--original-owners-build", type=Path)
    parser.add_argument("--original-owners-build-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
    else:
        if any(item is None for item in (args.chain, args.chain_report_sha256, args.original_owners_build,
                                        args.original_owners_build_sha256, args.output)):
            parser.error("explicit completed chain, original source-built owners, their digests and output required")
        print(json.dumps(run(args.chain, args.chain_report_sha256, args.original_owners_build,
                             args.original_owners_build_sha256, args.output), sort_keys=True))

if __name__ == "__main__":
    main()
