"""Complete hosted admission for the explicit native two-module pipeline.

This module validates the original whole Core, every resource/ABI body rule,
and the complete partition with the retained generic contract. Its JSON is a
comparison oracle. Only the supplied native projector packet becomes input
to the native frontend/object/linker carrier. No code is mapped or executed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json

from . import hia_generic_budgeted_core_contract as generic
from . import hia_current_core_pipeline_protocol as carrier
from .hia_native_budgeted_projection_wire import decode_native_budgeted_projection_wire

PROFILE = "hepta.hia.native-two-module-source-pipeline.v1"
PROJECTOR_PROFILE = "hepta.hia.native-budgeted-core-projection.v1"
PUBLIC_ENTRY = "f0"


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True, slots=True)
class AdmittedNativePipelineInput:
    """Full original inputs and hosted comparison data, never native evidence."""

    original_core: bytes = field(repr=False)
    original_partition: bytes = field(repr=False)
    canonical_core: bytes = field(repr=False)
    projection: bytes = field(repr=False)
    requests_record: bytes = field(repr=False)
    projector_input: bytes = field(repr=False)
    expected_requests: tuple[bytes, bytes] = field(repr=False)
    shape: dict = field(repr=False)


def admit_native_pipeline_input(core_raw: bytes, partition_raw: bytes) -> AdmittedNativePipelineInput:
    """Retain all whole-Core and object-ABI checks before native projection."""
    checked = generic.project_generic_budgeted_core(
        core_raw, partition_raw, PUBLIC_ENTRY, input_kind="linked-core")
    record_raw = generic.prepare_generic_budgeted_core_requests(
        core_raw, partition_raw, PUBLIC_ENTRY, checked.projection_bytes,
        input_kind="linked-core")
    record = json.loads(record_raw)
    modules = record["module_requests"]
    _require(record["schema"] == generic.REQUEST_SCHEMA
             and record["source_profile"] == generic.PROFILE
             and record["whole_core_admitted"] is True
             and record["all_source_functions_projected_once"] is True
             and record["old_profile_qualification_inherited"] is False,
             "complete retained Core and ABI admission did not succeed")
    # This is the existing five-call carrier's exact domain. The generic
    # projection contract itself continues to support its original wider domain.
    _require(len(modules) == 2 and [m["module_index"] for m in modules] == [0, 1]
             and [m["public_roots"] for m in modules] == [[PUBLIC_ENTRY], []]
             and [m["output_profile"] for m in modules] == ["elf", "flat"],
             "the retained carrier requires two modules with public f0 in module zero")
    core = json.loads(checked.canonical_core)
    partition = generic.projection._partition(partition_raw)
    request = _wire({"schema": PROJECTOR_PROFILE, "core": core,
                     "partition": partition, "public_entry": PUBLIC_ENTRY})
    _require(0 < len(request) <= 8 << 20, "complete projector input exceeds its unchanged bound")
    expected = tuple(_wire(m["json_input"]) for m in modules)
    # Check the original carrier envelope capacity without using it as output.
    carrier.request_frame(*expected)
    functions = core["functions"]
    external = []
    for module in modules:
        indices = module["source_function_indices"]
        names = {functions[i]["name"] for i in indices}
        external.append(sum(
            op["op"] == "call" and op["attrs"]["function"] not in names
            for i in indices for block in functions[i]["blocks"] for op in block["ops"]))
    shape = {
        "functions": len(functions),
        "ordinary_operations": sum(len(b["ops"]) for f in functions for b in f["blocks"]),
        "definitions": [len(m["json_input"]["core"]["functions"]) for m in modules],
        "imports": [len(m["json_input"]["imports"]) for m in modules],
        "external_call_relocations_expected": external,
        "public_entry": PUBLIC_ENTRY, "public_module_index": 0,
        "call_contract": record["call_contract"], "limits": record["limits"],
        "whole_core_body_admission": "hosted", "object_abi_resource_admission": "hosted",
        "native_projector_semantic_verifier_claimed": False,
        "target_executed": False, "whole_compiler_qualified": False,
    }
    return AdmittedNativePipelineInput(core_raw, partition_raw, checked.canonical_core,
        checked.projection_bytes, record_raw, request, expected, shape)


def admit_actual_projector_packet(admitted: AdmittedNativePipelineInput, raw: bytes):
    """Return actual packet slices only after a complete byte comparison."""
    _require(type(admitted) is AdmittedNativePipelineInput,
             "the complete original-Core admission record is required")
    decoded = decode_native_budgeted_projection_wire(raw)
    _require(decoded.module_count == 2 and decoded.public_module_index == 0
             and decoded.output_profiles == ("elf", "flat"),
             "actual native packet is outside the retained carrier domain")
    _require(decoded.requests == admitted.expected_requests,
             "actual native requests differ from complete whole-Core and ABI admission")
    # These are decoded slices of raw, never admitted.expected_requests.
    return decoded.requests, carrier.request_frame(*decoded.requests)
