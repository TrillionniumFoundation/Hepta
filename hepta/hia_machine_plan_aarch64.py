"""Explicit layout and scalar assignment for the hosted Linux AArch64 producer.

The original v1 layout contract remains unchanged. Explicit v2 additionally
checks finite integer/boolean assignments to x19-x23 with inclusive lifetimes
and complete staged edges. Core, effects and the AAPCS64 ABI remain unchanged.
No x86 plan, executable bytes, native owner or optimization search is selected.
"""
from __future__ import annotations

from hashlib import sha256
import json

SCHEMA = "hepta.hia.agent.aarch64-machine-plan.v1"
TARGET = "aarch64-unknown-linux-gnu"
LAYOUT_SCHEMA = "hepta.hia.aarch64-machine-layout.v1"
ALIGNMENTS = frozenset({4, 16, 32, 64})
MAX_PLAN_BYTES = 1 << 20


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


def _validate_layout_plan(checked, plan):
    """Return one bounded detached snapshot after checking all of its fields."""
    from .hia_program import HIAProgramRejected, _decode
    require(type(plan) is dict, "plan must be an object")
    try:
        plan, _ = _decode(plan)
    except HIAProgramRejected as error:
        raise AArch64MachinePlanRejected(
            "E_HIA_AARCH64_MACHINE_PLAN: plan requires bounded plain JSON") from error
    require(set(plan) == {"schema", "target", "core_sha256", "function_order",
                          "block_order", "function_alignment"},
            "plan has missing or unknown fields")
    require(type(plan["schema"]) is str and plan["schema"] == SCHEMA,
            "only the independent AArch64 layout schema is admitted")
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


def preservation_checks():
    """Finite validation statements, not a backend-refinement proof."""
    return [
        {"choice": "target_and_core", "checked": True,
         "rule": "exact Linux AArch64 target and reverified canonical Core digest"},
        {"choice": "function_and_block_layout", "checked": True,
         "rule": "complete permutations; explicit block transfers; stable symbol identities"},
        {"choice": "function_alignment", "checked": True,
         "rule": "bounded 4/16/32/64 alignment; only A64 NOP padding outside function extents"},
        {"choice": "fixed_width_transfers", "checked": True,
         "rule": "B26 and internal CALL26 checked after padding; external CALL26 remains a linker obligation"},
    ]


REGISTER_SCHEMA = "hepta.hia.agent.aarch64-machine-plan.v2"
ALLOCATION_SCHEMA = "hepta.hia.aarch64-checked-register-allocation.v1"
VALUE_REGISTERS = ("x19", "x20", "x21", "x22", "x23")
VALUE_TYPES = frozenset({f"{sign}{width}" for sign in ("i", "u")
                         for width in (8, 16, 32, 64)}) | {"isize", "usize", "bool"}
MAX_ALLOCATION_BYTES = 8 << 20


def _edge_rows(function):
    blocks = {block["id"]: block for block in function["blocks"]}
    types = {item["name"]: item["type"] for block in function["blocks"]
             for item in block["params"] + [out for op in block["ops"] for out in op["out"]]}
    rows = []
    for block in function["blocks"]:
        term = block["term"]
        edges = [("jump", term)] if term["op"] == "jump" else (
            [("then", term["then"]), ("else", term["else"])] if term["op"] == "branch" else [])
        for arm, edge in edges:
            target = edge["target"]
            require(target in blocks and type(edge["args"]) is list
                    and len(edge["args"]) == len(blocks[target]["params"]),
                    "edge arguments must match the exact target parameters")
            words = []
            for source, destination in zip(edge["args"], blocks[target]["params"]):
                require(source in types and types[source] == destination["type"],
                        "edge value types must match their target parameters")
                for word in range(2 if types[source] in {"buffer", "readbuf", "mutbuf"} else 1):
                    words.append({"source": source, "target": destination["name"],
                                  "word": word, "stage": len(words)})
            rows.append({"block": block["id"], "arm": arm, "target": target, "words": words})
    return rows


def _register_assignment_witness(document, assignments):
    require(type(assignments) is dict, "value_registers must be an exact function map")
    functions = {fn["name"]: fn for fn in document["functions"]}
    require(all(type(name) is str and name in functions for name in assignments),
            "unknown function in AArch64 register assignment")
    result = {}
    for name, function in functions.items():
        mapping = assignments.get(name, {})
        require(type(mapping) is dict and all(type(value) is str and type(register) is str
                and register in VALUE_REGISTERS for value, register in mapping.items()),
                "only explicit x19-x23 scalar assignments are admitted")
        definitions = {item["name"]: item["type"] for block in function["blocks"]
                       for item in block["params"] + [out for op in block["ops"] for out in op["out"]]}
        require(all(value in definitions and definitions[value] in VALUE_TYPES for value in mapping),
                "register assignment requires an existing integer or boolean SSA value")
        intervals = []
        for block in function["blocks"]:
            first = {item["name"]: 0 for item in block["params"]}
            for index, operation in enumerate(block["ops"], 1):
                first.update((item["name"], index) for item in operation["out"])
            last = dict(first)
            for index, operation in enumerate(block["ops"], 1):
                for value in operation["args"]:
                    last[value] = index
            term = block["term"]
            terminal = (term["values"] if term["op"] == "ret" else term["args"]
                        if term["op"] == "jump" else
                        [term["cond"], *term["then"]["args"], *term["else"]["args"]]
                        if term["op"] == "branch" else [])
            for value in terminal:
                last[value] = len(block["ops"]) + 1
            occupants = {register: [] for register in VALUE_REGISTERS}
            for value in sorted(first):
                if value in mapping:
                    row = {"block": block["id"], "value": value, "type": definitions[value],
                           "register": mapping[value], "first": first[value], "last": last[value]}
                    intervals.append(row)
                    occupants[mapping[value]].append(row)
            for register, rows in occupants.items():
                rows.sort(key=lambda row: (row["first"], row["value"]))
                for left, right in zip(rows, rows[1:]):
                    require(left["last"] < right["first"],
                            "overlapping live values share " + register + ": "
                            + name + "/" + block["id"] + "/" + left["value"] + "/" + right["value"])
        result[name] = {"assignments": dict(mapping), "intervals": intervals,
                        "callee_saved_registers": [register for register in VALUE_REGISTERS
                                                   if register in mapping.values()],
                        "edges": _edge_rows(function)}
    witness = {"schema": ALLOCATION_SCHEMA, "target": TARGET,
               "rule": "inclusive closed-block lifetimes; all edge sources staged before target writes",
               "functions": result, "allocation_checked": True,
               "backend_refinement_proved": False, "native_execution_qualified": False}
    require(len(canonical(witness)) <= MAX_ALLOCATION_BYTES, "allocation evidence exceeds its byte bound")
    return witness


def register_assignment_witness(checked, assignments):
    """Check supplied assignments; no allocator, search or target execution."""
    from .hia_program import HIAProgramRejected, _decode
    try:
        detached, _ = _decode({"assignments": assignments})
    except HIAProgramRejected as error:
        raise AArch64MachinePlanRejected("E_HIA_AARCH64_MACHINE_PLAN: assignments require bounded plain JSON") from error
    return _register_assignment_witness(checked.as_dict(), detached["assignments"])


def validate_plan(checked, plan):
    """Keep the original v1 path; v2 adds one explicit, independently checked map."""
    require(type(plan) is dict, "plan must be an object")
    if type(plan.get("schema")) is not str or plan["schema"] != REGISTER_SCHEMA:
        return _validate_layout_plan(checked, plan)
    from .hia_program import HIAProgramRejected, _decode
    try:
        detached, _ = _decode(plan)
    except HIAProgramRejected as error:
        raise AArch64MachinePlanRejected("E_HIA_AARCH64_MACHINE_PLAN: plan requires bounded plain JSON") from error
    require(detached.get("schema") == REGISTER_SCHEMA and set(detached) == {
        "schema", "target", "core_sha256", "function_order", "block_order",
        "function_alignment", "value_registers"}, "v2 plan has missing or unknown fields")
    layout = {key: value for key, value in detached.items() if key != "value_registers"}
    layout["schema"] = SCHEMA
    _validate_layout_plan(checked, layout)
    register_assignment_witness(checked, detached["value_registers"])
    raw = canonical(detached)
    require(len(raw) <= MAX_PLAN_BYTES, "plan exceeds the 1 MiB byte bound")
    return detached, raw


def validate_lowering_contract(document, assignments, contracts, encoder_registers, encoder_clobbers):
    """Compare actual frame/edge choices before encoding any instruction.

    x19-x23 are never implicit scratch and survive returning AAPCS64 calls.
    Every used register has a separate save slot. Complete edge source words
    are staged before target writes, including self-edge permutations. This
    is checked allocation evidence, not a proof of instruction semantics.
    """
    witness = _register_assignment_witness(document, assignments)
    require(type(contracts) is dict and set(contracts) == set(witness["functions"]),
            "lowering contracts must cover every function exactly once")
    used = {register for function in witness["functions"].values()
            for register in function["callee_saved_registers"]}
    require(type(encoder_registers) is tuple
            and encoder_registers == tuple(register for register in VALUE_REGISTERS if register in used),
            "encoder register permissions differ from the checked allocation")
    require(type(encoder_clobbers) is tuple
            and encoder_clobbers == tuple("x" + str(index) for index in range(18))
            and not used.intersection(encoder_clobbers),
            "lowering clobbers differ from the reserved caller register set")
    for name, function in witness["functions"].items():
        contract = contracts[name]
        source_function = next(fn for fn in document["functions"] if fn["name"] == name)
        value_types = {item["name"]: item["type"] for block in source_function["blocks"]
                       for item in block["params"] + [out for op in block["ops"] for out in op["out"]]}
        word_count = lambda typ: 2 if typ in {"buffer", "readbuf", "mutbuf"} else 1
        calls = [op for block in source_function["blocks"] for op in block["ops"] if op["op"] == "call"]
        edge_words = max((sum(word_count(item["type"]) for item in block["params"])
                          for block in source_function["blocks"]), default=0)
        call_words = max((sum(word_count(value_types[arg]) for arg in op["args"]) for op in calls), default=0)
        result_words = max((sum(word_count(item["type"]) for item in op["out"]) for op in calls), default=0)
        cursor, expected_regions = 8, [[-8, 8]]
        for typ in value_types.values():
            cursor += word_count(typ) * 8
            expected_regions.append([-cursor, word_count(typ) * 8])
        edge_slot = -(cursor + max(1, edge_words) * 8)
        for words in (max(1, edge_words), max(1, call_words), max(1, result_words), 4):
            cursor += words * 8
            expected_regions.append([-cursor, words * 8])
        expected_saved = {}
        for register in function["callee_saved_registers"]:
            cursor += 8
            expected_saved[register] = -cursor
        require(type(contract) is dict and set(contract) == {
            "assignments", "save_slots", "stack_regions", "frame_bytes", "edge_slot", "edge_words", "edges"},
            "lowering contract fields differ")
        require(type(contract["assignments"]) is dict
                and canonical(contract["assignments"]) == canonical(function["assignments"])
                and type(contract["save_slots"]) is dict
                and list(contract["save_slots"]) == function["callee_saved_registers"],
                "actual assignments or callee-save set differs")
        require(contract["stack_regions"] == expected_regions
                and contract["save_slots"] == expected_saved
                and contract["frame_bytes"] == (cursor + 15) & -16
                and contract["edge_slot"] == edge_slot and contract["edge_words"] == edge_words,
                "actual frame or staging area differs from its complete original-Core layout")
        frame = contract["frame_bytes"]
        require(type(frame) is int and 0 < frame <= 65536 and frame % 16 == 0,
                "callee-save frame violates the original aligned frame bound")
        regions = contract["stack_regions"]
        require(type(regions) is list and all(type(row) is list and len(row) == 2
                and all(type(value) is int for value in row) and row[0] < 0
                and row[0] % 8 == row[1] % 8 == 0 and row[1] > 0
                and -frame <= row[0] < row[0] + row[1] <= 0 for row in regions),
                "original stack regions must remain owned and bounded")
        saved = contract["save_slots"]
        require(all(type(slot) is int and slot % 8 == 0 and -frame <= slot <= -8
                    for slot in saved.values()), "callee-save slots must be aligned owned words")
        all_regions = sorted(regions + [[slot, 8] for slot in saved.values()])
        require(all(left[0] + left[1] <= right[0]
                    for left, right in zip(all_regions, all_regions[1:])),
                "callee-save slots overlap existing frame ownership")
        require(type(contract["edge_slot"]) is int and type(contract["edge_words"]) is int
                and contract["edge_words"] >= 0
                and [contract["edge_slot"], max(1, contract["edge_words"]) * 8] in regions,
                "edge staging area differs from its owned frame region")
        require(type(contract["edges"]) is list and len(contract["edges"]) == len(function["edges"]),
                "lowering must stage every original edge")
        for actual, expected in zip(contract["edges"], function["edges"]):
            source_words = [[row["source"], row["word"]] for row in expected["words"]]
            target_words = [[row["target"], row["word"]] for row in expected["words"]]
            expected_contract = {"block": expected["block"], "arm": expected["arm"],
                                 "target": expected["target"], "sources": source_words,
                                 "targets": target_words}
            require(canonical(actual) == canonical(expected_contract)
                    and len(source_words) <= contract["edge_words"],
                    "staged edge word mapping differs from the original Core edge")
    witness["lowering_contracts"] = contracts
    witness["encoder_clobbers"] = list(encoder_clobbers)
    require(len(canonical(witness)) <= MAX_ALLOCATION_BYTES, "allocation evidence exceeds its byte bound")
    return witness


def register_allocation_profile():
    """Declare the explicit checked hosted plan, without selecting a producer."""
    return {
        "schema": REGISTER_SCHEMA, "target": TARGET, "producer": "hosted-python",
        "value_registers": list(VALUE_REGISTERS), "value_types": sorted(VALUE_TYPES),
        "assignment_scope": "explicit scalar Core values within a function",
        "lifetime_rule": "inclusive closed-block intervals including operand reads and result writes",
        "edge_rule": "complete typed edge mapping; stage every source word before any target write",
        "frame_rule": "independently reconstruct all stack regions and selected callee saves",
        "encoder_rule": "exact selected x19-x23 permission and x0-x17 clobber contract",
        "evidence_schema": ALLOCATION_SCHEMA,
        "evidence_scope": "checked allocation evidence, not a backend proof",
        "core_and_object_binding": "reverified canonical Core, plan, actual object and text SHA256",
        "max_plan_bytes": MAX_PLAN_BYTES, "max_evidence_bytes": MAX_ALLOCATION_BYTES,
        "automatic_allocation": False, "automatic_spilling": False,
        "portable_core_changed": False, "effects_changed": False,
        "default_and_v1_code_unchanged": True,
        "native_cli_supported": False, "selected_native_owner_supported": False,
        "mcp_discovery": "hia_describe language_registry resource",
        "mcp_emit_supported": False,
        "native_execution_qualified": False, "backend_refinement_proved": False,
    }
