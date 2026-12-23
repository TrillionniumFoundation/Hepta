"""Closed optional word64 frontend selection; original G3 bool stays unchanged."""
from __future__ import annotations
from pathlib import Path

PROFILE = "hia.explicit-current-G3-word64-import-effects-consumer.v1"
SELECTION_SCHEMA = "hepta.audit.current-G3-word64-import-effects-selection.v1"
REQUEST_SCHEMA = "hepta.audit.current-G3-word64-import-effects-request.v1"
CHILD_SCHEMA = "hepta.audit.current-G3-word64-import-effects-child.v1"
REPORT_SCHEMA = "hepta.audit.current-G3-word64-import-effects-consumer.v1"
SOURCE_NAME = "word64_sources/frontend_import_effects.hepta"
METADATA_NAME = "word64_sources/frontend_import_effects.json"
BINDINGS = ("frontend_report_sha256", "frontend_source_metadata_sha256")


def word64():
    from . import word64_admission
    return word64_admission


def enabled(value):
    return type(value) is dict and value.get("schema") in (
        REQUEST_SCHEMA, CHILD_SCHEMA, REPORT_SCHEMA, SELECTION_SCHEMA)


def current_source(selection):
    w = word64()
    a = w.current()
    source = selection.capture_file(w.HERE / SOURCE_NAME, a.LIMIT)
    facts = selection.capture_file(w.HERE / METADATA_NAME, 65536)
    original = selection.capture_file(w.HERE.parent /
        "hia_compiler_owners_modular/frontend_bool_ops.hepta", a.LIMIT)
    value = a.document(facts.raw)
    a.require(value["schema"] == "hepta.audit.word64-import-effects-frontend-source.v1"
        and value["profile"] == "hia.explicit-word64-import-effects-frontend.v1"
        and value["source_sha256"] == a.digest(source.raw) and value["source_bytes"] == len(source.raw)
        and value["original_bool_source_sha256"] == a.digest(original.raw)
        and type(value["accepted_import_effect_masks"]) is list
        and all(type(mask) is int for mask in value["accepted_import_effect_masks"])
        and value["accepted_import_effect_masks"] == [0, 2, 4, 6, 8, 10, 12, 14]
        and value["unknown_and_duplicate_effects_refused"] is True
        and value["original_effect_decoder_changed"] is False
        and value["original_signature_parameter_and_return_admission_changed"] is False
        and value["original_JSON_decoder_and_Core_renderer_changed"] is False
        and value["wire_packet_version_changed"] is False
        and value["encoded_import_effects_preserved"] is True
        and value["original_V5_and_bool_sources_changed"] is False
        and value["default_profile_changed"] is False
        and value["object_operation_and_callee_admission_changed"] is False
        and value["public_resource_ABI_changed"] is False,
        "complete word64 import-effect frontend source/metadata differs")
    original.recheck()
    return source, facts


def selection_bytes(base, origin, origin_sha, source_sha, facts_sha, observer):
    w = word64()
    a = w.current()
    value = a.document(base)
    a.require(type(value) is dict and value.get("schema") == w.SELECTION_SCHEMA and value.get("profile") == w.PROFILE
        and type(value.get("owners")) is list and [row["role"] for row in value["owners"]] == ["graph", "frontend", "object", "linker"],
        "original word64 object selection required before explicit frontend replacement")
    abi = origin["entry"]
    row = {"role": "frontend", "kind": "modular_successor",
        "image_sha256": abi["image_sha256"], "image_bytes": origin["child"]["result"]["linked_image_bytes"],
        "entry_offset": abi["callable_offset"], "source_sha256": origin["source_sha256"],
        "origin_report_sha256": origin_sha, "workspace_sha256": origin["workspace_sha256"]}
    return observer.canonical({**value, "schema": SELECTION_SCHEMA, "profile": PROFILE,
        "frontend_report_sha256": origin_sha, "frontend_source_sha256": source_sha,
        "frontend_source_metadata_sha256": facts_sha,
        "owners": [row if item["role"] == "frontend" else item for item in value["owners"]]})


def prepare(context, folder, expected_sha, base, *, admission=None):
    a = word64().current()
    a.check_context(context, admission=admission)
    selection = a.admission_selection(context, admission)
    a.require(folder is not None and a.check_digest(expected_sha), "explicit frontend origin and digest required")
    folder = Path(folder).resolve(strict=True)
    image, _abi, retained = a.admit_current_origin(context, folder, expected_sha, admission)
    source, facts = current_source(selection)
    report = selection.capture_file(folder / "report.json", 2 << 20)
    request = selection.capture_file(folder / "request.json", 65536)
    child = selection.capture_file(folder / "native-result.json", 2 << 20)
    input_file = selection.capture_file(folder / "input.hepta", a.LIMIT)
    value, wanted = a.document(report.raw), a.document(request.raw)
    a.require(a.digest(report.raw) == expected_sha and input_file.raw == source.raw
        and value["source_sha256"] == a.digest(source.raw)
        and type(value["completed_native_calls"]) is int and value["completed_native_calls"] == 10
        and type(wanted["parts"]) is int and wanted["parts"] == 4
        and wanted["namespace"] == "word64_frontend",
        "frontend must derive from its complete current source in four original G3 modules")
    selected = selection_bytes(base, value, expected_sha, a.digest(source.raw), a.digest(facts.raw), context.observer)
    files = {"selected-owners.json": selected, "frontend.selected.bin": image,
        "frontend-origin-report.json": report.raw, "frontend-origin-request.json": request.raw,
        "frontend-origin-native-result.json": child.raw,
        "frontend-source.hepta": source.raw, "frontend-source.json": facts.raw}
    return selected, files, (*retained, source, facts, report, request, child, input_file)


def read_handoff(folder, request, base, observer, selection):
    a = word64().current()
    captures = []
    def take(name, limit=8 << 20):
        item = selection.capture_file(folder / name, limit)
        captures.append(item)
        return item
    source, facts = current_source(selection)
    a.require(take("frontend-source.hepta", a.LIMIT).raw == source.raw
        and take("frontend-source.json", 65536).raw == facts.raw
        and a.digest(facts.raw) == request["frontend_source_metadata_sha256"],
        "selected frontend differs from current explicit source")
    origin = take("frontend-origin-report.json", 2 << 20)
    origin_request = take("frontend-origin-request.json", 65536)
    origin_child = take("frontend-origin-native-result.json", 2 << 20)
    report, wanted, observed = a.document(origin.raw), a.document(origin_request.raw), a.document(origin_child.raw)
    a.validate_request(wanted, Path(request["source_root"]))
    a.validate_child(observed, wanted, origin_request.raw, observer)
    a.require(a.digest(origin.raw) == request["frontend_report_sha256"]
        and report["schema"] == a.REPORT_SCHEMA and report["status"] == a.STATUS
        and report["child"] == observed and report["request_sha256"] == a.digest(origin_request.raw)
        and report["native_report_sha256"] == a.digest(origin_child.raw)
        and report["source_sha256"] == wanted["source_sha256"] == a.digest(source.raw)
        and report["selection_sha256"] == wanted["selection_sha256"] == request["current_g3_selection_sha256"]
        and all(report[key] == wanted[key] == request[key] for key in (
            "source_map_sha256", "driver_source_map_sha256", "corpus_sha256", "baseline_selection_sha256",
            "baseline_chain_report_sha256", "generations_report_sha256"))
        and report["budgets_per_owned_process"] == a.BUDGETS and observer.owner_completed(report["owner"])
        and type(wanted["parts"]) is int and wanted["parts"] == 4 and wanted["namespace"] == "word64_frontend"
        and type(report["completed_native_calls"]) is int and report["completed_native_calls"] == 10
        and report["target_image_loaded"] is False and report["target_image_executed"] is False,
        "frontend origin must bind the admitted original complete G3 compilation")
    expected = selection_bytes(base, report, request["frontend_report_sha256"],
        a.digest(source.raw), a.digest(facts.raw), observer)
    return expected, (*captures, source, facts)
