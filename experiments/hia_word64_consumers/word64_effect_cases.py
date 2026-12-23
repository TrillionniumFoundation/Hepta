"""Fixed native object-admission witnesses; no production admission substitutes."""
from copy import deepcopy
import struct

MAGIC = 3837999600220850504
MASKS = (0, 2, 4, 6, 8, 10, 12, 14)
EFFECTS = (("read", 2), ("write", 4), ("trap", 8))


def effects(mask):
    if type(mask) is not int or mask not in MASKS:
        raise ValueError("closed effect subset required")
    return [name for name, bit in EFFECTS if mask & bit]


def op(name, args, result, kind, **attrs):
    return {"op": name, "args": args,
            "out": [] if result is None else [{"name": result, "type": kind}], "attrs": attrs}


def fn(name, params, result, mask, operations, returned):
    return {"name": name, "params": [{"name": n, "type": t} for n, t in params],
            "returns": [result], "effects": effects(mask), "entry": "b0", "blocks": [
                {"id": "b0", "params": [{"name": n, "type": t} for n, t in params], "ops": operations, "term": {"op": "ret", "values": [returned]}}]}


def packet(functions, imports=(), public=False, version=9):
    import json
    from .word64_pipeline import expected_packet
    core = {"schema": "hepta.hia.program.v" + str(version), "module": "effect_control",
            "functions": deepcopy(functions)}
    if public:
        core["exports"] = ["f0"]
    value = {"schema": "hepta.hia.comp-json.v5", "core": core, "imports": list(imports),
             "exports": [{"local": f["name"], "symbol": f["name"]} for f in functions]}
    return expected_packet(json.dumps(value, sort_keys=True, indent=2).encode(), MAGIC)


def scalar(name="f0", mask=0):
    return fn(name, [("value", "u64")], "u64", mask, [], "value")


def cases():
    rows = []
    def add(name, raw, accepted, legacy=False):
        rows.append({"name": name, "packet": raw, "accepted": accepted, "legacy": legacy})
    for mask in MASKS:
        add("pure-local-" + str(mask), packet([scalar(mask=mask)]), True, mask == 14)
    pure = packet([scalar()])
    if pure.count(b"effects()") != 1:
        raise ValueError("one exact empty declaration required")
    for name in ("alloc", "unknown_effect"):
        add("local-" + name, pure.replace(b"effects()", ("effects(" + name + ")").encode()), False)

    def imported(callee, caller):
        declaration = {"alias": "other", "module": "other_module", "symbol": "other",
                       "params": ["u64"], "returns": ["u64"], "effects": effects(callee)}
        call = fn("f0", [("value", "u64")], "u64", caller,
                  [op("call", ["value"], "result", "u64", function="other")], "result")
        return packet([call], [declaration])
    for mask in MASKS:
        add("import-subset-" + str(mask), imported(mask, 14), True, mask == 14)
    add("import-pure-caller", imported(0, 0), True)
    for callee, caller in ((2, 8), (4, 2), (10, 2)):
        add("import-exceeds-" + str(callee) + "-" + str(caller), imported(callee, caller), False)
    for mask in (1, 16, 32, 15, 30):
        raw = bytearray(imported(14, 14))
        start = 64 + struct.unpack_from("<Q", raw, 16)[0]
        struct.pack_into("<Q", raw, start + 168, mask)
        add("import-invalid-mask-" + str(mask), bytes(raw), False)

    def local(callee, caller):
        call = fn("f0", [("value", "u64")], "u64", caller,
                  [op("call", ["value"], "result", "u64", function="callee")], "result")
        return packet([call, scalar("callee", callee)])
    for mask in MASKS:
        add("local-call-subset-" + str(mask), local(mask, mask), True, mask == 14)
    for callee, caller in ((2, 0), (4, 0), (8, 0), (10, 2), (10, 8), (14, 10)):
        add("local-call-exceeds-" + str(callee) + "-" + str(caller), local(callee, caller), False)

    def load(name, mask, resource="readbuf", version=9):
        kind = "u8" if name == "buffer.load" else "u64"
        operations = [op(name, ["source", "offset"], "loaded", kind)]
        returned = "loaded"
        if kind == "u8":
            operations.append(op("int.cast", ["loaded"], "wide", "u64", mode="wrap"))
            returned = "wide"
        return packet([fn("f0", [("source", resource), ("offset", "usize")],
                          "u64", mask, operations, returned)], version=version)
    def store(name, mask, resource="mutbuf", version=9):
        kind = "u8" if name == "buffer.store" else "u64"
        operations = [op(name, ["target", "offset", "value"], None, None),
                      op("const", [], "zero", "u64", value=0)]
        return packet([fn("f0", [("target", resource), ("offset", "usize"), ("value", kind)],
                          "u64", mask, operations, "zero")], version=version)
    for name in ("buffer.load", "buffer.load.u64.le", "buffer.load.u64.be"):
        for mask in (10, 8, 2, 0):
            add(name + "-effects-" + str(mask), load(name, mask), mask == 10)
        add(name + "-legacy-full", load(name, 14), True, True)
    for name in ("buffer.store", "buffer.store.u64.le", "buffer.store.u64.be"):
        for mask in (12, 8, 4, 0):
            add(name + "-effects-" + str(mask), store(name, mask), mask == 12)
        add(name + "-legacy-full", store(name, 14), True, True)
    for mask in (2, 0):
        function = fn("f0", [("source", "readbuf")], "u64", mask,
                      [op("buffer.len", ["source"], "size", "usize"),
                       op("int.cast", ["size"], "wide", "u64", mode="wrap")], "wide")
        add("buffer-length-effects-" + str(mask), packet([function]), mask == 2)
    for name in ("int.div.checked", "int.rem.checked", "int.shl.checked", "int.shr.checked"):
        for mask in (8, 0):
            function = fn("f0", [("a", "u64"), ("b", "u64")], "u64", mask,
                          [op(name, ["a", "b"], "result", "u64")], "result")
            add(name + "-effects-" + str(mask), packet([function]), mask == 8)
    add("load-scalar-resource", load("buffer.load.u64.le", 10, "u64"), False)
    add("store-readonly-resource", store("buffer.store.u64.le", 12, "readbuf"), False)
    for name in ("buffer.load.u64.le", "buffer.load.u64.be"):
        add(name + "-v8", load(name, 10, version=8), False)
    for name in ("buffer.store.u64.le", "buffer.store.u64.be"):
        add(name + "-v8", store(name, 12, version=8), False)
    raw = load("buffer.load.u64.le", 10)
    if raw.count(b"buffer.load.u64.le") != 1:
        raise ValueError("one exact memory operation required")
    add("unknown-memory-operation", raw.replace(b"buffer.load.u64.le", b"buffer.load.u64.xx"), False)

    for mask in (14, 10, 12, 0, 2):
        function = fn("f0", [("source", "readbuf"), ("output", "mutbuf"), ("workspace", "mutbuf")],
                      "u32", mask, [op("const", [], "zero", "u32", value=0)], "zero")
        add("public-entry-effects-" + str(mask), packet([function], public=True), mask == 14, mask == 14)
    for kind in ("u64", "usize", "u32", "u8", "bool"):
        for comparison in ("eq", "ne", "lt", "le", "gt", "ge"):
            function = fn("f0", [("a", kind), ("b", kind)], "bool", 14,
                          [op("compare." + comparison, ["a", "b"], "result", "bool")], "result")
            valid = kind != "bool" or comparison in ("eq", "ne")
            add("compare-" + kind + "-" + comparison, packet([function]), valid,
                valid and kind in ("u64", "bool"))
    for left, right in (("u64", "usize"), ("u32", "u8"), ("u8", "bool"),
                        ("readbuf", "readbuf"), ("mutbuf", "mutbuf")):
        params = [("a", left), ("b", right)]
        if left == right == "readbuf":
            params = [("a", "readbuf")]
        args = ["a", "a" if len(params) == 1 else "b"]
        function = fn("f0", params, "bool", 14,
                      [op("compare.eq", args, "result", "bool")], "result")
        add("compare-invalid-" + left + "-" + right, packet([function]), False)
    for kind in ("u8", "usize"):
        add("unsupported-return-" + kind, packet([fn("f0", [("value", kind)], kind, 0, [], "value")]), False)
    rows.extend(resource_cases())
    if len(rows) != 142 or len({r["name"] for r in rows}) != len(rows):
        raise ValueError("complete fixed effect/type inventory required")
    return tuple(rows)


def resource_cases():
    """Only a unique readbuf may disappear; mutable origins remain mandatory."""
    def block(name, params, operations, term):
        return {"id": name, "params": [{"name": n, "type": t} for n, t in params],
                "ops": operations, "term": term}
    def jump(name, args):
        return {"op": "jump", "target": name, "args": args}
    public_params = [("source", "readbuf"), ("left", "mutbuf"), ("right", "mutbuf")]
    remaining = [("l", "mutbuf"), ("r", "mutbuf")]
    lengths = [op("buffer.len", ["l"], "nl", "usize"),
               op("buffer.len", ["r"], "nr", "usize"),
               op("int.add.wrap", ["nl", "nr"], "sum", "usize"),
               op("int.cast", ["sum"], "wide", "u64", mode="wrap"),
               op("int.cast", ["wide"], "answer", "u32", mode="wrap")]
    tail = block("next", remaining, lengths, {"op": "ret", "values": ["answer"]})
    base = fn("f0", public_params, "u32", 14, [], "unused")
    base["blocks"] = [block("b0", public_params, [], jump("next", ["left", "right"])), tail]
    rows = []
    def add(name, function, accepted, public=False):
        core = {"schema": "hepta.hia.program.v9", "module": "effect_control", "functions": [function]}
        if accepted:
            from hepta.hia_program import verify_program
            if verify_program(core).as_dict() != core:
                raise ValueError("complete resource witness changed")
        rows.append({"name": name, "packet": packet([function], public=public),
                     "accepted": accepted, "legacy": False, "core": core, "public": public})
    add("discard-readonly", deepcopy(base), True, True)
    for name, args in (("discard-mutable", ["right"]), ("swap-mutable", ["right", "left"]),
                       ("duplicate-mutable", ["left", "left"])):
        value = deepcopy(base)
        value["blocks"][0]["term"]["args"] = args
        if name == "discard-mutable":
            value["blocks"][1] = block("next", [("r", "mutbuf")],
                [op("const", [], "zero", "u32", value=0)], {"op": "ret", "values": ["zero"]})
        add(name, value, False)
    value = deepcopy(base)
    value["blocks"][1]["ops"].insert(0, op("buffer.len", ["source"], "forbidden", "usize"))
    add("use-discarded-readonly", value, False)
    value = deepcopy(base)
    value["blocks"][1] = block("next", remaining, [], jump("restored", ["source", "l", "r"]))
    value["blocks"].append(block("restored", [("rs", "readbuf"), ("rl", "mutbuf"), ("rr", "mutbuf")],
        [op("const", [], "zero", "u32", value=0)], {"op": "ret", "values": ["zero"]}))
    add("restore-discarded-readonly", value, False)

    params = [("source", "readbuf"), ("value", "u64")]
    value = fn("f0", params, "u64", 2, [], "unused")
    value["blocks"] = [block("b0", params, [], jump("next", ["value"])),
                       block("next", [("saved", "u64")], [], {"op": "ret", "values": ["saved"]})]
    add("discard-only-readonly", value, True)
    params = [("left", "mutbuf"), ("source", "readbuf"), ("right", "mutbuf")]
    value = deepcopy(base)
    value["params"] = [{"name": n, "type": t} for n, t in params]
    value["blocks"][0] = block("b0", params, [], jump("next", ["left", "right"]))
    add("discard-middle-readonly", value, True)

    value = deepcopy(base)
    value["blocks"] = [
        block("b0", public_params, [op("const", [], "condition", "bool", value=True)],
              {"op": "branch", "cond": "condition",
               "then": {"target": "kept", "args": ["source", "left", "right"]},
               "else": {"target": "dropped", "args": ["left", "right"]}}),
        block("kept", [("ks", "readbuf"), ("kl", "mutbuf"), ("kr", "mutbuf")], [],
              jump("next", ["kl", "kr"])),
        block("dropped", [("dl", "mutbuf"), ("dr", "mutbuf")], [], jump("next", ["dl", "dr"])),
        deepcopy(tail)]
    add("merge-discard-readonly", deepcopy(value), True, True)
    swapped = deepcopy(value)
    swapped["blocks"][2]["term"]["args"] = ["dr", "dl"]
    add("merge-swapped-mutable", swapped, False)
    restored = deepcopy(value)
    restored["blocks"][1]["term"]["args"] = ["ks", "kl", "kr"]
    restored["blocks"][2]["term"]["args"] = ["source", "dl", "dr"]
    restored["blocks"][3] = block("next", [("s", "readbuf"), *remaining], deepcopy(lengths),
                                  {"op": "ret", "values": ["answer"]})
    add("merge-one-missing-readonly", restored, False)
    value = deepcopy(base)
    value["blocks"][0]["term"]["args"] = ["source", "source", "left", "right"]
    value["blocks"][1] = block("next", [("s", "readbuf"), ("duplicate", "readbuf"), *remaining],
                              deepcopy(lengths), {"op": "ret", "values": ["answer"]})
    add("duplicate-readonly", value, False)
    if len(rows) != 12:
        raise ValueError("complete resource-flow witness inventory required")
    return tuple(rows)
