from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time,traceback,platform
SOURCE=Path("/tmp/runtime-installed12-source-audit-001/typed-catalog-candidate")
OUT=Path("/tmp/runtime-installed12-source-audit-001/typed-catalog-controls-001")
EXPECTED=json.loads("{\"tests/hia_native_helper_mcp_integration.py\":{\"bytes\":466051,\"sha256\":\"d5c053612a3337cfedf1c26ae5885efab76ed39fc16e576276d9dba50b56abb7\",\"git_blob\":\"3db964cdc7ce74ba1873709f83316c9aa8de67d3\"},\"tests/test_hia_native_helper_mcp_integration.py\":{\"bytes\":229196,\"sha256\":\"b859b2ee3002accd452c57dd39ef76fecf7617e62b370ef0e6d6bfdd7ead1344\",\"git_blob\":\"8f75344aa979dba1eefa8957bb38a6234a3a143f\"},\"src/mcp/hia_tool_catalog.json\":{\"bytes\":349720,\"sha256\":\"4347678d9b2987a0f78556fa63d9a9f4a6a4440cbb3e73fb5305a29636bd93c9\",\"git_blob\":\"76282e95b80f694d7392c959afd9f687c21f2310\"},\"src/mcp/hia_tool_catalog_retained_ecba_v1.json\":{\"bytes\":330970,\"sha256\":\"ecbaecaa9cf622ce7a0c3513a8da9861998176f55c9c45a6bb82b7ff9c22cf29\",\"git_blob\":\"3a3d4f3100a3a4d1091f7af806da1049e5ccb18a\"}}")
METHODS=["test_context_refusals_precede_immutable_build_readback_with_original_budget","test_context_budget_or_result_cannot_substitute_for_exact_profile_refusal","test_both_frozen_catalog_domains_preserve_the_original_typed_schedule","test_catalog_shape_cannot_pass_by_matching_only_count_and_rebound_digest","test_correct_tool_domain_does_not_replace_the_original_catalog_digest"]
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
  "full_runtime_checkout_qualified":False,"runtime_candidate_base":"618f73e079ac0e3bb44f7c2ab399ad6949688cdc",
  "python":{"executable":sys.executable,"version":sys.version},"platform":platform.platform()}
 save(OUT/"RESULT.json",report)
 try:
  row=run("controls",[sys.executable,"-I","-B",str(SOURCE/"tests/test_hia_native_helper_mcp_integration.py"),
   *["TypedWorkspaceMcpSourceControls."+name for name in METHODS],"-v"],180)
  report["call"]=row
  after=snapshot();save(OUT/"SOURCE_AFTER.json",after)
  if before!=after:raise AssertionError("input physical map changed")
  stderr=(OUT/"controls/stderr").read_text()
  if not row["successful"] or "Ran 5 tests" not in stderr or not stderr.rstrip().endswith("OK"):
   raise AssertionError("targeted controls did not all pass")
  report.update(status="PASS",methods=5,skip=0,complete_source_map_unchanged=True)
 except BaseException:
  report.update(status="FAIL",error=traceback.format_exc());raise
 finally:save(OUT/"RESULT.json",report)
 print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
