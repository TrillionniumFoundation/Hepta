from pathlib import Path
import hashlib,json,os,signal,stat,subprocess,sys,time,traceback,re,gzip,platform
TASK_ROOT=Path(os.environ["GITHUB_WORKSPACE"])/"task"
SOURCE=TASK_ROOT/"source"
OUT=TASK_ROOT/"original"
PERSIST=Path(os.environ["GITHUB_WORKSPACE"])/"retained"
SOURCE_HEAD="57ce1592af7da83a89a25a061f777b1f69846645"
SOURCE_TREE="e46821ad88f33040c68e2ba4b1b37f2474d0246e"
SOURCE_COUNT=11419
SOURCE_BYTES=725679522
EXPECTED_PIN={"bytes":1838955,"sha256":"fe52402555302f0c52826abf61d815befda2118f3fabc37abd52981f9a9816c4","git_blob":"fd92a49d4ff079f6af6903850726eb93d6c7fd8c"}
STAGES=("helpers","report","execution_observation","core_lowering","core_emitter","byte_wrapper","machine_object","profile","identity","read","readonly","native","evaluate_replay","evaluate_intake","evaluate_full","entry","service_slot_lease")
RELEASE="examples/hia_bootstrap/release_stage_job_control_v1.hiastd"
RECIPES=tuple("examples/hia_bootstrap/worker_install_"+kind+".hiastd" for kind in STAGES)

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


def source_tree(files):
 directories={}
 for name,row in files.items():
  parts=name.split("/")
  for index in range(len(parts)):directories.setdefault("/".join(parts[:index]),{})
  directories["/".join(parts[:-1])][parts[-1]]=("100755" if row["mode"] & 0o111 else "100644",row["git_blob"],False)
 for directory in sorted(directories,key=lambda x:(x.count("/"),len(x)),reverse=True):
  data=b""
  for name,(mode,digest,is_dir) in sorted(directories[directory].items(),key=lambda x:(x[0]+("/" if x[1][2] else "")).encode()):
   data+=mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(digest)
  digest=hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).hexdigest()
  if directory:
   parts=directory.split("/");directories["/".join(parts[:-1])][parts[-1]]=("40000",digest,True)
  else:return digest

def git_identity():
 results=[]
 for command in (["git","rev-parse","HEAD"],["git","rev-parse","HEAD^{tree}"]):
  process=subprocess.run(command,cwd=SOURCE,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=True)
  assert not process.stderr
  results.append(process.stdout.decode("ascii").strip())
 return {"head":results[0],"tree":results[1]}

def retain(relative):
 path=OUT/relative;raw=path.read_bytes()
 target=PERSIST/(relative+".gz");target.parent.mkdir(parents=True,exist_ok=True)
 compressed=gzip.compress(raw,compresslevel=6,mtime=0)
 if target.exists():assert gzip.decompress(target.read_bytes())==raw,relative
 else:
  temporary=target.with_name(target.name+".tmp")
  with temporary.open("xb") as stream:
   stream.write(compressed);stream.flush();os.fsync(stream.fileno())
  assert gzip.decompress(temporary.read_bytes())==raw
  os.replace(temporary,target)
  descriptor=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(descriptor)
  finally:os.close(descriptor)
 assert gzip.decompress(target.read_bytes())==raw
 return {"path":relative,**pin(raw),"retained_compressed":pin(target.read_bytes())}

def durable_capture(name):
 files=capture(name);retain(name);return files

def differences(before,after,allowed):
 delta=changed(before,after)
 assert set(before)==set(after),"source file set differs"
 assert set(delta)<=set(allowed),delta
 for name in allowed:
  assert name in before and name in after
  assert before[name]["mode"]==after[name]["mode"]
 return {"physical_changed":delta,"bytes_changed":sorted(name for name in before if any(before[name][key]!=after[name][key] for key in ("bytes","sha256","git_blob")))}

def save_outputs(names,observed):
 result=[]
 for name in names:
  path=SOURCE/name;before=path.lstat();raw=path.read_bytes();after=path.lstat()
  assert stamp(before)==stamp(after)
  assert {**pin(raw),**stamp(before)}==observed[name],name
  target=OUT/"generated"/name;target.parent.mkdir(parents=True,exist_ok=True)
  with target.open("xb") as stream:stream.write(raw)
  assert target.read_bytes()==raw
  retained=retain("generated/"+name)
  result.append({"source_path":name,"mode":stat.S_IMODE(before.st_mode),**pin(raw),"retained":retained})
 return result

def main():
 OUT.mkdir(exist_ok=False);PERSIST.mkdir(parents=True,exist_ok=False)
 report={"schema":"hepta.hia.joint-worker-entry-normal-generation-controls.v1","status":"RUNNING","source_head":SOURCE_HEAD,"source_tree":SOURCE_TREE,"source_view":"complete independent tracked source checkout","normal_writer_calls":[],"calls":[],"actual_outputs":[],"native_product_executed":False,"installed_fixture_executed":False,"whole_worker_qualified":False,"normal_fixed_template_binutils_possible":True,"historical_methods_scoped_to_complete_retained_sources":5,"original_test_methods":31,"current_domain_added_methods":3,"expected_test_methods":34,"original_65815_maps_recovered":False,"prior_local_product_calls":0,"prior_local_materialization_terminal":"FULL_SOURCE_MATERIALIZED_AND_CHECKED","python":sys.version,"python_executable":sys.executable,"platform":platform.platform(),"clock_ticks_per_second":os.sysconf("SC_CLK_TCK"),"affinity":sorted(os.sched_getaffinity(0)),"retained_files":[],"github_run_id":os.environ.get("GITHUB_RUN_ID"),"github_run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"github_sha":os.environ.get("GITHUB_SHA")}
 started=time.monotonic_ns();before=None;last=None
 try:
  assert os.statvfs(PERSIST).f_bavail*os.statvfs(PERSIST).f_frsize>=16*1024*1024,"retained output space below 16 MiB"
  raw=Path(__file__).with_name("EXPECTED_FILES.json").read_bytes();assert pin(raw)==EXPECTED_PIN
  expected=json.loads(raw)
  report["git_before"]=git_identity()
  assert report["git_before"]=={"head":SOURCE_HEAD,"tree":SOURCE_TREE}
  before=durable_capture("SOURCE_BEFORE.json")
  assert len(before)==SOURCE_COUNT and sum(row["bytes"] for row in before.values())==SOURCE_BYTES
  assert set(before)==set(expected)
  for name,row in expected.items():
   assert {key:before[name][key] for key in ("bytes","git_blob","mode")}==row,name
  assert source_tree(before)==SOURCE_TREE
  last=before
  commands=(
   ("release-writer",[sys.executable,"-B","-m","tools.generate_hia_job_control_v1_release","--source",str(SOURCE)],(RELEASE,),"SOURCE_AFTER_RELEASE.json"),
   ("worker-writer",[sys.executable,"-B","-m","tools.generate_hia_worker_install_recipes","--native-source-authority",str(SOURCE/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json")],RECIPES,"SOURCE_AFTER_WORKER.json"),
   ("controls",[sys.executable,"-B","tools/run_hia_unittest_gate.py","tests.test_hia_job_control_v1_release"],(),"SOURCE_AFTER_CONTROLS.json"),
  )
  for label,argv,allowed,map_name in commands:
   row=run(label,argv,180);report["calls"].append({"label":label,**row})
   if label!="controls":report["normal_writer_calls"].append(label)
   for name in ("stdout","stderr","RESULT.json"):retain(label+"/"+name)
   observed=durable_capture(map_name)
   report["calls"][-1]["source_difference"]=differences(last,observed,allowed);last=observed
   report["actual_outputs"].extend(save_outputs(allowed,observed))
   assert row["successful"],label
   if label=="controls":
    stderr=(OUT/"controls/stderr").read_bytes()
    counts=re.findall(rb"^Ran ([0-9]+) tests? in ",stderr,re.M)
    assert counts==[b"34"] and re.search(rb"\nOK\r?\n?\Z",stderr),counts
    report["tests"]={"run":34,"skip":0,"stderr":pin(stderr),"retained_scope_methods":5}
  report["git_after"]=git_identity();assert report["git_after"]==report["git_before"]
  report["actual_output_tree"]=source_tree(last)
  report["source_files"]=len(last);report["source_bytes"]=sum(row["bytes"] for row in last.values())
  report["complete_source_difference"]=differences(before,last,(RELEASE,)+RECIPES)
  report["status"]="PASS"
 except BaseException:
  report["status"]="FAIL";report["exception"]=traceback.format_exc()
 finally:
  try:
   final=capture("SOURCE_FINAL.json")
   if before is not None:report["final_source_difference"]=differences(before,final,(RELEASE,)+RECIPES)
   report["final_source_tree"]=source_tree(final)
  except BaseException:
   report["status"]="FAIL";report["postflight_exception"]=traceback.format_exc()
  for path in sorted(OUT.rglob("*")):
   if path.is_file() and path!=OUT/"RESULT.json":
    try:report["retained_files"].append(retain(path.relative_to(OUT).as_posix()))
    except BaseException:
     report["status"]="FAIL";report.setdefault("custody_errors",[]).append({"path":path.relative_to(OUT).as_posix(),"error":traceback.format_exc()})
  report["wall_ns"]=time.monotonic_ns()-started;save(OUT/"RESULT.json",report)
  try:retained_result=retain("RESULT.json")
  except BaseException:
   report["status"]="FAIL";report["result_retention_exception"]=traceback.format_exc()
   save(OUT/"RESULT.json",report);retained_result=None
  print(json.dumps({"result":report,"retained_result":retained_result},sort_keys=True))
 return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":raise SystemExit(main())
