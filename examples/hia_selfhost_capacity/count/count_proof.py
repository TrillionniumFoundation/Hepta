# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Extract size routing expressions and check them under the admitted Core shape contract."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

MAX = 2**64 - 1
NAMES = ("choose_counted", "choose_size", "choose_core_size")
FIELDS = {("0", "4"): "functions", ("fn", "512"): "blocks", ("block", "4096"): "ops"}
LOADS = {("W", "15728640"): "mode", ("META", "24"): "N",
         ("META", "32"): "B", ("META", "40"): "O"}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(text):
    return sha256(text.encode("ascii")).hexdigest()


def parse_args(s):
    name, rest = s.removesuffix(")").split("(")
    return name, tuple(v.split(":")[0] for v in rest.split(",") if v)


def fragment(path):
    items = {m[1]: m[0] for m in re.finditer(r"^fn (\w+)\(.*?^end$", path.read_text(), re.S | re.M)}
    return {n: items[n] for n in NAMES}


def blocks(source):
    out = {}
    for line in source.splitlines()[1:-1]:
        if line.startswith("block "):
            name, params = parse_args(line[6:])
            need(name not in out, "duplicate block")
            rows = []
            out[name] = (params, rows)
        else:
            rows.append(line.strip())
    return out


def visit(body, label, inputs):
    params, lines = body[label]
    env = dict(zip(params, inputs, strict=True))
    stores = []

    def parse(line):
        op, names = parse_args(line)
        return op, tuple(env[n] for n in names)

    for line in lines[:-1]:
        dst, rhs = line.split(" = ")
        key = dst.split(":")[0]
        expr, _, annotations = rhs.partition(" ")
        op, args = parse(expr)
        attrs = json.loads(annotations or "{}")
        if op == "const":
            value = str(attrs["value"])
            need(value.isdecimal() and int(value) <= MAX, "invalid u64")
        elif op == "buffer.load.u64.le":
            value = LOADS[args]
        elif op == "buffer.store.u64.le":
            need(dst == "_" and args[:2] == ("W", "15728640"), "saved location")
            stores.append(args[2])
            continue
        elif op == "call":
            fn = attrs["function"]
            if fn == "choose_counted":
                need(args[0] == "W", "selector state")
                value = f"(choose {' '.join(args[1:])})"
            else:
                need(args[0] == "D", "arena")
                if fn == "modulea0_f17":
                    value = FIELDS[args[1:]]
                else:
                    value = {("modulea0_f15", "functions"): "N", ("modulea0_f15", "blocks"): "nb",
                             ("modulea0_f15", "ops"): "no", ("modulea0_f16", "functions"): "head",
                             ("modulea0_f16", "blocks"): "cursor", ("modulea0_f26", "fn"): "later",
                             ("modulea0_f26", "block"): "next"}[(fn, args[1])]
        else:
            smt = {"compare.eq": "=", "compare.ne": "distinct", "compare.gt": ">", "compare.ge": ">=",
                   "bool.or": "or", "bool.and": "and", "bool.not": "not",
                   "select": "ite", "int.add.checked": "+"}[op]
            value = f"({smt} {' '.join(args)})"
        need(key not in env, "SSA redefinition")
        env[key] = value
    end = lines[-1]
    if end.startswith("branch "):
        _, cond, yes, no = end.split()
        edge = (env[cond], parse(yes), parse(no))
    else:
        edge = parse(end.removeprefix("jump "))
    return edge, stores


def model(sources):
    counted, text, core = (blocks(sources[n]) for n in NAMES)
    (op, (choice,)), writes = visit(counted, "start", ("W", "e", "f", "b", "o"))
    need(op == "ret" and writes == [choice], "choose_counted must store and return its selection")
    (op, (text_term,)), writes = visit(text, "begin", ("W", "META"))
    need(op == "ret" and not writes, "text selection")

    def edge(label, *args):
        out, stores = visit(core, label, args)
        need(not stores, label)
        return out

    cond, yes, no = edge("start", "W", "D", "bounded")
    need(yes == ("module", ("W", "D", "mode")) and no == ("skip", ("mode",)), "entry")
    need(edge("skip", "mode") == ("ret", ("mode",)), "skip")
    need(edge("module", *yes[1]) == ("functions_loop", ("W", "D", "mode", "N", "head", "0", "0")),
         "function root and initial zero sums")
    outer = ("W", "D", "mode", "N", "fn", "b0", "o0")
    enter = edge("functions_loop", *outer)
    need(enter == (f"(distinct fn {MAX})", ("count_blocks", outer),
                   ("select_size", ("W", "mode", "N", "b0", "o0"))), "outer sentinel")
    to_inner, inner = edge("count_blocks", *outer)
    need(to_inner == "blocks_loop" and inner[:5] == ("W", "D", "mode", "N", "later")
         and inner[6:] == ("o0", "cursor"), "next function preserved during block traversal")
    nested = ("W", "D", "mode", "N", "later", "b1", "o1", "block")
    step = edge("blocks_loop", *nested)
    need(step == (f"(distinct block {MAX})", ("count_ops", nested),
                  ("functions_loop", nested[:-1])), "inner sentinel")
    loop, next_args = edge("count_ops", *nested)
    need(loop == "blocks_loop" and next_args[:6] == nested[:6] and next_args[-1] == "next",
         "block iteration")
    ret, (core_term,) = edge("select_size", "W", "mode", "N", "B", "O")
    need(ret == "ret", "Core selection")
    return choice, text_term, f"(ite {cond} {core_term} mode)", inner[5], next_args[6]


def queries(sources):
    choice, text_term, core_term, blocks_update, ops_update = model(sources)
    base = ["(set-logic QF_LIA)", "(declare-const bounded Bool)",
            *[f"(declare-const {n} Int)" for n in
              "mode N B O b0 o0 b1 o1 nb no restB restO".split()],
            f"(assert (<= 0 mode {MAX}))",
            "(assert (and (<= 0 N 1048576) (<= 0 B 1048576) (<= 0 O 1048576)))",
            f"(define-fun choose ((e Int) (f Int) (b Int) (o Int)) Int {choice})",
            f"(define-fun text () Int {text_term})", f"(define-fun core () Int {core_term})",
            "(define-fun expected () Int (ite (and (= mode 1) (or (> N 192) (> B 3072)"
            " (> O 16384))) 0 mode))"]
    checks = {
        "text_thresholds": "(= text expected)",
        "core_thresholds": "(= core (ite bounded mode expected))",
        "equal_initial_mode": "(=> (not bounded) (= text core))",
        "second_pass_stable": "(= (choose text N B O) text)",
        "non_plain_mode": "(=> (distinct mode 1) (and (= text mode) (= core mode)))",
        "complete_block_sum": f"(=> (and (= B (+ b0 nb restB)) (<= 0 b0) (<= 0 nb) (<= 0 restB)) "
                              f"(and (= B (+ {blocks_update} restB)) (<= 0 {blocks_update} {MAX})))",
        "complete_op_sum": f"(=> (and (= O (+ o1 no restO)) (<= 0 o1) (<= 0 no) (<= 0 restO)) "
                           f"(and (= O (+ {ops_update} restO)) (<= 0 {ops_update} {MAX})))",
        "exhausted": "(=> (and (= restB 0) (= restO 0) (= B (+ b1 restB)) (= O (+ o0 restO))) "
                     "(= (choose mode N b1 o0) expected))",
        "at_all_limits": "(=> (and (= N 192) (= B 3072) (= O 16384) (= mode 1)) (= text 1))",
    }
    controls = {
        "nonempty": "(and (= mode 1) (= N 192) (= B 3072) (= O 16384) (not bounded))",
        "adding_terminators_changes_choice": "(and (= mode 1) (= N 16) (= B 16) (= O 16384)"
                                            " (distinct text (choose mode N B (+ O B))))",
        "missing_last_operation": "(and (= mode 1) (= N 16) (= B 17) (= O 16385)"
                                  " (distinct text (choose mode N B (- O 1))))",
        "bounded_difference": "(and bounded (= mode 1) (= N 193) (distinct core text))",
        "different_initial_modes": "(and (= N 12) (= B 12) (= O 13201) (= mode 1)"
                                   " (distinct text (choose 0 N B O)))",
    }
    for name, rule in checks.items():
        yield name, "unsat", "\n".join([*base, f"(assert (not {rule}))", "(check-sat)", ""])
    for name, test in controls.items():
        yield "control_"+name, "sat", "\n".join([*base, f"(assert {test})", "(check-sat)", ""])


def source_controls(sources, solve):
    for fn, before, after, target in [
        ("choose_size", '"value":40', '"value":32', "text_thresholds"),
        ("choose_counted", '"value":16384', '"value":16385', "core_thresholds"),
        ("choose_counted", "compare.gt(blocks,maxblock)", "compare.ge(blocks,maxblock)", "text_thresholds"),
        ("choose_core_size", "int.add.checked(o4,length)", "int.add.checked(o4,b4)", "complete_op_sum"),
    ]:
        need(sources[fn].count(before) == 1, "control site drift")
        mutated = dict(sources)
        mutated[fn] = sources[fn].replace(before, after)
        query = next(q for name, _, q in queries(mutated) if name == target)
        need(solve(query.encode("ascii")) == "sat", ("undetected change", fn, before, after))


def prove(source, wide, live, dump, controls=False):
    sys.path.insert(0, str(live.resolve()))
    from scalar_smt import library, solve
    sources = fragment(source)
    need(sources == fragment(wide), "ordinary and wide selector definitions differ")
    if controls:
        source_controls(sources, solve)
    if dump:
        dump.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, expected, query in queries(sources):
        if dump:
            (dump/(name+".smt2")).write_text(query, encoding="ascii")
        actual = solve(query.encode("ascii"))
        need(actual == expected, (name, actual, expected))
        rows.append({"name": name, "status": actual, "query_sha256": digest(query)})
    need(len({r["query_sha256"] for r in rows}) == len(rows), "duplicate query")
    return {"schema": "hepta.routing.proof.v1", "solver": library().Z3_get_full_version().decode("ascii"),
            "scope": "same initial mode, unbounded admitted shape and complete node lists",
            "helpers": {n: digest(fn) for n, fn in sources.items()},
            "source_sha256": sha256(source.read_bytes()).hexdigest(),
            "wide_sha256": sha256(wide.read_bytes()).hexdigest(), "queries": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--wide", type=Path, required=True)
    parser.add_argument("--live", type=Path, default=Path("examples/hia_selfhost_capacity/live"))
    parser.add_argument("--dump", type=Path)
    parser.add_argument("--check-controls", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prove(args.source, args.wide, args.live, args.dump, args.check_controls), indent=2, sort_keys=True))
