"""Byte-exact canonical resource reports against the original CPython algorithms."""
from pathlib import Path
import argparse,copy,ctypes as C,hashlib,json,platform,signal,struct,time,traceback
from hepta.hia_program import verify_program
from hepta import hia_static_budget as static
from tools.qualify_hia_program_llvm_budget_heap import Heap,explicit
from tools.qualify_hia_program_llvm_budget_graph import Fixture,Native,pin
from tests.test_hia_program import b,c,f,i,m,ret
from tests.test_hia_heap_bound import local_buffers,joined_max,scalar_call
from tests.test_hia_heap_borrowed import local_borrow_length,nested_reborrow_cross_block,diamond_view_join
from tests.test_hia_heap_intervals import selected,computed,diamond,wrapped_zero
from tests.test_hia_bounded_profile import fallible_module
from tests.test_hia_returned_loan_budgets import fixed_loan_program,temporary_loan_program
CTRL=24<<20
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
class Reports(Heap):
 def __init__(self,heap,report):
  super().__init__(heap);self.report=Native(Path(report)/'program_llvm_budget_report.flat');self.big=C.create_string_buffer(32<<20)
 def close(self):
  self.report.close();super().close()
 def store(self,at,v):C.c_uint64.from_address(self.wp+at).value=v
 def hash(self,at,data):C.memmove(self.wp+at,hashlib.sha256(data).digest(),32)
 def emit(self,raw,mode,index=0,capacity=None):
  self.store(CTRL+200,mode);self.store(CTRL+208,index);s=C.create_string_buffer(raw)
  n=len(self.big)if capacity is None else capacity
  rc=int(self.report.fn(s,len(raw),self.big,n,self.wp,128<<20))
  return rc,bytes(self.big[:rc])if rc<=n else b''
 def run_report(self,checked,limits,expected):
  events,raw=Fixture.run(self,checked,limits)
  assert events['status']==0,events
  self.hash(CTRL+2048,checked.canonical_bytes)
  rc,content=self.emit(raw,1)
  if isinstance(expected,Exception):
   assert isinstance(expected,ValueError)and'4300 digits'in str(expected)
   assert rc==4294967292,(rc,expected)
   return dict(serialization_error=type(expected).__name__,message=str(expected))
  assert rc<4294967290,(rc,self.word(CTRL+224))
  event_copy=dict(expected['static_events']);del event_copy['sha256']
  assert content==canonical(event_copy),(content[:2000],canonical(event_copy)[:2000])
  self.hash(CTRL+2080,content)
  s=C.create_string_buffer(raw)
  rc=int(self.heap.fn(s,len(raw),self.out,len(self.out),self.wp,128<<20))
  assert rc==0 and self.out.raw[:8]==b'HIABHR01'and struct.unpack_from('<Q',self.out.raw,8)[0]==0,self.out.raw[:128].hex()
  for j,row in enumerate(expected['borrowed_entry_payload']):
   rc,entry=self.emit(raw,2,j);unsigned=dict(row);del unsigned['sha256']
   assert entry==canonical(unsigned),(j,rc,entry[:2000],canonical(unsigned)[:2000])
   self.hash(CTRL+32768+j*32,entry)
  rc,unsigned=self.emit(raw,3);expect=dict(expected);del expect['sha256']
  assert unsigned==canonical(expect),(rc,unsigned[:4000],canonical(expect)[:4000])
  self.hash(CTRL+2112,unsigned)
  rc,content=self.emit(raw,4);assert content==canonical(expected),(rc,content[:4000],canonical(expected)[:4000])
  assert json.loads(content)==expected
  exact=len(content);rc,exactcontent=self.emit(raw,4,capacity=exact);assert rc==exact and exactcontent==content
  rc,none=self.emit(raw,4,capacity=exact-1);assert rc==4294967294,rc
  return dict(bytes=len(content),sha256=hashlib.sha256(content).hexdigest(),report_sha256=expected['sha256'],static_sha256=expected['static_events']['sha256'],entry_sha256=[x['sha256']for x in expected['borrowed_entry_payload']])
def large_private():
 ops=[]
 for j in range(3):
  ops+=[c('n'+str(j),'usize',(1<<63)-1),i('buffer.try_new',['n'+str(j)],[('b'+str(j),'buffer'),('ok'+str(j),'bool')])]
 for j in range(3):ops+=[i('owner.drop',['b'+str(j)])]
 doc=m(f('private_large',[],[],['alloc'],[b('entry',[],ops,ret())]),f('public_zero',[],['u64'],[],[b('entry',[],[c('one','u64',1)],ret('one'))]))
 doc['schema']='hepta.hia.program.v8';doc['exports']=['public_zero'];return doc
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--heap',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 assert platform.python_version()=='3.14.4';signal.alarm(300);a.output.mkdir();start=time.monotonic();fix=Reports(a.heap,a.report)
 report=dict(schema='hia.program-llvm.budget-report.original-comparison.v1',passed=False,groups=[],report_product=fix.report.pin,heap=fix.heap.pin,graph=fix.graph.pin,decoder=fix.decoder.pin,production_native_chain_qualified=False,whole_public_llvm_qualified=False)
 def save():(a.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 def test(name,doc,allocator=1000000,heap=1073741824):
  checked=verify_program(explicit(doc));limits=dict(max_allocator_interactions=allocator,max_vm_ticks=10000000,max_call_depth=256,max_live_heap_bytes=heap)
  try:expected=static.qualify_bounded_resources(checked,limits=limits)
  except ValueError as e:
   if type(e)is not ValueError:raise
   expected=e
  actual=fix.run_report(checked,limits,expected)
  report['groups'].append(dict(case=name,passed=True,core=pin(checked.canonical_bytes),actual=actual));save();print('REPORT_CASE_PASS',name,flush=True)
 try:
  for factory in(local_buffers,joined_max,scalar_call,local_borrow_length,nested_reborrow_cross_block,diamond_view_join,selected,computed,diamond,wrapped_zero,fallible_module,fixed_loan_program,temporary_loan_program):
   test(factory.__name__,factory())
  for schema in(1,2,3,4,5,6,8,9):
   doc=explicit(local_buffers());doc['schema']='hepta.hia.program.v'+str(schema);test('report-schema-'+str(schema),doc)
  test('wide-unused-private-payload',large_private(),heap=0)
  scalar=m(f('zero',[],[],[],[b('entry',[],[],ret())]));scalar['exports']=['zero']
  for name,value in [('zero',0),('u64',(1<<64)-1),('u65',1<<64),('2049bits',1<<2048),('4300digits',10**4299),('4300digits-max',10**4300-1),('4301digits',10**4300),('4302digits',10**4301),('100001bits',1<<100000)]:
   test('allocator-'+name,scalar,allocator=value)
  for n in(2,17,128):
   functions=[f('item_'+str(i),[],['u64'],[],[b('entry',[],[c('result','u64',i)],ret('result'))])for i in range(n)]
   doc=m(*functions);doc['schema']='hepta.hia.program.v9';doc['exports']=[x['name']for x in functions][::-1];test('all-exports-'+str(n),doc)
  report.update(passed=True,wall_seconds=time.monotonic()-start);save()
 except BaseException as e:
  report.update(error=repr(e),traceback=traceback.format_exc(),wall_seconds=time.monotonic()-start);save();raise
 finally:fix.close()
 print('BUDGET_REPORT_ORIGINAL_PASS',len(report['groups']),flush=True)
if __name__=='__main__':main()
