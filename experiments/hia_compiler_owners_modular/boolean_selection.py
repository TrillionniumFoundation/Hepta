"""Strict current-source admission for separate bool frontend and object owners.

The graph and linker retain exact admitted G3 identities. Each replacement must
itself be compiled in full by the original G3 chain and reconciled against its
actual guarded outputs before any consumer can select it.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-recursive-bool-owners-v1"
SCHEMA = "hepta.audit.recursive-bool-owner-selection.v1"
BUILD_SCHEMA = "hepta.audit.current-recursive-bool-owner-build.v1"
BUILD_STATUS = "CURRENT_RECURSIVE_BOOL_OWNER_BUILD_PASS"
REPORT_SCHEMA = "hepta.audit.explicit-recursive-bool-modular-consumer.v1"
STATUS = "COMPLETE_RECURSIVE_BOOL_CONSUMER_COMPILED_UNEXECUTED"
# Fast child admission validates the same metadata bytes reproduced by the parent.
FRONTEND_METADATA_SHA256 = "526808f0738f4d39632f17cdb4bc5cee0c67d06de7484545d3b55110eef43bf2"
REPLACEMENTS = {
    "frontend": ("frontend_bool_word64_ops", "hia.explicit-recursive-bool-word64-frontend-v1"),
    "object": ("object_recursive_bool_ops", "hia.explicit-recursive-bool-object-v1"),
}


def current_sources(observer, selection, *, regenerate):
    captures, result = [], {}
    for role, (stem, profile) in REPLACEMENTS.items():
        source = selection.capture_file(HERE / (stem + ".hepta"), 1 << 20)
        facts = selection.capture_file(HERE / (stem + ".json"), 65536)
        value = json.loads(facts.raw)
        observer.require(value["profile"] == profile
                and value["source_sha256"] == observer.digest(source.raw)
                and value["source_bytes"] == len(source.raw)
                and value["original_V5_sources_changed"] is False
                and value["default_profile_changed"] is False,
                "current explicit bool source identity differs")
        if role == "frontend":
            observer.require(observer.digest(facts.raw) == FRONTEND_METADATA_SHA256
                    and value["schema"] == "hepta.audit.explicit-bool-word64-frontend-source.v1"
                    and value["changed_functions"] == {"mp_metadata": "f1"}
                    and value["v8_import_effect_mask"] == 14
                    and value["wire_packet_version_changed"] is False
                    and value["original_capacities_changed"] is False,
                    "current precise frontend metadata differs")
        if regenerate:
            if role == "frontend":
                from .generate_word64_frontend import document
            else:
                from .generate_boolean_object import document
            raw, _core, metadata = document()
            observer.require(source.raw == raw and value == metadata,
                             "complete bool owner does not independently reproduce")
        result[role] = (source, facts, value)
        captures.extend((source, facts))
    if regenerate:
        from .generate_bool_workspace import documents
        for name, raw in documents().items():
            captured = selection.capture_file(HERE / name, 1 << 20)
            observer.require(captured.raw == raw, "derived bool observer differs from fixed source")
            captures.append(captured)
    return result, tuple(captures)


def metadata(role, report_sha, report):
    abi = report["entry"]
    return {"role": role, "kind": "modular_successor",
        "image_sha256": abi["image_sha256"], "image_bytes": report["child"]["result"]["linked_image_bytes"],
        "entry_offset": abi["callable_offset"], "source_sha256": report["source_sha256"],
        "origin_report_sha256": report_sha, "workspace_sha256": report["workspace_sha256"]}


def component(role, source, facts, source_metadata, report_raw):
    from hashlib import sha256
    return {"role": role, "source_sha256": sha256(source.raw).hexdigest(),
        "source_metadata_sha256": sha256(facts.raw).hexdigest(), "source_profile": source_metadata["profile"],
        "report_sha256": sha256(report_raw).hexdigest(), "completed_native_calls": 10}


def check_build(value, baseline_sha, chain_sha, observer, chain):
    observer.require(set(value) == {"schema", "status", "profile", "source_map_sha256",
            "chain_report_sha256", "baseline_selection_sha256", "components", "completed_native_calls",
            "budgets_per_owned_process", "target_images_executed", "full_cold_qualification_passed",
            "ordinary_compiler_profile_changed"}
            and value["schema"] == BUILD_SCHEMA and value["status"] == BUILD_STATUS
            and value["profile"] == PROFILE and value["baseline_selection_sha256"] == baseline_sha
            and value["chain_report_sha256"] == chain_sha
            and value["budgets_per_owned_process"] == chain.BUDGETS
            and value["completed_native_calls"] == 20 and value["target_images_executed"] is False
            and value["full_cold_qualification_passed"] is False
            and value["ordinary_compiler_profile_changed"] is False
            and [row["role"] for row in value["components"]] == list(REPLACEMENTS),
            "closed original-budget bool source-owner build required")


def prepare(base_selected, base_images, owner_folder, owner_sha, chain_folder, chain_sha, pins,
            observer, transport, selection, chain, behavior, consumer, bridge):
    from .run_slot_bridge import admit_consumer
    from . import run_consumer as original_consumer
    build = selection.capture_file(owner_folder / "owners.json", 1 << 20)
    observer.require(observer.digest(build.raw) == owner_sha, "bool source-owner build digest differs")
    value = json.loads(build.raw)
    baseline_sha = observer.digest(base_selected)
    check_build(value, baseline_sha, chain_sha, observer, chain)
    build_pins = selection.capture_file(owner_folder / "source-map.json", observer.MAX_PIN_BYTES)
    observer.require(observer.digest(build_pins.raw) == value["source_map_sha256"]
            and all(json.loads(pins)["files"].get(name) == item
                    for name, item in json.loads(build_pins.raw)["files"].items()),
            "bool source-owner build source closure differs")
    sources, retained = current_sources(observer, selection, regenerate=True)
    rows, images, extra, captures = {}, dict(base_images), {}, [build, build_pins, *retained]
    expected_components = []
    for role in REPLACEMENTS:
        supplied = next(row for row in value["components"] if row["role"] == role)
        folder = owner_folder / role
        image, _abi, actual = admit_consumer(folder, supplied["report_sha256"], chain_folder, chain_sha, pins,
            observer, transport, selection, chain, behavior, original_consumer, bridge)
        report_file = selection.capture_file(folder / "report.json", 2 << 20)
        report = json.loads(report_file.raw)
        source, facts, source_metadata = sources[role]
        observer.require(report["source_sha256"] == observer.digest(source.raw)
                and report["source_map_sha256"] == value["source_map_sha256"]
                and report["completed_native_calls"] == 10
                and selection.capture_file(folder / "input.hepta", 1 << 20).raw == source.raw,
                "bool owner must derive from its complete current checked-in source")
        expected_components.append(component(role, source, facts, source_metadata, report_file.raw))
        rows[role] = metadata(role, supplied["report_sha256"], report)
        images[role + ".selected.bin"] = image
        extra[role + "-origin-report.json"] = report_file.raw
        captures.extend((*actual, report_file))
    observer.require(value["components"] == expected_components, "bool component source/build inventory differs")
    selected = observer.canonical({"schema": SCHEMA, "profile": PROFILE,
        "baseline_selection_sha256": baseline_sha, "source_owner_report_sha256": owner_sha,
        "owners": [rows.get(row["role"], row) for row in json.loads(base_selected)["owners"]],
        "cold_qualified": False})
    extra.update({"baseline/selected-owners.json": base_selected, "boolean-owners-report.json": build.raw,
                  "boolean-owners-source-map.json": build_pins.raw})
    extra.update({"baseline/" + name: raw for name, raw in base_images.items()})
    return selected, images, extra, tuple(captures)


def read_selection(folder, expected_sha, baseline_sha, owner_sha, chain_sha, corpus, observer, selection, chain):
    _images, base_captures = chain.selected_images(folder / "baseline", baseline_sha, 3,
                                                  corpus, observer, selection)
    baseline = selection.capture_file(folder / "baseline/selected-owners.json", 65536)
    current = selection.capture_file(folder / "selected-owners.json", 65536)
    build = selection.capture_file(folder / "boolean-owners-report.json", 1 << 20)
    value, build_value = json.loads(current.raw), json.loads(build.raw)
    build_pins = selection.capture_file(folder / "boolean-owners-source-map.json", observer.MAX_PIN_BYTES)
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    observer.require(observer.digest(current.raw) == expected_sha and observer.digest(build.raw) == owner_sha
            and observer.digest(baseline.raw) == baseline_sha
            and set(value) == {"schema", "profile", "baseline_selection_sha256", "source_owner_report_sha256",
                              "owners", "cold_qualified"}
            and value["schema"] == SCHEMA and value["profile"] == PROFILE and value["cold_qualified"] is False
            and value["baseline_selection_sha256"] == baseline_sha
            and value["source_owner_report_sha256"] == owner_sha,
            "closed current-source bool owner selection required")
    check_build(build_value, baseline_sha, chain_sha, observer, chain)
    observer.require(observer.digest(build_pins.raw) == build_value["source_map_sha256"]
            and all(json.loads(pins.raw)["files"].get(name) == item
                    for name, item in json.loads(build_pins.raw)["files"].items()),
            "copied bool source-owner closure differs")
    sources, source_captures = current_sources(observer, selection, regenerate=False)
    rows, components, retained = {}, [], [baseline, current, build, build_pins, pins, *base_captures, *source_captures]
    for role in REPLACEMENTS:
        origin = selection.capture_file(folder / (role + "-origin-report.json"), 2 << 20)
        report = json.loads(origin.raw)
        source, facts, source_metadata = sources[role]
        observer.require(report["status"] == "COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
                and report["chain_report_sha256"] == build_value["chain_report_sha256"]
                and report["selection_sha256"] == baseline_sha
                and report["source_map_sha256"] == build_value["source_map_sha256"]
                and report["source_sha256"] == observer.digest(source.raw)
                and report["budgets_per_owned_process"] == chain.BUDGETS
                and report["completed_native_calls"] == 10 and observer.owner_completed(report["owner"])
                and report["target_image_loaded"] is False and report["target_image_executed"] is False,
                "copied bool source owner lacks its original bounded native compilation")
        components.append(component(role, source, facts, source_metadata, origin.raw))
        rows[role] = metadata(role, observer.digest(origin.raw), report)
        retained.append(origin)
    expected = [rows.get(row["role"], row) for row in json.loads(baseline.raw)["owners"]]
    observer.require(build_value["components"] == components and value["owners"] == expected
            and [row["role"] for row in expected] == list(selection.ROLES),
            "only the independently admitted frontend and object owners may change")
    images = []
    for row in expected:
        image = selection.capture_file(folder / (row["role"] + ".selected.bin"), 8 << 20)
        observer.require(observer.digest(image.raw) == row["image_sha256"] and len(image.raw) == row["image_bytes"],
                         "selected bool owner native image differs")
        images.append((row, image.raw))
        retained.append(image)
    return images, tuple(retained)


def admit_compiled(folder, expected_sha, chain_folder, chain_sha, pins, observer, transport, selection,
                   chain, behavior, consumer, bridge):
    from . import run_bool_consumer as consumer
    from .bool_products import reconcile_compiled_result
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
            and observed["chain_report_sha256"] == request_value["chain_report_sha256"] == chain_sha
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
    reconcile_compiled_result(folder, observed, calls, transport, "f0", workspace.raw)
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
