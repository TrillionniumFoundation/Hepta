"""One native call decodes, analyzes, hashes and renders the original budget result."""
from pathlib import Path
import argparse,copy,ctypes as C,hashlib,json,mmap,platform,random,signal,struct,time,traceback
from hepta.hia_program import verify_program
from hepta import hia_static_budget as original
from hepta.hia_heap_bound import HIAHeapBoundRejected
from tools.qualify_hia_program_llvm_budget_graph import Native,pin,module
from tools.qualify_hia_program_llvm_budget_heap import explicit,arithmetic
from tools.qualify_hia_program_llvm_budget_report import canonical,large_private
from tests.test_hia_program import b,c,f,i,m,ret
from tests.test_hia_static_budget import acyclic_choice,acyclic_calls,cyclic_control_flow,cyclic_calls
from tests.test_hia_heap_bound import local_buffers,joined_max,scalar_call,unknown_size
from tests.test_hia_heap_borrowed import local_borrow_length,nested_reborrow_cross_block,diamond_view_join
from tests.test_hia_heap_intervals import selected,computed,diamond,wrapped_zero,dynamic_unknown,checked_overflow_unknown
from tests.test_hia_bounded_profile import fallible_module
from tests.test_hia_returned_loan_budgets import fixed_loan_program,temporary_loan_program,looping_loan_program
class Pipeline:
 def __init__(self,build):
  self.native=Native(Path(build)/'program-llvm-budget.flat')
  self.work=mmap.mmap(-1,128<<20);self.wp=C.addressof(C.c_char.from_buffer(self.work))
  self.out=C.create_string_buffer((4<<20)+65536)
 def close(self):
  self.work.close();self.native.close()
 def run(self,checked,limits,capacity=None):
  core=checked.canonical_bytes;alloc=limits['max_allocator_interactions']
  rawalloc=alloc.to_bytes(max(1,(alloc.bit_length()+7)//8),'little')
  profile=0 if checked.structured_bytes is None else int(json.loads(checked.structured_bytes)['schema'].rsplit('v',1)[1])
  raw=struct.pack('<8Q',int.from_bytes(b'HIABGQ01','little'),0,len(core),profile,len(rawalloc),limits['max_vm_ticks'],limits['max_call_depth'],limits['max_live_heap_bytes'])+core+rawalloc
  src=C.create_string_buffer(raw);size=len(self.out)if capacity is None else capacity
  rc=int(self.native.fn(src,len(raw),self.out,size,self.wp,128<<20));header=bytes(self.out[:128])
  assert rc==0 and header[:8]==b'HIABPR01',(rc,header.hex())
  status=struct.unpack_from('<Q',header,8)[0];cl,code,err,stage,n,body,version=struct.unpack_from('<7Q',header,24)
  assert body<=size-65536,(body,size)
  result=bytes(self.out[65536:65536+body])
  return dict(status=status,class_id=cl,code_length=code,analysis_error=err,stage=stage,function_count=n,bytes=body,version=version,core_sha256=header[96:128].hex()),result
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 assert platform.python_version()=='3.14.4';signal.alarm(300);a.output.mkdir()
 start=time.monotonic();fix=Pipeline(a.build)
 report=dict(schema='hia.program-llvm.budget-pipeline.original-comparison.v1',passed=False,groups=[],product=fix.native.pin,production_native_chain_qualified=False,public_value_policy_qualified=False,whole_public_llvm_qualified=False)
 def save():(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 def test(name,doc,**changes):
  limits=dict(max_allocator_interactions=1000000,max_vm_ticks=10000000,max_call_depth=256,max_live_heap_bytes=1073741824);limits.update(changes)
  checked=verify_program(doc);expected=None;error=None
  try:expected=original.qualify_bounded_resources(checked,limits=limits)
  except (original.HIAStaticBudgetRejected,HIAHeapBoundRejected,ValueError)as e:error=e
  actual,raw=fix.run(checked,limits)
  if error is None:
   expectedraw=canonical(expected)
   assert actual['status']==0 and raw==expectedraw,(name,actual,raw[:1024],expectedraw[:1024])
   assert actual['core_sha256']==hashlib.sha256(checked.canonical_bytes).hexdigest()
   evidence=dict(report=pin(raw),report_sha256=expected['sha256'])
  else:
   classes={original.HIAStaticBudgetRejected:47,HIAHeapBoundRejected:75,ValueError:24}
   assert actual['status']==1 and actual['class_id']==classes[type(error)] and raw.decode()==str(error),(name,actual,raw.decode(errors='replace'),type(error).__name__,str(error))
   code=getattr(error,'code',None)
   assert actual['code_length']==(len(code.encode())if code else 0),(name,actual,code)
   evidence=dict(error_class=type(error).__name__,error=str(error))
  report['groups'].append(dict(case=name,passed=True,core=pin(checked.canonical_bytes),actual=actual,**evidence));save();print('NATIVE_PIPELINE_PASS',name,flush=True)
  return expected
 try:
  for name,factory in [('choice',acyclic_choice),('calls',acyclic_calls),('cfg-cycle',cyclic_control_flow),('call-cycle',cyclic_calls)]:
   doc=factory();doc['schema']='hepta.hia.program.v6';doc['exports']=[x['name']for x in doc['functions']]
   test('graph-'+name,doc)
   if name in('choice','calls'):
    for key,val in [('max_allocator_interactions',0),('max_vm_ticks',1),('max_call_depth',1)]:test('graph-'+name+'-'+key,doc,**{key:val})
  for depth in(1,2,3,8,16,32,64,100):
   for alloc in(False,True):
    test('chain-'+str(depth)+'-'+str(alloc),module(depth,2,alloc,True))
    if depth>=32:test('chain-big-'+str(depth)+'-'+str(alloc),module(depth,2,alloc,True),max_allocator_interactions=1<<2048)
  for schema in(1,2,3,4,5,6,7,8,9):
   d=module(3,2,False);d['schema']='hepta.hia.program.v'+str(schema);test('schema-'+str(schema),d)
  d=module(1);d.pop('exports');test('missing-explicit-exports',d)
  d=module(1);d['exports']=[];test('empty-explicit-exports',d)
  for seed in range(30):
   rng=random.Random(seed);test('ordered-random-'+str(seed),module(rng.randint(1,20),rng.randint(1,4),bool(seed&1),True))
  for factory in (local_buffers,joined_max,scalar_call,unknown_size,local_borrow_length,nested_reborrow_cross_block,diamond_view_join,selected,computed,diamond,wrapped_zero,dynamic_unknown,checked_overflow_unknown,fixed_loan_program,temporary_loan_program,fallible_module,looping_loan_program):
   doc=explicit(factory());expected=test('heap-'+factory.__name__,doc)
   if expected is not None:
    peak=max(x['max_live_heap_bytes']for x in expected['exports'])
    test('heap-'+factory.__name__+'-exact',doc,max_live_heap_bytes=peak)
    if peak:test('heap-'+factory.__name__+'-under',doc,max_live_heap_bytes=peak-1)
  for op in ('int.add.checked','int.sub.checked','int.mul.checked','int.add.wrap','int.sub.wrap','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor'):
   for typ,av,bv in [('usize',5,7),('i8',-5,7),('u8',250,7),('u64',(1<<64)-1,2)]:
    test(op+'-'+typ,arithmetic(op,typ,av,bv))
  for schema in(1,2,3,4,5,6,8,9):
   d=explicit(local_buffers());d['schema']='hepta.hia.program.v'+str(schema);test('heap-schema-'+str(schema),d)
  doc=fallible_module()
  for fn in doc['functions']:
   for block in fn['blocks']:
    for op in block['ops']:
     if op['op']=='const'and op['out'][0]['type']=='usize':op['attrs']['value']=0
  test('borrowed-empty-owners',explicit(doc),max_live_heap_bytes=0)
  for kind in('buffer','readbuf','mutbuf'):
   private=f('private_resource',[('resource',kind)],[],['alloc']if kind=='buffer'else[],[b('entry',[('resource',kind)],[i('owner.drop',['resource'])]if kind=='buffer'else[],ret())])
   test('private-boundary-'+kind,explicit(m(private)))
  test('wide-unused-private-payload',large_private(),max_live_heap_bytes=0)
  scalar=m(f('zero',[],[],[],[b('entry',[],[],ret())]));scalar['exports']=['zero']
  for name,value in [('zero',0),('u64',(1<<64)-1),('u65',1<<64),('2049bits',1<<2048),('4300digits',10**4299),('4300digits-max',10**4300-1),('4301digits',10**4300),('4302digits',10**4301),('100001bits',1<<100000)]:
   test('allocator-'+name,scalar,max_allocator_interactions=value)
  for n in(2,17,128):
   functions=[f('item_'+str(j),[],['u64'],[],[b('entry',[],[c('result','u64',j)],ret('result'))])for j in range(n)]
   d=m(*functions);d['schema']='hepta.hia.program.v9';d['exports']=[x['name']for x in functions][::-1];test('all-exports-'+str(n),d)
  for limits in [dict(max_vm_ticks=0),dict(max_vm_ticks=10000001),dict(max_call_depth=0),dict(max_call_depth=257),dict(max_live_heap_bytes=1073741825)]:
   test('integer-policy-'+next(iter(limits)),scalar,**limits)
  from tests.test_hia_program_composite import stored_loan_program
  test('actual-structured-profile-rejected',stored_loan_program())
  checked=verify_program(explicit(local_buffers()));limits=dict(max_allocator_interactions=1000000,max_vm_ticks=10000000,max_call_depth=256,max_live_heap_bytes=1073741824)
  row,raw=fix.run(checked,limits);exact=65536+len(raw);row2,raw2=fix.run(checked,limits,exact);assert row2['status']==0 and raw2==raw
  row3,raw3=fix.run(checked,limits,exact-1);assert row3['status']==2 and raw3==b''
  report['groups'].append(dict(case='full-chain-exact-output-capacity',passed=True))
  report.update(passed=True,production_native_chain_qualified=True,wall_seconds=time.monotonic()-start);save()
 except BaseException as e:
  report.update(error=repr(e),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-start);save();raise
 finally:fix.close()
 print('NATIVE_BUDGET_PIPELINE_ORIGINAL_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
