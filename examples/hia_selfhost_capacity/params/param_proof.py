# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Parameter layout, mode selection and resource-prefix arithmetic for param2 HIA."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

REVIEWED = ["f"+str(n) for n in (1, 2, 3, 4, 5, 6, 8, 9, 10, 14, 15, 16, 17, 18,
                                 35, 36, 37, 39, 59, 61, 66, 103, 106, 120, 121, 122, 123)]
REVIEWED.extend("begin_header end_header actual_type shared_signature finish_borrow borrow_signature".split())
PIN = "ae82490c6e0ea2bd29ed9c91f8f7bef2c95248561077d397d864e91bc12b4748"
MAX = 2**64 - 1


def translator(six, functions):
    class Param(six.LayoutIR):
        def __init__(self):
            super().__init__("\n".join(functions[name] for name in six.TRANSLATED))
            for name in ("extra_param", "param_type_at", "slot_address", "graph_count"):
                lines = functions[name].splitlines()
                blocks = {}
                self.fn[name] = lines[0].split("entry(")[1][:-1], blocks
                for line in lines[1:-1]:
                    if line.startswith("block "):
                        label, inputs = six.parts(line[6:])
                        six.need(label not in blocks, label)
                        instructions = []
                        blocks[label] = inputs, instructions
                    else:
                        instructions.append(line.strip())

        def op(self, name, args, attrs):
            if name == "call" and attrs["function"] == "extra_param":
                return self.pure("extra_param", *args)
            if name in ("compare.ge", "compare.lt") and all(v.isdecimal() for v in args):
                a, b = map(int, args)
                return str(a >= b if name == "compare.ge" else a < b).lower()
            if name.startswith("int."):
                op = {"int.add.checked": "+", "int.sub.checked": "-", "int.mul.checked": "*",
                      "int.div.checked": "div", "int.mul.wrap": "*", "int.add.wrap": "+",
                      "int.sub.wrap": "-"}.get(name)
                if op:
                    x, y = args
                    if op == "div":
                        six.need(y.isdecimal() and int(y) > 0, "nonconstant or zero divisor")
                    expr = f"({op} {x} {y})"
                    self.bounds.add(f"(<= 0 {expr} {MAX})")
                    return expr
            return super().op(name, args, attrs)

        def pure(self, name, *args):
            value, err = self.evaluate(name, *args)
            six.need(err == "0", name)
            return value

    return Param()


def formulas(six, functions):
    ir = translator(six, functions)
    p = ir.pure("parameter_limit", "W", "signature", "i", "typ", "F")
    a = ir.pure("argument_limit", "W", "mode", "i", "typ")
    count = ir.pure("graph_count", "n")
    # Expand every admitted column separately when recording arithmetic bounds.
    # Inactive overflow branches must not impose subtraction bounds on i<16.
    columns = []
    for c in range(25):
        pa = ir.pure("param_type_at", "F", str(c))
        ba = ir.pure("slot_address", "G", str(c))
        columns.append(f"(and (= {pa} (param j {c})) (= {ba} (block h {c})))")
    base = [
        "(set-logic QF_LIA)",
        *[f"(declare-const {x} Int)" for x in
          "j l h u i k n typ version explicit format tag ordinal entryid signature mode".split()],
        "(assert (and (<= 0 j 191) (<= 0 l 191) (<= 0 h 3071) (<= 0 u 3071) "
        "(<= 0 i) (<= 0 k 24) (<= 0 n 25) (<= 0 typ)))",
        "(define-fun row ((r Int)) Int (+ 4096 (* 320 r)))",
        "(define-fun brow ((r Int)) Int (+ 1048576 (* 320 r)))",
        "(define-fun F () Int (row j))", "(define-fun G () Int (brow h))",
        "(define-fun param ((r Int) (c Int)) Int (ite (< c 16) (+ (row r) 48 (* 8 c))"
        " (+ 507904 (* 72 r) (* 8 (- c 16)))))",
        "(define-fun block ((r Int) (c Int)) Int (ite (< c 16) (+ (brow r) 32 (* 16 c))"
        " (+ 65536 (* 144 r) (* 16 (- c 16)))))",
        "(define-fun local () Bool (and (= version 9) (= format 2) (= tag 0)))",
        "(define-fun scalar () Bool (or (<= 1 typ 5) (<= 10 typ 16)))",
        "(define-fun extra () Bool (and local (< i 25) scalar))",
        "(define-fun legacy () Bool (and (= tag 0) (or (and (= version 9) (< i 18)"
        " (or (= typ 1) (= typ 5))) (and (= version 6) (= format 1) (= explicit 1)"
        " (< i 25) (or (<= 2 typ 5) (= typ 13))))))",
        f"(define-fun formal () Bool (not {p}))", f"(define-fun actual () Bool (not {a}))",
        f"(define-fun tracked () Int {count})"]
    prop = {
        "function_and_block_mapping": "(and " + " ".join(columns) + ")",
        "arithmetic_fits": "(and " + " ".join(sorted(ir.bounds)) + ")",
        "type_table_intervals": "(and (ite (< k 16) (<= (+ F 48) (param j k) (+ F 168))"
                                " (<= 507904 (param j k) 521720)) (= (mod (param j k) 8) 0))",
        "block_intervals": "(and (ite (< k 16) (<= (+ G 32) (block h k) (+ G 272))"
                           " (<= 65536 (block h k) 507888)) (= (mod (block h k) 16) 0))",
        "parameter_no_alias": "(=> (and (< i 25) (or (distinct j l) (distinct i k)))"
                              " (or (<= (+ (param j i) 8) (param l k)) (<= (+ (param l k) 8) (param j i))))",
        "block_no_alias": "(=> (and (< i 25) (or (distinct h u) (distinct i k)))"
                          " (or (<= (+ (block h i) 16) (block u k)) (<= (+ (block u k) 16) (block h i))))",
        "function_block_disjoint": "(=> (< i 25) (or (<= (+ (param j i) 8) (block h k))"
                                   " (<= (+ (block h k) 16) (param j i))))",
        "argument_workspace_separate": "(and (<= (+ (param j k) 8) 521728 569344)"
                                       " (<= (+ 569344 (* 8 k) 8) 569544))",
        "frame_arguments_before_results": "(<= (+ (* 16 k) 16) 400 480)",
        "parameter_mode": "(= formal (or (< i 16) (and extra (or (= signature 0) (= signature 1)))"
                          " (and (= signature 0) (distinct ordinal entryid) legacy)))",
        "argument_mode": "(= actual (or (< i 16) (and extra (or (= mode 1) (= mode 2)))"
                         " (and (= mode 1) legacy)))",
        "entry_call_agreement": "(=> (and (= mode 2) (or (= signature 1) (and (= signature 0)"
                                " (= ordinal entryid)))) (= formal actual))",
        "internal_edge_agreement": "(=> (and (= mode 1) (= signature 0) (distinct ordinal entryid))"
                                   " (= formal actual))",
        "no_extension_beyond_25": "(=> (>= i 25) (and (not formal) (not actual)))",
        "prefix_unchanged": "(=> (< i 16) (and formal actual))",
        "suffix_scalar": "(=> (and (>= i 16) (or formal actual)) scalar)",
        "graph_prefix": "(= tracked (ite (> n 16) 16 n))",
        "all_resource_positions_tracked": "(=> (and (< i n) (<= 6 typ 9) (or formal actual))"
                                          " (< i tracked))",
    }
    controls = {
        "last_column": "(and (= i 24) (= typ 16) local (= signature 1) (= mode 2) formal actual)",
        "preserve_readbuf": "(and (= i 0) (= n 25) (= typ 6) local (= signature 1) formal (< i tracked))",
        "preserve_mutbuf": "(and (= i 15) (= n 25) (= typ 7) local (= mode 2) actual (< i tracked))",
        "reject_suffix_buffer": "(and (= i 16) (= n 25) (= typ 7) local (= mode 2) (not actual))",
        "old_formula_hits_effects": "(= (+ F 48 (* 8 16)) (+ F 176))",
        "next_column_hits_next_row": "(and (< j 191) (= (param j 25) (param (+ j 1) 16)))",
        "last_block_first_function": "(= (+ (block 3071 24) 16) (param 0 16))",
    }
    for name, rule in prop.items():
        yield name, "unsat", "\n".join([*base, f"(assert (not {rule}))", "(check-sat)", ""])
    for name, test in controls.items():
        yield "control_"+name, "sat", "\n".join([*base, f"(assert {test})", "(check-sat)", ""])


def source_controls(six, functions, solve):
    for name, before, after, theorem in [
        ("param_type_at", '{"value":507904}', '{"value":507896}', "function_and_block_mapping"),
        ("param_type_at", '{"value":9}', '{"value":8}', "function_and_block_mapping"),
        ("slot_address", '{"value":144}', '{"value":128}', "function_and_block_mapping"),
        ("extra_param", '{"value":25}', '{"value":26}', "no_extension_beyond_25"),
        ("extra_param", "bool.and(scalar,fits)", "bool.or(scalar,fits)", "suffix_scalar"),
        ("graph_count", '{"value":16}', '{"value":15}', "all_resource_positions_tracked"),
        ("argument_limit", "compare.eq(selector,two)", "compare.eq(selector,one)", "entry_call_agreement"),
    ]:
        six.need(functions[name].count(before) == 1, "control site")
        modified = dict(functions)
        modified[name] = modified[name].replace(before, after)
        q = next(q for t, _, q in formulas(six, modified) if t == theorem)
        six.need(solve(q.encode("ascii")) == "sat", ("undetected change", name, before, after))


def prove(source, wide, live, six_dir, dump, controls):
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(six_dir.resolve()), str(live.resolve())]
    import param_vm
    import six_layout as six
    from scalar_smt import solve, library
    fs = param_vm.functions(source)
    ws = param_vm.functions(wide)
    for name in REVIEWED + param_vm.HELPERS:
        six.need(fs[name] == ws[name], ("ordinary and wide differ", name))
    reviewed = six.digest("\n".join(fs[n] for n in REVIEWED)+"\n")
    six.need(reviewed == PIN, "review the call sites before repinning")
    sites = {k: v.count('"function":"param_type_at"') for k, v in fs.items() if '"function":"param_type_at"' in v}
    six.need(sites == {"f2": 2, "f6": 2, "f14": 1, "f103": 1}, "call sites")
    if controls:
        source_controls(six, fs, solve)
    if dump:
        dump.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, expected, q in formulas(six, fs):
        if dump:
            (dump/(name+".smt2")).write_text(q, encoding="ascii")
        actual = solve(q.encode("ascii"))
        six.need(actual == expected, (name, actual, expected))
        rows.append({"name": name, "query_sha256": six.digest(q), "status": actual})
    six.need(len({r["query_sha256"] for r in rows}) == len(rows), "duplicate query")
    return {"schema": "hepta.param.proof.v1", "solver": library().Z3_get_full_version().decode("ascii"),
            "scope": "indexed type slots, argument modes and resource prefix only",
            "source_sha256": sha256(source.read_bytes()).hexdigest(),
            "wide_sha256": sha256(wide.read_bytes()).hexdigest(),
            "fragment_sha256": sha256(param_vm.fragment(source)).hexdigest(),
            "reviewed": REVIEWED, "reviewed_sha256": reviewed, "call_sites": sites, "queries": rows,
            "theorems": sum(r["status"] == "unsat" for r in rows),
            "sat_checks": sum(r["status"] == "sat" for r in rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--wide", type=Path, required=True)
    parser.add_argument("--six", type=Path, default=Path(__file__).resolve().parent.parent/"six")
    parser.add_argument("--live", type=Path, default=Path("examples/hia_selfhost_capacity/live"))
    parser.add_argument("--dump", type=Path)
    parser.add_argument("--check-controls", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prove(args.source, args.wide, args.live, args.six, args.dump, args.check_controls),
                     sort_keys=True, indent=2))
