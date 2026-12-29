# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the generic scalar induction step over two arbitrary SSA environments."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scalar_smt import FUNCTION, library, solve

WIDTHS = (8, 32, 64)
VARIANTS = ("step", "rhs_unspecified", "reverse_sub", "second_write")


def question(bits, op, variant):
    if bits not in WIDTHS or variant not in VARIANTS:
        raise ValueError("unsupported query")
    if variant == "reverse_sub" and op != "int.sub.wrap":
        raise ValueError("reverse_sub only checks subtraction")
    fn = FUNCTION[op]
    args = ("y", "x") if variant == "reverse_sub" else ("x", "y")
    rhs = "(assert (= (select src y) (select dst y)))"
    write = "(store dst d nextval)"
    if variant == "second_write":
        write = f"(store {write} x (bvnot (select dst x)))"
    return f"""(set-logic QF_AUFBV)
(define-sort Word () (_ BitVec {bits}))
(define-sort Key () (_ BitVec 16))
(define-sort Env () (Array Key Word))
(declare-fun src () Env)
(declare-fun dst () Env)
(declare-fun x () Key)
(declare-fun y () Key)
(declare-fun d () Key)
(declare-fun p () Key)
(assert (distinct d x))
(assert (distinct d y))
(assert (= (select src x) (select dst x)))
{rhs if variant != "rhs_unspecified" else ""}
(assert (= (select src d) ({fn} (select src x) (select src y))))
(define-fun nextval () Word ({fn} (select dst {args[0]}) (select dst {args[1]})))
(define-fun advanced () Env {write})
(assert (or (distinct (select advanced d) (select src d))
            (and (distinct p d) (distinct (select advanced p) (select dst p)))))
(check-sat)
""".encode("ascii")


def run():
    checks = {}
    for bits in WIDTHS:
        for op in sorted(FUNCTION):
            for variant in VARIANTS:
                if variant == "reverse_sub" and op != "int.sub.wrap":
                    continue
                text = question(bits, op, variant)
                result = solve(text)
                if result != ("unsat" if variant == "step" else "sat"):
                    raise ValueError((bits, op, variant, result))
                checks[f"{bits}.{op}.{variant}"] = (result, sha256(text).hexdigest())
    return dict(schema="hepta.hia.scalar-induction.v1", index_bits=16, widths=WIDTHS,
                source={name: sha256((HERE/name).read_bytes()).hexdigest()
                        for name in ("scalar_smt.py", "scalar_induction.py")},
                z3=library().Z3_get_full_version().decode("ascii"),
                unsat=sum(r[0] == "unsat" for r in checks.values()),
                sat=sum(r[0] == "sat" for r in checks.values()), checks=checks)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--smt2", nargs=3, metavar=("WIDTH", "OPCODE", "VARIANT"))
    args = parser.parse_args()
    if args.smt2:
        n, kind, control = args.smt2
        sys.stdout.buffer.write(question(int(n), kind, control))
    else:
        print(json.dumps(run(), indent=2, sort_keys=True))
