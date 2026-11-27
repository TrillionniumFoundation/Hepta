"""Actual Value policy snapshots and native analysis versus the original Python API."""
from pathlib import Path
import argparse,ast,ctypes as C,hashlib,json,mmap,os,platform,signal,struct,sys,time,traceback
from hepta.hia_program import verify_program
from hepta import hia_static_budget as original
from hepta.hia_heap_bound import HIAHeapBoundRejected
from tools.qualify_hia_result_value_subprocess import Bound,Engine,Values,make_value,word,sweep
from tools.qualify_hia_result_value_platform import args_and_dict,name
from tools.qualify_hia_program_llvm_budget_graph import Native,module,pin
from tools import qualify_hia_program_llvm_budget_pipeline as raw_cases
ZERO=(0,0,0)
DEFAULT=dict(max_allocator_interactions=1000000,max_vm_ticks=10000000,max_call_depth=256,max_live_heap_bytes=1073741824)
class Fixture:
 def __init__(self,build,owner):
  self.bound=Bound(owner);assert self.bound.call(0)['status']==0
  self.values=Values(Engine(self.bound));self.native=Native(build/'program-llvm-budget-values.flat')
  self.out=mmap.mmap(-1,160<<20);self.op=C.addressof(C.c_char.from_buffer(self.out))
  self.baseline=word(self.bound.owner.context,72)
 def close(self):
  sweep(self.values,self.bound);self.bound.close();self.out.close();self.native.close()
 def make(self,value):
  previous=sys.get_int_max_str_digits()
  try:
   sys.set_int_max_str_digits(0)
   return make_value(self.values,value)
  finally:sys.set_int_max_str_digits(previous)
 def run(self,checked,limitscap):
  core=checked.canonical_bytes
  profile=0 if checked.structured_bytes is None else int(json.loads(checked.structured_bytes)['schema'].rsplit('v',1)[1])
  frame=bytearray(128);struct.pack_into('<8s2Q',frame,0,b'HIABGV01',0,len(core));struct.pack_into('<3Q',frame,24,*limitscap);struct.pack_into('<Q',frame,48,profile)
  raw=bytes(frame)+core;s=C.create_string_buffer(raw)
  rc=int(self.native.fn(s,len(raw),self.op,len(self.out),self.bound.owner.context,2048))
  head=bytes(self.out[:192])
  assert rc==0 and head[:8]==b'HIABGVR1',(rc,head.hex(),bytes(self.out[192:800]).hex())
  cap=struct.unpack_from('<3Q',head,24)
  if word(head,96):
   assert all(cap);self.values.held.add(cap)
  else:assert cap==ZERO
  return head,cap

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--owner',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--smoke',action='store_true');args=ap.parse_args()
 assert platform.python_version()=='3.14.4';signal.alarm(300);args.output.mkdir()
 before=set(os.listdir('/proc/self/fd'));started=time.monotonic()
 fix=Fixture(args.build,args.owner);v=fix.values;rows=[]
 report=dict(schema='hia.program-llvm.budget-values.original-comparison.v1',passed=False,
  product=fix.native.pin,owner=pin(args.owner.read_bytes()),logical_roles=7,groups=rows,
  fresh_verified_input_precondition=True,whole_public_llvm_qualified=False,
  arbitrary_custom_key_hash_equality_qualified=False)
 def save():(args.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 def test(case,doc,limits=None,**changes):
  if limits is None:limits={**DEFAULT,**changes}
  checked=verify_program(doc);error=None;expected=None
  try:expected=original.qualify_bounded_resources(checked,limits=limits)
  except (original.HIAStaticBudgetRejected,HIAHeapBoundRejected,ValueError)as exc:error=exc
  cap=fix.make(limits);head,actual=fix.run(checked,cap)
  (args.output/'last-head.bin').write_bytes(head);(args.output/'last-state.bin').write_bytes(bytes(fix.out[192:2048]))
  assert word(head,8)==0 and word(head,88)==1 and word(head,96)==1 and word(head,120)==1 and word(head,136)==0,(case,head.hex())
  assert word(fix.bound.owner.context,72)==fix.baseline,(case,'actual root guard retained')
  if error is None:
   assert word(head,16)==1,(case,head.hex())
   result=v.python_value(actual)
   assert result==expected,(case,result,expected)
   evidence=dict(report_sha256=result['sha256'],result=pin(json.dumps(result,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()))
  else:
   assert word(head,16)==2,(case,head.hex())
   actualname=name(v,actual);namespace,captured,typename=args_and_dict(v,actual)
   values=v.python_value(captured);fields=v.python_value(namespace)
   assert actualname==type(error).__name__ and values==error.args,(case,actualname,values,type(error).__name__,error.args)
   if hasattr(error,'code'):assert fields.get('code')==error.code,(case,fields,error.code)
   for item in(namespace,captured,typename):v.drop(item)
   evidence=dict(error_class=actualname,error_args=list(values),code=getattr(error,'code',None))
  v.drop(actual);v.drop(cap)
  rows.append(dict(case=case,passed=True,core=pin(checked.canonical_bytes),**evidence));save()
  print('NATIVE_VALUE_BUDGET_PASS',case,flush=True)
  return expected
 try:
  test('initial-real-plain-dictionary',module(2,2,False))
  if not args.smoke:
   for value in ([],(),0,1.0,True,'policy',b'policy'):
    test('not-plain-object-'+type(value).__name__,module(1),limits=value)
   # None is separate from the test helper's default-policy sentinel.
   bad=fix.make(None);checked=verify_program(module(1));head,cap=fix.run(checked,bad)
   assert word(head,16)==2 and word(head,120)==1
   namespace,captured,typename=args_and_dict(v,cap)
   assert v.python_value(captured)==('E_HIA_BUDGET_POLICY: bounded resource limits must be a plain object',)
   for item in(namespace,captured,typename,cap,bad):v.drop(item)
   rows.append(dict(case='not-plain-object-NoneType',passed=True));save()
   for limits,label in [({},'empty'),({**DEFAULT,'extra':0},'extra-five'),({**DEFAULT,'extra':0,'second':0},'extra-six')]:
    test('keys-'+label,module(1),limits=limits)
   for key in DEFAULT:
    test('missing-'+key,module(1),limits={k:x for k,x in DEFAULT.items()if k!=key})
    for value,label in [(True,'bool'),(1.0,'float'),('1','str'),(None,'none'),(-1,'negative'),(-(1<<2048),'bignegative')]:
     test('policy-'+key+'-'+label,module(1),limits={**DEFAULT,key:value})
   # Reuse the unchanged original raw-pipeline domain as input generation only.
   # All assertions below consume real public Value reports/exceptions.
   path=Path(raw_cases.__file__);tree=ast.parse(path.read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
   trial=next(n for n in fn.body if isinstance(n,ast.Try));body=[]
   for node in trial.body:
    if isinstance(node,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='checked'for x in node.targets):break
    body.append(node)
   scope=dict(vars(raw_cases));scope['test']=test
   exec(compile(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])),str(path),'exec'),scope)
   report['original_case_source']=pin(path.read_bytes())
  sweep(v,fix.bound)
  assert word(fix.bound.owner.context,72)==fix.baseline
  fix.close();fix=None
  assert set(os.listdir('/proc/self/fd'))==before
  report.update(passed=True,component_value_policy_qualified=True,wall_seconds=time.monotonic()-started);save()
 except BaseException as exc:
  report.update(error=repr(exc),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-started);save()
  if fix is not None:
   (args.output/'failed-state.bin').write_bytes(bytes(fix.out[:65536]))
  raise
 print('NATIVE_VALUE_BUDGET_ORIGINAL_PASS',len(rows),flush=True)
if __name__=='__main__':main()
