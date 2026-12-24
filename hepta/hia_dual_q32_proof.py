"""Exact receipt consumer for the separately selected dual-borrow Q32 profile.

This consumer grants no execution authority. The service must separately
rebind actual retained Core/object/final bytes and every retained SMT file.
"""
import importlib
import math

from .hia_agent_store import digest, reject


METHOD = "independent_dual_borrow_q32_supplied_elf_validation"
SERVICE_PROFILE = "hia.agent.safe-core.dual-borrow-q32-supplied-elf.x86_64.v1"
CHECKER = "hepta.hia_safe_core_dual_validation.validate_dual_q32_artifact"
DOMAIN = (
    SERVICE_PROFILE + ": exact retained primitive-v9 Core/object/final shared ELF; one "
    "unsigned acyclic readbuf,mutbuf -> u32 function, four raw ABI words, exact extent 88. "
    "Ordered ABI rejection, return/abort/caller bytes, bounded machine memory, SysV state "
    "and terminal coverage under explicit caller/loader/solver assumptions."
)
PROPERTY = (
    "For every raw argument tuple and arbitrary shared caller-byte array in the exact "
    "bounded dual-borrow profile, the independent Core/x86/ELF models establish the "
    "declared guard, return/abort, caller-memory, memory-bound and SysV relation for the "
    "retained final ELF. This is not a complete hardware, looping NDU, profitability "
    "or execution-authorization theorem."
)


def _require(condition, message):
    if not condition:
        reject("E_HIA_PROOF_SCOPE", message, "verification")


def _hash(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def consume(status, subject, evidence):
    from .hia_safe_core import ARTIFACT_OBLIGATIONS, UNPROVED_OBLIGATIONS, _solver_identity
    from .hia_safe_core_dual_validation import (
        ARTIFACT_PROFILE, ASSUMPTIONS, CLAIMS, LIMITS, PROPERTY as RAW_PROPERTY,
        SCHEMA, CHECKER as RAW_CHECKER, checker_source_identity,
    )
    _require(evidence.get("method") == METHOD and evidence.get("outcome") == status
             and evidence.get("profile") == ARTIFACT_PROFILE
             and evidence.get("service_profile") == SERVICE_PROFILE and CHECKER == RAW_CHECKER,
             "dual checker conclusion or exact selected profile differs")
    _require(subject.get("kind") == "native_artifact"
             and subject.get("base_program") is None and subject.get("base_core_sha256") is None,
             "dual refinement requires the exact no-baseline native subject")
    binding = evidence.get("artifact_binding")
    _require(type(binding) is dict and set(binding) == {
        "candidate_core_sha256", "input_sha256", "native_artifact", "build_receipt",
        "object_artifact", "object_sha256", "final_image_sha256", "output_kind",
        "entry_symbols", "foreign_buffer_exports",
    } and binding.get("candidate_core_sha256") == subject["candidate_core_sha256"]
        and binding.get("native_artifact") == subject["native_artifact"]
        and binding.get("build_receipt") == subject["build_receipt"]
        and binding.get("final_image_sha256") == subject["native_artifact"]["sha256"]
        and type(binding.get("object_artifact")) is dict
        and binding["object_artifact"].get("sha256") == binding.get("object_sha256"),
        "dual evidence belongs to different retained build inputs")
    identity = checker_source_identity()
    _require(evidence.get("source_identity") == identity
             and evidence.get("checker_sha256") == digest(identity), "dual checker source closure differs")
    validation = evidence.get("validation")
    if validation is None:
        _require(status in {"unknown", "unsupported"} and type(evidence.get("reason")) is str
                 and evidence.get("solver") is None,
                 "absent dual validation cannot prove or refute refinement")
        return METHOD
    entries = binding.get("entry_symbols")
    _require(type(validation) is dict and binding.get("output_kind") == "shared"
             and type(entries) is list and len(entries) == 1 and type(entries[0]) is str
             and binding.get("foreign_buffer_exports") == [[entries[0], 88]],
             "dual evidence exceeds its one-entry/two-range extent-88 contract")
    entry = entries[0]
    raw_subject = {
        "core_sha256": subject["candidate_core_sha256"], "input_sha256": binding["input_sha256"],
        "object_sha256": binding["object_sha256"], "final_image_sha256": binding["final_image_sha256"],
        "entry_symbol": entry, "foreign_buffer_exports": [[entry, 88]],
    }
    solver = evidence.get("solver")
    try:
        actual_solver = _solver_identity(importlib.import_module("z3"))
    except Exception:
        _require(False, "the dual solver identity cannot be re-established")
    _require(solver == actual_solver and validation.get("solver") == solver,
             "dual solver binding or native library differs")
    checker = {"name": CHECKER, "source_identity": identity,
               "solver": solver, "producer_reemission_used": False}
    _require(validation.get("schema") == SCHEMA
             and validation.get("profile") == ARTIFACT_PROFILE
             and validation.get("artifact_input_profile") == ARTIFACT_PROFILE
             and validation.get("validation_mode") == "independent_supplied_bytes"
             and validation.get("subject") == raw_subject
             and validation.get("property") == RAW_PROPERTY
             and validation.get("core_sha256") == raw_subject["core_sha256"]
             and validation.get("input_sha256") == raw_subject["input_sha256"]
             and validation.get("core_schema") == "hepta.hia.program.v9"
             and validation.get("function") == entry and validation.get("foreign_buffer_exports") == [[entry, 88]]
             and validation.get("backend_implementation_sha256") is None
             and validation.get("source_identity") == identity and validation.get("checker") == checker
             and validation.get("assumptions") == ASSUMPTIONS and validation.get("limits") == LIMITS
             and validation.get("unproved_obligations") == UNPROVED_OBLIGATIONS,
             "raw dual validation scope or exact input identity differs")
    image = validation.get("image_binding")
    _require(type(image) is dict and image.get("object_sha256") == raw_subject["object_sha256"]
             and image.get("final_image_sha256") == raw_subject["final_image_sha256"]
             and image.get("entry_symbol") == entry, "dual object/final ELF binding differs")
    rows = validation.get("obligations")
    _require(type(rows) is list and 0 <= len(rows) <= len(ARTIFACT_OBLIGATIONS)
             and all(type(row) is dict for row in rows)
             and tuple((row.get("name"), row.get("expected")) for row in rows) == ARTIFACT_OBLIGATIONS[:len(rows)],
             "dual obligation order, names or expected outcomes differ")
    _require(all(_hash(row.get("query_sha256"))
                 and row.get("query_file") == f"{index:02d}-{row['name']}.smt2"
                 and row.get("result") in {"sat", "unsat", "unknown", "not_run"}
                 and type(row.get("solver_timeout_ms")) is int
                 and 0 <= row["solver_timeout_ms"] <= LIMITS["maximum_validation_ms"]
                 and type(row.get("elapsed_seconds")) in (int, float)
                 and math.isfinite(row["elapsed_seconds"]) and row["elapsed_seconds"] >= 0
                 for index, row in enumerate(rows)), "dual queries lack valid exact retained identities")
    if status == "proved":
        _require(evidence.get("deadline_met") is True and "counterexample" not in evidence
                 and validation.get("ok") is True and validation.get("complete") is True
                 and validation.get("status") == "smt_validated" and validation.get("claims") == CLAIMS
                 and len(rows) == len(ARTIFACT_OBLIGATIONS)
                 and all(row["result"] == row["expected"] and row["solver_timeout_ms"] > 0
                         and row.get("reason_unknown") is None for row in rows),
                 "missing, late, not-run or failing dual obligations cannot establish refinement")
    elif status == "refuted":
        counterexample = evidence.get("counterexample")
        _require(evidence.get("deadline_met") is True and validation.get("ok") is False
                 and validation.get("complete") is False and validation.get("status") == "refuted"
                 and validation.get("claims") == {} and len(rows) >= 2
                 and all(row["result"] == row["expected"] for row in rows[:-1])
                 and rows[-1]["result"] == "sat" and rows[-1]["expected"] == "unsat"
                 and all(row["solver_timeout_ms"] > 0 and row.get("reason_unknown") is None for row in rows)
                 and type(counterexample) is dict and set(counterexample) == {
                     "abi_words", "initial_rsp", "obligation", "model_smt2"}
                 and counterexample.get("obligation") == rows[-1]["name"]
                 and type(counterexample.get("abi_words")) is list and len(counterexample["abi_words"]) == 4
                 and all(type(value) is int and 0 <= value < 1 << 64 for value in counterexample["abi_words"])
                 and type(counterexample.get("initial_rsp")) is int and 0 <= counterexample["initial_rsp"] < 1 << 64
                 and type(counterexample.get("model_smt2")) is str
                 and len(counterexample["model_smt2"].encode()) <= LIMITS["counterexample_model_bytes"],
                 "dual refutation lacks its actual complete violation witness")
    else:
        _require(status == "unknown" and type(evidence.get("reason")) is str
                 and (evidence.get("deadline_met") is False
                      or validation.get("complete") is False and validation.get("ok") is False
                         and validation.get("status") == "unknown" and validation.get("claims") == {}),
                 "dual checker refusal cannot be upgraded to a completed proof")
    return METHOD
