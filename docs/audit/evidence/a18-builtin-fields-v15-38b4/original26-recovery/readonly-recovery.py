import hashlib,json,os,stat,subprocess,time,traceback
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{31})
BASE=Path("/home/qq/hia-audit-38b4-20261213/current-builtin-fields-a18-consumer-v15-38b4")
SOURCE=BASE/"Hepta";GATE=BASE/"source-gate-v1";FREEZE=BASE/"source-freeze-v1"
JOB="1a27678d65c-10ced-1b0f2";JOBDIR=Path("/home/qq/.local/state/hepta-runtime-mac-worker/jobs")/JOB
REPORT=BASE.parent/"a18-v15-original26-readonly-recovery-v1.json"
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def wire(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def read(path):
 assert path.resolve(strict=True)==path
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
  chunks=[]
  while True:
   b=os.read(fd,1<<20)
   if not b:break
   chunks.append(b)
  z=os.fstat(fd);raw=b"".join(chunks)
  assert [getattr(a,k)for k in FIELDS]==[getattr(z,k)for k in FIELDS] and len(raw)==a.st_size
  return raw,[getattr(a,k)for k in FIELDS]
 finally:os.close(fd)
def git(*args):
 env=dict(os.environ);env.update(GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",GIT_TERMINAL_PROMPT="0")
 return subprocess.check_output(["/usr/bin/git","--no-optional-locks","-c","core.fsmonitor=false","-C",str(SOURCE),*args],env=env,timeout=30,stderr=subprocess.PIPE)
def gate_inventory():
 result={}
 for path in sorted(GATE.iterdir()):
  if path.is_dir():continue
  raw,stamp=read(path);result[path.name]={**pin(raw),"physical":stamp}
 return result
R={"schema":"hepta.audit.a18-original26-readonly-recovery.v1","job_id":JOB,"request_digest":"cdd3e719b018b39d65296db26a40b8d44c4710f58e892b25d9325fbc9a0de40b","source_gate_qualified":False,"ordinary_executed":False,"original_request_replayed":False,"original_artifacts_rewritten":False,"exception":None}
started=time.monotonic()
try:
 assert not REPORT.exists()
 sv=os.statvfs(BASE);R["free_bytes_at_start"]=sv.f_bavail*sv.f_frsize
 probe=subprocess.run(["/usr/bin/systemctl","--user","show","hepta-runtime-job-"+JOB,"--property=LoadState,ActiveState,SubState,MainPID,ControlPID,ControlGroup,Result,ExecMainCode,ExecMainStatus,InvocationID"],capture_output=True,timeout=20)
 state=dict(line.split("=",1)for line in probe.stdout.decode().splitlines()if "="in line);R["current_unit"]=state
 assert probe.returncode in (0,4) and state.get("ActiveState")in("inactive","failed") and state.get("MainPID")=="0" and state.get("ControlPID")=="0","original unit is not currently quiescent"
 cgroup=state.get("ControlGroup","")
 if cgroup:
  group=Path("/sys/fs/cgroup")/cgroup.lstrip("/")
  if group.exists():
   for path in group.rglob("cgroup.procs"):assert not path.read_text().strip(),"original cgroup still contains tasks"
 R["current_known_unit_quiescent"]=True
 journal=subprocess.run(["/usr/bin/journalctl","--user","--user-unit=hepta-runtime-job-"+JOB+".service","--since=@1797283950","--until=@1797285100","--no-pager","--output=json","-n","80"],capture_output=True,timeout=20)
 journal_rows=[]
 for line in journal.stdout.decode(errors="replace").splitlines():
  try:entry=json.loads(line)
  except ValueError:continue
  message=entry.get("MESSAGE","")
  if isinstance(message,str) and any(marker in message for marker in ("No space left on device","ENOSPC","status=","Failed","Finished","Consumed","Started","code=","exited","deactivated")):
   journal_rows.append({"time_us":entry.get("__REALTIME_TIMESTAMP"),"invocation_id":entry.get("_SYSTEMD_INVOCATION_ID") or entry.get("USER_INVOCATION_ID"),"unit":entry.get("_SYSTEMD_USER_UNIT") or entry.get("USER_UNIT"),"message":message[:4096],"message_truncated":len(message)>4096})
 R["original_unit_journal"]={"returncode":journal.returncode,"stdout":pin(journal.stdout),"stderr":pin(journal.stderr),"selected_events":journal_rows,"event_filter":"exit, service lifecycle and space errors in the exact original user unit and launch time range"}
 original={}
 for name in ("launch.json","exit.json","status.json"):
  path=JOBDIR/name
  if path.exists():
   raw,stamp=read(path);row={**pin(raw),"physical":stamp}
   if raw:
    try:
     value=json.loads(raw)
     row["selected_fields"]={k:value[k]for k in("job_id","request_digest","state","exit_code","timed_out","cancelled","launch_nonce","output_complete","output_durable","terminal_publication_protocol","authority_scope","historical_execution_outcome")if k in value}
    except (ValueError,TypeError):row["json_decode_failed"]=True
   original[name]=row
 R["original_job_metadata"]=original
 R["original_terminal_confirmed"]="exit.json"in original and original["exit.json"].get("selected_fields",{}).get("job_id")==JOB
 before=gate_inventory();R["gate_artifacts_before"]=before
 sizes=[]
 for directory,dirs,files in os.walk(GATE/"tmp",followlinks=False):
  assert not any((Path(directory)/n).is_symlink()for n in dirs)
  for name in files:
   path=Path(directory)/name;s=path.lstat()
   sizes.append({"path":str(path.relative_to(GATE)),"bytes":s.st_size,"allocated_bytes":s.st_blocks*512,"mode":s.st_mode,"nlink":s.st_nlink})
 R["original_gate_temporary_inventory"]={"files":len(sizes),"bytes":sum(x["bytes"]for x in sizes),"allocated_bytes":sum(x["allocated_bytes"]for x in sizes),"largest":sorted(sizes,key=lambda x:x["bytes"],reverse=True)[:10]}
 raw,_=read(FREEZE/"RESULT.json");assert pin(raw)=={"bytes":9227,"sha256":"edeffef6c3f619d42ada9ff369043703637ab5479197804564ee1ab5db8b59a6"}
 freeze=json.loads(raw);assert freeze["passed"]is True
 expected_raw,_=read(FREEZE/"after.SOURCE_SHA256.json");assert pin(expected_raw)==freeze["source_map"];expected=json.loads(expected_raw)
 physical_raw,_=read(FREEZE/"after.SOURCE_PHYSICAL.json");assert pin(physical_raw)==freeze["physical_map"];expected_physical=json.loads(physical_raw)
 assert git("rev-parse","HEAD").decode().strip()=="81124ed4a8fd45ffe5a7b20c38617cb8d802e707"
 assert git("rev-parse","HEAD^{tree}").decode().strip()=="a79b9f581529afb8e3edfb68dad452905e0ee0c0"
 clean=git("status","--porcelain=v1","--untracked-files=all")==b""
 hashes={};physical={};total=0
 for row in git("ls-files","--stage","-z").split(b"\0"):
  if not row:continue
  header,sep,name=row.partition(b"\t");mode,blob,stage=header.split();name=name.decode()
  assert sep and stage==b"0" and mode in (b"100644",b"100755") and not Path(name).is_absolute() and ".."not in Path(name).parts
  raw,stamp=read(SOURCE/name)
  assert stat.S_IMODE(stamp[2])==(0o644 if mode==b"100644"else 0o755)
  assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob.decode()
  hashes[name]=hashlib.sha256(raw).hexdigest();physical[name]=stamp;total+=len(raw)
 assert len(hashes)==11027 and total==694860050
 R["current_source"]={"head":"81124ed4a8fd45ffe5a7b20c38617cb8d802e707","tree":"a79b9f581529afb8e3edfb68dad452905e0ee0c0","files":len(hashes),"bytes":total,"clean":clean,"source_map":pin(wire(hashes)),"physical_map":pin(wire(physical)),"matches_original_freeze_bytes":hashes==expected,"matches_original_freeze_physical":physical==expected_physical}
 assert clean and hashes==expected and physical==expected_physical,"current source differs from original freeze"
 expected_git_raw,_=read(FREEZE/"after.GIT_SHA256.json")
 assert pin(expected_git_raw)==freeze["artifacts"]["after.GIT_SHA256.json"]
 expected_git=json.loads(expected_git_raw)
 expected_git_physical_raw,_=read(FREEZE/"after.GIT_PHYSICAL.json")
 assert pin(expected_git_physical_raw)==freeze["artifacts"]["after.GIT_PHYSICAL.json"]
 expected_git_physical=json.loads(expected_git_physical_raw)
 assert not (SOURCE/".git/objects/info/alternates").exists()
 gh={};gp={}
 for path in sorted((SOURCE/".git").rglob("*")):
  if path.is_dir():
   assert path.resolve(strict=True)==path
   continue
  raw,stamp=read(path);name=path.relative_to(SOURCE/".git").as_posix()
  gh[name]=hashlib.sha256(raw).hexdigest();gp[name]=stamp
 R["current_git"]={"files":len(gh),"source_map":pin(wire(gh)),"physical_map":pin(wire(gp)),"matches_original_freeze_bytes":gh==expected_git,"matches_original_freeze_physical":gp==expected_git_physical}
 assert gh==expected_git and gp==expected_git_physical,"current private Git differs from freeze"
 after=gate_inventory();R["gate_artifacts_after"]=after;R["original_gate_artifacts_unchanged"]=before==after
 assert before==after
 R["current_integrity_recovered"]=True
except BaseException:R["exception"]=traceback.format_exc()
R["elapsed_seconds"]=time.monotonic()-started
with REPORT.open("xb")as stream:stream.write(wire(R));stream.flush();os.fsync(stream.fileno())
print(json.dumps(R,sort_keys=True),flush=True)
raise SystemExit(0 if R.get("current_integrity_recovered")else 1)
