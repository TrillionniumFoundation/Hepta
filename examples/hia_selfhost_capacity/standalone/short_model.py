# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Finite and SMT arithmetic checks for the fixed short-bootstrap templates."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

B, L = 1 << 32, 1 << 16
MAX_EXACT = 1 << 53
MACHINE = "318cb259dccdebb7584fee67383ad531e7c72591d3f4609f2d39d04390846a23"
LOWER = "ecd181601ae90e4338e1ebfdd83bba68fe274eee7e750db06217a5448e587f3e"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def query(name, theory, context, rule, control=False):
    claim = rule if control else "(not "+rule+")"
    text = "\n".join([f"(set-logic {theory})", *context, "(assert "+claim+")", "(check-sat)", ""])
    return name, "sat" if control else "unsat", text.encode("ascii")


def bits(n, width=32):
    return f"(_ bv{n} {width})"


def bv_context(names):
    return [f"(declare-const {name} (_ BitVec 32))" for name in names.split()]


def integers(names):
    return [f"(declare-const {name} Int)" for name in names.split()]


def bitvectors():
    base = bv_context("a b c d")+["(define-fun x () (_ BitVec 64) (concat b a))",
                                  "(define-fun y () (_ BitVec 64) (concat d c))"]
    carry = "(ite (bvult (bvadd a c) a) (_ bv1 32) (_ bv0 32))"
    borrow = "(ite (bvult a c) (_ bv1 32) (_ bv0 32))"
    yield query("add", "QF_BV", base,
                f"(= (concat (bvadd (bvadd b d) {carry}) (bvadd a c)) (bvadd x y))")
    yield query("subtract", "QF_BV", base,
                f"(= (concat (bvsub (bvsub b d) {borrow}) (bvsub a c)) (bvsub x y))")
    for rel in ("bvult", "bvule", "bvugt", "bvuge"):
        yield query(rel, "QF_BV", base, f"(= (ite (= b d) ({rel} a c) ({rel} b d)) ({rel} x y))")
    yield query("equal", "QF_BV", base, "(= (and (= b d) (= a c)) (= x y))")
    yield query("different", "QF_BV", base, "(= (or (distinct b d) (distinct a c)) (distinct x y))")
    yield query("narrow_u8", "QF_BV", base, "(= ((_ extract 7 0) a) ((_ extract 7 0) x))")
    yield query("narrow_u32", "QF_BV", base, "(= a ((_ extract 31 0) x))")
    for direction in ("left", "right"):
        conditions = []
        for count in range(64):
            u = bits(count)
            if direction == "left":
                op = "bvshl"
                if count >= 32:
                    lo, hi = bits(0), f"(bvshl a {bits(count-32)})"
                else:
                    lo = f"(bvshl a {u})"
                    hi = f"(bvadd (bvshl b {u}) (bvlshr a {bits(32-count)}))"
            else:
                op = "bvlshr"
                if count >= 32:
                    lo, hi = f"(bvlshr b {bits(count-32)})", bits(0)
                else:
                    lo = f"(bvadd (bvlshr a {u}) (bvshl b {bits(32-count)}))"
                    hi = f"(bvlshr b {u})"
            conditions.append(f"(= (concat {hi} {lo}) ({op} x {bits(count,64)}))")
        yield query(direction+"_64_counts", "QF_BV", base, "(and "+" ".join(conditions)+")")


def memory():
    base = bv_context("q0 q1 q2 a b")+[
        "(declare-const byte (_ BitVec 8))", "(define-fun old () (_ BitVec 96) (concat q2 (concat q1 q0)))"]
    for off in range(4):
        shift = 8*off
        s, r = bits(shift), bits(32-shift)
        mask, keep = bits((1 << shift)-1), bits(B-(1 << shift))
        low = f"(bvadd (bvlshr q0 {s}) (bvshl q1 {r}))"
        high = f"(bvadd (bvlshr q1 {s}) (bvshl q2 {r}))"
        oldword = f"((_ extract {shift+63} {shift}) old)"
        yield query(f"readword_{off}", "QF_BV", base, f"(= (concat {high} {low}) {oldword})")
        v0 = f"(bvadd (bvand q0 {mask}) (bvshl a {s}))"
        v1 = f"(bvadd (bvlshr a {r}) (bvshl b {s}))"
        v2 = f"(bvadd (bvlshr b {r}) (bvand q2 {keep}))"
        exact = f"(concat ((_ extract 95 {shift+64}) old) (concat b a))"
        if shift:
            exact = f"(concat {exact} ((_ extract {shift-1} 0) old))"
        yield query(f"writeword_{off}", "QF_BV", base, f"(= (concat {v2} (concat {v1} {v0})) {exact})")
        oldbyte = f"((_ extract {shift+7} {shift}) q0)"
        read = f"((_ extract 7 0) (bvlshr q0 {s}))"
        delta = f"(bvsub ((_ zero_extend 24) byte) ((_ zero_extend 24) {oldbyte}))"
        write = f"(bvadd q0 (bvshl {delta} {s}))"
        clear = bits(B-1-(255 << shift))
        new = f"(bvor (bvand q0 {clear}) (bvshl ((_ zero_extend 24) byte) {s}))"
        yield query(f"byte_{off}", "QF_BV", base, f"(and (= {read} {oldbyte}) (= {write} {new}))")
    yield query("fill_word", "QF_BV", base,
                "(= (bvmul ((_ zero_extend 24) byte) (_ bv16843009 32))"
                " (concat byte (concat byte (concat byte byte))))")


def algebra():
    # p[i,j] denotes a product of two unsigned 16-bit limbs. Independent
    # p variables in the full interval overapproximate every feasible product.
    pairs = [(i, j) for i in range(4) for j in range(4) if i+j < 4]
    base = []
    for i, j in pairs:
        base += [f"(declare-const p{i}{j} Int)", f"(assert (<= 0 p{i}{j} {(L-1)**2}))"]
    for k in range(4):
        summands = [f"p{i}{j}" for i, j in pairs if i+j == k]
        if k:
            summands.append(f"(div t{k-1} {L})")
        expr = summands[0] if k == 0 else "(+ "+" ".join(summands)+")"
        base += [f"(define-fun t{k} () Int {expr})"]
    result = "(+ "+" ".join(f"(* {L**k} (mod t{k} {L}))" for k in range(4))+")"
    poly = "(+ "+" ".join(f"(* {L**(i+j)} p{i}{j})" for i, j in pairs)+")"
    yield query("limb_reconstruction", "QF_LIA", base,
                f"(and (= {poly} (+ {result} (* {B*B} (div t3 {L})))) (<= 0 {result} {B*B-1}))")
    yield query("limb_bounds", "QF_LIA", base, "(and "+" ".join(f"(<= 0 t{k} {2**35-1})" for k in range(4))+")")
    digits = integers("a b digit")+[
        f"(assert (and (<= 0 a {B-1}) (<= 0 b {B-1}) (<= 0 digit 9)))",
        "(define-fun n () Int (+ (* a 10) digit))", f"(define-fun next () Int (+ (* b 10) (div n {B})))"]
    yield query("decimal_step", "QF_LIA", digits,
                f"(and (= (+ (mod n {B}) (* {B} next)) (+ (* 10 (+ a (* {B} b))) digit))"
                f" (<= 0 n {MAX_EXACT}) (<= 0 next {MAX_EXACT}))")
    bounds = integers("n h count top extent")+[
        f"(assert (and (<= 0 n {B-1}) (<= 0 h {B-1}) (<= 0 count {B-1}) (<= 0 top {B-1})"
        f" (<= 0 extent 16777216)))", f"(define-fun off () Int (+ n (* {B} h)))",
        f"(define-fun len () Int (+ count (* {B} top)))"]
    yield query("checked_shift_domain", "QF_LIA", bounds, "(= (and (= h 0) (< n 64)) (< off 64))")
    yield query("byte_bounds", "QF_LIA", bounds, "(= (and (= h 0) (< n extent)) (< off extent))")
    yield query("word_bounds", "QF_LIA", bounds, "(= (and (= h 0) (<= (+ n 8) extent)) (<= (+ off 8) extent))")
    yield query("fill_bounds", "QF_LIA", bounds,
                "(= (and (= h 0) (= top 0) (<= (+ n count) extent)) (<= (+ off len) extent))")
    yield query("fill_partition", "QF_LIA", bounds+[
        "(define-fun lead () Int (mod (- 4 (mod n 4)) 4))",
        "(define-fun head () Int (ite (< count lead) count lead))",
        "(define-fun words () Int (div (- count head) 4))",
        "(define-fun tail () Int (mod (- count head) 4))"],
        "(and (<= 0 head 3) (<= 0 words) (<= 0 tail 3) (= (+ head (* 4 words) tail) count)"
        " (or (= head count) (= (mod (+ n head) 4) 0)))")
    yield query("last_accessible_byte", "QF_LIA", bounds,
                "(and (= extent 16777216) (= off 16777215) (= len 1) (= (+ off len) extent))", True)
    frame = integers("size written outputpos workspacepos")+[
        "(assert (and (<= 41 size 1048576) (<= 1 written 1048576)"
        " (<= 0 outputpos) (< outputpos written) (<= 0 workspacepos 16777215)))"]
    yield query("adapter_regions", "QF_LIA", frame,
                "(and (<= size 8388608) (<= 1048576 8388608)"
                " (< (div (- size 1) 4) 262144) (<= 262144 (+ 262144 (div outputpos 4)) 524287)"
                " (<= 524288 (+ 524288 (div workspacepos 4)) 4718591))")
    phase = integers("p n pos extent")+[
        f"(assert (and (<= 0 p 2) (<= 0 n {B*B-1}) (<= 0 pos {B-1}) (<= 0 extent 1048576)))",
        "(define-fun enough () Bool (or (= p 1) (and (<= pos extent) (<= n (- extent pos)))))",
        "(define-fun fallback () Bool (and (distinct n 0) (distinct p 0) (not enough)))"]
    yield query("f45_reentry_condition", "QF_LIA", phase, "(= fallback (and (= p 2) (> n 0) (> (+ pos n) extent)))")
    yield query("f45_full_control", "QF_LIA", phase, "(and (= p 2) (= pos extent) (= n 1) fallback)", True)


def finite():
    for idx in range(256):
        value = sum(j*((idx//j) % 2)*((idx//(16*j)) % 2) for j in (1, 2, 4, 8))
        need(value == (idx//16 & idx % 16), "nibble")
    for x in (0, 1):
        for y in (0, 1):
            need(x+y-(x & y) == x | y and x+y-2*(x & y) == x ^ y, "bit combination")
    need((2**26-1)**2 < MAX_EXACT, "fast product")
    need(B == L**2 and (B-1)*2+1 < MAX_EXACT, "word sums")
    return dict(nibble_pairs=256, boolean_pairs=4, fast_product_max=(2**26-1)**2)


def run(live, stage, awk, dump):
    sys.path.insert(0, str(live.resolve()))
    from scalar_smt import solve, library
    need(sha256((stage/"machine16.awk").read_bytes()).hexdigest() == MACHINE, "machine model")
    need(sha256((awk/"lower.awk").read_bytes()).hexdigest() == LOWER, "lower model")
    checks = finite()
    rows = []
    if dump:
        dump.mkdir(parents=True, exist_ok=True)
    for group in (bitvectors, memory, algebra):
        for name, expected, q in group():
            if dump:
                (dump/(name+".smt2")).write_bytes(q)
            status = solve(q)
            need(expected == status, (name, status))
            rows.append(dict(name=name, query_sha256=sha256(q).hexdigest(), status=status))
    need(len(set(x["query_sha256"] for x in rows)) == len(rows), "duplicate query")
    return dict(schema="hepta.short.model.v1", machine_sha256=MACHINE, lower_sha256=LOWER,
                solver=library().Z3_get_full_version().decode("ascii"), queries=rows, finite=checks,
                scope="mathematical models of reviewed operators and adapter bounds",
                theorems=sum(x["status"] == "unsat" for x in rows), controls=sum(x["status"] == "sat" for x in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=Path, default=Path("examples/hia_selfhost_capacity/live"))
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--awk", type=Path, help="historical lower.awk directory, defaults to stage")
    parser.add_argument("--dump", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.live, args.stage, args.awk or args.stage, args.dump), sort_keys=True, indent=2))
