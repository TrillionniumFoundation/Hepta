"""Strict current-source cold inputs for the separate modular-owner chain.

The original development image selector is unchanged. These inputs require the
complete matching cold report, all nested checks, and the actual B1/B2/B3 bytes.
Copied evidence binds this qualification; it does not recreate original custody.
"""
from __future__ import annotations
import json
from pathlib import Path

SCOPE = "MATCHING_SOURCE_COLD_B3_REUSE_DEVELOPMENT_ONLY"
SCHEMA = "hepta.audit.complete-current-source-cold-inputs.v1"
FILES = ("compiler-selection.json", "compiler.image.bin", "cold-report.json", "cold-qualification.json",
         "cold-B1.image.bin", "cold-B2.image.bin", "cold-B3.image.bin")


def bound(name, build):
    if name == "cold-qualification.json":
        return build.COLD_QUALIFICATION_BYTES
    return 8 << 20 if name == "cold-report.json" else 1 << 20


def validate(files, observer):
    from experiments.hia_compiler_modules_v5_workspace import owner_build as build
    observer.require(set(files) == set(FILES), "closed strict cold input inventory required")
    selected = build.validate_compiler_input(files)
    observer.require(selected["scope"] == SCOPE, "strict current cold input required; development fallback forbidden")
    nested = json.loads(files["cold-qualification.json"])
    observer.require(len(nested["generations"]) == 3, "exact three actual cold generations required")
    compiler = files["compiler.image.bin"]
    for index, row in enumerate(nested["generations"], 1):
        image = files["cold-B" + str(index) + ".image.bin"]
        observer.require(image == compiler and 0 < len(image) <= 1 << 20
                and observer.digest(image) == row["produced_sha256"],
                "actual B1/B2/B3 image bytes do not match their fixed-point record")
    return selected


def manifest(files, observer):
    selected = validate(files, observer)
    return observer.canonical({"schema": SCHEMA, "scope": SCOPE,
        "compiler_sha256": selected["compiler_sha256"],
        "cold_report_sha256": selected["cold_report_sha256"],
        "cold_qualification_sha256": selected["cold_qualification_sha256"],
        "file_pins": {name: {"bytes": len(raw), "sha256": observer.digest(raw)} for name, raw in files.items()},
        "original_cold_images_captured": 3, "restores_original_process_or_inode_custody": False,
        "owner_profile_cold_qualified": False})


def capture(cold_report, observer, selection):
    from experiments.hia_compiler_modules_v5_workspace import owner_build as build
    cold = selection.capture_file(cold_report.resolve(strict=True), 8 << 20)
    value = json.loads(cold.raw)
    observer.require(value.get("status") == "COLD_SELFHOST_REPLAY_PASS",
                     "completed original-budget cold report required; no fallback")
    nested = selection.capture_file(Path(value["nested_report"]), build.COLD_QUALIFICATION_BYTES)
    observer.require(observer.digest(nested.raw) == value["nested_report_sha256"], "original cold nested digest differs")
    rows = json.loads(nested.raw)["generations"]
    observer.require(type(rows) is list and len(rows) == 3, "three completed cold generations required")
    compiler = Path(rows[-1]["produced_image"])
    files, original = build.compiler_inputs(compiler, cold_report.resolve(strict=True))
    observer.require(files["cold-report.json"] == cold.raw and files["cold-qualification.json"] == nested.raw,
                     "cold input capture changed during selection")
    retained = [cold, nested, *original]
    for index, row in enumerate(rows, 1):
        captured = selection.capture_file(Path(row["produced_image"]), 1 << 20)
        retained.append(captured)
        files["cold-B" + str(index) + ".image.bin"] = captured.raw
    frozen = manifest(files, observer)
    for item in retained:
        item.recheck()
    return files, frozen, tuple(retained)


def read_copy(folder, expected, observer, selection):
    from experiments.hia_compiler_modules_v5_workspace import owner_build as build
    chosen = selection.capture_file(folder / "cold-inputs.json", 65536)
    observer.require(observer.digest(chosen.raw) == expected, "strict cold input manifest digest differs")
    captures = {name: selection.capture_file(folder / name, bound(name, build)) for name in FILES}
    files = {name: value.raw for name, value in captures.items()}
    observer.require(manifest(files, observer) == chosen.raw, "copied complete cold inputs differ")
    return files, tuple((chosen, *captures.values()))


def admit_seed(folder, report, pins, observer, selection, chain):
    """Reconcile the current cold lineage and its four actual guarded seed outputs."""
    observer.require(report["schema"] == "hepta.audit.complete-modular-owners-from-current-cold.v1"
            and report["compiler_scope"] == SCOPE and report["cold_qualification_passed"] is False,
            "explicit current-cold modular chain required")
    seed = folder / "seed"
    files, retained = read_copy(seed, report["cold_input_manifest_sha256"], observer, selection)
    selected = validate(files, observer)
    observer.require(report["compiler_sha256"] == selected["compiler_sha256"]
            and report["cold_report_sha256"] == selected["cold_report_sha256"]
            and report["cold_qualification_sha256"] == selected["cold_qualification_sha256"],
            "chain differs from its complete current-cold input")
    stage = selection.capture_file(seed / "report.json", 2 << 20)
    request = selection.capture_file(seed / "request.json", 65536)
    native = selection.capture_file(seed / "native-result.json", 2 << 20)
    source_map = selection.capture_file(seed / "source-map.json", observer.MAX_PIN_BYTES)
    stage_value, request_value, observed = (json.loads(item.raw) for item in (stage, request, native))
    observer.require(stage_value["status"] == "PASS" and observer.owner_completed(stage_value["owner"])
            and request_value["schema"] == chain.SCHEMA and request_value["kind"] == "seed"
            and request_value["profile"] == chain.PROFILE and request_value["generation"] == 0
            and request_value["cold_input_manifest_sha256"] == report["cold_input_manifest_sha256"]
            and request_value["compiler_sha256"] == selected["compiler_sha256"]
            and request_value["budgets"] == chain.BUDGETS
            and observer.digest(request.raw) == stage_value["request_sha256"] == observed["request_sha256"]
            and observer.digest(native.raw) == stage_value["native_report_sha256"]
            and observer.digest(source_map.raw) == report["source_map_sha256"] == observed["source_map_sha256"]
            and observed["cold_input_manifest_sha256"] == report["cold_input_manifest_sha256"]
            and observed["status"] == "FOUR_SEED_OWNERS_BUILT"
            and observed["completed_native_calls"] == len(observed["observations"]) == 4
            and observed["retained_inputs_unchanged"] is True
            and observed["new_product_loaded_or_executed_in_this_process"] is False,
            "current cold seed request, stage or native observation differs")
    observer.require(all(json.loads(pins)["files"].get(name) == row
            for name, row in json.loads(source_map.raw)["files"].items()), "cold seed source closure differs")
    class Calls:
        capture_file = staticmethod(selection.capture_file)
        ROLES = {role: ("", "", selected["compiler_sha256"], 0) for role in selection.ROLES}
    observer.reconcile_mutable_files(seed, observed, Calls)
    corpus, captures = chain.read_corpus(folder / "corpus", report["corpus_sha256"], observer, selection)
    kept = [*retained, stage, request, native, source_map, *captures]
    for index, role in enumerate(selection.ROLES):
        row = observed["observations"][index]
        source = selection.capture_file(seed / (role + ".source.hepta"), 1 << 20)
        output = selection.capture_file(seed / row["output_storage"], (1 << 20) + 32)
        image = selection.capture_file(seed / (role + ".image.bin"), 1 << 20)
        observer.require(row["sequence"] == index and row["role"] == role
                and row["source_sha256"] == observer.digest(source.raw) == corpus["owners"][role]["source_sha256"]
                and row["source_bytes"] == len(source.raw) and row["core_u32"] == len(image.raw)
                and output.raw[16:16 + len(image.raw)] == image.raw
                and output.raw[16 + len(image.raw):-16] == b"\xa5" * ((1 << 20) - len(image.raw))
                and observer.digest(image.raw) == stage_value["products"][role]["image_sha256"],
                "cold B3 source seed differs from its actual guarded output")
        if role != "object":
            observer.require(observer.digest(image.raw) == selection.ROLES[role][2]
                    and len(image.raw) == selection.ROLES[role][3], "fixed original seed image differs")
        kept.extend((source, output, image))
    for item in kept:
        item.recheck()
    return tuple(kept)
