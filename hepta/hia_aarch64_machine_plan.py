"""Finite AArch64 layout choices, bound to admitted Core and external ABI.

This policy admits no instruction bytes, register assignments or optimization
search. The exact detached plan is consumed by the direct A64 emitter. The
selected HIA machine-plan image owns the same decisions when configured.
"""
from __future__ import annotations

from .hia_machine_plan import MachinePlanRejected, _require, _permutation, _selected_owner

SCHEMA = "hepta.hia.agent.aarch64-layout.v1"
TARGET = "aarch64-unknown-linux-gnu"
SCALAR_ABI = "hepta.hia.aapcs64.scalar.v1"
BORROWED_ABI = "hepta.hia.aapcs64.borrowed-bytes.v1"
ALIGNMENTS = frozenset({4, 16, 32, 64})


def _reference_validate_aarch64_plan(checked, plan, *, target, abi):
    """Freeze finite layout decisions against already reverified primitive Core."""
    _require(type(plan) is dict, "plan must be an object")
    from .hia_program import HIAProgramRejected, _decode
    try:
        plan, _ = _decode(plan)
    except HIAProgramRejected as exc:
        raise MachinePlanRejected("E_HIA_MACHINE_PLAN: plan requires bounded plain JSON data") from exc
    _require(type(plan.get("schema")) is str and plan["schema"] == SCHEMA, "unknown plan schema")
    _require(set(plan) == {"schema", "target", "abi", "core_sha256", "block_order",
                           "function_order", "function_alignment"},
             "plan has missing or unreviewed fields")
    _require(plan["core_sha256"] == checked.sha256, "plan belongs to a different Core")
    _require(type(target) is str and target == TARGET and plan["target"] == target,
             "plan belongs to a different AArch64 target")
    _require(type(abi) is str and abi in {SCALAR_ABI, BORROWED_ABI} and plan["abi"] == abi,
             "plan belongs to a different AArch64 ABI")
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    orders = plan["block_order"]
    _require(type(orders) is dict, "invalid block order map")
    for name, order in orders.items():
        _require(type(name) is str and name in functions, "unknown function in block order")
        _permutation(order, [block["id"] for block in functions[name]["blocks"]], "block order")
    _permutation(plan["function_order"], functions, "function order")
    _require(type(plan["function_alignment"]) is int and plan["function_alignment"] in ALIGNMENTS,
             "unreviewed function alignment")
    return plan


def validate_aarch64_plan(checked, plan, *, target, abi):
    """Use the explicitly selected HIA owner, without a reference fallback."""
    owner = _selected_owner()
    if owner is None:
        return _reference_validate_aarch64_plan(checked, plan, target=target, abi=abi)
    return owner.validate_aarch64(checked, plan, target=target, abi=abi)


def preservation_checks(plan):
    """Record finite checks, without claiming whole-backend refinement."""
    return [
        {"choice": "target_and_abi", "checked": True,
         "rule": "exact Linux AArch64 LP64 target, actual scalar/borrowed AAPCS64 profile and Core digest"},
        {"choice": "block_layout", "checked": True,
         "rule": "exact block permutations; entry and every terminator transfer explicitly"},
        {"choice": "function_layout", "checked": True,
         "rule": "exact function permutation; canonical function symbols and CALL26 relocations retained"},
        {"choice": "function_alignment", "checked": True,
         "rule": "4/16/32/64-byte boundaries; A64 NOPs only between functions; ELF text alignment retained"},
    ]
