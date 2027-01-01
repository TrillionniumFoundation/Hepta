"""Complete-schema parser and inert subprocess controls; no V4/product execution."""
import argparse,base64,copy,hashlib,importlib.util,io,json,os,signal,stat,subprocess,sys,tempfile,time,traceback,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('foundation',ROOT/'V4_FOUNDATION.py')
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
OUTPUT=None
DEADLINE=None
ORIGINALS=[]
EVENTS=[]
def wire(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def document(x):return json.loads(x)
def digest(x):return hashlib.sha256(x).hexdigest()
def pin(b,p):return {'path':str(p),'bytes':len(b),'sha256':digest(b)}
def same(a,b):return wire(a)==wire(b)
def exact(x,keys,msg):F.need(type(x) is dict and set(x)==set(keys),msg)
space={'document':document,'exact':exact,'require':F.need,'same':same,'digest':digest}
exec(compile((ROOT/'ORIGINAL_OWNER_VALIDATOR.py').read_bytes(),'ORIGINAL_OWNER_VALIDATOR.py','exec'),space)
class Held:
 def __init__(self):self.files={}
 def put(self,path,value,raw=False):
  b=value if raw else wire(value);self.files[str(path)]=b;return pin(b,path)
 def read(self,path,*args):return self.files[str(path)]
 def pinned(self,ref,*args):
  b=self.read(ref['path']);F.need(pin(b,ref['path'])==ref,'full pin differs');return b

def fixture(mutation=None):
 h=Held();chain=Path('/synthetic-metadata-fixture/chain');bundle=Path('/synthetic-metadata-fixture/carrier/ci/hia_current_installation_public')
 py=str(Path(sys.executable).resolve());env={'PATH':'/usr/bin:/bin','TMPDIR':'/synthetic-metadata-fixture/tmp'}
 scope={'historical_common_helper_scope_changed':False,'normal_source19_replayed':False,'device_qualified':False,'actual_cancellation_qualified':False,'ordinary_service_recovery_qualified':False,'default_release_build_qualified':False,'runtime_release_qualified':False,'final_runtime_tuple':None}
 budgets={'coordination_seconds':13860,'cleanup_seconds':3,'outer_seconds':13920,'core_transport_seconds':10860,'core_coordination_seconds':10800,'runtime_build_and_mcp_seconds':2700,'mcp_call_seconds':180,'worker_request_seconds':120,'fixture_and_metadata_allowance_seconds':300,'ci_timeout_minutes':240}
 schema='hepta.audit.current-installed-rust-mcp.v1';owner_schema='hepta.audit.current-installed-rust-mcp-owner.v1';implementation='8e8e363935e31bdfcb405da71902d94902f745121e35f053e753daed13d91d40'
 def command(ref,out,request,mode):return [py,'-I','-B',str(bundle/'SSH_WRAPPER.py'),'--'+mode,'--runtime-input',ref['path'],'--output',str(out),'--owner-request',str(request)]
 d=SimpleNamespace(document=document,pin=pin,wire=wire,same=same,exact=exact,validate_completed_owner=space['validate_completed_owner'],check_time=lambda deadline:F.need(time.monotonic_ns()<deadline,'test deadline'))
 w=SimpleNamespace(d=d,SCHEMA=schema,OWNER_SCHEMA=owner_schema,OWNER_SHA=implementation,SECONDS=13860,EXPECTED_BUDGETS=budgets,SCOPE=scope,command=command)
 data={'schema':schema,'plan':{'path':str(bundle/'SSH_PLAN.json')},'plan_value':{'metadata_fixture':True},'core_plan':{'path':str(bundle/'PLAN.json')},'core_root':'/synthetic-metadata-fixture/Core','runtime_root':'/synthetic-metadata-fixture/Runtime','transport_root':str(bundle.parents[1]),'runtime_identity':{'synthetic':True},'transport_identity':{'synthetic':True},'transport_head':'1'*40,'python_report':{'path':'/synthetic-metadata-fixture/python/REPORT.json'},'rust_report':{'path':'/synthetic-metadata-fixture/rust/REPORT.json'},'rust_toolchain':'/synthetic-metadata-fixture/rust','cargo_workspace':'/synthetic-metadata-fixture/cargo','environment':env}
 outer_ref=h.put(chain/'ACTUAL_INPUT.json',data)
 data=copy.deepcopy(data);data['core_chain']=h.put(chain/'scenario/core-chain/REPORT.json',{'synthetic':True})
 cargo={'actual_child_report':h.put(chain/'scenario/runtime/REPORT.json',{'synthetic':True}),'completed_owner_profile':h.put(chain/'scenario/runtime-owner/PROFILE.json',{'synthetic':True})}
 evidence=chain/'scenario-owner';argv=command(outer_ref,chain/'scenario',evidence/'owner.json.request.json','scenario')
 request={'schema':owner_schema,'command':argv,'cwd':data['core_root'],'env':env,'parent_pid':1234,'started_ns':1_000_000_000,'deadline_ns':13_861_000_000_000,'qualification_seconds':13860,'cleanup_seconds':3,'implementation_sha256':implementation,**{k:str(evidence/n) for k,n in [('stdout_path','stdout.bin'),('stderr_path','stderr.bin'),('receipt_path','owner.json')]}}
 if mutation=='wrong-owner-parent':request['parent_pid']=9876
 request_ref=h.put(evidence/'owner.json.request.json',request)
 cleanup={'attempted':True,'complete':True,'observed_echild':True,'leader_reaped':True,'deadline_exceeded':False,'errors':[],'remaining_direct_children':[],'elapsed_ns':1_000_000}
 if mutation=='owner-cleanup-unknown':cleanup['observed_echild']=False
 receipt={'schema':owner_schema,'request_sha256':request_ref['sha256'],'implementation_sha256':implementation,'parent_pid':request['parent_pid'],'qualification_seconds':13860,'cleanup_seconds':3,'status':'OWNED_PROCESS_COMPLETED','returncode':0,'timed_out':False,'exit_observed_before_deadline':True,'qualification_started':True,'subreaper_enabled':True,'event_overflow':False,'interrupted_signals':[],'cleanup':cleanup,'qualification_pid':1236,'supervisor_pid':1235}
 receipt_ref=h.put(evidence/'owner.json',receipt);returned={**receipt,'supervisor_returncode':0,'receipt_sha256':receipt_ref['sha256']}
 returned_ref=h.put(evidence/'RETURNED.json',returned)
 scenario={'schema':schema,'status':'PASS_INSTALLED_NATIVE_WORKER_SSH','error':None,'closure':[],'fixture_started':True,'fixture_closed':True,'fixture_close_errors':[],'actual_mcp12_qualified':True,'same_key_runtime_restart_qualified':True,'actual_pid':1236,'actual_parent_pid':1235,'deadline_ns':request['deadline_ns'],'finished_ns':12_000_000_000,'input':outer_ref,'owner_request':request_ref,'budgets':budgets,**scope,'core_chain':data['core_chain'],'runtime_observation':cargo['actual_child_report'],'runtime_owner':{'report':cargo['completed_owner_profile']}}
 if mutation=='scenario-failed':scenario['status']='FAIL'
 if mutation=='scenario-not-closed':scenario['fixture_closed']=False
 if mutation=='scenario-closure':scenario['closure']=[{'test':'source changed'}]
 if mutation=='scenario-late':scenario['finished_ns']=request['deadline_ns']
 if mutation=='wrong-cargo':scenario['runtime_observation']=h.put(chain/'another-report.json',{'synthetic':'different'})
 sr=h.put(chain/'scenario/REPORT.json',scenario)
 owner_files={'request':request_ref,'receipt_path':receipt_ref,'stdout_path':h.put(evidence/'stdout.bin',wire({'schema':schema,'status':scenario['status'],'report':sr}),True),'stderr_path':h.put(evidence/'stderr.bin',b'',True),'owner_stdout':h.put(evidence/'owner.json.stdout.log',b'',True),'owner_stderr':h.put(evidence/'owner.json.stderr.log',b'',True)}
 owner={'schema':schema,'mode':'scenario','seconds':13860,'cleanup_seconds':3,'command':argv,'owner_returned':returned,'owner_files':owner_files,'status':'PASS','child_report':sr,'returned_file':returned_ref,'observed_status':'PASS_INSTALLED_NATIVE_WORKER_SSH','observed_error':None}
 if mutation=='returned-mismatch':owner['owner_returned']=dict(returned,supervisor_returncode=1)
 op=h.put(evidence/'PROFILE.json',owner)
 top={'schema':schema,'status':'PASS_INSTALLED_NATIVE_WORKER_SSH','error':None,'closure':[],'budgets':budgets,'actual_mcp12_qualified':True,'same_key_runtime_restart_qualified':True,'finished_ns':13_000_000_000,'input':outer_ref,'original_owner':{**owner,'report':op},'actual_observation':sr,**scope}
 if mutation=='outer-failed':top['status']='FAIL'
 if mutation=='outer-closure':top['closure']=[{'test':'mapping changed'}]
 if mutation=='scope-escalation':top['device_qualified']=True
 tr=h.put(chain/'REPORT.json',top)
 v={'plan':data['plan']['path'],'core-plan':data['core_plan']['path'],'core-root':data['core_root'],'runtime-root':data['runtime_root'],'transport-root':data['transport_root'],'transport-head':data['transport_head'],'python-report':data['python_report']['path'],'rust-toolchain':data['rust_toolchain'],'rust-report':data['rust_report']['path'],'tmpdir':env['TMPDIR'],'output':str(chain)}
 args=[part for k in F.FLAGS for part in ('--'+k,v[k])]
 terminal=chain.with_name(chain.name+'.v4-terminal');directory=terminal/'01-original-v4'
 process={'argv':[py,'-I','-B',str(bundle/'SSH_WRAPPER.py'),*args],'cwd':'/synthetic-metadata-fixture','environment':env,'started_ns':10,'deadline_ns':13_920_000_000_000,'seconds':13920,'cleanup_seconds':3,'returncode':0,'timed_out':False,'error':None,'cleanup_errors':[],'stdin':{'bytes':0,'sha256':digest(b'')},'pid':1234,'parent_pid':1222,'ECHILD':True,'original_group_absent':True,'finished_ns':14_000_000_000,'status':'PASS','streams':{'stdout':h.put(directory/'stdout.bin',wire({'schema':schema,'status':top['status'],'report':tr}),True),'stderr':h.put(directory/'stderr.bin',b'',True)}}
 if mutation=='unknown-process':process['returncode']=None
 if mutation=='nonzero-process':process['returncode']=7
 if mutation=='false-boolean-rc':process['returncode']=False
 if mutation=='timed-process':process['timed_out']=True
 if mutation=='process-cleanup-unknown':process['original_group_absent']=False
 if mutation=='wrong-process-pid':process['pid']=7777
 if mutation=='wrong-argv':process['argv'][-1]='/different-output'
 if mutation=='wrong-stdout':process['streams']['stdout']=h.put(directory/'stdout.bin',b'changed\n',True)
 if mutation=='unexpected-stderr':process['streams']['stderr']=h.put(directory/'stderr.bin',b'error\n',True)
 request_keys={'argv','cwd','environment','started_ns','deadline_ns','seconds','cleanup_seconds','returncode','timed_out','error','cleanup_errors','stdin','streams'}
 process_request={**{k:process[k] for k in request_keys},'returncode':None,'timed_out':False,'error':None,'cleanup_errors':[],'streams':{}}
 if mutation=='process-request-mismatch':process_request['argv']=['unrelated']
 h.put(directory/'REQUEST.json',process_request)
 pr=h.put(directory/'RESULT.json',process)
 publication={'status':'PASS','deadline_ns':process['deadline_ns'],'finished_ns':15_000_000_000}
 if mutation=='late-publication':publication['finished_ns']=process['deadline_ns']
 if mutation=='unknown-publication':publication['status']='UNKNOWN'
 entry={'schema':F.SCHEMA,'status':'RECORDED_V4_PROCESS_SUCCESS','actual_pid':1222,'actual_parent_pid':1221,'error':None,'closure':[],'seconds':13920,'cleanup_seconds':3,'started_ns':0,'deadline_ns':process['deadline_ns'],'finished_ns':16_000_000_000,'original_arguments':args,'original_environment':env,'command':{**process,'report':pr,'publication':publication},'actual_v4_report':tr}
 if mutation=='wrong-entry-pid':entry['actual_pid']=7000
 if mutation=='entry-closure':entry['closure']=[{'test':'input changed'}]
 h.put(terminal/'REPORT.json',entry)
 if mutation=='missing-entry':del h.files[str(terminal/'REPORT.json')]
 if mutation=='missing-scenario-owner':del h.files[str(evidence/'PROFILE.json')]
 return h,chain,bundle,data,cargo,w

class ParserControls(unittest.TestCase):
 def invoke(self,mutation=None):
  h,chain,bundle,data,cargo,w=fixture(mutation)
  try:return F.admit(chain,bundle,data,cargo,w,h,min(DEADLINE,time.monotonic_ns()+30_000_000_000))
  finally:
   ORIGINALS.append({'test_id':self.id(),'mutation':mutation,'synthetic_schema_fixture':True,'product_executions':0,'files':[{'path':p,'bytes':len(b),'sha256':digest(b),'base64':base64.b64encode(b).decode()} for p,b in sorted(h.files.items())]})
 def reject(self,*mutations):
  for mutation in mutations:
   with self.subTest(mutation=mutation),self.assertRaises((ValueError,KeyError)):
    self.invoke(mutation)
 def test_complete_synthetic_shape_is_only_parser_fixture(self):self.assertEqual(self.invoke()['actual_returncode'],0)
 def test_complete_outer_failure_rejected(self):self.reject('outer-failed','outer-closure')
 def test_complete_scenario_failure_rejected(self):self.reject('scenario-failed','scenario-closure','scenario-not-closed')
 def test_missing_coordinator_is_not_success(self):self.reject('missing-entry','missing-scenario-owner')
 def test_actual_process_unknown_nonzero_and_boolean_rejected(self):self.reject('unknown-process','nonzero-process','false-boolean-rc')
 def test_actual_process_timeout_and_cleanup_unknown_rejected(self):self.reject('timed-process','process-cleanup-unknown')
 def test_late_or_unknown_publication_rejected(self):self.reject('late-publication','unknown-publication')
 def test_actual_process_and_original_owner_pids_must_match(self):self.reject('wrong-process-pid','wrong-owner-parent')
 def test_original_owner_returned_complete_bytes_required(self):self.reject('returned-mismatch')
 def test_original_owner_cleanup_guard_stays_active(self):self.reject('owner-cleanup-unknown')
 def test_original_scenario_deadline_not_extended(self):self.reject('scenario-late')
 def test_actual_coordinator_arguments_bind_the_original_chain(self):self.reject('wrong-argv')
 def test_complete_process_streams_required(self):self.reject('wrong-stdout','unexpected-stderr')
 def test_mixed_cargo_or_scope_rejected(self):self.reject('wrong-cargo','scope-escalation')
 def test_entry_source_closure_cannot_be_borrowed(self):self.reject('entry-closure')
 def test_enclosing_entry_and_original_request_must_match(self):self.reject('wrong-entry-pid','process-request-mismatch')

INERT = """# Explicit inert metadata child, never Core/Runtime/SSH/Cargo.
import hashlib,json,sys
from pathlib import Path
v=dict(zip((x[2:] for x in sys.argv[1::2]),sys.argv[2::2]))
out=Path(v['output']);out.mkdir(mode=0o700)
report={'schema':'hepta.audit.current-installed-rust-mcp.v1','status':STATUS,'error':None,'closure':[],'synthetic_metadata_fixture':True,'product_executions':0}
raw=(json.dumps(report,sort_keys=True,separators=(',',':'))+'\\n').encode()
(out/'REPORT.json').write_bytes(raw)
ref={'path':str(out/'REPORT.json'),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
if MUTATE:
 p=Path(__file__).parent/'DRIVER.py';p.write_bytes(p.read_bytes()+b'# deliberate metadata mutation\\n')
print(json.dumps({'schema':report['schema'],'status':report['status'],'report':ref},sort_keys=True,separators=(',',':')),flush=True)
raise SystemExit(RC)
"""

class EntryControls(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='entry-',dir=OUTPUT/'fixtures')
  self.root=Path(self.tmp.name).resolve()
 def tearDown(self):
  files=[]
  for p in sorted(self.root.rglob('*')):
   s=p.lstat()
   if stat.S_ISREG(s.st_mode):
    b=p.read_bytes();self.assertEqual(s.st_nlink,1);self.assertEqual(s.st_size,len(b))
    files.append({'path':str(p.relative_to(self.root)),'bytes':len(b),'sha256':digest(b),'mode':stat.S_IMODE(s.st_mode),'native9':F.native(s),'base64':base64.b64encode(b).decode()})
  ORIGINALS.append({'test_id':self.id(),'synthetic_entry_fixture':True,'product_executions':0,'files':files})
  self.tmp.cleanup()
 def run_entry(self,rc=0,status='PASS_INSTALLED_NATIVE_WORKER_SSH',mutate=False):
  bundle=self.root/'carrier/ci/hia_current_installation_public';bundle.mkdir(parents=True,mode=0o700)
  for name in ('V4_FOUNDATION.py','selected_installation_bridge.py','MAKE_SELECTED_BINDING.py'):
   (bundle/name).write_bytes((ROOT/name).read_bytes())
  for name in ('DRIVER.py','CARGO_EXECUTABLE.py','selected_connected_metadata.py','selected_connected_business.py'):
   (bundle/name).write_bytes(b'# inert metadata source fixture; no product\n')
  stub=INERT.replace('STATUS',repr(status)).replace('MUTATE',repr(mutate)).replace('RC',repr(rc))
  (bundle/'SSH_WRAPPER.py').write_text(stub)
  ident={'head':'1'*40,'tree':'2'*40,'parents':['3'*40]}
  cp={'ready':True,'expected_core':ident}
  cpraw=wire(cp);(bundle/'PLAN.json').write_bytes(cpraw)
  rp={'ready':True,'environment_profile':'private-local-ssh-v1','expected_runtime':ident,'core_plan_sha256':digest(cpraw)}
  (bundle/'SSH_PLAN.json').write_bytes(wire(rp))
  sources={p.name:{k:v for k,v in pin(p.read_bytes(),p).items() if k!='path'} for p in bundle.glob('*.py')}
  template={'schema':'hepta.audit.selected-release-input-bridge.v1.template','ready':True,'carrier_selection':'actual-original-v4-carrier-raw-commit','foundation_profile':'private-local-ssh-v1','core':ident,'runtime':ident,'sources':sources}
  tp=bundle/'TEMPLATE.json';tp.write_bytes(wire(template))
  chain=self.root/'chain';tmp=self.root/'tmp';tmp.mkdir(mode=0o700)
  vals={'plan':str(bundle/'SSH_PLAN.json'),'core-plan':str(bundle/'PLAN.json'),'core-root':str(self.root/'Core'),'runtime-root':str(self.root/'Runtime'),'transport-root':str(bundle.parents[1]),'transport-head':'1'*40,'python-report':str(self.root/'python.json'),'rust-toolchain':str(self.root/'rust'),'rust-report':str(self.root/'rust.json'),'tmpdir':str(tmp),'output':str(chain)}
  argv=[str(Path(sys.executable).resolve()),'-I','-B',str(bundle/'V4_FOUNDATION.py'),'--bundle',str(bundle),'--template',str(tp),'--',*[p for k in F.FLAGS for p in ('--'+k,vals[k])]]
  env={'HOME':os.environ['HOME'],'PATH':'/usr/bin:/bin','TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
  started=time.monotonic_ns();p=subprocess.Popen(argv,env=env,cwd=self.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  timed=False
  try:out,err=p.communicate(timeout=min(10,max(.001,(DEADLINE-time.monotonic_ns())/1e9)))
  except subprocess.TimeoutExpired:
   timed=True;end=time.monotonic()+3;os.killpg(p.pid,signal.SIGKILL);out,err=p.communicate(timeout=max(.001,end-time.monotonic()))
  original={'argv':argv,'environment':env,'pid':p.pid,'returncode':p.returncode,'timed_out':timed,'started_ns':started,'finished_ns':time.monotonic_ns()}
  try:os.waitpid(p.pid,os.WNOHANG)
  except ChildProcessError:original['ECHILD']=True
  else:self.fail('fixture child remained waitable')
  try:os.killpg(p.pid,0)
  except ProcessLookupError:original['group_absent']=True
  else:self.fail('fixture group remained')
  (self.root/'ENTRY.stdout').write_bytes(out);(self.root/'ENTRY.stderr').write_bytes(err);(self.root/'ENTRY_OWNER.json').write_bytes(wire(original))
  self.assertFalse(timed);self.assertLess(original['finished_ns'],DEADLINE)
  rep=document((chain.with_name('chain.v4-terminal')/'REPORT.json').read_bytes())
  return original,rep,chain,bundle
 def test_real_inert_nonzero_is_not_a_success_report(self):
  p,r,*_=self.run_entry(7)
  self.assertEqual(p['returncode'],1);self.assertEqual(r['command']['returncode'],7);self.assertEqual(r['status'],'FAIL')
  self.assertTrue(r['command']['ECHILD']);self.assertTrue(r['command']['original_group_absent'])
 def test_real_inert_zero_does_not_override_failed_top_report(self):
  p,r,*_=self.run_entry(status='FAIL')
  self.assertEqual(p['returncode'],1);self.assertEqual(r['command']['returncode'],0);self.assertEqual(r['status'],'FAIL')
 def test_real_inert_zero_records_process_only_not_installation(self):
  p,r,chain,bundle=self.run_entry()
  self.assertEqual(p['returncode'],0);self.assertEqual(r['command']['returncode'],0)
  self.assertEqual(r['command']['parent_pid'],p['pid']);self.assertEqual(r['command']['publication']['status'],'PASS')
  h=Held()
  for x in self.root.rglob('*'):
   if x.is_file():h.files[str(x)]=x.read_bytes()
  _,_,_,data,cargo,w=fixture()
  with self.assertRaises((KeyError,ValueError)):F.admit(chain,bundle,data,cargo,w,h,DEADLINE)
 def test_real_inert_source_mutation_preserves_failure_closure(self):
  p,r,*_=self.run_entry(mutate=True)
  self.assertEqual(p['returncode'],1);self.assertEqual(r['command']['returncode'],0);self.assertEqual(r['status'],'FAIL')
  self.assertTrue(any(x.get('domain')=='source:DRIVER.py' for x in r['closure']))

class Result(unittest.TextTestResult):
 def startTest(self,test):
  EVENTS.append({'id':test.id(),'event':'start'});super().startTest(test)
 def addSuccess(self,test):
  EVENTS.append({'id':test.id(),'event':'success'});super().addSuccess(test)
 def addFailure(self,test,err):
  EVENTS.append({'id':test.id(),'event':'failure'});super().addFailure(test,err)
 def addError(self,test,err):
  EVENTS.append({'id':test.id(),'event':'error'});super().addError(test,err)
 def addSkip(self,test,reason):
  EVENTS.append({'id':test.id(),'event':'skip','reason':reason});super().addSkip(test,reason)

def main():
 global OUTPUT,DEADLINE
 parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--deadline-ns',type=int,required=True);a=parser.parse_args()
 OUTPUT=a.output;DEADLINE=a.deadline_ns;OUTPUT.mkdir(mode=0o700);(OUTPUT/'fixtures').mkdir(mode=0o700)
 suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (ParserControls,EntryControls)])
 ids=[t.id() for s in suite for t in s]
 stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Result).run(suite)
 (OUTPUT/'TESTS.stderr').write_text(stream.getvalue());(OUTPUT/'EVENTS.json').write_bytes(wire(EVENTS));(OUTPUT/'CONTROL_ORIGINALS.json').write_bytes(wire(ORIGINALS))
 ok=result.wasSuccessful() and result.testsRun==20 and len(set(ids))==20 and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses and time.monotonic_ns()<DEADLINE
 report={'schema':'hepta.audit.v4-foundation-metadata-controls.v1','status':'PASS_METADATA_ONLY' if ok else 'FAIL','ids':ids,'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),'events':EVENTS,'actual_python':sys.version,'product_executions':0,'synthetic_positive_is_not_qualification':True,'finished_ns':time.monotonic_ns()}
 (OUTPUT/'REPORT.json').write_bytes(wire(report))
 sys.stderr.write(stream.getvalue());print(json.dumps({'status':report['status'],'tests':result.testsRun}),flush=True)
 return 0 if ok and time.monotonic_ns()<DEADLINE else 1

if __name__=='__main__':raise SystemExit(main())
