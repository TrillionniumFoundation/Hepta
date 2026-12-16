"""Explicit 128-function private-header target through the normal five-call carrier.

The carrier is built by the unchanged current-Core CLI from completed same-source
native-v2 cold publications. This entry requires the separate 1919-source
authority. It never executes the produced compiler or substitutes an audit
module-build record for normal COMPONENT_PRODUCTION/HIANAM provenance.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from hepta import hia_private_header_core_contract as contract
from tools import hia_private_header_core_pipeline_native_profile as profile
from tools.hia_private_header_core_build_phase import object_tables
from tools.hia_current_core_pipeline import (
    Files, ENV, NATIVE_SECONDS, wire, checked_path, require, require_pin,
    no_ambient_selection, select_carrier, canonical_wire, parse_json, pin,
    save_raw, save_json, result_reader_sources, checked_loaded_sources,
    successful_owner,
)

SCHEMA = "hepta.hia.private-header-core-component-cli.v1"


def selected_target_sources(files, selected):
    """Capture physical target sources inside the actual admitted native domain."""
    captured, primary = profile.ndu.Capture(ROOT), None
    try:
        authority = profile.selected_authority(captured)
        paths = profile.component.parse_native_source_authority(authority)
        require(len(paths) == 1919 and set(paths) == set(selected._sources),
                "complete admitted publication domain is not this 1919-source profile")
        require(profile.HEADER == contract.CURRENT_SOURCE["path"],
                "private-header authority and compiler contract differ")
        result = {}
        for expected in (contract.CURRENT_SOURCE, contract.PREDECESSOR_SOURCE):
            name = expected["path"]
            raw = files.read(ROOT / name, 1 << 20)
            require_pin(raw, expected)
            require(name in paths and selected._sources.get(name) == pin(raw)["sha256"],
                    "target or predecessor HIA is absent from actual cold authority")
            result[name] = raw
        return result
    except BaseException as error:
        primary = error
        raise
    finally:
        profile.component.final_check(captured, primary)


def target_request_data(source, previous):
    """Use the complete real 128-function admission, inverse and request author."""
    projected = contract.project_private_header_compiler_core(source, previous)
    requests_raw = contract.prepare_private_header_core_object_requests(
        source, previous, projected.projection_bytes)
    requests = parse_json(requests_raw)
    modules = requests["module_requests"]
    core = parse_json(projected.canonical_core)
    signatures = requests["actual_signatures"]
    require(requests["schema"] == contract.REQUEST_SCHEMA
            and requests["source_profile"] == contract.CURRENT_PROFILE
            and requests["source"] == contract.CURRENT_SOURCE
            and requests["predecessor_source"] == contract.PREDECESSOR_SOURCE
            and requests["whole_core_admitted"] is True
            and requests["all_128_private_header_functions_projected_once"] is True
            and requests["old_profile_qualification_inherited"] is False
            and len(requests["core_relations"]) == len(core["functions"]) == 128
            and set(signatures) == {"f" + str(i) for i in range(128)}
            and len(modules) == 2
            and [row["module_index"] for row in modules] == [0, 1]
            and [row["public_roots"] for row in modules] == [["f0"], []]
            and [row["output_profile"] for row in modules] == ["elf", "flat"],
            "complete private-header request/profile order differs")
    require(signatures["f0"]["params"] == ["readbuf", "mutbuf", "mutbuf"]
            and signatures["f0"]["returns"] == ["u32"]
            and signatures["f127"]["params"] == ["mutbuf", "u64"]
            and signatures["f127"]["returns"] == ["u64"]
            and "return_loans" not in signatures["f127"],
            "actual public-root or private-helper ABI differs")
    definitions = [len(row["json_input"]["core"]["functions"]) for row in modules]
    imports = [len(row["json_input"]["imports"]) for row in modules]
    require(definitions == [64, 64] and imports == [53, 0]
            and all(a + b <= 128 for a, b in zip(definitions, imports, strict=True)),
            "actual 64/64 definitions or 53/0 import capacity differs")
    indices = [i for row in modules for i in row["source_function_indices"]]
    require(len(indices) == 128 and sorted(indices) == list(range(128)),
            "actual module indices do not cover the entire source exactly once")
    external = []
    for row in modules:
        selected = {core["functions"][i]["name"] for i in row["source_function_indices"]}
        external.append(sum(
            op["op"] == "call" and op["attrs"]["function"] not in selected
            for i in row["source_function_indices"] for block in core["functions"][i]["blocks"]
            for op in block["ops"]))
    inverse = requests["inverse_core_relation"]
    require(external == [1116, 0] and inverse["complete_canonical_inverse_equal"] is True
            and len(inverse["retargeted_call_sites"]) == 179,
            "complete private-header inverse or external-call inventory differs")
    raws = tuple(canonical_wire(row["json_input"]) for row in modules)
    for row, raw in zip(modules, raws, strict=True):
        require_pin(raw, row["json_input_pin"])
    packet = wire.request_frame(*raws)
    shape = {
        "functions": 128, "definitions": definitions, "imports": imports,
        "external_call_relocations_expected": external,
        "private_helper": signatures["f127"], "public_root": signatures["f0"],
        "retargeted_calls": len(inverse["retargeted_call_sites"]),
        "call_contract": requests["call_contract"],
        "old_127_qualification_inherited": False,
        "machine_refinement_proved": False, "target_executed": False,
    }
    return projected, requests_raw, requests, raws, packet, shape


def target_object_tables(decoded, shape):
    """Record actual whole ELF tables; source counts are not a code proof."""
    tables = {name: object_tables(decoded["segments"][name])
              for name in ("object0", "object1")}
    actual = [sum(len(table["entries"]) for table in tables[name]["relocation_tables"])
              for name in ("object0", "object1")]
    require(actual == shape["external_call_relocations_expected"],
            "actual complete object relocation inventory differs")
    return {"tables": tables, "relocation_counts": actual,
            "machine_refinement_proved": False, "target_executed": False}


def compile_current(manifest, expected_sha, output):
    """Call the real carrier once for this 128-function target; never execute it."""
    from tools.hia_native_prepare_process import capture as run_owned
    files, selected = Files(), None
    source_inputs = None
    target_sources = None
    out = checked_path(output)
    require(not out.is_relative_to(ROOT), "pipeline results must be outside the source tree")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "action": "compile-current", "success": False,
              "native_pipeline_started": False, "native_pipeline_terminal": False,
              "produced_target_executed": False, "installed_worker_qualified": False,
              "whole_compiler_qualified": False, "executed_python_code_attested": False,
              "source_profile": contract.CURRENT_PROFILE, "native_source_profile": profile.PROFILE,
              "normal_component_production_claimed": False,
              "component_source_domain": "same-source native-v2 cold raw-flat publications"}
    try:
        no_ambient_selection()
        files.read(Path(sys.executable).resolve(strict=True), 64 << 20)
        selected, executable, carrier = select_carrier(manifest, expected_sha, files)
        target_sources = selected_target_sources(files, selected)
        source = target_sources[contract.CURRENT_SOURCE["path"]]
        previous = target_sources[contract.PREDECESSOR_SOURCE["path"]]
        projection, requests_raw, requests, raws, packet, shape = target_request_data(source, previous)
        save_raw(out / "whole-predecessor.hepta", previous)
        save_json(out / "TARGET_SHAPE.json", shape)
        save_raw(out / "whole-source.hepta", source)
        save_raw(out / "projection.json", projection.projection_bytes)
        save_raw(out / "complete.core.json", projection.canonical_core)
        save_raw(out / "requests.json", requests_raw)
        for index, raw in enumerate(raws):
            save_raw(out / ("module" + str(index) + ".json"), raw)
        source_inputs = result_reader_sources(files)
        report["source_custody"] = selected._cold.capture_custody(
            {**source_inputs, **target_sources}, root=ROOT)
        selected.check(); files.check()
        report["native_pipeline_started"] = True
        save_json(out / "CALL_STARTED.json", {"carrier_pin": pin(carrier), "input_pin": pin(packet),
                  "command": [str(executable)], "seconds": NATIVE_SECONDS})
        process, owner = run_owned([str(executable)], cwd=out, env=ENV, output=out,
                                   label="pipeline", raw=packet, timeout=NATIVE_SECONDS)
        report["owner"] = owner
        report["returncode"] = process.returncode
        report["stdout_pin"] = pin(process.stdout); report["stderr_pin"] = pin(process.stderr)
        report["native_pipeline_terminal"] = (
            owner.get("status") in ("OWNED_PROCESS_COMPLETED", "QUALIFICATION_FAILED")
            and owner.get("cleanup", {}).get("complete") is True
            and owner.get("cleanup", {}).get("observed_echild") is True)
        require(owner.get("preparation_completed") is True and process.returncode == 0 and not process.stderr,
                "native pipeline did not finish successfully; original terminal/UNKNOWN retained without replay")
        successful_owner(files, out, "pipeline", [str(executable)], input_raw=packet)
        decoded = wire.result_data(process.stdout, expected_request=packet)
        require(decoded["exit_status"] == 0, "native five-call carrier reported refusal")
        tables = target_object_tables(decoded, shape)
        save_json(out / "OBJECT_TABLES.json", tables)
        for name, raw in decoded["segments"].items():
            save_raw(out / (name + ".bin"), raw)
        save_raw(out / "linked-image.elf", decoded["image"])
        save_raw(out / "descriptor.bin", decoded["descriptor"])
        report.update(success=True, calls=decoded["calls"], segment_pins=decoded["segment_pins"],
                      image_pin=pin(decoded["image"]), descriptor_pin=pin(decoded["descriptor"]),
                      binding=decoded["binding"], publication_identity=selected.identity,
                      actual_component_call_count=5, target_os_entry="trap; not called",
                      target_shape=shape, actual_relocation_counts=tables["relocation_counts"],
                      old_127_qualification_inherited=False)
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        errors = []
        for label, check in (("files", files.check), ("ambient", no_ambient_selection),
                             ("publication", None if selected is None else selected.check)):
            if check is not None:
                try:
                    check()
                except BaseException as error:
                    errors.append({"scope": label, "type": type(error).__name__, "message": str(error)})
        if selected is not None and source_inputs is not None:
            try:
                final_sources = checked_loaded_sources(files, source_inputs)
                final_targets = selected_target_sources(files, selected)
                require(final_targets == target_sources, "complete target source capture changed")
                report["source_custody_after"] = selected._cold.capture_custody(
                    {**final_sources, **final_targets}, root=ROOT)
                files.check()
            except BaseException as error:
                errors.append({"scope": "source-custody", "type": type(error).__name__, "message": str(error)})
        report["finally_errors"] = errors
        if errors:
            report["success"] = False
        report["captured_inputs"] = files.rows()
        save_json(out / "RESULT.json", report)
    return 0 if report["success"] else 1



def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    selected = sub.add_parser("compile-current")
    selected.add_argument("--manifest", required=True)
    selected.add_argument("--manifest-sha256", required=True)
    selected.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    return compile_current(args.manifest, args.manifest_sha256, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
