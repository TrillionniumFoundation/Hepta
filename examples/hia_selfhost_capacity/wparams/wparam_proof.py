# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay m0 argument layout, resource prefix and small/large agreement in Z3."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REVIEWED = ["m0"] + ["modulem0_f"+str(n) for n in
                     (1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 14, 15, 16, 17, 18, 21, 22, 35, 36, 37, 38, 39,
                      51, 58, 59, 60, 61, 65, 66, 67, 78, 95, 96, 98, 103, 106, 114, 120, 121, 122, 123)]
PIN = "84e55f738985066398bd36e16b9c2f2e45e8c1300e1c31f9677562f165a2c5a7"
TRANSLATED = ("large_param_type_at large_slot_address large_limit large_extra_param large_reject "
              "modulem0_f96 modulem0_f98 modulem0_f66").split()
SITES = {"large_param_type_at": {2: 2, 6: 2, 14: 1, 103: 1},
         "large_slot_address": {2: 1, 5: 2}, "large_reject": {2: 1, 4: 1},
         "modulem0_f4": {5: 1, 6: 1}, "modulem0_f59": {3: 1}, "modulem0_f61": {5: 1},
         "graph_count": {3: 1, 5: 1}}


def translator(six, param_proof, fs):
    class Large(type(param_proof.translator(six, fs))):
        def __init__(self):
            super().__init__()
            for name in TRANSLATED:
                lines = fs[name].splitlines()
                blocks = {}
                self.fn[name] = lines[0].split("entry(")[1][:-1], blocks
                for line in lines[1:-1]:
                    if line.startswith("block "):
                        label, args = six.parts(line[6:])
                        six.need(label not in blocks, label)
                        instructions = []
                        blocks[label] = args, instructions
                    else:
                        instructions.append(line.strip())

        def op(self, name, args, attrs):
            if name == "call":
                function = attrs["function"]
                if function in TRANSLATED or function == "graph_count":
                    return self.pure(function, *args)
                if function in ("modulem0_f37", "modulem0_f39"):
                    attrs = {"function": function.removeprefix("modulem0_")}
            return super().op(name, args, attrs)

        def selected(self, number, block, outputs, **env):
            """Translate named SSA definitions from one reviewed caller block in source order."""
            selected = outputs.split()
            cursor = 0
            active = False
            for line in fs["modulem0_f"+str(number)].splitlines():
                if line.startswith("block "):
                    active = line.startswith("block "+block+"(")
                if not active or " = " not in line:
                    continue
                target, rhs = line.strip().split(" = ")
                key = target.split(":")[0]
                if key not in selected:
                    continue
                six.need(cursor < len(selected) and key == selected[cursor] and key not in env, key)
                expr, _, annotations = rhs.partition(" ")
                op, variables = six.parts(expr)
                env[key] = self.op(op, [env[a] for a in variables], json.loads(annotations or "{}"))
                cursor += 1
            six.need(cursor == len(selected), (number, block, outputs, cursor))
            return env[selected[-1]]

    return Large()


def formulas(six, param_proof, functions):
    ir = translator(six, param_proof, functions)
    reject_formal = ir.selected(2, "b4", "admit v65", v46="W", v48="i", v63="typ")
    reject_actual = ir.selected(4, "b4", "one two edge invoke allowed v55",
                                v38="W", v39="mode", v40="i", v53="typ")
    op_mode = ir.selected(6, "b4", "v73 v74 v86 two argmode", v58="token")
    edge_mode = ir.selected(5, "b6", "v80")
    tracked_in = ir.selected(3, "b20", "resources", v244="n")
    tracked_out = ir.selected(5, "b6", "resources", v81="n")
    resource = ir.pure("modulem0_f66", "typ")
    old_p = ir.pure("parameter_limit", "W", "signature", "i", "typ", "F")
    old_a = ir.pure("argument_limit", "W", "mode", "i", "typ")
    # Specialize the 25 columns. Rows remain arbitrary. This excludes the
    # inactive subtract-16 path for columns 0..15 from arithmetic bounds.
    maps, fields, deltas = [], [], []
    for c in range(25):
        k = str(c)
        p = ir.pure("large_param_type_at", "F", k)
        b = ir.pure("large_slot_address", "G", k)
        small_p = ir.pure("param_type_at", "F", k)
        small_b = ir.pure("slot_address", "G", k)
        maps += [f"(= {p} (param j {k}))", f"(= {b} (block h {k}))"]
        deltas += [f"(= (- {p} {small_p}) {0 if c < 16 else 11206656-507904})",
                   f"(= (- {b} {small_b}) {0 if c < 16 else 9437184-65536})"]
        for number, label, assignments, env in [
            (2, "b15", "v184 fieldshift v191", dict(v179="G", v163=k)),
            (5, "b14", "expected field v218", dict(v191="G", v193=k)),
            (5, "b17", "v268 delta v272", dict(v247="G", v249=k)),
        ]:
            field = ir.selected(number, label, assignments, **env)
            fields.append(f"(= {field} (+ (block h {k}) 8))")
    base = [
        "(set-logic QF_LIA)",
        *[f"(declare-const {x} Int)" for x in
          "j l h u i k n typ version explicit format tag ordinal entryid signature mode token ssa fixup".split()],
        "(assert (and (<= 0 j 1023) (<= 0 l 1023) (<= 0 h 12287) (<= 0 u 12287)"
        " (<= 0 i) (<= 0 k 24) (<= 0 n 25) (<= 0 typ) (<= 0 ssa 2047) (<= 0 fixup 89999)))",
        "(define-fun row ((r Int)) Int (+ 4096 (* 320 r)))",
        "(define-fun brow ((r Int)) Int (+ 1048576 (* 320 r)))",
        "(define-fun F () Int (row j))", "(define-fun G () Int (brow h))",
        "(define-fun param ((r Int) (c Int)) Int (ite (< c 16) (+ (row r) 48 (* 8 c))"
        " (+ 11206656 (* 72 r) (* 8 (- c 16)))))",
        "(define-fun block ((r Int) (c Int)) Int (ite (< c 16) (+ (brow r) 32 (* 16 c))"
        " (+ 9437184 (* 144 r) (* 16 (- c 16)))))",
        "(define-fun local () Bool (and (= version 9) (= format 2)))",
        "(define-fun scalar () Bool (or (<= 1 typ 5) (<= 10 typ 16)))",
        "(define-fun extra () Bool (and local (< i 25) scalar))",
        f"(define-fun resource () Bool (= 1 {resource}))",
        f"(define-fun formal () Bool (not {reject_formal}))",
        f"(define-fun actual () Bool (not {reject_actual}))",
        f"(define-fun opmode () Int {op_mode})", f"(define-fun edgemode () Int {edge_mode})",
        f"(define-fun tracked () Int {tracked_in})", f"(define-fun edgecount () Int {tracked_out})",
        f"(define-fun smallformal () Bool (not {old_p}))", f"(define-fun smallactual () Bool (not {old_a}))",
        "(define-fun shared () Bool (and local (= tag 0) (<= j 191) (<= h 3071)))",
    ]
    props = {
        "address_formulas": "(and " + " ".join(maps) + ")",
        "block_type_write_read_agreement": "(and " + " ".join(fields) + ")",
        "arithmetic_fits": "(and " + " ".join(sorted(ir.bounds)) + ")",
        "function_slot_interval": "(and (= (mod (param j k) 8) 0)"
                                  " (ite (< k 16) (<= (+ F 48) (param j k) (+ F 168))"
                                  " (<= 11206656 (param j k) 11280376)))",
        "block_slot_interval": "(and (= (mod (block h k) 16) 0)"
                               " (ite (< k 16) (<= (+ G 32) (block h k) (+ G 272))"
                               " (<= 9437184 (block h k) 11206640)))",
        "function_no_alias": "(=> (and (< i 25) (or (distinct j l) (distinct i k)))"
                             " (or (<= (+ (param j i) 8) (param l k)) (<= (+ (param l k) 8) (param j i))))",
        "block_no_alias": "(=> (and (< i 25) (or (distinct h u) (distinct i k)))"
                          " (or (<= (+ (block h i) 16) (block u k)) (<= (+ (block u k) 16) (block h i))))",
        "function_block_disjoint": "(=> (< i 25) (or (<= (+ (param j i) 8) (block h k))"
                                   " (<= (+ (block h k) 16) (param j i))))",
        "low_regions_ordered": "(<= (+ F 320) 331776 536576 (+ 536576 (* 16 ssa) 16) 569344"
                               " (+ 569344 (* 8 k) 8) 569544 875776 1048576 (+ G 320) 4980736 5000000)",
        "upper_regions_ordered": "(<= (+ 5000000 (* 1024 1024)) 6048576 (+ 6048576 (* 8 1024))"
                                 " 6056768 (+ 6056768 h 1) 6069056 (+ 6069056 (* 16 h) 16) 6265664"
                                 " 6300000 (+ 6300000 (* 24 fixup) 24) 8460000 9437184"
                                 " (+ 9437184 (* 144 h) 144) 11206656 (+ 11206656 (* 72 j) 72)"
                                 " 11280384 14680064 15728640 16777216)",
        "stack_argument_before_results": "(<= (+ (* 16 k) 16) 400 480)",
        "formal_mode": "(= formal (or (< i 16) extra))",
        "actual_mode": "(= actual (or (< i 16) (and extra (or (= mode 1) (= mode 2)))))",
        "call_token_selection": "(= opmode (ite (= token 358) 2 0))",
        "edge_selection": "(= edgemode 1)",
        "entry_call_edge_agreement": "(=> (or (= mode edgemode) (and (= mode opmode) (= token 358)))"
                                     " (= formal actual))",
        "ordinary_operation_unchanged": "(=> (and (= mode opmode) (distinct token 358)) (= actual (< i 16)))",
        "limit_25": "(=> (>= i 25) (and (not formal) (not actual)))",
        "old_prefix": "(=> (< i 16) (and formal actual))",
        "scalar_suffix": "(=> (and (>= i 16) (or formal actual)) scalar)",
        "resource_class": "(= resource (<= 6 typ 9))",
        "graph_prefix": "(and (= tracked (ite (> n 16) 16 n)) (= tracked edgecount))",
        "all_resources_tracked": "(=> (and (< i n) resource (or formal actual))"
                                 " (and (< i tracked) (< i edgecount) (<= (+ i 1) 16 255)))",
        "graph_byte_in_row": "(=> (< i tracked) (<= (+ 6069056 (* 16 h)) (+ 6069056 (* 16 h) i)"
                             " (+ 6069056 (* 16 h) 15) 6265663))",
        "shared_modes": "(=> (and shared (or (= signature 0) (= signature 1)) (<= 0 mode 2))"
                        " (and (= formal smallformal) (= actual smallactual)))",
        "shared_address_delta": "(=> shared (and " + " ".join(deltas) + "))",
    }
    controls = {
        "final_slots": "(and (= j 1023) (= h 12287) (= k 24) (= (param j k) 11280376)"
                       " (= (block h k) 11206640))",
        "last_type": "(and (= typ 16) (= i 24) (= mode 2) local formal actual)",
        "readbuf": "(and (= typ 6) (= i 0) (= mode 1) (= n 25) local formal actual (< i tracked))",
        "mutbuf": "(and (= typ 7) (= i 15) (= mode 2) (= n 25) local formal actual (< i tracked))",
        "reject_suffix_resource": "(and (= typ 7) (= i 16) (= mode 1) local (not formal) (not actual))",
        "reject_ordinary_17": "(and (= token 379) (= mode opmode) (= i 16) (= typ 1) local formal (not actual))",
        "legacy_inline_would_reach_effects": "(= (+ F 48 (* 8 16)) (+ F 176))",
        "next_function_row": "(and (< j 1023) (= (param j 25) (param (+ j 1) 16)))",
        "next_block_row": "(and (< h 12287) (= (block h 25) (block (+ h 1) 16)))",
        "different_legacy_profiles": "(and (= version 6) (= format 1) (= explicit 1) (= tag 0) (= mode 1)"
                                     " (= i 24) (= typ 2) smallactual (not actual))",
    }
    for name, rule in props.items():
        yield name, "unsat", "\n".join([*base, f"(assert (not {rule}))", "(check-sat)", ""])
    for name, test in controls.items():
        yield "control_"+name, "sat", "\n".join([*base, f"(assert {test})", "(check-sat)", ""])


def source_controls(six, param_proof, fs):
    for name, before, after, theorem in [
        ("large_param_type_at", '{"value":11206656}', '{"value":11206648}', "address_formulas"),
        ("large_param_type_at", '{"value":9}', '{"value":8}', "address_formulas"),
        ("large_slot_address", '{"value":9437184}', '{"value":9437168}', "address_formulas"),
        ("large_slot_address", '{"value":144}', '{"value":128}', "address_formulas"),
        ("large_extra_param", '{"value":25}', '{"value":26}', "limit_25"),
        ("large_extra_param", "bool.and(scalar,fits)", "bool.or(scalar,fits)", "scalar_suffix"),
        ("graph_count", '{"value":16}', '{"value":15}', "all_resources_tracked"),
        ("modulem0_f4", "compare.eq(v39,two)", "compare.eq(v39,one)", "entry_call_edge_agreement"),
        ("modulem0_f5", 'field:u64 = const() {"value":8}', 'field:u64 = const() {"value":0}',
         "block_type_write_read_agreement"),
        ("modulem0_f6", "select(v74,v86,two)", "select(v74,two,v86)", "call_token_selection"),
    ]:
        six.need(fs[name].count(before) == 1, ("control site", name, before))
        modified = dict(fs)
        modified[name] = modified[name].replace(before, after)
        q = next(q for label, _, q in formulas(six, param_proof, modified) if label == theorem)
        yield ("variant_"+name+"_"+theorem, name, before, after, q)


def prove(source, wide, live, six_dir, param_dir, dump, controls):
    sys.path[:0] = [str(HERE), str(six_dir.resolve()), str(param_dir.resolve()), str(live.resolve())]
    import param_proof
    import param_vm
    import six_layout as six
    import wparam_vm
    from scalar_smt import solve, library
    fs, ws = param_vm.functions(source), param_vm.functions(wide)
    for name in REVIEWED + TRANSLATED + param_proof.REVIEWED + param_vm.HELPERS:
        six.need(fs[name] == ws[name], ("ordinary and wide differ", name))
    for n in (35, 36, 37, 38, 39, 66, 67, 96, 98):
        name = "f"+str(n)
        six.need(fs[name] == fs["modulem0_"+name].replace("modulem0_", ""), name)
    reviewed = six.digest("\n".join(fs[n] for n in REVIEWED)+"\n")
    six.need(reviewed == PIN, "review m0 call sites before repinning")
    small = six.digest("\n".join(fs[n] for n in param_proof.REVIEWED)+"\n")
    six.need(small == param_proof.PIN, "review small call sites before repinning")
    sites = {}
    for callee, counts in SITES.items():
        needle = '"function":"'+callee+'"'
        found = {k: v.count(needle) for k, v in fs.items() if needle in v
                 and (callee != "graph_count" or k.startswith("modulem0_"))}
        six.need(found == {"modulem0_f"+str(k): v for k, v in counts.items()}, (callee, found))
        sites[callee] = found
    fragments = {}
    for kind, roots in (("parsers", wparam_vm.PARSERS), ("selectors", wparam_vm.SELECTORS)):
        text = wparam_vm.fragment(fs, roots)
        six.need(text == wparam_vm.fragment(ws, roots), kind)
        fragments[kind] = sha256(text).hexdigest()
    if dump:
        dump.mkdir(parents=True, exist_ok=True)

    def check(name, q, expected):
        if dump:
            (dump/(name+".smt2")).write_text(q, encoding="ascii")
        status = solve(q.encode("ascii"))
        six.need(status == expected, (name, status, expected))
        return dict(name=name, query_sha256=six.digest(q), status=status)

    rows = [check(name, q, expect) for name, expect, q in formulas(six, param_proof, fs)]
    variants = []
    if controls:
        for pos, (label, fn, before, after, q) in enumerate(source_controls(six, param_proof, fs), 1):
            row = check(f"{label}_{pos}", q, "sat")
            variants.append(dict(row, function=fn, original=before, replacement=after))
    all_rows = rows + variants
    six.need(len({r["query_sha256"] for r in all_rows}) == len(all_rows), "duplicate query")
    return dict(schema="hepta.wparam.proof.v1", solver=library().Z3_get_full_version().decode("ascii"),
                scope="m0 slot addresses, arity modes, resource prefix and shared local v9 shape",
                source_sha256=sha256(source.read_bytes()).hexdigest(),
                wide_sha256=sha256(wide.read_bytes()).hexdigest(),
                fragment_sha256=fragments, translated=TRANSLATED, reviewed=REVIEWED, reviewed_sha256=reviewed,
                small_reviewed_sha256=small, call_sites=sites, queries=rows, variants=variants,
                theorems=sum(r["status"] == "unsat" for r in rows),
                sat_checks=sum(r["status"] == "sat" for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--wide", type=Path, required=True)
    parser.add_argument("--param", type=Path, default=HERE.parent/"params")
    parser.add_argument("--six", type=Path, default=HERE.parent/"six")
    parser.add_argument("--live", type=Path, default=Path("examples/hia_selfhost_capacity/live"))
    parser.add_argument("--dump", type=Path)
    parser.add_argument("--check-controls", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prove(args.source, args.wide, args.live, args.six, args.param, args.dump, args.check_controls),
                     sort_keys=True, indent=2))
