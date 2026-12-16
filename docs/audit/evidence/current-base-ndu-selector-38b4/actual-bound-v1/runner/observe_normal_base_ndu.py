"""Observe the explicitly bound current-base NDU package writer and its eight controls."""
from pathlib import Path
import hashlib, json, os, signal, stat, subprocess, sys, time, traceback

ROOT = Path(os.environ['HIA_PACKAGE_OBSERVATION_ROOT']).absolute()
SOURCE = Path(os.environ['HIA_PACKAGE_SOURCE']).absolute()
REPO = SOURCE
HEAD = "5a624b9a50498f0cab64b102f21e18c034012fb7"
TREE = "d907038a8da49694e9ea4b1512e23c5765739827"
SOURCE_FILES = 11353
SOURCE_BYTES = 722503442
OUT = ROOT / 'normal-base-ndu-001'
GENERATED = {'examples/hia_bootstrap/ndu_package_members.hepta'}
TEST_CLASS = 'tests.test_hia_current_base_ndu_profile.CurrentBaseNduProfileSourceTests'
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

def main():
 assert type(HEAD) is str and len(HEAD)==40 and type(TREE) is str and len(TREE)==40, 'unbound source'
 assert type(SOURCE_FILES) is int and SOURCE_FILES>0 and type(SOURCE_BYTES) is int and SOURCE_BYTES>0, 'unbound source extent'
 OUT.mkdir(exist_ok=False)
 report={'schema':'hepta.current-base-ndu-package-author-observation.v1',
  'source_input':HEAD,'source_tree':TREE,'native_vm_install_or_worker_executed':False,
  'python':sys.version,'stages':{},'status':'RUNNING'}
 started=time.monotonic_ns()
 try:
  actual=subprocess.run(['git','rev-parse','HEAD','HEAD^{tree}'],cwd=SOURCE,
    capture_output=True,text=True,check=True,timeout=15).stdout.splitlines()
  assert actual==[HEAD,TREE],actual
  before=capture('BEFORE.json')
  expected=json.loads((ROOT/'INPUT_TREE.json').read_text())['entries']
  assert set(before)=={r['path'] for r in expected}
  for row in expected:
   real=before[row['path']]
   assert (real['git_blob'],real['bytes'],real['mode'])==(row['sha'],row['size'],int(row['mode'][-3:],8)),row['path']
  report['source_input_files']=len(before)
  report['source_input_bytes']=sum(row['bytes'] for row in before.values())
  assert len(before)==SOURCE_FILES and report['source_input_bytes']==SOURCE_BYTES
  command=[sys.executable,'-B','-m','tools.hia_current_base_ndu_profile',
    '--profile','current-base-ndu-v1']
  row=run('generate',command,120);report['stages']['generate']=row
  after=capture('AFTER_GENERATE.json')
  report['changed_after_generation']=changed(before,after)
  if not row['successful']:raise AssertionError('normal author failed; original output retained')
  assert set(report['changed_after_generation'])==GENERATED,report['changed_after_generation']
  assert set(after)==set(before)
  assert not set(before)-set(after)
  for name in GENERATED:
   assert after[name]['mode']==0o644 and after[name]['nlink']==1,name
   path=OUT/'outputs'/name;path.parent.mkdir(parents=True,exist_ok=True)
   path.write_bytes((SOURCE/name).read_bytes());path.chmod(0o644)
  report['generated_outputs']={name:pin((SOURCE/name).read_bytes()) for name in sorted(GENERATED)}
  row=run('check',command+['--check'],120);report['stages']['check']=row
  checked=capture('AFTER_CHECK.json')
  report['check_changes']=changed(after,checked)
  assert row['successful'] and not report['check_changes']
  row=run('controls',[sys.executable,'-B','tools/run_hia_unittest_gate.py',TEST_CLASS],180)
  report['stages']['controls']=row
  final=capture('AFTER_CONTROLS.json')
  report['control_changes']=changed(checked,final)
  assert row['successful'] and not report['control_changes']
  control_stderr=(OUT/'controls'/'stderr').read_bytes()
  import re
  counts=re.findall(rb'^Ran ([0-9]+) tests? in ',control_stderr,re.MULTILINE)
  assert counts==[b'8'],counts
  report['tests']={'tests_run':8,'successful_gate':True,'skipped':0,
                   'selector':TEST_CLASS,'count_source':'original unittest stderr; original gate refuses every anomaly',
                   'stderr':pin(control_stderr)}
  save(OUT/'TESTS.json',report['tests'])
  report['status']='PASS'
 except BaseException:
  report['status']='FAIL';report['exception']=traceback.format_exc()
  try:save(OUT/'AFTER_FAILURE.json',snapshot())
  except BaseException:report['failure_snapshot_exception']=traceback.format_exc()
  report['failure_output_captures']={}
  for name in sorted(GENERATED):
   try:
    path=SOURCE/name;first=path.lstat()
    assert stat.S_ISREG(first.st_mode) and first.st_nlink==1,name
    raw=path.read_bytes();last=path.lstat()
    assert stamp(first)==stamp(last) and len(raw)==first.st_size,name
    target=OUT/'failure_outputs'/name;target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(raw)
    assert target.read_bytes()==raw,name
    report['failure_output_captures'][name]={'status':'CAPTURED_FAILED_ATTEMPT_OUTPUT',**pin(raw)}
   except BaseException:
    report['failure_output_captures'][name]={'status':'UNAVAILABLE','error':traceback.format_exc()}
 finally:
  report['wall_ns']=time.monotonic_ns()-started
  save(OUT/'RESULT.json',report);print(json.dumps(report,sort_keys=True))
 return 0 if report['status']=='PASS' else 1

if __name__=='__main__':raise SystemExit(main())
