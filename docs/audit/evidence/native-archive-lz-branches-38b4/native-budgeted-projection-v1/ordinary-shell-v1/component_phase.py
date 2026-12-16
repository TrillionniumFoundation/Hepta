"""One valid whole-Core request through the explicit native projector ABI."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import struct
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import capture, error_record, parse_json, pin, require_pin, save_json, save_raw

INPUTS_PIN = {'bytes': 256565, 'sha256': '4e77c992600289e0e1def6500483923a3c27d562bc248c09a3dfe77fe2bf43c2', 'git_blob': 'c255ea821c330c9cb0d62ef89fedcdcc6c264209'}


def no_ambient_selection():
    from hepta import hia_native_helpers as helpers
    from hepta import hia_default_native_pin as default_pin
    from hepta.hia_program import _VERIFIED_ADMISSION
    return (default_pin.RELEASE_PIN is None and not helpers.native_helpers_scope_active()
            and _VERIFIED_ADMISSION.get() is None
            and not any(key.startswith("HEPTA_HIA_") for key in os.environ))


def preserve_capture(out, observed, errors):
    """Retain complete returned bytes before interpreting a status or packet."""
    rows = {}
    for name, raw in (("source.before.bin", observed.source_before),
                      ("source.after.bin", observed.source_after),
                      ("output.after.bin", observed.output_after)):
        try:
            rows[name] = save_raw(out / name, raw)
        except BaseException as error:
            errors[name] = error_record(error)
    workspace = observed.workspace_after
    parts = []
    # The original custody helper retains its 64 MiB per-file bound. Every
    # workspace byte is kept in contiguous <=32 MiB pieces, without sampling.
    for offset in range(0, len(workspace), 32 << 20):
        name = "workspace.after.part%02d.bin" % len(parts)
        raw = workspace[offset:offset + (32 << 20)]
        item = {"name": name, "offset": offset, **pin(raw)}
        try:
            rows[name] = save_raw(out / name, raw)
        except BaseException as error:
            errors[name] = error_record(error)
        parts.append(item)
    record = {"status": observed.status, "workspace": pin(workspace),
              "workspace_parts": parts, "source_before": pin(observed.source_before),
              "source_after": pin(observed.source_after), "output_after": pin(observed.output_after),
              "initial_output_fill": 165, "initial_workspace_fill": 0,
              "output_tail_is_decoder_scratch": True, "output_tail_unchanged_asserted": False,
              "all_returned_buffer_bytes_retained": not errors}
    try:
        rows["CAPTURE.json"] = save_json(out / "CAPTURE.json", record)
    except BaseException as error:
        errors["CAPTURE.json"] = error_record(error)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("compile",))
    parser.add_argument("out", type=Path)
    parser.add_argument("spec_sha256")
    args = parser.parse_args()
    out = args.out.absolute()
    result = {"schema": "hepta.native-budgeted-projector.ordinary-phase.v1", "phase": args.phase,
              "carrier_phase_label": "compile", "actual_component": "native whole-Core projector",
              "success": False, "native_component_calls": 0, "target_executed": None,
              "compiler_api_call_attempted": False, "projector_api_call_attempted": False,
              "emitted_output_executed": False, "installed_entry_executed": False,
              "normal_component_production": False, "whole_cold_qualified": False,
              "whole_compiler_refinement_proved": False, "machine_code_safety_proved": False,
              "executed_python_code_attested": False}
    retained, errors = {}, {}
    observed = component = None
    started = time.monotonic_ns()

    def read_bound(label, row):
        path = Path(row["path"])
        raw, before = capture(path)
        require_pin(raw, row)
        retained[label] = {"path": str(path), "before": before}
        return raw

    try:
        if INPUTS_PIN is None:
            raise ValueError("unbound ordinary projector configuration")
        config_raw = read_bound("configuration", {"path": str(HERE / "INPUTS.json"), **INPUTS_PIN})
        config = parse_json(config_raw)
        spec_raw, spec_before = capture(out / "SPEC.json")
        retained["spec"] = {"path": str(out / "SPEC.json"), "before": spec_before}
        if hashlib.sha256(spec_raw).hexdigest() != args.spec_sha256:
            raise ValueError("the complete phase specification changed")
        spec = parse_json(spec_raw)
        if spec["phase"] != "compile" or spec["inputs_pin"] != INPUTS_PIN:
            raise ValueError("explicit ordinary phase binding differs")
        name = spec["case_name"]
        case = config["cases"][name]
        if (spec["input"] != case["input"] or spec["payload"] != config["build"]["flat"]
                or spec["reference"] != case["expected_packet"]):
            raise ValueError("phase input, actual image or complete reference binding differs")
        source = Path(config["source_root"])
        sys.path.insert(0, str(source))
        result["no_ambient_selection_before"] = no_ambient_selection()
        if not result["no_ambient_selection_before"]:
            raise ValueError("ambient image selection or admission is active")
        wire = read_bound("input", case["input"])
        image = read_bound("actual_normal_build_image", config["build"]["flat"])
        expected = read_bound("expected_complete_packet", case["expected_packet"])
        expected_requests = tuple(read_bound("expected_module_%d" % i, row)
                                  for i, row in enumerate(case["modules"]))
        admission = parse_json(read_bound("whole_core_admission", spec["observations"]["source_admission"]))
        expected_inputs = {key: {k: case[key][k] for k in ("bytes", "sha256", "git_blob")}
                           for key in ("input", "core", "partition", "original_requests", "expected_packet")}
        if (admission["status"] != "HOST_COMPLETE_CORE_AND_BODY_ADMISSION_PASS"
                or admission["case_name"] != name or admission["input_pins"] != expected_inputs
                or admission["complete_requests_equal_original"] is not True
                or admission["all_functions_body_resource_ssa_checked"] is not True
                or admission["host_projection_used_as_native_input"] is not False):
            raise ValueError("upstream complete admission receipt is not bound to this full input")
        build = parse_json(read_bound("actual_normal_build_receipt", config["build"]["phase_result"]))
        if (build["status"] != "NATIVE_BUDGETED_PROJECTOR_BUILD_PASS"
                or build["products"]["flat"] != {k: config["build"]["flat"][k] for k in ("bytes", "sha256", "git_blob")}):
            raise ValueError("the actual normal build did not produce the supplied image")
        from hepta.hia_native_budgeted_core_projector import NativeBudgetedCoreProjector
        component = NativeBudgetedCoreProjector(image, config["build"]["flat"]["sha256"])
        save_json(out / "CALL_STARTED.json", {
            "case_name": name, "input": pin(wire), "image": pin(image),
            "actual_component": "native whole-Core projector", "installed_entry_requested": False,
            "declared_native_calls": 1, "whole_admission": pin(json.dumps(admission, sort_keys=True).encode())})
        result["compiler_api_call_attempted"] = True
        result["projector_api_call_attempted"] = True
        observed = component.capture(wire)
        result["native_component_calls"] = 1
        result["target_executed"] = True
        result["observation_files"] = preserve_capture(out, observed, errors)
        if errors:
            raise ValueError("complete returned buffer preservation failed")
        packet = observed.packet_bytes()
        decoded = observed.decode()
        if observed.source_before != wire or observed.source_after != wire:
            raise ValueError("the full original request changed")
        if (packet != expected or decoded.requests != expected_requests
                or decoded.public_module_index != case["public_module_index"]
                or list(decoded.output_profiles) != case["output_profiles"]):
            raise ValueError("complete native requests differ from the retained whole-input reference")
        if (len(observed.workspace_after) != 75874440 or len(observed.output_after) != 16 << 20
                or struct.unpack_from("<Q", observed.workspace_after, 48)[0] != 0
                or struct.unpack_from("<Q", observed.workspace_after, 56)[0] != len(packet)):
            raise ValueError("the complete workspace extent or packet status differs")
        result["packet_file"] = save_raw(out / "packet.bin", packet)
        result["request_files"] = [save_raw(out / ("module%02d.json" % i), raw)
                                   for i, raw in enumerate(decoded.requests)]
        result["case_name"] = name
        result["complete_packet_equal_reference"] = True
        result["complete_module_requests_equal_reference"] = True
        result["module_count"] = decoded.module_count
        result["public_module_index"] = decoded.public_module_index
        result["output_profiles"] = list(decoded.output_profiles)
        result["full_buffer_observation_is_not_general_semantic_proof"] = True
        result["mapping_lifetime"] = "existing NativeHiaJsonImage mapping retained until child exit"
        result["success"] = True
    except BaseException as error:
        result["first_exception"] = {**error_record(error), "traceback": traceback.format_exc()}
    finally:
        if not result["projector_api_call_attempted"]:
            result["target_executed"] = False
        for label, row in retained.items():
            try:
                _, after = capture(Path(row["path"]))
                row["after"] = after
                row["unchanged"] = row["before"] == after
                if not row["unchanged"]:
                    errors[label] = {"type": "InputChanged", "message": row["path"]}
            except BaseException as error:
                errors[label] = error_record(error)
        if result.get("no_ambient_selection_before"):
            try:
                result["no_ambient_selection_after"] = no_ambient_selection()
                if not result["no_ambient_selection_after"]:
                    raise ValueError("ambient image selection or admission state changed")
            except BaseException as error:
                errors["ambient_selection_after"] = error_record(error)
        result["retained_inputs"] = retained
        result["finally_errors"] = errors
        result["elapsed_ns"] = time.monotonic_ns() - started
        result["success"] = bool(result["success"] and "first_exception" not in result and not errors)
        try:
            save_json(out / "CHILD_RESULT.json", result)
        except BaseException as error:
            result["success"] = False
            print(json.dumps({"unwritten_child_result": result, "write_error": error_record(error)}, sort_keys=True))
        print(json.dumps({key: result.get(key) for key in ("case_name", "success", "native_component_calls",
              "target_executed", "first_exception", "finally_errors")}, sort_keys=True))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
