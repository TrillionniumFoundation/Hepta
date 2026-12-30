"""Explicit layout and scalar register choices for Linux AArch64.

The v1 plan preserves its original layout-only contract. The v2 plan additionally
assigns integer and boolean SSA values to x19-x28 after inclusive lifetime checks.
All used callee-saved registers are saved and restored by the direct producer.
Plans are separate from portable Core and never infer an allocation or effects.
"""
from __future__ import annotations

from hashlib import sha256
import json

SCHEMA = "hepta.hia.agent.aarch64-machine-plan.v1"
REGISTER_SCHEMA = "hepta.hia.agent.aarch64-machine-plan.v2"
SCHEMAS = (SCHEMA, REGISTER_SCHEMA)
TARGET = "aarch64-unknown-linux-gnu"
LAYOUT_SCHEMA = "hepta.hia.aarch64-machine-layout.v1"
ALIGNMENTS = frozenset({4, 16, 32, 64})
MAX_PLAN_BYTES = 1 << 20
VALUE_REGISTERS = tuple(f"x{i}" for i in range(19, 29))
VALUE_TYPES = frozenset(f"{sign}{width}" for sign in ("i", "u")
                        for width in (8, 16, 32, 64)) | {"isize", "usize", "bool"}


class AArch64MachinePlanRejected(ValueError):
    """A supplied choice is outside the exact AArch64 layout contract."""


def require(condition, message):
    if not condition:
        raise AArch64MachinePlanRejected("E_HIA_AARCH64_MACHINE_PLAN: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def _permutation(order, names, label):
    require(type(order) is list and len(order) == len(names)
            and all(type(name) is str for name in order)
            and len(set(order)) == len(order) and set(order) == set(names),
            label + " must name every member exactly once")


def _terminal_arguments(term):
    if term["op"] == "ret":
        return term["values"]
    if term["op"] == "jump":
        return term["args"]
    if term["op"] == "branch":
        return [term["cond"], *term["then"]["args"], *term["else"]["args"]]
    return []


def register_assignment_witness(checked, assignments):
    """Check explicit scalar assignments against closed Core block lifetimes.

    Block parameters begin at position zero. Even unused definitions occupy
    their write position, and an instruction's inputs interfere with its outputs.
    All outgoing arguments are staged before writing any successor parameter.
    This includes loop backedges and register permutations. Calls retain live
    values because x19-x28 are disjoint from the lowerer's scratch registers
    and every internal or external callee must preserve the AAPCS64 saved set.
    """
    require(type(assignments) is dict, "value_registers must be a function map")
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    require(all(type(name) is str and name in functions for name in assignments),
            "unknown function in value register assignment")
    witnesses = {}
    for name in sorted(assignments):
        mapping = assignments[name]
        require(type(mapping) is dict and all(type(value) is str and type(reg) is str
                and reg in VALUE_REGISTERS for value, reg in mapping.items()),
                "v2 value registers must explicitly name x19 through x28")
        fn = functions[name]
        definitions = {p["name"]: p["type"] for block in fn["blocks"]
                       for p in block["params"] + [p for op in block["ops"] for p in op["out"]]}
        require(all(value in definitions and definitions[value] in VALUE_TYPES
                    for value in mapping),
                "register assignment requires an existing integer or boolean SSA value")
        intervals = []
        for block in fn["blocks"]:
            starts = {p["name"]: 0 for p in block["params"]}
            for position, op in enumerate(block["ops"], 1):
                starts.update({p["name"]: position for p in op["out"]})
            ends = dict(starts)
            for position, op in enumerate(block["ops"], 1):
                for value in op["args"]:
                    ends[value] = position
            for value in _terminal_arguments(block["term"]):
                ends[value] = len(block["ops"]) + 1
            by_register = {reg: [] for reg in VALUE_REGISTERS}
            for value in sorted(starts):
                if value in mapping:
                    row = {"block": block["id"], "value": value,
                           "type": definitions[value], "register": mapping[value],
                           "first": starts[value], "last": ends[value]}
                    intervals.append(row)
                    by_register[mapping[value]].append(row)
            for reg, rows in by_register.items():
                rows.sort(key=lambda row: (row["first"], row["value"]))
                for left, right in zip(rows, rows[1:]):
                    require(left["last"] < right["first"],
                            f"interfering values {name}/{block['id']}: "
                            f"{left['value']} and {right['value']} share {reg}")
        witnesses[name] = {
            "callee_saved_registers": [reg for reg in VALUE_REGISTERS if reg in mapping.values()],
            "intervals": intervals,
        }
    return {"rule": "closed-block inclusive lifetimes; all edge sources staged before target writes",
            "functions": witnesses}


def validate_plan(checked, plan):
    """Return one bounded detached snapshot after checking all of its fields."""
    from .hia_program import HIAProgramRejected, _decode
    require(type(plan) is dict, "plan must be an object")
    try:
        plan, _ = _decode(plan)
    except HIAProgramRejected as error:
        raise AArch64MachinePlanRejected(
            "E_HIA_AARCH64_MACHINE_PLAN: plan requires bounded plain JSON") from error
    require(type(plan.get("schema")) is str and plan["schema"] in SCHEMAS,
            "only an independent AArch64 plan schema is admitted")
    fields = {"schema", "target", "core_sha256", "function_order",
              "block_order", "function_alignment"}
    if plan["schema"] == REGISTER_SCHEMA:
        fields.add("value_registers")
    require(set(plan) == fields,
            "plan has missing or unknown fields")
    require(type(plan["target"]) is str and plan["target"] == TARGET,
            "plan requires the explicit Linux AArch64 target")
    require(type(plan["core_sha256"]) is str and plan["core_sha256"] == checked.sha256,
            "plan belongs to a different Core")
    functions = {fn["name"]: fn for fn in checked.as_dict()["functions"]}
    _permutation(plan["function_order"], functions, "function order")
    orders = plan["block_order"]
    require(type(orders) is dict and set(orders) == set(functions),
            "block order must cover every Core function")
    for name, fn in functions.items():
        _permutation(orders[name], [block["id"] for block in fn["blocks"]],
                     "block order for " + name)
    require(type(plan["function_alignment"]) is int
            and plan["function_alignment"] in ALIGNMENTS,
            "alignment must be one of 4, 16, 32 or 64 bytes")
    if plan["schema"] == REGISTER_SCHEMA:
        register_assignment_witness(checked, plan["value_registers"])
    raw = canonical(plan)
    require(len(raw) <= MAX_PLAN_BYTES, "plan exceeds the 1 MiB byte bound")
    return plan, raw


def captured_plan(raw, expected_sha256):
    """Read only an immutable, exact canonical plan retained by a machine image."""
    require(type(raw) is bytes and 0 < len(raw) <= MAX_PLAN_BYTES,
            "machine image requires bounded immutable plan bytes")
    require(type(expected_sha256) is str and sha256(raw).hexdigest() == expected_sha256,
            "machine image plan digest differs")
    try:
        plan = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError) as error:
        raise AArch64MachinePlanRejected(
            "E_HIA_AARCH64_MACHINE_PLAN: malformed captured plan") from error
    require(type(plan) is dict and canonical(plan) == raw,
            "machine image requires its exact canonical plan")
    return plan


def preservation_checks(checked=None, plan=None):
    """Finite validation statements, not a backend-refinement proof."""
    checks = [
        {"choice": "target_and_core", "checked": True,
         "rule": "exact Linux AArch64 target and reverified canonical Core digest"},
        {"choice": "function_and_block_layout", "checked": True,
         "rule": "complete permutations; explicit block transfers; stable symbol identities"},
        {"choice": "function_alignment", "checked": True,
         "rule": "bounded 4/16/32/64 alignment; only A64 NOP padding outside function extents"},
        {"choice": "fixed_width_transfers", "checked": True,
         "rule": "B26 and internal CALL26 checked after padding; external CALL26 remains a linker obligation"},
    ]
    if plan is not None and plan["schema"] == REGISTER_SCHEMA:
        require(checked is not None, "register preservation requires the exact verified Core")
        checks.append({"choice": "value_registers", "checked": True,
            "rule": "inclusive scalar lifetimes; staged edges; x19-x28 saved and restored on every normal return",
            "witness": register_assignment_witness(checked, plan["value_registers"]),
            "frame_rule": "retain original value and auxiliary slots; add disjoint callee-save slots; 16-byte alignment",
            "trap_rule": "abort then BRK has no returning continuation"})
    return checks
