"""Observe the normal package author/check and explicit eight source controls."""
from pathlib import Path
import hashlib, json, os, signal, stat, subprocess, sys, time, traceback

ROOT = Path(os.environ['HIA_CORE_PACKAGE_NORMAL_OBSERVATION_ROOT']).absolute()
SOURCE = Path(os.environ['HIA_CORE_PACKAGE_NORMAL_SOURCE']).absolute()
REPO = SOURCE
HEAD = '8c4f0effd15ee02a3a351c11e744e8bdc742f444'
TREE = '7bfac5fcf7081a3601786081c87142201dd0f39c'
SOURCE_COUNT = 11479
SOURCE_BYTES = 714431543
OUT = ROOT / 'normal-author-001'
INDEX = ROOT / 'input-recovery-001' / 'INPUT_TREE.json'
INDEX_PIN = {'bytes': 1630340, 'sha256': '0646677ac46b304c7a039d07fce79d37f5c273ccca6ada8624afba6e5d7f8ec7', 'git_blob': 'd8a24578ab0bdb971700a637094b7853285108dd'}
GENERATED = {
 'tools/hia_build_profile_current_package.py',
 'tests/fixtures/hia_build_profile_current_package_v1.json',
 'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz',
}
NEW_FILES = GENERATED - {'tools/hia_build_profile_current_package.py'}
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
 OUT.mkdir(exist_ok=False)
 report={'schema':'hepta.native-budgeted-core-pipeline-package-normal-author.v1',
  'source_input':HEAD,'source_tree':TREE,'native_vm_install_or_worker_executed':False,
  'python':sys.version,'stages':{},'status':'RUNNING',
  'qualification_inherited':False,'executed_python_code_attested':False,
  'method_selector':'tests.test_hia_native_budgeted_core_pipeline_package_domain.NativeBudgetedCorePipelinePackageSourceTests'}
 started=time.monotonic_ns();observer_before=None;index_before=None
 try:
  script=Path(__file__).resolve(strict=True);own_stat=script.lstat();own_raw=script.read_bytes()
  assert stamp(own_stat)==stamp(script.lstat())
  assert hashlib.sha256(own_raw).hexdigest()==os.environ['HIA_CORE_PACKAGE_NORMAL_OBSERVER_SHA256']
  observer_before={**pin(own_raw),**stamp(own_stat)}
  report['observer_before']=observer_before
  (OUT/'observer.py').write_bytes(own_raw)
  index_path=INDEX;index_stat=index_path.lstat();index_raw=index_path.read_bytes()
  assert stat.S_ISREG(index_stat.st_mode) and index_stat.st_nlink==1
  assert stamp(index_stat)==stamp(index_path.lstat()) and pin(index_raw)==INDEX_PIN
  index_before={**pin(index_raw),**stamp(index_stat)}
  report['index_before']=index_before
  (OUT/'INPUT_TREE.json').write_bytes(index_raw)
  actual=subprocess.run(['git','rev-parse','HEAD','HEAD^{tree}'],cwd=SOURCE,
    capture_output=True,text=True,check=True,timeout=15).stdout.splitlines()
  assert actual==[HEAD,TREE],actual
  before=capture('BEFORE.json')
  expected=json.loads(index_raw)['entries']
  assert set(before)=={r['path'] for r in expected}
  for row in expected:
   real=before[row['path']]
   assert (real['git_blob'],real['bytes'],real['mode'])==(row['sha'],row['size'],int(row['mode'][-3:],8)),row['path']
  assert len(before)==SOURCE_COUNT and sum(row['bytes'] for row in before.values())==SOURCE_BYTES
  report['source_input_files']=len(before)
  module='tools.generate_hia_build_profile_current_package'
  args=[module,'--root',str(SOURCE),'--object-repository',str(REPO),'--input-commit',HEAD]
  def command(extra):
   code="import sys,runpy;sys.path.insert(0,"+repr(str(SOURCE))+");sys.argv="+repr(args+extra)+";runpy.run_module("+repr(module)+",run_name='__main__')"
   return [sys.executable,'-I','-B','-c',code]
  row=run('generate',command([]),180);report['stages']['generate']=row
  after=capture('AFTER_GENERATE.json')
  report['changed_after_generation']=changed(before,after)
  report['generated_outputs']={}
  for name in sorted(GENERATED):
   if name in after:
    raw=(SOURCE/name).read_bytes()
    assert pin(raw)=={key:after[name][key] for key in ('bytes','sha256','git_blob')},name
    path=OUT/'outputs'/name;path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(raw);path.chmod(0o644)
    assert path.read_bytes()==raw
    report['generated_outputs'][name]=pin(raw)
  assert row['successful'],'normal package author failed; original streams and partial outputs retained'
  assert set(report['changed_after_generation'])==GENERATED,report['changed_after_generation']
  assert set(after)==set(before)|NEW_FILES and len(after)==SOURCE_COUNT+2
  for name in GENERATED:
   assert after[name]['mode']==0o644 and after[name]['nlink']==1,name
  report['normal_author']=json.loads((OUT/'generate/stdout').read_bytes())
  assert report['normal_author']['source_input']=={'head':HEAD,'tree':TREE}
  assert report['normal_author']['outputs']=={
    name:{key:value[key] for key in ('bytes','sha256')}
    for name,value in report['generated_outputs'].items()}
  row=run('check',command(['--check']),180);report['stages']['check']=row
  checked=capture('AFTER_CHECK.json')
  report['check_changes']=changed(after,checked)
  assert row['successful'] and not report['check_changes']
  test_code="""import json,sys,unittest
from pathlib import Path
sys.path.insert(0,sys.argv[2])
suite=unittest.defaultTestLoader.loadTestsFromName('tests.test_hia_native_budgeted_core_pipeline_package_domain.NativeBudgetedCorePipelinePackageSourceTests')
result=unittest.TextTestRunner(verbosity=2).run(suite)
value={'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'successful':result.wasSuccessful()}
Path(sys.argv[1]).write_text(json.dumps(value,indent=2)+'\\n')
raise SystemExit(0 if result.wasSuccessful() and result.testsRun==8 and not result.skipped else 1)
"""
  row=run('controls',[sys.executable,'-I','-B','-c',test_code,str(OUT/'TESTS.json'),str(SOURCE)],180)
  report['stages']['controls']=row
  final=capture('AFTER_CONTROLS.json')
  report['control_changes']=changed(checked,final)
  report['tests']=json.loads((OUT/'TESTS.json').read_text())
  assert row['successful'] and not report['control_changes']
  assert report['tests']=={'tests_run':8,'failures':0,'errors':0,'skipped':0,'successful':True}
  report['status']='PASS'
 except BaseException:
  report['status']='FAIL';report['exception']=traceback.format_exc()
  try:save(OUT/'AFTER_FAILURE.json',snapshot())
  except BaseException:report['failure_snapshot_exception']=traceback.format_exc()
 finally:
  if index_before is not None:
   try:
    index_stat=index_path.lstat();index_raw=index_path.read_bytes()
    assert stamp(index_stat)==stamp(index_path.lstat())
    report['index_after']={**pin(index_raw),**stamp(index_stat)}
    assert report['index_after']==index_before
   except BaseException:
    report['status']='FAIL';report['index_after_error']=traceback.format_exc()
  if observer_before is not None:
   try:
    own_stat=script.lstat();own_raw=script.read_bytes()
    assert stamp(own_stat)==stamp(script.lstat())
    report['observer_after']={**pin(own_raw),**stamp(own_stat)}
    assert report['observer_after']==observer_before
   except BaseException:
    report['status']='FAIL';report['observer_after_error']=traceback.format_exc()
  report['wall_ns']=time.monotonic_ns()-started
  save(OUT/'RESULT.json',report);print(json.dumps(report,sort_keys=True))
 return 0 if report['status']=='PASS' else 1

if __name__=='__main__':raise SystemExit(main())
