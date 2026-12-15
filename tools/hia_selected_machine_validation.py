"""Bind the fixed selected certificate to supplied final x86 ELF semantics.

The existing Formal gate can exercise this explicit helper; it grants no
execution authority or general-program CLI. It regenerates the existing
closed mapping, never parses Lean to infer an
instruction, and adds one query to the original Safe Core deadline. A result
is evidence from the identified Python/Z3 models, not a Lean or ISA theorem,
a loaded-image check, or permission to execute the supplied bytes.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import time

from hepta import hia_safe_core as safe

SCHEMA = "hepta.hia.selected-certificate-final-image.v1"
SOURCE_BYTES = 1017
SOURCE_SHA256 = "e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377"
CORE_SHA256 = safe._SELECTED_CERTIFICATE_CORE_SHA256
MAPPING_BYTES = 65536


def _require(condition, message):
    if not condition:
        raise safe.SafeCoreRejected(message)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "selected mapping contains a repeated JSON member")
        result[key] = value
    return result


def _no_number(value):
    raise ValueError("selected mapping contains a noninteger JSON number")


def _prepare(source, mapping_bytes, exporter):
    _require(type(source) is bytes and len(source) == SOURCE_BYTES
             and sha256(source).hexdigest() == SOURCE_SHA256,
             "selected bridge requires the exact original v6 source bytes")
    _require(type(mapping_bytes) is bytes and 0 < len(mapping_bytes) <= MAPPING_BYTES,
             "selected mapping requires complete bounded immutable JSON bytes")
    try:
        supplied = json.loads(mapping_bytes.decode("utf-8"), object_pairs_hook=_pairs,
                              parse_float=_no_number, parse_constant=_no_number)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise safe.SafeCoreRejected("selected mapping JSON was rejected") from error
    checked, lean, expected = exporter.export_program(source)
    _require(type(supplied) is dict and _canonical(supplied) == _canonical(expected),
             "selected mapping differs from the current actual Core export")
    _require(checked.input_sha256 == checked.sha256 == CORE_SHA256
             and expected["input_registers"] == [0, 1]
             and len(expected["instructions"]) == 4,
             "selected Core or register inventory differs")
    metadata = expected["ssa_certificate"]
    _require(metadata["preparation_only"] is True
             and metadata["combined_lean_sha256"] == sha256(lean.encode("utf-8")).hexdigest()
             and metadata["python_exporter_refinement_proved"] is False
             and metadata["llvm_or_native_refinement_proved"] is False,
             "selected rendered input identity or claim boundary differs")
    operations = []
    for index, row in enumerate(expected["instructions"]):
        operation = row["hia_operation"]
        _require(type(row["operation_index"]) is int and row["operation_index"] == index
                 and type(row["result_register"]) is int and row["result_register"] == index + 2,
                 "selected register append positions differ")
        if operation["op"] == "const":
            _require(row["operand_registers"] == [], "selected literal has operands")
            operations.append(("literal", operation["attrs"]["value"]))
        else:
            _require(operation["op"] in {"int.add.wrap", "int.sub.wrap"}
                     and len(row["operand_registers"]) == 2
                     and all(type(slot) is int and 0 <= slot < index + 2
                             for slot in row["operand_registers"]),
                     "selected binary operands differ")
            operations.append(("add" if operation["op"] == "int.add.wrap" else "sub",
                               *row["operand_registers"]))
    certificate = (tuple(operations), expected["result_register"])
    _require(type(certificate[1]) is int and 0 <= certificate[1] < 6,
             "selected result register differs")
    return checked, lean, expected, certificate


def _identity(exporter):
    identity = exporter._source_identity()
    identity["tools/hia_selected_machine_validation.py"] = sha256(
        Path(__file__).read_bytes()).hexdigest()
    return identity


def _accept(validation, checked, object_bytes, final_bytes, certificate):
    _require(type(validation) is dict and validation.get("schema") == safe.SCHEMA
             and validation.get("profile") == safe.ARTIFACT_PROFILE
             and validation.get("ok") is True and validation.get("complete") is True
             and validation.get("status") == "smt_validated",
             "selected machine validation has no complete positive terminal result")
    subject = validation.get("subject", {})
    _require(subject.get("input_sha256") == checked.input_sha256 == CORE_SHA256
             and subject.get("core_sha256") == checked.sha256
             and subject.get("entry_symbol") == "add_with_cancelled_bias"
             and subject.get("object_sha256") == sha256(object_bytes).hexdigest()
             and subject.get("final_image_sha256") == sha256(final_bytes).hexdigest()
             and subject.get("foreign_buffer_exports") == [],
             "selected final-image result belongs to different bytes or ABI")
    rows = validation.get("obligations")
    _require(type(rows) is list and len(rows) == len(safe.ARTIFACT_OBLIGATIONS)
             and all(type(row) is dict for row in rows)
             and tuple((row.get("name"), row.get("expected")) for row in rows)
                 == safe.ARTIFACT_OBLIGATIONS
             and all(row.get("result") == row["expected"] for row in rows),
             "the original five Safe Core obligations were not all established")
    bridge = validation.get("selected_register_certificate", {})
    obligation = bridge.get("obligation")
    _require(bridge.get("input_sha256") == checked.input_sha256 == CORE_SHA256
             and bridge.get("core_sha256") == checked.sha256
             and type(bridge.get("instruction_count")) is int and bridge["instruction_count"] == 4
             and type(bridge.get("result_register")) is int and bridge["result_register"] == certificate[1]
             and bridge.get("register_certificate_sha256") == sha256(_canonical(certificate)).hexdigest()
             and bridge.get("complete") is True
             and bridge.get("machine_model_equivalence_established") is True
             and bridge.get("lean_kernel_result_consumed") is False
             and bridge.get("isa_refinement_proved") is False
             and bridge.get("execution_authority") is False
             and type(obligation) is dict
             and obligation.get("name") == safe._SELECTED_CERTIFICATE_OBLIGATION
             and obligation.get("expected") == obligation.get("result") == "unsat",
             "the selected register-to-final-image query was not established")


def validate_selected_certificate_artifact(source, mapping_bytes, object_bytes, final_bytes, *,
                                           timeout_ms=15000, query_directory=None):
    """Check the fixed v6 input and its actual certificate against final ELF bytes.

    All preparation, source identity reads, the original five SMT obligations,
    the additional query, and final acceptance share this one absolute deadline.
    Nothing is loaded or invoked. The caller must separately consume the actual
    Formal result for the identical combined_lean_sha256 before composing claims.
    """
    _require(type(timeout_ms) is int and 100 <= timeout_ms <= 60000,
             "timeout must be 100..60000 milliseconds")
    started = time.monotonic()
    deadline = started + timeout_ms / 1000

    def check_time():
        _require(time.monotonic() < deadline,
                 "selected bridge deadline exhausted; no completed result")

    check_time()
    from tools import qualify_hia_selected_formal as exporter
    check_time()
    before = _identity(exporter)
    check_time()
    checked, lean, mapping, certificate = _prepare(source, mapping_bytes, exporter)
    check_time()
    _require(type(object_bytes) is bytes and type(final_bytes) is bytes,
             "selected object and final image must be immutable bytes")
    validation = safe._validate_safe_core_artifact(
        checked, object_bytes, final_bytes, timeout_ms=timeout_ms,
        query_directory=query_directory, _selected_certificate=certificate,
        _deadline=deadline)
    check_time()
    _accept(validation, checked, object_bytes, final_bytes, certificate)
    after = _identity(exporter)
    _require(before == after, "selected export or bridge source changed during validation")
    check_time()
    result = {
        "schema": SCHEMA, "status": "smt_validated_not_executed", "ok": True,
        "source_sha256": SOURCE_SHA256, "input_sha256": checked.input_sha256,
        "core_sha256": checked.sha256,
        "mapping_sha256": sha256(mapping_bytes).hexdigest(),
        "canonical_mapping_sha256": sha256(_canonical(mapping)).hexdigest(),
        "certificate_data_sha256": mapping["ssa_certificate"]["data_sha256"],
        "register_certificate_sha256": sha256(_canonical(certificate)).hexdigest(),
        "combined_lean_sha256": sha256(lean.encode("utf-8")).hexdigest(),
        "register_certificate": {"input_registers": [0, 1],
                                 "operations": [list(row) for row in certificate[0]],
                                 "result_register": certificate[1]},
        "source_identity_before": before, "source_identity_after": after,
        "safe_core": validation, "timeout_ms": timeout_ms,
        "elapsed_seconds": time.monotonic() - started,
        "claims": {"selected_register_to_final_machine_model_equivalence": True,
                   "original_five_safe_core_obligations_preserved": True,
                   "lean_kernel_result_consumed": False,
                   "python_checker_soundness_proved": False,
                   "complete_isa_refinement_proved": False,
                   "loaded_image_checked": False, "native_execution_observed": False,
                   "execution_authority": False},
        "composition_requirement": (
            "Consume the actual selected Formal terminal result for this exact "
            "combined Lean input separately; source preparation and SMT output "
            "do not establish those kernel outcomes. The existing model, solver, "
            "caller and loader assumptions remain in the nested Safe Core result.")}
    check_time()
    return result
