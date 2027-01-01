import base64,hashlib,importlib.metadata,json,os,platform,re,signal,stat,subprocess,sys,time,traceback
from pathlib import Path
START=time.monotonic_ns();DEADLINE=START+180_000_000_000
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def wire(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def native(s):return {k:getattr(s,k) for k in FIELDS}
def need(v,m):
 if not v:raise ValueError(m)
def tick():need(time.monotonic_ns()<DEADLINE,"metadata owner deadline expired")
RAW_INPUT=sys.stdin.buffer.read();I=json.loads(RAW_INPUT)
ROOT=Path(I["root"]);need(ROOT.is_absolute() and ROOT.resolve(strict=False)==ROOT and not ROOT.exists(),"fresh private metadata root required")
os.umask(0o077);ROOT.mkdir(mode=0o700);E=ROOT/"metadata";E.mkdir(mode=0o700);(E/"tmp").mkdir(mode=0o700)
def save(path,raw):
 need(path.is_absolute() and path.resolve(strict=False)==path and not path.exists(),"fresh evidence file required")
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 try:
  view=memoryview(raw)
  while view:
   n=os.write(fd,view);need(n>0,"incomplete evidence write");view=view[n:]
  os.fsync(fd)
 finally:os.close(fd)
 need(path.read_bytes()==raw,"evidence readback differs")
 return {"path":str(path),**pin(raw)}
save(ROOT/"INPUT.json",RAW_INPUT);save(ROOT/"RUN.py",sys.orig_argv[sys.orig_argv.index("-c")+1].encode())
ENV={"HOME":I["home"],"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1","TMPDIR":str(E/"tmp"),"LD_LIBRARY_PATH":I["python_prefix"]+"/lib","GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1","GIT_TERMINAL_PROMPT":"0","GIT_CONFIG_NOSYSTEM":"1"}
REPORT={"schema":"hepta.audit.ordinary-c5-runtime-e32-metadata.v1","status":"FAIL","seconds":180,"cleanup_seconds":3,"outer_seconds":240,"started_ns":START,"deadline_ns":DEADLINE,"product_executions":0,"sdk_device_operations":0,"commands":[],"domains":{},"error":None,"closure":[],"qualification":{"installed":False,"mcp_business":False,"worker":False,"release":False}}
DOMAINS={};mapped=None
def regular(path,maximum=2<<30,raw=False):
 tick();s=path.lstat();need(stat.S_ISREG(s.st_mode) and 0<=s.st_size<=maximum and s.st_uid in (0,os.geteuid()),"ordinary bounded file required: "+str(path))
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  need(native(os.fstat(fd))==native(s),"opened identity differs")
  h=hashlib.sha256();g=hashlib.sha1(b"blob "+str(s.st_size).encode()+b"\0");parts=[];n=0
  while n<s.st_size:
   tick();b=os.read(fd,min(1<<20,s.st_size-n));need(bool(b),"file truncated");h.update(b);g.update(b);n+=len(b)
   if raw:parts.append(b)
  need(not os.read(fd,1) and native(os.fstat(fd))==native(path.lstat())==native(s),"file changed during read")
  result={"path":str(path),"bytes":n,"sha256":h.hexdigest(),"git_blob":g.hexdigest(),"native9":native(s)}
  return (result,b"".join(parts)) if raw else result
 finally:os.close(fd)
def item(path):
 tick();s=path.lstat()
 if stat.S_ISREG(s.st_mode):return {"kind":"file",**regular(path)}
 if stat.S_ISLNK(s.st_mode):
  target=os.readlink(path);resolved=path.resolve(strict=True);result={"kind":"symlink","path":str(path),"target":target,"resolved":str(resolved),"native9":native(s)}
  if resolved.is_file():result["resolved_file"]=regular(resolved)
  else:need(resolved.is_dir(),"symlink target type");result["resolved_directory"]=native(resolved.stat())
  need(os.readlink(path)==target and native(path.lstat())==native(s),"symlink changed");return result
 need(stat.S_ISDIR(s.st_mode),"unsupported filesystem member")
 return {"kind":"directory","path":str(path),"native9":native(s)}
def scan(path,exclude_git=False,partial=None):
 path=Path(path);need(path.is_absolute() and path.resolve(strict=True)==path and path.is_dir(),"canonical directory required")
 rows=[] if partial is None else partial
 def visit(p):
  tick();rows.append(item(p))
  for q in sorted(p.iterdir(),key=lambda x:x.name):
   if exclude_git and q==path/".git":continue
   if stat.S_ISDIR(q.lstat().st_mode):visit(q)
   else:rows.append(item(q))
 visit(path);return rows
def capture(label,path,exclude_git=False,single=False):
 need(label not in DOMAINS,"duplicate domain");d={"path":str(path),"exclude_git":exclude_git,"single":single,"before":None,"partial":[]};DOMAINS[label]=d
 try:d["before"]=[item(Path(path))] if single else scan(Path(path),exclude_git,d["partial"])
 finally:
  if d["before"] is None:save(E/(label+".BEFORE_PARTIAL.json"),wire(d["partial"]))
 if d["before"] is not None:d["before_ref"]=save(E/(label+".BEFORE.json"),wire(d["before"]))
 return d["before"]
def cmd(label,argv,cwd,maximum=120):
 tick();need(re.fullmatch("[A-Za-z0-9_.-]+",label) and type(argv) is list and all(type(x) is str for x in argv),"command identity")
 request={"argv":argv,"cwd":str(cwd),"environment":ENV,"deadline_ns":DEADLINE,"maximum_seconds":maximum,"cleanup_seconds":3,"started_ns":time.monotonic_ns()}
 save(E/(label+".REQUEST.json"),wire(request))
 rec={**request,"returncode":None,"timed_out":False,"cleanup_errors":[],"error":None};p=None;sp=E/(label+".stdout");ep=E/(label+".stderr")
 try:
  with sp.open("xb") as so,ep.open("xb") as se:
   p=subprocess.Popen(argv,cwd=cwd,env=ENV,stdin=subprocess.DEVNULL,stdout=so,stderr=se,start_new_session=True);rec.update(pid=p.pid,parent_pid=os.getpid())
   try:p.wait(timeout=max(.001,min(maximum,(DEADLINE-time.monotonic_ns())/1e9)))
   except subprocess.TimeoutExpired:
    rec["timed_out"]=True;end=time.monotonic()+3
    if p.poll() is None:
     need(os.getpgid(p.pid)==p.pid,"owned group differs");os.killpg(p.pid,signal.SIGKILL)
    p.wait(timeout=max(.001,end-time.monotonic()))
   rec["returncode"]=p.returncode
 except BaseException as error:rec["error"]=repr(error)
 finally:
  if p is not None:
   rec["returncode"]=p.returncode
   if p.poll() is None:
    try:
     end=time.monotonic()+3;need(os.getpgid(p.pid)==p.pid,"owned group changed");os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=max(.001,end-time.monotonic()));rec["returncode"]=p.returncode
    except BaseException as error:rec["cleanup_errors"].append(repr(error))
   try:
    try:os.waitpid(p.pid,os.WNOHANG)
    except ChildProcessError:rec["ECHILD"]=True
    else:raise ValueError("direct child still waitable")
    try:os.killpg(p.pid,0)
    except ProcessLookupError:rec["original_group_absent"]=True
    else:raise ValueError("group still exists; no late blind signal")
   except BaseException as error:rec["cleanup_errors"].append(repr(error))
  for k,path in (("stdout",sp),("stderr",ep)):
   if path.exists():
    b=path.read_bytes();need(len(b)<=16<<20,"bounded metadata stream exceeded");rec[k]={"path":str(path),**pin(b)}
  rec["finished_ns"]=time.monotonic_ns();REPORT["commands"].append(rec);save(E/(label+".RESULT.json"),wire(rec))
 tick();need(rec["returncode"]==0 and not rec["timed_out"] and rec["error"] is None and not rec["cleanup_errors"] and rec.get("ECHILD") is True and rec.get("original_group_absent") is True,"metadata command failed: "+label)
 return sp.read_bytes()
def git(label,repo,args,maximum=120):return cmd(label,[I["git"],"-C",str(repo),*args],ROOT,maximum)
def admit_repo(label,repo,expected,counts=None,raw_sha=None):
 need(repo.resolve(strict=True)==repo and (repo/".git").is_dir() and not (repo/".git").is_symlink(),"normal independent repository required")
 head=git(label+".head",repo,["rev-parse","HEAD"]).decode().strip();need(head==expected["head"],"actual Git HEAD differs")
 raw=git(label+".commit",repo,["cat-file","commit",head]);need(hashlib.sha1(b"commit "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==head,"raw commit Git object differs")
 header=raw.split(b"\n\n",1)[0].splitlines();tree=[x[5:].decode() for x in header if x.startswith(b"tree ")];parents=[x[7:].decode() for x in header if x.startswith(b"parent ")]
 need(tree==[expected["tree"]] and parents==expected["parents"],"actual tree/ordered parents differ")
 if raw_sha is not None:need(pin(raw)==raw_sha,"actual raw commit full pin differs")
 raw_ref=save(E/(label+".RAW_COMMIT.bin"),raw)
 listed=git(label+".ls-tree",repo,["ls-tree","-r","-z","--full-tree",head]);need(listed.endswith(b"\0"),"ls-tree incomplete")
 entries={}
 for line in listed[:-1].split(b"\0"):
  meta,name=line.split(b"\t",1);mode,kind,oid=meta.decode("ascii").split(" ");name=name.decode("utf-8")
  need(kind=="blob" and mode in ("100644","100755") and re.fullmatch("[0-9a-f]{40}",oid) and name not in entries and not name.startswith("/") and all(p not in ("",".","..") for p in name.split("/")),"closed source Git entry required")
  entries[name]=(mode,oid)
 source=capture(label+".SOURCE",repo,True);actual={Path(x["path"]).relative_to(repo).as_posix():x for x in source if x["kind"]!="directory"}
 need(set(actual)==set(entries),"complete source membership differs")
 logical=[];total=0
 for name,(mode,oid) in sorted(entries.items()):
  x=actual[name];need(x["kind"]=="file" and x["git_blob"]==oid,"source blob differs: "+name)
  need(stat.S_IMODE(x["native9"]["st_mode"])==(0o755 if mode=="100755" else 0o644),"source physical mode differs: "+name)
  logical.append({"path":name,"mode":mode,"bytes":x["bytes"],"sha256":x["sha256"],"git_blob":oid});total+=x["bytes"]
 if counts is not None:need((len(logical),total)==tuple(counts),"complete source count/bytes differs")
 source_ref=save(E/(label+".SOURCE_ROWS.json"),wire(logical))
 git_domain=capture(label+".GIT",repo/".git")
 shallow=git(label+".shallow",repo,["rev-parse","--is-shallow-repository"]).decode().strip()
 shallow_path=repo/".git/shallow";shallow_raw=shallow_path.read_bytes() if shallow_path.exists() else b""
 git(label+".fsck",repo,["fsck","--full","--strict"],60)
 return {"path":str(repo),"head":head,"tree":tree[0],"parents":parents,"files":len(logical),"bytes":total,"raw_commit":raw_ref,"rows":source_ref,"shallow":shallow,"shallow_bytes_base64":base64.b64encode(shallow_raw).decode(),"git_domains_members":len(git_domain)}
try:
 need(sys.version_info[:3]==(3,14,10) and platform.system()=="Linux" and platform.machine()=="x86_64","explicit Linux Python3.14.10 metadata profile required")
 need(sys.prefix==I["python_prefix"]==sys.base_prefix,"actual self-contained Python prefix differs")
 need(str(Path(sys.executable).resolve(strict=True))==I["python"],"actual executable differs")
 need(pin(Path(I["python"]).read_bytes())==I["python_pin"],"Python executable complete pin differs")
 import jsonschema,z3,yaml
 versions={name:importlib.metadata.version(name) for name in I["dependencies"]};need(versions==I["dependencies"],"fixed metadata dependencies differ")
 REPORT["tools"]={"python":sys.version,"prefix":sys.prefix,"base_prefix":sys.base_prefix,"machine":platform.machine(),"dependencies":versions,"z3_actual_version":z3.get_version_string(),"yaml_actual_version":yaml.__version__}
 capture("INPUT",ROOT/"INPUT.json",single=True);capture("RUN",ROOT/"RUN.py",single=True)
 capture("PYTHON_PREFIX",Path(I["python_prefix"]))
 capture("GIT_TOOL",Path(I["git"]),single=True);capture("LOADER",Path(I["loader"]),single=True)
 maps_raw=Path("/proc/self/maps").read_bytes();save(E/"PYTHON_MAPS_BEFORE.txt",maps_raw)
 mapped=sorted({line.split(None,5)[5].decode().strip() for line in maps_raw.splitlines() if len(line.split(None,5))==6 and line.split(None,5)[5].startswith(b"/")})
 for index,name in enumerate(mapped):capture("PYTHON_MAPPING_"+str(index),Path(name).resolve(strict=True),single=True)
 loaded=cmd("git.loader",[I["loader"],"--list",I["git"]],ROOT,15).decode()
 need("not found" not in loaded,"Git loader dependency missing")
 dependency_paths=sorted(set(re.findall(r"(/[^\s()]+)\s+\(0x[0-9a-f]+\)",loaded)))
 need(dependency_paths,"Git loader dependencies absent")
 for index,name in enumerate(dependency_paths):capture("GIT_MAPPING_"+str(index),Path(name),single=True)
 cmd("git.version",[I["git"],"--version"],ROOT,15)
 need(os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize>=I["minimum_available_bytes"],"insufficient task storage before ordinary clones")
 REPORT["donors"]={}
 REPORT["donors"]["Core"]=admit_repo("DONOR.Core",Path(I["core_donor"]),I["core"])
 REPORT["donors"]["Runtime"]=admit_repo("DONOR.Runtime",Path(I["runtime_donor"]),I["runtime_donor_identity"])
 target_core=ROOT/"ordinary-core";target_runtime=ROOT/"ordinary-runtime"
 oldmask=os.umask(0o022)
 try:
  cmd("clone.core",[I["git"],"clone","--no-local","--no-hardlinks","--no-checkout",I["core_donor"],str(target_core)],ROOT,120)
  git("checkout.core",target_core,["checkout","--detach",I["core"]["head"]])
  cmd("clone.runtime",[I["git"],"clone","--no-local","--no-hardlinks","--no-checkout",I["runtime_donor"],str(target_runtime)],ROOT,120)
  git("runtime.origin",target_runtime,["remote","set-url","origin",I["runtime_origin"]])
  git("runtime.fetch",target_runtime,["fetch","--no-tags","origin",I["runtime"]["head"]],120)
  git("checkout.runtime",target_runtime,["checkout","--detach",I["runtime"]["head"]])
 finally:os.umask(oldmask)
 REPORT["ordinary"]={}
 REPORT["ordinary"]["Core"]=admit_repo("Core",target_core,I["core"],I["core_counts"])
 REPORT["ordinary"]["Runtime"]=admit_repo("Runtime",target_runtime,I["runtime"],I["runtime_counts"],I["runtime_raw_pin"])
 REPORT["status"]="PASS_ORDINARY_EXACT_PAIR_INPUTS_ONLY"
except BaseException as error:REPORT["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
finally:
 for label,d in DOMAINS.items():
  after=[];entry={"before":d.get("before_ref"),"captured_before_complete":d["before"] is not None}
  try:
   after=[item(Path(d["path"]))] if d["single"] else scan(Path(d["path"]),d["exclude_git"],after)
   need(d["before"] is not None and after==d["before"],"domain changed or before capture incomplete")
   entry["equal"]=True
  except BaseException as error:entry["equal"]=False;entry["error"]=repr(error);REPORT["closure"].append({"domain":label,"error":repr(error)})
  try:entry["after"]=save(E/(label+".AFTER.json"),wire(after))
  except BaseException as error:entry["after_error"]=repr(error);REPORT["closure"].append({"domain":label,"save_error":repr(error)})
  REPORT["domains"][label]=entry
 try:
  maps_after=Path("/proc/self/maps").read_bytes();save(E/"PYTHON_MAPS_AFTER.txt",maps_after)
  now=sorted({line.split(None,5)[5].decode().strip() for line in maps_after.splitlines() if len(line.split(None,5))==6 and line.split(None,5)[5].startswith(b"/")})
  need(mapped is not None and now==mapped,"actual Python file mappings changed or before absent")
 except BaseException as error:REPORT["closure"].append({"mapping_error":repr(error)})
 REPORT["finished_ns"]=time.monotonic_ns();REPORT["elapsed_seconds"]=(REPORT["finished_ns"]-START)/1e9
 if REPORT["closure"] or REPORT["finished_ns"]>=DEADLINE:REPORT["status"]="FAIL"
 report_ref=save(E/"REPORT.json",wire(REPORT))
 final={"status":REPORT["status"],"report":report_ref,"actual_python":sys.version,"product_executions":0,"sdk_device_operations":0,"finished_ns":time.monotonic_ns(),"deadline_ns":DEADLINE,"ordinary":REPORT.get("ordinary"),"closure":REPORT["closure"]}
 save(ROOT/"FINAL.json",wire(final));ok=REPORT["status"]=="PASS_ORDINARY_EXACT_PAIR_INPUTS_ONLY" and time.monotonic_ns()<DEADLINE
 print(json.dumps(final,sort_keys=True),flush=True)
 raise SystemExit(0 if ok and time.monotonic_ns()<DEADLINE else 1)
