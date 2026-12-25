"""Run fixed companion mathematical model on local libz3, not native program execution."""
import ctypes,hashlib,json
from pathlib import Path
W=Path(__file__).resolve().parent;p=W/'additional-obligations.smt2';raw=p.read_bytes();libpath=Path('/lib/x86_64-linux-gnu/libz3.so.4');lib=ctypes.CDLL(str(libpath))
for name,argtypes,restype in [('Z3_mk_config',[],ctypes.c_void_p),('Z3_mk_context',[ctypes.c_void_p],ctypes.c_void_p),('Z3_del_config',[ctypes.c_void_p],None),('Z3_eval_smtlib2_string',[ctypes.c_void_p,ctypes.c_char_p],ctypes.c_char_p),('Z3_del_context',[ctypes.c_void_p],None)]:
 f=getattr(lib,name);f.argtypes=argtypes;f.restype=restype
config=lib.Z3_mk_config();assert config;ctx=lib.Z3_mk_context(config);lib.Z3_del_config(config);assert ctx
try:res=lib.Z3_eval_smtlib2_string(ctx,raw).decode('utf-8')
finally:lib.Z3_del_context(ctx)
(W/'ACTUAL-ADDITIONAL-SMT-RESULT.txt').write_text(res);lines=res.splitlines();assert lines.count('unsat')==12 and 'sat' not in lines and 'unknown' not in lines and '(error' not in res,res
h=lambda b:hashlib.sha256(b).hexdigest();out={'status':'TWELVE_ADDITIONAL_ABSTRACT_BOUNDED_ARITHMETIC_AND_REFINEMENT_OBLIGATIONS_UNSAT','obligations_sha256':h(raw),'actual_solver_library_sha256':h(libpath.read_bytes()),'actual_solver_transcript_sha256':h(res.encode()),'actual_proved_negations_unsat':12,'subject_actual_prs':[2273,2271,2270],'conditional_on_original_verified_shape_frame_result_and_witness':True,'compiled_machine_code_formally_verified':False,'original_semantic_witness_replaced':False,'whole_native_delivery':False}
(W/'ADDITIONAL-REPORT.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(res);print(json.dumps(out,sort_keys=True))
