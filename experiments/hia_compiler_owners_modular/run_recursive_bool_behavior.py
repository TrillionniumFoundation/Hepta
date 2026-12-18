#!/usr/bin/env python3
"""Execute complete recursive/bool G3 owners with original budgets and byte oracles."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import resource
import signal
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "hepta.audit.recursive-bool-G3-behavior-request.v1"
NEGATIVES = ("borrow-alias", "borrow-type", "unknown-callee", "unsupported-checked-add")


def bootstrap(output):
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_owners_modular import (
        run_recursive_bool_chain as chain, run_behavior as behavior,
        recursive_bool_cases as cases, run_bool_consumer as consumer, bool_pipeline as pipeline)
    observer, transport, selection, _original_pipeline = chain.bootstrap(output)
    return observer, transport, selection, pipeline, chain, behavior, cases, consumer


def reconcile_current_products(*args):
    from experiments.hia_compiler_owners_modular.bool_products import reconcile_compiled_result
    return reconcile_compiled_result(*args)


def case_source(kind, cases, consumer):
    source, _core, metadata = cases.document(kind)
    workspace, facts = consumer.partition(source, "finite_" + kind.replace("-", "_"), 4)
    return source, workspace, facts, metadata


def negative_packet(original, kind):
    if kind not in NEGATIVES or len(original) < 64:
        raise ValueError("fixed negative object packet required")
    size = struct.unpack_from("<Q", original, 40)[0]
    if not 0 < size <= len(original) - 64:
        raise ValueError("complete original packet required")
    assembly = original[-size:].decode("utf-8")
    if kind in ("borrow-alias", "borrow-type"):
        before = " = call(v0,v1,v2,"
        if assembly.count(before) != 1:
            raise ValueError("one complete public recursive call required")
        assembly = assembly.replace(before, " = call(v0,v1," + ("v1" if kind == "borrow-alias" else "v3") + ",")
    elif kind == "unsupported-checked-add":
        if assembly.count(" = bit.xor(") != 1:
            raise ValueError("one live-local operation required")
        assembly = assembly.replace(" = bit.xor(", " = int.add.checked(")
    else:
        match = re.search(r'\{"function":"[A-Za-z_][A-Za-z_0-9]*"\}', assembly)
        if match is None:
            raise ValueError("complete call identity required")
        assembly = assembly[:match.start()] + '{"function":"missing_recursive_function"}' + assembly[match.end():]
    body = assembly.encode()
    result = bytearray(original[:-size])
    struct.pack_into("<Q", result, 40, len(body))
    return bytes(result) + body


def load_probe(folder, expected, kind, workspace_sha, source_sha, owner_sha, observer, transport, selection):
    selected = selection.capture_file(folder / "probe-selection.json", 65536)
    origin = selection.capture_file(folder / "origin-report.json", 2 << 20)
    value, report = json.loads(selected.raw), json.loads(origin.raw)
    observer.require(observer.digest(selected.raw) == expected
            and set(value) == {"schema", "case", "workspace_sha256", "source_sha256", "image_sha256",
                "payload_sha256", "descriptor_sha256", "objects_sha256", "origin_report_sha256"}
            and value["schema"] == "hepta.audit.recursive-bool-G3-probe-selection.v1" and value["case"] == kind
            and value["workspace_sha256"] == workspace_sha and value["source_sha256"] == source_sha
            and observer.digest(origin.raw) == value["origin_report_sha256"]
            and report["case"] == kind and report["status"] == "COMPILE_ONLY_PASS"
            and report["workspace_sha256"] == workspace_sha and report["source_sha256"] == source_sha
            and report["generations_report_sha256"] == owner_sha and report["completed_native_calls"] == 10
            and observer.owner_completed(report["owner"]), "bound current recursive probe compilation required")
    payload = selection.capture_file(folder / "probe.linked", 8 << 20)
    objects = tuple(selection.capture_file(folder / ("probe-" + str(i) + ".o"), 1 << 20) for i in range(4))
    image, descriptor, abi = transport.unpack_linked(payload.raw, tuple(item.raw for item in objects),
                                                   transport.public_entry_symbol("f0"))
    observer.require(observer.digest(image) == value["image_sha256"]
            and observer.digest(payload.raw) == value["payload_sha256"]
            and observer.digest(descriptor) == value["descriptor_sha256"]
            and [observer.digest(item.raw) for item in objects] == value["objects_sha256"],
            "recursive probe native objects or descriptor differ")
    return image, abi, (selected, origin, payload, *objects)


def child(path, expected):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = path.parent
    observer, transport, selection, pipeline, chain, behavior, cases, consumer = bootstrap(folder)
    require = observer.require
    require(folder == Path.cwd() and path.name == "request.json", "private recursive behavior request required")
    request = selection.capture_file(path, 65536)
    require(observer.digest(request.raw) == expected, "recursive behavior request digest differs")
    value = json.loads(request.raw)
    require(set(value) == {"schema", "mode", "source_root", "source_map_sha256", "corpus_sha256",
            "selection_sha256", "baseline_selection_sha256", "generations_report_sha256",
            "case", "source_sha256", "workspace_sha256", "partition_sha256", "probe_selection_sha256",
            "operands_hex", "expected_signal", "negative_kind", "packet_sha256", "budgets"}
            and value["schema"] == SCHEMA and value["source_root"] == str(ROOT)
            and value["mode"] in ("compile", "probe", "object-refusal") and value["case"] in cases.PROBES
            and value["budgets"] == chain.BUDGETS, "closed fixed recursive behavior request required")
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    current_pins, sources = chain.snapshot(observer, selection)
    require(pins.raw == current_pins and observer.digest(current_pins) == value["source_map_sha256"],
            "current recursive behavior source inventory differs")
    corpus, captures = chain.read_corpus(folder, value["corpus_sha256"], observer, selection)
    source_raw, workspace_raw, facts_raw, _metadata = case_source(value["case"], cases, consumer)
    require(observer.digest(source_raw) == value["source_sha256"]
            and observer.digest(workspace_raw) == value["workspace_sha256"]
            and observer.digest(facts_raw) == value["partition_sha256"], "fixed complete recursion source differs")
    retained = [request, pins, *captures]
    observations, events, result, error, status = [], [], None, None, "HOLD"
    try:
        if value["mode"] in ("compile", "object-refusal"):
            from experiments.hia_compiler_owners_modular.owned_successor import AdmittedOwner
            images, selected_captures = chain.selected_images(folder, value["selection_sha256"], 3,
                corpus, observer, selection)
            require(corpus["baseline_selection_sha256"] == value["baseline_selection_sha256"],
                    "current G3 baseline selection differs")
            retained.extend(selected_captures)
            require(value["probe_selection_sha256"] is None and value["operands_hex"] is None
                    and value["expected_signal"] is None, "compiler/refusal request cannot select a target call")
            if value["mode"] == "compile":
                workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
                retained.append(workspace)
                require(workspace.raw == workspace_raw and value["negative_kind"] is None
                        and value["packet_sha256"] is None, "complete fixed compilation required")
                result = pipeline._compile_with_owner_factory(workspace.raw, "f0", folder, transport, observations, events,
                    lambda: {row["role"]: AdmittedOwner(folder, row, image, observations, value["selection_sha256"])
                             for row, image in images})
                require(len(observations) == 10, "complete four-module recursion compilation required")
                status = "COMPILE_ONLY_PASS"
            else:
                require(value["case"] == "self-u64" and value["negative_kind"] in NEGATIVES,
                        "fixed native refusal source required")
                original = selection.capture_file(folder / "original.packet", 1 << 20)
                wire = selection.capture_file(folder / "original.wire.json", 8 << 20)
                packet = selection.capture_file(folder / "input.packet", 1 << 20)
                retained.extend((original, wire, packet))
                require(original.raw == pipeline.expected_packet(wire.raw, transport.MAGIC)
                        and packet.raw == negative_packet(original.raw, value["negative_kind"])
                        and observer.digest(packet.raw) == value["packet_sha256"],
                        "native refusal must be one exact declared mutation")
                row, image = next(item for item in images if item[0]["role"] == "object")
                owner = AdmittedOwner(folder, row, image, observations, value["selection_sha256"])
                code, out, scratch = owner.invoke(packet.raw, b"\xa5" * (1 << 20), bytes(1 << 20),
                                                   output_limit=1 << 20, workspace_limit=1 << 20)
                require(code == 0xffffffff and out == b"\xa5" * (1 << 20),
                        "native refusal must return canonical failure without output writes")
                result = {"code": code, "scratch_error": struct.unpack_from("<Q", scratch, 40)[0]}
                status = "NATIVE_REFUSAL_PASS"
        else:
            from experiments.hia_compiler_owners_modular.owned_recursive_bool_probe import KnownRecursiveProbe
            require(value["selection_sha256"] is None and value["negative_kind"] is None
                    and value["packet_sha256"] is None and type(value["operands_hex"]) is list,
                    "fixed recursive probe request required")
            operands = tuple(bytes.fromhex(item) for item in value["operands_hex"])
            if value["expected_signal"] is None:
                require(operands == cases.normal_inputs(value["case"]), "entire finite input matrix required")
            else:
                require(value["expected_signal"] == signal.SIGSEGV and operands == cases.trap_inputs(value["case"]),
                        "fixed separate deep-recursion process-failure input required")
            image, abi, probe_captures = load_probe(folder, value["probe_selection_sha256"], value["case"],
                value["workspace_sha256"], value["source_sha256"], value["generations_report_sha256"],
                observer, transport, selection)
            retained.extend(probe_captures)
            probe = KnownRecursiveProbe(folder, value["case"], image, abi)
            for index, raw in enumerate(operands):
                row, output, scratch = probe.invoke(index, raw)
                observations.append(row)
                expected_result = cases.oracle(value["case"], raw)
                require(expected_result is not None and (row["core_u32"], output, scratch) == expected_result,
                        "recursive call differs from independent full-byte oracle")
            status = "FINITE_RECURSION_PASS"
    except pipeline.CompilationRefused as refused:
        status = "WORKSPACE_REJECTED"
        error = {"phase": refused.phase, "code": refused.status, "message": str(refused)}
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for item in (*sources, *retained):
            item.recheck()
        require(chain.snapshot(observer, selection)[0] == current_pins, "recursive behavior sources changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": "hepta.audit.recursive-bool-G3-behavior-child.v1", "status": status, "request_sha256": expected,
            **{key: value[key] for key in ("source_map_sha256", "corpus_sha256", "selection_sha256",
                "baseline_selection_sha256", "generations_report_sha256", "source_sha256", "workspace_sha256",
                "partition_sha256", "probe_selection_sha256", "packet_sha256")},
            "observations": observations, "completed_native_calls": len(observations),
            "events": events, "result": result, "error": error, "retained_inputs_unchanged": True}))
        print(json.dumps({"status": status, "completed_native_calls": len(observations)}), flush=True)


def owned(folder, request, files, observer):
    from tools.hia_selfhost_process_owner import run_owned
    folder.mkdir(mode=0o700)
    if any(name.startswith("baseline/") for name in files):
        (folder / "baseline").mkdir(mode=0o700)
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


def validate_child(folder, owner, request_raw, observer, selection):
    observer.require(observer.owner_completed(owner), "original bounded recursive owner did not complete")
    captured = selection.capture_file(folder / "native-result.json", 2 << 20)
    observed, request = json.loads(captured.raw), json.loads(request_raw)
    keys = ("source_map_sha256", "corpus_sha256", "selection_sha256", "baseline_selection_sha256",
            "generations_report_sha256", "source_sha256", "workspace_sha256", "partition_sha256",
            "probe_selection_sha256", "packet_sha256")
    observer.require(observed["request_sha256"] == observer.digest(request_raw)
            and all(observed[key] == request[key] for key in keys)
            and observed["retained_inputs_unchanged"] is True, "recursive child request binding differs")
    return captured, observed


def check_slots(observed, selected, observer):
    metadata = json.loads(selected)["owners"]
    for row in observed["observations"]:
        expected = next(item for item in metadata if item["role"] == row["role"])
        observer.require(row["ABI"] == "three-logical-16-byte-slots-and-result"
                and row["C_status"] == 0 and row["RAX_meaning"] == "C_wrapper_status"
                and row["owner_selection_sha256"] == observer.digest(selected)
                and row["entry_offset"] == expected["entry_offset"]
                and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                    "slots_unchanged", "result_slot_guards_unchanged")), "recursive compiler slot binding differs")


def retained_files(folder, files, observer, selection):
    for name, initial in files.items():
        bound = observer.MAX_PIN_BYTES if name == "source-map.json" else 8 << 20
        observer.require(selection.capture_file(folder / name, bound).raw == initial,
                         "retained recursive behavior input changed")


def stage(folder, request, files, selected, observer, transport, selection, behavior):
    owner, raw = owned(folder, request, files, observer)
    report = {"schema": "hepta.audit.recursive-bool-G3-compile-stage.v1", "status": "HOLD", "case": request["case"],
        "owner": owner, "source_sha256": request["source_sha256"], "workspace_sha256": request["workspace_sha256"],
        "generations_report_sha256": request["generations_report_sha256"],
        "compiler_selection_sha256": observer.digest(selected), "request_sha256": observer.digest(raw),
        "source_map_sha256": request["source_map_sha256"], "negative_kind": request["negative_kind"]}
    try:
        captured, observed = validate_child(folder, owner, raw, observer, selection)
        metadata = json.loads(selected)["owners"]
        calls = behavior.call_selection(selection, {row["role"]: row["image_sha256"] for row in metadata})
        report["mutable_files_reconciled"] = observer.reconcile_mutable_files(folder, observed, calls)
        check_slots(observed, selected, observer)
        expected = "COMPILE_ONLY_PASS" if request["mode"] == "compile" else "NATIVE_REFUSAL_PASS"
        count = 10 if request["mode"] == "compile" else 1
        observer.require(observed["status"] == expected and observed["error"] is None
                and observed["completed_native_calls"] == count, "recursive native stage refused or incomplete")
        if request["mode"] == "compile":
            report["native_products_bound_to_actual_outputs"] = reconcile_current_products(
                folder, observed, calls, transport, "f0", files["workspace.json"])
        else:
            row = observed["observations"][0]
            output = selection.capture_file(folder / row["output_storage"], (1 << 20) + 32)
            observer.require(row["role"] == "object" and row["core_u32"] == 0xffffffff
                    and output.raw[16:-16] == b"\xa5" * (1 << 20)
                    and observed["result"]["scratch_error"] != 0, "original native refusal or unchanged output differs")
            exact_errors = {"borrow-alias": 16, "borrow-type": 25,
                            "unknown-callee": 23, "unsupported-checked-add": 36}
            observer.require(observed["result"]["scratch_error"] == exact_errors[request["negative_kind"]],
                             "the exact retained native refusal code differs")
        retained_files(folder, files, observer, selection)
        report.update(status=expected, completed_native_calls=count, native_report_sha256=observer.digest(captured.raw),
                      child=observed)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(folder / "report.json", observer.canonical(report))
    return report


def deep_failure(owner):
    cleanup = owner.get("cleanup", {})
    return (owner.get("status") == "QUALIFICATION_FAILED" and owner.get("returncode") == -signal.SIGSEGV
        and owner.get("supervisor_returncode") == 1 and owner.get("timed_out") is False
        and owner.get("exit_observed_before_deadline") is True
        and owner.get("qualification_seconds") == 20 and owner.get("cleanup_seconds") == 3
        and owner.get("event_overflow") is False and cleanup.get("complete") is True
        and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
        and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == []
        and cleanup.get("deadline_exceeded") is False)


def probe_stage(folder, request, files, compile_folder, is_deep, observer, transport, selection, behavior, cases):
    original = selection.capture_file(compile_folder / "report.json", 2 << 20)
    compiled = json.loads(original.raw)
    selected = selection.capture_file(compile_folder / "selected-owners.json", 65536)
    metadata = json.loads(selected.raw)["owners"]
    calls = behavior.call_selection(selection, {row["role"]: row["image_sha256"] for row in metadata})
    observer.reconcile_mutable_files(compile_folder, compiled["child"], calls)
    workspace = selection.capture_file(compile_folder / "workspace.json", 8 << 20)
    reconcile_current_products(compile_folder, compiled["child"], calls, transport, "f0", workspace.raw)
    payload = selection.capture_file(compile_folder / "compiled.linked", 8 << 20)
    objects = tuple(selection.capture_file(compile_folder / ("module-" + str(i).zfill(3) + ".o"), 1 << 20)
                    for i in range(4))
    image, descriptor, abi = transport.unpack_linked(payload.raw, tuple(item.raw for item in objects),
                                                   transport.public_entry_symbol("f0"))
    manifest = observer.canonical({"schema": "hepta.audit.recursive-bool-G3-probe-selection.v1", "case": request["case"],
        "workspace_sha256": request["workspace_sha256"], "source_sha256": request["source_sha256"],
        "image_sha256": observer.digest(image), "payload_sha256": observer.digest(payload.raw),
        "descriptor_sha256": observer.digest(descriptor), "objects_sha256": [observer.digest(item.raw) for item in objects],
        "origin_report_sha256": observer.digest(original.raw)})
    request = {**request, "mode": "probe", "selection_sha256": None,
        "probe_selection_sha256": observer.digest(manifest), "expected_signal": int(signal.SIGSEGV) if is_deep else None,
        "operands_hex": [item.hex() for item in
                         (cases.trap_inputs(request["case"]) if is_deep else cases.normal_inputs(request["case"]))]}
    files = {"source-map.json": files["source-map.json"], "corpus.json": files["corpus.json"],
        "baseline-selected-owners.json": files["baseline-selected-owners.json"],
        "probe-selection.json": manifest, "origin-report.json": original.raw, "probe.linked": payload.raw,
        **{"probe-" + str(i) + ".o": item.raw for i, item in enumerate(objects)}}
    owner, raw = owned(folder, request, files, observer)
    report = {"schema": "hepta.audit.recursive-bool-G3-runtime-stage.v1", "status": "HOLD", "case": request["case"],
        "owner": owner, "request_sha256": observer.digest(raw), "image_sha256": observer.digest(image),
        "expected_signal": request["expected_signal"], "operands_hex": request["operands_hex"],
        "post_return_checks_completed": False, "per_call_memory_safety_proved": False}
    try:
        if is_deep:
            observer.require(deep_failure(owner), "fixed deep recursion did not fail and reap under original budgets")
            operand = cases.trap_inputs(request["case"])[0]
            behavior.reconcile_trap(folder, request["case"], operand, observer.digest(image),
                abi["callable_offset"], observer, selection, cases)
            report.update(status="EXPECTED_DEEP_RECURSION_PROCESS_FAILURE", native_entries=1, native_returns=0,
                expected_process_failures=1, original_mutable_guards_unchanged_after_ECHILD=True,
                exact_fault_address_observed=False, post_return_source_RX_and_slot_checks_claimed=False)
        else:
            captured, observed = validate_child(folder, owner, raw, observer, selection)
            operands = cases.normal_inputs(request["case"])
            observer.require(observed["status"] == "FINITE_RECURSION_PASS" and observed["error"] is None
                    and observed["completed_native_calls"] == len(operands), "entire fixed normal recursion matrix required")
            calls = behavior.call_selection(selection, {request["case"]: observer.digest(image)})
            observer.reconcile_mutable_files(folder, observed, calls)
            for row, operand in zip(observed["observations"], operands, strict=True):
                out = selection.capture_file(folder / row["output_storage"], 1 << 20).raw[16:-16]
                work = selection.capture_file(folder / row["workspace_storage"], 1 << 20).raw[16:-16]
                observer.require(row["role"] == request["case"] and row["source_sha256"] == observer.digest(operand)
                        and row["ABI"] == "three-logical-16-byte-slots-and-result"
                        and row["entry_offset"] == abi["callable_offset"] and row["C_status"] == 0
                        and row["RAX_meaning"] == "C_wrapper_status"
                        and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                            "slots_unchanged", "result_slot_guards_unchanged"))
                        and (row["core_u32"], out, work) == cases.oracle(request["case"], operand),
                        "recursive return, live locals or actual borrowed bytes differ from independent oracle")
            report.update(status="FINITE_RECURSION_PASS", native_entries=len(operands), native_returns=len(operands),
                          expected_process_failures=0, post_return_checks_completed=True,
                          native_report_sha256=observer.digest(captured.raw))
        retained_files(folder, files, observer, selection)
        for item in (original, selected, workspace, payload, *objects):
            item.recheck()
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(folder / "report.json", observer.canonical(report))
    return report


def preserve_self_formals(workspace):
    """A separate negative control retains formal order to reach the tail gate.

    The original swapped-borrow case remains a separate rejection control. This
    changes exactly the two mutbuf arguments of its one self call, retaining all
    functions, instructions, declarations, module identities and other operands.
    """
    from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire
    value = json.loads(workspace)
    changed = 0
    for module in value["modules"]:
        for function in module["core"]["functions"]:
            for block in function["blocks"]:
                for op in block["ops"]:
                    if op["op"] == "call" and op["attrs"]["function"] == function["name"]:
                        if len(op["args"]) != 5 or function["returns"] != ["u64"] or (
                            [p["type"] for p in function["params"]] != ["readbuf", "mutbuf", "mutbuf", "u64", "u64"]
                            or op["args"][1] == op["args"][2]):
                            raise ValueError("fixed recursive negative control differs")
                        op["args"][1], op["args"][2] = op["args"][2], op["args"][1]
                        changed += 1
    if changed != 1:
        raise ValueError("one fixed self call required")
    return wire(value)


def original_refusal(folder, control, workspace, owners, owners_sha, observer, selection):
    folder.mkdir(mode=0o700)
    observer.save(folder / "workspace.json", workspace)
    command = [sys.executable, "-I", "-B",
        str(ROOT / "experiments/hia_compiler_modules_v5_workspace/compile_workspace.py"),
        "--workspace", str(folder / "workspace.json"), "--entry", "f0",
        "--owners-build", str(owners), "--owners-build-sha256", owners_sha, "--output", str(folder / "owned")]
    process = subprocess.run(command, cwd=ROOT, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
                             capture_output=True)
    observer.save(folder / "stdout.raw", process.stdout)
    observer.save(folder / "stderr.raw", process.stderr)
    captured = selection.capture_file(folder / "owned/report.json", 2 << 20)
    value = json.loads(captured.raw)
    observed = value["child"]
    observer.require(process.returncode == 2 and observer.owner_completed(value["owner"])
            and value["status"] == "WORKSPACE_REJECTED" and observed["result"] is None
            and observed["error"]["phase"] == "native_object" and observed["error"]["code"] == 0xffffffff
            and 1 <= observed["completed_native_calls"] <= 10, "original fixed V5 must refuse recursive source")
    row = observed["observations"][-1]
    scratch = selection.capture_file(folder / "owned" / row["workspace_storage"], (1 << 20) + 32).raw[16:-16]
    code = struct.unpack_from("<Q", scratch, 40)[0]
    expected = {"self-swapped-formals": 29, "self-preserved-formals": 59, "mutual-u64": 56}
    observer.require(control in expected and code == expected[control],
                     "original formal-origin, tail-self or acyclic-call refusal differs")
    output = selection.capture_file(folder / "owned" / row["output_storage"], (1 << 20) + 32).raw
    observer.require(row["role"] == "object" and output[16:-16] == b"\xa5" * (1 << 20),
                     "original recursive refusal changed output")
    return {"case": control, "status": value["status"], "native_entries": observed["completed_native_calls"],
            "native_returns": observed["completed_native_calls"], "report_sha256": observer.digest(captured.raw),
            "workspace_sha256": observer.digest(workspace), "original_error": code, "error": observed["error"]}


def run(baseline_folder, baseline_sha, generations, generations_sha, original_owners, original_owners_sha, output):
    started_ns, parent_cpu_started_ns = time.monotonic_ns(), time.process_time_ns()
    children_started = resource.getrusage(resource.RUSAGE_CHILDREN)
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("recursive evidence output must be outside the repository")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer, transport, selection, pipeline, chain, behavior, cases, consumer = bootstrap(output)
    pins, sources = chain.snapshot(observer, selection)
    baseline_folder, generations = baseline_folder.resolve(strict=True), generations.resolve(strict=True)
    original_owners = original_owners.resolve(strict=True)
    from experiments.hia_compiler_owners_modular.recursive_bool_generations import admit
    corpus, selected, images, owner_captures = admit(generations, generations_sha,
        baseline_folder, baseline_sha, pins, observer, transport, selection, chain)
    base_selected = images["baseline-selected-owners.json"]
    files = {"source-map.json": pins, "corpus.json": corpus, "selected-owners.json": selected, **images}
    observer.save(output / "source-map.json", pins)
    observer.save(output / "selected-owners.json", selected)
    observer.save(output / "corpus.json", corpus)
    filesystem = None
    for line in Path("/proc/mounts").read_text().splitlines():
        fields = line.split()
        if len(fields) >= 3:
            mount = Path(fields[1])
            if output == mount or mount in output.parents:
                if filesystem is None or len(str(mount)) > len(filesystem["mountpoint"]):
                    filesystem = {"mountpoint": str(mount), "filesystem": fields[2]}
    report = {"schema": "hepta.audit.recursive-bool-G3-owner-behavior.v1", "status": "HOLD",
        "source_map_sha256": observer.digest(pins), "baseline_chain_report_sha256": baseline_sha,
        "generations_report_sha256": generations_sha, "generations_folder": str(generations),
        "compiler_selection_sha256": observer.digest(selected),
        "baseline_selection_sha256": observer.digest(base_selected), "owner_profile": chain.PROFILE,
        "original_source_owners_report_sha256": original_owners_sha,
        "compile_cases": [], "probes": [], "native_refusals": [], "original_V5_refusals": [],
        "budgets_per_owned_process": chain.BUDGETS,
        "address_space_limit_bytes": 256 << 20, "stack_limit_bytes": 8 << 20,
        "evidence_filesystem": filesystem, "cold_qualification_passed": False,
        "ordinary_compiler_profile_changed": False, "all_input_termination_proved": False,
        "all_input_machine_refinement_proved": False, "per_call_memory_safety_proved": False,
        "host_Core_partition_and_process_bridge_retained": True,
        "new_recursive_bool_four_owner_successor_fixed_point_observed": True}
    requests, workspaces = {}, {}

    def retain(category, row):
        report[category].append(row)
        ordinal = sum(len(report[key]) for key in ("compile_cases", "probes", "native_refusals", "original_V5_refusals"))
        observer.save(output / ("progress-" + str(ordinal).zfill(3) + ".json"), observer.canonical(report))
        print(json.dumps({"category": category, **row}, sort_keys=True), flush=True)

    try:
        for kind in cases.PROBES:
            source, workspace, facts, metadata = case_source(kind, cases, consumer)
            request = {"schema": SCHEMA, "mode": "compile", "source_root": str(ROOT),
                "source_map_sha256": observer.digest(pins), "corpus_sha256": observer.digest(corpus),
                "selection_sha256": observer.digest(selected),
                "baseline_selection_sha256": observer.digest(base_selected),
                "generations_report_sha256": generations_sha, "case": kind,
                "source_sha256": observer.digest(source), "workspace_sha256": observer.digest(workspace),
                "partition_sha256": observer.digest(facts), "probe_selection_sha256": None,
                "operands_hex": None, "expected_signal": None, "negative_kind": None, "packet_sha256": None,
                "budgets": chain.BUDGETS}
            requests[kind], workspaces[kind] = request, workspace
            current_files = {**files, "input.hepta": source, "workspace.json": workspace,
                             "partition.json": facts, "case.json": observer.canonical(metadata)}
            compile_folder = output / ("compile-" + kind)
            value = stage(compile_folder, request, current_files, selected,
                          observer, transport, selection, behavior)
            retain("compile_cases", {"case": kind, "status": value["status"],
                "native_entries": value["completed_native_calls"], "native_returns": value["completed_native_calls"],
                "report_sha256": observer.digest(observer.canonical(value)),
                "source_sha256": observer.digest(source), "partition": json.loads(facts)})
            for is_deep in (False, True):
                folder = output / (("deep-" if is_deep else "normal-") + kind)
                value = probe_stage(folder, request, current_files, compile_folder, is_deep,
                                    observer, transport, selection, behavior, cases)
                retain("probes", {"case": kind, "status": value["status"],
                    "native_entries": value["native_entries"], "native_returns": value["native_returns"],
                    "expected_process_failures": value["expected_process_failures"],
                    "report_sha256": observer.digest(observer.canonical(value)),
                    "original_budgets_preserved": True})
        controls = (("self-swapped-formals", workspaces["self-u64"]),
                    ("self-preserved-formals", preserve_self_formals(workspaces["self-u64"])),
                    ("mutual-u64", workspaces["mutual-u64"]))
        for control, workspace in controls:
            value = original_refusal(output / ("original-V5-refusal-" + control), control, workspace,
                original_owners, original_owners_sha, observer, selection)
            retain("original_V5_refusals", value)

        known_folder = output / "compile-self-u64"
        known_report = selection.capture_file(known_folder / "report.json", 2 << 20)
        known = json.loads(known_report.raw)
        known_selected = selection.capture_file(known_folder / "selected-owners.json", 65536)
        calls = behavior.call_selection(selection, {
            row["role"]: row["image_sha256"] for row in json.loads(known_selected.raw)["owners"]})
        observer.reconcile_mutable_files(known_folder, known["child"], calls)
        reconcile_current_products(known_folder, known["child"], calls, transport,
                                          "f0", workspaces["self-u64"])
        packet = selection.capture_file(known_folder / "module-003.packet", 1 << 20)
        wire = selection.capture_file(known_folder / "module-003.wire.json", 8 << 20)
        observer.require(packet.raw == pipeline.expected_packet(wire.raw, transport.MAGIC),
                         "known complete recursive public module packet differs")
        for kind in NEGATIVES:
            mutated = negative_packet(packet.raw, kind)
            request = {**requests["self-u64"], "mode": "object-refusal",
                       "negative_kind": kind, "packet_sha256": observer.digest(mutated)}
            value = stage(output / ("native-refusal-" + kind), request,
                {**files, "original.packet": packet.raw, "original.wire.json": wire.raw, "input.packet": mutated},
                selected, observer, transport, selection, behavior)
            retain("native_refusals", {"case": kind, "status": value["status"],
                "native_entries": value["completed_native_calls"], "native_returns": value["completed_native_calls"],
                "scratch_error": value["child"]["result"]["scratch_error"],
                "report_sha256": observer.digest(observer.canonical(value))})
        for item in (*sources, *owner_captures, known_report, known_selected, packet, wire):
            item.recheck()
        observer.require(chain.snapshot(observer, selection)[0] == pins,
                         "recursive behavior source closure changed")
        rows = report["compile_cases"] + report["probes"] + report["native_refusals"] + report["original_V5_refusals"]
        again_corpus, again_selected, again_images, again_captures = admit(generations, generations_sha,
            baseline_folder, baseline_sha, pins, observer, transport, selection, chain)
        observer.require((again_corpus, again_selected, again_images) == (corpus, selected, images),
                         "complete G3 provenance changed during finite behavior")
        for item in again_captures:
            item.recheck()
        report.update(status="RECURSIVE_BOOL_G3_FINITE_BEHAVIOR_PASS",
            native_entries=sum(row["native_entries"] for row in rows),
            native_returns=sum(row["native_returns"] for row in rows),
            expected_process_failures=sum(row.get("expected_process_failures", 0) for row in rows),
            all_four_selected_owner_images_executed=True, finite_recursive_probe_images_executed=True,
            original_V5_tail_and_cycle_refusals_preserved=True, unrelated_target_execution=False)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        children_ended = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu_ns = time.process_time_ns() - parent_cpu_started_ns
        user = children_ended.ru_utime - children_started.ru_utime
        system = children_ended.ru_stime - children_started.ru_stime
        report["complete_request_observation"] = {
            "scope": "run entry before admission through final reconciliation; excludes interpreter and CLI startup",
            "wall_ns": time.monotonic_ns() - started_ns, "parent_CPU_ns": cpu_ns,
            "waited_children_user_seconds": user, "waited_children_system_seconds": system,
            "parent_plus_waited_children_CPU_seconds": cpu_ns / 1e9 + user + system,
            "same_as_original_native_owner_budget": False}
        observer.save(output / "behavior.json", observer.canonical(report))
    return report


def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated Python without bytecode writes required")
    if any(key.startswith("HEPTA_HIA_") for key in os.environ):
        raise ValueError("recursive behavior refuses ambient native selectors")
    sys.path.insert(0, str(ROOT))
    from hepta.hia_module_import_scope import select_repository_namespaces
    select_repository_namespaces()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-chain", type=Path)
    parser.add_argument("--baseline-report-sha256")
    parser.add_argument("--generations", type=Path)
    parser.add_argument("--generations-report-sha256")
    parser.add_argument("--original-owners-build", type=Path)
    parser.add_argument("--original-owners-build-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
    else:
        required = (args.baseline_chain, args.baseline_report_sha256, args.generations,
            args.generations_report_sha256, args.original_owners_build,
            args.original_owners_build_sha256, args.output)
        if any(value is None for value in required):
            parser.error("original chain, recursive generation chain, original generation chains, all digests and fresh output required")
        result = run(*required)
        print(json.dumps({key: result[key] for key in ("status", "native_entries",
            "native_returns", "expected_process_failures")}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
