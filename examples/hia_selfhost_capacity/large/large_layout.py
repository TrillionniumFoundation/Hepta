# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Integer layout proof for the m0 four-, five- and six-scalar return paths."""

import argparse
import json
from pathlib import Path
import re
import sys

REVIEWED = tuple("modulem0_f"+str(n) for n in (1, 2, 4, 5, 6, 8, 9, 10, 16, 17, 18,
                                               35, 36, 37, 39, 66, 68, 69, 93, 94, 95,
                                               103, 105, 106, 114))
PIN = "f40943aa51894a3a973280b9410a38557fee83070ec68390dab27a2fe8f993e0"
SHARED = tuple("f"+str(n) for n in (16, 18, 35, 36, 37, 39, 69, 95, 96, 98, 106))
HELPERS = {"tuple_limit": "large_limit", "six_scalar": "large_results",
           "f15": "modulem0_f15", "f96": "modulem0_f96", "f98": "modulem0_f98",
           "result_prefix": "result_prefix", "result_stack": "result_stack"}


def interpreter(frags, six):
    # Retain the evaluator's entry names. Its three small-only limit functions
    # are parsed for compatibility but never queried for m0.
    functions = []
    for name in six.TRANSLATED:
        original = HELPERS.get(name, name)
        text = frags[original].replace("modulem0_", "")
        functions.append(text.replace("fn "+original+"(", "fn "+name+"("))

    class M0(six.LayoutIR):
        def op(self, name, args, attrs):
            if name == "buffer.load.u64.le":
                six.need(args == ["W", "72"], "function ordinal slot")
                return "j"
            if name == "compare.gt" and all(a.isdecimal() for a in args):
                return str(int(args[0]) > int(args[1])).lower()
            if name == "call" and attrs["function"] == "f37" and args[1].startswith("(+ F "):
                self.scanned.append(args[1])
            return super().op(name, args, attrs)

    return M0("\n".join(functions))


def build(frags, six):
    ir = interpreter(frags, six)

    def pure(name, *args):
        result, err = ir.evaluate(name, *args)
        six.need(err == "0", name)
        return result

    def define(name, value):
        return f"(define-fun {name} () Int {value})"

    def variables(*names):
        return [f"(declare-const {name} Int)" for name in names]

    def integer(name, condition, control=False):
        expected = "sat" if control else "unsat"
        test = condition if control else f"(not {condition})"
        return name, expected, "\n".join(["(set-logic QF_LIA)", *base, f"(assert {test})", "(check-sat)", ""])

    limit = pure("tuple_limit", "W")
    base = [*variables("version", "format", "j", "m", "x", "y", "a", "i", "k", "n",
                       *(f"t{u}" for u in range(6))),
            "(assert (and (<= 0 j 1023) (<= 0 m 2047) (<= 0 x m) (<= 0 y m) (<= 0 a 15)"
            " (<= 0 n 6) (<= 0 i 5) (<= 0 k 5)))",
            define("F", "(+ 4096 (* 320 j))"), define("D", pure("f15", "W")),
            define("S", pure("result_stack", "W")),
            define("P", f"(+ {pure('result_prefix', 'i')} (* 16 i))"),
            define("Q", f"(+ {pure('result_prefix', 'k')} (* 16 k))"),
            define("R", "(+ 1216 (* 8 i))"), define("T", "(+ F 192 (* 8 i))"),
            define("O", "(+ F 272 (* 8 i))"), define("A", "(* 16 a)"),
            define("Z", "(+ S (* 16 i))"), define("L", "(- D 32 (* 16 x))"),
            define("M", "(- D 32 (* 16 y))")]
    yield integer("domain_nonempty", "(and (= n 6) (= j 1023) (= m 2047) (= x m))", True)
    yield integer("m0_profile", f"(= {limit} (ite (and (= version 9) (= format 2)) 6 3))")
    for n in range(7):
        ir.scanned = []
        rv, err = ir.evaluate("six_scalar", "W", "F", str(n))
        # Ordered addresses on the all-scalar path. The first non-scalar terminates it.
        visited = [f"(+ F {192+8*u})" for u in range(n)] if n > 3 else []
        six.need(ir.scanned == visited, ("scan range", n, ir.scanned))
        all_scalar = "(and " + " ".join(
            f"(=> (< {u} n) (or (<= 1 t{u} 5) (<= 10 t{u} 16)))" for u in range(6)) + ")"
        predicted = f"(ite (and (> n 3) (not {all_scalar})) 3 0)"
        yield integer(f"guard_{n}", f"(=> (= n {n}) (and (= {rv} 0) (= {err} {predicted})))")
    yield integer("arithmetic_fits", "(and " + " ".join(sorted(ir.bounds)) + ")")
    yield integer("record_bounds", "(and (<= 4096 F) (<= (+ F 192) T) (<= (+ T 8) (+ F 240))"
                  " (<= (+ F 272) O) (<= (+ O 8) (+ F 320) 331776) (= (mod T 8) 0) (= (mod O 8) 0))")
    yield integer("record_order", "(=> (< i k) (and (<= (+ T 8) (+ F 192 (* 8 k)))"
                  " (<= (+ O 8) (+ F 272 (* 8 k)))))")
    yield integer("scratch_bounds", "(and (ite (< i 3) (<= 296 P 328) (<= 1120 P 1152))"
                  " (or (<= (+ P 16) 432) (<= 1032 P)) (<= (+ P 16) 1168 1216 R)"
                  " (<= (+ R 8) 1264 4096) (= (mod P 8) 0) (= (mod R 8) 0))")
    yield integer("scratch_order", "(=> (< i k) (and (<= (+ P 16) Q) (<= (+ R 8) (+ 1216 (* 8 k)))))")
    yield integer("return_offsets", "(= S (ite (= n 6) 480 (ite (> n 3) 496 512)))")
    yield integer("frame_bounds", "(and (= D (+ 608 (* 16 m))) (<= 608 D 33360) (= (mod D 16) 0)"
                  " (<= 0 A) (<= (+ A 16) 256 S) (<= (+ S (* 16 n)) 576 L)"
                  " (<= (+ L 16) (- D 16)) (=> (< i n) (and (<= S Z) (<= (+ Z 16) 576)"
                  " (= (mod Z 16) 0))))")
    yield integer("frame_order", "(and (=> (< x y) (<= (+ M 16) L))"
                  " (=> (< i k n) (<= (+ Z 16) (+ S (* 16 k)))))")
    yield integer("displacement32", "(and (<= (- 2147483648) (- A D) 0)"
                  " (<= (- 2147483648) (- L D) 0) (=> (< i n) (<= (- 2147483648) (- Z D) 0)))")
    for n in (4, 5, 6):
        setup = [*base, f"(assert (= n {n}))", "(declare-const mem0 (Array Int Int))",
                 "(declare-const values (Array Int Int))", "(declare-const later (Array Int Int))"]
        for v in ("id", "p"):
            symbols = [v+str(h) for h in range(n)]
            setup.extend(variables(*symbols))
            setup.append("(assert (distinct " + " ".join(symbols) + "))")
            setup.extend(f"(assert (<= 0 {z} {'m' if v=='id' else n-1}))" for z in symbols)

        def store(i, address, value):
            setup.append(f"(define-fun mem{i+1} () (Array Int Int) (store mem{i} {address} {value}))")

        for h in range(n):
            store(h, f"(+ S {16*h})", f"(select values p{h})")
        for h in range(n):
            store(n+h, f"(- D 32 (* 16 id{h}))", f"(select mem{n+h} (+ S {16*h}))")
        # Six slots starting at 480 cover all possible second-call scalar writes.
        for h in range(6):
            store(2*n+h, str(480+16*h), f"(select later {h})")
        tests = " ".join(f"(= (select mem{2*n+6} (- D 32 (* 16 id{h}))) (select values p{h}))"
                         for h in range(n))
        wrong = f"(distinct (select mem{2*n+6} (- D 32 (* 16 id0))) (select values p1))"
        for name, test, expected in [("two_calls", f"(not (and {tests}))", "unsat"),
                                     ("control_swap", wrong, "sat")]:
            yield f"{name}_{n}", expected, "\n".join(["(set-logic QF_AUFLIA)", *setup,
                                                       f"(assert {test})", "(check-sat)", ""])
    for name, witness in {
        "old_origin_hits_fourth_type": "(and (= i 3) (= (+ F 216) T))",
        "old_scratch_hits_mode": "(= (+ 400 (* 8 4)) 432)",
        "old_stack_five_hits_first_local": "(and (= x m) (= (+ 512 (* 16 4)) L))",
        "six_at_496_hits_first_local": "(and (= x m) (= (+ 496 (* 16 5)) L))",
        "seventh_type_hits_name": "(= (+ F 192 (* 8 6)) (+ F 240))",
        "seventh_origin_exits_table": "(and (= j 1023) (= (+ F 272 (* 8 6)) 331776))",
    }.items():
        yield integer("control_"+name, witness, True)


def proof(source, live, six_path, dump, controls):
    sys.path[:0] = [str(six_path.resolve()), str(live.resolve())]
    import six_layout as six
    from scalar_smt import solve, library
    text = source.read_bytes().decode("ascii")
    frags = {}
    for item in re.finditer(r"^fn (\w+)\(.*?^end$", text, re.S | re.M):
        name = item.group(1)
        six.need(name not in frags, "duplicate helper")
        frags[name] = item.group(0)
    reviewed = six.digest("\n".join(frags[n] for n in REVIEWED)+"\n")
    six.need(reviewed == PIN, "m0 source drift requires layout review")
    for name in SHARED:
        six.need(frags["modulem0_"+name].replace("modulem0_", "") == frags[name],
                 ("shared helper drift", name))
    if controls:
        for name, old, new, target in [
            ("large_limit", '{"value":9}', '{"value":8}', "m0_profile"),
            ("modulem0_f15", '{"value":576}', '{"value":560}', "frame_bounds"),
            ("modulem0_f96", '{"value":4}', '{"value":6}', "guard_4"),
            ("modulem0_f98", '{"value":16}', '{"value":17}', "guard_5"),
            ("result_prefix", '{"value":1072}', '{"value":1080}', "scratch_bounds"),
            ("result_stack", '{"value":480}', '{"value":496}', "frame_bounds"),
        ]:
            six.need(frags[name].count(old) == 1, "missing control site")
            mutant = dict(frags, **{name: frags[name].replace(old, new)})
            query = next(q for t, _, q in build(mutant, six) if t == target)
            six.need(solve(query.encode("ascii")) == "sat", ("undetected change", target))
        # Off-by-one scans must fail the exact sequence check before the SMT call.
        for old, new in [('{"value":3}', '{"value":4}'), ('{"value":192}', '{"value":200}')]:
            text2 = frags["large_results"].replace(old, new, 1)
            try:
                list(build(dict(frags, large_results=text2), six))
            except ValueError as exc:
                six.need(exc.args[0][0] == "scan range", str(exc))
            else:
                raise ValueError("undetected scan change")
    if dump is not None:
        dump.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, expected, query in build(frags, six):
        if dump is not None:
            (dump/(name+".smt2")).write_text(query, encoding="ascii")
        result = solve(query.encode("ascii"))
        six.need(result == expected, (name, result, expected))
        rows.append({"name": name, "query_sha256": six.digest(query), "status": result})
    six.need(len({r["query_sha256"] for r in rows}) == len(rows), "duplicate query")
    return {"schema": "hepta.m0.layout.v1", "scope": "m0 integer slots and abstract scalar transport",
            "solver": library().Z3_get_full_version().decode("ascii"), "source_sha256": six.digest(text),
            "reviewed_sha256": reviewed, "reviewed": REVIEWED, "translated": sorted(HELPERS.values()),
            "shared_after_prefix_removal": SHARED, "queries": rows,
            "theorems": sum(r["status"] == "unsat" for r in rows),
            "sat_checks": sum(r["status"] == "sat" for r in rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--live", type=Path, default=Path("examples/hia_selfhost_capacity/live"))
    parser.add_argument("--six", type=Path, default=Path(__file__).resolve().parent.parent/"six")
    parser.add_argument("--dump", type=Path)
    parser.add_argument("--check-controls", action="store_true")
    args = parser.parse_args()
    print(json.dumps(proof(args.source, args.live, args.six, args.dump, args.check_controls),
                     sort_keys=True, indent=2))
