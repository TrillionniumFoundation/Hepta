"""Custody for a current-G3 HIA packer and a complete word64 target.

The target is independently re-admitted through word64_admission; the packer
retains the original current-G3 profile. No caller-provided image is selected.
The original 25 controls and physical mutable-file checks precede admission.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
SOURCE_FILES = ("README.md", "word64_slot_bridge_admission.py",
                "run_word64_source_slot_bridge.py", "test_word64_slot_bridge_bindings.py")
REQUEST_SCHEMA = "hepta.audit.current-G3-word64-source-bridge-request.v1"
CHILD_SCHEMA = "hepta.audit.current-G3-word64-source-bridge-child.v1"
REPORT_SCHEMA = "hepta.audit.current-G3-word64-source-bridge.v1"
STATUS = "CURRENT_G3_WORD64_HIA_BRIDGED_CONSUMER_UNEXECUTED"
EXTRA_BINDINGS = ("word64_driver_source_map_sha256", "bridge_driver_source_map_sha256",
    "object_report_sha256", "object_source_metadata_sha256", "consumer_source_sha256",
    "consumer_workspace_sha256", "consumer_partition_sha256", "consumer_selection_sha256",
    "current_g3_selection_sha256")


def word64():
    path = HERE.parent / "hia_word64_consumers/run_word64_consumer.py"
    name = "_hia_word64_slot_bridge_consumer_driver"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    driver = sys.modules[name]
    if Path(driver.__file__).resolve() != path:
        raise ValueError("word64 bridge consumer import origin differs")
    return driver.admission_module()


def current():
    return word64().current()


def binding_fields():
    return (*current().BRIDGE_BINDING_FIELDS, *EXTRA_BINDINGS)


def snapshot(selection, observer):
    a = current()
    tree = a.EvidenceTree(HERE, selection)
    a.require(set(tree.files) == set(SOURCE_FILES), "closed word64 source-bridge inventory required")
    captures = tuple(selection.capture_file(HERE / name, a.LIMIT) for name in SOURCE_FILES)
    raw = observer.canonical({"schema": "hepta.audit.current-G3-word64-source-bridge-map.v1",
        "root": str(HERE), "files": {item.path.name: {
            "bytes": len(item.raw), "sha256": a.digest(item.raw)} for item in captures}})
    return raw, (*captures, tree)


def validate_request(value, root):
    w, a = word64(), current()
    keys = {"schema", "source_root", "driver_root", "current_driver_root", "word64_driver_root",
            "budgets", "target_image_bytes", "target_entry_offset", *binding_fields()}
    a.require(type(value) is dict and set(value) == keys and value["schema"] == REQUEST_SCHEMA
        and value["source_root"] == str(root) and value["driver_root"] == str(HERE)
        and value["current_driver_root"] == str(a.HERE) and value["word64_driver_root"] == str(w.HERE)
        and value["budgets"] == a.BUDGETS and all(a.check_digest(value[key]) for key in binding_fields())
        and type(value["target_image_bytes"]) is int and 256 <= value["target_image_bytes"] <= a.LIMIT - 384
        and type(value["target_entry_offset"]) is int
        and 256 <= value["target_entry_offset"] <= value["target_image_bytes"] - 13,
        "closed current-G3/word64 source-bridge request and original slot extent required")


def validate_target_origin(value, raw, target, observer):
    """Check the frozen parent handoff; full product admission stays in parent."""
    w, a = word64(), current()
    origin = a.document(raw)
    matches = {key: value[key] for key in (
        "source_map_sha256", "driver_source_map_sha256", "word64_driver_source_map_sha256",
        "baseline_chain_report_sha256", "generations_report_sha256", "object_report_sha256",
        "object_source_metadata_sha256", "current_g3_selection_sha256")}
    matches.update({key: value["consumer_" + key] for key in
                    ("source_sha256", "workspace_sha256", "partition_sha256", "selection_sha256")})
    a.require(a.digest(raw) == value["consumer_report_sha256"] and type(origin) is dict
        and origin["schema"] == w.report_schema(origin) and origin["status"] == w.STATUS
        and origin["source_root"] == value["source_root"] and origin["driver_root"] == str(w.HERE)
        and all(origin[key] == expected for key, expected in matches.items())
        and origin["budgets_per_owned_process"] == a.BUDGETS
        and origin["all_160_predecessor_calls_admitted"] is True
        and origin["complete_object_origin_products_admitted"] is True
        and origin["target_image_loaded"] is False and origin["target_image_executed"] is False
        and origin["classic_six_argument_entry_provided"] is False
        and origin["whole_product_native_complete"] is False
        and origin["ordinary_compiler_profile_changed"] is False
        and origin["linked_image_sha256"] == value["target_image_sha256"] == a.digest(target)
        and origin["entry"] == origin["child"]["result"]["entry"]
        and origin["entry"]["image_sha256"] == a.digest(target)
        and origin["entry"]["callable_offset"] == value["target_entry_offset"]
        and origin["entry"]["parameters"] == ["readbuf", "mutbuf", "mutbuf"]
        and origin["entry"]["returns"] == ["u32"]
        and origin["entry"]["effects"] == ["read", "write", "trap"]
        and len(target) == value["target_image_bytes"]
        and observer.owner_completed(origin["owner"]),
        "word64 target handoff differs from the fully admitted original consumer")


def prepare(context, consumer_folder, consumer_sha, packer_folder, packer_sha, *, admission=None):
    """Admit both real products before constructing a bounded child request."""
    w, a = word64(), current()
    a.check_context(context, admission=admission)
    observer, selection = context.observer, a.admission_selection(context, admission)
    consumer_folder, packer_folder = Path(consumer_folder).resolve(strict=True), Path(packer_folder).resolve(strict=True)
    target, abi, target_captures = w.admit_consumer(context, consumer_folder, consumer_sha, admission=admission)
    packer, packer_abi, packer_captures = a.admit_current_origin(context, packer_folder, packer_sha, admission)
    origin = selection.capture_file(packer_folder / "report.json", 2 << 20)
    target_origin = selection.capture_file(consumer_folder / "report.json", 2 << 20)
    packer_input = selection.capture_file(packer_folder / "input.hepta", a.LIMIT)
    original, consumer = a.document(origin.raw), a.document(target_origin.raw)
    a.require(a.digest(origin.raw) == packer_sha and a.digest(target_origin.raw) == consumer_sha,
              "actual packer or word64 target origin changed")
    selected = observer.canonical(a.packer_metadata(original, packer_sha))
    from experiments.hia_compiler_owners_modular import generate_slot_bridge as bridge
    generated, metadata = bridge.document()
    source = selection.capture_file(bridge.HERE / "slot_bridge.hepta", a.LIMIT)
    source_metadata = selection.capture_file(bridge.HERE / "slot_bridge.json", 65536)
    a.require(source.raw == generated == packer_input.raw
        and original["source_sha256"] == a.digest(source.raw)
        and a.document(source_metadata.raw) == metadata and bridge.PREFIX_BYTES == 384,
        "original complete HIA source packer regeneration differs")
    # Check the unchanged maximum before starting the original bounded owner.
    a.packed_bytes(target, abi, bridge)
    packet = struct.pack("<4Q", bridge.MAGIC, 1, len(target), abi["callable_offset"]) + target
    word64_pins, word64_captures = w.snapshot(selection, observer)
    bridge_pins, bridge_captures = snapshot(selection, observer)
    request = {"schema": REQUEST_SCHEMA, "source_root": str(context.root), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "word64_driver_root": str(w.HERE),
        "source_map_sha256": a.digest(context.pins), "driver_source_map_sha256": a.digest(context.driver_pins),
        "word64_driver_source_map_sha256": a.digest(word64_pins),
        "bridge_driver_source_map_sha256": a.digest(bridge_pins),
        "baseline_chain_report_sha256": context.baseline_sha, "generations_report_sha256": context.generations_sha,
        "current_g3_selection_sha256": a.digest(context.selected),
        "packer_image_sha256": a.digest(packer), "packer_report_sha256": packer_sha,
        "packer_selection_sha256": a.digest(selected), "consumer_report_sha256": consumer_sha,
        "object_report_sha256": consumer["object_report_sha256"],
        "object_source_metadata_sha256": consumer["object_source_metadata_sha256"],
        **{"consumer_" + key: consumer[key] for key in
           ("source_sha256", "workspace_sha256", "partition_sha256", "selection_sha256")},
        "bridge_source_sha256": a.digest(source.raw), "bridge_metadata_sha256": a.digest(source_metadata.raw),
        "target_image_sha256": a.digest(target), "target_image_bytes": len(target),
        "target_entry_offset": abi["callable_offset"], "packet_sha256": a.digest(packet), "budgets": a.BUDGETS}
    validate_request(request, context.root)
    validate_target_origin(request, target_origin.raw, target, observer)
    files = {"source-map.json": context.pins, "driver-source-map.json": context.driver_pins,
        "word64-source-map.json": word64_pins, "bridge-source-map.json": bridge_pins,
        "packer.selected.bin": packer, "packer-origin-report.json": origin.raw, "packer-selection.json": selected,
        "consumer-origin-report.json": target_origin.raw,
        "slot_bridge.hepta": source.raw, "slot_bridge.json": source_metadata.raw, "input.packet": packet}
    captures = (*target_captures, *packer_captures, *word64_captures, *bridge_captures,
                origin, target_origin, packer_input, source, source_metadata)
    return {"request": request, "files": files, "captures": captures, "target": target, "abi": abi,
        "packer_abi": packer_abi, "packer_report": original, "packet": packet, "selected": selected,
        "consumer_folder": consumer_folder, "packer_folder": packer_folder, "bridge": bridge}


def validate_child(observed, request, request_raw, suite):
    a = current()
    a.require(type(observed) is dict and observed["schema"] == CHILD_SCHEMA and observed["status"] == STATUS
        and observed["error"] is None and observed["request_sha256"] == a.digest(request_raw)
        and all(observed[key] == request[key] for key in binding_fields())
        and observed["retained_inputs_unchanged"] is True
        and observed["target_image_loaded"] is False and observed["target_image_executed"] is False
        and type(observed["completed_native_calls"]) is int
        and observed["completed_native_calls"] == len(observed["observations"]) == len(suite) == 25
        and observed["outcomes"] == [{"name": name, "result": result, "output_capacity": capacity}
            for name, _raw, capacity, result in suite],
        "complete word64 source-packer lineage and all 25 original outcomes required")


def reconcile_packer(folder, observed, request, request_raw, packed, selected, packer_abi,
                     suite, observer, selection, behavior):
    a = current()
    validate_child(observed, request, request_raw, suite)
    metadata = a.document(selected)
    calls = behavior.call_selection(selection, {"slot_packer": metadata["image_sha256"]})
    count = observer.reconcile_mutable_files(folder, observed, calls)
    captures = []
    for index, (row, case) in enumerate(zip(observed["observations"], suite, strict=True)):
        name, raw, capacity, wanted = case
        output = selection.capture_file(folder / row["output_storage"], a.LIMIT + 32)
        workspace = selection.capture_file(folder / row["workspace_storage"], a.LIMIT + 32)
        source = selection.capture_file(folder / ("call-" + str(index).zfill(3) + ".input.bin"), a.LIMIT)
        expected = packed + b"\xa5" * (capacity - wanted) if wanted < 0xfffffffe else b"\xa5" * capacity
        a.require(row["sequence"] == index and row["role"] == "slot_packer"
            and row["owner_selection_sha256"] == a.digest(selected)
            and row["entry_offset"] == packer_abi["callable_offset"] and row["C_status"] == 0
            and row["ABI"] == "three-logical-16-byte-slots-and-result" and row["RAX_meaning"] == "C_wrapper_status"
            and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                "slots_unchanged", "result_slot_guards_unchanged", "actual_backings_disjoint"))
            and row["source_sha256"] == a.digest(raw) and row["source_bytes"] == len(raw)
            and source.raw == raw and row["output_bytes"] == capacity and row["workspace_bytes"] == a.LIMIT
            and row["output_initial_sha256"] == a.digest(b"\xa5" * capacity)
            and row["workspace_initial_sha256"] == a.digest(bytes(a.LIMIT))
            and workspace.raw[16:-16] == bytes(a.LIMIT)
            and row["core_u32"] == wanted and output.raw[16:-16] == expected,
            "source-packer control differs from its actual guarded bytes: " + name)
        captures.extend((output, workspace, source))
    for item in captures:
        item.recheck()
    return count, tuple(captures)


def admit_bridge(context, folder, expected_sha, consumer_folder, consumer_sha, packer_folder, packer_sha, *, admission=None):
    """Independently admit actual classic bytes; this never executes the target."""
    a = current()
    a.check_context(context, admission=admission)
    prepared = prepare(context, consumer_folder, consumer_sha, packer_folder, packer_sha, admission=admission)
    observer, selection = context.observer, context.selection
    folder = Path(folder).resolve(strict=True)
    captures = [*prepared["captures"], a.EvidenceTree(folder, selection)]
    def take(name, bound):
        item = selection.capture_file(folder / name, bound)
        captures.append(item)
        return item
    report_file = take("bridge.json", 2 << 20)
    request_file, child_file = take("request.json", 65536), take("native-result.json", 2 << 20)
    report, request, observed = map(a.document, (report_file.raw, request_file.raw, child_file.raw))
    validate_request(request, context.root)
    a.require(a.check_digest(expected_sha) and a.digest(report_file.raw) == expected_sha
        and report["schema"] == REPORT_SCHEMA and report["status"] == STATUS
        and request == prepared["request"] and report["child"] == observed
        and report["request_sha256"] == a.digest(request_file.raw)
        and report["native_report_sha256"] == a.digest(child_file.raw)
        and all(report[key] == request[key] for key in binding_fields())
        and report["source_root"] == str(context.root) and report["driver_root"] == str(HERE)
        and report["budgets_per_owned_process"] == a.BUDGETS
        and report["target_image_loaded"] is False and report["target_image_executed"] is False
        and report["all_160_predecessor_calls_admitted"] is True
        and report["complete_object_origin_products_admitted"] is True
        and report["ordinary_compiler_profile_changed"] is False
        and report["historical_classic_compiler_selected_for_packer"] is False
        and report["whole_product_native_complete"] is False and report["full_cold_qualification_passed"] is False,
        "word64 source bridge differs from its actual original request, product or lineage")
    tail = [str(HERE / "run_word64_source_slot_bridge.py"), "--compiler-root", str(context.root),
        "--child", str(folder / "request.json"), "--request-sha256", a.digest(request_file.raw)]
    captures.extend(a.bind_owner(folder, report["owner"], observer, selection, command_tail=tail))
    for name, raw in prepared["files"].items():
        a.require(take(name, observer.MAX_PIN_BYTES if name.endswith("source-map.json") else 8 << 20).raw == raw,
                  "word64 bridge original parent handoff differs: " + name)
    packed = take("consumer.classic.bin", a.LIMIT)
    a.require(packed.raw == a.packed_bytes(prepared["target"], prepared["abi"], prepared["bridge"])
        and report["image_sha256"] == a.digest(packed.raw) and report["image_bytes"] == len(packed.raw)
        and report["classic_entry_offset"] == 0 and report["completed_native_calls"] == 25
        and report["classic_parameters"] == ["pointer", "u64", "pointer", "u64", "pointer", "u64"]
        and report["Core_parameters"] == prepared["abi"]["parameters"]
        and report["Core_returns"] == prepared["abi"]["returns"]
        and report["internal_slot_image_sha256"] == a.digest(prepared["target"])
        and report["internal_entry_offset"] == prepared["abi"]["callable_offset"]
        and report["packer_entry_offset"] == prepared["packer_abi"]["callable_offset"]
        and report["prefix_bytes"] == prepared["bridge"].PREFIX_BYTES
        and report["all_target_image_bytes_preserved"] is True
        and report["actual_HIA_packer_emitted_prefix_and_copy"] is True,
        "classic bytes differ from the complete actual HIA packer output")
    from experiments.hia_compiler_owners_modular.run_source_slot_bridge import cases
    count, mutable = reconcile_packer(folder, observed, request, request_file.raw, packed.raw,
        prepared["selected"], prepared["packer_abi"], cases(prepared["packet"], prepared["bridge"]),
        observer, selection, context.behavior)
    a.require(report["owned_mutable_files_reconciled"] == count, "bridge original mutable count differs")
    captures.extend(mutable)
    for item in captures:
        a.recheck_capture(context, item, admission)
    a.check_context(context, admission=admission)
    metadata = {"classic_entry_offset": 0,
        "classic_parameters": ["pointer", "u64", "pointer", "u64", "pointer", "u64"],
        "original_f0_ABI": prepared["abi"], "source_sha256": request["consumer_source_sha256"],
        "workspace_sha256": request["consumer_workspace_sha256"],
        "partition_sha256": request["consumer_partition_sha256"],
        **{key: request[key] for key in binding_fields() if key not in ("consumer_source_sha256",
            "consumer_workspace_sha256", "consumer_partition_sha256")},
        "bridge_report_sha256": expected_sha, "image_sha256": a.digest(packed.raw),
        "all_160_predecessor_calls_admitted": True, "target_executed_by_admission": False}
    return packed.raw, metadata, (context, *captures)
