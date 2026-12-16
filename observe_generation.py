"""Normal schema/journal authoring for one explicit fixed slot-status profile."""
from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time,traceback,importlib.metadata
SOURCE=Path(os.environ['SLOT_HEPTA_SOURCE']).resolve(strict=True)
OUT=Path(os.environ['SLOT_GENERATION_OUT']).absolute()
RUNNER=Path(__file__).resolve().parent
PROFILE=os.environ['SLOT_CONTRACT_PROFILE']
HEAD='573ee13e6b0a2034bbca493950f392168d099e7a'
TREE='5bf18e510e2b427986b7d1953e8af9dd3701df73'
COUNT=11344
TOTAL=722092119
CATALOGS={
 'native-c703-v1':'b3719dd074a659a0e1be76eaa244ef770437e7d83c6b14977e236b3267bf1c87',
 'agent-extended-v1':'4347678d9b2987a0f78556fa63d9a9f4a6a4440cbb3e73fb5305a29636bd93c9',
}
DOCS={
 'docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json',
 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
 'docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json',
 'docs/HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md',
}
SCHEMAS={'examples/hia_bootstrap/'+name for name in (
 'agent_schema.hepta','agent_response_schema.hepta','agent_verify_response_schema.hepta',
 'agent_payload_schema.hepta','agent_plan_schema.hepta')}
JOURNAL={'examples/hia_bootstrap/agent_journal.hepta'}
ALLOWED=DOCS|SCHEMAS|JOURNAL


def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
  'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def save(path,value):
 path.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')

def stamp(s):
 return {'mode':stat.S_IMODE(s.st_mode),'inode':s.st_ino,'device':s.st_dev,
         'mtime_ns':s.st_mtime_ns,'ctime_ns':s.st_ctime_ns,'nlink':s.st_nlink}

def snapshot():
 files,errors={},{}
 def directory_error(error):
  errors[str(error.filename)]=repr(error)
 for directory,dirs,names in os.walk(SOURCE,followlinks=False,onerror=directory_error):
  if Path(directory)==SOURCE and '.git' in dirs:dirs.remove('.git')
  for name in list(dirs):
   path=Path(directory)/name;rel=path.relative_to(SOURCE).as_posix()
   try:assert stat.S_ISDIR(path.lstat().st_mode),'non-directory source member'
   except BaseException:
    errors[rel]=traceback.format_exc();dirs.remove(name)
  for name in sorted(names):
   path=Path(directory)/name;rel=path.relative_to(SOURCE).as_posix()
   try:
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink==1,rel
    raw=path.read_bytes();after=path.lstat()
    assert stamp(before)==stamp(after) and len(raw)==before.st_size,rel
    files[rel]={**pin(raw),**stamp(before)}
   except BaseException:errors[rel]=traceback.format_exc()
 return {'files':files,'errors':errors}

def capture(name):
 observed=snapshot();save(OUT/name,observed)
 assert not observed['errors'],'physical source snapshot recorded path errors'
 return observed['files']

def changed(before,after):
 return sorted(name for name in before.keys()|after.keys() if before.get(name)!=after.get(name))

def run(label,argv,timeout):
 directory=OUT/label;directory.mkdir()
 start=time.monotonic_ns();process=None;timed_out=False;exception=None
 cleanup_errors=[];cleanup=[];residual_after_root_wait=False;group_present=None
 def group_exists():
  if process is None:return None
  try:os.killpg(process.pid,0);return True
  except ProcessLookupError:return False
  except BaseException:
   cleanup_errors.append(traceback.format_exc());return None
 def clean_group(sig,grace):
  cleanup.append({'signal':sig,'grace_seconds':grace})
  try:os.killpg(process.pid,sig)
  except ProcessLookupError:pass
  except BaseException:cleanup_errors.append(traceback.format_exc())
  deadline=time.monotonic()+grace
  while time.monotonic()<deadline:
   try:process.poll()
   except BaseException:cleanup_errors.append(traceback.format_exc())
   present=group_exists()
   if present is False and process.poll() is not None:return
   time.sleep(min(0.02,max(0,deadline-time.monotonic())))
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONHASHSEED='0')
 with (directory/'stdout').open('wb') as stdout,(directory/'stderr').open('wb') as stderr:
  try:
   process=subprocess.Popen(argv,cwd=SOURCE,env=env,stdin=subprocess.DEVNULL,
      stdout=stdout,stderr=stderr,start_new_session=True)
   try:process.wait(timeout=timeout)
   except subprocess.TimeoutExpired:timed_out=True
   residual_after_root_wait=group_exists() is not False
  except BaseException:exception=traceback.format_exc()
  finally:
   if process is not None:
    try:
     if process.poll() is None or group_exists() is not False:
      clean_group(signal.SIGTERM,3)
      if process.poll() is None or group_exists() is not False:
       clean_group(signal.SIGKILL,3)
     process.poll();group_present=group_exists()
    except BaseException:cleanup_errors.append(traceback.format_exc())
 rc=process.returncode if process is not None else None
 reaped=process is not None and rc is not None
 row={'argv':argv,'cwd':str(SOURCE),'wall_ns':time.monotonic_ns()-start,
      'timeout_seconds':timeout,'cleanup_grace_seconds':[3,3],
      'returncode':rc,'timed_out':timed_out,'exception':exception,
      'cleanup':cleanup,'cleanup_errors':cleanup_errors,
      'root_process_reaped':reaped,
      'residual_process_group_after_root_wait':residual_after_root_wait,
      'process_group_present_after_cleanup':group_present,
      'historical_descendant_inventory_complete':False,
      'stdout':pin((directory/'stdout').read_bytes()),'stderr':pin((directory/'stderr').read_bytes())}
 row['successful']=(rc==0 and reaped and not timed_out and exception is None
       and not cleanup_errors and not residual_after_root_wait and group_present is False)
 save(directory/'RESULT.json',row);return row

def git(*args):
 result=subprocess.run(['git',*args],cwd=SOURCE,stdin=subprocess.DEVNULL,
  capture_output=True,check=True,timeout=15)
 return result.stdout

def merkle(files):
 root={}
 for name,row in files.items():
  current=root;parts=name.split('/')
  for part in parts[:-1]:current=current.setdefault(part,{})
  assert parts[-1] not in current,name
  current[parts[-1]]=(format(row['mode']|0o100000,'o'),row['git_blob'])
 def tree(node):
  records=[]
  for name,value in node.items():
   directory=isinstance(value,dict)
   mode,digest=('40000',tree(value)) if directory else value
   records.append(((name+('/' if directory else '')).encode(),
     mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
  body=b''.join(value for _,value in sorted(records))
  return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
 return tree(root)

def git_identity():
 head,tree=git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()
 index=Path(git('rev-parse','--git-path','index').decode().strip())
 if not index.is_absolute():index=SOURCE/index
 return {'head':head,'tree':tree,'index':pin(index.read_bytes())}

def retain_outputs(label):
 rows={}
 for name in sorted(ALLOWED):
  path=SOURCE/name
  if not path.exists():
   rows[name]={'missing':True};continue
  st=path.lstat()
  assert stat.S_ISREG(st.st_mode) and st.st_nlink==1,name
  raw=path.read_bytes();after=path.lstat()
  assert stamp(st)==stamp(after),name
  target=OUT/label/name;target.parent.mkdir(parents=True,exist_ok=True)
  target.write_bytes(raw);target.chmod(stat.S_IMODE(st.st_mode))
  assert target.read_bytes()==raw,name
  rows[name]={**pin(raw),'mode':stat.S_IMODE(st.st_mode)}
 return rows

def runner_inputs():
 names=('observe_generation.py','slot_generation_controls.py',
  'inputs/retained_native.json','inputs/retained_extended.json',
  'inputs/generate_hia_agent_schema_before.py')
 rows={}
 for name in names:
  path=RUNNER/name;before=path.lstat();raw=path.read_bytes();after=path.lstat()
  assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and stamp(before)==stamp(after),name
  rows[name]={**pin(raw),**stamp(before)}
 return rows

def main():
 OUT.mkdir(parents=True,exist_ok=False)
 report={'schema':'hepta.slot-status-normal-generation.v1','source_head':HEAD,
  'source_tree':TREE,'contract_profile':PROFILE,'python':sys.version,'status':'RUNNING',
  'commands':{},'native_execution_qualification':False,'installed_worker_executed':False,
  'whole_delivery_qualified':False,'executed_python_code_attested':False}
 started=time.monotonic_ns();before=None;previous=None
 try:
  assert PROFILE in CATALOGS,'unknown fixed contract profile'
  identity=git_identity();report['git_before']=identity
  assert (identity['head'],identity['tree'])==(HEAD,TREE)
  assert git('status','--porcelain')==b'','initial checkout must be clean'
  before=capture('BEFORE.json');previous=before
  assert len(before)==COUNT and sum(row['bytes'] for row in before.values())==TOTAL
  assert merkle(before)==TREE
  assert before['hepta/hia_default_native_pin.py']['git_blob']=='965d4de2d7d90d2cf2cf5fd2cae0bb1afae5d792'
  assert not (SOURCE/'hepta/_data/native/default/full_cost').exists(),'installed bundle in source profile'
  assert not [key for key in os.environ if key.startswith('HEPTA_HIA_')],'unexpected native selector environment'
  report['dependencies']={name:importlib.metadata.version(name)
    for name in ('jsonschema','setuptools','z3-solver')}
  assert report['dependencies']=={'jsonschema':'4.26.0','setuptools':'78.1.1','z3-solver':'4.15.4.0'}
  report['runner_inputs_before']=runner_inputs()
  save(OUT/'RUNNER_BEFORE.json',report['runner_inputs_before'])
  (OUT/'inputs').mkdir()
  original=(SOURCE/'examples/hia_bootstrap/agent_journal.hepta').read_bytes()
  assert pin(original)['git_blob']=='eb7d841eee2094250aa77382848abaf960079421'
  (OUT/'inputs/agent_journal.hepta').write_bytes(original)
  report['retained_journal']=pin(original)
  steps=(
   ('contract',[sys.executable,'-B','-m','tools.generate_hia_agent_native_contract',
     '--contract-profile',PROFILE],DOCS),
   ('schema',[sys.executable,'-B','-m','tools.generate_hia_agent_schema'],SCHEMAS),
   ('journal',[sys.executable,'-B','-m','tools.generate_hia_agent_journal'],JOURNAL),
  )
  for label,argv,allowed in steps:
   row=run(label,argv,180);report['commands'][label]=row
   after=capture('AFTER_'+label.upper()+'.json')
   row['source_changes']=changed(previous,after)
   row['retained_output_pins']=retain_outputs(label+'-outputs')
   assert set(after)==set(before),'normal author changed the source inventory'
   assert set(row['source_changes'])<=allowed,(label,row['source_changes'])
   assert all(after[name]['mode']==before[name]['mode'] for name in allowed)
   assert row['successful'],label+' normal author failed; partial outputs retained'
   previous=after
   if label=='contract':
    raw=(SOURCE/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==CATALOGS[PROFILE]
    profile=json.loads((SOURCE/'docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json').read_bytes())
    assert profile=={'schema':'hepta.hia.agent.installed-contract-profile.v1',
      'profile':PROFILE,'catalog_sha256':CATALOGS[PROFILE]}
    report['actual_installed_contract_profile']=profile
  report['normal_outputs']=retain_outputs('outputs')
  row=run('controls',[sys.executable,'-B','tools/run_hia_unittest_gate.py',
    'tests.test_hia_agent_journal_native.JournalSourceTests',
    'slot_generation_controls.SlotGenerationControls'],180)
  report['commands']['controls']=row
  checked=capture('AFTER_CONTROLS.json')
  report['control_source_changes']=changed(previous,checked)
  import re
  stderr=(OUT/'controls/stderr').read_text()
  counts=re.findall(r'^Ran ([0-9]+) tests? in ',stderr,re.MULTILINE)
  report['tests']={'expected':8,'observed_counts':[int(n) for n in counts],
   'skipped':0 if row['successful'] and counts==['8'] else None,
   'original_strict_gate_returncode':row['returncode'],
   'selector_source':before['tools/run_hia_unittest_gate.py']}
  save(OUT/'TESTS.json',report['tests'])
  assert row['successful'] and counts==['8'],'original strict source/Core-VM gate failed'
  assert checked==previous,'source controls wrote product files'
  report['git_after']=git_identity()
  assert report['git_after']==identity,'normal author changed HEAD, original tree or Git index'
  report['runner_inputs_after']=runner_inputs()
  save(OUT/'RUNNER_AFTER.json',report['runner_inputs_after'])
  assert report['runner_inputs_after']==report['runner_inputs_before']
  report['generated_tree']=merkle(checked)
  report['source_files']=len(checked)
  report['source_bytes']=sum(row['bytes'] for row in checked.values())
  report['changed_from_input']=changed(before,checked)
  assert set(report['changed_from_input'])<=ALLOWED
  report['status']='PASS'
 except BaseException:
  report['status']='FAIL';report['exception']=traceback.format_exc()
  try:save(OUT/'AFTER_FAILURE.json',snapshot())
  except BaseException:report['failure_snapshot_exception']=traceback.format_exc()
  try:report['failure_output_pins']=retain_outputs('failure-outputs')
  except BaseException:report['failure_output_exception']=traceback.format_exc()
 finally:
  report['wall_ns']=time.monotonic_ns()-started
  save(OUT/'RESULT.json',report);print(json.dumps(report,sort_keys=True))
 return 0 if report['status']=='PASS' else 1

if __name__=='__main__':raise SystemExit(main())

