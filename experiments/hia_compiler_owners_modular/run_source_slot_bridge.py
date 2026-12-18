#!/usr/bin/env python3
"""Run a complete G3-compiled HIA ABI packer; the admitted target is never executed."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import resource
import struct
import sys
import traceback
import time

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "hepta.audit.source-native-slot-bridge-request.v1"
LIMIT = 1 << 20

def bootstrap(output):
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_owners_modular import run_chain as chain, run_behavior as behavior
    from experiments.hia_compiler_owners_modular import run_consumer as consumer, generate_slot_bridge as bridge
    observer, transport, selection, pipeline = chain.bootstrap(output)
    return observer, transport, selection, pipeline, chain, behavior, consumer, bridge

def admit_consumer(folder, expected_sha, chain_folder, chain_sha, pins, observer, transport, selection,
                   chain, behavior, consumer, bridge):
    from experiments.hia_compiler_owners_modular import boolean_selection, run_slot_bridge as legacy
    initial = selection.capture_file(folder / "report.json", 2 << 20)
    observer.require(observer.digest(initial.raw) == expected_sha, "selected consumer report differs")
    if json.loads(initial.raw).get("schema") == boolean_selection.REPORT_SCHEMA:
        result = boolean_selection.admit_compiled(folder, expected_sha, chain_folder, chain_sha, pins,
            observer, transport, selection, chain, behavior, consumer, bridge)
    else:
        result = legacy.admit_consumer(folder, expected_sha, chain_folder, chain_sha, pins,
            observer, transport, selection, chain, behavior, consumer, bridge)
    initial.recheck()
    return result[0], result[1], (*result[2], initial)

def packer_metadata(report, report_sha):
    return {"role": "slot_packer", "kind": "modular_successor",
        "image_sha256": report["entry"]["image_sha256"],
        "image_bytes": report["child"]["result"]["linked_image_bytes"],
        "entry_offset": report["entry"]["callable_offset"],
        "source_sha256": report["source_sha256"], "origin_report_sha256": report_sha,
        "workspace_sha256": report["workspace_sha256"]}

def cases(packet, bridge):
    size = bridge.PREFIX_BYTES + len(packet) - 32
    rows = [("selected_target", packet, LIMIT, size)]
    def word(name, offset, value, width=8):
        raw = bytearray(packet)
        raw[offset:offset + width] = value.to_bytes(width, "little")
        rows.append((name, bytes(raw), LIMIT, 0xffffffff))
    for name, offset, value, width in (
            ("bad_magic", 0, 0, 8), ("zero_version", 8, 0, 8), ("unknown_version", 8, 2, 8),
            ("image_below_minimum", 16, 255, 8), ("image_above_maximum", 16, bridge.MAX_IMAGE_BYTES + 1, 8),
            ("image_size_short", 16, len(packet) - 33, 8), ("image_size_long", 16, len(packet) - 31, 8),
            ("entry_below_wrapper", 24, 255, 8), ("entry_above_last_wrapper", 24, len(packet) - 44, 8),
            ("bad_ELF_magic", 32, 0, 4), ("wrong_ELF_class", 36, 1, 1),
            ("wrong_ELF_endian", 37, 2, 1), ("wrong_ELF_identity_version", 38, 2, 1),
            ("wrong_ELF_type", 48, 3, 2), ("wrong_ELF_machine", 50, 40, 2),
            ("wrong_ELF_header_version", 52, 0, 4)):
        word(name, offset, value, width)
    rows.extend(("short_packet_" + str(n), packet[:n], LIMIT, 0xffffffff) for n in (0, 31, 287))
    rows.append(("packet_above_maximum", bytes(bridge.MAX_IMAGE_BYTES + 33), LIMIT, 0xffffffff))
    rows.extend(("short_output_" + str(n), packet, n, 0xfffffffe)
                for n in (0, bridge.PREFIX_BYTES - 1, size - 1))
    rows.append(("exact_output_capacity", packet, size, size))
    return rows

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
    require(set(value) == {"schema", "source_root", "source_map_sha256", "packer_image_sha256",
            "packer_report_sha256", "packer_selection_sha256", "chain_report_sha256",
            "bridge_source_sha256", "bridge_metadata_sha256", "consumer_report_sha256",
            "target_image_sha256", "target_image_bytes", "target_entry_offset", "packet_sha256", "budgets"}
            and value["schema"] == SCHEMA and value["source_root"] == str(ROOT)
            and value["budgets"] == chain.BUDGETS, "closed bridge request required")
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    current_pins, sources = chain.snapshot(observer, selection)
    require(pins.raw == current_pins and observer.digest(current_pins) == value["source_map_sha256"],
            "bridge current source inventory differs")
    compiler = selection.capture_file(folder / "packer.selected.bin", LIMIT)
    origin = selection.capture_file(folder / "packer-origin-report.json", 2 << 20)
    chosen = selection.capture_file(folder / "packer-selection.json", 65536)
    original, selected = json.loads(origin.raw), json.loads(chosen.raw)
    require(observer.digest(origin.raw) == value["packer_report_sha256"]
            and observer.digest(chosen.raw) == value["packer_selection_sha256"]
            and original["schema"] == "hepta.audit.explicit-modular-consumer.v1"
            and original["status"] == "COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
            and original["chain_report_sha256"] == value["chain_report_sha256"]
            and original["budgets_per_owned_process"] == chain.BUDGETS
            and original["target_image_loaded"] is False and original["target_image_executed"] is False
            and observer.owner_completed(original["owner"])
            and selected == packer_metadata(original, value["packer_report_sha256"]),
            "current complete G3 packer origin and slot selection required")
    producer_source = selection.capture_file(folder / "slot_bridge.hepta", LIMIT)
    producer_metadata = selection.capture_file(folder / "slot_bridge.json", 65536)
    packet = selection.capture_file(folder / "input.packet", LIMIT + 32)
    require(observer.digest(compiler.raw) == value["packer_image_sha256"] == selected["image_sha256"]
            and len(compiler.raw) == selected["image_bytes"]
            and original["source_sha256"] == observer.digest(producer_source.raw)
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
    observations, outcomes, error, status = [], [], None, "HOLD"
    try:
        from experiments.hia_compiler_owners_modular.owned_slot_packer import AdmittedSlotPacker
        loaded = AdmittedSlotPacker(folder, selected, compiler.raw, observations, observer.digest(chosen.raw))
        prefix, hole = bridge.template()
        expected = bytearray(prefix)
        struct.pack_into("<I", expected, hole, bridge.PREFIX_BYTES + value["target_entry_offset"] - hole - 4)
        packed = None
        for name, raw, capacity, wanted in cases(packet.raw, bridge):
            size, out, work = loaded.invoke(raw, b"\xa5" * capacity, bytes(LIMIT),
                                            output_limit=capacity, workspace_limit=LIMIT)
            require(size == wanted and work == bytes(LIMIT), "source packer status or workspace differs: " + name)
            if wanted < 0xfffffffe:
                require(out[:size] == bytes(expected) + target
                        and out[size:] == b"\xa5" * (capacity - size),
                        "source packer prefix, complete target or tail differs: " + name)
                if packed is None:
                    packed = out[:size]
            else:
                require(out == b"\xa5" * capacity, "refused packer partially wrote output: " + name)
            outcomes.append({"name": name, "result": size, "output_capacity": capacity})
        require(packed == bytes(expected) + target, "HIA bridge changed its selected target or ABI prefix")
        observer.save(folder / "consumer.classic.bin", packed)
        status = "HIA_BRIDGED_CONSUMER_UNEXECUTED"
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for item in (*sources, request, pins, compiler, origin, chosen, producer_source, producer_metadata, packet):
            item.recheck()
        require(chain.snapshot(observer, selection)[0] == current_pins, "bridge sources changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": "hepta.audit.generic-slot-bridge-child.v1", "status": status,
            "request_sha256": expected_sha, "source_map_sha256": value["source_map_sha256"],
            "packet_sha256": value["packet_sha256"], "target_image_sha256": value["target_image_sha256"],
            "consumer_report_sha256": value["consumer_report_sha256"],
            "bridge_source_sha256": value["bridge_source_sha256"],
            "packer_report_sha256": value["packer_report_sha256"],
            "packer_selection_sha256": value["packer_selection_sha256"],
            "chain_report_sha256": value["chain_report_sha256"],
            "observations": observations, "outcomes": outcomes,
            "completed_native_calls": len(observations), "error": error,
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False}))
        print(json.dumps({"status": status, "completed_native_calls": len(observations)}), flush=True)

def run(consumer_folder, consumer_sha, chain_folder, chain_sha, packer_folder, packer_sha, output):
    started, started_cpu = time.monotonic_ns(), time.process_time_ns()
    children_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("bridge output must be outside repository")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer, transport, selection, _pipeline, chain, behavior, consumer, bridge = bootstrap(output)
    pins, sources = chain.snapshot(observer, selection)
    image, abi, original_consumer = admit_consumer(consumer_folder.resolve(strict=True), consumer_sha,
        chain_folder.resolve(strict=True), chain_sha, pins, observer, transport, selection,
        chain, behavior, consumer, bridge)
    from experiments.hia_compiler_owners_modular import run_slot_bridge as legacy
    packer_image, packer_abi, original_packer = legacy.admit_consumer(packer_folder.resolve(strict=True),
        packer_sha, chain_folder.resolve(strict=True), chain_sha, pins, observer, transport, selection,
        chain, behavior, consumer, bridge)
    compiler = selection.capture_file(packer_folder / "compiled.elf", LIMIT)
    origin = selection.capture_file(packer_folder / "report.json", 2 << 20)
    packer_source = selection.capture_file(packer_folder / "input.hepta", LIMIT)
    original = json.loads(origin.raw)
    observer.require(original["schema"] == "hepta.audit.explicit-modular-consumer.v1"
            and observer.digest(origin.raw) == packer_sha and compiler.raw == packer_image,
            "complete original-G3 packer product required")
    selected = observer.canonical(packer_metadata(original, packer_sha))
    generated, metadata = bridge.document()
    source = selection.capture_file(bridge.HERE / "slot_bridge.hepta", LIMIT)
    source_metadata = selection.capture_file(bridge.HERE / "slot_bridge.json", 65536)
    observer.require(source.raw == generated == packer_source.raw
            and original["source_sha256"] == observer.digest(source.raw)
            and json.loads(source_metadata.raw) == metadata,
                     "HIA bridge source differs from independent regeneration")
    packet = struct.pack("<4Q", bridge.MAGIC, 1, len(image), abi["callable_offset"]) + image
    suite = cases(packet, bridge)
    request = {"schema": SCHEMA, "source_root": str(ROOT), "source_map_sha256": observer.digest(pins),
        "packer_image_sha256": observer.digest(compiler.raw), "packer_report_sha256": packer_sha,
        "packer_selection_sha256": observer.digest(selected), "chain_report_sha256": chain_sha,
        "bridge_source_sha256": observer.digest(source.raw),
        "bridge_metadata_sha256": observer.digest(source_metadata.raw), "consumer_report_sha256": consumer_sha,
        "target_image_sha256": observer.digest(image), "target_image_bytes": len(image),
        "target_entry_offset": abi["callable_offset"], "packet_sha256": observer.digest(packet),
        "budgets": chain.BUDGETS}
    files = {"source-map.json": pins, "packer.selected.bin": compiler.raw,
        "packer-origin-report.json": origin.raw, "packer-selection.json": selected,
        "slot_bridge.hepta": source.raw, "slot_bridge.json": source_metadata.raw, "input.packet": packet}
    for name, raw in files.items():
        observer.save(output / name, raw)
    raw_request = observer.canonical(request)
    observer.save(output / "request.json", raw_request)
    report = {"schema": "hepta.audit.source-native-generic-HIA-slot-bridge.v1", "status": "HOLD",
        "compiler_scope": "CURRENT_SOURCE_G3_COMPILED_HIA_PACKER",
        "packer_folder": str(packer_folder.resolve()), "packer_report_sha256": packer_sha,
        "packer_source_compile_native_calls": original["completed_native_calls"],
        "packer_selection_sha256": observer.digest(selected), "packer_entry_offset": packer_abi["callable_offset"],
        "historical_classic_compiler_selected_for_packer": False, "source_map_sha256": observer.digest(pins),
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
                and observed["completed_native_calls"] == len(observed["observations"]) == len(suite)
                and observed["outcomes"] == [{"name": name, "result": result, "output_capacity": capacity}
                    for name, _raw, capacity, result in suite]
                and observed["packer_report_sha256"] == packer_sha
                and observed["packer_selection_sha256"] == observer.digest(selected)
                and observed["chain_report_sha256"] == chain_sha
                and observed["error"] is None and observed["retained_inputs_unchanged"] is True
                and observed["target_image_loaded"] is False and observed["target_image_executed"] is False,
                "bridge actual source/target/request binding differs")
        producer = selection.capture_file(output / "packer.selected.bin", LIMIT)
        packed = selection.capture_file(output / "consumer.classic.bin", LIMIT)
        call_map = behavior.call_selection(selection, {
            "slot_packer": observer.digest(producer.raw)})
        report["owned_mutable_files_reconciled"] = observer.reconcile_mutable_files(output, observed, call_map)
        for index, (row, case) in enumerate(zip(observed["observations"], suite, strict=True)):
            name, input_raw, capacity, result = case
            expected_output = (packed.raw + b"\xa5" * (capacity - result) if result < 0xfffffffe
                               else b"\xa5" * capacity)
            retained_output = selection.capture_file(output / row["output_storage"], LIMIT + 32)
            retained_workspace = selection.capture_file(output / row["workspace_storage"], LIMIT + 32)
            retained_input = selection.capture_file(output / ("call-" + str(index).zfill(3) + ".input.bin"), LIMIT)
            observer.require(row["sequence"] == index and row["role"] == "slot_packer"
                    and row["owner_selection_sha256"] == observer.digest(selected)
                    and row["entry_offset"] == packer_abi["callable_offset"] and row["C_status"] == 0
                    and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                        "slots_unchanged", "result_slot_guards_unchanged", "actual_backings_disjoint"))
                    and row["source_sha256"] == observer.digest(input_raw) and row["source_bytes"] == len(input_raw)
                    and retained_input.raw == input_raw
                    and row["output_bytes"] == capacity and row["workspace_bytes"] == LIMIT
                    and row["output_initial_sha256"] == observer.digest(b"\xa5" * capacity)
                    and row["workspace_initial_sha256"] == observer.digest(bytes(LIMIT))
                    and retained_workspace.raw[16:-16] == bytes(LIMIT)
                    and row["core_u32"] == result and retained_output.raw[16:-16] == expected_output,
                    "native bridge control does not match its original guarded output: " + name)
            retained_output.recheck()
            retained_workspace.recheck()
            retained_input.recheck()
        prefix, hole = bridge.template()
        expected_prefix = bytearray(prefix)
        struct.pack_into("<I", expected_prefix, hole, bridge.PREFIX_BYTES + abi["callable_offset"] - hole - 4)
        observer.require(packed.raw == bytes(expected_prefix) + image,
                         "published bridge target or full-width ABI prefix differs")
        for name, initial in files.items():
            bound = observer.MAX_PIN_BYTES if name == "source-map.json" else 2 << 20
            observer.require(selection.capture_file(output / name, bound).raw == initial,
                             "bridge immutable handoff changed")
        for item in (*sources, *original_consumer, *original_packer, compiler, origin, packer_source, source, source_metadata, producer, packed):
            item.recheck()
        observer.require(chain.snapshot(observer, selection)[0] == pins, "bridge source inventory changed")
        report.update(status="HIA_BRIDGED_CONSUMER_UNEXECUTED", completed_native_calls=len(suite),
            accepted_native_calls=2, rejected_native_calls=len(suite) - 2,
            original_packer_custody_rechecked=True,
            bridge_compiler_image_sha256=observer.digest(producer.raw),
            image_sha256=observer.digest(packed.raw), image_bytes=len(packed.raw),
            image_file="consumer.classic.bin", expected_prefix_sha256=observer.digest(bytes(expected_prefix)),
            all_target_image_bytes_preserved=True, actual_HIA_packer_emitted_prefix_and_copy=True)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        children_end = resource.getrusage(resource.RUSAGE_CHILDREN)
        report["whole_request_observation"] = {
            "scope": "parent complete source/producer/target admission included; separate from original native owner",
            "wall_ns": time.monotonic_ns() - started, "parent_CPU_ns": time.process_time_ns() - started_cpu,
            "waited_children_user_seconds": children_end.ru_utime - children_start.ru_utime,
            "waited_children_system_seconds": children_end.ru_stime - children_start.ru_stime}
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
    parser.add_argument("--packer", type=Path)
    parser.add_argument("--packer-report-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
    else:
        if any(value is None for value in (args.consumer, args.consumer_report_sha256, args.chain,
                args.chain_report_sha256, args.packer, args.packer_report_sha256, args.output)):
            parser.error("explicit consumer, chain, both report digests, complete G3 packer/report digest and output required")
        report = run(args.consumer, args.consumer_report_sha256, args.chain, args.chain_report_sha256,
                     args.packer, args.packer_report_sha256, args.output)
        print(json.dumps({key: report[key] for key in ("status", "completed_native_calls", "image_sha256",
                         "image_bytes", "bridge_compiler_image_sha256")}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
