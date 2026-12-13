"""Closed, explicit operator selections for the two finite scalar leaf owners.

Tool arguments and retained receipts do not select a version. Each worker has
one exact delivery/execution pair, native manifest and independent proof policy.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class _LeafVersion:
    version: int
    delivery: str
    execution: str
    instruction_profile: str | None

    @property
    def method(self):
        return ("independent_selfhost_scalar_leaf_validation" if self.version == 1
                else "independent_selfhost_scalar_leaf_immediates_validation")

    @property
    def service_profile(self):
        return f"hia.agent.selfhost-pure-u8-scalar-leaf-shared.x86_64.v{self.version}"

    @property
    def domain(self):
        value = (self.service_profile + ": exact retained primitive v8 Core/object/final ELF; one pure "
                 "u8 argument/result and one straight-line Core block, zero imports/relocations. "
                 "All-input complete-RAX refinement, modeled stack bounds and SysV preservation "
                 "under the declared caller, loader, Python-model and solver assumptions.")
        if self.instruction_profile is not None:
            value += " Explicit scalar instruction policy: " + self.instruction_profile + "."
        return value

    @property
    def artifact_profile(self):
        from .hia_safe_core import LEAF_ARTIFACT_PROFILE, LEAF_IMMEDIATE_ARTIFACT_PROFILE
        return LEAF_ARTIFACT_PROFILE if self.version == 1 else LEAF_IMMEDIATE_ARTIFACT_PROFILE

    @property
    def shared_profile(self):
        return f"hepta.hia.selfhost-pure-u8-scalar-leaf-shared.x86_64.v{self.version}"

    @property
    def plan_schema(self):
        from .hia_agent_contract import SCALAR_LEAF_PLAN_SCHEMA, SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA
        return SCALAR_LEAF_PLAN_SCHEMA if self.version == 1 else SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA

    @property
    def mode(self):
        return ("selfhost-scalar-leaf-execution" if self.version == 1
                else "selfhost-scalar-leaf-immediates-execution")

    @property
    def subject_schema(self):
        return f"hepta.hia.agent.selfhost-scalar-leaf-execution-subject.v{self.version}"

    @property
    def input_schema(self):
        return f"hepta.hia.agent.selfhost-scalar-leaf-execution-inputs.v{self.version}"

    @property
    def report_schema(self):
        return f"hepta.hia.agent.{self.mode}-observation.v{self.version}"

    @property
    def validation_options(self):
        from .hia_safe_core_leaf_elf import LEAF_LAYOUT
        result = {"artifact_layout": LEAF_LAYOUT}
        if self.instruction_profile is not None:
            result["scalar_instruction_profile"] = self.instruction_profile
        return result

    def frame(self, program, machine_plan):
        if self.version == 1:
            from .hia_scalar_leaf_native import _frame
        else:
            from .hia_scalar_leaf_immediates_native import _frame
        return _frame(program, machine_plan)

    @property
    def producer_type(self):
        if self.version == 1:
            from .hia_compiler_leaf_producer import SelfhostLeafProducer
            return SelfhostLeafProducer
        from .hia_compiler_leaf_immediates_producer import SelfhostLeafImmediatesProducer
        return SelfhostLeafImmediatesProducer


LEAF_V1 = _LeafVersion(1, "selfhost-scalar-leaf-v1",
                      "selfhost-scalar-leaf-execution-v1", None)
LEAF_IMMEDIATES_V2 = _LeafVersion(2, "selfhost-scalar-leaf-immediates-v2",
    "selfhost-scalar-leaf-immediates-execution-v2",
    "hia.safe-core.pure-u8-scalar-leaf.immediate-alu.v1")


def leaf_version(delivery_profile):
    for selection in (LEAF_V1, LEAF_IMMEDIATES_V2):
        if type(delivery_profile) is str and delivery_profile == selection.delivery:
            return selection
    raise ValueError("unknown operator-selected scalar leaf delivery profile")
