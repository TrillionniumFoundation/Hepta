"""Fixed owned-wrapper source VM and real-emitter adapter validation.

This runs no native code and grants no native installation qualification.
Large cases remain mandatory in the separate exact-commit native plan.
"""
from __future__ import annotations
import argparse, contextlib, json, os, struct, sys, time, traceback
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
if __package__ in (None,''):
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hepta import hia_owned_scalar_wrappers as owned
from hepta import hia_owned_scalar_wrapper_selection as selected
from hepta import hia_program_native as native
from hepta import hia_machine_x64 as x64
from hepta.hia_program import verify_program, execute_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_agent_assembly import assemble_program
from tools import hia_owned_scalar_wrapper_cases as cases

ROOT=Path(__file__).resolve().parents[1]
HIA=ROOT/'examples/hia_bootstrap/owned_scalar_wrappers.hepta'
SOURCE_SHA256='122cf25ac7b5ef307904ce4d99772100eeec7aba050be95ebbe0170cd6d0f24b'
LIMITS={'steps':3_000_000,'heap_bytes':256<<20,'depth':256}
INPUTS=('hepta/hia_owned_scalar_wrappers.py','hepta/hia_owned_scalar_wrapper_selection.py',
 'hepta/hia_program_native.py','hepta/hia_machine_x64.py','hepta/hia_program.py',
 'hepta/hia_program_runtime.py','hepta/hia_agent_assembly.py',
 'tools/generate_hia_owned_scalar_wrappers.py','tools/hia_owned_scalar_wrapper_cases.py',
 'tools/check_hia_owned_scalar_wrapper_vm.py',
 'examples/hia_bootstrap/owned_scalar_wrappers.hepta',
 'experiments/hia_owned_scalar_wrappers/fixed-wrapper-cases.v1.json.gz')

def pins():
 rows={}
 for name in INPUTS:
  path=ROOT/name;raw=path.read_bytes();st=path.stat()
  rows[name]={'bytes':len(raw),'sha256':sha256(raw).hexdigest(),
    'physical':[st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_nlink,
                st.st_size,st.st_mtime_ns,st.st_ctime_ns]}
 return rows

def forbid(*args,**kwargs):
 raise AssertionError('host parser/wrapper/encoder fallback was invoked')

@contextlib.contextmanager
def forbidden_host(*,parsers):
 with contextlib.ExitStack() as stack:
  for owner,name in ((native._Emitter,'wrapper'),(native,'_normalize'),(native,'_prologue')):
   stack.enter_context(patch.object(owner,name,forbid))
  for name in ('emit','mov_rr','load','store','lea','call','push','alu_imm','shift_imm','leave','ret'):
   stack.enter_context(patch.object(x64.Code,name,forbid))
  if parsers:
   for owner,name in ((json,'loads'),(json.JSONDecoder,'decode'),(json.JSONDecoder,'raw_decode')):
    stack.enter_context(patch.object(owner,name,forbid))
  yield

def observables(batch):
 symbols,relocations,exports,failure,calls=[],[],[],None,[]
 base=batch.binding.base_offset
 for row in batch.rows:
  if row.relocation_offset is not None:
   relocations.append({'offset':row.relocation_offset,'symbol':row.internal_symbol,'type':4,'addend':-4})
  if row.state==owned.ADMITTED:
   symbols.append({'name':row.export_name,'offset':base+row.begin,'size':row.end-row.begin,'global':True})
   exports.append(row.export_name)
  elif row.state==owned.REFUSED:
   error=row.exception()
   failure={'type':type(error).__module__+'.'+type(error).__qualname__,'args':list(error.args)}
  calls.append({'name':row.export_name,'begin':base+row.begin,'end':base+row.end,'exception':failure})
 return {'text_hex':batch.text.hex(),'symbols':symbols,'relocations':relocations,
         'exports':exports,'exception':failure,'wrapper_calls':calls}

class Observer:
 def __init__(self,output,program,source):
  self.output,self.program,self.source=output,program,source
  self.attempted=0;self.entered=0;self.returned=0;self.rows=[]
  self.journal=(output/'vm-observations.jsonl').open('x')
 def invoke(self,raw,*,label,base_offset=0,state_delta=0,arena_delta=0,
            state_size=None,arena_size=None,expect_abi=False):
  ident=self.attempted;self.attempted+=1
  folder=self.output/('call-'+str(ident).zfill(4));folder.mkdir()
  (folder/'input.json').write_bytes(raw)
  binding=owned.Binding.create(raw,self.source,
      sha256(('wrapper-source-vm-v1:'+str(ident)).encode()).digest()[:16],
      base_offset=base_offset)
  ns=binding.state_bytes+state_delta if state_size is None else state_size
  na=binding.arena_bytes+arena_delta if arena_size is None else arena_size
  state=bytearray(ns);arena=bytearray(na)
  if ns>=owned.RESULT_BYTES:
   struct.pack_into('<QQ',state,ns-owned.RESULT_BYTES+32,base_offset,
                    owned.MAX_CODE_BYTES-base_offset)
   state[ns-152:ns-136]=binding.challenge
  owners=[_Owner(-1,bytearray(raw)),_Owner(-2,state),_Owner(-3,arena)]
  views=[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)]
  machine=_Machine(self.program,3_000_000,256<<20,None,256)
  row={'index':ident,'label':label,'input_bytes':len(raw),'input_sha256':sha256(raw).hexdigest(),
       'base_offset':base_offset,'state_bytes':ns,'arena_bytes':na,'limits':LIMITS,
       'returned_observed':False}
  began=time.monotonic()
  try:
   with forbidden_host(parsers=True):
    self.entered+=1;row['vm_entry_reached']=True
    returned=machine.invoke(machine.functions['f0'],views)[0]
   self.returned+=1;row.update(returned=returned,returned_observed=True,steps=machine.steps)
   assert bytes(owners[0].data)==raw
   row['input_unchanged']=True
   if expect_abi:
    assert returned==owned.ABI
    try:owned.decode_batch(bytes(state),returned,binding)
    except ValueError:pass
    else:raise AssertionError('short owned buffers produced a consumable frame')
    result=None
   else:
    with forbidden_host(parsers=True):
     result=owned.decode_batch(bytes(state),returned,binding)
    binding.check_bytes(raw,self.source)
    row['observables']=observables(result)
   row['resources']=machine.resources()
   assert row['resources']['live_owners']==0 and row['resources']['live_local_loans']==0
   row['status']='PASS'
   return result
  except BaseException as exc:
   row['status']='HOLD';row['error']={'type':type(exc).__name__,'message':str(exc),
                                    'traceback':traceback.format_exc()}
   raise
  finally:
   row['elapsed_seconds']=time.monotonic()-began
   row['state_sha256']=sha256(state).hexdigest()
   row['arena_sha256']=sha256(arena).hexdigest()
   (folder/'state.raw').write_bytes(state)
   (folder/'result.json').write_bytes(cases.wire(row)+b'\n')
   self.rows.append(row);self.journal.write(json.dumps(row,sort_keys=True)+'\n');self.journal.flush()
   for view in views:view.active=False
   for owner in owners:owner.active=False

def whole_emitters(observer,output):
 rows=[]
 fake=object.__new__(owned.OwnedScalarWrapperSelection)
 fake._identity=(('schema','source-vm-adapter-control'),('source_sha256',SOURCE_SHA256))
 original_invoke=selected._BoundBatch.invoke
 def guarded_invoke(self,emitter,fn):
  with forbidden_host(parsers=False):
   return original_invoke(self,emitter,fn)
 for label,document in cases.whole_programs():
  if label=='too-many-entrypoints':continue
  checked=verify_program(document)
  expected=native.emit_program_machine(checked)
  calls=[]
  def vm_batch(self,wire,*,base_offset):
   result=observer.invoke(wire,label='whole/'+label+'/'+str(len(calls)),base_offset=base_offset)
   calls.append(result)
   return result
  before=observer.entered
  with (patch.object(owned.OwnedScalarWrapperSelection,'check'),
        patch.object(owned.OwnedScalarWrapperSelection,'batch',vm_batch),
        patch.object(selected._BoundBatch,'invoke',guarded_invoke),
        patch.object(native._Emitter,'wrapper',forbid),
        selected.owned_scalar_wrapper_scope(fake)):
   actual=native.emit_program_machine(checked)
   for field in ('object_bytes','text_bytes','sha256','core_sha256','exports','profile',
                 'target','input_sha256','function_frames','machine_plan_sha256','foreign_buffer_exports'):
    assert getattr(actual,field)==getattr(expected,field),(label,field)
   assert actual.implementation_sha256!=expected.implementation_sha256
   destination=output/(label+'.o')
   published=native.compile_program_machine(actual,program=checked,output=destination,
                                           kind='object')
   assert destination.read_bytes()==expected.object_bytes
   assert observer.entered-before==2 and len(calls)==2
  assert selected._ACTIVE.get() is None
  row={'label':label,'core_sha256':checked.sha256,
       'object_bytes':len(expected.object_bytes),'object_sha256':expected.sha256,
       'text_sha256':sha256(expected.text_bytes).hexdigest(),
       'whole_emitter_equal':True,'original_reemission_publication_equal':True,
       'private_vm_entries':observer.entered-before,
       'native_entries':0,'binding_mode':'mocked Selection facade, actual HIA private VM'}
  rows.append(row);print(json.dumps(row,sort_keys=True),flush=True)
 return rows

def public_lifetime(source,raw):
 from tools.hia_selfhost_bulk import Body
 binding=owned.Binding.create(raw,source,b'public-lifetime0')
 state=owned.prepare_state(binding)
 body=Body(0);owners=[];views=[]
 for size,initial in ((len(raw),raw),(len(state),state),(binding.arena_bytes,b'')):
  owner=body.value('buffer','buffer.new',[body.const('usize',size)])
  view=body.value('mutbuf','borrow.mut',[owner])
  for index,value in enumerate(initial):
   if value:body.effect('buffer.store',[view,body.const('usize',index),body.const('u8',value)])
  owners.append(owner);views.append(view)
 body.effect('loan.end',[views[0]])
 views[0]=body.value('readbuf','borrow.read',[owners[0]])
 returned=body.value('u32','call',views,{'function':'f0'})
 for view in views:body.effect('loan.end',[view])
 for owner in owners:body.effect('owner.drop',[owner])
 text=('hia-asm.v1 hepta.hia.program.v8 owned_wrapper_lifetime\n'
       'fn observe() -> (u32) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n'
       +body.text()+'  ret('+returned+')\nend\n'+source.decode().split('\n',1)[1])
 program=assemble_program(text)
 observed=execute_program(program,'observe',[],max_steps=3_000_000,
                          max_heap_bytes=256<<20,max_call_depth=256)
 assert observed['status']=='returned' and observed['result']==0
 assert observed['resources']['live_owners']==0 and observed['resources']['live_local_loans']==0
 return {'kind':'PUBLIC_VM_OWNED_LIFETIME','public_vm_entries':1,
         'source_sha256':sha256(text.encode()).hexdigest(),'result':observed}

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args()
 output=args.output
 if not output.is_absolute() or output.exists() or output.is_symlink():
  raise SystemExit('a fresh absolute source-VM output is required')
 if ROOT==output.resolve() or ROOT in output.resolve().parents:
  raise SystemExit('source-VM output must be outside the checkout')
 os.umask(0o077);output.mkdir(mode=0o700)
 if any(key.startswith('HEPTA_HIA_') for key in os.environ):
  raise SystemExit('this fixed source-VM control needs an unselected host environment')
 before=pins();source=HIA.read_bytes()
 report={'schema':'hepta.hia.owned-wrapper-source-vm-check.v1','status':'HOLD',
         'native_entries':0,'planned_private_vm_entries':125,'planned_public_vm_entries':1,
         'source_before':before,'limits':LIMITS}
 observer=None;started=time.monotonic();code=1
 try:
  assert sha256(source).hexdigest()==SOURCE_SHA256
  fixture=cases.load_frozen()
  assert len(fixture['cases'])==122 and sum(row['vm'] for row in fixture['cases'])==109
  report['large_native_required']=[row['label'] for row in fixture['cases'] if not row['vm']]
  plan={'fixed_fixture_sha256':cases.FIXTURE_SHA256,'raw_cases':122,'private_raw_vm_cases':109,
        'whole_emitters':6,'selected_real_emissions_and_reemissions':12,
        'short_buffer_entries':4,'public_lifetimes':1,
        'large_native_required':report['large_native_required']}
  (output/'predeclared-plan.json').write_bytes(cases.wire(plan)+b'\n')
  program=assemble_program(source)
  observer=Observer(output,program,source)
  for row in fixture['cases']:
   if not row['vm']:continue
   raw=bytes.fromhex(row['input_hex'])
   batch=observer.invoke(raw,label=row['label'],base_offset=row['base_offset'])
   assert observables(batch)==row['reference'],row['label']
   if observer.entered%10==0:
    print(json.dumps({'private_vm_completed':observer.returned,'native_entries':0}),flush=True)
  assert observer.entered==109
  base=bytes.fromhex(fixture['cases'][0]['input_hex'])
  for label,kw in (('short-state-one',{'state_delta':-1}),
                   ('short-arena-one',{'arena_delta':-1}),
                   ('short-state-255',{'state_size':255}),
                   ('short-arena-127',{'arena_size':127})):
   observer.invoke(base,label=label,expect_abi=True,**kw)
  report['whole_emitters']=whole_emitters(observer,output)
  report['public_lifetime']=public_lifetime(source,base)
  report['public_vm_entries']=1
  assert observer.entered==125 and observer.returned==125
  after=pins();report['source_after']=after;assert before==after
  report['status']='PASS';code=0
 except BaseException as exc:
  report['error']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
  print(traceback.format_exc(),file=sys.stderr,flush=True)
 finally:
  report['elapsed_seconds']=time.monotonic()-started
  report['source_after']=pins()
  if observer is not None:
   observer.journal.close()
   report.update(prepared_calls=observer.attempted,private_vm_entries=observer.entered,
                 private_vm_returns=observer.returned,
                 observations=observer.rows)
  if report['source_after']!=before:
   report['status']='HOLD';report['source_changed']=True;code=1
  (output/'result.json').write_bytes(cases.wire(report)+b'\n')
  print(json.dumps({key:value for key,value in report.items()
                    if key not in ('source_before','source_after','observations')},sort_keys=True),flush=True)
 return code

if __name__=='__main__':
 raise SystemExit(main())
