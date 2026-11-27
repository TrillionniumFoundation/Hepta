"""Actual builtin repr settlement through the public Runtime and BG chain."""
from pathlib import Path
import os,sys,ctypes as C,struct,json,hashlib,signal,argparse,shutil,fcntl
parser=argparse.ArgumentParser()
parser.add_argument('--root',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--evidence-root',type=Path,required=True)
parser.add_argument('--reference-root',type=Path,required=True)
parser.add_argument('--runtime-checkpoint',type=Path,required=True)
parser.add_argument('--runtime-tools-root',type=Path,required=True)
parser.add_argument('--case',choices=('builtin-multi','builtin-list-cycle','builtin-dict-cycle','builtin-tuple-cycle','builtin-deep','builtin-truncate',),required=True)
args=parser.parse_args()
B=Path(__file__).resolve().parents[1];R=args.reference_root;E=args.evidence_root
FROZEN=args.runtime_checkpoint;W=args.runtime_tools_root
assert hashlib.sha256((FROZEN/'manifest.json').read_bytes()).hexdigest()=='5c1ab0ed1380146524d1e2d2a327d24a3fec2e740acabdb9b767c8c56846110a'
D=args.output;D.mkdir(exist_ok=False);signal.alarm(400)
install=D/'install'
shutil.copytree(args.root.parent,install,symlinks=True,copy_function=shutil.copy2)
path=install/args.root.name
path.unlink();shutil.copy2(args.root,path)
assert hashlib.sha256(path.read_bytes()).digest()==hashlib.sha256(args.root.read_bytes()).digest()
def actual_fd_rows():
 rows={}
 for p in Path('/proc/self/fd').iterdir():
  try:rows[p.name]=os.readlink(p)
  except FileNotFoundError:pass
 return rows
os.environ['Z3_LIBRARY_PATH']=str(E/'z3-qa-runtime')
os.chdir(B);sys.path[:0]=[str(B),str(R),str(E/'z3-qa-runtime/python')]
import tools;tools.__path__=[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')]
import importlib.abc,importlib.machinery
class FrozenTools(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.startswith('tools.'):
            return importlib.machinery.PathFinder.find_spec(fullname,[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')])
sys.meta_path.insert(0,FrozenTools())
from tools import qualify_hia_generation_lease_owner as q
from tools import qualify_hia_generation_runtime_global as globalqa
from tools import qualify_hia_native_runtime_resources as resources
tools.__path__=[str(FROZEN/'source/tools'),str(B/'tools'),str(W/'tools'),str(R/'tools')]

from tools import qualify_hia_generation_runtime_public_factory as factory
initial_fd_rows=actual_fd_rows()
f=factory.installed.InstalledFixture(path,D)
n=f.owner;g=globalqa.Global(n)
print('ACTUAL_PUBLIC_FRONTEND_INITIALIZED',{'state':q.get(n.context,80),'active':q.get(n.context,72)},flush=True)
fn=n.lib.hia_generation_background_bind;fn.argtypes=[C.c_void_p,C.c_uint64]*3;fn.restype=C.c_uint32
rows=[]
def call(op):
 raw=struct.pack('<16Q',int.from_bytes(b'HIAGBNQ1','little'),op,*([0]*14))
 s=C.create_string_buffer(raw);out=C.create_string_buffer(b'\xa5'*(3<<20),3<<20)
 rc=int(fn(s,len(raw),out,len(out),n.context,2048))
 head=[q.get(out,off)for off in range(0,128,8)]
 r=dict(op=op,rc=rc,magic=out.raw[:8].decode('ascii','replace'),head=head,root_active=q.get(n.context,72),sidecar_active=q.get(n.context,1208),mask=q.get(n.context,680),
 metadata=[q.get(out,off)for off in range(2097152,2097720,8)])
 gp=q.get(n.context,1088)
 if gp:
  ar=C.string_at(gp+7340544,512);r['anchor']=[q.get(ar,off)for off in range(0,512,8)]
  if q.get(ar,32):r['loader_prefix']=[q.get(C.string_at(q.get(ar,32)+4096,512),off)for off in range(0,512,8)]
 r['child_head']=[q.get(out,off)for off in range(2113536,2113792,8)]
 r['wire_head']=[q.get(out,off)for off in range(2101248,2101504,8)]
 rows.append(r);(D/'calls.json').write_text(json.dumps(rows,indent=2)+'\n');print('BG_BINDER_CALL',json.dumps(r),flush=True)
 assert s.raw==raw+b'\0'and rc==0 and out.raw[:8]==b'HIAGBNR1',(rc,out.raw[:128].hex())
 return out.raw

a=call(0);assert q.get(a,8)==0 and q.get(a,16)==2 and q.get(a,80)==254
runtime_fixture_guard_base=(f.active,f.side)
assert (q.get(n.context,72),q.get(n.context,1208))==(f.active+1,f.side+1)
# Runtime ledger count excludes the independently owned native BG binder.
f.active+=1;f.side+=1
proof_anchor=C.string_at(q.get(n.context,1088)+7340544,512)
proof_fd=q.get(proof_anchor,424);st=os.fstat(proof_fd)
proof_pin=dict(bytes=st.st_size,sha256=hashlib.sha256(os.pread(proof_fd,st.st_size,0)).hexdigest())
assert proof_pin==dict(bytes=16159172,sha256='744900be77472942723f0f9b3d640825cb48a75ae5bcb4a166092a0ddf0dc4f6')
assert st.st_nlink==0 and st.st_mode&0o777==0o500 and fcntl.fcntl(proof_fd,1034)==15
scalar_fd=q.get(n.context,96)
assert proof_fd!=scalar_fd and hashlib.sha256(os.pread(scalar_fd,os.fstat(scalar_fd).st_size,0)).hexdigest()=='3fc158954dbecbde001d51065347a4e10e728f3c503816525da853babf2ffb3a'
installed_proof=install/'components/hia-rank-public-proof.bin'
installed_proof.rename(installed_proof.with_name('hia-rank-public-proof-held.bin'))
installed_proof.write_bytes(b'changed installation pathname after native sealed admission\n')
installed_proof.chmod(0o500)
assert hashlib.sha256(os.pread(proof_fd,st.st_size,0)).hexdigest()==proof_pin['sha256']
from types import SimpleNamespace
from tools import qualify_hia_result_value_invocations as inv
from tools import qualify_hia_generation_future_managed_binding as binding
from tools.qualify_hia_background_public_constructor import make
from hepta.hia_program import verify_program
from hepta.hia_background_optimizer import BackgroundOptimizer
from hepta.hia_multiversion import ScalarMultiversionRuntime
bound=SimpleNamespace(owner=n,value=q.get(n.context,40))
engine=inv.Engine(bound);v=inv.Values(engine)
assert C.addressof(engine.context)==C.addressof(n.context)+512
cap_rows=[]
def checkpoint(name):
 rr=v.raw(47);row=dict(name=name,count=q.get(rr,48),queue=q.get(engine.context,176),continuations=q.get(engine.context,184),held=len(v.held))
 cap_rows.append(row);(D/'cap-census.json').write_text(json.dumps(cap_rows,indent=2)+'\n');print('REAL_CAP_CENSUS',row,flush=True)
 return row['count']
initial_caps=checkpoint('bound-no-Runtime-inputs')
gp=q.get(n.context,1088);anchor=(C.c_char*512).from_address(gp+7340544)
bgctx=(C.c_char*512).from_address(q.get(anchor,32))
assert q.get(bgctx,32)==q.get(n.context,40)and q.get(bgctx,40)==C.addressof(engine.context)
public_rows=[]
def public(op,caps=(),want=0):
 raw=bytearray(192);raw[:8]=b'HIABGPQ1';struct.pack_into('<Q',raw,8,op)
 for i,cap_ in enumerate(caps):struct.pack_into('<3Q',raw,24+24*i,*cap_)
 s=C.create_string_buffer(bytes(raw),192);out=C.create_string_buffer(b'\xa5'*((3<<20)+32),(3<<20)+32)
 rc=int(fn(s,192,out,3<<20,n.context,2048));r=out.raw[:2<<20]
 row=dict(op=op,rc=rc,status=q.get(r,8),kind=q.get(r,16),cap=struct.unpack_from('<3Q',r,24),
  delivered=q.get(r,48),known=q.get(r,56),map=q.get(r,64),queue=q.get(r,72),unknown=q.get(r,80),
  cleanup=q.get(r,88),detail=q.get(r,96),raw_owned=q.get(r,104),error_format=q.get(r,112),error_n=q.get(r,120))
 public_rows.append(row);(D/'public-calls.json').write_text(json.dumps(public_rows,indent=2)+'\n')
 print('ACTUAL_CANONICAL_BG_CALL',row,flush=True)
 if rc!=0 or q.get(r,8)!=want or q.get(r,80)!=0:
  (D/('failure-op'+str(op)+'.json')).write_text(json.dumps(dict(row=row,
    outer=[q.get(r,i)for i in range(0,640,8)],raw=[q.get(r,65536+i)for i in range(0,256,8)],
    method=[q.get(r,98304+i)for i in range(0,256,8)],
    child=[q.get(r,163840+i)for i in range(0,512,8)],
    owner=[q.get(n.context,i)for i in range(512,768,8)],
    global_=[q.get(bgctx,i)for i in range(0,512,8)]),indent=2)+'\n')
 assert rc==0 and r[:8]==b'HIABGPR1'and s.raw==bytes(raw)and out.raw[3<<20:]==b'\xa5'*32
 assert q.get(r,8)==want and q.get(r,56)==1 and q.get(r,80)==0,row
 return r
def snapshot(bg):
 r=public(1,[bg]);assert q.get(r,48)==1 and q.get(r,16)==1
 c=v.keep(r);out=v.python_value(c);v.drop(c);return out
carrier=f.c;parent=f.parent;baseline=q.old.scalar_program(None)
factory_inputs=[make(v,baseline),v.scalar(str(parent))]
factory_rc,factory_row,factory_raw=factory.construct(f,factory_inputs)
(D/'public-runtime-constructor.json').write_text(json.dumps(dict(rc=factory_rc,**factory_row),indent=2)+'\n')
assert factory_rc==0 and factory_raw[:8]==b'HIARTCR1'
assert factory_row['status']==0 and factory_row['disposition']==1 and factory_row['state']==3
assert factory_row['known']==factory_row['delivered']==factory_row['retired']==1 and factory_row['pending']==0
runtime=v.keep(factory_raw)
runtime_class=v.keep(v.raw(36,a=runtime));runtime_expected=v.keep(v.raw(32,arg0=20))
assert v.same(runtime_class,runtime_expected)
v.drop(runtime_class);v.drop(runtime_expected)
captured=factory.private_value(n,49,runtime,1)
assert q.get(captured,8)==0 and q.get(captured,16)==1
raw_runtime=struct.unpack_from('<3Q',captured,24)
# This carrier observation is borrowed; only the public Runtime Value owns it.
f.guard(1)
checkpoint('public-Runtime-Value-created')
initial_runtime_snapshot=json.loads(q.old.release_detached(carrier.q(4,raw_runtime,q.old.public_request(10),child=0)))
(D/'runtime-before.json').write_text(json.dumps(initial_runtime_snapshot,indent=2)+'\n')
bridge={'binary':str(path.parent/'hia-ndu-evaluator'),'build_receipt':str(path.parent/'hia-ndu-evaluator-build.json')}
inputs=[runtime,make(v,baseline),make(v,'calculate'),make(v,bridge),(0,0,0),(0,0,0),(0,0,0)]
oracle_parent=D/'original-runtime';oracle_parent.mkdir()
oldruntime=ScalarMultiversionRuntime(baseline,oracle_parent)
original=BackgroundOptimizer(oldruntime,baseline,function='calculate',bridge=bridge)
before=q.get(v.raw(47),48);checkpoint('before-BG-construction');fd_before=set(os.listdir('/proc/self/fd'))
def fdrows():
 out={}
 for p in Path('/proc/self/fd').iterdir():
  try:out[p.name]=os.readlink(p)
  except FileNotFoundError:pass
 return out
fd_before_rows=fdrows()
(D/'fd-before.json').write_text(json.dumps(fd_before_rows,indent=2)+'\n')

r=public(0,inputs);assert q.get(r,48)==1 and q.get(r,16)==1 and q.get(r,104)==0
bg=v.keep(r);weak=struct.unpack_from('<3Q',v.raw(80,a=bg),24)
actual_class=v.keep(v.raw(36,a=bg));expected_class=v.keep(v.raw(57,arg0=35))
assert v.same(actual_class,expected_class)
v.drop(actual_class);v.drop(expected_class)
assert q.get(bgctx,192)==1 and q.get(bgctx,184)==0
print('ACTUAL_CANONICAL_BG_KIND6_AND_WORKER_READY',flush=True)
checkpoint('BG-ready-before-job')
observed=snapshot(bg);expected=original.snapshot()
assert observed==expected,(observed,expected)
assert observed['worker_alive']is True and observed['closed']is False
cases=[dict(case='native-global-loader-NI2-kind6-actual-pthread-and-original-snapshot',passed=True,snapshot=observed)]


from hepta.hia_background_optimizer import TARGET
from tools import qualify_hia_future_managed_edges as managed
import time

canonical=verify_program(baseline)
owned=binding.Fixture.__new__(binding.Fixture);owned.v=v;owned.engine=engine
sidecarptr=q.get(n.context,1152);owned.provider_ctx=(C.c_char*512).from_address(sidecarptr+1536)
owned.provider=SimpleNamespace(entry=inv.ENTRY(q.get(engine.context,224)))
pp=managed.PrivatePublic.__new__(managed.PrivatePublic);pp.value=v;pp.calls=0;pp.factories=[];pp.futures=[]
pp.ctx=(C.c_char*256).from_address(sidecarptr+1280);pp.image=SimpleNamespace(entry=n.lib.hia_background_optimizer_future_public)
pp.image.entry.argtypes=[C.c_void_p,C.c_uint64]*3;pp.image.entry.restype=C.c_uint32
owned.public=pp
limit=v.scalar(30.0)
rawbg=struct.unpack_from('<3Q',v.raw(49,a=bg),24)
regq=bytearray(128);regq[:8]=b'HIABGRG1';struct.pack_into('<Q',regq,8,6);struct.pack_into('<3Q',regq,24,*rawbg)
regsrc=C.create_string_buffer(bytes(regq),128);regout=C.create_string_buffer(8192)
rc=inv.ENTRY(q.get(bgctx,144))(regsrc,128,regout,8192,q.get(bgctx,152),256)
assert rc==0 and regout.raw[:8]==b'HIABGRR1'and q.get(regout,8)==0 and q.get(regout,40)==32 and q.get(regout,80)==1
record=C.string_at(q.get(regout,64),32);recptr=q.get(record,0);assert q.get(record,8)==2097152
def get_result(future,label):
 strong,pair=owned.acquire(future)
 raw=bytearray(192);raw[:8]=b'HIABFP04';struct.pack_into('<Q',raw,8,10)
 struct.pack_into('<3Q',raw,16,*pair[0]);struct.pack_into('<3Q',raw,40,*pair[1]);struct.pack_into('<3Q',raw,104,*limit)
 source=C.create_string_buffer(bytes(raw),192);out=C.create_string_buffer(b'\xa5'*65568,65568)
 rc=pp.image.entry(source,192,out,65536,pp.ctx,256);reply=out.raw[:65536]
 (D/(label+'-future-reply.bin')).write_bytes(reply)
 assert rc==0 and reply[:8]==b'HIABFRP3'and source.raw==bytes(raw)and out.raw[65536:]==b'\xa5'*32
 if q.get(reply,8)!=0 or q.get(reply,16)!=4:
  (D/(label+'-record.bin')).write_bytes(C.string_at(recptr,65536))
  (D/(label+'-failure.json')).write_text(json.dumps(dict(reply=[q.get(reply,i)for i in range(0,192,8)],
   root=hashlib.sha256(args.root.read_bytes()).hexdigest(),threads={p.name:(p/'wchan').read_text()for p in Path('/proc/self/task').iterdir()},
   passed=False,native_retirement_completed=False),indent=2)+'\n')
 assert q.get(reply,8)==0 and q.get(reply,16)==4,(label,reply[:192].hex())
 cap=v.keep(reply,72);value=v.python_value(cap)
 v.drop(cap);v.drop(strong)
 (D/(label+'-result.json')).write_text(json.dumps(value,ensure_ascii=True,indent=2)+'\n')
 return value
DURATION_KEYS={'submit_work_ns','queue_wait_ns','rank_call_wall_ns','job_wall_before_future_completion_ns',
 'worker_elapsed_ns','observed_submit_and_worker_ns','actual_adapter_ns','total_search_ns','search_at_native_rank_ns'}
def measured_projection(x):
 if isinstance(x,dict):
  result={}
  for k,z in x.items():
   if k in DURATION_KEYS:
    assert type(z)is int and z>=0,(k,z)
    result[k]='<actual measured nanoseconds>'
   else:result[k]=measured_projection(z)
  return result
 if isinstance(x,list):return [measured_projection(y)for y in x]
 return x
def check_costs(result):
 c=result['costs']
 assert c['observed_submit_and_worker_ns']==c['submit_work_ns']+c['worker_elapsed_ns']
 assert c['job_wall_before_future_completion_ns']>=c['worker_elapsed_ns']>=c.get('rank_call_wall_ns',0)>=0
def submit(candidates,observations,objective):
 held=set(v.held);values=[make(v,candidates),make(v,observations),make(v,objective)]
 out=public(3,[bg,*values]);future=v.keep(out)
 for cap in list(v.held):
  if cap not in held and cap!=future:v.drop(cap)
 return future
from tools import qualify_hia_future_native_callbacks as callbackqa
owned.registrations=[]
message='actual native worker failure Ω'
exception_owned_before=set(v.held)
klass=v.builtin(21)
argument=message
expected_type='BaseException';expected_detail=message
custom_source=None
builtin_arguments=None
if args.case.startswith('builtin-'):
 if args.case=='builtin-multi':
  builtin_arguments=('head Ω',None,False,True,-987654321,-0.0,1.25e-8,float('inf'),float('nan'),bytes([0,10,39,34,255]),[1,'quote'+chr(39)+chr(34),{'a':(None,2.5)}],(1,),{})
 elif args.case=='builtin-list-cycle':
  argument=[];argument.append(argument);builtin_arguments=(argument,)
 elif args.case=='builtin-dict-cycle':
  argument={};argument['self']=argument;builtin_arguments=(argument,)
 elif args.case=='builtin-tuple-cycle':
  mutable=[];argument=(mutable,);mutable.append(argument);builtin_arguments=(argument,)
 elif args.case=='builtin-deep':
  argument=1
  for _ in range(128):argument=[argument]
  builtin_arguments=(argument,)
 elif args.case=='builtin-truncate':
  builtin_arguments=([('Ω'+chr(10)+chr(39))*1800,bytes(range(256)),{'a':[1,2]}],)
 else:raise AssertionError(args.case)
 expected_detail=str(BaseException(*builtin_arguments))[:2048]
elif args.case.startswith('default-'):
 argument={'default-none':None,'default-int':-987654321,'default-bool':False}[args.case]
 expected_detail=str(argument)
elif args.case in ('custom-str','raising-str','nonstring-str'):
 expected_type='NativeWorkerError'
 if args.case=='custom-str':
  custom_result=v.scalar('source-bound custom __str__ Ω')
  expected_detail='source-bound custom __str__ Ω'
  custom_source=inv.echo_field(1)
 elif args.case=='nonstring-str':
  custom_result=v.scalar(23)
  expected_detail='exception text unavailable'
  custom_source=inv.echo_field(1)
 else:
  secondary_text=v.scalar('secondary __str__ BaseException')
  secondary_args=v.tuple([secondary_text])
  custom_result=v.exception(klass,secondary_args)
  expected_detail='exception text unavailable'
  custom_source=inv.echo_field(1,2)
 method=v.function(custom_source,env=custom_result)
 namespace=v.dictionary([])
 key=v.scalar('__str__');v.raw(10,a=namespace,b=key,c=method)
 klass=v.cls('NativeWorkerError',[klass],namespace)
 (D/'custom-str-source.hepta').write_bytes(custom_source)
def actual_value(value,memo):
 if type(value)not in(list,dict,tuple):return v.scalar(value)
 if id(value)in memo:return memo[id(value)]
 if type(value)is list:
  result=v.keep(v.raw(3));memo[id(value)]=result
  for item in value:v.raw(16,a=result,b=actual_value(item,memo))
  return result
 if type(value)is dict:
  result=v.keep(v.raw(4));memo[id(value)]=result
  for key,item in value.items():v.raw(10,a=result,b=actual_value(key,memo),c=actual_value(item,memo))
  return result
 result=v.tuple([actual_value(item,memo)for item in value]);memo[id(value)]=result;return result
if args.case=='builtin-tuple-cycle':
 mutable_cap=v.keep(v.raw(3));tuple_cap=v.tuple([mutable_cap]);v.raw(16,a=mutable_cap,b=tuple_cap)
 error_args=v.tuple([tuple_cap])
elif builtin_arguments is not None:
 memo={};error_args=v.tuple([actual_value(item,memo)for item in builtin_arguments])
else:
 argument_cap=v.scalar(argument);error_args=v.tuple([argument_cap])
error=v.exception(klass,error_args)
callback_source=inv.echo_field(1,2)
callback=v.function(callback_source,env=error)
(D/'callback-source.hepta').write_bytes(callback_source)
for c in list(v.held):
 if c not in exception_owned_before and c!=callback:v.drop(c)
candidates=[dict(id='A',action='identity',program=baseline)]
observations={'abstain':dict(runtime_ns=1000000000,uncertainty_ns=1000,search_ns=0,program_sha256=canonical.sha256),
 'A':dict(runtime_ns=1,uncertainty_ns=0,search_ns=0,program_sha256=canonical.sha256)}
objective=dict(expected_calls=100,resource_cap_ns=60000000000,target=TARGET,measurement_profile='measure')
first=submit(candidates,observations,objective)
callbackqa.Fixture.register(owned,first,callback)
(D/'callback-registration.json').write_text(json.dumps(owned.registrations,indent=2)+'\n')
# The subsequent jobs are real accepted jobs and canonical Future resources.
second=submit([],observations,dict(objective,resource_cap_ns=0))
third=None
if args.case=='repeated-completion-failures':
 callbackqa.Fixture.register(owned,second,callback)
 third=submit([],observations,dict(objective,resource_cap_ns=0))
 (D/'callback-registration.json').write_text(json.dumps(owned.registrations,indent=2)+'\n')
v.drop(callback)
first_result=get_result(first,'first')
(D/'first-snapshot.json').write_text(json.dumps(snapshot(bg),ensure_ascii=True,indent=2)+'\n')
try:
 second_result=get_result(second,'second')
 third_result=get_result(third,'third') if third is not None else None
except BaseException:
 (D/'actual-business-output.bin').write_bytes(C.string_at(recptr+40960,1<<20))
 (D/'actual-business-context.bin').write_bytes(C.string_at(recptr+24576,16384))
 raise
# Compare the retained original _work and _stop_failed_worker at the
# previously qualified execution-result boundary. The native execution above
# is real; Python only supplies the independent worker/callback oracle.
import threading,copy,inspect
entered=threading.Event();go=threading.Event();oracle_calls=[]
saved_execute=original._execute
def original_completed_execution(job):
 oracle_calls.append(job.identifier if hasattr(job,'identifier')else None)
 entered.set()
 assert go.wait(30),'original worker coordination deadline'
 return copy.deepcopy(first_result)
original._execute=original_completed_execution
reference_first=original.submit(candidates,observations,objective)
assert entered.wait(30)
def original_error():
 if builtin_arguments is not None:return BaseException(*builtin_arguments)
 if args.case in ('custom-str','raising-str','nonstring-str'):
  def original_str(self):
   if args.case=='raising-str':raise BaseException('secondary __str__ BaseException')
   if args.case=='nonstring-str':return 23
   return 'source-bound custom __str__ Ω'
  return type('NativeWorkerError',(BaseException,),dict(__str__=original_str))(argument)
 return BaseException(argument)
def raise_original_baseexception(future):
 assert future is reference_first or future is reference_second
 raise original_error()
reference_first.add_done_callback(raise_original_baseexception)
reference_second=original.submit([],observations,dict(objective,resource_cap_ns=0))
reference_third=None
if third is not None:
 reference_second.add_done_callback(raise_original_baseexception)
 reference_third=original.submit([],observations,dict(objective,resource_cap_ns=0))
go.set()
reference_first_result=reference_first.result(timeout=30)
reference_second_result=reference_second.result(timeout=30)
reference_third_result=reference_third.result(timeout=30) if reference_third is not None else None
original.shutdown(wait=True,cancel_pending=False)
assert len(oracle_calls)==1
(D/'second-original.json').write_text(json.dumps(reference_second_result,ensure_ascii=True,indent=2)+'\n')
assert measured_projection(second_result)==measured_projection(reference_second_result),(second_result,reference_second_result)
check_costs(second_result);check_costs(reference_second_result)
if third is not None:
 (D/'third-original.json').write_text(json.dumps(reference_third_result,ensure_ascii=True,indent=2)+'\n')
 assert measured_projection(third_result)==measured_projection(reference_third_result),(third_result,reference_third_result)
 check_costs(third_result);check_costs(reference_third_result)
wait_true=make(v,True);cancel_false=make(v,False)
done=public(2,[bg,wait_true,cancel_false]);ret=v.keep(done);assert v.python_value(ret)is None;v.drop(ret)
last=snapshot(bg);expected_snapshot=original.snapshot()
(D/'final-snapshot.json').write_text(json.dumps(last,ensure_ascii=True,indent=2)+'\n')
(D/'original-snapshot.json').write_text(json.dumps(expected_snapshot,ensure_ascii=True,indent=2)+'\n')
assert last['closed']is True and last['worker_alive']is False,last
assert last['worker_failure']==expected_snapshot['worker_failure'],(last,expected_snapshot)
assert last['worker_failure']['type']==expected_type and last['worker_failure']['detail']==expected_detail
assert last['worker_failure']['completion_callback_failures']==int(third is not None) and last['worker_failure']['cancellation_failures']==0
for key in ('outstanding','queued','active_job','closed','worker_alive'):
 assert last[key]==expected_snapshot[key],(key,last,expected_snapshot)
assert last['outstanding']==last['queued']==0 and last['active_job']is None
assert last['cost_accounting']['settled_jobs']==expected_snapshot['cost_accounting']['settled_jobs']==(3 if third is not None else 2)
assert second_result['reason']=='worker_unavailable'and second_result['publication_committed']is False
for cap in ([first,second,third] if third is not None else [first,second]):v.drop(cap)
rc,release=engine.call(inv.frame(29,a=bg));assert rc==0 and release[:8]==b'HIABVR02'
assert(q.get(release,88),q.get(release,96))==(1,1);v.held.remove(bg)
deadline=time.monotonic()+30
while q.get(bgctx,192)or q.get(bgctx,184)or q.get(engine.context,176)or q.get(engine.context,184):
 assert time.monotonic()<deadline
 time.sleep(.002)
oldruntime.close()
for cap in list(v.held):v.drop(cap)
assert not list(parent.iterdir())and not list(oracle_parent.iterdir())
f.guard(0);final_caps=checkpoint('BaseException-two-jobs-and-Runtime-retired');assert final_caps==initial_caps
a=call(1);assert q.get(a,8)==0 and q.get(a,16)==4 and q.get(a,40)==1 and q.get(a,80)==190
f.active,f.side=runtime_fixture_guard_base;f.finish()
assert actual_fd_rows()==initial_fd_rows,(actual_fd_rows(),initial_fd_rows)
report=dict(schema='hia.BG.actual-worker-builtin-representation.v1',case=args.case,passed=True,
 root_product=dict(path=str(args.root),bytes=args.root.stat().st_size,sha256=hashlib.sha256(args.root.read_bytes()).hexdigest()),
 actual_public_Runtime_constructor=True,actual_single_Value=True,actual_queued_jobs=3 if third is not None else 2,
 actual_custom_str_source=hashlib.sha256(custom_source).hexdigest() if custom_source else None,
 native_third_result=third_result,reference_third_result=reference_third_result,
 actual_source_bound_HIA_callback=hashlib.sha256(callback_source).hexdigest(),actual_BaseException=True,
 registration=owned.registrations,native_first_result=first_result,native_second_result=second_result,
 reference_second_result=reference_second_result,actual_snapshot=last,reference_snapshot=expected_snapshot,
 original_execution_result_boundary_replayed=True,original_worker_and_failure_policy_unchanged=True,
 original_source=dict(path=inspect.getsourcefile(BackgroundOptimizer),sha256=hashlib.sha256(Path(inspect.getsourcefile(BackgroundOptimizer)).read_bytes()).hexdigest()),
 host_callback_or_worker_on_native_route=False,actual_native_builtin_representation=True,original_assertions_and_timeout_unchanged=True,initial_caps=initial_caps,final_caps=final_caps,
 all_actual_FDs_retired=True,all_Runtime_generation_directories_retired=True,whole_background_closed=False)
(D/'report.json').write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n')
signal.alarm(0);print('ACTUAL_BG_EXCEPTION_PROTOCOL_AND_FULL_RETIREMENT_PASS',flush=True)
