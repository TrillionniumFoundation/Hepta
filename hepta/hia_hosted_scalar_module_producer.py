"""Explicit hosted module Agent producer; never the single-entry v1 producer."""
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import math
import os
from pathlib import Path
import time

from .hia_agent_store import reject, wire
from .hia_arm64_scalar_module import (
    module_profile, _admit, _source_snapshot, require_hosted_module_selection,
    build_arm64_scalar_module_object, MACOS_MODULE_PROFILE, ANDROID_MODULE_PROFILE,
)
from .hia_arm64_scalar_module_validation import (
    PROFILE as VALIDATION_PROFILE, ASSUMPTIONS, bind_arm64_scalar_module_object,
    validate_arm64_scalar_module_object,
)
from .hia_producer_scope_state import HOSTED_SCALAR_PRODUCER as _ACTIVE

TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")
PROFILES = (MACOS_MODULE_PROFILE, ANDROID_MODULE_PROFILE)
FIELD = "hosted_scalar_module_object_profile"
VALIDATION_FIELD = "hosted_scalar_module_object_validation_profile"
BUILD_SCHEMA = "hepta.hia.agent.hosted-scalar-module-object-build.v1"
RECEIPT_SCHEMA = "hepta.hia.agent.build.hosted-scalar-module-object.v1"
OBJECT_SCHEMA = "hepta.hia.agent.build-object.hosted-scalar-module.v1"
IDENTITY_SCHEMA = "hepta.hia.agent.hosted-scalar-module-object-producer.v1"


def _require(condition, message):
    if not condition:
        reject("E_HIA_HOSTED_SCALAR_MODULE_PROFILE", message, "codegen")


@dataclass(frozen=True)
class HostedScalarModuleObjectProducer:
    profile: str

    # Legacy single-export proof and native-owner routes must never select
    # this object. The module validation is a separate mandatory build gate.
    owner_profile = None
    proof_profile = None
    module_object_profile = True
    codegen_backend = "hia-direct"
    build_schema = BUILD_SCHEMA
    receipt_schema = RECEIPT_SCHEMA
    object_schema = OBJECT_SCHEMA

    def __post_init__(self):
        _require(type(self.profile) is str and self.profile in PROFILES,
                 "unknown explicit hosted module object profile")
        self.check_selection()

    @property
    def target(self):
        return TARGETS[PROFILES.index(self.profile)]

    def check_selection(self):
        from .hia_native_helpers import native_helpers_scope_active
        from .hia_compiler_producer import selected_compiler_producer
        from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
        from .hia_typed_workspace_producer import selected_typed_workspace_producer
        from .hia_scalar_call_execution_scope import selected_scalar_call_execution
        require_hosted_module_selection()
        _require(not native_helpers_scope_active() and not any(
            key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") for key in os.environ),
            "hosted module object requires no selected or ambient native owner")
        _require((_ACTIVE.get() is None or _ACTIVE.get() is self) and all(value is None for value in (
            selected_compiler_producer(), selected_complete_pipeline_producer(),
            selected_typed_workspace_producer(), selected_scalar_call_execution())),
            "hosted module object is exclusive with other producer and execution selections")

    def description(self):
        self.check_selection()
        return {**module_profile(self.target), "schema": IDENTITY_SCHEMA,
                "kind": "hosted-scalar-module-object", "administrator_selected": True,
                "worker_service_producer_available": True,
                # Runtime adapter is separately paired and qualified.
                "mcp_producer_available": False, "codegen_backend": self.codegen_backend,
                "output_kind": "object", "lowering_selection": "canonical",
                "verification_claims": ["core_admission"],
                VALIDATION_FIELD: VALIDATION_PROFILE,
                "mandatory_supplied_object_validation_before_service_publication": True,
                "verification_scope": "independent all-public-entry supplied object only; not old hia_verify native proof",
                "evaluate_supported": False, "adopt_supported": False, "rollback_supported": False,
                "slot_supported": False, "execution_authority_granted": False}

    def backend_identity(self, worker_source_sha256):
        return sha256(wire({"producer": self.description(),
                            "worker_source_sha256": worker_source_sha256})).hexdigest()

    def fields(self, *, built=False):
        row = self.description()
        result = {FIELD: self.profile, "target_triple": self.target, "object_format": row["format"]}
        if built:
            result[VALIDATION_FIELD] = VALIDATION_PROFILE
        return result

    def admit(self, program):
        self.check_selection()
        return _admit(program)[0]

    def core_admission_evidence(self, program):
        self.admit(program)
        return None

    def check_core_admission_evidence(self, evidence, program):
        self.admit(program)

    def check_raw_core_intake(self, observation, raw, program, ref):
        _require(observation is None, "no separate native raw intake owner is selected")

    def build(self, program, output, *, kind, machine_plan, timeout_seconds, foreign_buffer_exports):
        self.check_selection()
        _require(kind == "object" and machine_plan is None and not foreign_buffer_exports
                 and type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
                 and timeout_seconds > 0, "only a canonical bounded object without buffer ABI is admitted")
        deadline = time.monotonic() + timeout_seconds
        checked = self.admit(program)
        receipt = build_arm64_scalar_module_object(checked, output, target=self.target)
        data = Path(output).read_bytes()
        remaining = min(15000, int((deadline - time.monotonic()) * 1000))
        _require(remaining >= 100, "module validation deadline exhausted before proof")
        report = validate_arm64_scalar_module_object(checked.canonical_bytes, data,
                                                       target=self.target, timeout_ms=remaining)
        receipt["supplied_object_validation"] = report
        self.check_receipt(receipt, checked, data)
        _require(len(wire(receipt)) <= 4 * 1024 * 1024,
                 "complete retained proof exceeds the service artifact receipt budget")
        _require(time.monotonic() < deadline, "module build and validation exceeded original deadline")
        return receipt

    def check_receipt(self, receipt, program, data):
        checked = self.admit(program)
        names = tuple(f["name"] for f in checked.as_dict()["functions"])
        text, binding = bind_arm64_scalar_module_object(data, names, self.target)
        expected = {**module_profile(self.target),
            "schema": "hepta.hia.arm64-scalar-module-object-build.v1",
            "status": "hosted_direct_arm64_scalar_module_object_published", "ok": True,
            "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
            "artifact_sha256": sha256(data).hexdigest(), "artifact_bytes": len(data),
            "text_sha256": sha256(text).hexdigest(), "text_bytes": len(text),
            "exports": list(names), "object_binding": binding,
            "source_snapshot_sha256": _source_snapshot(), "source_files_stable": True,
            "loaded_python_correspondence_proved": False}
        _require(type(receipt) is dict and all(key in receipt and wire(receipt[key]) == wire(value) for key, value in expected.items())
                 and receipt.get("publication_receipt") == {"sha256": sha256(data).hexdigest(), "bytes": len(data)},
                 "original module receipt differs from retained exact Core, object or target")
        self._check_validation(receipt.get("supplied_object_validation"), checked, binding)
        expected_frames = {name: item["frame_bytes"]
            for name, item in receipt["supplied_object_validation"]["entries"].items()}
        _require(wire(receipt.get("frame_bytes_by_export")) == wire(expected_frames),
                 "producer frame inventory differs from retained independent per-entry proof")
        return binding

    @staticmethod
    def _check_validation(report, checked, binding):
        scope = {"supplied_object_only": True, "re_emission_used": False, "split_objects_used": False,
                 "native_execution_observed": False, "final_image_checked": False,
                 "loaded_image_checked": False, "execution_authorized": False, "whole_abi_proved": False,
                 "whole_isa_proved": False, "loaded_python_correspondence_proved": False,
                 "mcp_arm_proof_enabled": False}
        _require(type(report) is dict and report.get("schema") == "hepta.hia.arm64-scalar-module-object-validation.v1"
                 and report.get("profile") == VALIDATION_PROFILE and report.get("ok") is True
                 and report.get("status") == "smt_validated_not_executed"
                 and report.get("core_sha256") == checked.sha256 and report.get("object_binding") == binding
                 and wire(report.get("scope")) == wire(scope)
                 and report.get("assumptions") == list(ASSUMPTIONS) + ["Every export is an independent straight-line body; usize is unsigned LP64."]
                 and wire(report.get("claims")) == wire({
                     "all_public_entries_modeled_and_validated": True, "complete_text_partition": True,
                     "bounded_private_stack_and_modeled_integer_abi": True})
                 and all(type(report.get(role + "_before")) is dict
                         and report[role + "_before"] == report.get(role + "_after")
                         for role in ("checker", "solver"))
                 and type(report.get("entries")) is dict
                 and set(report["entries"]) == set(binding["exports"]),
                 "module supplied-object validation is incomplete, failed or differs from retained bytes")
        expected = (("caller_precondition_is_satisfiable", "sat"),
                    ("stack_accesses_within_owned_initialized_frame", "unsat"),
                    ("integer_callee_state_and_sp_preserved", "unsat"),
                    ("complete_straight_line_returns_to_restored_lr", "unsat"),
                    ("full_x0_equals_zero_extended_core_result", "unsat"))
        for name, entry in report["entries"].items():
            _require(type(entry) is dict and entry.get("range") == binding["exports"][name]
                     and type(entry.get("frame_bytes")) is int and 16 <= entry["frame_bytes"] <= 560
                     and entry["frame_bytes"] % 16 == 0
                     and type(entry.get("instructions_executed")) is int and entry["instructions_executed"] > 0
                     and type(entry.get("obligations")) is list
                     and len(entry["obligations"]) == len(expected), "missing original per-entry proof obligations")
            for row, (obligation, outcome) in zip(entry["obligations"], expected):
                _require(type(row) is dict and row.get("name") == obligation
                         and row.get("expected") == row.get("result") == outcome
                         and type(row.get("smt2")) is str
                         and sha256(row["smt2"].encode()).hexdigest() == row.get("smt2_sha256"),
                         "retained per-entry solver query/result identity differs")


@contextmanager
def hosted_scalar_module_producer_scope(profile):
    _require(_ACTIVE.get() is None, "a hosted object producer is already selected")
    selected = HostedScalarModuleObjectProducer(profile)
    token = _ACTIVE.set(selected)
    try:
        yield selected
    finally:
        _ACTIVE.reset(token)
