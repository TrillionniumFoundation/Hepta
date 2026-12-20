"""Author one fixed HCSN readout over opt-in Core v10 finite binary64.

This is only the public 166-word / feature-major 8-by-10 readout. Features
are supplied by the caller; no state encoder, reset, belief, continuation
policy, model evaluation or NDU acceptance is performed by this program.
All finite checks and all 160 arithmetic operations execute as HIA opcodes.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly

SCHEMA = "hepta.hia.program.v10"
MAGIC = 0x0000000030314648  # little-endian ASCII HF10 followed by four zero bytes
WEIGHT_WORDS = 166
FEATURES = 8
OUTPUTS = 10
HEADER_BYTES = 32
INPUT_BYTES = HEADER_BYTES + 8 * (WEIGHT_WORDS + FEATURES)
OUTPUT_BYTES = 8 * OUTPUTS
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "examples/hia_f64/hcsn_readout_v1.hepta"


def document():
    serial = 0

    def value(typ):
        nonlocal serial
        result = {"name": "v" + str(serial), "type": typ}
        serial += 1
        return result

    def emit(ops, opcode, args, typ=None, **attrs):
        output = [] if typ is None else [value(typ)]
        ops.append({"op": opcode, "args": args, "out": output, "attrs": attrs})
        return None if not output else output[0]["name"]

    def constant(ops, typ, item):
        return emit(ops, "const", [], typ, value=item)

    def block(name, params, ops, term):
        return {"id": name, "params": params, "ops": ops, "term": term}

    def branch(cond, target, args, refusal):
        return {"op": "branch", "cond": cond,
                "then": {"target": target, "args": args},
                "else": {"target": refusal, "args": []}}

    params = [value("readbuf"), value("mutbuf"), value("mutbuf")]
    names = [p["name"] for p in params]
    ops = []
    sizes = [emit(ops, "buffer.len", [name], "usize") for name in names]
    expected = [constant(ops, "usize", size) for size in (INPUT_BYTES, OUTPUT_BYTES, 0)]
    same = [emit(ops, "compare.eq", [a, b], "bool") for a, b in zip(sizes, expected)]
    lengths = emit(ops, "bool.and", [same[0], same[1]], "bool")
    lengths = emit(ops, "bool.and", [lengths, same[2]], "bool")
    blocks = [block("b0", params, ops, branch(lengths, "b1", names, "b2"))]

    header_params = [value("readbuf"), value("mutbuf"), value("mutbuf")]
    header_names = [p["name"] for p in header_params]
    ops = []
    comparisons = []
    for index, expected_value in enumerate((MAGIC, WEIGHT_WORDS, FEATURES, OUTPUTS)):
        at = constant(ops, "usize", index * 8)
        observed = emit(ops, "buffer.load.u64.le", [header_names[0], at], "u64")
        wanted = constant(ops, "u64", expected_value)
        comparisons.append(emit(ops, "compare.eq", [observed, wanted], "bool"))
    header_ok = comparisons[0]
    for comparison in comparisons[1:]:
        header_ok = emit(ops, "bool.and", [header_ok, comparison], "bool")
    blocks.append(block("b1", header_params, ops, branch(header_ok, "b3", header_names, "b4")))

    ops = []
    error = constant(ops, "u32", 1)
    blocks.append(block("b2", [], ops, {"op": "ret", "values": [error]}))

    readout_params = [value("readbuf"), value("mutbuf"), value("mutbuf")]
    readout_names = [p["name"] for p in readout_params]
    ops = []
    words = []
    # Validate every one of the original 166 finite words, including the
    # protected 76-word core, without modifying any input byte.
    for index in range(WEIGHT_WORDS + FEATURES):
        at = constant(ops, "usize", HEADER_BYTES + index * 8)
        bits = emit(ops, "buffer.load.u64.le", [readout_names[0], at], "u64")
        words.append(emit(ops, "f64.from_bits.checked", [bits], "f64"))

    results = []
    for output in range(OUTPUTS):
        # Original public HCSN codec is feature-major and bias-first.
        # Every multiply and then every add rounds separately. Do not fuse,
        # reassociate, transpose or convert through a host float.
        accumulator = words[156 + output]
        for feature in range(FEATURES):
            product = emit(ops, "f64.mul.rne.checked",
                           [words[76 + 10 * feature + output], words[WEIGHT_WORDS + feature]], "f64")
            accumulator = emit(ops, "f64.add.rne.checked", [accumulator, product], "f64")
        results.append(emit(ops, "f64.to_bits", [accumulator], "u64"))

    # No output is touched until every input and every result is finite.
    for output, bits in enumerate(results):
        at = constant(ops, "usize", output * 8)
        emit(ops, "buffer.store.u64.le", [readout_names[1], at, bits])
    ok = constant(ops, "u32", 0)
    blocks.append(block("b3", readout_params, ops, {"op": "ret", "values": [ok]}))

    ops = []
    error = constant(ops, "u32", 2)
    blocks.append(block("b4", [], ops, {"op": "ret", "values": [error]}))
    return {"schema": SCHEMA, "module": "hcsn_readout_f64_v1",
            "functions": [{"name": "f0", "params": params, "returns": ["u32"],
                           "effects": ["read", "write", "trap"], "entry": "b0", "blocks": blocks}]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw = render_assembly(document()).encode("utf-8")
    if args.check:
        if OUTPUT_PATH.read_bytes() != raw:
            raise SystemExit("current fixed readout source differs from its author")
    else:
        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_PATH.write_bytes(raw)


if __name__ == "__main__":
    main()
