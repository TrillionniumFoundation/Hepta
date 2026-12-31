"""Closed routing for separately admitted classic and capacity-v97 JSON scopes.

This module does not select a producer or grant native execution. Each profile
retains its own exact owner/intake classes and original validation functions.
"""
from .hia_producer_scope_state import MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE


def _current_pair():
    owner, intake = MODULE_CORE_JSON_OWNER.get(), MODULE_CORE_JSON_INTAKE.get()
    if owner is None:
        if intake is not None:
            raise ValueError("unknown private raw Core intake without its owner")
        return None, None
    from . import hia_module_core_json_intake as classic
    from . import hia_module_capacity_v97_core_json_intake as capacity_v97
    if type(owner) is classic.ModuleCoreJsonOwner:
        expected_intake = classic.ModuleRawCoreArtifactIntake
    elif type(owner) is capacity_v97.ModuleCoreJsonOwner:
        expected_intake = capacity_v97.ModuleRawCoreArtifactIntake
    else:
        raise ValueError("unknown private raw Core owner")
    if intake is not None and (type(intake) is not expected_intake or intake.binding is not owner):
        raise ValueError("unknown private raw Core intake or mixed profile scope")
    return owner, intake


def selected_owner():
    owner, _intake = _current_pair()
    if owner is not None:
        owner.check()
    return owner


def current_intake():
    owner, intake = _current_pair()
    if intake is not None:
        intake.check()
    elif owner is not None:
        owner.check()
    return intake
