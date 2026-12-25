"""Read-only call/line observation of the exact closed developer author profile.
No program emitted by the author is executed; no timing/optimization/adoption claim.
"""
import collections,gzip,hashlib,json,pathlib,sys
P=pathlib.Path;W=P(__file__).resolve().parent;ROOT=W.parent;R=ROOT/'hia-wave17-recovered/wave19-preview/source';sys.path.insert(0,str(R));from tools import generate_hia_selfhost as gen
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
sha=lambda b:hashlib.sha256(b).hexdigest();prior=json.loads(gzip.decompress((ROOT/'hia-wave17-recovered/wave19-preview/six-route-proof/source/seven.json.gz').read_bytes()));source=P(gen.__file__).read_bytes();assert sha(source)==prior['author_api_sha256'];assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==prior['source_support_sha256'];assert P(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py'
S=ROOT/'hia-wave17-author-helper-selections';pins={k:S/k/'manifest.json' for k in ('totality','memo','liveness','forward','fold')};pins.update(expression=ROOT/'hia-wave17-expression-selection/manifest.json',join=ROOT/'hia-author-environment-join-package-2030/helper-recovery/manifest.json');args={k+'_manifest':p for k,p in pins.items()};args.update({k+'_manifest_sha256':sha(p.read_bytes()) for k,p in pins.items()});assert {k:sha(p.read_bytes()) for k,p in pins.items()}==prior['manifest_sha256']
# Identify exact source line not by guessed line number. This observer never changes builder inputs or results.
lines=source.decode().splitlines();defline=lambda marker:next(i for i,x in enumerate(lines,1) if x.strip()==marker)
stmtline=defline("if 'term' in self.block: break");control={
 'guard_shared_effect_materialization':defline("condition = self.expr(s.test)"), # repeated condition line below; locate unique action instead next
 'select_assignment':defline("self.env[target] = self.op('select', [condition, yes, no], before[1])"),
 'select_return':defline("self.block['term'] = {'op': 'ret', 'values': [self.op('select', [condition, yes, no], self.returns)[0]]}"),
 'ordinary_if':defline("cond=self.expr(s.test); base=dict(self.env); keys=list(base)"),
 'while_entry':defline("entry,ee=self.fresh(base); self.jump(entry,self.env,keys)"),
 'return_materialization':defline('val=self.cast(self.expr(s.value),self.returns)'),
 'assignment_materialization':defline('self.env[s.targets[0].id]=self.expr(s.value)')}
# Guard action counted only unique actual line that starts the original helper op emission.
control['guard_shared_effect_materialization']=defline("self.op('call', [condition, self.expr(call.args[0]), self.expr(call.args[1])],")
control_by_line={v:k for k,v in control.items()};calls=collections.Counter();reached=collections.Counter();discarded=collections.Counter();actions=collections.Counter();sitecalls=collections.Counter();sourcegen=str(P(gen.__file__).resolve());native_prefix=str(R/'hepta')+'/'
def profile(frame,event,arg):
 if event!='call':return
 code=frame.f_code;f=code.co_filename
 if f==sourcegen:
  calls['tools/generate_hia_selfhost.py:'+code.co_qualname]+=1
 elif f.startswith(native_prefix) and P(f).name.startswith('hia_author_'):
  sitecalls['hepta/'+P(f).name+':'+code.co_qualname]+=1

def tracing(frame,event,arg):
 if event=='call':
  if frame.f_code.co_filename==sourcegen and frame.f_code.co_qualname=='Builder.statements':return tracing
  return None
 if event=='line':
  lineno=frame.f_lineno
  if lineno==stmtline:
   local=frame.f_locals;node=local['s'];owner=local['self'];tag=type(node).__name__;assert tag in ('Assign','Expr','Return','If','While')
   (discarded if 'term' in owner.block else reached)[tag]+=1
  if lineno in control_by_line:actions[control_by_line[lineno]]+=1
 return tracing
sys.setprofile(profile);sys.settrace(tracing)
try:raw,folded,names,tr,mr,er,jr,lr,fr,cr=gen.document_native_seven_owner(**args)
finally:sys.settrace(None);sys.setprofile(None)
assert verify_program(raw).sha256==prior['actual_raw_core_sha256'] and verify_program(folded).sha256==prior['actual_final_core_sha256'];rendered=render_assembly(folded).encode();assert sha(rendered)==prior['actual_final_assembly_sha256'] and len(folded['functions'])==126
actual={'totality_receipt':tr,'memo_receipt':mr,'expression_receipt':er,'join_receipts':jr,'liveness_receipts':lr,'forward_receipt':fr,'fold_receipt':cr};normalize=lambda o:json.loads(json.dumps(o));assert all(normalize(v)==prior[k] for k,v in actual.items())
report={'status':'ACTUAL_CLOSED_AUTHOR_RESIDUAL_HOST_OWNERSHIP_OBSERVED','source_support_sha256':prior['source_support_sha256'],'generator_sha256':sha(source),'historical_manifest_sha256':prior['manifest_sha256'],'actual_raw_core_sha256':verify_program(raw).sha256,'actual_final_core_sha256':verify_program(folded).sha256,'actual_final_assembly_sha256':sha(rendered),'actual_functions':len(folded['functions']),'whole_seven_native_receipts_independently_equal':True,'observed_host_statement_dispatch_by_kind':dict(reached),'discarded_statement_attempt_after_terminal':dict(discarded),'observed_host_original_statement_materialization_branches':dict(actions),'source_line_coordinates':{'terminal_first_test':stmtline,**control},'generator_python_call_counts':dict(sorted(calls.items())),'native_owner_relay_python_call_counts':dict(sorted(sitecalls.items())),'call_counts_are_not_timing_or_semantic_ownership_proof':True,'native_decision_receipts_unchanged':True,'no_arbitrary_program_execution':True,'untouched_default':True,'current_cold_admission':False}
(W/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('generator_python_call_counts','native_owner_relay_python_call_counts')},indent=2))
