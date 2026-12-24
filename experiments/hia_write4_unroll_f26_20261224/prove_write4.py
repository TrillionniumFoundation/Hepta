"""Independent bit-vector and sequential-write proof of f26 unroll."""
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

def bv(n):return f"(_ bv{n} 64)"
def main(out):
    setup="(declare-const x (_ BitVec 64))\n(declare-const at (_ BitVec 64))\n(declare-const cap (_ BitVec 64))"
    old="x";lemmas=[]
    for i in range(4):
        new=f"(bvlshr x {bv(8*i)})"
        lemmas.append(check(f"iterative-shift-low-byte-equals-direct-{i}",setup,
                 f"(not (= (bvand {old} {bv(255)}) (bvand {new} {bv(255)})))"))
        old=f"(bvlshr {old} {bv(8)})"
    limited=setup+f"\n(assert (bvule cap {bv(1<<20)}))"
    for i in range(1,4):
        lemmas.append(check(f"if-first-store-valid-no-reached-wrap-{i}",limited+f"\n(assert (bvult at cap))",
                 f"(bvult (bvadd at {bv(i)}) at)"))
    # If candidate/old first store succeeds, valid addresses are consecutive.
    # The first failure monotonically excludes later writes on admitted cap.
    for i in range(1,4):
        lemmas.append(check(f"if-prefix-invalid-no-later-valid-{i}",limited+f"\n(assert (bvult at cap))",
            f"(and (bvuge (bvadd at {bv(i-1)}) cap) (bvult (bvadd at {bv(i)}) cap))"))
    report={"status":"PASS","solver":"libz3 QF_BV independent","lemmas":lemmas,
        "induction":"Original starts i=0 and x0=x. On each reached iteration i=0..3, it stores low octet of xi at (at+i) mod 2^64, then computes xi+1=xi>>8 and increments i. All four original shifts use constant 8 <64, so none can trap; the direct candidate shifts 8,16,24 also cannot trap. The bit-vector lemmas establish equality of the byte values at each identical modular address for every uint64 x and at. Both sequences use the same buffer.store width, order and bounds check. The first invalid address traps before that byte is written, leaving precisely the identical earlier bytes and unchanged workspace/source. If at itself is invalid, no modular wrap later can be reached because both first stores trap. If at is admitted under the original <=1 MiB output limit, later addresses cannot wrap and first failing byte determines the prefix; the independent proof includes the prefix monotonicity. After four successful stores, both return original 0. Removal only concerns the loop counter, terminal comparison and total pure shifts, not any observable write or trap.",
        "default_changed":False,"authority":"DENY_ALL"}
    out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);main(p.parse_args().output)
