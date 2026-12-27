"""Check the two actual v9 private scanner helper bodies against a four-byte spec."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program

WIDTH = {"u64": 64, "usize": 64, "u8": 8}
LENGTH, OFFSET, VALUE, PROBE = z.BitVecs("length offset value observed_byte", 64)
BYTES = z.Array("initial", z.BitVecSort(64), z.BitVecSort(8))
BUFFER = object()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def word(v):
    return z.BitVecVal(v, 64)


def resize(v, bits):
    if v.size() > bits:
        return z.Extract(bits - 1, 0, v)
    return z.ZeroExt(bits - v.size(), v)


def span(start, count):
    # One extra bit lets an end index exceed 2**64-1 without wrapping.
    return z.ULE(z.ZeroExt(1, start) + count, z.ZeroExt(1, LENGTH))


def block_ops(block, args, live, observed):
    bindings = {p["name"]: arg for p, arg in zip(block["params"], args, strict=True)}
    for instr in block["ops"]:
        op, out = instr["op"], instr["out"]
        vals = [bindings[v] for v in instr["args"]]
        res = None
        if op == "buffer.len":
            require(vals[0] is BUFFER, "wrong view")
            res = LENGTH
        elif op == "int.cast":
            require(instr["attrs"] == {"mode": "wrap"}, "unknown cast")
            res = resize(vals[0], WIDTH[out[0]["type"]])
        elif op == "const":
            res = z.BitVecVal(instr["attrs"]["value"], WIDTH[out[0]["type"]])
        elif op in ("buffer.load", "buffer.store", "buffer.load.u64.le", "buffer.store.u64.le"):
            buf, at, *data = vals
            require(buf is BUFFER, "wrong buffer")
            width = 8 if op.endswith(".le") else 1
            live = z.And(live, span(at, width))
            if op.startswith("buffer.store"):
                for i in range(width):
                    byte = z.Extract(8 * i + 7, 8 * i, data[0])
                    observed = z.If(z.And(live, PROBE == at + i), byte, observed)
            else:
                # These helpers never load after a write. A changed helper
                # cannot silently reuse the initial array after a store.
                require(z.eq(observed, BYTES[PROBE]), "load after store outside model")
                items = [BYTES[at + i] for i in reversed(range(width))]
                res = items[0] if width == 1 else z.Concat(*items)
        else:
            a, b = vals
            if op in ("int.shl.checked", "int.shr.checked"):
                require(z.is_bv_value(b) and b.as_long() < a.size(), "unsupported shift")
            functions = {"int.add.wrap": lambda: a + b, "int.sub.wrap": lambda: a - b,
                         "compare.le": lambda: z.ULE(a, b), "bool.and": lambda: z.And(a, b),
                         "bit.or": lambda: a | b, "bit.and": lambda: a & b,
                         "int.shl.checked": lambda: a << b, "int.shr.checked": lambda: z.LShR(a, b)}
            res = functions[op]()
        if out:
            name, = out
            require(res is not None, "missing SSA value")
            bindings[name["name"]] = res
        else:
            require(res is None, "unbound result")
    return live, observed, bindings


def run(fn):
    is_put = fn["name"] == "f38"
    require(is_put or fn["name"] == "f39", "wrong function")
    args = [BUFFER, OFFSET, VALUE] if is_put else [BUFFER, OFFSET]
    if len(fn["blocks"]) == 1:
        entry, = fn["blocks"]
        require(fn["entry"] == entry["id"] and entry["term"]["op"] == "ret", "wrong byte helper")
        end, observed, env = block_ops(entry, args, z.BoolVal(True), BYTES[PROBE])
        result, = entry["term"]["values"]
        return None, end, observed, env[result]
    entry, yes, no = fn["blocks"]
    live, obs, entry_env = block_ops(entry, args, z.BoolVal(True), BYTES[PROBE])
    term = entry["term"]
    require(fn["entry"] == entry["id"] and term["op"] == "branch", "expected one branch")
    guard = entry_env[term["cond"]]

    def branch(block, edge):
        require(block["id"] == edge["target"] and block["term"]["op"] == "ret", "unexpected edge")
        end, byte, env = block_ops(block, [entry_env[v] for v in edge["args"]], live, obs)
        returned, = block["term"]["values"]
        return end, byte, env[returned]

    then, otherwise = branch(yes, term["then"]), branch(no, term["else"])
    return (guard, *(z.If(guard, a, b) for a, b in zip(then, otherwise, strict=True)))


def differences(fn):
    put = fn["name"] == "f38"
    guard, live, actual_byte, result = run(fn)
    # Reference is a sequence of four byte accesses. A store changes exactly
    # the still-in-range prefix on failure. The probe denotes any live byte.
    expected_byte = BYTES[PROBE]
    if put:
        for i in range(4):
            touched = z.And(span(OFFSET, i + 1), PROBE == OFFSET + i)
            expected_byte = z.If(touched, z.Extract(i * 8 + 7, i * 8, VALUE), expected_byte)
    expected_result = word(0) if put else z.ZeroExt(
        32, z.Concat(*(BYTES[OFFSET + i] for i in (3, 2, 1, 0))))
    return {**({"wide_guard": guard != span(OFFSET, 8)} if guard is not None else {}),
            "bounds_trap": live != span(OFFSET, 4),
            "returned_value": z.And(live, result != expected_result),
            "byte_after_return_or_trap": z.And(z.ULT(PROBE, LENGTH), actual_byte != expected_byte)}


def query(condition, expected):
    solver = z.SolverFor("QF_AUFBV")
    solver.set(timeout=10000)
    solver.add(condition)
    answer = solver.check()
    require(answer == expected, f"expected {expected}, got {answer}")
    return {"result": str(answer), "query_sha256": sha256(solver.sexpr().encode()).hexdigest()}


HEADER = b"hia-asm.v1 hepta.hia.program.v9 scanner_state\n"
PINS = {
    "selfhost.hepta": "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",
    "selfhost_keyword_core.hepta": "d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942",
}


def pair_from(program):
    document = program.as_dict()
    require(document["schema"] == "hepta.hia.program.v9", "expected primitive Core v9")
    pair = [fn for fn in document["functions"] if fn["name"] in ("f38", "f39")]
    require([f["name"] for f in pair] == ["f38", "f39"], "missing state helpers")
    return pair


def main():
    rows, checks = {}, {}
    raw = Path(__file__).with_name("state_fields.hepta").read_bytes()
    require(raw.startswith(HEADER) and sha256(raw).hexdigest() ==
            "52983cad74a4e556df469ed00e3377a271add3f308067c27418f3158c7fd6c57", "candidate changed")
    routines = pair_from(assemble_program(raw))
    old = None
    for name, pin in PINS.items():
        source = (ROOT / "examples/hia_bootstrap" / name).read_bytes()
        require(sha256(source).hexdigest() == pin, "unexpected baseline")
        before = assemble_program(source)
        original = pair_from(before)
        require(old is None or old == original, "original helper bodies differ")
        old = original
        begin, end = (source.index(b"\nfn " + fn + b"(") + 1 for fn in (b"f38", b"f40"))
        candidate = source[:begin] + raw[len(HEADER):] + source[end:]
        after = assemble_program(candidate)
        require(pair_from(after) == routines, "embedded helper bodies differ")
        rows[name] = {"source_sha256": pin, "original_core_sha256": before.sha256,
                      "candidate_source_sha256": sha256(candidate).hexdigest(),
                      "candidate_core_sha256": after.sha256}
    for variant, helpers in (("old", old), ("candidate", routines)):
        for fn in helpers:
            for part, condition in differences(fn).items():
                checks[variant + "/" + fn["name"] + "/" + part] = query(condition, z.unsat)
    # Deliberately erase one high bit, or leak one adjacent bit into the read.
    # The same semantic comparison must distinguish these changes.
    controls = {}
    for index, literal, obligation in ((0, 0xffffffff00000000, "byte_after_return_or_trap"),
                                       (1, 0xffffffff, "returned_value")):
        fn = deepcopy(routines[index])
        op, = [op for op in fn["blocks"][1]["ops"] if op["attrs"].get("value") == literal]
        op["attrs"]["value"] = literal ^ (1 << 32)
        controls[fn["name"] + "/mask_bit_32"] = query(differences(fn)[obligation], z.sat)
    for index in (0, 1):
        fn = deepcopy(routines[index])
        op, = [op for op in fn["blocks"][0]["ops"] if op["attrs"].get("value") == 8]
        op["attrs"]["value"] = 4
        controls[fn["name"] + "/too_short_for_word"] = query(differences(fn)["bounds_trap"], z.sat)
    print(json.dumps({"schema": "hia.scanner-state.word-refinement.v1", "sources": rows,
                      "solver": z.get_version_string(), "checks": checks, "controls": controls,
                      "model_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                      "scope": "Core helpers only, exclusive initialized buffer, 64-bit usize",
                      "machine_code_checked": False}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
