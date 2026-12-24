"""Independent arithmetic/bit-vector lemmas for single-loop f113 bounded hash prefilter."""
import argparse,ctypes,ctypes.util,json
from pathlib import Path
from hashlib import sha256
lib=ctypes.CDLL(ctypes.util.find_library("z3") or "libz3.so.4")
lib.Z3_mk_config.restype=ctypes.c_void_p
lib.Z3_mk_context.argtypes=[ctypes.c_void_p];lib.Z3_mk_context.restype=ctypes.c_void_p
lib.Z3_del_config.argtypes=[ctypes.c_void_p];lib.Z3_del_context.argtypes=[ctypes.c_void_p]
lib.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lib.Z3_eval_smtlib2_string.restype=ctypes.c_char_p

def check(name,logic,setup,condition):
    cfg=lib.Z3_mk_config();ctx=lib.Z3_mk_context(cfg);lib.Z3_del_config(cfg)
    script=f"(set-logic {logic})\n(set-option :timeout 10000)\n"+setup+"\n(assert "+condition+")\n(check-sat)\n"
    try:result=lib.Z3_eval_smtlib2_string(ctx,script.encode()).decode().strip()
    finally:lib.Z3_del_context(ctx)
    if result!="unsat":raise ValueError((name,result))
    return {"lemma":name,"solver_result":result,"smtlib2":script,"sha256":sha256(script.encode()).hexdigest()}

def main(out):
    lemmas=[]
    # Original u32 little-endian buffer value is concatenation of four
    # arbitrary bytes in reverse byte order. A low-byte mismatch excludes
    # complete equality; the converse is deliberately not relied on.
    setup="""
(declare-const a0 (_ BitVec 8))
(declare-const a1 (_ BitVec 8))
(declare-const a2 (_ BitVec 8))
(declare-const a3 (_ BitVec 8))
(declare-const target (_ BitVec 32))
(define-fun hash () (_ BitVec 32) (concat a3 (concat a2 (concat a1 a0))))
"""
    lemmas.append(check("low-byte-mismatch-excludes-full-u32-match","QF_BV",setup,
        "(and (not (= a0 ((_ extract 7 0) target))) (= hash target))"))
    lemmas.append(check("exact-little-endian-low-byte-projection","QF_BV",setup,
        "(not (= ((_ extract 7 0) hash) a0))"))
    # Prove arithmetic high-level with explicit nonnegative range bounds.
    # Product monotonicity is derived by distributivity and nonnegativity
    # in the proof narrative; the solver then proves the exact needed
    # address range from the resulting integer equalities without NIA.
    interval="""
(declare-const n Int)
(declare-const base Int)
(declare-const stride Int)
(declare-const count Int)
(declare-const i Int)
(declare-const p Int)
(declare-const q Int)
(declare-const r Int)
(assert (<= 20 n 1048576))
(assert (<= 0 base (- n 20)))
(assert (<= 0 stride n))
(assert (<= 1 count 128))
(assert (<= 0 i (- count 1)))
(assert (<= 0 p 133169152))
(assert (<= 0 q 133169152))
(assert (<= 0 r))
(assert (= q (+ p r)))
(assert (<= (+ base q) (- n 20)))
"""
    # p=i*stride, q=(count-1)*stride, r=(count-1-i)*stride;
    # max127*1048576 =133169152. All candidate guard evaluations fit u64.
    lemmas.append(check("fast-record-full-four-byte-hash-bounds","QF_LIA",interval,
       "(or (< (+ base p 16) 0) (>= (+ base p 19) n))"))
    lemmas.append(check("fast-guard-max-address-no-u64-wrap","QF_LIA",interval,
       "(or (< (+ base q) 0) (>= (+ base q 20) 18446744073709551616))"))
    lemmas.append(check("fast-rolling-next-address-no-u64-wrap-even-last-increment","QF_LIA",interval,
       "(or (< (+ base p stride) 0) (>= (+ base p stride) 18446744073709551616))"))
    algebra="""
(declare-const b (_ BitVec 64))
(declare-const i (_ BitVec 64))
(declare-const stride (_ BitVec 64))
"""
    lemmas.append(check("rolling-record-modular-distributivity","QF_BV",algebra,
       "(not (= (bvadd (bvadd b (bvmul i stride)) stride) (bvadd b (bvmul (bvadd i (_ bv1 64)) stride))))"))
    lemmas.append(check("fallback-rolling-loop-counter-does-not-wrap","QF_BV",
       "(declare-const i (_ BitVec 64))\n(declare-const count (_ BitVec 64))",
       "(and (bvult i count) (= (bvadd i (_ bv1 64)) (_ bv0 64)))"))
    lemmas.append(check("outer-guard-sum-safe-even-final-complete-span-guard-false","QF_LIA", """
(declare-const n Int)
(declare-const b Int)
(declare-const q Int)
(assert (<= 20 n 1048576))
(assert (<= 0 b (- n 20)))
(assert (<= 0 q 133169152))
""","(or (< (+ b q) 0) (>= (+ b q) 18446744073709551616))"))
    report={"status":"PASS","solver":"libz3 independent QF_BV and QF_LIA","lemmas":lemmas,
       "range_proof":"After count=0 original early return and original target hash read, the optional fast guard establishes 20<=n<=2^20, 1<=count<=128, base<=n-20 and stride<=n. All are unsigned, hence nonnegative. For every i<count, i<=count-1<=127. Therefore p=i*stride, q=(count-1)*stride are in [0,127*2^20] and r=(count-1-i)*stride>=0; distributivity gives q=p+r. The products and sum with base fit <2^28, so the evaluated u64 guard has the same mathematical value. Its final inequality base+q<=n-20 implies record+16..19 inside w for all i. The independent LIA lemmas check resulting exact address bounds and even final unused rolling increment. Rolling record starts base and the modular identity proves it equals the original base+i*stride at every iteration. No index/record/hash capacity is widened.",
       "first_event_induction":"Candidate count=0 returns before any workspace read, otherwise performs the unchanged target state_get32 first. length is pure. The single loop rolls record for the whole domain; the exact modular distributivity lemma and induction imply record=base+i*stride mod 2^64 at every reached index, including arbitrary malformed fallback and wrap. Index increment cannot wrap while i<count. If fast is false, short-circuit fast==0 or ... performs no low-byte read and reaches the one original full-hash site; complete load trap and earliest exact-match order are identical. The extra final record increment is wrapping total arithmetic with no caller-visible effect. If fast is true, all four original hash bytes of every reached record are proven valid, so skipping upper three on a low-byte mismatch cannot hide any trap and the packed equality lemma ensures original full hash also differs. On low-byte equality candidate uses original full hash and original same_identifier, in unchanged order, including any source or metadata trap and exact collision check. Both helper bodies only read, so immutable reads remain equal even if admitted source and workspace views overlap; no concurrent modifications are in the borrowed-buffer contract. At i=0 no record checked; each skipped/nonmatching record is equal miss and advance preserves earliest-match invariant. At first exact hit or trap both stop at same record; if none, both return count. This is a source-level effect/result argument, not a claim about arbitrary racy raw foreign callers or native timing.",
       "f112_composition":"The actual authored/compacted f112 body equals previously proved #1814 f112 exactly. Pure terminal dedup redirects only identical ordered type/vector and constant/parameter return semantics. This does not add new effects, traps or reads. Independent complete Core delta and actual fixture/recurrence gates remain separate.","authority":"DENY_ALL","default_changed":False}
    out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);main(p.parse_args().output)
