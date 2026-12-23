"""Complete typed target sources and independent unsigned boundary oracles."""
from .word64_effect_cases import fn, op, packet

TYPES = (("u8", 8), ("u32", 32), ("usize", 64))
CONDITIONS = ("eq", "ne", "lt", "le", "gt", "ge")


def comparison_mask(a, b):
    return sum(int(value) << i for i, value in enumerate(
        (a == b, a != b, a < b, a <= b, a > b, a >= b)))


def mask_operations(a, b):
    result = [op("const", [], "zero32", "u32", value=0)]
    previous = "zero32"
    for index, name in enumerate(CONDITIONS):
        flag, bit, chosen, combined = ("flag" + str(index), "bit" + str(index),
                                     "chosen" + str(index), "combined" + str(index))
        result += [op("compare." + name, [a, b], flag, "bool"),
                   op("const", [], bit, "u32", value=1 << index),
                   op("select", [flag, bit, "zero32"], chosen, "u32"),
                   op("bit.or", [previous, chosen], combined, "u32")]
        previous = combined
    return result, previous


def documents():
    from hepta.hia_program import verify_program
    result = []
    for kind, width in TYPES:
        maximum, half = (1 << width) - 1, 1 << (width - 1)
        modes = ("cast", "load", "arithmetic", "parameters",
                 "constant-0", "constant-" + str(maximum),
                 "constant-" + str(half - 1), "constant-" + str(half))
        if kind == "u32":
            modes += ("call-result",)
        for mode in modes:
            operations = [op("const", [], "offset0", "usize", value=0),
                          op("const", [], "offset8", "usize", value=8)]
            loaded_type = "u8" if mode == "load" and kind == "u8" else "u64"
            load = "buffer.load" if loaded_type == "u8" else "buffer.load.u64.le"
            operations += [op(load, ["source", "offset0"], "raw_a", loaded_type),
                           op(load, ["source", "offset8"], "raw_b", loaded_type)]
            a, b = "raw_a", "raw_b"
            if loaded_type != kind:
                operations += [op("int.cast", ["raw_a"], "lane_a", kind, mode="wrap"),
                               op("int.cast", ["raw_b"], "lane_b", kind, mode="wrap")]
                a, b = "lane_a", "lane_b"
            helpers = []
            if mode == "arithmetic":
                operations += [op("const", [], "one", kind, value=1),
                               op("int.add.wrap", [a, "one"], "advanced", kind)]
                a = "advanced"
            elif mode.startswith("constant-"):
                operations.append(op("const", [], "literal", kind, value=int(mode[9:])))
                a = "literal"
            elif mode == "call-result":
                helpers.append(fn("advance", [("value", "u32")], "u32", 0,
                    [op("const", [], "one", "u32", value=1),
                     op("int.add.wrap", ["value", "one"], "advanced", "u32")], "advanced"))
                operations.append(op("call", [a], "returned", "u32", function="advance"))
                a = "returned"
            if mode == "parameters":
                body, returned = mask_operations("a", "b")
                helpers.append(fn("compare_lanes", [("a", kind), ("b", kind)], "u32", 0, body, returned))
                operations.append(op("call", [a, b], "answer", "u32", function="compare_lanes"))
                returned = "answer"
            else:
                body, returned = mask_operations(a, b)
                operations += body
            entry = fn("f0", [("source", "readbuf"), ("output", "mutbuf"), ("workspace", "mutbuf")],
                       "u32", 14, operations, returned)
            functions = [entry, *helpers]
            core = {"schema": "hepta.hia.program.v9", "module": "effect_control", "functions": functions}
            checked = verify_program(core).as_dict()
            if checked != core:
                raise ValueError("complete typed comparison source changed")
            values = sorted({0, 1, half - 1, half, half + 1, maximum, (1 << 64) - 1,
                             (1 << width) if width < 64 else maximum})
            samples = []
            for left in values:
                for right in values:
                    a, b = left & maximum, right & maximum
                    if mode in ("arithmetic", "call-result"):
                        a = (a + 1) & maximum
                    elif mode.startswith("constant-"):
                        a = int(mode[9:])
                    samples.append({"left": left, "right": right, "expected": comparison_mask(a, b)})
            if len(samples) > 128:
                raise ValueError("original bounded target group exceeded")
            result.append({"name": kind + "-" + mode, "kind": kind, "origin": mode,
                           "core": core, "packet": packet(functions, public=True), "samples": samples})
    if len(result) != 25 or len({r["name"] for r in result}) != 25:
        raise ValueError("complete unsigned origin inventory required")
    from .word64_effect_cases import resource_cases
    for row in resource_cases():
        if row["accepted"] and row["public"]:
            result.append({"name": row["name"], "kind": "resource", "origin": "readonly-discard",
                           "core": row["core"], "packet": row["packet"],
                           "samples": [{"left": 0, "right": 0, "expected": 16}]})
    if len(result) != 27:
        raise ValueError("complete unsigned and readonly target inventory required")
    return tuple(result)
