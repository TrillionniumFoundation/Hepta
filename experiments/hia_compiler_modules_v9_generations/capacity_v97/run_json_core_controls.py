"""Observe private actual-M3 JSON/Core entries and refuse changed installations.

Each native case has its own original wall20/cleanup3 process owner. Package
controls only consume original files. Actual entries, retained observations,
and target object execution are reported separately.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from contextvars import copy_context
from copy import deepcopy
import ctypes
import json
import os
from pathlib import Path
import struct
import sys
import threading
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_capacity_v97_generation_json_producer as policy
from hepta import hia_module_capacity_v97_core_json_intake as intake
from hepta import hia_module_compiler_v9_capacity_v97_producer as module
from hepta.hia_agent_service import _admit_raw_core_artifact
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_tools import HIAEditRejected
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE
from tools.hia_word_memory_cases import owned_program
from tools.hia_selfhost_process_owner import run_owned
from experiments.hia_compiler_modules_v9_generations.capacity_v97 import run as generation

save = generation.save
CASES = ("words", "failures", "complete", "borrowed-export", "buffer-boundaries")


def source_identity(expected_head):
    raw, captures = policy.capture_sources()
    return generation.git_identity(ROOT, clean=True, expected_head=expected_head), raw, captures


@contextmanager
def forbid_payload_host(raw, canonical=None, document=None):
    """Allow trusted metadata JSON; forbid these exact submitted Core payloads."""
    loads, dumps = json.loads, json.dumps
    payloads = (raw,) if canonical is None else (raw, canonical)

    def parse(value, *args, **kwargs):
        submitted = value.encode("utf-8") if type(value) is str else value
        if submitted in payloads:
            raise AssertionError("original raw/canonical Core reached hosted JSON parser")
        return loads(value, *args, **kwargs)

    def encode(value, *args, **kwargs):
        if document is not None and type(value) is dict and value == document:
            raise AssertionError("original Core payload reached hosted JSON encoder")
        return dumps(value, *args, **kwargs)

    with (patch.object(json, "loads", parse), patch.object(json, "dumps", encode),
          patch("hepta.hia_program._primitive_structure", side_effect=AssertionError("host declaration policy called")),
          patch("hepta.hia_program._verify_function", side_effect=AssertionError("host body policy called"))):
        yield


def reference(raw, label):
    return {"id": label, "sha256": policy.digest(raw), "uri": "fixture:" + label}


def original_complete():
    from hepta.hia_agent_assembly import assemble_program
    source = module._read(ROOT / "examples/hia_bootstrap/selfhost.hepta", module.SOURCE_FILE_LIMIT).raw
    policy.require(policy.digest(source) == module.SOURCE_SHA, "complete compiler source differs")
    checked = assemble_program(source)
    document = checked.as_dict()
    counts = (len(document["functions"]), sum(len(f["blocks"]) for f in document["functions"]),
        sum(len(b["ops"]) for f in document["functions"] for b in f["blocks"]))
    policy.require(counts == (126, 1520, 8057) and len(checked.canonical_bytes) == 1170914
        and checked.sha256 == "9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e"
        and "exports" not in document, "complete original compiler bodies changed")
    return checked, document, {"source_sha256": policy.digest(source), "functions": counts[0],
        "blocks": counts[1], "operations": counts[2], "canonical_core_bytes": len(checked.canonical_bytes),
        "canonical_core_sha256": checked.sha256, "all_original_function_bodies_retained": True,
        "compiler_entry_f0_exported": False, "generated_object_invocations": 0}


def admit_success(producer, raw, canonical, document, caller, label, output):
    ref = reference(raw, label)
    with forbid_payload_host(raw, canonical, document):
        checked, observation = _admit_raw_core_artifact(raw, ref, caller)
    policy.require(checked.canonical_bytes == canonical and checked.structured_bytes is None,
                   "private raw admission changed canonical primitive Core")
    intake.validate_intake(observation, raw, canonical, ref, producer.json_composition.owner_identities())
    policy.require(MODULE_CORE_JSON_INTAKE.get() is None and producer.json_owner._json_intake is None,
                   "completed raw intake leaked its private context")
    save(output / (label + ".input.json"), raw)
    save(output / (label + ".canonical.json"), canonical)
    return {"label": label, "observation": observation,
        "payload_host_json_parser_and_encoder_forbidden": True,
        "host_declaration_and_body_functions_forbidden": True,
        "private_context_cleared": True, "retained_replay_is_new_native_execution": False}


def words_case(producer, args, report, reference_program, document):
    canonical = reference_program.canonical_bytes
    noncanonical = ("\r\n " + json.dumps(document, indent=2, ensure_ascii=True).replace("\n", "\r\n") + "\r\n").encode()
    previous = None
    for index, (raw, caller) in enumerate((
            (canonical, "agent_program"), (noncanonical, "agent_candidate_import"))):
        row = admit_success(producer, raw, canonical, document, caller, "words-" + str(index), args.output)
        observed = row["observation"]
        if previous is not None:
            policy.require(observed["observation_scope"] == previous["observation_scope"]
                and observed["invocation"] == previous["invocation"] + 1
                and observed["core_admission_observation"]["invocation"] ==
                    previous["core_admission_observation"]["invocation"] + 1,
                "private same-owner raw invocations lost their original sequence")
        previous = observed
        report["positive_observations"].append(row)
    owner = producer.json_owner
    before = owner._admission_sequence
    errors = []
    context = copy_context()

    def foreign():
        try:
            owner.check()
        except ValueError as error:
            errors.append(str(error))

    thread = threading.Thread(target=lambda: context.run(foreign))
    thread.start()
    thread.join(timeout=2)
    policy.require(not thread.is_alive() and len(errors) == 1 and "process and thread" in errors[0]
        and owner._admission_sequence == before, "foreign-thread owner did not refuse before entry")
    report["foreign_thread_refusal"] = {"message": errors[0], "new_core_invocations": 0}
    with patch.dict(os.environ, {intake.JSON_SELECTORS[0]: ""}):
        try:
            owner.check()
        except ValueError as error:
            policy.require("ambient JSON selectors" in str(error), "ambient JSON selection failed elsewhere")
            report["empty_ambient_selector_refusal"] = {"message": str(error)}
        else:
            raise AssertionError("empty ambient JSON selector accepted")
    owner.check()
    try:
        with owner.raw_scope(canonical, artifact_ref=reference(canonical, "nested-outer"), caller="agent_program"):
            with owner.raw_scope(canonical, artifact_ref=reference(canonical, "nested-inner"), caller="agent_program"):
                raise AssertionError("nested raw scope entered")
    except ValueError as error:
        policy.require("cannot nest" in str(error), "nested private scope failed at another boundary")
        report["nested_scope_refusal"] = {"message": str(error)}
    else:
        raise AssertionError("nested raw scope was accepted")
    policy.require(owner._admission_sequence == before and owner._last_admission is None
        and owner._json_intake is None and MODULE_CORE_JSON_INTAKE.get() is None,
        "failed nested scope retained a successful prior admission")
    report["positive_observations"].append(admit_success(producer, canonical, canonical, document,
        "agent_program", "words-after-refusals", args.output))


def failure_inputs():
    return (("duplicate-key", b'{"same":1,"same":2}'), ("invalid-utf8", b"\xff"),
        ("core-depth", b"[" * 80 + b"0" + b"]" * 80),
        ("float", b'{"x":1.5}'), ("node-limit", b"[" + b"0," * 262144 + b"0]"),
        ("byte-limit", b" " * ((8 << 20) + 1)))


def failure_case(producer, args, report, reference_program, document, expected_errors):
    canonical = reference_program.canonical_bytes
    for name, raw in failure_inputs():
        positive = admit_success(producer, canonical, canonical, document, "agent_program",
            "before-" + name, args.output)
        report["positive_observations"].append(positive)
        owner = producer.json_owner
        policy.require(owner._last_admission is not None, "positive control did not establish current success")
        try:
            with forbid_payload_host(raw):
                _admit_raw_core_artifact(raw, reference(raw, name), "agent_candidate_import")
        except (HIAProgramRejected, HIAEditRejected) as error:
            expected = expected_errors[name]
            code = getattr(error, "code", "E_HIA_EDIT")
            policy.require(type(error).__name__ == expected["type"] and code == expected["code"],
                "private JSON changed the original first refusal boundary: " + name)
            policy.require(owner._last_admission is None and owner._json_intake is None
                and MODULE_CORE_JSON_INTAKE.get() is None,
                "failed raw intake retained an earlier success or active context")
            report["native_input_rejections"].append({"name": name, "type": type(error).__name__,
                "code": code, "message": str(error), "raw_bytes": len(raw),
                "raw_sha256": policy.digest(raw), "original_boundary": expected,
                "prior_success_erased": True, "private_context_cleared": True,
                "native_calls_before_error_not_inferred_from_missing_observation": True})
        else:
            raise AssertionError("invalid raw input accepted: " + name)
    report["positive_observations"].append(admit_success(producer, canonical, canonical, document,
        "agent_candidate_import", "after-failure-recovery", args.output))


def buffer_case(producer, args, report):
    from hepta.hia_json_decode_native import arena_sizes, materialize
    raw = b'{"z":[false,null,"\\u03bb"],"a":-0}'
    expected = {"a": 0, "z": [False, None, "\u03bb"]}
    canonical = json.dumps(expected, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    nodes, depth = 262144, 64
    arena_size, key_size = arena_sizes(len(raw), nodes, depth)
    for role in ("json_decode", "json_canonical"):
        output_capacity, workspace_capacity = ((arena_size, key_size) if role == "json_decode"
            else (max(len(raw), key_size), arena_size))
        for case in ("complete", "short-output", "short-workspace"):
            out_size = 16 if case == "short-output" else output_capacity
            work_size = 16 if case == "short-workspace" else workspace_capacity
            initial_work = bytearray(work_size)
            if work_size >= 64:
                struct.pack_into("<QQ", initial_work, 48, nodes, depth)
            arrays, pointers, starts = [], [], []
            initial = (raw, bytes(out_size), bytes(initial_work))
            for value in initial:
                array = ctypes.create_string_buffer(b"\xa7" * 16 + value + b"\x7a" * 16, len(value) + 32)
                arrays.append(array)
                starts.append(array.raw)
                pointers.append(ctypes.cast(ctypes.byref(array, 16), ctypes.c_void_p))
            addresses = [int(pointer.value) for pointer in pointers]
            policy.require(all(addresses[a] + len(initial[a]) + 16 <= addresses[b] - 16
                or addresses[b] + len(initial[b]) + 16 <= addresses[a] - 16
                for a in range(3) for b in range(a + 1, 3)), "native JSON buffers overlap")
            image = producer.json_owner.json_image(role)
            result = int(image._entry(pointers[0], len(raw), pointers[1], out_size,
                                      pointers[2], work_size))
            producer.json_owner.check()
            current = [array.raw for array in arrays]
            policy.require(current[0] == starts[0] and all(value[:16] == b"\xa7" * 16
                and value[-16:] == b"\x7a" * 16 for value in current), "native JSON changed input or a guard")
            if case == "complete":
                product = current[1][16:16 + result]
                policy.require(0 < result <= out_size, "native JSON positive buffer result is out of range")
                policy.require(materialize(product, raw) == expected if role == "json_decode"
                    else product == canonical, "native JSON buffer result differs from complete reference")
            else:
                policy.require(result == 0xfffffffd, "native JSON short buffer failed at another ABI boundary")
            retained = {}
            for name, value in zip(("source", "output", "workspace"), current, strict=True):
                filename = role + "-" + case + "-" + name + ".bin"
                save(args.output / filename, value)
                retained[name] = {"path": filename, "bytes": len(value), "sha256": policy.digest(value)}
            report["actual_buffer_calls"].append({"role": role, "case": case, "return_u32": result,
                "output_capacity": out_size, "workspace_capacity": work_size,
                "owner_identity": producer.json_composition.owner_identities()[role + "_identity"],
                "full_guarded_buffers": retained, "source_unchanged": True,
                "guards_unchanged": True, "actual_backings_disjoint": True})


def native_case(args):
    before, source_raw, _ = source_identity(args.expected_head)
    report = {"schema": "hepta.audit.current-v9-capacity-v97-generation-native-json-core-functional-case.v1",
        "case": args.native_case, "head": args.expected_head, "status": "HOLD",
        "manifest_sha256": args.manifest_sha256, "positive_observations": [],
        "native_input_rejections": [], "actual_buffer_calls": [],
        "rust_mcp_exercised": False, "ordinary_worker_exercised": False,
        "generated_object_invocations": 0}
    error = None
    try:
        # These host references are prepared before selecting the private owners.
        document = owned_program()
        checked = verify_program(document)
        expected_errors = {}
        if args.native_case == "failures":
            for name, raw in failure_inputs():
                try:
                    _admit_raw_core_artifact(raw, reference(raw, name), "agent_candidate_import")
                except (HIAProgramRejected, HIAEditRejected) as refused:
                    expected_errors[name] = {"type": type(refused).__name__,
                        "code": getattr(refused, "code", "E_HIA_EDIT")}
                else:
                    raise AssertionError("invalid original refusal reference accepted: " + name)
        complete = original_complete() if args.native_case in ("complete", "borrowed-export") else None
        with policy.module_compiler_v9_generation_json_scope(args.manifest, args.manifest_sha256) as producer:
            report["native_json_installation"] = producer.json_composition.identity()
            policy.require(not any(name in os.environ for name in intake.JSON_SELECTORS)
                and set(producer.binding.selections) == {policy.core_install.core.SELECTOR},
                "private JSON owners became ambient selectors")
            report["json_environment_selectors"] = False
            if args.native_case == "words":
                words_case(producer, args, report, checked, document)
            elif args.native_case == "failures":
                failure_case(producer, args, report, checked, document, expected_errors)
            elif args.native_case == "buffer-boundaries":
                buffer_case(producer, args, report)
            else:
                checked, document, facts = complete
                report["complete_compiler"] = facts
                if args.native_case == "complete":
                    report["positive_observations"].append(admit_success(producer, checked.canonical_bytes,
                        checked.canonical_bytes, document, "agent_candidate_import", "complete", args.output))
                else:
                    borrowed = deepcopy(document)
                    borrowed["exports"] = ["f0"]
                    policy.require(borrowed["functions"] == document["functions"], "borrowed control removed bodies")
                    raw = policy.wire(borrowed)
                    save(args.output / "borrowed.input.json", raw)
                    try:
                        with forbid_payload_host(raw, raw, borrowed):
                            _admit_raw_core_artifact(raw, reference(raw, "borrowed"), "agent_candidate_import")
                    except HIAProgramRejected as refused:
                        policy.require(refused.code == "E_HIA_TYPE" and
                            str(refused) == "E_HIA_TYPE: public exports cannot carry resource descriptors",
                            "borrowed entry failed at another Core boundary")
                        policy.require(producer.json_owner._last_admission is None and
                            MODULE_CORE_JSON_INTAKE.get() is None, "borrowed refusal retained an admission")
                        report["borrowed_export_refusal"] = {"code": refused.code, "message": str(refused),
                            "prior_success_erased": True, "all_original_function_bodies_retained": True}
                    else:
                        raise AssertionError("borrowed full compiler entry admitted")
            producer.check_selection()
        policy.require(MODULE_CORE_JSON_OWNER.get() is None and MODULE_CORE_JSON_INTAKE.get() is None,
                       "private JSON scope leaked after ordinary exit")
        report["status"] = "ACTUAL_M3_NATIVE_JSON_CORE_CASE_PASS"
    except BaseException as failure:
        error = failure
        report["error"] = {"type": type(failure).__name__, "message": str(failure)}
        raise
    finally:
        final_error = None
        try:
            after, source_after, _ = source_identity(args.expected_head)
            report.update(source_checkout_after=after, source_unchanged=after == before and source_after == source_raw,
                source_map_sha256=policy.digest(source_raw),
                reconciled_successful_intakes=len(report["positive_observations"]),
                reconciled_direct_buffer_calls=len(report["actual_buffer_calls"]))
            policy.require(report["source_unchanged"], "private JSON native control source changed")
        except BaseException as failure:
            final_error = failure
            report.update(status="HOLD", source_unchanged=False,
                source_after_error={"type": type(failure).__name__, "message": str(failure)})
        save(args.output / "result.json", policy.wire(report))
        print(json.dumps({"status": report["status"], "case": args.native_case}, sort_keys=True), flush=True)
        if final_error is not None and error is None:
            raise final_error


def changed_package(files, value, name):
    files, value = deepcopy(files), deepcopy(value)
    if name == "release-claim":
        value["qualification"] = "release"
    elif name == "old-Core-profile":
        value["profile"] = policy.core_install.PROFILE
    elif name == "extra-file":
        value["files"]["unknown.bin"] = {"bytes": 1, "sha256": policy.digest(b"x")}
    elif name == "foreign-checkout":
        value["checkout"]["head"] = "0" * 40
    elif name == "missing-nine-field-custody":
        value["core_manifest_pin"]["identity"] = value["core_manifest_pin"]["identity"][:-1]
    elif name == "ambient-JSON-claim":
        descriptor = policy.decode(files["private-json-owners.json"])
        descriptor["json_environment_selectors"] = True
        files["private-json-owners.json"] = policy.wire(descriptor)
    elif name == "foreign-compiler":
        manifest = policy.decode(files["json-decode.manifest.json"])
        manifest["compiler_sha256"] = "0" * 64
        files["json-decode.manifest.json"] = policy.wire(manifest)
    elif name == "swapped-JSON-role":
        files["json-decode.image.bin"], files["json-canonical.image.bin"] = (
            files["json-canonical.image.bin"], files["json-decode.image.bin"])
    elif name == "current-source":
        source = policy.decode(files["json-source-map.json"])
        source["files"][policy.BUILDER]["sha256"] = "0" * 64
        files["json-source-map.json"] = policy.wire(source)
    elif name == "native-window":
        native = policy.decode(files["json-native.json"])
        native["observations"][1]["native_finished_ns"] = 0
        files["json-native.json"] = policy.wire(native)
    elif name == "full-output-tail":
        key = "owned-cfg-" + policy.CALLS["json_decode"] + "-output.bin"
        raw = bytearray(files[key])
        raw[-17] ^= 1
        files[key] = bytes(raw)
    elif name == "earlier-partial-success":
        native = policy.decode(files["json-native.json"])
        native["observations"] = native["observations"][:1]
        native["completed_native_calls"] = 1
        files["json-native.json"] = policy.wire(native)
    else:
        raise AssertionError(name)
    for key in files:
        value["files"][key] = {"bytes": len(files[key]), "sha256": policy.digest(files[key])}
    return files, value


def publish_copy(output, files, value):
    destination = output / "installation-files"
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, raw in files.items():
        save(destination / name, raw)
    path = destination / policy.MANIFEST_NAME
    raw = policy.wire(value)
    save(path, raw)
    return path, policy.digest(raw)


def run(args):
    before, source_raw, captures = source_identity(args.expected_head)
    selection = policy.ModuleV9GenerationJsonSelection(args.manifest, args.manifest_sha256)
    policy.require(selection.module_selection.checkout == before, "private JSON controls require original source root")
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    save(args.output / "source-before.json", source_raw)
    report = {"schema": "hepta.audit.current-v9-capacity-v97-generation-native-json-core-controls.v1", "status": "HOLD",
        "head": args.expected_head, "manifest_sha256": args.manifest_sha256, "source_checkout": before,
        "package_positives": [], "package_rejections": [], "native_cases": [],
        "scope": {"native_case_wall_seconds": 20, "cleanup_seconds": 3,
            "payload_host_json_parser_and_encoder_forbidden": True,
            "host_declaration_and_body_functions_forbidden": True, "json_environment_selectors": False,
            "rust_mcp_exercised": False, "ordinary_worker_exercised": False,
            "generated_object_invocations": 0, "copied_package_restores_physical_custody": False,
            "all_input_refinement_proved": False}}
    failure = None
    try:
        files = {name: module._read(args.manifest.parent / name,
            policy.LIMIT + 32 if name in policy.STORAGE_FILES else policy.LIMIT).raw for name in policy.FILES}
        value = deepcopy(selection.value)
        report["package_positives"].append({"name": "original-M3-JSON-Core-package", "identity": selection.identity()})
        path, pin = publish_copy(args.output / "same-bytes", files, value)
        copied = policy.ModuleV9GenerationJsonSelection(path, pin)
        policy.require(copied.sha256 == selection.sha256 and copied.core_path == selection.core_path
            and copied.core_selection.identity() == selection.core_selection.identity()
            and copied.identity()["private_json_owner_descriptor_sha256"] ==
                selection.identity()["private_json_owner_descriptor_sha256"],
            "copied package lost its exact original references")
        report["package_positives"].append({"name": "same-bytes-original-custody-retained", "identity": copied.identity()})
        for name in ("release-claim", "old-Core-profile", "extra-file", "foreign-checkout",
                "missing-nine-field-custody", "ambient-JSON-claim", "foreign-compiler", "swapped-JSON-role",
                "current-source", "native-window", "full-output-tail", "earlier-partial-success"):
            changed_files, changed_value = changed_package(files, value, name)
            path, pin = publish_copy(args.output / name, changed_files, changed_value)
            try:
                policy.ModuleV9GenerationJsonSelection(path, pin)
            except (ValueError, policy.SelfhostBuildRejected) as refused:
                report["package_rejections"].append({"name": name, "type": type(refused).__name__,
                    "code": getattr(refused, "code", None), "message": str(refused), "repinned_outer_sha256": pin})
            else:
                raise AssertionError("changed private JSON package accepted: " + name)
        for case in CASES:
            directory = args.output / ("native-" + case)
            directory.mkdir(mode=0o700)
            owner = run_owned([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                "--manifest", str(args.manifest), "--manifest-sha256", args.manifest_sha256,
                "--expected-head", args.expected_head, "--output", str(directory), "--native-case", case],
                cwd=ROOT, env=generation.CLEAN_ENV, stdout_path=directory / "stdout.raw",
                stderr_path=directory / "stderr.raw", receipt_path=directory / "owner.json",
                qualification_seconds=20, cleanup_seconds=3)
            row = {"case": case, "owner": owner, "directory": directory.name}
            report["native_cases"].append(row)
            policy.require(module.completed_owner(owner), "actual private JSON case missed its original owner: " + case)
            raw = module._read(directory / "result.json", policy.LIMIT).raw
            result = policy.decode(raw)
            policy.require(result.get("status") == "ACTUAL_M3_NATIVE_JSON_CORE_CASE_PASS"
                and result.get("head") == args.expected_head and result.get("case") == case
                and result.get("manifest_sha256") == args.manifest_sha256
                and result.get("source_map_sha256") == policy.digest(source_raw)
                and result.get("source_unchanged") is True
                and result.get("native_json_installation") == selection.identity(), "private JSON case result differs")
            row.update(result_sha256=policy.digest(raw), result=result)
        selection.check()
        policy.generation.check_snapshots([(item, module.SOURCE_FILE_LIMIT) for item in captures])
        report["status"] = "ACTUAL_CURRENT_M3_NATIVE_JSON_CORE_CONTROLS_PASS"
    except BaseException as error:
        failure = error
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        final_error = None
        try:
            after, source_after, _ = source_identity(args.expected_head)
            save(args.output / "source-after.json", source_after)
            report.update(source_checkout_after=after, source_unchanged=after == before and source_after == source_raw)
            policy.require(report["source_unchanged"], "private JSON control source changed before completion")
        except BaseException as error:
            final_error = error
            report.update(status="HOLD", source_unchanged=False,
                source_after_error={"type": type(error).__name__, "message": str(error)})
        save(args.output / "report.json", policy.wire(report))
        print(json.dumps({"status": report["status"], "package_positives": len(report["package_positives"]),
            "package_rejections": len(report["package_rejections"]), "native_cases": len(report["native_cases"])},
            sort_keys=True), flush=True)
        if final_error is not None and failure is None:
            raise final_error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native-case", choices=CASES)
    args = parser.parse_args()
    policy.require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
        and not any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ),
        "isolated no-site no-bytecode native controls without ambient selectors required")
    policy.require(generation.valid_digest(args.expected_head, 40)
        and generation.valid_digest(args.manifest_sha256, 64), "exact JSON control HEAD and manifest pin required")
    policy.require(args.manifest.is_absolute() and args.manifest.resolve(strict=True) == args.manifest,
        "canonical original JSON/Core manifest required")
    if args.native_case:
        policy.require(args.output.is_absolute() and args.output.resolve(strict=True) == args.output
            and args.output.is_dir() and ROOT not in args.output.parents,
            "original external native JSON control directory required")
        native_case(args)
    else:
        generation.validate_external_paths(ROOT, args.output)
        run(args)


if __name__ == "__main__":
    main()
