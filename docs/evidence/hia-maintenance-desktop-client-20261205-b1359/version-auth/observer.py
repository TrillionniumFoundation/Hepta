"""Observe the already verified official client after the closed preparation failure."""
from hashlib import sha1, sha256
import json,os,resource,signal,stat,sys,time,traceback,types
from pathlib import Path
SOURCE=Path("/tmp/hia-maintenance-codex-01592-desktop-20261205-b1359-v1")
ROOT=Path("/tmp/hia-maintenance-codex-01592-desktop-observation-20261205-b1359-v1")
CLIENT_SHA="1748767b230ebfc3d4ab7e4e254920d0c0ad9691fd8c11f190e7d44511a4a92e"
OWNER_SHA="36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
PREVIOUS_RECEIPT_SHA="c927e6b54339b7adcb1b2e43d0cdea6439291267fa2b265c48f4d4e75ea47722"
started=time.monotonic_ns()
report={"schema":"hepta.exact-codex-desktop-observation.v1","passed":False,
 "original_preparation_job":"1a243be9e49-e37d-c8c1","original_preparation_status":"FAILED",
 "model_requests":0,"maintenance_cells":0,"credential_copies":0,"authentication_mutations":0,
 "study_provider_profile_executed":False,"observations":[]}
root_owned=False
def need(x,m):
 if not x:raise ValueError(m)
def pin(raw):
 return {"bytes":len(raw),"sha256":sha256(raw).hexdigest(),
  "git_blob":sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,str(s.st_mtime_ns),str(s.st_ctime_ns)]
def read(path,maximum,mode=None):
 need(path.is_absolute(),"absolute path required")
 for parent in reversed(path.parents):
  need(stat.S_ISDIR(parent.lstat().st_mode),"symlink or non-directory ancestor")
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  before=os.fstat(fd)
  need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=maximum,"regular fixed bounded input")
  if mode is not None:need(stat.S_IMODE(before.st_mode)==mode,"input mode differs")
  chunks=[];count=0
  while True:
   chunk=os.read(fd,1<<20)
   if not chunk:break
   chunks.append(chunk);count+=len(chunk)
   need(count<=maximum,"input bound exceeded")
  raw=b"".join(chunks)
  need(stamp(before)==stamp(os.fstat(fd))==stamp(path.lstat()),"input physical identity changed")
  return raw,stamp(before)
 finally:os.close(fd)
def create(path,raw):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,0o400)
 try:
  view=memoryview(raw)
  while view:
   count=os.write(fd,view);need(count>0,"short metadata write");view=view[count:]
  os.fsync(fd)
 finally:os.close(fd)
PROBE=r'''
import json,subprocess,sys,time
from hashlib import sha256
binary,kind=sys.argv[1:]
started=time.monotonic_ns()
argv=[binary,"--version"] if kind=="version" else [binary,"login","status"]
result=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
raw=result.stdout+b"\n"+result.stderr
out={"kind":kind,"returncode":result.returncode,"elapsed_ns":str(time.monotonic_ns()-started),
     "raw_output_bytes":len(raw),"raw_output_sha256":sha256(raw).hexdigest(),"model_requests":0}
if kind=="version":
 out["version"]=result.stdout.decode("ascii").strip()
 out["stderr_empty"]=result.stderr==b""
else:
 # Normal client owns authentication access. No raw login output is retained.
 lowered=raw.lower()
 if result.returncode==0 and b"logged in using chatgpt" in lowered:state="chatgpt"
 elif result.returncode==0 and b"api key" in lowered:state="api_key"
 elif result.returncode!=0 and (b"not logged in" in lowered or b"not authenticated" in lowered):state="not_authenticated"
 else:state="unrecognized"
 out["normal_login_kind"]=state
 out["raw_auth_output_retained"]=False
print(json.dumps(out,sort_keys=True),flush=True)
'''
def main():
 global root_owned
 os.umask(0o077)
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(45,45))
 signal.signal(signal.SIGALRM,lambda a,b:(_ for _ in ()).throw(TimeoutError("observation deadline")))
 signal.alarm(120)
 original_raw,original_stamp=read(SOURCE/"version/owner.json",16384)
 need(pin(original_raw)["sha256"]==PREVIOUS_RECEIPT_SHA,"original closed receipt differs")
 original=json.loads(original_raw);cleanup=original["cleanup"]
 need(original["status"]=="QUALIFICATION_INTERRUPTED" and cleanup["complete"] and
  cleanup["observed_echild"] and cleanup["leader_reaped"] and not cleanup["remaining_direct_children"]
  and not cleanup["errors"] and not cleanup["deadline_exceeded"],"previous original owner remains unclosed")
 report["previous_original_receipt"]={"pin":pin(original_raw),"physical":original_stamp,"raw":original_raw.decode()}
 preparation,preparation_stamp=read(SOURCE/"PREPARATION.json",16384,0o400)
 previous=json.loads(preparation)
 need(previous["passed"] is False and previous["error"]["type"]=="TimeoutError" and
  previous["official_wheel"]["sha256"]=="0e33d45dc6f5dcdae3e1d6432fd85a4dfe38b26bd080b6b14c60daad120c4769",
  "original failed preparation evidence differs")
 report["original_preparation"]={"pin":pin(preparation),"physical":preparation_stamp}
 binary=SOURCE/"codex";raw,binary_stamp=read(binary,286754152,0o500);binary_pin=pin(raw)
 need(binary_pin["bytes"]==286754152 and binary_pin["sha256"]==CLIENT_SHA and
  raw[:6]==b"\x7fELF\x02\x01" and int.from_bytes(raw[18:20],"little")==62,"exact official client differs")
 del raw
 report["client"]={"path":str(binary),"pin":binary_pin,"physical":binary_stamp}
 owner_path=SOURCE/"original-owner.py";owner_raw,owner_stamp=read(owner_path,17601,0o400)
 need(pin(owner_raw)["sha256"]==OWNER_SHA,"original owner differs")
 module=types.ModuleType("_original_official_client_owner")
 module.__file__=str(owner_path);sys.modules[module.__name__]=module
 exec(compile(owner_raw,str(owner_path),"exec"),module.__dict__)
 ROOT.mkdir(mode=0o700);root_owned=True
 need(ROOT.resolve(strict=True)==ROOT,"canonical owned output required")
 environment={k:os.environ[k] for k in ("PATH","HOME","CODEX_HOME","LANG","LC_ALL","XDG_CONFIG_HOME","TMPDIR") if k in os.environ}
 inherited_secret=any(k in os.environ for k in ("OPENAI_API_KEY","CODEX_API_KEY","CHATGPT_API_KEY"))
 report["unchanged_normal_environment_keys"]=sorted(environment)
 report["inherited_secret_auth_present"]=inherited_secret
 for kind in ("version","login-status"):
  if kind=="login-status" and inherited_secret:
   report["observations"].append({"kind":kind,"status":"NOT_RUN","reason":"Cannot serialize inherited authentication secret."})
   continue
  directory=ROOT/kind;directory.mkdir(mode=0o700)
  result=module.run_owned([sys.executable,"-I","-B","-c",PROBE,str(binary),kind],
   cwd=ROOT,env=environment,stdout_path=directory/"stdout",stderr_path=directory/"stderr",
   receipt_path=directory/"owner.json",qualification_seconds=20,cleanup_seconds=3)
  stdout,_=read(directory/"stdout",16384);stderr,_=read(directory/"stderr",16384)
  receipt,_=read(directory/"owner.json",65536)
  row={"owner":result,"owner_original":receipt.decode(),"filtered_stdout":stdout.decode(),
   "filtered_stdout_pin":pin(stdout),"stderr_pin":pin(stderr)}
  report["observations"].append(row)
  need(result["status"]=="OWNED_PROCESS_COMPLETED" and result["returncode"]==0 and
   result["supervisor_returncode"]==0 and not result["timed_out"] and result["cleanup"]["complete"]
   and result["cleanup"]["observed_echild"] and result["cleanup"]["leader_reaped"]
   and result["cleanup"]["remaining_direct_children"]==[] and result["cleanup"]["errors"]==[] and not stderr,
   "original owner or filtered probe unclosed")
  observed=json.loads(stdout)
  if kind=="version":need(observed["version"]=="codex-cli 0.159.2" and observed["returncode"]==0,"actual version differs")
  else:report["normal_client_authentication_kind"]=observed["normal_login_kind"]
 raw,after_stamp=read(binary,286754152,0o500)
 need(after_stamp==binary_stamp and pin(raw)==binary_pin,"client changed during observations")
 need(read(owner_path,17601,0o400)==(owner_raw,owner_stamp),"original owner changed")
 need(read(SOURCE/"version/owner.json",16384)==(original_raw,original_stamp),"old receipt changed")
 need(read(SOURCE/"PREPARATION.json",16384,0o400)==(preparation,preparation_stamp),"old failed preparation changed")
 report["physical_inputs_before_after_equal"]=True;report["passed"]=True;signal.alarm(0)
try:main()
except BaseException as exc:
 report["error"]={"type":type(exc).__name__,"frames":[{"file":Path(x.filename).name,"line":x.lineno,"function":x.name}
  for x in traceback.extract_tb(exc.__traceback__)]}
finally:
 report["elapsed_ns"]=str(time.monotonic_ns()-started)
 report["maxrss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
 if root_owned:create(ROOT/"OBSERVATION.json",raw)
 sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
raise SystemExit(0 if report["passed"] else 1)
