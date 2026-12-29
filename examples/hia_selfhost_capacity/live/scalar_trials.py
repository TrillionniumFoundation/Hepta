# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay Core-level transformations. No compiler, linker or emitted program required."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scalar_equivalence import graph, digest, wire, check, require
from scalar_smt import miter, solve, library

LIVE = Path.cwd()/"examples/hia_selfhost_capacity/live"
sys.path[:0] = [str(LIVE), str(Path.cwd())]
# These imports supply the programs under test, never the proof checker.
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from schedule_runs import reductions, arbitrary, inverse, fanout, WORDS
from prune_runs import returned, rotating, short
from pressure_limit import make
import schedule
import prune


def fixture():
    source = (HERE/"scalar-example.hia.inc").read_bytes()
    raw = assemble_program(source).canonical_bytes
    obj = json.loads(raw)
    f, = obj["functions"]
    rows = f["blocks"][0]["ops"]
    ids = [1, 3, 0, 4, 5, 2, 6]
    f["blocks"][0]["ops"] = [rows[i] for i in (1, 3, 0, 4, 5)]
    after = verify_program(wire(obj)).canonical_bytes
    f["blocks"][0]["ops"][3]["args"].reverse()
    reversed_sub = verify_program(wire(obj)).canonical_bytes
    return {"before": raw, "after": after, "order": wire(ids), "swapped": reversed_sub}


def trials():
    for word in WORDS:
        for n in (2, 3, 7, 8, 9, 10, 16, 32, 64, 128, 256):
            raw, ids = reductions(word, n)
            yield "schedule", raw, ids
            changed = schedule.order(schedule.expected(json.loads(raw), ids))
            yield "schedule", changed, inverse(ids)
        for i in range(24):
            raw = fanout(word, 3+i*2, 1037+i, i % 4 == 0)
            yield "schedule", raw, arbitrary(raw, 2209+i)
        for n in range(1, 7):
            raw = rotating(n, word, n % 6, 12, 40)
            for arg in range(n):
                yield "prune", returned(raw, "arg"+str(arg)), None
            for label in ("v0", "v16", "v38"):
                yield "prune", returned(raw, label), None
        for n in (8, 12, 48, 128, 512):
            for i in range(3):
                yield "prune", fanout(word, n, 130+i, i == 2), None
        yield "prune", short(word), None
    ids = [0]
    for i in range(1, 4096):
        ids.extend([i, 4095+i])
    yield "schedule", make(8192, "u64", True), ids+[8191]


def compare(before, after, mode, ids):
    proof = check(before, after, mode, ids)
    text = miter(graph(before), graph(after))
    result = solve(text)
    require(result == "unsat", f"counterexample check returned {result}")
    return dict(proof, smt2=digest(text), bytes=len(text), counterexample=result)


def controls():
    f = fixture()
    ids = json.loads(f["order"])
    mode = "schedule_prune"
    summary = {}
    before = f["before"]
    after = f["after"]

    def reject(label, expected, a=before, b=after, order=ids, smt=None):
        try:
            check(a, b, mode, order)
        except ValueError as exc:
            require(str(exc) == expected, (label, str(exc)))
        else:
            raise ValueError("accepted "+label)
        row = dict(declined=expected)
        if smt:
            verify_program(a)
            verify_program(b)
            text = miter(graph(a), graph(b))
            row.update(smt2=digest(text), counterexample=solve(text))
            require(row["counterexample"] == smt, (label, row))
        summary[label] = row

    good = compare(before, after, mode, ids)
    reject("subtraction_reversed", "undeclared edit", b=f["swapped"], smt="sat")
    reject("opcode", "undeclared edit", b=after.replace(b"int.sub.wrap", b"int.mul.wrap"), smt="sat")
    reject("output", "interface or empty input", b=returned(after, "a"), smt="sat")
    # A relabeling preserves the function but lies outside this edit contract.
    reject("renamed", "undeclared edit", b=after.replace(b'"plus"', b'"alpha"'), smt="unsat")
    reject("unpruned", "undeclared edit", b=before, smt="unsat")
    reject("misordered", "undeclared edit", order=list(range(len(ids))), smt="unsat")
    # The final two ops would disappear. Their order still has to be legal.
    reject("dependency_erased", "dependency", order=ids[:-2]+[6, 2])
    reject("duplicate", "permutation", order=ids[:-1]+[ids[0]])
    reject("missing", "permutation", order=ids[1:])
    reject("out_of_range", "permutation", order=ids[:-1]+[len(ids)])
    reject("boolean", "permutation", order=[True]+ids[1:])
    reject("float", "permutation", order=[1.0]+ids[1:])
    bad = json.loads(after)
    ops = bad["functions"][0]["blocks"][0]["ops"]
    ops[0], ops[1] = ops[1], ops[0]
    reject("forward_operand", "operand before definition", b=wire(bad))
    bad = json.loads(before)
    fn = bad["functions"][0]
    fn["effects"] = ["trap"]
    fn["blocks"][0]["ops"][2]["op"] = "int.mul.checked"
    trapping = verify_program(wire(bad)).canonical_bytes
    reject("trapping_dead_value", "effects", a=trapping)
    reject("different_width", "interface or empty input", b=after.replace(b'"u8"', b'"u32"'))
    reject("wrong_type", "SSA definition", b=after.replace(b'"u8"', b'"u32"', 1))
    reject("incomplete_operation", "total scalar operation", b=after.replace(b"int.sub.wrap", b"int.div.checked"))
    reject("duplicate_json_key", "repeated key", b=b'{"module":"different",'+after[1:])
    return good, summary


def run():
    example, refusals = controls()
    rows = []
    counts, projections = Counter(), Counter()
    biggest = None
    for mode, raw, ids in trials():
        start = verify_program(raw).as_dict()
        data = start if mode == "prune" else schedule.expected(start, ids)
        if mode == "prune":
            data = prune.expected(data)
        target = schedule.order(data)
        verify_program(target)
        row = compare(raw, target, mode, ids)
        counts[mode] += 1
        projections[mode] += int(not row["after"])
        if row["before"] == 8192:
            biggest = row
        rows.append(row)
        if mode == "schedule":
            joint = schedule.order(prune.expected(data))
            verify_program(joint)
            row = compare(raw, joint, "schedule_prune", ids)
            rows.append(row)
            counts[row["mode"]] += 1
            projections[row["mode"]] += int(not row["after"])
    require(counts == {"prune": 220, "schedule": 185, "schedule_prune": 185}, "coverage")
    require(biggest and biggest["input_bits"] == 128, "8192 case")
    return dict(schema="hepta.hia.scalar-equivalence.trials.v1", cases=counts, projections=projections,
                words=Counter(r["word"] for r in rows), input_bits=sorted({r["input_bits"] for r in rows}),
                z3=library().Z3_get_full_version().decode("ascii"), expected_unsat=len(rows),
                checks=digest(wire(rows)), example=example, largest=biggest, refusals=refusals,
                source={f: digest((HERE/f).read_bytes()) for f in
                        ("scalar_equivalence.py", "scalar_smt.py", "scalar-example.hia.inc", "scalar_trials.py")},
                generated_by={f: digest((LIVE/f).read_bytes()) for f in
                              ("schedule_runs.py", "prune_runs.py", "pressure_limit.py", "schedule.py", "prune.py")},
                observation="same returned word with sufficient resources", generated_code_executed=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", choices=["before", "after", "order", "swapped"])
    args = parser.parse_args()
    if args.fixture:
        sys.stdout.buffer.write(fixture()[args.fixture])
    else:
        print(json.dumps(run(), indent=2, sort_keys=True))
