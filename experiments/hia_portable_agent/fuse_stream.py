"""Fuse two or three independent HIA stream reductions before lowering.

A caller supplies ordered (outer sign, starting column, local plan, Core)
groups on one immutable six-slot table. Only the signed combination of the
group totals is observable. The producer and executable loader live elsewhere.
"""
from __future__ import annotations

from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import packed_loop as packed
from packed_loop import loop, need
from trial_core_loop import business

PLANS = loop.proof.PLANS


def expression(signs):
    need(2 <= len(signs) <= 6 and signs[0] == "+" and set(signs) <= {"+", "-"},
         "unsigned leading coefficient")
    return "a" + "".join(s + c for s, c in zip(signs[1:], "bcdef"))


def signed_sum(values, signs):
    acc = values[0]
    for sign, x in zip(signs[1:], values[1:], strict=True):
        acc = acc + x if sign == "+" else acc - x
    return acc


def preservation(width, parts, target):
    """Induction step with arbitrary group subtotals and arbitrary row.

    The projection of zero subtotals is zero. The surrounding stream loops
    establish their own one- or two-row recurrences and memory bounds.
    """
    row = [z.BitVec(f"slot{i}", 64) for i in range(6)]
    prev = [z.BitVec(f"total{i}", 64) for i in range(len(parts))]
    narrow = lambda x: z.Extract(width - 1, 0, x)
    updated, signs = [], []
    for old, (sign, at, plan, core) in zip(prev, parts, strict=True):
        fn = loop.proof.profile(core, width, plan)
        delta = loop.proof.core_result(fn, width, row[at:at + len(fn["params"])])
        updated.append(narrow(old) + narrow(delta))
        signs.append(sign)
    fused = loop.proof.core_result(target, width, row[:len(target["params"])])
    before = signed_sum(list(map(narrow, prev)), signs)
    after = signed_sum(updated, signs)
    return loop.proof.obligation("stream_fusion", before + narrow(fused) != after, prev + row)


def fuse(parts, width, *, rows, mode, final_only):
    """Produce closed HIA emitter requests. No bytes are executed here.

    'final_only' is a context precondition, not inferred from arbitrary
    callers. Offsets are in u64 slots, relative to the same logical row.
    """
    need(mode == "stream" and type(rows) is int and rows == loop.N and final_only is True,
         "fixed independent stream with unobserved intermediates")
    need(type(width) is int and width in (32, 64), "width")
    need(2 <= len(parts) <= 3 and parts[0][0] == "+", "composition")
    coeffs = []
    inputs = []
    for sign, at, plan, core in parts:
        need(sign in ("+", "-") and type(at) is int and at == len(coeffs), "contiguous groups")
        fn = loop.proof.profile(core, width, plan)
        coeffs.append(sign)
        for op in fn["blocks"][0]["ops"]:
            plus = op["op"] == "int.add.wrap"
            coeffs.append("+" if plus == (sign == "+") else "-")
        need(len(coeffs) <= 6, "row extent")
        inputs.append([sign, at, plan, core.sha256])
    plan = expression(coeffs)
    _, core = business(plan, width)
    target = loop.proof.profile(core, width, plan)
    step = preservation(width, parts, target)
    requests = dict(split=loop.packet(plan, width, "stream", "split").hex(),
                    packed=packed.request(core, width, plan).hex())
    return dict(plan=plan, width=width, inputs=inputs, core=core.sha256, requests=requests,
                step_unsat=step["smt2_sha256"])


def partition(plan, width):
    """Corpus fixture: 4 = 2+2, 5 = 2+3, 6 = 2+2+2."""
    need(plan in PLANS and 7 <= len(plan) <= 11, "four to six columns")
    signs = "+" + plan[1::2]
    parts = []
    at = 0
    while at < len(signs):
        size = 3 if len(signs) - at == 3 else 2
        sign = signs[at]
        local = expression(["+" if s == sign else "-" for s in signs[at:at + size]])
        _, core = business(local, width)
        parts.append((sign, at, local, core))
        at += size
    return parts


def check():
    records = []
    failures = 0
    for _, width, plan in loop.base.TRIPLES:
        if len(plan) < 7:
            continue
        parts = partition(plan, width)
        result = fuse(parts, width, rows=loop.N, mode="stream", final_only=True)
        need(result["plan"] == plan, "group reconstruction")
        records.append(result)
        # A changed sign in the fused Core must have an arithmetic witness.
        other = plan[:-2] + ("+" if plan[-2] == "-" else "-") + plan[-1]
        fn = loop.proof.profile(business(other, width)[1], width, other)
        try:
            preservation(width, parts, fn)
        except ValueError as exc:
            need(str(exc).startswith("counterexample stream_fusion "), "expected SAT")
            failures += 1
        else:
            raise ValueError("accepted a sign change")
    need(len(records) == failures == 112, "corpus coverage")
    a, b, c = partition("a-b+c-d+e-f", 64)
    bad = [([a, b, c], "chain", loop.N, True), ([a, b, c], "stream", loop.N - 1, True),
           ([a, b, c], "stream", loop.N, False), ([a, c], "stream", loop.N, True),
           ([a, b, ("+", 4, "a+b", c[3])], "stream", loop.N, True),
           ([a, b, ("+", 4, "a-b", business("a-b", 32)[1])], "stream", loop.N, True)]
    for groups, mode, n, hidden in bad:
        try:
            fuse(groups, 64, rows=n, mode=mode, final_only=hidden)
        except ValueError:
            continue
        raise ValueError("accepted an invalid context")
    return dict(groups=records, step_unsat=len(records), changed_sign_sat=failures,
                rejected_contexts=len(bad), solver=z.get_version_string())


if __name__ == "__main__":
    import json
    print(json.dumps(check(), sort_keys=True, separators=(",", ":")))
