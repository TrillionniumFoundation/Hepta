"""Independent bit-vector proof of the exact f39 guard/value identity."""
import argparse,ctypes,ctypes.util,json
from pathlib import Path
from hashlib import sha256
lib=ctypes.CDLL(ctypes.util.find_library('z3') or 'libz3.so.4')
lib.Z3_mk_config.restype=ctypes.c_void_p;lib.Z3_mk_context.argtypes=[ctypes.c_void_p];lib.Z3_mk_context.restype=ctypes.c_void_p
lib.Z3_del_config.argtypes=[ctypes.c_void_p];lib.Z3_del_context.argtypes=[ctypes.c_void_p]
lib.Z3_eval_smtlib2_string.argtypes=[ctypes.c_void_p,ctypes.c_char_p];lib.Z3_eval_smtlib2_string.restype=ctypes.c_char_p
def check(name,setup,bad):
 cfg=lib.Z3_mk_config();ctx=lib.Z3_mk_context(cfg);lib.Z3_del_config(cfg)
 script='(set-logic QF_BV)\n(set-option :timeout 10000)\n'+setup+'\n(assert '+bad+')\n(check-sat)\n'
 try:result=lib.Z3_eval_smtlib2_string(ctx,script.encode()).decode().strip()
 finally:lib.Z3_del_context(ctx)
 assert result=='unsat',(name,result)
 return {'lemma':name,'solver_result':result,'smtlib2':script,'sha256':sha256(script.encode()).hexdigest()}
def main(out):
 interval='''(declare-const a (_ BitVec 64))
(declare-const n (_ BitVec 64))
(define-fun guard () Bool (and (bvule a n) (bvule (_ bv8 64) (bvsub n a))))
'''
 bounds='(and '+ ' '.join(f'(and (bvule a (bvadd a (_ bv{i} 64))) (bvult (bvadd a (_ bv{i} 64)) n))' for i in range(8))+')'
 lemmas=[check('guard_implies_all_eight_accesses_in_bounds_without_modular_wrap',interval,'(and guard (not '+bounds+'))'),
 check('guard_false_when_offset_exceeds_extent',interval,'(and (bvugt a n) guard)'),
 check('guard_false_for_complete_four_through_seven_byte_tail',interval,'(and (bvule a n) (bvule (_ bv4 64) (bvsub n a)) (bvult (bvsub n a) (_ bv8 64)) guard)')]
 setup='\n'.join(f'(declare-const b{i} (_ BitVec 8))' for i in range(8))+'\n'
 def concat(xs):return xs[0] if len(xs)==1 else '(concat '+xs[0]+' '+concat(xs[1:])+')'
 full=concat([f'b{i}' for i in range(7,-1,-1)])
 low=concat([f'b{i}' for i in range(3,-1,-1)])
 setup+=f'(define-fun full () (_ BitVec 64) {full})\n(define-fun original () (_ BitVec 64) ((_ zero_extend 32) {low}))\n'
 lemmas.append(check('masked_little_endian_u64_equals_original_four_bytes_for_all_high_and_low_values',setup,'(not (= (bvand full (_ bv4294967295 64)) original))'))
 report={'status':'PASS_INDEPENDENT_EXACT_U64_GUARD_AND_VALUE_LEMMAS','lemmas':lemmas,'proof_scope':'For a valid initialized ordinary private byte allocation, length is pure; guarded eight-byte extent has all original and extra bytes valid with no offset wrap, no alignment assumption. Existing v9 unaligned little-endian complete-word semantics and the mask make all extra bytes unobservable; literal original four-load fallback on every false guard retains all sequential short/trap semantics. Actual independent VM/native quality still separate.','no_default_or_runtime_or_admission_change':True}
 with out.open('x') as f:json.dump(report,f,sort_keys=True,indent=2);f.write('\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);main(p.parse_args().output)
