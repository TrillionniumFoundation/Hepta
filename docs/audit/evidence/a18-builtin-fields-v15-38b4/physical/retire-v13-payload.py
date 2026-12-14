import hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/home/qq/hia-audit-38b4-20261213/current-builtin-fields-a18-consumer-v13-38b4")
SOURCE=BASE/"Hepta"
EVIDENCE=BASE
JOBS=Path("/home/qq/.local/state/hepta-runtime-mac-worker/jobs")
MARKER="a18-obsolete-v13-payload-reclaim-38b4-v1"
RECEIPT=BASE.parent/(MARKER+".json")
COMMIT="77513b64c83c0a9ed1fb35d0ebd9a9bff4d60b13"
TREE="789f0b44bb2f3f41bafffd80c6ff19bfceb2fefe"
started=time.monotonic()
R={"schema":"hepta.owned-obsolete-worktree-reclamation.v1","status":"HOLD","last_completed_job":"1a2766b4880-10ced-1b078","source":str(SOURCE),"deleted_files":0,"worker_or_compiler_executed":False,"cold_started_or_replayed":False}
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_nlink,s.st_uid,s.st_mtime_ns,s.st_ctime_ns)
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
 b,_=read(BASE/"comparator-cost-v4-candidate15/RESULT.json")
 if len(b)!=11460 or sha(b)!="2c23d0fab5d91911fdaee916b7a681f17fc9c9121c7d8d618019922ae8a45002":raise ValueError("last original v13 observation differs")
 q=json.loads(b)
 if q["passed"] is not True or q["source"]!={"head":COMMIT,"tree":TREE,"files":11027} or q["native_calls"]!=0 or q["ordinary_qualified"] is not False or q["diagnostic_only"] is not True:raise ValueError("not original v13 diagnostic")
 owner=q["owner"]
 if owner["status"]!="OWNED_PROCESS_COMPLETED" or owner["returncode"]!=0 or owner["supervisor_returncode"]!=0 or owner["qualification_seconds"]!=60 or owner["cleanup_seconds"]!=3 or owner["cleanup"]["complete"] is not True or owner["cleanup"]["observed_echild"] is not True:raise ValueError("original v13 cleanup differs")
 if q["source_before"]!=q["source_after"] or not all(v is True for v in q["checks"].values()):raise ValueError("original source changed")
 b,_=read(BASE/"comparator-cost-v4-candidate15/after.SOURCE_SHA256.json")
 if {"bytes":len(b),"sha256":sha(b)}!=q["source_after"]["source_map"]:raise ValueError("original source map differs")
 source_hashes=json.loads(b)
 b,_=read(BASE/"comparator-cost-v4-candidate15/after.SOURCE_PHYSICAL.json")
 if {"bytes":len(b),"sha256":sha(b)}!=q["source_after"]["physical_map"]:raise ValueError("original physical map differs")
 source_physical=json.loads(b)
 R["original_report"]={"bytes":11460,"sha256":"2c23d0fab5d91911fdaee916b7a681f17fc9c9121c7d8d618019922ae8a45002"}
 terminals=[{"job_id":"1a27647ce1d-10ced-1aeb5","bytes":500,"sha256":"496809064e55a0656f41ad29d6b674f5754f051772110f2f468e9a29358fde78","exit_code":0},{"job_id":"1a2764abccf-10ced-1aeda","bytes":500,"sha256":"8686fcf1fd573626344bac9368a062866ba14319147b3c2e8b7209fc5106bba9","exit_code":1},{"job_id":"1a2764d5080-10ced-1aefa","bytes":500,"sha256":"68de6458c30fcbcbb9e3346e5fef4f37c0dc7063391c53d805af565bc7a8ef02","exit_code":0},{"job_id":"1a2765270c9-10ced-1af4b","bytes":502,"sha256":"ce12b1153ac1b47d5cbd50744784e7c0ec292d19d24dc4c3e70471e94d888e00","exit_code":0},{"job_id":"1a2765f6e18-10ced-1aff5","bytes":502,"sha256":"deda28fb199e8251174f5177fd9e01a5b9fd1f17219d08bfdf1ccfc00e1389c5","exit_code":0},{"job_id":"1a2766b4880-10ced-1b078","bytes":502,"sha256":"f02e16a7c06c7e21ad9e464e0df9fafc441906316d991bfe2256caaf17a4893d","exit_code":0}]
 for expected in terminals:
  b,_=read(JOBS/expected["job_id"]/"exit.json",65536);terminal=json.loads(b)
  if len(b)!=expected["bytes"] or sha(b)!=expected["sha256"] or terminal.get("job_id")!=expected["job_id"] or terminal.get("exit_code")!=expected["exit_code"] or terminal.get("timed_out") is not False or terminal.get("output_complete") is not True or terminal.get("output_durable") is not True:raise ValueError("original terminal differs")
 R["original_terminals"]=terminals
 unknown="1a2764fbbea-10ced-1af25";fences=[]
 for path in (JOBS/unknown).iterdir():
  if path.is_file() and path.stat().st_size==823:
   raw,_=read(path,65536)
   if sha(raw)=="b12c127843032a85a8ee143d53317cdc9f3da47198c503099d1b31fd5a6f09fe":fences.append(path.name)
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
 R["earlier_unknown"]={"job_id":unknown,"history":"unknown","future_fence_sha256":"b12c127843032a85a8ee143d53317cdc9f3da47198c503099d1b31fd5a6f09fe","fence_file":fences[0],"current_unit":state,"current_known_unit_quiescent":True}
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
 if len(rows)!=len(source_hashes) or len(rows)!=len(source_physical) or len(rows)!=11027 or sum(r[2] for r in rows)!=sum(r[6] for r in source_physical.values()):raise ValueError("tracked extent differs")
 git("fsck","--connectivity-only","--strict","--no-reflogs",COMMIT)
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
 git("fsck","--connectivity-only","--strict","--no-reflogs",COMMIT)
 sv=os.statvfs(BASE);R["free_after_bytes"]=sv.f_bavail*sv.f_frsize
 R["status"]="RECONSTRUCTIBLE_OBSOLETE_WORKTREE_RECLAIMED"
except BaseException as e:R["error"]=type(e).__name__+": "+str(e)
finally:
 R["wall_seconds"]=time.monotonic()-started
 with RECEIPT.open("xb") as out:out.write((json.dumps(R,sort_keys=True,indent=2)+"\n").encode());out.flush();os.fsync(out.fileno())
 print(json.dumps(R,sort_keys=True),flush=True)
sys.exit(0 if R["status"]=="RECONSTRUCTIBLE_OBSOLETE_WORKTREE_RECLAIMED" else 1)
