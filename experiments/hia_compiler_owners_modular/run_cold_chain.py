#!/usr/bin/env python3
"""Reproduce fixed complete HIA owners from a matching full current-source cold B3.

This is a separate strict input entry. The historical development entry, fixed
HIA sources, owner pins, machine ABI and original 20/10/3 budgets remain intact.
The complete owner profile remains development-only after its cold input is admitted.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
from pathlib import Path
import resource
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BUDGETS = {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3}
SCHEMA = "hepta.audit.current-cold-modular-owner-request.v1"
PROFILE = "hia.complete-four-owner-modules-checked-ops-development-v2"
LIMIT = 1 << 20


def bootstrap(output):
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
    transport, selection, pipeline = observer.bootstrap(output)
    return observer, transport, selection, pipeline


def snapshot(observer, selection):
    original, captures = observer.source_snapshot(selection)
    values = json.loads(original)
    extra = tuple(selection.capture_file(path, 4 << 20)
                  for path in sorted(HERE.iterdir()) if path.suffix in (".py", ".hepta", ".json"))
    for item in extra:
        values["files"][str(item.path.relative_to(ROOT))] = {
            "bytes": len(item.raw), "sha256": observer.digest(item.raw)}
    raw = observer.canonical(values)
    observer.require(len(raw) <= observer.MAX_PIN_BYTES, "source map exceeds the original bound")
    observer.check_import_origins(raw)
    return raw, captures + extra


def corpus(observer, selection, output):
    from hepta.hia_agent_assembly import assemble_program
    from experiments.hia_compiler_owners_modular.generate_object import document
    from experiments.hia_compiler_owners_modular.owner_partition import source_document, partition_document
    from experiments.hia_compiler_modules_v5_workspace.workspace_protocol import wire

    corrected, _core, repair = document()
    actual = selection.capture_file(HERE / "object_complete_ops.hepta", LIMIT)
    metadata = selection.capture_file(HERE / "object_complete_ops.json", 65536)
    observer.require(actual.raw == corrected and json.loads(metadata.raw) == repair,
                     "checked-in cast repair differs from exact independent regeneration")
    output.mkdir(mode=0o700)
    rows = {}
    for role in selection.ROLES:
        raw, core = ((corrected, assemble_program(corrected).as_dict()) if role == "object"
                     else source_document(role))
        workspace, facts = partition_document(core, role=role, parts=4)
        workspace_raw = wire(workspace)
        for suffix, value in ((".source.hepta", raw), (".workspace.json", workspace_raw)):
            observer.save(output / (role + suffix), value)
        rows[role] = {"source_sha256": observer.digest(raw), "source_bytes": len(raw),
                      "workspace_sha256": observer.digest(workspace_raw), "partition": facts}
    actual.recheck()
    metadata.recheck()
    raw = observer.canonical({"schema": "hepta.audit.modular-owner-corpus.v1",
        "profile": PROFILE, "roles": list(selection.ROLES), "owners": rows,
        "repair": repair, "host_partition_and_Core_admission_retained": True,
        "cold_qualification_passed": False})
    observer.save(output / "corpus.json", raw)
    return raw


def read_corpus(folder, expected, observer, selection):
    item = selection.capture_file(folder / "corpus.json", 1 << 20)
    observer.require(observer.digest(item.raw) == expected, "exact owner corpus differs")
    value = json.loads(item.raw)
    observer.require(set(value) == {"schema", "profile", "roles", "owners", "repair",
                        "host_partition_and_Core_admission_retained", "cold_qualification_passed"}
            and value["schema"] == "hepta.audit.modular-owner-corpus.v1"
            and value["profile"] == PROFILE and value["roles"] == list(selection.ROLES)
            and set(value["owners"]) == set(selection.ROLES)
            and value["cold_qualification_passed"] is False
            and value["host_partition_and_Core_admission_retained"] is True,
            "closed current compiler owner corpus required")
    retained = [item]
    for role in selection.ROLES:
        path = HERE / "object_complete_ops.hepta" if role == "object" else ROOT / selection.ROLES[role][0]
        original = selection.capture_file(path, LIMIT)
        row = value["owners"][role]
        observer.require(observer.digest(original.raw) == row["source_sha256"]
                         and len(original.raw) == row["source_bytes"], "owner source changed")
        if role != "object":
            observer.require(row["source_sha256"] == selection.ROLES[role][1], "fixed owner source differs")
        else:
            observer.require(row["source_sha256"] == value["repair"]["source_sha256"]
                             and value["repair"]["added_cast_pair"] == ["u32", "u64"],
                             "explicit cast-repaired source differs")
        retained.append(original)
    return value, tuple(retained)


def selected_images(folder, expected, generation, corpus_value, observer, selection):
    captured = selection.capture_file(folder / "selected-owners.json", 65536)
    observer.require(observer.digest(captured.raw) == expected, "selected owner manifest differs")
    value = json.loads(captured.raw)
    observer.require(set(value) == {"schema", "profile", "generation", "owners", "cold_qualified"}
            and value["schema"] == "hepta.audit.modular-owner-selection.v1"
            and value["profile"] == PROFILE and value["generation"] == generation
            and value["cold_qualified"] is False and type(value["owners"]) is list
            and [row["role"] for row in value["owners"]] == list(selection.ROLES),
            "closed preceding generation selection required")
    rows, retained = [], [captured]
    for row in value["owners"]:
        role = row["role"]
        observer.require(row["source_sha256"] == corpus_value["owners"][role]["source_sha256"]
                and row["kind"] == ("classic_seed" if generation == 0 else "modular_successor"),
                "selected owner does not match the current complete source")
        image = selection.capture_file(folder / (role + ".selected.bin"), 8 << 20)
        observer.require(len(image.raw) == row["image_bytes"]
                         and observer.digest(image.raw) == row["image_sha256"], "owner image differs")
        if generation == 0 and role != "object":
            observer.require(row["image_sha256"] == selection.ROLES[role][2]
                             and row["image_bytes"] == selection.ROLES[role][3],
                             "unmodified classic owner did not reproduce the original image")
        if generation != 0:
            observer.require(row["workspace_sha256"] == corpus_value["owners"][role]["workspace_sha256"],
                             "successor does not bind the complete original workspace")
        rows.append((row, image.raw))
        retained.append(image)
    return rows, tuple(retained)


def seed_call(folder, index, role, compiler, loaded, source_raw, observer):
    from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedRegion, disjoint, write_json
    address = ctypes.cast(loaded._entry, ctypes.c_void_p).value
    observer.require(address and ctypes.string_at(address, len(compiler)) == compiler, "compiler RX differs")
    source = ctypes.create_string_buffer(b"\x73" * 16 + source_raw + b"\x37" * 16, len(source_raw) + 32)
    source_before = source.raw
    stem = "call-" + str(index).zfill(3)
    observer.save(folder / (stem + ".input.bin"), source_raw)
    with OwnedRegion(folder, "owned-workspace-" + str(index).zfill(3) + "-output.bin", b"\xa5" * LIMIT, LIMIT) as out:
        with OwnedRegion(folder, "owned-workspace-" + str(index).zfill(3) + "-workspace.bin", bytes(LIMIT), LIMIT) as work:
            disjoint([(ctypes.addressof(source), len(source_before), "source"),
                      (out.pointer - 16, out.size, "output"), (work.pointer - 16, work.size, "workspace"),
                      (address, len(compiler), "RX_compiler")])
            before = {"schema": "hepta.audit.modular-owner-seed-call.v1", "sequence": index, "role": role,
                      "ABI": "classic-six-C-arguments", "image_sha256": observer.digest(compiler),
                      "source_sha256": observer.digest(source_raw), "source_bytes": len(source_raw),
                      "output_bytes": LIMIT, "workspace_bytes": LIMIT,
                      "output_initial_sha256": observer.digest(b"\xa5" * LIMIT),
                      "workspace_initial_sha256": observer.digest(bytes(LIMIT)),
                      "output_storage": out.path.name, "workspace_storage": work.path.name,
                      "output_identity": out.identity, "workspace_identity": work.identity,
                      "actual_backings_disjoint": True}
            write_json(folder / (stem + ".request.json"), before)
            started = time.monotonic_ns()
            result = loaded._entry(ctypes.addressof(source) + 16, len(source_raw), out.pointer, LIMIT, work.pointer, LIMIT)
            finished = time.monotonic_ns()
            output, scratch = out.bytes(), work.bytes()
            observer.require(type(result) is int and 0 < result <= LIMIT, "seed compiler full-width result differs")
            observer.require(source.raw == source_before and ctypes.string_at(address, len(compiler)) == compiler,
                             "seed compiler modified source or RX")
            observer.require(output[:16] == scratch[:16] == b"\xa7" * 16
                             and output[-16:] == scratch[-16:] == b"\x7a" * 16
                             and output[16 + result:-16] == b"\xa5" * (LIMIT - result),
                             "seed compiler crossed guards or changed unused output")
            out.flush()
            work.flush()
            row = {**before, "core_u32": result, "full_RAX_zero_extended_u32": True,
                   "source_unchanged": True, "guards_unchanged": True, "RX_bytes_unchanged": True,
                   "native_started_ns": started, "native_finished_ns": finished,
                   "output_sha256": observer.digest(output[16:-16]), "workspace_sha256": observer.digest(scratch[16:-16])}
            write_json(folder / (stem + ".observation.json"), row)
            return output[16:16 + result], row


def child(path, expected):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = path.parent
    observer, transport, selection, pipeline = bootstrap(folder)
    observer.require(folder == Path.cwd() and path.name == "request.json", "private child request required")
    request = selection.capture_file(path, 65536)
    observer.require(observer.digest(request.raw) == expected, "request digest differs")
    value = json.loads(request.raw)
    observer.require(set(value) == {"schema", "profile", "kind", "source_root", "source_map_sha256",
                "corpus_sha256", "selection_sha256", "compiler_sha256", "workspace_sha256",
                "role", "generation", "budgets", "cold_input_manifest_sha256"} and value["schema"] == SCHEMA and value["profile"] == PROFILE
            and value["source_root"] == str(ROOT) and value["budgets"] == BUDGETS
            and value["kind"] in ("seed", "compile"), "closed modular owner request required")
    pins = selection.capture_file(folder / "source-map.json", observer.MAX_PIN_BYTES)
    pin_raw, sources = snapshot(observer, selection)
    observer.require(pins.raw == pin_raw and observer.digest(pin_raw) == value["source_map_sha256"],
                     "current source map differs")
    corpus_value, retained = read_corpus(folder, value["corpus_sha256"], observer, selection)
    retained = list(retained) + [request, pins]
    cold_manifest = selection.capture_file(folder / "cold-inputs.json", 65536)
    observer.require(observer.digest(cold_manifest.raw) == value["cold_input_manifest_sha256"],
                     "strict cold lineage manifest differs")
    retained.append(cold_manifest)
    observed, events, result, status, error = [], [], None, "HOLD", None
    try:
        if value["kind"] == "seed":
            from experiments.hia_compiler_owners_modular import cold_chain_inputs
            from hepta.hia_json_preflight_native import NativeHiaJsonImage
            cold_files, cold_captures = cold_chain_inputs.read_copy(folder,
                value["cold_input_manifest_sha256"], observer, selection)
            retained.extend(cold_captures)
            selected_cold = cold_chain_inputs.validate(cold_files, observer)
            compiler = selection.capture_file(folder / "compiler.image.bin", LIMIT)
            retained.append(compiler)
            observer.require(value["generation"] == 0 and value["role"] is None
                    and value["selection_sha256"] is None and value["workspace_sha256"] is None
                    and value["compiler_sha256"] == selected_cold["compiler_sha256"]
                    and compiler.raw == cold_files["compiler.image.bin"],
                    "only the fully matched current-source cold B3 is admitted")
            loaded = NativeHiaJsonImage(compiler.raw, selected_cold["compiler_sha256"])
            for index, role in enumerate(selection.ROLES):
                source = selection.capture_file(folder / (role + ".source.hepta"), LIMIT)
                retained.append(source)
                observer.require(observer.digest(source.raw) == corpus_value["owners"][role]["source_sha256"],
                                 "fixed complete seed source differs")
                image, row = seed_call(folder, index, role, compiler.raw, loaded, source.raw, observer)
                observed.append(row)
                if role != "object":
                    observer.require(observer.digest(image) == selection.ROLES[role][2]
                            and len(image) == selection.ROLES[role][3], "original owner did not reproduce")
                observer.save(folder / (role + ".image.bin"), image)
            status = "FOUR_SEED_OWNERS_BUILT"
        else:
            from experiments.hia_compiler_owners_modular.owned_successor import AdmittedOwner
            role, generation = value["role"], value["generation"]
            observer.require(role in selection.ROLES and type(generation) is int and 1 <= generation <= 3
                             and value["compiler_sha256"] is None, "fixed owner generation required")
            images, captures = selected_images(folder, value["selection_sha256"], generation - 1,
                                               corpus_value, observer, selection)
            retained.extend(captures)
            workspace = selection.capture_file(folder / "workspace.json", 8 << 20)
            retained.append(workspace)
            observer.require(observer.digest(workspace.raw) == value["workspace_sha256"]
                    == corpus_value["owners"][role]["workspace_sha256"], "complete owner workspace differs")
            result = pipeline._compile_with_owner_factory(workspace.raw, "f0", folder, transport, observed, events,
                lambda: {row["role"]: AdmittedOwner(folder, row, image, observed, value["selection_sha256"])
                         for row, image in images})
            status = "NATIVE_WORKSPACE_COMPILED_UNEXECUTED"
    except BaseException as exception:
        error = {"type": type(exception).__name__, "message": str(exception), "traceback": traceback.format_exc()}
        raise
    finally:
        for item in (*sources, *retained):
            item.recheck()
        observer.require(snapshot(observer, selection)[0] == pin_raw, "source inventory changed")
        observer.save(folder / "native-result.json", observer.canonical({
            "schema": "hepta.audit.modular-owner-child.v1", "status": status,
            "request_sha256": expected, "source_map_sha256": observer.digest(pin_raw),
            "corpus_sha256": value["corpus_sha256"], "selection_sha256": value["selection_sha256"],
            "cold_input_manifest_sha256": value["cold_input_manifest_sha256"],
            "observations": observed, "completed_native_calls": len(observed), "events": events,
            "result": result, "error": error, "retained_inputs_unchanged": True,
            "new_product_loaded_or_executed_in_this_process": False}))
        print(json.dumps({"status": status, "completed_native_calls": len(observed)}), flush=True)


def stage(output, kind, generation, role, pin_raw, corpus_raw, inputs, observer, transport, selection):
    from tools.hia_selfhost_process_owner import run_owned
    output.mkdir(mode=0o700)
    files = {"source-map.json": pin_raw, "corpus.json": corpus_raw, **inputs}
    for name, raw in files.items():
        observer.save(output / name, raw)
    corpus_value = json.loads(corpus_raw)
    selected = inputs.get("selected-owners.json")
    compiler = inputs.get("compiler.image.bin")
    workspace = inputs.get("workspace.json")
    request = {"schema": SCHEMA, "profile": PROFILE, "kind": kind, "source_root": str(ROOT),
        "source_map_sha256": observer.digest(pin_raw), "corpus_sha256": observer.digest(corpus_raw),
        "selection_sha256": None if selected is None else observer.digest(selected),
        "compiler_sha256": None if compiler is None else observer.digest(compiler),
        "workspace_sha256": None if workspace is None else observer.digest(workspace),
        "role": role, "generation": generation, "budgets": BUDGETS,
        "cold_input_manifest_sha256": observer.digest(inputs["cold-inputs.json"])}
    raw = observer.canonical(request)
    observer.save(output / "request.json", raw)
    owner = run_owned([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--child",
        str(output / "request.json"), "--request-sha256", observer.digest(raw)], cwd=output,
        env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1",
             "HIA_COMPILER_MODULE_V4_OUTPUT": str(output), "HIA_COMPILER_MODULE_V5_OUTPUT": str(output)},
        stdout_path=output / "child.stdout.raw", stderr_path=output / "child.stderr.raw",
        receipt_path=output / "owner.json", qualification_seconds=20, cleanup_seconds=3)
    report = {"schema": "hepta.audit.modular-owner-stage.v1", "status": "HOLD", "kind": kind,
        "generation": generation, "role": role, "owner": owner, "request_sha256": observer.digest(raw),
        "source_map_sha256": observer.digest(pin_raw), "corpus_sha256": observer.digest(corpus_raw),
        "selection_sha256": request["selection_sha256"], "cold_qualified": False}
    products = {}
    try:
        observer.require(observer.owner_completed(owner), "owned stage did not complete under original 20/10/3")
        child_file = selection.capture_file(output / "native-result.json", 2 << 20)
        observed = json.loads(child_file.raw)
        observer.require(observed["request_sha256"] == observer.digest(raw)
                and observed["source_map_sha256"] == observer.digest(pin_raw)
                and observed["corpus_sha256"] == observer.digest(corpus_raw)
                and observed["selection_sha256"] == request["selection_sha256"]
                and observed["cold_input_manifest_sha256"] == request["cold_input_manifest_sha256"]
                and observed["retained_inputs_unchanged"] is True
                and observed["new_product_loaded_or_executed_in_this_process"] is False,
                "owned stage observation binding differs")
        hashes = ({name: observer.digest(compiler) for name in selection.ROLES} if kind == "seed" else
                  {row["role"]: row["image_sha256"] for row in json.loads(selected)["owners"]})
        class CallSelection:
            capture_file = staticmethod(selection.capture_file)
            ROLES = {name: ("", "", value, 0) for name, value in hashes.items()}
        report["owned_mutable_files_reconciled"] = observer.reconcile_mutable_files(output, observed, CallSelection)
        if kind == "seed":
            observer.require(observed["status"] == "FOUR_SEED_OWNERS_BUILT"
                    and observed["completed_native_calls"] == 4, "four completed seed calls required")
            for index, name in enumerate(selection.ROLES):
                row = observed["observations"][index]
                product = selection.capture_file(output / (name + ".image.bin"), LIMIT).raw
                body = selection.capture_file(output / row["output_storage"], LIMIT + 32).raw[16:-16]
                observer.require(row["role"] == name and row["core_u32"] == len(product)
                        and row["source_sha256"] == corpus_value["owners"][name]["source_sha256"]
                        and body[:len(product)] == product and body[len(product):] == b"\xa5" * (LIMIT - len(product)),
                        "seed product differs from its original guarded compiler output")
                if name != "object":
                    observer.require(observer.digest(product) == selection.ROLES[name][2]
                            and len(product) == selection.ROLES[name][3], "original fixed seed image differs")
                products[name] = (product, None, None)
        else:
            observer.require(observed["status"] == "NATIVE_WORKSPACE_COMPILED_UNEXECUTED",
                             "complete modular owner compilation required")
            for row in observed["observations"]:
                metadata = next(item for item in json.loads(selected)["owners"] if item["role"] == row["role"])
                expected_abi = ("classic-six-C-arguments" if generation == 1
                                else "three-logical-16-byte-slots-and-result")
                observer.require(row["ABI"] == expected_abi and row["owner_selection_sha256"] == observer.digest(selected)
                        and row["entry_offset"] == metadata["entry_offset"]
                        and row["C_status"] == 0
                        and all(row[key] is True for key in ("Core_result_zero_extended_u32",
                            "slots_unchanged", "result_slot_guards_unchanged"))
                        and row["RAX_meaning"] == ("Core_result" if generation == 1 else "C_wrapper_status"),
                        "successor slot or classic return binding differs")
            report["native_products_bound_to_actual_outputs"] = observer.reconcile_compiled_result(
                output, observed, CallSelection, transport, "f0", workspace)
            product = selection.capture_file(output / "compiled.elf", 8 << 20).raw
            products[role] = (product, observed["result"]["entry"]["callable_offset"],
                              selection.capture_file(output / "compiled.linked", 8 << 20).raw)
        for name, captured_raw in files.items():
            from experiments.hia_compiler_modules_v5_workspace.owner_build import COLD_QUALIFICATION_BYTES
            maximum = COLD_QUALIFICATION_BYTES if name == "cold-qualification.json" else 8 << 20
            observer.require(selection.capture_file(output / name, maximum).raw == captured_raw,
                             "stage retained input changed")
        observer.require(snapshot(observer, selection)[0] == pin_raw, "current source map changed")
        report.update(status="PASS", native_report_sha256=observer.digest(child_file.raw),
                      completed_native_calls=observed["completed_native_calls"],
                      products={name: {"image_sha256": observer.digest(value[0]), "image_bytes": len(value[0]),
                                       "entry_offset": value[1],
                                       "linked_payload_sha256": None if value[2] is None else observer.digest(value[2])}
                                for name, value in products.items()})
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        observer.save(output / "report.json", observer.canonical(report))
    return report, products


def run(cold_report, output):
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("output must be outside the repository")
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer, owner_selection as selection
    from experiments.hia_compiler_owners_modular import cold_chain_inputs
    cold_files, cold_manifest, cold_captures = cold_chain_inputs.capture(cold_report, observer, selection)
    selected_cold = cold_chain_inputs.validate(cold_files, observer)
    compiler_raw = cold_files["compiler.image.bin"]
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    observer, transport, selection, _pipeline = bootstrap(output)
    corpus_raw = corpus(observer, selection, output / "corpus")
    pin_raw, sources = snapshot(observer, selection)
    observer.save(output / "source-map.json", pin_raw)
    corpus_value = json.loads(corpus_raw)
    report = {"schema": "hepta.audit.complete-modular-owners-from-current-cold.v1", "status": "HOLD",
        "profile": PROFILE, "compiler_scope": cold_chain_inputs.SCOPE,
        "compiler_sha256": observer.digest(compiler_raw), "source_map_sha256": observer.digest(pin_raw),
        "cold_input_manifest_sha256": observer.digest(cold_manifest),
        "cold_report_sha256": selected_cold["cold_report_sha256"],
        "cold_qualification_sha256": selected_cold["cold_qualification_sha256"],
        "corpus_sha256": observer.digest(corpus_raw), "budgets_per_owned_stage": BUDGETS,
        "stages": [], "generations": [], "cold_qualification_passed": False,
        "ordinary_compiler_profile_changed": False, "all_input_machine_refinement_proved": False,
        "host_partition_Core_and_process_bridge_retained": True,
        "new_owner_images_executed_in_later_generations": False}
    try:
        inputs = {**cold_files, "cold-inputs.json": cold_manifest}
        for name in selection.ROLES:
            inputs[name + ".source.hepta"] = selection.capture_file(output / "corpus" / (name + ".source.hepta"), LIMIT).raw
        seed_report, previous = stage(output / "seed", "seed", 0, None, pin_raw, corpus_raw,
                                      inputs, observer, transport, selection)
        report["stages"].append({"path": "seed", "report_sha256": observer.digest(observer.canonical(seed_report)),
                                 "native_calls": seed_report["completed_native_calls"]})
        metadata = [{"role": name, "kind": "classic_seed", "image_sha256": observer.digest(value[0]),
                     "image_bytes": len(value[0]), "entry_offset": None,
                     "source_sha256": corpus_value["owners"][name]["source_sha256"],
                     "origin_report_sha256": observer.digest(observer.canonical(seed_report)), "workspace_sha256": None}
                    for name, value in previous.items()]
        for generation in (1, 2, 3):
            selected = observer.canonical({"schema": "hepta.audit.modular-owner-selection.v1",
                "profile": PROFILE, "generation": generation - 1, "owners": metadata, "cold_qualified": False})
            next_products, next_metadata, values = {}, [], {}
            for role in selection.ROLES:
                name = "G" + str(generation) + "-" + role
                inputs = {"selected-owners.json": selected, "cold-inputs.json": cold_manifest,
                          "workspace.json": selection.capture_file(output / "corpus" / (role + ".workspace.json"), 8 << 20).raw}
                inputs.update({key + ".selected.bin": item[0] for key, item in previous.items()})
                current, products = stage(output / name, "compile", generation, role, pin_raw, corpus_raw,
                                          inputs, observer, transport, selection)
                current_sha = observer.digest(observer.canonical(current))
                report["stages"].append({"path": name, "report_sha256": current_sha,
                                         "native_calls": current["completed_native_calls"]})
                product = products[role]
                next_products[role] = product
                next_metadata.append({"role": role, "kind": "modular_successor",
                    "image_sha256": observer.digest(product[0]), "image_bytes": len(product[0]),
                    "entry_offset": product[1], "source_sha256": corpus_value["owners"][role]["source_sha256"],
                    "origin_report_sha256": current_sha, "workspace_sha256": corpus_value["owners"][role]["workspace_sha256"]})
                values[role] = current["products"][role]
                print(json.dumps({"stage": name, "status": current["status"], "product": values[role]}), flush=True)
            report["generations"].append({"generation": generation, "owners": values})
            previous, metadata = next_products, next_metadata
            if generation >= 2:
                report["new_owner_images_executed_in_later_generations"] = True
        observer.require(all(row["owners"] == report["generations"][0]["owners"]
                             for row in report["generations"][1:]), "three successor owner generations differ")
        for item in (*sources, *cold_captures):
            item.recheck()
        observer.require(cold_chain_inputs.manifest(cold_files, observer) == cold_manifest,
                         "original complete cold lineage changed")
        observer.require(snapshot(observer, selection)[0] == pin_raw, "source inventory changed")
        report.update(status="COMPLETE_MODULAR_OWNERS_THREE_GENERATIONS_PASS",
                      completed_native_calls=sum(row["native_calls"] for row in report["stages"]),
                      all_four_complete_sources_in_explicit_modules=True,
                      all_successor_products_equal=True,
                      generation_3_owner_execution_not_yet_observed=True,
                      finite_behavior_boundary_probes_pending=True)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        report["completed_admitted_native_calls"] = sum(row["native_calls"] for row in report["stages"])
        report["retained_attempted_native_requests"] = len(list(output.glob("*/call-*.request.json")))
        observer.save(output / "chain.json", observer.canonical(report))
    return report


def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated Python without bytecode writes required")
    if any(key.startswith("HEPTA_HIA_") for key in os.environ):
        raise ValueError("strict cold chain refuses ambient native selectors")
    sys.path.insert(0, str(ROOT))
    from hepta.hia_module_import_scope import select_repository_namespaces
    select_repository_namespaces()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold-report", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--request-sha256")
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
    else:
        if args.cold_report is None or args.output is None:
            parser.error("complete matching-source cold report and fresh output are required")
        print(json.dumps(run(args.cold_report, args.output), sort_keys=True))


if __name__ == "__main__":
    main()
