from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time,traceback,platform
SOURCE=Path("/tmp/runtime-ledger-bind-source-001/source")
OUT=Path("/tmp/runtime-ledger-bind-source-001/controls-001")
EXPECTED={"tests/test_hia_worker_release_subject.py":{"bytes":24480,"sha256":"b1889fbfdfc2c4722d11c5379e252ad47be72747d725979f6ab6061cfe44a8e1","git_blob":"1c561b424dc7009718b33e2d1835d3e8c2e0dc54"},"tools/hia_installed_release_ledger_helper.py":{"bytes":13274,"sha256":"002304ea9b1175c209bba5efcb90594563da84f7615d6aaece7976443bb5583b","git_blob":"c440ff32a2e40cd71feedbc1fea17b3f221c2152"},"tools/hia_worker_release_subject.py":{"bytes":23811,"sha256":"7421919e2a4871bc57730504b85ad299d33b9e7a715817c20be53f7fa86d77f9","git_blob":"f61d660dcfd4fd6599660bbdfbc7dbb04c361188"},"tools/bind_hia_installed_worker_provider.py":{"bytes":20419,"sha256":"31bc943c314b1243642a08e7f5f47fb6e5462acaf803e96702ad9d41d3ef86e4","git_blob":"e27e2b705bacede13458731a30fb4468e84d4cef"}}
RUN_CODE="import importlib.util,sys,unittest,subprocess\nsys.path.insert(0,\"/tmp/runtime-ledger-bind-source-001/source\")\ncalls=[]\ndef forbidden(*args,**kwargs):\n calls.append(\"subprocess\")\n raise AssertionError(\"native/subprocess is forbidden in these data controls\")\nsubprocess.Popen=forbidden\nspec=importlib.util.spec_from_file_location(\"release_data_controls\",\"/tmp/runtime-ledger-bind-source-001/source/tests/test_hia_worker_release_subject.py\")\nmodule=importlib.util.module_from_spec(spec)\nsys.modules[spec.name]=module\nspec.loader.exec_module(module)\nsuite=unittest.defaultTestLoader.loadTestsFromModule(module)\nresult=unittest.TextTestRunner(verbosity=2).run(suite)\nif calls: raise AssertionError(\"data controls attempted a subprocess\")\nraise SystemExit(0 if result.wasSuccessful() and result.testsRun==21 and not result.skipped else 1)\n"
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

def snapshot():
 rows={}
 for name in sorted(EXPECTED):
  path=SOURCE/name
  info=path.lstat()
  if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
   raise AssertionError("source must be one ordinary file: "+name)
  raw=path.read_bytes()
  if pin(raw)!=EXPECTED[name] or stamp(path.lstat())!=stamp(info):
   raise AssertionError("source pin or physical identity changed: "+name)
  rows[name]={"pin":pin(raw),"stat":stamp(info)}
 actual={path.relative_to(SOURCE).as_posix() for path in SOURCE.rglob("*") if path.is_file()}
 if actual!=set(EXPECTED):raise AssertionError("unexpected source input")
 return rows
def main():
 OUT.mkdir(mode=0o700)
 before=snapshot();save(OUT/"SOURCE_BEFORE.json",before)
 report={"status":"STARTED","kind":"targeted pure Python data/source controls","input_files":4,
  "product_or_native_executed":False,"installed_fixture_executed":False,
  "full_hepta_checkout_qualified":False,"hepta_candidate_base":"a8c6883f7411e1854890e3dea0d6655c03b67a22",
  "python":{"executable":sys.executable,"version":sys.version},"platform":platform.platform()}
 save(OUT/"RESULT.json",report)
 try:
  row=run("controls",[sys.executable,"-I","-S","-B","-c",RUN_CODE],180)
  report["call"]=row
  after=snapshot();save(OUT/"SOURCE_AFTER.json",after)
  if before!=after:raise AssertionError("input physical map changed")
  stderr=(OUT/"controls/stderr").read_text()
  if not row["successful"] or "Ran 21 tests" not in stderr or not stderr.rstrip().endswith("OK"):
   raise AssertionError("targeted controls did not all pass")
  report.update(status="PASS",methods=21,skip=0,complete_source_map_unchanged=True)
 except BaseException:
  report.update(status="FAIL",error=traceback.format_exc());raise
 finally:save(OUT/"RESULT.json",report)
 print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
