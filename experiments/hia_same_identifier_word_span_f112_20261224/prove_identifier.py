"""Independent finite-bit-vector lemmas and induction for explicit word-span compare."""
import argparse,ctypes,ctypes.util,json
from pathlib import Path
from hashlib import sha256
lib=ctypes.CDLL(ctypes.util.find_library("z3") or "libz3.so.4")
lib.Z3_mk_config.restype=ctypes.c_void_p
lib.Z3_mk_context.argtypes=[ctypes.c_void_p];lib.Z3_mk_context.restype=ctypes.c_void_p
lib.Z3_del_config.argtypes=[ctypes.c_void_p]
lib.Z3_del_context.argtypes=[ctypes.c_void_p]
lib.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lib.Z3_eval_smtlib2_string.restype=ctypes.c_char_p

def lit(x):return "(_ bv%d 64)"%x
def decl(*xs):return "\n".join("(declare-const %s (_ BitVec 64))"%x for x in xs)
def check(name,setup,condition):
    cfg=lib.Z3_mk_config();ctx=lib.Z3_mk_context(cfg);lib.Z3_del_config(cfg)
    script="(set-logic QF_BV)\n"+setup+"\n(assert "+condition+")\n(check-sat)\n"
    try:result=lib.Z3_eval_smtlib2_string(ctx,script.encode()).decode().strip()
    finally:lib.Z3_del_context(ctx)
    if result!="unsat":raise ValueError((name,result))
    return {"lemma":name,"solver_result":result,"smtlib2":script,"sha256":sha256(script.encode()).hexdigest()}

def main(out):
    chunks=[]
    setup=decl("n","b","o","s","i","j")+"""
(assert (bvule n (_ bv1048576 64)))
(assert (bvule b (_ bv4294967295 64)))
(assert (bvule o (_ bv4294967295 64)))
(assert (bvule s (_ bv255 64)))
(assert (bvule (_ bv8 64) s))
(assert (bvule b n))
(assert (bvule o n))
(assert (bvule s (bvsub n b)))
(assert (bvule s (bvsub n o)))
(assert (bvule i s))
(assert (bvuge (bvsub s i) (_ bv8 64)))
(assert (bvult j (_ bv8 64)))
"""
    for base in ("b","o"):
        addr=f"(bvadd (bvadd {base} i) j)"
        chunks.append(check(f"all-eight-bytes-in-source-{base}",setup,f"(or (bvult {addr} {base}) (bvuge {addr} n))"))
        chunks.append(check(f"whole-word-end-in-source-{base}",setup,f"(bvugt (bvadd (bvadd {base} i) (_ bv8 64)) n)"))
    chunks.append(check("loop-invariant-progress",setup,"(or (bvule (bvadd i (_ bv8 64)) i) (bvugt (bvadd i (_ bv8 64)) s))"))
    tail=decl("s","i")+'''
(assert (bvule s (_ bv255 64)))
(assert (bvule i s))
(assert (bvult (bvsub s i) (_ bv8 64)))
'''
    chunks.append(check("exit-residual-at-most-seven",tail,"(bvugt (bvsub s i) (_ bv7 64))"))
    byte_setup="\n".join(f"(declare-const {side}{j} (_ BitVec 8))" for side in ("a","b") for j in range(8))
    left="(concat "+" ".join(f"a{j}" for j in reversed(range(8)))+")"
    right="(concat "+" ".join(f"b{j}" for j in reversed(range(8)))+")"
    # SMT concat is binary; nesting preserves exact little-endian interpretation.
    def pack(side):
        v=f"{side}0"
        for j in range(1,8):v=f"(concat {side}{j} {v})"
        return v
    eq="(and "+" ".join(f"(= a{j} b{j})" for j in range(8))+")"
    chunks.append(check("little-endian-word-equality-iff-all-eight-byte-equalities",byte_setup,f"(xor (= {pack('a')} {pack('b')}) {eq})"))
    # For every actual u32 offset, loop index byte domain cannot wrap u64,
    # even in malformed fallback; the fallback keeps exact original sequence.
    malformed=decl("b","i")+'''
(assert (bvule b (_ bv4294967295 64)))
(assert (bvult i (_ bv255 64)))
'''
    chunks.append(check("malformed-fallback-index-no-wrap",malformed,"(bvult (bvadd b i) b)"))
    report={"status":"PASS","solver":"libz3 QF_BV independent", "lemmas":chunks,
            "induction":"At i=0 no bytes compared. Guard ensures both entire original spans within immutable source. By packed equivalence, one successful word comparison is equivalent to eight successful sequential byte comparisons; a failed comparison returns exactly 0, since no read in the chunk can trap. Progress i+=8 preserves equality of all prefix bytes and interval invariants. At loop exit remaining <=7, unchanged original byte loop completes. If length mismatch, early original return occurs before reading offsets; if short or any guard false, i=0 and unchanged original byte loop preserves exact first mismatch and first bounds trap. All workspace reads before branching unchanged; function never writes either buffer. Overlap of read-only spans is harmless.",
            "default_changed":False,"authority":"DENY_ALL"}
    out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args();main(a.output)
