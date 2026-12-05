"""Prepare reusable normal client state, preserving the failed original and all study budgets."""
from hashlib import sha1,sha256
import io,json,os,resource,signal,sqlite3,stat,subprocess,sys,time,traceback,types,unittest
from pathlib import Path
ROOT=Path("/tmp/hia-maintenance-client-state-build-desktop-20261205-b1359-v1")
BASE=Path("/tmp/hia-maintenance-codex-01592-desktop-20261205-b1359-v1")
started=time.monotonic_ns();deadline=started+930_000_000_000
report={"schema":"hepta.client-state-preparation-owner.v1","passed":False,"model_requests":0,
 "thread_starts":0,"turn_starts":0,"credential_copies":0,"user_config_mutations":0,"home_override":False}
owned=False
def need(v,m):
 if not v:raise ValueError(m)
def pin(raw):
 return {"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"git_blob":sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,str(s.st_mtime_ns),str(s.st_ctime_ns)]
def read(path,maximum,mode=None):
 for parent in reversed(path.parents):need(stat.S_ISDIR(parent.lstat().st_mode),"noncanonical fixed parent")
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd)
  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=maximum,"regular bounded single-link input")
  if mode is not None:need(stat.S_IMODE(st.st_mode)==mode,"input mode differs")
  chunks=[];size=0
  while True:
   block=os.read(fd,1<<20)
   if not block:break
   chunks.append(block);size+=len(block);need(size<=maximum,"fixed extent")
  raw=b"".join(chunks)
  need(stamp(st)==stamp(os.fstat(fd))==stamp(path.lstat()),"physical input changed")
  return raw,stamp(st)
 finally:os.close(fd)
def create(path,raw):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o400)
 try:
  view=memoryview(raw)
  while view:
   n=os.write(fd,view);need(n>0,"short captured source write");view=view[n:]
  os.fsync(fd)
 finally:os.close(fd)

def run_preparation_owner(owner, owner_path, command, environment):
 # This request owns a one-time client-state build. It does not call or change
 # run_owned's fixed 180-second cold/task qualification domain.
 work=900;cleanup=3
 paths={key:str(ROOT/"native"/name) for key,name in (
  ("stdout_path","stdout"),("stderr_path","stderr"),("receipt_path","owner.json"))}
 for key in ("stdout_path","stderr_path"):owner.create(paths[key],b"")
 owner_out=ROOT/"native/owner.json.stdout.log";owner_err=ROOT/"native/owner.json.stderr.log"
 owner.create(owner_out,b"");owner.create(owner_err,b"")
 start=time.monotonic_ns()
 request={"schema":owner.SCHEMA,"command":command,"cwd":str(ROOT),"env":environment,
  **paths,"parent_pid":os.getpid(),"started_ns":start,"deadline_ns":start+work*1_000_000_000,
  "qualification_seconds":work,"cleanup_seconds":cleanup,
  "implementation_sha256":"36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"}
 raw=owner.wire(request);need(len(raw)<=owner.MAX_REQUEST_BYTES,"bounded preparation request")
 request_path=ROOT/"native/owner.json.request.json";owner.create(request_path,raw)
 with owner_out.open("ab",buffering=0) as out,owner_err.open("ab",buffering=0) as err:
  supervisor=subprocess.Popen([sys.executable,"-I","-S","-B",str(owner_path),"--request",
   str(request_path),"--request-sha256",sha256(raw).hexdigest()],stdin=subprocess.DEVNULL,
   stdout=out,stderr=err,close_fds=True,start_new_session=True)
 try:supervisor.wait(timeout=max(.001,work+cleanup+2-(time.monotonic_ns()-start)/1e9))
 except subprocess.TimeoutExpired:
  supervisor.send_signal(signal.SIGTERM)
  try:supervisor.wait(timeout=cleanup)
  except subprocess.TimeoutExpired:
   return {"schema":owner.SCHEMA,"status":"OWNER_UNCONFIRMED_HOLD",
    "supervisor_pid":supervisor.pid,"returncode":None,"cleanup":{"complete":False},
    "qualification_seconds":work,"cleanup_seconds":cleanup}
 try:receipt,physical=read(Path(paths["receipt_path"]),4<<20,0o600)
 except FileNotFoundError:
  return {"schema":owner.SCHEMA,"status":"OWNER_RECEIPT_MISSING_HOLD",
   "supervisor_returncode":supervisor.returncode,"returncode":None,"cleanup":{"complete":False}}
 result=json.loads(receipt)
 need(type(result)is dict and result["schema"]==owner.SCHEMA
  and result["request_sha256"]==sha256(raw).hexdigest()
  and result["implementation_sha256"]==request["implementation_sha256"]
  and result["supervisor_pid"]==supervisor.pid
  and result["qualification_seconds"]==work and result["cleanup_seconds"]==cleanup,
  "original preparation owner identity or fixed setup budget differs")
 result["supervisor_returncode"]=supervisor.returncode
 result["receipt_sha256"]=sha256(receipt).hexdigest()
 if supervisor.returncode!=0 and result["status"]=="OWNED_PROCESS_COMPLETED":
  result["status"]="OWNER_EXIT_MISMATCH_HOLD"
 return result

def main():
 global owned
 os.umask(0o077);resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(900,900))
 signal.signal(signal.SIGALRM,lambda a,b:(_ for _ in ()).throw(TimeoutError("original configuration observation deadline")))
 signal.alarm(930)
 raw=sys.stdin.buffer.read((1<<20)+1);need(0<len(raw)<=1<<20,"bounded source request")
 payload=json.loads(raw);need(set(payload)=={"schema","profile","tests","driver"} and
  payload["schema"]=="hepta.actual-client-configuration-input.v1","source request shape")
 report["input"]=pin(raw);sources={}
 for key in ("profile","tests","driver"):
  row=payload[key];source=row["content"].encode()
  need(set(row)=={"content","pin"} and pin(source)==row["pin"],"complete source identity")
  sources[key]=source;compile(source,"<captured-"+key+">","exec")
 report["sources"]={key:pin(value) for key,value in sources.items()}
 report["unchanged_validator_control_reference"]={"job":"1a243cb411b-e37d-c9ce","tests_passed":19,
  "helper_sha256":"d9dab264dd18a6c88462cc8f632fc24f9cff562a33e752eb7f570357870b6083","reexecuted":False}
 report["phase"]="ONE_TIME_CLIENT_STATE_BUILD_NOT_MAINTENANCE_CELL"
 report["client_state_build_seconds"]=900
 report["retained_failed_preparation_job"]="1a243dfe4af-e37d-cb7f"
 report["cold_and_maintenance_qualification_budgets_changed"]=False
 report["preparation_cost_must_be_retained"]=True
 report["study_per_cell_wall_seconds_unchanged"]=180
 client=BASE/"codex";client_raw,client_stamp=read(client,286754152,0o500);client_pin=pin(client_raw)
 need(client_pin["sha256"]=="1748767b230ebfc3d4ab7e4e254920d0c0ad9691fd8c11f190e7d44511a4a92e"
  and client_pin["bytes"]==286754152,"whole exact native client");del client_raw
 owner_path=BASE/"original-owner.py";owner_raw,owner_stamp=read(owner_path,17601,0o400)
 need(pin(owner_raw)["sha256"]=="36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2","original owner")
 owner=types.ModuleType("_client_config_original_owner");owner.__file__=str(owner_path);sys.modules[owner.__name__]=owner
 exec(compile(owner_raw,str(owner_path),"exec"),owner.__dict__)
 need(not any(k in os.environ for k in ("OPENAI_API_KEY","CODEX_API_KEY","CHATGPT_API_KEY")),
  "inherited secret cannot be serialized into an owner request")
 environment={k:os.environ[k] for k in ("PATH","HOME","CODEX_HOME","LANG","LC_ALL","XDG_CONFIG_HOME","TMPDIR") if k in os.environ}
 report["unchanged_normal_environment_keys"]=sorted(environment)
 ROOT.mkdir(mode=0o700);owned=True;need(ROOT.resolve(strict=True)==ROOT,"private canonical new output")
 for name in ("cwd","state","logs","native"):(ROOT/name).mkdir(mode=0o700)
 old_state=Path("/tmp/hia-maintenance-client-state-prepare-desktop-20261205-b1359-v1/state")
 names=("goals_1.sqlite","goals_1.sqlite-wal","logs_2.sqlite","logs_2.sqlite-wal",
  "memories_1.sqlite","memories_1.sqlite-wal","queue_1.sqlite","queue_1.sqlite-wal",
  "state_5.sqlite","state_5.sqlite-wal")
 original_states={}
 report["copied_previous_private_state"]={}
 for name in names:
  state_raw,state_physical=read(old_state/name,8<<20)
  original_states[name]=(state_raw,state_physical)
  create(ROOT/"state"/name,state_raw)
  os.chmod(ROOT/"state"/name,0o600,follow_symlinks=False)
  need((ROOT/"state"/name).read_bytes()==state_raw,"normal state copy differs")
  report["copied_previous_private_state"][name]={"pin":pin(state_raw),"physical":state_physical}
 report["state_copy_policy"]="Copy only the previous closed task's state and WAL; keep originals unchanged, omit SHM, never change the backfill marker or lease."
 connection=sqlite3.connect((ROOT/"state/state_5.sqlite").as_uri()+"?mode=ro",uri=True,timeout=2)
 connection.execute("PRAGMA query_only=ON")
 status,updated=connection.execute("SELECT status,updated_at FROM backfill_state WHERE id=1").fetchone()
 connection.close()
 report["copied_backfill_start"]={"status":status,"updated_at":str(updated),
  "observed_unix_seconds":str(int(time.time())),"lease_seconds":900}
 need(status=="complete" or int(updated)+900<=int(time.time()),
  "previous closed task backfill lease has not naturally expired")
 captured={}
 for key in sources:
  path=ROOT/(key+".py");create(path,sources[key]);captured[key]=(path,*read(path,1<<20,0o400))
  need(captured[key][1]==sources[key],"captured file readback")
 cfg={"binary":str(client),"model":"gpt-6.1-sol","profile":str(ROOT/"profile.py"),"cwd":str(ROOT/"cwd"),"output":str(ROOT)}
 cfg_path=ROOT/"configuration-request.json";create(cfg_path,(json.dumps(cfg,sort_keys=True)+"\n").encode())
 need(deadline-time.monotonic_ns()>903_000_000_000,"insufficient original observation remainder")
 owner_result=run_preparation_owner(owner,owner_path,[sys.executable,"-I","-B",str(ROOT/"driver.py"),str(cfg_path),
  str(ROOT/"native/owner.json.request.json")],environment)
 report["original_owner"]=owner_result
 for name in ("owner.json","owner.json.request.json","stdout","stderr","owner.json.stdout.log","owner.json.stderr.log"):
  value,_=read(ROOT/"native"/name,262144)
  report["original_"+name.replace(".","_")]={"pin":pin(value),"text":value.decode()}
 observed=json.loads(report["original_stdout"]["text"]);report["configuration_observation"]=observed
 need(owner_result["status"]=="OWNED_PROCESS_COMPLETED" and owner_result["returncode"]==0 and
  owner_result["supervisor_returncode"]==0 and not owner_result["timed_out"] and
  owner_result["cleanup"]["complete"] and owner_result["cleanup"]["observed_echild"] and
  owner_result["cleanup"]["leader_reaped"] and owner_result["cleanup"]["remaining_direct_children"]==[]
  and owner_result["cleanup"]["errors"]==[] and observed["passed"] and observed["streams_complete"],
  "original configuration owner or observation not complete")
 for key,(path,original,physical) in captured.items():need(read(path,1<<20,0o400)==(original,physical),"captured source changed")
 after,after_stamp=read(client,286754152,0o500)
 need(after_stamp==client_stamp and pin(after)==client_pin,"native client changed");del after
 need(read(owner_path,17601,0o400)==(owner_raw,owner_stamp),"owner source changed")
 report["client"]={"path":str(client),"pin":client_pin,"physical":client_stamp}
 for name,original_state in original_states.items():
  need(read(old_state/name,8<<20)==original_state,"previous failed task state changed")
 report["previous_failed_state_before_after_equal"]=True
 report["physical_inputs_before_after_equal"]=True;report["passed"]=True;signal.alarm(0)
try:main()
except BaseException as exc:
 report["error"]={"type":type(exc).__name__,"frames":[{"file":Path(x.filename).name,"line":x.lineno,"function":x.name}
  for x in traceback.extract_tb(exc.__traceback__)]}
finally:
 report["elapsed_ns"]=str(time.monotonic_ns()-started)
 report["maxrss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
 if owned:create(ROOT/"OBSERVATION.json",raw)
 sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
raise SystemExit(0 if report["passed"] else 1)
