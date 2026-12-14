import hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/home/qq/hia-audit-38b4-20261213/current-observed-author-a17-consumer-b12-38b4")
SOURCE=BASE/"Hepta"
EVIDENCE=BASE
JOBS=Path("/home/qq/.local/state/hepta-runtime-mac-worker/jobs")
MARKER="a18-obsolete-b12-payload-reclaim-38b4-v1"
RECEIPT=BASE.parent/(MARKER+".json")
COMMIT="7a595fdca9c74f603317f73dc8fd71daf0e369d3"
TREE="e6fbadca2dc9255cc0a7171c36f78fe2bf1c0a85"
started=time.monotonic()
R={"schema":"hepta.owned-obsolete-worktree-reclamation.v1","status":"HOLD","last_completed_job":"1a275e876ff-10ced-1ab0e","source":str(SOURCE),"deleted_files":0,"worker_or_compiler_executed":False,"cold_started_or_replayed":False}
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_nlink,s.st_uid,s.st_gid,s.st_mtime_ns,s.st_ctime_ns)
def read(path,limit=None):
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.geteuid():raise ValueError("expected owned unique regular file")
 if limit is not None and s.st_size>limit:raise ValueError("bounded file exceeded")
 b=path.read_bytes()
 if identity(s)!=identity(path.lstat()) or len(b)!=s.st_size:raise ValueError("file changed")
 return b,identity(s)
def inventory(root):
 rows=[]
 for directory,dirs,files in os.walk(root,followlinks=False):
  if any((Path(directory)/n).is_symlink() for n in dirs):raise ValueError("symlink directory")
  if root==BASE:dirs[:]=[n for n in dirs if Path(directory)/n!=SOURCE]
  for n in files:
   p=Path(directory)/n;b,_=read(p);rows.append([str(p.relative_to(root)),len(b),sha(b),identity(p.lstat())])
 rows.sort()
 return {"files":len(rows),"bytes":sum(x[1] for x in rows),"sha256":sha(json.dumps(rows,separators=(",",":")).encode())}
def git(*args):
 env=dict(os.environ);env.update(GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",GIT_TERMINAL_PROMPT="0")
 p=subprocess.run(["/usr/bin/git","-C",str(SOURCE),*args],env=env,capture_output=True,timeout=30)
 if p.returncode:raise ValueError("read-only Git failed: "+args[0])
 return p.stdout
try:
 if RECEIPT.exists():raise ValueError("receipt already exists; do not replay")
 if BASE.resolve(strict=True)!=BASE or SOURCE.resolve(strict=True)!=SOURCE or (SOURCE/".git").resolve(strict=True)!=SOURCE/".git":raise ValueError("source or Git path redirected")
 b,_=read(BASE/"public-bridge-cost-v2/RESULT.json")
 if len(b)!=10080 or sha(b)!="a9b31b0f1e859f7d52e677d1b9a94e32c470385c39df018ebfe725ae67c503e5":raise ValueError("last original B12 observation differs")
 q=json.loads(b)
 if q["diagnostic_completed"] is not True or q["source"]!={"head":COMMIT,"tree":TREE,"files":11027} or q["native_calls"]!=0 or q["ordinary_qualified"] is not False or q["source_gate_qualified"] is not False:raise ValueError("not original B12 diagnostic")
 owner=q["owner"]
 if owner["status"]!="OWNED_PROCESS_COMPLETED" or owner["returncode"]!=0 or owner["supervisor_returncode"]!=0 or owner["qualification_seconds"]!=60 or owner["cleanup_seconds"]!=3 or owner["cleanup"]["complete"] is not True or owner["cleanup"]["observed_echild"] is not True:raise ValueError("original B12 cleanup differs")
 if q["source_before"]!=q["source_after"] or not all(v is True for v in q["checks"].values()):raise ValueError("original source changed")
 b,_=read(BASE/"public-bridge-cost-v2/after.SOURCE_SHA256.json")
 if {"bytes":len(b),"sha256":sha(b)}!=q["source_after"]["source_map"]:raise ValueError("original source map differs")
 source_hashes=json.loads(b)
 b,_=read(BASE/"public-bridge-cost-v2/after.SOURCE_PHYSICAL.json")
 if {"bytes":len(b),"sha256":sha(b)}!=q["source_after"]["physical_map"]:raise ValueError("original physical map differs")
 source_physical=json.loads(b)
 raw,_=read(BASE/"source-gate-v1/RESULT.json")
 if len(raw)!=11132 or sha(raw)!="3f091bd5afe855d54406182ee88e275215ac7bc5f50c1f0e7449263e842a7978":raise ValueError("original failed source gate differs")
 gate=json.loads(raw)
 if gate["passed"] is not False or gate["owner"]["status"]!="QUALIFICATION_TIMEOUT" or gate["owner"]["qualification_seconds"]!=900 or gate["owner"]["cleanup_seconds"]!=3 or gate["owner"]["cleanup"]["complete"] is not True or gate["owner"]["cleanup"]["observed_echild"] is not True or gate["whole_ordinary_qualified"] is not False:raise ValueError("original failed source gate or cleanup differs")
 raw,_=read(BASE/"source-freeze-v1/RESULT.json")
 if len(raw)!=11104 or sha(raw)!="a50d04e56860cad8063a5575dbd201e04ee0761fecccc56257cf7fd6949d95e6":raise ValueError("original materialization differs")
 freeze=json.loads(raw)
 if freeze["passed"] is not True or freeze["head"]!=COMMIT or freeze["tree"]!=TREE or freeze["tracked"]!=11027 or freeze["git_custody"]["alternates"] is not False:raise ValueError("original independent Git materialization differs")
 R["original_gate_timeout_retained"]=True
 R["successor_inputs_do_not_read_this_worktree_payload"]=True
 R["original_report"]={"bytes":10080,"sha256":"a9b31b0f1e859f7d52e677d1b9a94e32c470385c39df018ebfe725ae67c503e5"}
 terminals=[{"job_id":"1a275b310a3-10ced-1a7e3","bytes":500,"sha256":"09c6a03fbe6acbc0c66fe385037905e44612b81fe5791abd91e52b3244df8e01","exit_code":0},{"job_id":"1a275b82a5e-10ced-1a852","bytes":500,"sha256":"a741ec8cb00d1da334f094afd655093eb587c0aa4968ec8323674089a932a947","exit_code":1},{"job_id":"1a275b9f6ce-10ced-1a884","bytes":500,"sha256":"e38757aa0fd97379dd159354f0136479c85d173514734eae6ddaf4a3d1b49e44","exit_code":0},{"job_id":"1a275cda3ce-10ced-1a9c6","bytes":500,"sha256":"0b348ce10cf7e0485be19daa893f63bacc6c67b6409056487dad5384b5343350","exit_code":0},{"job_id":"1a275d0da86-10ced-1a9ea","bytes":500,"sha256":"19d346cab7e96ed3b4fb619aad00fa1cee0ab3e2c0e42e282a60661354a9feef","exit_code":1},{"job_id":"1a275d85c3d-10ced-1aa4d","bytes":502,"sha256":"69f0a94f7068b69c038b35b1826269083d3c9ba1fbbb2aa8c6ebe1f0578e3f2b","exit_code":0},{"job_id":"1a275e876ff-10ced-1ab0e","bytes":500,"sha256":"4902e1164643ad09191a30560d6b438d95e67cf3df895314c6054753d0015bcc","exit_code":0},{"job_id":"1a275f38bed-10ced-1ab71","bytes":500,"sha256":"d11ca80b6bc5612f9ad98ce91bd9d5dae6bf26871a83df8ed11c94f84337b933","exit_code":0}]
 for expected in terminals:
  b,_=read(JOBS/expected["job_id"]/"exit.json",65536);terminal=json.loads(b)
  if len(b)!=expected["bytes"] or sha(b)!=expected["sha256"] or terminal.get("job_id")!=expected["job_id"] or terminal.get("exit_code")!=expected["exit_code"] or terminal.get("timed_out") is not False or terminal.get("output_complete") is not True or terminal.get("output_durable") is not True:raise ValueError("original terminal differs")
 R["original_terminals"]=terminals
 R["known_terminal_units"]={}
 for expected in terminals:
  name="hepta-runtime-job-"+expected["job_id"]
  observed=subprocess.run(["/usr/bin/systemctl","--user","show",name,"--property=LoadState,ActiveState,SubState,MainPID,ControlPID,ControlGroup"],capture_output=True,timeout=20)
  fields=dict(line.split("=",1) for line in observed.stdout.decode().splitlines() if "=" in line)
  if observed.returncode not in (0,4) or fields.get("LoadState") not in ("loaded","not-found") or fields.get("ActiveState") not in ("inactive","failed") or fields.get("MainPID")!="0" or fields.get("ControlPID")!="0":raise ValueError("known terminal unit not quiescent: "+expected["job_id"])
  cg=fields.get("ControlGroup","")
  if cg:
   cgroot=Path("/sys/fs/cgroup")/cg.lstrip("/")
   if cgroot.exists():
    for child in cgroot.rglob("cgroup.procs"):
     if child.read_text().strip():raise ValueError("known terminal cgroup still contains tasks")
  R["known_terminal_units"][expected["job_id"]]=fields

 unknown="1a275e51899-10ced-1aadf";fences=[]
 for path in (JOBS/unknown).iterdir():
  if path.is_file() and path.stat().st_size==823:
   raw,_=read(path,65536)
   if sha(raw)=="ce1a55a74c0aac847645d100816f6c28ae3dd570a8a5d37b37b2e5ef3229f833":fences.append(path.name)
 if len(fences)!=1:raise ValueError("exact earlier UNKNOWN fence absent")
 unit="hepta-runtime-job-"+unknown
 probe=subprocess.run(["/usr/bin/systemctl","--user","show",unit,"--property=LoadState,ActiveState,SubState,MainPID,ControlPID,ControlGroup"],capture_output=True,timeout=20)
 state=dict(line.split("=",1) for line in probe.stdout.decode().splitlines() if "=" in line)
 if probe.returncode not in (0,4) or state.get("LoadState") not in ("loaded","not-found") or state.get("ActiveState") not in ("inactive","failed") or state.get("MainPID")!="0" or state.get("ControlPID")!="0":raise ValueError("earlier UNKNOWN current unit not quiescent: "+repr(state))
 cgroup=state.get("ControlGroup","")
 if cgroup:
  root=Path("/sys/fs/cgroup")/cgroup.lstrip("/")
  if root.exists():
   for path in root.rglob("cgroup.procs"):
    if path.read_text().strip():raise ValueError("earlier UNKNOWN cgroup still contains tasks")
 R["earlier_unknown"]={"job_id":unknown,"history":"unknown","future_fence_sha256":"ce1a55a74c0aac847645d100816f6c28ae3dd570a8a5d37b37b2e5ef3229f833","fence_file":fences[0],"current_unit":state,"current_known_unit_quiescent":True}
 if git("rev-parse","HEAD").decode().strip()!=COMMIT or git("rev-parse","HEAD^{tree}").decode().strip()!=TREE:raise ValueError("source HEAD/tree differs")
 if git("status","--porcelain=v1","--untracked-files=all")!=b"" or git("ls-files","--others","-z"):raise ValueError("unexpected new source")
 rows=[]
 for rec in git("ls-tree","-r","-z","--full-tree",COMMIT).split(b"\0"):
  if not rec:continue
  head,name=rec.split(b"\t",1);mode,kind,expected=head.decode().split();name=name.decode();rel=Path(name)
  if kind!="blob" or mode not in ("100644","100755") or rel.is_absolute() or ".." in rel.parts or ".git" in rel.parts:raise ValueError("unexpected tracked path")
  path=SOURCE/rel;b,ident=read(path)
  if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=expected or stat.S_IMODE(ident[2])!=(0o644 if mode=="100644" else 0o755):raise ValueError("tracked identity differs")
  fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
  if sha(b)!=source_hashes[name] or list(getattr(path.lstat(),field) for field in fields)!=source_physical[name]:raise ValueError("original frozen physical source changed")
  rows.append((path,ident,len(b)))
 if sum(r[2] for r in rows)!=694831313:raise ValueError("exact obsolete B12 bytes differ")
 if len(rows)!=len(source_hashes) or len(rows)!=len(source_physical) or len(rows)!=11027 or sum(r[2] for r in rows)!=sum(r[6] for r in source_physical.values()):raise ValueError("tracked extent differs")
 git("fsck","--full","--strict","--no-reflogs",COMMIT)
 R["tracked_extent"]={"files":len(rows),"bytes":sum(r[2] for r in rows),"tree":TREE}
 R["git_before"]=inventory(SOURCE/".git");R["evidence_before"]=inventory(EVIDENCE)
 directory_before={str(Path(d).relative_to(BASE)):[Path(d).stat().st_dev,Path(d).stat().st_ino] for d,_,_ in os.walk(BASE,followlinks=False)}
 R["directory_identity_before"]={"count":len(directory_before),"sha256":sha(json.dumps(directory_before,sort_keys=True,separators=(",",":")).encode())}
 R["source_root_identity"]=[SOURCE.stat().st_dev,SOURCE.stat().st_ino]
 R["failed_root_identity"]=[SOURCE.parent.stat().st_dev,SOURCE.parent.stat().st_ino]
 sv=os.statvfs(BASE);R["free_before_bytes"]=sv.f_bavail*sv.f_frsize
 for path,ident,size in rows:
  if identity(path.lstat())!=ident:raise ValueError("source changed before reclaim")
  path.unlink();R["deleted_files"]+=1
 R["git_after"]=inventory(SOURCE/".git");R["evidence_after"]=inventory(EVIDENCE)
 if R["git_before"]!=R["git_after"] or R["evidence_before"]!=R["evidence_after"]:raise ValueError("preserved bytes changed")
 if R["source_root_identity"]!=[SOURCE.stat().st_dev,SOURCE.stat().st_ino] or R["failed_root_identity"]!=[SOURCE.parent.stat().st_dev,SOURCE.parent.stat().st_ino]:raise ValueError("directory identity changed")
 directory_after={str(Path(d).relative_to(BASE)):[Path(d).stat().st_dev,Path(d).stat().st_ino] for d,_,_ in os.walk(BASE,followlinks=False)}
 if directory_after!=directory_before:raise ValueError("a directory inode changed")
 R["directory_identity_after"]={"count":len(directory_after),"sha256":sha(json.dumps(directory_after,sort_keys=True,separators=(",",":")).encode())}
 git("fsck","--full","--strict","--no-reflogs",COMMIT)
 sv=os.statvfs(BASE);R["free_after_bytes"]=sv.f_bavail*sv.f_frsize
 R["status"]="RECONSTRUCTIBLE_OBSOLETE_WORKTREE_RECLAIMED"
except BaseException as e:R["error"]=type(e).__name__+": "+str(e)
finally:
 R["wall_seconds"]=time.monotonic()-started
 with RECEIPT.open("xb") as out:out.write((json.dumps(R,sort_keys=True,indent=2)+"\n").encode());out.flush();os.fsync(out.fileno())
 print(json.dumps(R,sort_keys=True),flush=True)
sys.exit(0 if R["status"]=="RECONSTRUCTIBLE_OBSOLETE_WORKTREE_RECLAIMED" else 1)
