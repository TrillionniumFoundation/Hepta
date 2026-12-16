"""Private-header pipeline package pure-data controls; no installer, image, VM or Worker is invoked."""
from pathlib import Path
import hashlib, json, os, signal, stat, subprocess, sys, time, traceback
ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source'
OUT = ROOT / 'controls-attempt-001'
INPUTS = ROOT / 'INPUTS.json'
INPUTS_PIN = {"bytes":73067,"sha256":"25912ebcccc5746d9a8abe6f5070857e0545e0fce1a4dec2ecd6834ca77c199e","git_blob":"bc929ff9b44159b63527e8383fe6fe8010fe2b66"}
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
  'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def save(path,value):
 path.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
def stamp(s):
 return {'mode':stat.S_IMODE(s.st_mode),'inode':s.st_ino,'device':s.st_dev,
         'mtime_ns':s.st_mtime_ns,'ctime_ns':s.st_ctime_ns,'nlink':s.st_nlink}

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

def read_regular(path):
 before=path.lstat()
 assert stat.S_ISREG(before.st_mode) and before.st_nlink==1, str(path)
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as stream:
  opened=os.fstat(stream.fileno());raw=stream.read(67108865);after=os.fstat(stream.fileno())
 def identity(s):
  return {**stamp(s),'uid':s.st_uid,'gid':s.st_gid,'bytes_stat':s.st_size}
 assert identity(before)==identity(opened)==identity(after)==identity(path.lstat()),str(path)
 assert len(raw)==before.st_size and len(raw)<=67108864,str(path)
 return raw,{**pin(raw),**identity(before)}

def snapshot(expected):
 files,errors={},{}
 def walk_error(error):errors[str(error.filename)]=repr(error)
 actual=[]
 for directory,dirs,names in os.walk(SOURCE,followlinks=False,onerror=walk_error):
  for name in list(dirs):
   path=Path(directory)/name
   try:assert stat.S_ISDIR(path.lstat().st_mode),'source directory is not regular'
   except BaseException:errors[str(path)]=traceback.format_exc();dirs.remove(name)
  actual.extend((Path(directory)/name).relative_to(SOURCE).as_posix() for name in names)
 for name in sorted(set(actual)|set(expected)):
  try:
   raw,row=read_regular(SOURCE/name)
   assert row['uid']==os.geteuid(),name
   files[name]=row
   assert name in expected and {key:row[key] for key in ('bytes','sha256','git_blob','mode')}==expected[name],name
  except BaseException:errors[name]=traceback.format_exc()
 return {'files':files,'errors':errors}

def main():
 OUT.mkdir(exist_ok=False)
 result={'schema':'hepta.private-header-core-pipeline-package-data-controls.result.v1','status':'RUNNING',
  'executed_python_code_attested':False,'full_repository_checked':False,
  'product_qualification_inherited':False,'native_vm_worker_or_installer_executed':False,
  'python':sys.version,'process_limit_seconds':180,'cleanup_grace_seconds':[3,3]}
 started=time.monotonic_ns();before=None;fixed={};expected={}
 try:
  config_raw,config_row=read_regular(INPUTS)
  assert pin(config_raw)==INPUTS_PIN
  config=json.loads(config_raw);expected=config['expected_sources']
  assert config['expected_tests']==5 and config['process_timeout_seconds']==180
  result['source_base']=config['source_base'];result['source_scope']=config['source_scope'];result['source_candidate']=config['source_candidate'];result['source_tree']=config['source_tree']
  script=Path(__file__).resolve(strict=True);script_raw,script_row=read_regular(script)
  assert pin(script_raw)['sha256']==os.environ['HIA_PRIVATE_HEADER_PIPELINE_PACKAGE_DATA_OBSERVER_SHA256']
  tool=Path(sys.executable).resolve(strict=True);_,tool_row=read_regular(tool)
  fixed={'INPUTS':(INPUTS,config_row),'observer':(script,script_row),'interpreter':(tool,tool_row)}
  result['fixed_before']={key:{'path':str(path),**row} for key,(path,row) in fixed.items()}
  (OUT/'observer.py').write_bytes(script_raw);(OUT/'INPUTS.json').write_bytes(config_raw)
  before=snapshot(expected);save(OUT/'BEFORE.json',before)
  assert not before['errors']
  test_code="""import hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,sys.argv[2])
selector='tests.test_hia_private_header_core_pipeline_package_domain.PrivateHeaderCorePipelinePackageDomainDataTests'
suite=unittest.defaultTestLoader.loadTestsFromName(selector)
result=unittest.TextTestRunner(verbosity=2).run(suite)
value={'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'successful':result.wasSuccessful(),'selector':selector,'project_modules':{}}
for name in ("tests.test_hia_private_header_core_pipeline_package_domain","tests.test_hia_build_profile_current_package","tools.hia_current_core_pipeline_package_domain","tools.hia_current_core_package_domain","tools.hia_current_core_pipeline_native_profile","tools.hia_current_core_native_profile","tools.hia_build_profile_current_package","tools.hia_native_final_component_package","tools.hia_build_profile_package_relation","tools.hia_private_header_core_pipeline_package_domain","tools.hia_private_header_core_pipeline_native_profile"):
 module=sys.modules.get(name)
 if module is not None:
  path=Path(module.__file__).resolve();raw=path.read_bytes()
  value['project_modules'][name]={'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
Path(sys.argv[1]).write_text(json.dumps(value,indent=2,sort_keys=True)+'\\n')
raise SystemExit(0 if result.wasSuccessful() and result.testsRun==5 and not result.skipped else 1)
"""
  process=run('controls',[sys.executable,'-I','-B','-c',test_code,str(OUT/'TESTS.json'),str(SOURCE)],180)
  result['process']=process
  tests=json.loads((OUT/'TESTS.json').read_bytes());result['tests']=tests
  assert process['successful'],'original data-control process failed; streams retained'
  assert all(tests[k]==v for k,v in {'tests_run':5,'failures':0,'errors':0,'skipped':0,'successful':True}.items())
  expected_modules={"tests.test_hia_private_header_core_pipeline_package_domain":"tests/test_hia_private_header_core_pipeline_package_domain.py","tests.test_hia_build_profile_current_package":"tests/test_hia_build_profile_current_package.py","tools.hia_current_core_pipeline_package_domain":"tools/hia_current_core_pipeline_package_domain.py","tools.hia_current_core_package_domain":"tools/hia_current_core_package_domain.py","tools.hia_current_core_pipeline_native_profile":"tools/hia_current_core_pipeline_native_profile.py","tools.hia_current_core_native_profile":"tools/hia_current_core_native_profile.py","tools.hia_build_profile_current_package":"tools/hia_build_profile_current_package.py","tools.hia_native_final_component_package":"tools/hia_native_final_component_package.py","tools.hia_build_profile_package_relation":"tools/hia_build_profile_package_relation.py","tools.hia_private_header_core_pipeline_package_domain":"tools/hia_private_header_core_pipeline_package_domain.py","tools.hia_private_header_core_pipeline_native_profile":"tools/hia_private_header_core_pipeline_native_profile.py"}
  assert set(tests['project_modules'])==set(expected_modules)
  for name,relative in expected_modules.items():
   row=tests['project_modules'][name]
   assert row['path']==str(SOURCE/relative) and row['bytes']==expected[relative]['bytes'] and row['sha256']==expected[relative]['sha256']
  result['status']='PASS'
 except BaseException:
  result['status']='FAIL';result['exception']=traceback.format_exc()
 finally:
  try:
   after=snapshot(expected);save(OUT/'AFTER.json',after)
   result['source_unchanged']=before is not None and before==after and not after['errors']
   if not result['source_unchanged']:result['status']='FAIL'
  except BaseException:result['status']='FAIL';result['source_after_error']=traceback.format_exc()
  result['fixed_after']={};result['fixed_errors']={}
  for name,(path,old_row) in fixed.items():
   try:
    _,row=read_regular(path);result['fixed_after'][name]={'path':str(path),**row}
    assert row==old_row,name
   except BaseException:result['status']='FAIL';result['fixed_errors'][name]=traceback.format_exc()
  result['wall_ns']=time.monotonic_ns()-started
  save(OUT/'RESULT.json',result);print(json.dumps(result,sort_keys=True))
 return 0 if result['status']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
