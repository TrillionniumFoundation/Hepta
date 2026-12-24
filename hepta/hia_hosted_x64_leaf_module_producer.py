"""Explicit, object-only x86-64 Agent physical-plan adapter."""
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path

from .hia_agent_store import reject, wire
from .hia_arm64_object_validation import Budget
from .hia_producer_scope_state import HOSTED_SCALAR_PRODUCER as _ACTIVE
from .hia_x64_scalar_leaf_module_plan import (
    PROFILE, PLAN_SCHEMA, VALIDATION_PROFILE, TARGET, _plan, _producer_identity,
    build_verified_x64_leaf_module_object, X64LeafPlanRejected,
)
from .hia_x64_scalar_leaf_module_validation import (
    SCHEMA, ASSUMPTIONS, _core, _identity, _OPERATIONS, _WIDTHS,
    bind_x64_leaf_module_object, decode_leaf, _solver_identity,
)

FIELD = "hosted_x64_scalar_leaf_module_plan_profile"
VALIDATION_FIELD = "hosted_x64_scalar_leaf_module_validation_profile"
KIND = "explicit_x64_scalar_leaf_module_plan"


def _require(ok, message):
    if not ok:
        reject("E_HIA_X64_LEAF_MODULE_PLAN", message, "codegen")


def plan_schema():
    from .hia_x64_scalar_leaf_module_plan import _REG
    def obj(properties):
        return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}
    reg = {"enum": sorted(_REG)}
    rows = [obj({"op": {"const": "ret"}}),
            obj({"op": {"enum": ["zext8", "mov32", "mov64", "add32", "add64", "sub32", "sub64", "mul32", "mul64"]},
                 "dst": reg, "src": reg}),
            obj({"op": {"enum": ["lea32", "lea64"]}, "dst": reg, "base": reg, "index": reg})]
    for width in (32, 64):
        rows.append(obj({"op": {"const": "imm" + str(width)}, "dst": reg,
                         "value": {"type": "integer", "minimum": 0, "maximum": (1 << width) - 1}}))
    return obj({"schema": {"const": PLAN_SCHEMA}, "profile": {"const": PROFILE},
        "core_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "functions": {"type": "object", "minProperties": 1, "maxProperties": 8,
            "additionalProperties": {"type": "array", "minItems": 1, "maxItems": 64, "items": {"oneOf": rows}}}})


def plan_digest(machine_plan):
    return sha256(json.dumps(machine_plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class HostedX64LeafModulePlanProducer:
    profile: str
    owner_profile = None
    proof_profile = None
    module_plan_profile = True
    codegen_backend = "hia-direct"
    target = TARGET
    build_schema = "hepta.hia.agent.hosted-x64-leaf-module-plan-build.v1"
    receipt_schema = "hepta.hia.agent.build.hosted-x64-leaf-module-plan.v1"
    object_schema = "hepta.hia.agent.build-object.hosted-x64-leaf-module-plan.v1"

    def __post_init__(self):
        self.check_selection()

    def check_selection(self):
        from .hia_native_helpers import native_helpers_scope_active
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
        from .hia_typed_workspace_producer import selected_typed_workspace_producer
        from .hia_scalar_call_execution_scope import selected_scalar_call_execution
        _require(self.profile == PROFILE and not native_helpers_scope_active()
                 and not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ)
                 and (_ACTIVE.get() is None or _ACTIVE.get() is self)
                 and all(value is None for value in (selected_compiler_producer(), selected_complete_pipeline_producer(),
                            selected_typed_workspace_producer(), selected_scalar_call_execution())),
                 "explicit leaf plan producer is exclusive with every other owner, helper or execution profile")

    def description(self):
        self.check_selection()
        return {"schema": "hepta.hia.agent.hosted-x64-leaf-module-plan-producer.v1", "profile": PROFILE,
                "kind": "hosted-x64-leaf-module-plan", "administrator_selected": True,
                "target": TARGET, "format": "ELF64", "core_schemas": ["hepta.hia.program.v8"],
                "opcodes": sorted(_OPERATIONS), "scalar_types": sorted(_WIDTHS), "functions": 8,
                "plan_schema": PLAN_SCHEMA, "codegen_kind": KIND, "codegen_backend": "hia-direct",
                "worker_service_producer_available": True, "mcp_producer_available": False,
                "output_kind": "object", "verification_claims": ["core_admission"],
                VALIDATION_FIELD: VALIDATION_PROFILE,
                "mandatory_supplied_object_validation_before_service_publication": True,
                "evaluate_supported": False, "adopt_supported": False, "rollback_supported": False,
                "slot_supported": False, "execution_authority_granted": False}

    def backend_identity(self, worker_source_sha256):
        return sha256(wire({"producer": self.description(), "worker_source_sha256": worker_source_sha256,
                            "physical_backend_sha256": _producer_identity(Budget(15000))["sha256"]})).hexdigest()

    def fields(self, *, built=False):
        result = {FIELD: PROFILE, "target_triple": TARGET, "object_format": "ELF64"}
        if built:
            result[VALIDATION_FIELD] = VALIDATION_PROFILE
        return result

    def admit(self, program):
        self.check_selection()
        checked, _ = _core(program.canonical_bytes, Budget(15000))
        return checked

    def core_admission_evidence(self, program):
        self.admit(program)
        return None

    def check_core_admission_evidence(self, evidence, program):
        _require(type(evidence) is dict and "core_admission_owner" not in evidence, "no separate native Core admission owner")
        self.admit(program)

    def check_raw_core_intake(self, observation, raw, program, ref):
        _require(observation is None, "no separate native raw intake owner")

    def build(self, program, output, *, kind, machine_plan, timeout_seconds, foreign_buffer_exports):
        self.check_selection()
        _require(kind == "object" and type(machine_plan) is dict and not foreign_buffer_exports,
                 "only the explicit complete register-plan object is admitted")
        try:
            receipt = build_verified_x64_leaf_module_object(
                program, output, machine_plan=machine_plan, timeout_seconds=min(timeout_seconds, 60))
        except X64LeafPlanRejected as exc:
            reject("E_HIA_X64_LEAF_MODULE_PLAN", str(exc), "codegen")
        self.check_receipt(receipt, program, Path(output).read_bytes(), machine_plan)
        _require(len(wire(receipt)) <= 4 * 1024 * 1024, "retained full proof exceeds receipt budget")
        return receipt

    def check_receipt(self, receipt, program, data, machine_plan):
        self.check_selection()
        checked, functions = _core(program.canonical_bytes, Budget(15000))
        plan = _plan(checked, functions, machine_plan)
        names = tuple(f["name"] for f in functions)
        text, binding = bind_x64_leaf_module_object(data, names)
        expected = {"schema": "hepta.hia.x86_64-scalar-leaf-module-object-build.v1", "profile": PROFILE,
                    "plan_schema": PLAN_SCHEMA, "target": TARGET, "ok": True,
                    "status": "verified_object_published_not_executed",
                    "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                    "machine_plan_sha256": plan_digest(plan),
                    "producer_sha256": _producer_identity(Budget(15000))["sha256"],
                    "artifact_sha256": sha256(data).hexdigest(), "artifact_bytes": len(data),
                    "text_sha256": sha256(text).hexdigest(), "text_bytes": len(text), "exports": list(names),
                    "publication_receipt": {"sha256": sha256(data).hexdigest(), "bytes": len(data)},
                    "external_assembler_used": False, "external_linker_used": False, "llvm_codegen_used": False,
                    "native_execution_observed": False, "execution_authorized": False,
                    "mcp_producer_available": False, "old_plan_schemas_changed": False}
        _require(type(receipt) is dict and all(key in receipt and wire(receipt[key]) == wire(v) for key,v in expected.items()),
                 "retained producer receipt differs from exact Core, plan, target or object")
        report = receipt.get("supplied_object_validation")
        checker = _identity(Budget(15000))
        import z3
        solver = _solver_identity(z3, Budget(15000))
        expected_report = {"schema": SCHEMA, "profile": VALIDATION_PROFILE, "ok": True,
            "status": "smt_validated_not_executed", "core_sha256": checked.sha256, "object_binding": binding,
            "assumptions": list(ASSUMPTIONS), "checker_before": checker, "checker_after": checker,
            "claims": {"complete_text_partition": True, "all_public_entry_full_rax_modeled_refinement": True,
                "modeled_integer_callee_state_and_pre_ret_sp_preserved": True,
                "one_final_ret_no_other_control_or_explicit_data_memory_access": True},
            "scope": {"supplied_object_only": True, "producer_used": False, "re_emission_used": False,
                "native_execution_observed": False, "execution_authorized": False, "linked_image_checked": False,
                "loaded_image_checked": False, "whole_abi_proved": False, "whole_isa_proved": False}}
        _require(type(report) is dict and all(key in report and wire(report[key]) == wire(v) for key,v in expected_report.items())
                 and report.get("solver_before") == solver == report.get("solver_after")
                 and type(report.get("entries")) is dict and set(report["entries"]) == set(names),
                 "retained independent proof is incomplete or differs from actual supplied object")
        obligations = (("caller_stack_precondition_is_satisfiable", "sat"),
                       ("integer_callee_state_and_sp_before_ret_preserved", "unsat"),
                       ("full_rax_equals_zero_extended_core_result", "unsat"))
        for name, entry in report["entries"].items():
            span = binding["exports"][name]
            decoded = [list(row) for row in decode_leaf(text[span["offset"]:span["offset"] + span["size"]])]
            _require(type(entry) is dict and entry.get("range") == binding["exports"][name]
                     and entry.get("decoded") == decoded and entry.get("instruction_count") == len(decoded)
                     and entry.get("one_terminal_ret") is True and entry.get("no_explicit_stack_or_data_memory_access") is True
                     and type(entry.get("obligations")) is list and len(entry["obligations"]) == len(obligations),
                     "retained complete public-entry proof differs")
            for row, (obligation, outcome) in zip(entry["obligations"], obligations):
                _require(type(row) is dict and row.get("name") == obligation and row.get("expected") == row.get("result") == outcome
                         and type(row.get("smt2")) is str and sha256(row["smt2"].encode()).hexdigest() == row.get("smt2_sha256"),
                         "retained individual query identity or outcome differs")
        return binding


@contextmanager
def hosted_x64_leaf_module_plan_scope(profile):
    _require(_ACTIVE.get() is None, "one hosted producer may be selected")
    selected = HostedX64LeafModulePlanProducer(profile)
    token = _ACTIVE.set(selected)
    try:
        yield selected
    finally:
        _ACTIVE.reset(token)
