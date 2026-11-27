"""Kernel allocation/retirement faults against the actual native Value budget owner."""
from pathlib import Path
import argparse,ctypes as C,errno,json,os,platform,signal,struct,traceback
from tools.qualify_hia_program_llvm_budget_values import Fixture,DEFAULT,word,pin,module,verify_program,args_and_dict,name,original,sweep
from tools.qualify_hia_result_value_deferred_capture import pending_function
from tools.qualify_hia_native_callable_code_owner import deny_native
from tools import qualify_hia_generation_lease_owner_bound as faults
from tools import generate_hia_program_llvm_budget_values_packer as packed
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--owner',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 assert platform.python_version()=='3.14.4';signal.alarm(300);a.output.mkdir()
 before=set(os.listdir('/proc/self/fd'));fix=Fixture(a.build,a.owner);v=fix.values;checked=verify_program(module(2,2,False));rows=[]
 report=dict(schema='hia.program-llvm.budget-values.native-faults.v1',passed=False,groups=rows,product=fix.native.pin,whole_public_llvm_qualified=False)
 def save():(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 ip=C.cast(fix.native.fn,C.c_void_p).value+packed.BRIDGE.index(b'\x0f\x05')+2
 try:
  limits=fix.make(DEFAULT)
  def denied_map():
   deny_native(ip,9,errno.ENOMEM)
   return fix.run(checked,limits)
  head,error=faults.thread_result(denied_map)
  assert word(head,8)==0 and word(head,16)==2 and word(head,96)==1 and word(head,120)==1,head.hex()
  assert name(v,error)=='MemoryError'
  namespace,args,typename=args_and_dict(v,error);assert v.python_value(args)==()and v.python_value(namespace)=={}
  for cap in(namespace,args,typename,error,limits):v.drop(cap)
  assert word(fix.bound.owner.context,72)==fix.baseline
  rows.append(dict(case='real-owned-input-mmap-ENOMEM-creates-MemoryError-and-retires',receipt=head.hex()));save()

  limits=fix.make(DEFAULT)
  def denied_unmap():
   deny_native(ip,11,errno.EIO)
   return fix.run(checked,limits)
  head,result=faults.thread_result(denied_unmap)
  assert word(head,8)==11 and word(head,16)==1 and word(head,88)==1 and word(head,96)==1 and word(head,104)==1 and word(head,120)==0 and word(head,136)==1,head.hex()
  assert word(fix.bound.owner.context,72)==fix.baseline+1
  assert v.python_value(result)==original.qualify_bounded_resources(checked,limits=DEFAULT)
  v.drop(result);v.drop(limits)
  raw=bytearray(128);struct.pack_into('<8sQ',raw,0,b'HIABGV01',1);source=C.create_string_buffer(bytes(raw))
  rc=int(fix.native.fn(source,128,fix.op,len(fix.out),fix.bound.owner.context,2048));retried=bytes(fix.out[:192])
  assert rc==0 and retried[:8]==b'HIABGVR1'and word(retried,8)==0 and word(retried,96)==0 and retried[24:48]==bytes(24)and word(retried,120)==1 and word(retried,136)==0,retried.hex()
  assert word(fix.bound.owner.context,72)==fix.baseline
  rows.append(dict(case='real-munmap-EIO-delivers-report-once-keeps-map-and-guard-native-retry-retires',initial=head.hex(),retry=retried.hex()));save()

  for label,policy in [('report',DEFAULT),('typed-error',{'unexpected':1})]:
   limits=fix.make(policy);pending_function(v,fix.bound);assert word(v.engine.context,176)==1
   head,result=fix.run(checked,limits)
   assert word(head,8)==0 and word(head,96)==1 and word(head,120)==1 and word(head,80)==1 and word(head,128)==1,head.hex()
   assert word(v.engine.context,176)==1 and word(v.engine.context,184)==0,'budget callbacks must not drain a foreign finalizer'
   v.raw(56);assert word(v.engine.context,176)==word(v.engine.context,184)==0
   if label=='report':assert v.python_value(result)==original.qualify_bounded_resources(checked,limits=policy)
   else:
    assert name(v,result)=='HIAStaticBudgetRejected'
    namespace,args,typename=args_and_dict(v,result)
    assert v.python_value(args)==('E_HIA_BUDGET_POLICY: complete exact integer limits required: allocator interactions >=0, VM ticks 1..10000000, call frames 1..256, payload bytes 0..1073741824',)
    for cap in(namespace,args,typename):v.drop(cap)
   v.drop(result);v.drop(limits)
   rows.append(dict(case='real-code-retirement-queue-is-deferred-through-'+label,receipt=head.hex()));save()
  sweep(v,fix.bound);fix.close();fix=None
  assert set(os.listdir('/proc/self/fd'))==before
  report['passed']=True;save()
 except BaseException as exc:
  report.update(error=repr(exc),traceback=traceback.format_exc());save()
  if fix is not None:(a.output/'failed-state.bin').write_bytes(bytes(fix.out[:65536]))
  raise
 print('NATIVE_VALUE_BUDGET_FAULTS_PASS',len(rows),flush=True)
if __name__=='__main__':main()
