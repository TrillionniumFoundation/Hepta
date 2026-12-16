from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time,traceback,re
TASK_ROOT=Path("/tmp/runtime-current-base-prepare-fix-001")
SOURCE=TASK_ROOT/"checkout"
OUT=TASK_ROOT/"source-controls-001"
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
 report={'schema':'hepta.current-base-prepare-caller-source-controls.v1','source_head':'ae7d172e194509b1a5e2dfe5dc20de14db4c236d','source_tree':'360c2b139b4aee811c7c70a15998734065d72410','status':'RUNNING','native_executed':False,'normal_preparation_executed':False,'old_methods':6,'new_methods':2,'python':sys.version,'python_executable':sys.executable}
 started=time.monotonic_ns()
 try:
  expected=json.loads((TASK_ROOT/'EXPECTED_FILES.json').read_text())
  before=capture('SOURCE_BEFORE.json')
  assert set(before)==set(expected) and len(before)==11353
  assert sum(row['bytes'] for row in before.values())==722507316
  for name,row in expected.items():assert {key:before[name][key] for key in ('bytes','git_blob','mode')}==row,name
  row=run('controls',[sys.executable,'-B','tools/run_hia_unittest_gate.py','tests.test_hia_reference_word_current_cold_profile.CurrentReferenceWordProfileTests'],180)
  report['call']=row
  after=capture('SOURCE_AFTER.json')
  report['changed_sources']=changed(before,after)
  assert not report['changed_sources']
  report['source_files']=len(after)
  report['source_bytes']=sum(row['bytes'] for row in after.values())
  stderr=(OUT/'controls/stderr').read_bytes()
  counts=re.findall(rb'^Ran ([0-9]+) tests? in ',stderr,re.M)
  assert row['successful'] and counts==[b'8'],(row,counts)
  assert re.search(rb'\nOK\r?\n?\Z',stderr)
  report['tests']={'run':8,'skip':0,'old':6,'new':2,'stderr':pin(stderr)}
  report['status']='PASS'
 except BaseException:
  report['status']='FAIL';report['exception']=traceback.format_exc()
 finally:
  report['wall_ns']=time.monotonic_ns()-started
  save(OUT/'RESULT.json',report)
  print(json.dumps(report,sort_keys=True))
 return 0 if report['status']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())
