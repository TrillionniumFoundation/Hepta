"""Read-only replay of the original inventory_cache report with a longer Z3 budget.

Only the pinned four-row addressing query gets a 60 s budget. Its exact
SMT-LIB input must still match the prior independently fixed proof receipt.
No compiler, native candidate, or timing harness is executed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory_cache import (identity, approved, original, training, summary, need, wire,
                             wide, base, loop, N, HORIZONS, REQUEST, pin)


def bounds(bits, expected):
    need(bits == 256, "only the certified AVX2 inventory plan")
    # Reconstruct wide_fusion.bounds with the same names and assertion order.
    block, ptr = z.BitVecs("block ptr", 64)
    remaining = N - 4*block
    at = ptr + 192*block
    pre = z.And(z.ULT(block, N//4), z.ULE(ptr, base.FULL - loop.SPAN), ptr & 7 == 0)
    bad = [z.ULT(remaining, 4), z.UGE(remaining-4, remaining),
           (remaining-4 != 0) != z.ULT(block+1, N//4),
           z.ULT(at, ptr), z.UGT(at+192, ptr+loop.SPAN), at+192 != ptr + 192*(block+1)]
    for offset in range(0, 192, bits//8):
        addr = at + offset
        end = addr + bits//8
        bad.extend([z.ULT(addr, at), z.ULT(end, addr), z.UGT(end, at+192), addr & 7 != 0])
    bad = z.And(pre, z.Or(*bad))
    script = ["(set-logic QF_BV)"]
    script.extend(f"(declare-fun {v.decl().name()} () (_ BitVec 64))" for v in (block, ptr))
    script.extend(["(assert " + bad.sexpr() + ")", "(check-sat)", ""])
    smt = "\n".join(script)
    digest = pin(smt.encode("ascii"))
    need(digest == expected, "changed four-row SMT script")
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=60000, random_seed=0)
    solver.from_string(smt)
    result = solver.check()
    if result == z.unknown:
        raise ValueError("unresolved four_row_bounds: " + solver.reason_unknown())
    need(result == z.unsat, "counterexample four_row_bounds")
    return dict(name="four_row_bounds", result="unsat", smt2_sha256=digest)


def replay(path, context):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "report size")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int and
         0 <= report["seed"] < 1 << 32, "canonical report")
    need(all(report[k] == v for k, v in identity(context).items()), "identity")
    offer, proof = approved(context)
    need(offer == original.propose(context), "verified request")
    plan = offer["binding"]["plan"]
    text = wide.prefix(256)+wide.tail(plan, 64)
    need(pin(text) == proof["text"] and wide.transition(256, 64, plan, text) == proof["step"]
         and bounds(256, proof["reads"]["smt2_sha256"]) == proof["reads"], "approved arithmetic")
    for expected, row in zip(training(), report["training"], strict=True):
        need(all(row[k] == v for k, v in expected.items()), "training data or order")
    for j, (n, trace) in enumerate(zip(2*HORIZONS, report["traces"], strict=True)):
        seed = report["seed"]*4+j
        need(trace["tables"] == [meta for _, meta in original.holdout(seed)] and
             trace["order"] == pin(wire(list(original.sequence(seed, n)))), "test tables and order")
    metrics = summary(report)
    need(metrics == report["metrics"], "statistics")
    return metrics


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replay", type=Path, required=True)
    args = cli.parse_args()
    sys.stdout.buffer.write(wire(replay(args.replay, json.loads(REQUEST.read_bytes())))+b"\n")
