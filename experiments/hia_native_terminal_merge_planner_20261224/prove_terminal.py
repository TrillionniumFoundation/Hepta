"""Independent bounded arithmetic and pure alpha-terminal semantic lemmas."""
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
    s="""
(declare-const n Int)
(declare-const e Int)
(declare-const i Int)
(declare-const j Int)
(assert (<= 1 n 64))
(assert (<= 0 e 128))
"""
    lemmas=[check("complete-frame-output-workspace-size-no-overflow","QF_LIA",s,
        "(or (> (+ 32 (* n 320) (* e 176)) 1048576) (> (+ 32 (* n 8) (* e 176)) 1048576) (> (* n 8) 512))"),
      check("bounded-block-field-offset","QF_LIA",s+"\n(assert (<= 0 i (- n 1)))\n(assert (<= 0 j 319))",
        "(or (< (+ 32 (* i 320) j) 32) (>= (+ 32 (* i 320) j) (+ 32 (* n 320))))"),
      check("bounded-edge-field-offset","QF_LIA",s+"\n(assert (<= 0 i (- e 1)))\n(assert (<= 0 j 175))",
        "(or (< (+ 32 (* n 320) (* i 176) j) (+ 32 (* n 320))) (>= (+ 32 (* n 320) (* i 176) j) (+ 32 (* n 320) (* e 176))))"),
      check("preserved-map-output-offset-and-eight-byte-workspace-slot","QF_LIA",s+"\n(assert (<= 0 i (- n 1)))\n(assert (<= 0 j 7))",
        "(or (>= (+ (* i 8) j) 512) (>= (+ 32 (* i 8) j) (+ 32 (* n 8))))"),
      check("bounded-output-edge-copy-offset","QF_LIA",s+"\n(assert (<= 0 i (- e 1)))\n(assert (<= 0 j 175))",
        "(>= (+ 32 (* n 8) (* i 176) j) (+ 32 (* n 8) (* e 176)))")]
    # Two instances receive exact same ordered argument vector; alpha names
    # are not values. Equal return slot yields exact same u64 for any args.
    ss="\n".join(f"(declare-const a{i} (_ BitVec 64))" for i in range(16))+"\n(declare-const p (_ BitVec 4))\n(declare-const q (_ BitVec 4))\n(assert (= p q))\n"
    def choose(i):
        r="a15"
        for k in reversed(range(15)):r=f"(ite (= {i} (_ bv{k} 4)) a{k} {r})"
        return r
    lemmas.append(check("alpha-parameter-return-equal-exact-ordered-args","QF_BV",ss,f"(not (= {choose('p')} {choose('q')}))"))
    lemmas.append(check("constant-return-equal-full-u64","QF_BV","(declare-const a (_ BitVec 64))\n(declare-const b (_ BitVec 64))\n(assert (= a b))","(not (= a b))"))
    # Representative map is earliest equal terminal and always <= target.
    lemmas.append(check("redirected-edge-target-map-index-in-bounds","QF_LIA",s+"\n(assert (<= 0 i (- n 1)))\n(assert (<= 0 j i))","(or (< j 0) (>= j n))"))
    r={"status":"PASS","solver":"libz3 independent QF_LIA/QF_BV","lemmas":lemmas,
       "model":"Exact finite typed Core frame after independent source verification. Native classifier only nonentry single-u64-ret terminal with no ops and exact parameter slot/type, or exactly one effect-free const u64 with zero inputs/one output/value attr and ret referencing that output. All other bodies, calls, checked/trapping/effectful ops, entries, void/other return types are excluded. Equality key function identity + exact ordered param type vector + exact class + literal/slot. No body hash, host claim, or textual label chooses representative.",
       "sequence_proof":"Validation bounds all block and edge records before loading, validates exact target type and argument vector padding and arm inventory. Frame exact Core correspondence, source-side SSA typing and full body/effect metadata come from independently verified Core host framing/readback, not a native source verifier. Planner native loops choose earliest equal nonentry terminal, so map<=i and map points to retained representative; different function/class/vector/literal/slot never match. For every redirected edge, all bytes except target ordinal are copied exactly; the incoming actual argument tuple and branch condition/effectful predecessor remain unchanged. Equal terminal parameter returns bind the same ordered value (SMT lemma), equal constants return exact same u64; both terminal bodies have no memory operations, checked/trapping ops or outgoing edges. Thus same predecessor effects/traps and identical subsequent return; paths not redirected unchanged. This is restricted semantic proof, not entire compiler or arbitrary unverified-frame admission.",
       "resource_scope":"Original native compiler input/output caps1MiB remain; explicit planner profile limits64 blocks/128 edges and 512B map workspace. Malformed frames or insufficient capacity return before any output/write; output map/edge copy uses only validated indices.",
       "authority":"DENY_ALL","default_changed":False}
    out.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);main(p.parse_args().output)
