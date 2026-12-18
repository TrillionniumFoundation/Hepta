#!/usr/bin/env python3
"""Run the HIA ABI packer for one admitted complete consumer, without executing it."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import resource
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "hepta.audit.generic-slot-bridge-request.v1"
LIMIT = 1 << 20

def bootstrap(output):
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_owners_modular import run_chain as chain, run_behavior as behavior
    from experiments.hia_compiler_owners_modular import run_consumer as consumer, generate_slot_bridge as bridge
    observer, transport, selection, pipeline = chain.bootstrap(output)
    return observer, transport, selection, pipeline, chain, behavior, consumer, bridge

def admit_consumer(folder, expected_sha, chain_folder, chain_sha, pins, observer, transport, selection,
                   chain, behavior, consumer, bridge):
    from experiments.hia_compiler_owners_modular import recursive_selection
    initial = selection.capture_file(folder / "report.json", 2 << 20)
    observer.require(observer.digest(initial.raw) == expected_sha, "selected consumer report differs")
    if json.loads(initial.raw).get("schema") == recursive_selection.REPORT_SCHEMA:
        value = recursive_selection.admit_compiled(folder, expected_sha, chain_folder, chain_sha, pins,
            observer, transport, selection, chain, behavior, consumer, bridge)
        initial.recheck()
        return value[0], value[1], (*value[2], initial)
    _corpus, selected, _images = behavior.admit_chain(chain_folder, chain_sha, pins,
        observer, transport, selection, chain)
    report_file = selection.capture_file(folder / "report.json", 2 << 20)
    observer.require(observer.digest(report_file.raw) == expected_sha, "selected consumer report differs")
    report = json.loads(report_file.raw)
    observer.require(report["status"] == "COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
            and report["chain_report_sha256"] == chain_sha and observer.owner_completed(report["owner"])
            and report["target_image_loaded"] is False and report["target_image_executed"] is False
            and report["classic_six_argument_entry_provided"] is False
            and report["budgets_per_owned_process"] == chain.BUDGETS,
            "completed original bounded consumer required")
    old_pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    observer.require(observer.digest(old_pins.raw) == report["source_map_sha256"]
            and all(json.loads(pins)["files"].get(name) == value
                    for name, value in json.loads(old_pins.raw)["files"].items()),
            "original consumer compiler source changed")
    owner_file = selection.capture_file(folder / "owner.json", 1 << 20)
    request_file = selection.capture_file(folder / "request.json", 65536)
    child_file = selection.capture_file(folder / "native-result.json", 2 << 20)
    selected_file = selection.capture_file(folder / "selected-owners.json", 65536)
    source_file = selection.capture_file(folder / "input.hepta", LIMIT)
    workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
    facts = selection.capture_file(folder / "partition.json", 2 << 20)
    observed, request = json.loads(child_file.raw), json.loads(request_file.raw)
    observer.require(observer.digest(owner_file.raw) == report["owner"]["receipt_sha256"]
            and observer.digest(request_file.raw) == report["request_sha256"] == observed["request_sha256"]
            and observer.digest(child_file.raw) == report["native_report_sha256"]
            and selected_file.raw == selected
            and observer.digest(selected) == report["selection_sha256"] == observed["selection_sha256"]
            and observer.digest(source_file.raw) == report["source_sha256"] == request["source_sha256"]
            and observer.digest(workspace.raw) == report["workspace_sha256"] == observed["workspace_sha256"]
            and observer.digest(facts.raw) == report["partition_sha256"] == request["partition_sha256"]
            and observed["status"] == report["status"] and observed["error"] is None
            and observed["retained_inputs_unchanged"] is True
            and observed["completed_native_calls"] == report["completed_native_calls"] == 2 * request["parts"] + 2,
            "consumer source/request/owner/product lineage differs")
    exact_workspace, exact_facts = consumer.partition(source_file.raw, request["namespace"], request["parts"])
    observer.require(exact_workspace == workspace.raw and exact_facts == facts.raw,
                     "original consumer complete source no longer derives its workspace")
    consumer.bind_partition(workspace.raw, facts.raw, request["namespace"], request["parts"])
    metadata = json.loads(selected)["owners"]
    calls = behavior.call_selection(selection, {row["role"]: row["image_sha256"] for row in metadata})
    observer.reconcile_mutable_files(folder, observed, calls)
    observer.reconcile_compiled_result(folder, observed, calls, transport, "f0", workspace.raw)
    image = selection.capture_file(folder / "compiled.elf", LIMIT)
    linked = selection.capture_file(folder / "compiled.linked", 8 << 20)
    descriptor = selection.capture_file(folder / "compiled.abi", 65536)
    abi = observed["result"]["entry"]
    observer.require(abi == report["entry"] and abi["image_sha256"] == observer.digest(image.raw)
            and abi["payload_sha256"] == observer.digest(linked.raw)
            and abi["descriptor_sha256"] == observer.digest(descriptor.raw)
            and abi["parameters"] == ["readbuf", "mutbuf", "mutbuf"] and abi["returns"] == ["u32"]
            and abi["effects"] == ["read", "write", "trap"]
            and 256 <= len(image.raw) <= bridge.MAX_IMAGE_BYTES
            and type(abi["callable_offset"]) is int and 256 <= abi["callable_offset"] <= len(image.raw) - 13,
            "exact admitted slot target ABI required")
    captures = [report_file, old_pins, owner_file, request_file, child_file, selected_file,
                source_file, workspace, facts, image, linked, descriptor]
    for item in captures:
        item.recheck()
    return image.raw, abi, tuple(captures)

def child(request_path, expected_sha):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = request_path.parent
    observer, transport, selection, _pipeline, chain, behavior, _consumer, bridge = bootstrap(folder)
    require = observer.require
    require(folder == Path.cwd() and request_path.name == "request.json", "private bridge request required")
    request = selection.capture_file(request_path, 65536)
    require(observer.digest(request.raw) == expected_sha, "bridge request digest differs")
    value = json.loads(request.raw)
    require(set(value) == {"schema", "source_root", "source_map_sha256", "compiler_sha256",
            "bridge_source_sha256", "bridge_metadata_sha256", "consumer_report_sha256",
            "target_image_sha256", "target_image_bytes", "target_entry_offset", "packet_sha256", "budgets"}
            and value["schema"] == SCHEMA and value["source_root"] == str(ROOT)
            and value["budgets"] == chain.BUDGETS, "closed bridge request required")
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    current_pins, sources = chain.snapshot(observer, selection)
    require(pins.raw == current_pins and observer.digest(current_pins) == value["source_map_sha256"],
            "bridge current source inventory differs")
    from experiments.hia_compiler_modules_v5_workspace.owner_build import (
        DEVELOPMENT_COMPILER_SHA256, DEVELOPMENT_COMPILER_BYTES)
    compiler = selection.capture_file(folder / "compiler.image.bin", LIMIT)
    producer_source = selection.capture_file(folder / "slot_bridge.hepta", LIMIT)
    producer_metadata = selection.capture_file(folder / "slot_bridge.json", 65536)
    packet = selection.capture_file(folder / "input.packet", LIMIT + 32)
    require(observer.digest(compiler.raw) == value["compiler_sha256"] == DEVELOPMENT_COMPILER_SHA256
            and len(compiler.raw) == DEVELOPMENT_COMPILER_BYTES
            and observer.digest(producer_source.raw) == value["bridge_source_sha256"]
            and observer.digest(producer_metadata.raw) == value["bridge_metadata_sha256"]
            and producer_source.raw == selection.capture_file(bridge.HERE / "slot_bridge.hepta", LIMIT).raw
            and producer_metadata.raw == selection.capture_file(bridge.HERE / "slot_bridge.json", 65536).raw
            and observer.digest(packet.raw) == value["packet_sha256"],
            "bridge compiler/source/packet input differs")
    target = packet.raw[32:]
    require(packet.raw[:32] == struct.pack("<4Q", bridge.MAGIC, 1, len(target), value["target_entry_offset"])
            and observer.digest(target) == value["target_image_sha256"]
            and len(target) == value["target_image_bytes"] <= bridge.MAX_IMAGE_BYTES,
            "bridge packet differs from admitted complete target")
    observations, error, status = [], None, "HOLD"
    try:
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        loaded_compiler = NativeHiaJsonImage(compiler.raw, observer.digest(compiler.raw))
        image, built = chain.seed_call(folder, 0, "bridge-source-build", compiler.raw,
                                      loaded_compiler, producer_source.raw, observer)
        observations.append(built)
        observer.save(folder / "bridge-compiler.image.bin", image)
        loaded_bridge = NativeHiaJsonImage(image, observer.digest(image))
        packed, packed_row = chain.seed_call(folder, 1, "bridge-pack", image, loaded_bridge, packet.raw, observer)
        observations.append(packed_row)
        prefix, hole = bridge.template()
        expected = bytearray(prefix)
        struct.pack_into("<I", expected, hole, bridge.PREFIX_BYTES + value["target_entry_offset"] - hole - 4)
        require(packed == bytes(expected) + target, "HIA bridge changed its selected target or ABI prefix")
        observer.save(folder / "consumer.classic.bin", packed)
        status = "HIA_BRIDGED_CONSUMER_UNEXECUTED"
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for item in (*sources, request, pins, compiler, producer_source, producer_metadata, packet):
            item.recheck()
        require(chain.snapshot(observer, selection)[0] == current_pins, "bridge sources changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": "hepta.audit.generic-slot-bridge-child.v1", "status": status,
            "request_sha256": expected_sha, "source_map_sha256": value["source_map_sha256"],
            "packet_sha256": value["packet_sha256"], "target_image_sha256": value["target_image_sha256"],
            "consumer_report_sha256": value["consumer_report_sha256"],
            "bridge_source_sha256": value["bridge_source_sha256"],
            "observations": observations, "completed_native_calls": len(observations), "error": error,
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False}))
        print(json.dumps({"status": status, "completed_native_calls": len(observations)}), flush=True)

def run(consumer_folder, consumer_sha, chain_folder, chain_sha, compiler_path, output):
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("bridge output must be outside repository")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer, transport, selection, _pipeline, chain, behavior, consumer, bridge = bootstrap(output)
    pins, sources = chain.snapshot(observer, selection)
    image, abi, original_consumer = admit_consumer(consumer_folder.resolve(strict=True), consumer_sha,
        chain_folder.resolve(strict=True), chain_sha, pins, observer, transport, selection,
        chain, behavior, consumer, bridge)
    from experiments.hia_compiler_modules_v5_workspace.owner_build import (
        DEVELOPMENT_COMPILER_SHA256, DEVELOPMENT_COMPILER_BYTES)
    compiler = selection.capture_file(compiler_path.resolve(strict=True), LIMIT)
    observer.require(observer.digest(compiler.raw) == DEVELOPMENT_COMPILER_SHA256
            and len(compiler.raw) == DEVELOPMENT_COMPILER_BYTES, "exact separate development B3 required")
    generated, metadata = bridge.document()
    source = selection.capture_file(bridge.HERE / "slot_bridge.hepta", LIMIT)
    source_metadata = selection.capture_file(bridge.HERE / "slot_bridge.json", 65536)
    observer.require(source.raw == generated and json.loads(source_metadata.raw) == metadata,
                     "HIA bridge source differs from independent regeneration")
    packet = struct.pack("<4Q", bridge.MAGIC, 1, len(image), abi["callable_offset"]) + image
    request = {"schema": SCHEMA, "source_root": str(ROOT), "source_map_sha256": observer.digest(pins),
        "compiler_sha256": observer.digest(compiler.raw), "bridge_source_sha256": observer.digest(source.raw),
        "bridge_metadata_sha256": observer.digest(source_metadata.raw), "consumer_report_sha256": consumer_sha,
        "target_image_sha256": observer.digest(image), "target_image_bytes": len(image),
        "target_entry_offset": abi["callable_offset"], "packet_sha256": observer.digest(packet),
        "budgets": chain.BUDGETS}
    files = {"source-map.json": pins, "compiler.image.bin": compiler.raw,
        "slot_bridge.hepta": source.raw, "slot_bridge.json": source_metadata.raw, "input.packet": packet}
    for name, raw in files.items():
        observer.save(output / name, raw)
    raw_request = observer.canonical(request)
    observer.save(output / "request.json", raw_request)
    report = {"schema": "hepta.audit.generic-HIA-slot-bridge.v1", "status": "HOLD",
        "compiler_scope": "EXPLICIT_DEVELOPMENT_B3_REUSE", "source_map_sha256": observer.digest(pins),
        "request_sha256": observer.digest(raw_request), "consumer_report_sha256": consumer_sha,
        "chain_report_sha256": chain_sha, "bridge_source_sha256": observer.digest(source.raw),
        "internal_slot_image_sha256": observer.digest(image), "internal_entry_offset": abi["callable_offset"],
        "prefix_bytes": bridge.PREFIX_BYTES, "classic_entry_offset": 0,
        "classic_parameters": ["pointer", "u64", "pointer", "u64", "pointer", "u64"],
        "Core_parameters": abi["parameters"], "Core_returns": abi["returns"],
        "budgets_per_owned_process": chain.BUDGETS, "original_consumer_custody_rechecked": True,
        "target_image_loaded": False, "target_image_executed": False,
        "whole_product_native_complete": False, "full_cold_qualification_passed": False}
    try:
        from tools.hia_selfhost_process_owner import run_owned
        owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--child",
            str(output / "request.json"), "--request-sha256", observer.digest(raw_request)],
            cwd=output, env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
                "HIA_COMPILER_MODULE_V4_OUTPUT": str(output), "HIA_COMPILER_MODULE_V5_OUTPUT": str(output)},
            stdout_path=output / "child.stdout.raw", stderr_path=output / "child.stderr.raw",
            receipt_path=output / "owner.json", qualification_seconds=20, cleanup_seconds=3)
        report["owner"] = owner
        observer.require(observer.owner_completed(owner), "bridge owner did not complete within original 20/10/3")
        child_file = selection.capture_file(output / "native-result.json", 2 << 20)
        observed = json.loads(child_file.raw)
        report.update(child=observed, native_report_sha256=observer.digest(child_file.raw))
        observer.require(observed["status"] == "HIA_BRIDGED_CONSUMER_UNEXECUTED"
                and observed["request_sha256"] == observer.digest(raw_request)
                and observed["source_map_sha256"] == observer.digest(pins)
                and observed["consumer_report_sha256"] == consumer_sha
                and observed["target_image_sha256"] == observer.digest(image)
                and observed["packet_sha256"] == observer.digest(packet)
                and observed["bridge_source_sha256"] == observer.digest(source.raw)
                and observed["completed_native_calls"] == len(observed["observations"]) == 2
                and observed["error"] is None and observed["retained_inputs_unchanged"] is True
                and observed["target_image_loaded"] is False and observed["target_image_executed"] is False,
                "bridge actual source/target/request binding differs")
        producer = selection.capture_file(output / "bridge-compiler.image.bin", LIMIT)
        packed = selection.capture_file(output / "consumer.classic.bin", LIMIT)
        call_map = behavior.call_selection(selection, {
            "bridge-source-build": observer.digest(compiler.raw), "bridge-pack": observer.digest(producer.raw)})
        report["owned_mutable_files_reconciled"] = observer.reconcile_mutable_files(output, observed, call_map)
        for index, (row, expected_role, input_raw, product) in enumerate(zip(observed["observations"],
                ("bridge-source-build", "bridge-pack"), (source.raw, packet), (producer.raw, packed.raw), strict=True)):
            retained_output = selection.capture_file(output / row["output_storage"], LIMIT + 32)
            observer.require(row["sequence"] == index and row["role"] == expected_role
                    and row["source_sha256"] == observer.digest(input_raw) and row["source_bytes"] == len(input_raw)
                    and row["core_u32"] == len(product) and retained_output.raw[16:16 + len(product)] == product
                    and retained_output.raw[16 + len(product):-16] == b"\xa5" * (LIMIT - len(product)),
                    "native bridge product does not match its original guarded output")
            retained_output.recheck()
        prefix, hole = bridge.template()
        expected_prefix = bytearray(prefix)
        struct.pack_into("<I", expected_prefix, hole, bridge.PREFIX_BYTES + abi["callable_offset"] - hole - 4)
        observer.require(packed.raw == bytes(expected_prefix) + image,
                         "published bridge target or full-width ABI prefix differs")
        for name, initial in files.items():
            bound = observer.MAX_PIN_BYTES if name == "source-map.json" else LIMIT + 32
            observer.require(selection.capture_file(output / name, bound).raw == initial,
                             "bridge immutable handoff changed")
        for item in (*sources, *original_consumer, compiler, source, source_metadata, producer, packed):
            item.recheck()
        observer.require(chain.snapshot(observer, selection)[0] == pins, "bridge source inventory changed")
        report.update(status="HIA_BRIDGED_CONSUMER_UNEXECUTED", completed_native_calls=2,
            bridge_compiler_image_sha256=observer.digest(producer.raw),
            image_sha256=observer.digest(packed.raw), image_bytes=len(packed.raw),
            image_file="consumer.classic.bin", expected_prefix_sha256=observer.digest(bytes(expected_prefix)),
            all_target_image_bytes_preserved=True, actual_HIA_packer_emitted_prefix_and_copy=True)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(output / "bridge.json", observer.canonical(report))
    return report

def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated Python without bytecode writes required")
    if any(key.startswith("HEPTA_HIA_") for key in os.environ):
        raise ValueError("bridge refuses ambient native selectors")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consumer", type=Path)
    parser.add_argument("--consumer-report-sha256")
    parser.add_argument("--chain", type=Path)
    parser.add_argument("--chain-report-sha256")
    parser.add_argument("--development-compiler", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
    else:
        if any(value is None for value in (args.consumer, args.consumer_report_sha256, args.chain,
                args.chain_report_sha256, args.development_compiler, args.output)):
            parser.error("explicit consumer, chain, both report digests, development compiler and output required")
        report = run(args.consumer, args.consumer_report_sha256, args.chain, args.chain_report_sha256,
                     args.development_compiler, args.output)
        print(json.dumps({key: report[key] for key in ("status", "completed_native_calls", "image_sha256",
                         "image_bytes", "bridge_compiler_image_sha256")}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
