"""Pure data binding of separately recorded syntax and native projection results.

This module never imports the project or invokes a component.  In particular,
it does not rewrite the order of the two original observations.  Their complete
immutable Core bytes are the join; the frontend input is the native packet slice.
"""
import hashlib
import json
import struct


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def full_pin(row):
    return {key: row[key] for key in ("bytes", "sha256", "git_blob")}


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def validate_native_lineage(config, files, hia, partition, canonical_core):
    """Return the two actual native byte slices after complete fixed-data checks."""
    binding = config["native_lineage"]
    name = binding["case_name"]
    if name not in ("inline8724", "capacity8262") or set(files) != set(binding["files"]):
        raise ValueError("complete fixed native lineage inventory differs")
    for label, raw in files.items():
        if pin(raw) != full_pin(binding["files"][label]):
            raise ValueError("native lineage full byte pin differs: " + label)
    index = 0 if name == "inline8724" else 1
    syntax = json.loads(files["syntax.phase"])
    syntax_outer = json.loads(files["syntax.outer"])
    projection = json.loads(files["projection.phase"])
    projection_outer = json.loads(files["projection.outer"])
    for prefix, outer, phase, status in (
            ("syntax", syntax_outer, syntax, "WHOLE_HIA_NATIVE_SYNTAX_PASS"),
            ("projection", projection_outer, projection, "NATIVE_BUDGETED_PROJECTOR_TWO_INPUTS_PASS")):
        owner = json.loads(files[prefix + ".owner"])
        returned_owner = dict(outer["owner"])
        if (returned_owner.pop("receipt_sha256") != pin(files[prefix + ".owner"])["sha256"]
                or returned_owner.pop("supervisor_returncode") != 0 or returned_owner != owner
                or outer["status"] != status or phase["status"] != status
                or outer["phase_result"] != pin(files[prefix + ".phase"])
                or outer["whole_cold_qualified"] is not False
                or phase["whole_cold_qualified"] is not False
                or owner["returncode"] != 0 or owner["timed_out"] is not False
                or owner["qualification_seconds"] != 180 or owner["cleanup_seconds"] != 3
                or owner["exit_observed_before_deadline"] is not True
                or owner["cleanup"]["complete"] is not True
                or owner["cleanup"]["observed_echild"] is not True
                or owner["cleanup"]["remaining_direct_children"]
                or owner["cleanup"]["errors"]
                or outer["complete_input_bytes_and_physical_identity_unchanged"] is not True
                or phase["complete_input_bytes_and_physical_identity_unchanged"] is not True):
            raise ValueError("original bounded native observation differs: " + prefix)
    call = json.loads(files["syntax.call"])
    if (syntax["source_head"] != config["source_candidate"]
            or syntax["actual_complete_hia_text_to_core"] is not True
            or len(syntax["calls"]) != 2 or syntax["calls"][index] != call
            or call["label"] != ("01-inline8724-core" if index == 0 else "02-capacity8262-core")
            or call["argv"] != [binding["assembly_path"], "--agent-compact"]
            or call["image_path"] != binding["assembly_path"]
            or full_pin(call["image_before"]) != binding["assembly_pin"]
            or call["image_before"] != call["image_after"]
            or call["image_unchanged"] is not True
            or call["timeout_seconds"] != 30 or call["term_seconds"] != 3 or call["kill_seconds"] != 3
            or call["returncode"] != 0 or call["timed_out"] is not False
            or call["root_reaped"] is not True or call["group_present_after_cleanup"] is not False
            or call["observation_error"] or files["syntax.stderr"] != b""):
        raise ValueError("actual complete-HIA syntax invocation differs")
    for stream in ("stdin", "stdout", "stderr"):
        if call[stream] != pin(files["syntax." + stream]):
            raise ValueError("complete original syntax stream differs")
    product = syntax["products"][name]
    if (files["syntax.stdin"] != hia or files["syntax.stdout"] != canonical_core
            or product["hia"] != pin(hia) or product["core"] != pin(canonical_core)
            or product["full_core_bytes_equal_reference"] is not True
            or product["functions"] != config["expected_capacity"]["functions"]
            or product["ordinary_operations"] != config["expected_capacity"]["ordinary_operations"]):
        raise ValueError("complete actual syntax product differs from the current whole source")
    syntax_readback = json.loads(files["syntax.readback"])
    if (syntax_readback["passed"] is not True
            or syntax_readback["source_head"] != config["source_candidate"]
            or syntax_readback["phase_result"] != pin(files["syntax.phase"])
            or syntax_readback["outer_result"] != pin(files["syntax.outer"])
            or syntax_readback["original_calls"] != 2
            or syntax_readback["native_calls"] != 0 or syntax_readback["calls_repeated"] != 0
            or syntax_readback["complete_two_stdin_stdout_stderr_and_receipts_equal"] is not True
            or syntax_readback["whole_hia_text_to_core_full_bytes_equal"] is not True
            or syntax_readback["products"][name] != product):
        raise ValueError("independent complete syntax readback differs")
    process = json.loads(files["projection.process"])
    child = json.loads(files["projection.child"])
    captured = json.loads(files["projection.capture"])
    if (projection["completed_native_component_calls"] != 2 or len(projection["cases"]) != 2
            or projection["cases"][index] != process
            or process["success"] is not True or process["child_success"] is not True
            or process["completed_native_component_calls"] != 1
            or process["budget_seconds"] != 30 or process["term_seconds"] != 3 or process["kill_seconds"] != 3
            or process["returncode"] != 0 or process["timed_out"] is not False
            or process["root_reaped"] is not True or process["echild_after_reap"] is not True
            or process["group_absent_after_cleanup"] is not True
            or process["finally_errors"] or process["output_read_errors"]
            or full_pin(process["CHILD_RESULT.json"]) != pin(files["projection.child"])
            or any(process[key] is not True for key in
                   ("source_unchanged", "frozen_inputs_unchanged", "phase_inputs_unchanged"))
            or child["success"] is not True or child["case_name"] != name
            or child["native_component_calls"] != 1 or child["projector_api_call_attempted"] is not True
            or child["complete_module_requests_equal_reference"] is not True
            or child["complete_packet_equal_reference"] is not True
            or child["emitted_output_executed"] is not False
            or child["installed_entry_executed"] is not False or child["finally_errors"]
            or child["public_module_index"] != 0 or child["module_count"] != 2
            or child["output_profiles"] != ["elf", "flat"]):
        raise ValueError("complete original projector invocation differs")
    for row in child["retained_inputs"].values():
        if row["before"] != row["after"] or row["unchanged"] is not True:
            raise ValueError("original projector retained input changed")
    if (full_pin(child["retained_inputs"]["actual_normal_build_image"]["before"])
            != binding["projector_image_pin"]
            or projection["producer"]["products"]["flat"] != binding["projector_image_pin"]):
        raise ValueError("actual projector image/producer identity differs")
    for label, filename, capture_key in (
            ("projection.input", "source.before.bin", "source_before"),
            ("projection.after", "source.after.bin", "source_after"),
            ("projection.output", "output.after.bin", "output_after")):
        if (pin(files[label]) != captured[capture_key]
                or pin(files[label]) != full_pin(child["observation_files"][filename])):
            raise ValueError("complete projector observation buffer differs")
    packet = files["projection.packet"]
    if (files["projection.input"] != files["projection.after"]
            or len(files["projection.output"]) != 16 << 20
            or captured["status"] != len(packet)
            or files["projection.output"][:len(packet)] != packet
            or full_pin(child["packet_file"]) != pin(packet)
            or full_pin(child["observation_files"]["CAPTURE.json"]) != pin(files["projection.capture"])
            or captured["all_returned_buffer_bytes_retained"] is not True
            or captured["initial_output_fill"] != 0xA5 or captured["initial_workspace_fill"] != 0
            or captured["output_tail_is_decoder_scratch"] is not True):
        raise ValueError("actual full output and packet prefix differ")
    envelope = json.loads(files["projection.input"])
    if (set(envelope) != {"schema", "core", "partition", "public_entry"}
            or envelope["schema"] != "hepta.hia.native-budgeted-core-projection.v1"
            or envelope["public_entry"] != "f0"
            or wire(envelope["core"]) != canonical_core
            or envelope["partition"] != json.loads(partition)):
        raise ValueError("actual syntax Core does not equal the complete consumed projector Core")
    readback = json.loads(files["projection.readback"])
    if (readback["passed"] is not True or readback["source_commit"] != config["source_candidate"]
            or readback["phase_result"] != pin(files["projection.phase"])
            or readback["outer_result"] != pin(files["projection.outer"])
            or readback["actual_native_calls"] != 2 or readback["new_native_calls"] != 0
            or readback["product_calls_repeated"] != 0
            or readback["complete_current_source_and_frozen_physical_identity_equal"] is not True):
        raise ValueError("independent complete native projection readback differs")
    rr = readback["cases"][index]
    if (rr["name"] != name or rr["all_full_buffers_and_module_requests_read"] is not True
            or rr["child_result"] != pin(files["projection.child"])
            or rr["process"] != pin(files["projection.process"])
            or rr["capture"] != pin(files["projection.capture"])
            or rr["packet"] != pin(packet) or rr["input"] != pin(files["projection.input"])
            or rr["output"] != pin(files["projection.output"])
            or rr["workspace"] != captured["workspace"]):
        raise ValueError("full-buffer original readback case differs")
    if not 32 <= len(packet) <= 8 << 20 or struct.unpack_from("<8sQQQ", packet) != (b"HIANBP01", 1, 2, 0):
        raise ValueError("actual native module wire header differs")
    modules, at = [], 32
    for i in range(2):
        if at + 8 > len(packet):
            raise ValueError("truncated native module length")
        count = struct.unpack_from("<Q", packet, at)[0]
        at += 8
        if not 1 <= count <= 8 << 20 or count > len(packet) - at:
            raise ValueError("native module extent differs")
        raw = packet[at:at + count]
        at += count
        if (raw != files["projection.module" + str(i)]
                or pin(raw) != full_pin(child["request_files"][i]) or rr["requests"][i] != pin(raw)):
            raise ValueError("actual native packet module bytes differ")
        modules.append(raw)
    if at != len(packet):
        raise ValueError("native packet has unconsumed suffix")
    return {"case_name": name, "source_hia": pin(hia), "actual_syntax_core": pin(canonical_core),
            "partition": pin(partition), "actual_native_packet": pin(packet),
            "actual_native_module_requests": [pin(raw) for raw in modules],
            "syntax_original_result": pin(files["syntax.phase"]),
            "projection_original_result": pin(files["projection.phase"]),
            "syntax_full_bytes_equal_embedded_projector_core": True,
            "artifact_join": "complete immutable byte identity between separately recorded original processes",
            "original_process_order_rewritten": False,
            "hosted_complete_core_body_admission_required": True,
            "host_reference_used_as_frontend_input": False,
            "additional_native_calls_during_lineage_check": 0,
            "normal_component_production": False, "whole_cold_qualified": False}, tuple(modules)
