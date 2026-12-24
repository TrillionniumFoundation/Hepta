"""Independent QF_BV sequential-event equivalence of the f112 unroll prefix."""
import argparse,ctypes,ctypes.util,json
from pathlib import Path
from hashlib import sha256
lib=ctypes.CDLL(ctypes.util.find_library("z3") or "libz3.so.4")
lib.Z3_mk_config.restype=ctypes.c_void_p
lib.Z3_mk_context.argtypes=[ctypes.c_void_p];lib.Z3_mk_context.restype=ctypes.c_void_p
lib.Z3_del_config.argtypes=[ctypes.c_void_p];lib.Z3_del_context.argtypes=[ctypes.c_void_p]
lib.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lib.Z3_eval_smtlib2_string.restype=ctypes.c_char_p

def check(name,setup,condition):
    cfg=lib.Z3_mk_config();ctx=lib.Z3_mk_context(cfg);lib.Z3_del_config(cfg)
    script="(set-logic QF_BV)\n"+setup+"\n(assert "+condition+")\n(check-sat)\n"
    try:result=lib.Z3_eval_smtlib2_string(ctx,script.encode()).decode().strip()
    finally:lib.Z3_del_context(ctx)
    if result!="unsat":raise ValueError((name,result))
    return {"lemma":name,"solver_result":result,"smtlib2":script,"sha256":sha256(script.encode()).hexdigest()}

def bv(n,bits=8):return f"(_ bv{n} {bits})"
def cond(c,t,f):return f"(ite {c} {t} {f})"
def outcome(tag,i):
    # tag: 0 continued, 1 complete, 2 mismatch, 3 left trap, 4 right trap.
    # payload: number of complete prior byte pairs, or tail index.
    return bv(16*tag+i)
def event_at(i):
    return cond(f"(= e{i} {bv(1,2)})",outcome(2,i),
        cond(f"(= e{i} {bv(2,2)})",outcome(3,i),
        cond(f"(= e{i} {bv(3,2)})",outcome(4,i),outcome(0,i+1))))
def main(p):
    setup="(declare-const size (_ BitVec 8))\n"+"\n".join(f"(declare-const e{i} (_ BitVec 2))" for i in range(4))
    # Abstract events represent exact left read then right read then equality
    # compare: equal=0, mismatch=1, left bounds trap=2, right bounds trap=3.
    # Baseline applies four iterations, retaining prior terminal status.
    prev=outcome(0,0)
    for i in range(4):
        state=f"b{i}"
        body=cond(f"(= {prev} {outcome(0,i)})",
            cond(f"(bvult {bv(i)} size)",event_at(i),outcome(1,i)),prev)
        setup+=f"\n(define-fun {state} () (_ BitVec 8) {body})"
        prev=state
    # Candidate is a nested source sequence: size equality (previous
    # successful iterations imply size>previous index), then exact left/right
    # event; equal continues, others terminate before any later read.
    candidate=outcome(0,4)
    for i in reversed(range(4)):
        candidate=cond(f"(= size {bv(i)})",outcome(1,i),
            cond(f"(= e{i} {bv(0,2)})",candidate,event_at(i)))
    setup+=f"\n(define-fun candidate () (_ BitVec 8) {candidate})"
    lemmas=[check("prefix-terminal-tag-and-first-event-index-exact-all-byte-sized-lengths",setup,"(not (= b3 candidate))"),
        check("tail-entry-iff-size-at-least-four-and-four-matches",setup,
            f"(xor (= candidate {outcome(0,4)}) (and (bvuge size {bv(4)}) "+" ".join(f"(= e{i} {bv(0,2)})" for i in range(4))+"))"),
        check("no-event-for-zero-length",setup+f"\n(assert (= size {bv(0)}))",f"(not (= candidate {outcome(1,0)}))")]
    p.write_text(json.dumps({"status":"PASS","solver":"libz3 QF_BV independent","lemmas":lemmas,
      "source_mapping":"size is identical original u8 workspace read, both original offsets state_get32 are read in exact original order even for size 0; mismatch of recorded size returns before offsets. Each abstract event is the unchanged byte load on begin+i then byte load on other+i then exact compare. Offsets are u32 and i is u8 bounded, so arithmetic does not wrap. No source read occurs before the corresponding size test.",
      "induction":"At i=0, both paths have identical states and no source bytes read. For each successful byte comparison, size>i and previous prefix matches; original loop's next i+1 test and candidate's size==i+1 test are equivalent in this reachable domain. Any mismatch or left/right trap is the first terminal event and both cease before subsequent reads. The symbolic equality proves exact first event number and tag across all 256 sizes and all 4^4 event assignments, treating unreachable assignments conservatively. If both continue at i=4, original loop and candidate are syntactically the same with unchanged read-only state; usual induction establishes equality/first terminal event for every remaining byte. This also covers size exactly4, for which the identical tail fails its guard. No source or workspace write is added.",
      "authority":"DENY_ALL","default_changed":False},indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);main(p.parse_args().output)
