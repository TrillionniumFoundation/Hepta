# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay integer layout theorems for the six-scalar v9 selfhost_exec profile."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

# These functions were inspected manually. Require a fresh inspection on source drift.
REVIEWED = ("f1 f6 f8 f9 f10 f16 f17 f18 f35 f36 f37 f39 f66 f68 f69 f93 f94 f95 "
            "f103 f105 f106 f114 f121 parameter_limit argument_limit").split()
PIN = "66b5872a7ffc16c43a14854c9dcaab00e72c4be896d4f1d2d6ad7cb523db83e4"
TRANSLATED = ("tuple_limit result_prefix result_stack f96 f98 six_scalar f15 "
              "allow_extra argument_limit parameter_limit").split()
MAX = 2**64 - 1


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(text):
    return sha256(text.encode("ascii")).hexdigest()


def body(source, name):
    rows = re.findall(r"^fn " + re.escape(name) + r"\(.*?^end$", source, re.M | re.S)
    need(len(rows) == 1, name)
    return rows[0]


def parts(invocation):
    name, args = invocation.removesuffix(")").split("(")
    return name, [a.split(":")[0] for a in args.split(",") if a]


class LayoutIR:
    """Small symbolic evaluator for the selected helpers. No instruction emission or native code."""
    def __init__(self, source):
        self.fn = {}
        for name in TRANSLATED:
            lines = body(source, name).splitlines()
            blocks = {}
            self.fn[name] = lines[0].split("entry(")[1][:-1], blocks
            for line in lines[1:-1]:
                if line.startswith("block "):
                    block, parameters = parts(line[6:])
                    need(block not in blocks, block)
                    instructions = []
                    blocks[block] = parameters, instructions
                else:
                    instructions.append(line.strip())
        self.loads = {"1048568": "version", "640": "explicit", "232": "format",
                      "1032": "tag", "288": "n", "72": "j", "96": "ordinal",
                      "(+ F 264)": "entryid",
                      "(+ (+ 4096 (* j 320)) 40)": "m"}
        self.loads.update({f"(+ F {192+8*i})": f"t{i}" for i in range(6)})
        self.bounds = set()

    def op(self, name, args, attrs):
        if name == "const":
            v = attrs["value"]
            if type(v) is bool:
                return str(v).lower()
            need(type(v) is int and 0 <= v <= MAX, "constant")
            return str(v)
        if name == "call":
            fn = attrs["function"]
            if fn in ("f37", "f39"):
                need(args[0] == "W" and args[1] != "72", fn)
                need((fn == "f39") == (args[1] in ("232", "96")), "load width changed")
                return self.loads[args[1]]
            need(fn in ("f96", "f98", "tuple_limit", "allow_extra"), fn)
            result, err = self.evaluate(fn, *args)
            need(err == "0", "unexpected state change")
            return result
        if name == "buffer.load":
            need(args == ["W", "72"], args)
            return self.loads[args[1]]
        if name == "int.cast":
            need(args == ["j"] and attrs == {"mode": "wrap"}, "only j:u8 to u64")
            return args[0]
        op = {"int.mul.wrap": "*", "int.add.wrap": "+", "compare.le": "<=", "compare.lt": "<",
              "compare.eq": "=", "compare.gt": ">", "compare.ge": ">=", "bool.and": "and",
              "bool.or": "or", "bool.not": "not", "compare.ne": "distinct", "select": "ite"}[name]
        if op in ("+", "*") and all(a.isdecimal() for a in args):
            a, b = map(int, args)
            return str((a+b if op == "+" else a*b) & MAX)
        if op == "<" and all(a.isdecimal() for a in args):
            return str(int(args[0]) < int(args[1])).lower()
        expr = f"({op} {' '.join(args)})"
        if op in ("+", "*"):
            self.bounds.add(f"(<= 0 {expr} {MAX})")
        return expr

    def evaluate(self, name, *args):
        entry, blocks = self.fn[name]

        def visit(label, inputs, depth, err):
            need(depth <= 24, "loop bound exceeded")
            params, lines = blocks[label]
            env = dict(zip(params, inputs, strict=True))

            def follow(edge):
                key, variables = parts(edge)
                return visit(key, [env[a] for a in variables], depth+1, err)

            for index, line in enumerate(lines):
                if line.startswith("ret("):
                    need(index == len(lines)-1, "return")
                    return env[line[4:-1]], err
                if line.startswith("branch "):
                    need(index == len(lines)-1, "branch")
                    _, flag, yes, no = line.split()
                    condition = env[flag]
                    if condition in ("true", "false"):
                        return follow(yes if condition == "true" else no)
                    return tuple(f"(ite {condition} {x} {y})" if x != y else x
                                 for x, y in zip(follow(yes), follow(no), strict=True))
                dst, rhs = line.split(" = ")
                expr, _, annotations = rhs.partition(" ")
                op, variables = parts(expr)
                values = [env[a] for a in variables]
                attrs = json.loads(annotations or "{}")
                key, typ = dst.split(":")
                need(typ in ("u8", "u64", "usize", "bool") and key not in env, dst)
                if op == "call" and attrs["function"] == "f35":
                    need(err == "0" and values[0] == "W", line)
                    # With no previous error f35 sets the sticky code and returns zero.
                    err, env[key] = values[1], "0"
                else:
                    env[key] = self.op(op, values, attrs)
            raise ValueError("missing terminator")

        return visit(entry, args, 0, "0")


def obligations(ir):
    def pure(name, *args):
        result, err = ir.evaluate(name, *args)
        need(err == "0", name)
        return result

    def decl(names):
        return [f"(declare-const {x} Int)" for x in names.split()]

    def define(key, expr):
        return f"(define-fun {key} () Int {expr})"

    def check(name, theory, setup, condition, control=False):
        expect = "sat" if control else "unsat"
        lines = [f"(set-logic {theory})", *setup, f"(assert {condition})", "(check-sat)"]
        return name, expect, "\n".join(lines)+"\n"

    def theorem(name, condition):
        return check(name, "QF_LIA", base, f"(not {condition})")

    limit = pure("tuple_limit", "W")
    stack = pure("result_stack", "W")
    frame = pure("f15", "W")
    guard, err = ir.evaluate("six_scalar", "W", "F", "n")
    arg_reject = pure("argument_limit", "W", "mode", "arg", "kind")
    param_reject = pure("parameter_limit", "W", "signature", "arg", "kind", "F")
    base = [*decl("version explicit format tag n j m x y i k a mode signature arg kind ordinal entryid"),
            *decl(" ".join(f"t{u}" for u in range(6))),
            "(assert (and (<= 0 n 6) (<= 0 j 191) (<= 0 m 4095) (<= 0 x m) (<= 0 y m)"
            " (<= 0 i 5) (<= 0 k 5) (<= 0 a 29)))",
            define("F", "(+ 4096 (* 320 j))"), define("S", stack), define("D", frame),
            define("L", "(- D 32 (* 16 x))"), define("M", "(- D 32 (* 16 y))"),
            define("P", f"(+ {pure('result_prefix', 'i')} (* 16 i))"),
            define("Q", f"(+ {pure('result_prefix', 'k')} (* 16 k))"),
            define("R", "(+ 1216 (* 8 i))"), define("T", "(+ F 192 (* 8 i))"),
            define("O", "(+ F 272 (* 8 i))"), define("Z", "(+ S (* 16 i))"),
            define("A", "(* 16 a)")]
    yield check("domain_nonempty", "QF_LIA", base, "(and (= n 6) (= j 191) (= m 4095) (= x m))", True)
    yield theorem("no_wrap_in_translated_arithmetic", "(and " + " ".join(sorted(ir.bounds)) + ")")
    local = "(and (= version 9) (= format 2) (= tag 0))"
    old = "(and (or (= version 6) (= version 7)) (= explicit 1) (= format 1))"
    yield theorem("profile_selection", f"(= {limit} (ite {local} 6 (ite {old} 5 3)))")
    yield theorem("argument_and_parameter_limits", f"(and "
                  f"(=> (>= arg 25) (and {arg_reject} {param_reject})) "
                  f"(=> (and (= version 9) (>= arg 18)) (and {arg_reject} {param_reject})) "
                  f"(=> (and (distinct mode 1) (>= arg 16)) {arg_reject}) "
                  f"(=> (and (or (distinct signature 0) (= ordinal entryid)) (>= arg 16)) {param_reject}))")
    scalar = "(and " + " ".join(f"(or (<= 1 t{u} 5) (<= 10 t{u} 16))" for u in range(6)) + ")"
    yield theorem("scalar_guard_all_six_positions", f"(and (= {guard} 0) (= {err} "
                  f"(ite (and (= n 6) (not {scalar})) 3 0)))")
    yield theorem("record_bounds", "(and (<= 4096 F) (<= (+ F 192) T) (<= (+ T 8) (+ F 240))"
                  " (<= (+ F 272) O) (<= (+ O 8) (+ F 320) 65536) (= (mod T 8) 0) (= (mod O 8) 0))")
    yield theorem("record_order", "(=> (< i k) (and (<= (+ T 8) (+ F 192 (* 8 k)))"
                  " (<= (+ O 8) (+ F 272 (* 8 k)))))")
    yield theorem("scratch_bounds", "(and (ite (< i 3) (<= 296 P (- 344 16)) (<= 1120 P (- 1168 16)))"
                  " (<= 1216 R (- 1264 8)) (<= (+ P 16) 1200) (<= 1208 R) (= (mod P 8) 0) (= (mod R 8) 0))")
    yield theorem("scratch_order", "(=> (< i k) (and (<= (+ P 16) Q) (<= (+ R 8) (+ 1216 (* 8 k)))))")
    yield theorem("stack_preserve_legacy_offsets", "(= S (ite (= n 6) 480 (ite (> n 3) 496 512)))")
    yield theorem("stack_bounds", "(and (= D (+ 608 (* 16 m))) (<= 608 D 66128) (= (mod D 16) 0)"
                  " (<= 0 A) (<= (+ A 16) S) (<= (+ S (* 16 n)) 576 L) (<= (+ L 16) (- D 16))"
                  " (=> (< i n) (and (<= S Z) (<= (+ Z 16) 576) (= (mod Z 16) 0))))")
    yield theorem("stack_order", "(and (=> (< x y) (<= (+ M 16) L))"
                  " (=> (< i k n) (<= (+ Z 16) (+ S (* 16 k)))))")
    yield theorem("displacement32", "(and (<= (- 2147483648) (- A D) 0)"
                  " (<= (- 2147483648) (- L D) 0) (=> (< i n) (<= (- 2147483648) (- Z D) 0)))")
    # Model six arbitrary scalar payloads, projection into distinct named SSA slots, and
    # a second call writing all six result slots before any first-call result is observed.
    setup = [*base, "(assert (= n 6))", "(declare-const mem0 (Array Int Int))",
             "(declare-const values (Array Int Int))", "(declare-const later (Array Int Int))"]
    for v in ("id", "p"):
        symbols = [v + str(h) for h in range(6)]
        setup.extend(decl(" ".join(symbols)))
        setup.append("(assert (distinct " + " ".join(symbols) + "))")
        setup.extend(f"(assert (<= 0 {z} {'m' if v=='id' else '5'}))" for z in symbols)
    def store(i, address, value):
        setup.append(f"(define-fun mem{i+1} () (Array Int Int) (store mem{i} {address} {value}))")
    for h in range(6):
        store(h, f"(+ S {16*h})", f"(select values p{h})")
    for h in range(6):
        store(6+h, f"(- D 32 (* 16 id{h}))", f"(select mem{6+h} (+ S {16*h}))")
    for h in range(6):
        store(12+h, f"(+ S {16*h})", f"(select later {h})")
    tests = " ".join(f"(= (select mem18 (- D 32 (* 16 id{h}))) (select values p{h}))"
                     for h in range(6))
    yield check("two_calls_all_permutations", "QF_AUFLIA", setup, f"(not (and {tests}))")
    yield check("control_swapped_return", "QF_AUFLIA", setup,
                "(distinct (select mem18 (- D 32 (* 16 id0))) (select values p1))", True)
    for name, witness in {
        "old_stack_hits_first_local": "(and (= n 6) (= x m) (= (+ 496 (* 16 5)) L))",
        "old_scratch_hits_binding_type": "(and (= i 5) (= (+ P 8) 1160))",
        "old_scratch_hits_borrow_mode": "(= (+ 1160 (* 8 5)) 1200)",
        "seventh_type_hits_name": "(= (+ F 192 (* 8 6)) (+ F 240))",
        "seventh_origin_exits_table": "(and (= j 191) (= (+ F 272 (* 8 6)) 65536))",
        "last_only_check_misses_resource": f"(and (= n 6) (= t0 6) (= t5 1) (= {err} 3))",
    }.items():
        yield check("control_"+name, "QF_LIA", base, witness, True)


def check_source_controls(source, solve):
    # Each modified source fragment must make its corresponding theorem false.
    controls = [
        ("tuple_limit", "select(local,six,limit)", "select(local,extended,limit)", "profile_selection"),
        ("result_prefix", '{"value":1072}', '{"value":1080}', "scratch_bounds"),
        ("result_stack", '{"value":480}', '{"value":496}', "stack_bounds"),
        ("result_stack", '{"value":496}', '{"value":480}', "stack_preserve_legacy_offsets"),
        ("f15", '{"value":576}', '{"value":560}', "stack_bounds"),
        ("six_scalar", '{"value":240}', '{"value":232}', "scalar_guard_all_six_positions"),
        ("six_scalar", '{"value":192}', '{"value":232}', "scalar_guard_all_six_positions"),
        ("f96", '{"value":4}', '{"value":6}', "scalar_guard_all_six_positions"),
        ("allow_extra", '{"value":18}', '{"value":19}', "argument_and_parameter_limits"),
    ]
    helpers = "\n".join(body(source, name) for name in TRANSLATED)
    for name, before, after, theorem in controls:
        fn = body(helpers, name)
        need(fn.count(before) == 1, ("missing control site", name, before))
        changed = helpers.replace(fn, fn.replace(before, after))
        [(expected, query)] = [(e, q) for target, e, q in obligations(LayoutIR(changed))
                              if target == theorem]
        need(expected == "unsat" and solve(query.encode("ascii")) == "sat",
             ("undetected change", name, before, after, theorem))


def proof(source, live, dump, check_controls=False):
    sys.path.insert(0, str(live.resolve()))
    from scalar_smt import solve, library
    text = source.read_bytes().decode("ascii")
    reviewed = digest("\n".join(body(text, n) for n in REVIEWED)+"\n")
    need(reviewed == PIN, "review source drift before changing the inspected-fragment pin")
    if check_controls:
        check_source_controls(text, solve)
    rows = []
    if dump is not None:
        dump.mkdir(parents=True, exist_ok=True)
    for name, expected, query in obligations(LayoutIR(text)):
        if dump is not None:
            (dump/(name+".smt2")).write_text(query, encoding="ascii")
        result = solve(query.encode("ascii"))
        need(result == expected, (name, result, expected))
        rows.append({"name": name, "query_sha256": digest(query), "status": result})
    return {"schema": "hepta.six.layout.v1", "scope": "integer slots and abstract scalar transport",
            "solver": library().Z3_get_full_version().decode("ascii"),
            "source_sha256": digest(text), "reviewed_sha256": reviewed, "reviewed": REVIEWED,
            "translated": TRANSLATED, "queries": rows,
            "theorems": sum(r["status"] == "unsat" for r in rows),
            "sat_checks": sum(r["status"] == "sat" for r in rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="six-result HIA compiler source")
    parser.add_argument("--live", type=Path, default=Path("examples/hia_selfhost_capacity/live"))
    parser.add_argument("--dump", type=Path, help="optional directory for each SMT-LIB query")
    parser.add_argument("--check-controls", action="store_true",
                        help="also require nine in-memory source changes to falsify their theorems")
    args = parser.parse_args()
    print(json.dumps(proof(args.source, args.live, args.dump, args.check_controls), indent=2, sort_keys=True))
