import hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path
BASE=Path("/home/qq/hia-audit-38b4-20261213/current-observed-author-a17-consumer-b11-38b4")
SOURCE=BASE/"Hepta"
EVIDENCE=BASE
JOBS=Path("/home/qq/.local/state/hepta-runtime-mac-worker/jobs")
MARKER="a18-obsolete-b11-payload-reclaim-38b4-v1"
RECEIPT=BASE.parent/(MARKER+".json")
COMMIT="333e708e00ff2cdd432be8fd9b21e97ef65d4b3c"
TREE="070c218081ee6bda4333aa12080189fc046b25fb"
started=time.monotonic()
R={"schema":"hepta.owned-failed-worktree-reclamation.v1","status":"HOLD","failed_job":"1a275b1ad9e-10ced-1a7c8","source":str(SOURCE),"deleted_files":0,"worker_or_compiler_executed":False,"cold_started_or_replayed":False}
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
 b,_=read(BASE/"source-gate-v1/RESULT.json")
 if len(b)!=11133 or sha(b)!="fec176dee351ae1dfc334e0cfbe1d5d27c8613b8215a5c6d200cf271a5b1d2b1":raise ValueError("original B11 report differs")
 q=json.loads(b)
 if q["passed"] is not False or q["source"]!={"head":COMMIT,"tree":TREE,"files":11027} or q["native_calls"]!=0 or q["whole_ordinary_qualified"] is not False:raise ValueError("not original B11 failure")
 owner=q["owner"]
 if owner["status"]!="QUALIFICATION_TIMEOUT" or owner["qualification_seconds"]!=900 or owner["cleanup_seconds"]!=3 or owner["cleanup"]["complete"] is not True or owner["cleanup"]["observed_echild"] is not True:raise ValueError("original B11 cleanup differs")
 if q["source_before"]!=q["source_after"]:raise ValueError("original source changed")
 b,_=read(BASE/"source-gate-v1/after.SOURCE_SHA256.json")
 if {"bytes":len(b),"sha256":sha(b)}!=q["source_after"]["source_map"]:raise ValueError("original source map differs")
 source_hashes=json.loads(b)
 b,_=read(BASE/"source-gate-v1/after.SOURCE_PHYSICAL.json")
 if {"bytes":len(b),"sha256":sha(b)}!=q["source_after"]["physical_map"]:raise ValueError("original physical map differs")
 source_physical=json.loads(b)
 R["original_report"]={"bytes":11133,"sha256":"fec176dee351ae1dfc334e0cfbe1d5d27c8613b8215a5c6d200cf271a5b1d2b1"}
 b,_=read(JOBS/R["failed_job"]/"exit.json",65536);q=json.loads(b)
 if len(b)!=500 or sha(b)!="28ca1181bef607a9c9b7bdd1fbe6fa4699560f79b5e6004f4866657644f3cbd5" or q.get("job_id")!=R["failed_job"] or q.get("exit_code")!=1 or q.get("timed_out") is not False:raise ValueError("original terminal differs")
 R["original_terminal"]={"sha256":sha(b),"exit_code":1,"timed_out":False}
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
 R["status"]="RECONSTRUCTIBLE_FAILED_WORKTREE_RECLAIMED"
except BaseException as e:R["error"]=type(e).__name__+": "+str(e)
finally:
 R["wall_seconds"]=time.monotonic()-started
 with RECEIPT.open("xb") as out:out.write((json.dumps(R,sort_keys=True,indent=2)+"\n").encode());out.flush();os.fsync(out.fileno())
 print(json.dumps(R,sort_keys=True),flush=True)
sys.exit(0 if R["status"]=="RECONSTRUCTIBLE_FAILED_WORKTREE_RECLAIMED" else 1)
