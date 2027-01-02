"""Finite original-Core consumers for explicit AArch64 v2 register plans.

Only the qualification caller chooses these assignments. The producer always
checks them independently; no allocator or search is selected by default.
"""
from __future__ import annotations

REGISTERS = ("x19", "x20", "x21", "x22", "x23")
SCALARS = ("i8", "i16", "i32", "i64", "u8", "u16", "u32", "u64", "isize", "usize", "bool")


def corpus_plan(document, core_sha256):
    """Assign at most five distinct scalars per closed block; no live reuse."""
    mappings = {}
    for function in document["functions"]:
        mapping = {}
        for block in function["blocks"]:
            values = block["params"] + [item for op in block["ops"] for item in op["out"]]
            scalars = [item["name"] for item in values if item["type"] in SCALARS]
            mapping.update(zip(scalars[:5], REGISTERS))
        mappings[function["name"]] = mapping
    return {"schema": "hepta.hia.agent.aarch64-machine-plan.v2",
            "target": "aarch64-unknown-linux-gnu", "core_sha256": core_sha256,
            "function_order": [fn["name"] for fn in reversed(document["functions"])],
            "block_order": {fn["name"]: [b["id"] for b in reversed(fn["blocks"])]
                            for fn in document["functions"]},
            "function_alignment": 64, "value_registers": mappings}


def boundary_program():
    """Canonical Core exercises live reuse, cycles and all five saved registers."""
    from tools.qualify_hia_program import function, block, operation, constant, ret, jump, branch
    functions = []
    params = [("p" + str(i), "u64") for i in range(5)]
    ops = [operation("int.add.wrap", ["p0", "p1"], [("s0", "u64")])]
    for index in range(2, 5):
        ops.append(operation("int.add.wrap", ["s" + str(index - 2), "p" + str(index)],
                             [("s" + str(index - 1), "u64")]))
    functions.append(function("all_five", params, ["u64"], [], [block("entry", params, ops, ret("s3"))]))
    params = [("left", "u64"), ("right", "u64")]
    functions.append(function("across_call", params, ["u64"], [], [block("entry", params, [
        constant("one", "u64", 1), constant("two", "u64", 2), constant("three", "u64", 3),
        operation("call", ["left", "right", "one", "two", "three"], [("called", "u64")], function="all_five"),
        operation("int.add.wrap", ["left", "called"], [("answer", "u64")]),
    ], ret("answer"))]))
    params = [("initial", "u64")]
    functions.append(function("sequential_reuse", params, ["u64"], [], [block("entry", params, [
        constant("unit", "u64", 1),
        operation("int.add.wrap", ["initial", "unit"], [("first", "u64")]),
        operation("int.add.wrap", ["first", "unit"], [("second", "u64")]),
    ], ret("second"))]))
    params = [("a", "u64"), ("b", "u64"), ("count", "u64")]
    functions.append(function("permuting_loop", params, ["u64"], [], [
        block("entry", params, [], jump("loop", "a", "b", "count")),
        block("loop", [("x", "u64"), ("y", "u64"), ("n", "u64")], [
            constant("zero", "u64", 0), operation("compare.eq", ["n", "zero"], [("done", "bool")]),
        ], branch("done", "exit", ["x", "y"], "body", ["x", "y", "n"])),
        block("body", [("bx", "u64"), ("by", "u64"), ("bn", "u64")], [
            constant("one", "u64", 1), operation("int.sub.wrap", ["bn", "one"], [("next", "u64")]),
        ], jump("loop", "by", "bx", "next")),
        block("exit", [("out_x", "u64"), ("out_y", "u64")], [
            constant("thousand", "u64", 1000), operation("int.mul.wrap", ["out_x", "thousand"], [("wide", "u64")]),
            operation("int.add.wrap", ["wide", "out_y"], [("result", "u64")]),
        ], ret("result")),
    ]))
    params = [("preserved", "u64")]
    functions.append(function("large_frame", params, ["u64"], [], [block("entry", params,
        [constant("dead" + str(i), "u64", i) for i in range(600)], ret("preserved"))]))
    return {"schema": "hepta.hia.program.v9", "module": "explicit_aarch64_register_boundaries", "functions": functions}


def boundary_plan(document, core_sha256):
    plan = corpus_plan(document, core_sha256)
    # initial dies at op 2; second starts at op 3. The middle value remains live.
    plan["value_registers"]["sequential_reuse"] = {
        "initial": "x19", "unit": "x20", "first": "x21", "second": "x19"}
    return plan


def scalar_identity_program():
    from tools.qualify_hia_program import function, block, ret
    functions = []
    for typ in SCALARS:
        for register in REGISTERS:
            name = "identity_" + typ + "_" + register
            params = [("value", typ)]
            functions.append(function(name, params, [typ], [], [block("entry", params, [], ret("value"))]))
    return {"schema": "hepta.hia.program.v9", "module": "aarch64_scalar_register_types", "functions": functions}


def scalar_identity_plan(document, core_sha256):
    plan = corpus_plan(document, core_sha256)
    plan["value_registers"] = {fn["name"]: {"value": fn["name"].rsplit("_", 1)[1]}
                                for fn in document["functions"]}
    return plan
