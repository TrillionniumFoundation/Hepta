"""Run local libz3 on fixed SMT-LIB obligations, not native program or verifier execution."""
import ctypes,hashlib,json
from pathlib import Path
W=Path(__file__).resolve().parent
p=W/'obligations.smt2';raw=p.read_bytes();libpath=Path('/lib/x86_64-linux-gnu/libz3.so.4');assert libpath.is_file()
lib=ctypes.CDLL(str(libpath))
for name,argtypes,restype in [('Z3_mk_config',[],ctypes.c_void_p),('Z3_mk_context',[ctypes.c_void_p],ctypes.c_void_p),('Z3_del_config',[ctypes.c_void_p],None),('Z3_eval_smtlib2_string',[ctypes.c_void_p,ctypes.c_char_p],ctypes.c_char_p),('Z3_del_context',[ctypes.c_void_p],None)]:
 f=getattr(lib,name);f.argtypes=argtypes;f.restype=restype
config=lib.Z3_mk_config();assert config;ctx=lib.Z3_mk_context(config);lib.Z3_del_config(config);assert ctx
try:res=lib.Z3_eval_smtlib2_string(ctx,raw).decode('utf-8')
finally:lib.Z3_del_context(ctx)
(W/'ACTUAL-SMT-RESULT.txt').write_text(res)
lines=res.splitlines();assert lines.count('unsat')==10 and 'sat' not in lines and 'unknown' not in lines and '(error' not in res,res
h=lambda b:hashlib.sha256(b).hexdigest()
out={'status':'TEN_ABSTRACT_BOUNDED_ARITHMETIC_AND_REFINEMENT_OBLIGATIONS_UNSAT','obligations_sha256':h(raw),'actual_solver_library_sha256':h(libpath.read_bytes()),'actual_solver_transcript_sha256':h(res.encode()),'actual_proved_negations_unsat':10,'subject_leaf_original_source_sha256':'da9377986325e54084d122ddd15ab11171c626e4f9532613fdf2bb8f4e2e3067','subject_actual_scope_pr':2272,'compiled_machine_code_formally_verified':False,'original_semantic_witness_replaced':False,'whole_native_delivery':False}
(W/'REPORT.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(res);print(json.dumps(out,sort_keys=True))
