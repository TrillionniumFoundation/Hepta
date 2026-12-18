"""Admission for a separate current-source recursive object owner.

The three other owners remain the exact admitted G3 images. The replacement is
accepted only after a complete current HIA source compilation by that original
chain and reconciliation of its original process, outputs, slots and custody.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-recursive-object-v1"
SCHEMA = "hepta.audit.recursive-owner-selection.v1"
STATUS = "COMPLETE_RECURSIVE_CONSUMER_COMPILED_UNEXECUTED"
REPORT_SCHEMA = "hepta.audit.explicit-recursive-modular-consumer.v1"


def metadata(report_sha, report):
    abi = report["entry"]
    return {"role": "object", "kind": "modular_successor",
        "image_sha256": abi["image_sha256"], "image_bytes": report["child"]["result"]["linked_image_bytes"],
        "entry_offset": abi["callable_offset"], "source_sha256": report["source_sha256"],
        "origin_report_sha256": report_sha, "workspace_sha256": report["workspace_sha256"]}


def admit_owner(folder, expected_sha, chain_folder, chain_sha, pins, observer, transport, selection,
                chain, behavior, consumer, bridge):
    from experiments.hia_compiler_owners_modular.generate_recursive_object import document
    from experiments.hia_compiler_owners_modular.run_slot_bridge import admit_consumer
    image, abi, captures = admit_consumer(folder, expected_sha, chain_folder, chain_sha, pins,
        observer, transport, selection, chain, behavior, consumer, bridge)
    original = selection.capture_file(folder / "report.json", 2 << 20)
    report = json.loads(original.raw)
    source = selection.capture_file(HERE / "object_recursive_ops.hepta", 1 << 20)
    facts = selection.capture_file(HERE / "object_recursive_ops.json", 65536)
    expected_source, _core, expected_facts = document()
    observer.require(source.raw == expected_source and json.loads(facts.raw) == expected_facts
            and report["source_sha256"] == observer.digest(source.raw)
            and expected_facts["profile"] == PROFILE
            and selection.capture_file(folder / "input.hepta", 1 << 20).raw == source.raw,
            "recursive owner must derive from the complete current checked-in HIA source")
    return metadata(expected_sha, report), image, original.raw, (*captures, original, source, facts)


def prepare(base_selected, base_images, owner_folder, owner_sha, chain_folder, chain_sha, pins,
            observer, transport, selection, chain, behavior, consumer, bridge):
    row, image, owner_report, captures = admit_owner(owner_folder, owner_sha, chain_folder, chain_sha, pins,
        observer, transport, selection, chain, behavior, consumer, bridge)
    previous = json.loads(base_selected)
    rows = [row if item["role"] == "object" else item for item in previous["owners"]]
    selected = observer.canonical({"schema": SCHEMA, "profile": PROFILE,
        "baseline_selection_sha256": observer.digest(base_selected), "source_owner_report_sha256": owner_sha,
        "owners": rows, "cold_qualified": False})
    images = {**base_images, "object.selected.bin": image}
    extra = {"baseline/selected-owners.json": base_selected, "recursive-owner-report.json": owner_report}
    extra.update({"baseline/" + name: raw for name, raw in base_images.items()})
    return selected, images, extra, captures


def read_selection(folder, expected_sha, baseline_sha, owner_sha, corpus, observer, selection, chain):
    _base_images, base_captures = chain.selected_images(folder / "baseline", baseline_sha, 3,
                                                      corpus, observer, selection)
    baseline = selection.capture_file(folder / "baseline/selected-owners.json", 65536)
    current = selection.capture_file(folder / "selected-owners.json", 65536)
    owner = selection.capture_file(folder / "recursive-owner-report.json", 2 << 20)
    source = selection.capture_file(HERE / "object_recursive_ops.hepta", 1 << 20)
    facts = selection.capture_file(HERE / "object_recursive_ops.json", 65536)
    value, owner_value, source_facts = json.loads(current.raw), json.loads(owner.raw), json.loads(facts.raw)
    observer.require(observer.digest(current.raw) == expected_sha and observer.digest(owner.raw) == owner_sha
            and observer.digest(baseline.raw) == baseline_sha
            and set(value) == {"schema", "profile", "baseline_selection_sha256", "source_owner_report_sha256",
                              "owners", "cold_qualified"}
            and value["schema"] == SCHEMA and value["profile"] == PROFILE and value["cold_qualified"] is False
            and value["baseline_selection_sha256"] == baseline_sha
            and value["source_owner_report_sha256"] == owner_sha
            and owner_value["status"] == "COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
            and owner_value["selection_sha256"] == baseline_sha
            and owner_value["source_sha256"] == observer.digest(source.raw) == source_facts["source_sha256"]
            and source_facts["profile"] == PROFILE
            and owner_value["budgets_per_owned_process"] == chain.BUDGETS
            and observer.owner_completed(owner_value["owner"])
            and owner_value["target_image_loaded"] is False and owner_value["target_image_executed"] is False,
            "closed current-source recursive owner selection required")
    expected = [metadata(owner_sha, owner_value) if row["role"] == "object" else row
                for row in json.loads(baseline.raw)["owners"]]
    observer.require(value["owners"] == expected and [row["role"] for row in expected] == list(selection.ROLES),
                     "only the independently admitted object owner may change")
    images, retained = [], [baseline, current, owner, source, facts, *base_captures]
    for row in expected:
        image = selection.capture_file(folder / (row["role"] + ".selected.bin"), 8 << 20)
        observer.require(observer.digest(image.raw) == row["image_sha256"] and len(image.raw) == row["image_bytes"],
                         "selected recursive compilation image differs")
        images.append((row, image.raw))
        retained.append(image)
    return images, tuple(retained)


def admit_compiled(folder, expected_sha, chain_folder, chain_sha, pins, observer, transport, selection,
                   chain, behavior, consumer, bridge):
    report_file = selection.capture_file(folder / "report.json", 2 << 20)
    observer.require(observer.digest(report_file.raw) == expected_sha, "recursive consumer report digest differs")
    report = json.loads(report_file.raw)
    observer.require(report["schema"] == REPORT_SCHEMA and report["status"] == STATUS
            and report["chain_report_sha256"] == chain_sha and observer.owner_completed(report["owner"])
            and report["target_image_loaded"] is False and report["target_image_executed"] is False
            and report["classic_six_argument_entry_provided"] is False
            and report["budgets_per_owned_process"] == chain.BUDGETS,
            "completed original bounded recursive consumer required")
    corpus_raw, base_selected, base_images = behavior.admit_chain(chain_folder, chain_sha, pins,
        observer, transport, selection, chain)
    expected_selected, _images, _extra, owner_captures = prepare(base_selected, base_images,
        Path(report["source_owner_folder"]).resolve(strict=True), report["source_owner_report_sha256"],
        chain_folder, chain_sha, pins, observer, transport, selection, chain, behavior, consumer, bridge)
    old_pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    observer.require(observer.digest(old_pins.raw) == report["source_map_sha256"]
            and all(json.loads(pins)["files"].get(name) == value
                    for name, value in json.loads(old_pins.raw)["files"].items()),
            "original recursive consumer compiler source changed")
    owner = selection.capture_file(folder / "owner.json", 1 << 20)
    request = selection.capture_file(folder / "request.json", 65536)
    child = selection.capture_file(folder / "native-result.json", 2 << 20)
    selected = selection.capture_file(folder / "selected-owners.json", 65536)
    source = selection.capture_file(folder / "input.hepta", 1 << 20)
    workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
    facts = selection.capture_file(folder / "partition.json", 2 << 20)
    observed, request_value = json.loads(child.raw), json.loads(request.raw)
    observer.require(observer.digest(owner.raw) == report["owner"]["receipt_sha256"]
            and observer.digest(request.raw) == report["request_sha256"] == observed["request_sha256"]
            and observer.digest(child.raw) == report["native_report_sha256"]
            and selected.raw == expected_selected
            and observer.digest(selected.raw) == report["selection_sha256"] == observed["selection_sha256"]
            and observer.digest(source.raw) == report["source_sha256"] == request_value["source_sha256"]
            and observer.digest(workspace.raw) == report["workspace_sha256"] == observed["workspace_sha256"]
            and observer.digest(facts.raw) == report["partition_sha256"] == request_value["partition_sha256"]
            and observed["source_owner_report_sha256"] == report["source_owner_report_sha256"]
            and observed["baseline_selection_sha256"] == observer.digest(base_selected)
            and observed["status"] == STATUS and observed["error"] is None
            and observed["retained_inputs_unchanged"] is True
            and observed["completed_native_calls"] == report["completed_native_calls"] == 2 * request_value["parts"] + 2,
            "recursive consumer source, request, owner or native products differ")
    actual_workspace, actual_facts = consumer.partition(source.raw, request_value["namespace"], request_value["parts"])
    observer.require(actual_workspace == workspace.raw and actual_facts == facts.raw,
                     "complete recursive source no longer derives its retained partition")
    consumer.bind_partition(workspace.raw, facts.raw, request_value["namespace"], request_value["parts"])
    rows = json.loads(selected.raw)["owners"]
    calls = behavior.call_selection(selection, {row["role"]: row["image_sha256"] for row in rows})
    observer.reconcile_mutable_files(folder, observed, calls)
    for row in observed["observations"]:
        admitted = next(item for item in rows if item["role"] == row["role"])
        observer.require(row["C_status"] == 0 and row["owner_selection_sha256"] == observer.digest(selected.raw)
                and row["entry_offset"] == admitted["entry_offset"]
                and all(row[key] is True for key in ("Core_result_zero_extended_u32", "slots_unchanged",
                                                    "result_slot_guards_unchanged")),
                "recursive consumer actual slot entry differs")
    observer.reconcile_compiled_result(folder, observed, calls, transport, "f0", workspace.raw)
    image = selection.capture_file(folder / "compiled.elf", 1 << 20)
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
            "exact recursive consumer slot target ABI required")
    captures = (*owner_captures, report_file, old_pins, owner, request, child, selected,
                source, workspace, facts, image, linked, descriptor)
    for item in captures:
        item.recheck()
    return image.raw, abi, captures
