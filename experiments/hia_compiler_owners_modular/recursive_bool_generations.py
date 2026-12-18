"""Admit every actual successor output of the separate recursive/bool chain.

The baseline independently passes complete current-source cold admission.
No image is mapped here. All sixteen process receipts and mutable-file records
are checked before the caller can copy the final four owner images.
"""
from __future__ import annotations
import json


def validate_lineage_summary(report, baseline_sha, base_selected, observer, selection, chain):
    """Reject missing bootstrap or unequal successors before any image is copied.

    This checks only the declared plan. ``admit`` must additionally reconcile
    every actual output, receipt, predecessor image and mutable file below.
    """
    observer.require(report["schema"] == chain.REPORT_SCHEMA
            and report["status"] == chain.PASS_STATUS
            and report["profile"] == chain.PROFILE
            and report["compiler_scope"] == chain.COMPILER_SCOPE
            and report["historical_classic_compiler_selected"] is False
            and report["baseline_chain_report_sha256"] == baseline_sha
            and report["baseline_selection_sha256"] == observer.digest(base_selected)
            and report["completed_native_calls"] == report["completed_admitted_native_calls"]
                == report["retained_attempted_native_requests"] == chain.TOTAL_NATIVE_CALLS
            and report["bootstrap_completed_native_calls"] == chain.BOOTSTRAP_NATIVE_CALLS
            and report["successor_completed_native_calls"] == chain.SUCCESSOR_NATIVE_CALLS
            and report["bootstrap_is_fixed_point_successor"] is False
            and report["fixed_point_generations"] == list(chain.FIXED_POINT_GENERATIONS)
            and type(report["bootstrap"]) is dict
            and set(report["bootstrap"]) == {"generation", "owners"}
            and report["bootstrap"]["generation"] == 0
            and set(report["bootstrap"]["owners"]) == set(selection.ROLES)
            and report["budgets_per_owned_stage"] == chain.BUDGETS
            and report["all_four_complete_sources_in_explicit_modules"] is True
            and report["all_successor_products_equal"] is True
            and report["new_owner_images_executed_in_later_generations"] is True
            and report["cold_qualification_passed"] is False
            and report["ordinary_compiler_profile_changed"] is False
            and report["host_partition_Core_and_process_bridge_retained"] is True
            and [row["generation"] for row in report["generations"]] == list(chain.FIXED_POINT_GENERATIONS)
            and all(set(row) == {"generation", "owners"}
                    and set(row["owners"]) == set(selection.ROLES) for row in report["generations"])
            and all(row["owners"] == report["generations"][0]["owners"] for row in report["generations"][1:]),
            "complete G0 bootstrap and three equal successor generations required")
    names = ["G" + str(generation) + "-" + role
             for generation in chain.GENERATIONS for role in selection.ROLES]
    observer.require(len(report["stages"]) == 16
            and [row["path"] for row in report["stages"]] == names
            and all(row["native_calls"] == 10 for row in report["stages"]),
            "exact sixteen G0/G1/G2/G3 stages required")


def predecessor_images(folder, previous_images, observer, selection):
    """Rebind every next-stage input to the preceding actual output bytes."""
    observer.require(set(previous_images) == set(selection.ROLES),
                     "exact four preceding actual owners required")
    retained = []
    for role in selection.ROLES:
        image = selection.capture_file(folder / (role + ".selected.bin"), 8 << 20)
        observer.require(image.raw == previous_images[role],
                         "successor did not select the preceding actual owner bytes")
        retained.append(image)
    return tuple(retained)


def generation_products(report, generation, actual, observer, chain):
    declared = report["bootstrap"] if generation == 0 else report["generations"][generation - 1]
    observer.require(generation in chain.GENERATIONS and declared["generation"] == generation
            and actual == declared["owners"],
            "generation products are not the actual guarded native outputs")
    if generation in chain.FIXED_POINT_GENERATIONS:
        observer.require(actual == report["generations"][0]["owners"],
                         "actual successor image or linked payload fixed point differs")


def admit(folder, expected, baseline, baseline_sha, pins, observer, transport, selection, chain):
    from . import run_cold_behavior, run_cold_chain
    _old_corpus, base_selected, base_images = run_cold_behavior.admit_chain(
        baseline, baseline_sha, pins, observer, transport, selection, run_cold_chain)
    top = selection.capture_file(folder / "chain.json", 2 << 20)
    observer.require(observer.digest(top.raw) == expected, "explicit recursive/bool generation report differs")
    report = json.loads(top.raw)
    validate_lineage_summary(report, baseline_sha, base_selected, observer, selection, chain)
    source_map = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    observer.require(observer.digest(source_map.raw) == report["source_map_sha256"]
            and all(json.loads(pins)["files"].get(name) == row
                    for name, row in json.loads(source_map.raw)["files"].items()),
            "a source in the recursive/bool generation closure changed")
    corpus_file = selection.capture_file(folder / "corpus/corpus.json", 1 << 20)
    corpus, captures = chain.read_corpus(folder / "corpus", report["corpus_sha256"], observer, selection)
    baseline_file = selection.capture_file(folder / "baseline-selected-owners.json", 65536)
    observer.require(observer.digest(corpus_file.raw) == report["corpus_sha256"]
            and corpus["baseline_selection_sha256"] == observer.digest(base_selected)
            and corpus["baseline_chain_report_sha256"] == baseline_sha
            and baseline_file.raw == base_selected,
            "successor corpus does not bind the independently admitted cold G3")
    stages = {row["path"]: row for row in report["stages"]}
    retained = [top, source_map, corpus_file, baseline_file, *captures]
    previous_metadata = json.loads(base_selected)["owners"]
    previous_images = {role: base_images[role + ".selected.bin"] for role in selection.ROLES}
    for generation in chain.GENERATIONS:
        selected_raw = observer.canonical({"schema": "hepta.audit.recursive-bool-modular-owner-selection.v2",
            "profile": chain.PROFILE, "generation": generation - 1,
            "owners": previous_metadata, "cold_qualified": False})
        next_metadata, next_images, actual_generation = [], {}, {}
        for role in selection.ROLES:
            name = "G" + str(generation) + "-" + role
            stage_folder = folder / name
            stage_file = selection.capture_file(stage_folder / "report.json", 2 << 20)
            owner_file = selection.capture_file(stage_folder / "owner.json", 1 << 20)
            native_file = selection.capture_file(stage_folder / "native-result.json", 2 << 20)
            request_file = selection.capture_file(stage_folder / "request.json", 65536)
            selected_file = selection.capture_file(stage_folder / "selected-owners.json", 65536)
            copied_base = selection.capture_file(stage_folder / "baseline-selected-owners.json", 65536)
            copied_pins = selection.capture_file(stage_folder / "source-map.json", observer.MAX_PIN_BYTES)
            copied_corpus = selection.capture_file(stage_folder / "corpus.json", 1 << 20)
            workspace = selection.capture_file(stage_folder / "workspace.json", 8 << 20)
            stage, observed, request = (json.loads(item.raw) for item in (stage_file, native_file, request_file))
            observer.require(observer.digest(stage_file.raw) == stages[name]["report_sha256"]
                    and stages[name]["native_calls"] == stage["completed_native_calls"] == 10
                    and stage["schema"] == "hepta.audit.recursive-bool-modular-owner-stage.v2"
                    and stage["status"] == "PASS" and stage["kind"] == "compile"
                    and stage["generation"] == generation and stage["role"] == role
                    and stage["cold_qualified"] is False and observer.owner_completed(stage["owner"])
                    and observer.digest(owner_file.raw) == stage["owner"]["receipt_sha256"]
                    and observer.digest(native_file.raw) == stage["native_report_sha256"]
                    and observer.digest(request_file.raw) == stage["request_sha256"] == observed["request_sha256"]
                    and selected_file.raw == selected_raw and copied_base.raw == base_selected
                    and copied_pins.raw == source_map.raw and copied_corpus.raw == corpus_file.raw
                    and request["schema"] == chain.SCHEMA and request["profile"] == chain.PROFILE
                    and request["kind"] == "compile" and request["generation"] == generation
                    and request["role"] == role and request["compiler_sha256"] is None
                    and request["budgets"] == chain.BUDGETS
                    and request["selection_sha256"] == stage["selection_sha256"]
                        == observed["selection_sha256"] == observer.digest(selected_raw)
                    and request["source_map_sha256"] == stage["source_map_sha256"]
                        == observed["source_map_sha256"] == report["source_map_sha256"]
                    and request["corpus_sha256"] == stage["corpus_sha256"]
                        == observed["corpus_sha256"] == report["corpus_sha256"]
                    and request["workspace_sha256"] == observer.digest(workspace.raw)
                        == corpus["owners"][role]["workspace_sha256"]
                    and observed["schema"] == "hepta.audit.recursive-bool-modular-owner-child.v2"
                    and observed["status"] == "NATIVE_WORKSPACE_COMPILED_UNEXECUTED"
                    and observed["error"] is None
                    and observed["completed_native_calls"] == len(observed["observations"]) == 10
                    and observed["retained_inputs_unchanged"] is True
                    and observed["new_product_loaded_or_executed_in_this_process"] is False,
                    "original successor owner, request, selection or observation differs")
            retained.extend(predecessor_images(stage_folder, previous_images, observer, selection))
            hashes = {row["role"]: row["image_sha256"] for row in previous_metadata}
            calls = type("Calls", (), {"capture_file": staticmethod(selection.capture_file),
                "ROLES": {name: ("", "", digest, 0) for name, digest in hashes.items()}})
            observer.reconcile_mutable_files(stage_folder, observed, calls)
            for row in observed["observations"]:
                chosen = next(item for item in previous_metadata if item["role"] == row["role"])
                observer.require(row["ABI"] == "three-logical-16-byte-slots-and-result"
                        and row["C_status"] == 0 and row["RAX_meaning"] == "C_wrapper_status"
                        and row["owner_selection_sha256"] == observer.digest(selected_raw)
                        and row["entry_offset"] == chosen["entry_offset"]
                        and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                            "slots_unchanged", "result_slot_guards_unchanged")),
                        "successor slot return or physical image binding differs")
            observer.reconcile_compiled_result(stage_folder, observed, calls, transport, "f0", workspace.raw)
            image = selection.capture_file(stage_folder / "compiled.elf", 8 << 20)
            payload = selection.capture_file(stage_folder / "compiled.linked", 8 << 20)
            product = {"image_sha256": observer.digest(image.raw), "image_bytes": len(image.raw),
                "entry_offset": observed["result"]["entry"]["callable_offset"],
                "linked_payload_sha256": observer.digest(payload.raw)}
            declared = report["bootstrap"] if generation == 0 else report["generations"][generation - 1]
            observer.require(stage["products"] == {role: product}
                    and declared["owners"][role] == product,
                    "successor product is not its actual guarded native output")
            next_metadata.append({"role": role, "kind": "modular_successor", **{
                key: product[key] for key in ("image_sha256", "image_bytes", "entry_offset")},
                "source_sha256": corpus["owners"][role]["source_sha256"],
                "workspace_sha256": corpus["owners"][role]["workspace_sha256"],
                "origin_report_sha256": observer.digest(stage_file.raw)})
            next_images[role] = image.raw
            actual_generation[role] = product
            retained.extend((stage_file, owner_file, native_file, request_file, selected_file,
                             copied_base, copied_pins, copied_corpus, workspace, image, payload))
        generation_products(report, generation, actual_generation, observer, chain)
        previous_metadata, previous_images = next_metadata, next_images
    selected = observer.canonical({"schema": "hepta.audit.recursive-bool-modular-owner-selection.v2",
        "profile": chain.PROFILE, "generation": 3, "owners": previous_metadata, "cold_qualified": False})
    images = {role + ".selected.bin": image for role, image in previous_images.items()}
    images["baseline-selected-owners.json"] = base_selected
    for item in retained:
        item.recheck()
    return corpus_file.raw, selected, images, tuple(retained)
