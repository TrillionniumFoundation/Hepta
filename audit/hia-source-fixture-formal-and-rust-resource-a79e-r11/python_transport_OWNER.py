import os,sys,json,hashlib,stat,time,subprocess,signal,ctypes,shlex,shutil,traceback
from pathlib import Path
START=time.monotonic()
DEADLINE=START+180
FIELDS=("st_dev","st_ino","st_uid","st_gid","st_mode","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def need(x,message):
 if not x:raise RuntimeError(message)
def native(st):return {k:getattr(st,k) for k in FIELDS}
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def wire(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()
def capture(path):
 path=Path(path);old=path.lstat();need(stat.S_ISREG(old.st_mode) and old.st_nlink==1,"ordinary single-link input: "+str(path))
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  opened=os.fstat(fd);need(native(opened)==native(old),"input changed on open")
  h=hashlib.sha256();n=0
  while True:
   need(time.monotonic()<DEADLINE,"original transport deadline")
   b=os.read(fd,1048576)
   if not b:break
   n+=len(b);h.update(b)
  need(native(os.fstat(fd))==native(old)==native(path.lstat()),"input changed during read")
 finally:os.close(fd)
 need(n==old.st_size,"full input byte count")
 return {"path":str(path),"bytes":n,"sha256":h.hexdigest(),"native9":native(old)}
def snapshot(root):
 root=Path(root);need(root.resolve(strict=True)==root and root.is_dir(),"canonical prefix required")
 files={};dirs={".":native(root.lstat())}
 for parent,dnames,fnames in os.walk(root,followlinks=False):
  dnames.sort();fnames.sort()
  for name in dnames:
   p=Path(parent)/name;st=p.lstat();need(stat.S_ISDIR(st.st_mode),"prefix directory alias refused")
   dirs[p.relative_to(root).as_posix()]=native(st)
  for name in fnames:
   p=Path(parent)/name;files[p.relative_to(root).as_posix()]=capture(p)
 need(len(files)==10072 and sum(r["bytes"] for r in files.values())==468492032,"complete original Python inventory differs")
 return {"files":files,"directories":dirs}

ROOT=Path("/home/qian-qi/HeptaRuntimeTasks/hia-fixed15-python-pocket4-to-rog-a79e-r1")
need(os.getuid()==os.geteuid() and os.getuid()>0,"ordinary operator identity required")
need(ROOT.parent.resolve(strict=True)==ROOT.parent and not ROOT.exists(),"fresh independent transport root required")
os.umask(0o077);ROOT.mkdir(mode=0o700)
E=ROOT/"metadata";E.mkdir(mode=0o700)
TMP=ROOT/"tmp";TMP.mkdir(mode=0o700)
DEST=ROOT/"python"
body=sys.stdin.buffer.read(1048577);need(len(body)<=1048576 and hashlib.sha256(body).hexdigest()==sys.argv[1],"complete transport input differs")
cfg=json.loads(body);(E/"INPUT.json").write_bytes(body)
owner=sys.orig_argv[sys.orig_argv.index("-c")+1].encode();need(hashlib.sha256(owner).hexdigest()==sys.argv[2],"actual owner source differs")
(E/"OWNER.py").write_bytes(owner);(E/"REMOTE_SNAPSHOT.py").write_text(cfg["remote_source"])
libc=ctypes.CDLL(None,use_errno=True);need(libc.prctl(36,1,0,0,0)==0,"actual subreaper required")
ENV=dict(os.environ);ENV.update(PATH="/usr/bin:/bin",LANG="C.UTF-8",LC_ALL="C.UTF-8",PYTHONDONTWRITEBYTECODE="1",PYTHONNOUSERSITE="1",TMPDIR=str(TMP))
records=[];closure=[];before=None;private=None;donor_after=None
report={"schema":"hepta.audit.private-python-cross-host-transport.v1","status":"STARTED","source_host":"pocket4","destination_host":"rog","source":cfg["source"],"destination":str(DEST),"original_report":cfg["original_report"],"original_manifest":cfg["original_manifest"],"whole_seconds":180,"cleanup_seconds":3,"product_executions":0,"closure":closure,"commands":records}
def save(name,data):
 p=E/name
 with p.open("xb") as f:need(f.write(data)==len(data),"short evidence write")
 need(p.read_bytes()==data,"full evidence readback")
 return {"path":str(p),**pin(data)}
def group_absent(pid):
 try:os.killpg(pid,0);return False
 except ProcessLookupError:return True

def command(label,argv,env=None):
 need(DEADLINE-time.monotonic()>0,"transport command deadline")
 out=E/(label+".stdout");err=E/(label+".stderr");started=time.monotonic()
 row={"label":label,"argv":argv,"started":started,"timed_out":False,"cleanup_errors":[]}
 records.append(row);p=None
 try:
  with out.open("xb") as o,err.open("xb") as e:
   p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=o,stderr=e,env=env or ENV,cwd=ROOT,start_new_session=True)
   row["pid"]=p.pid
   try:p.wait(timeout=max(0.001,DEADLINE-time.monotonic()))
   except subprocess.TimeoutExpired:
    row["timed_out"]=True
    try:os.killpg(p.pid,signal.SIGTERM)
    except ProcessLookupError:pass
   cleanup_end=min(DEADLINE,time.monotonic()+3)
   if p.poll() is None:
    try:p.wait(timeout=max(0.001,cleanup_end-time.monotonic()))
    except subprocess.TimeoutExpired:
     try:os.killpg(p.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     try:p.wait(timeout=0.5)
     except subprocess.TimeoutExpired:row["cleanup_errors"].append("leader not reaped")
   while True:
    try:
     child,_=os.waitpid(-1,os.WNOHANG)
     if child==0:
      if time.monotonic()>=cleanup_end:row["cleanup_errors"].append("remaining descendant");break
      time.sleep(0.01)
    except ChildProcessError:row["observed_echild"]=True;break
   row["returncode"]=p.returncode;row["group_absent"]=group_absent(p.pid)
 except BaseException as ex:
  row["error"]=repr(ex);raise
 finally:
  row["finished"]=time.monotonic()
  if out.exists():row["stdout"]=capture(out)
  if err.exists():row["stderr"]=capture(err)
 need(row.get("returncode")==0 and not row["timed_out"] and row.get("observed_echild") and row.get("group_absent") and not row["cleanup_errors"],"complete command failed: "+label)
 return out.read_bytes()
ssh=["/usr/bin/ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=10","hepta-pocket4","/usr/bin/python3","-I","-B","-c",shlex.quote(cfg["remote_source"])]
def logical(s):
 return {k:{"bytes":v["bytes"],"sha256":v["sha256"],"mode":stat.S_IMODE(v["native9"]["st_mode"])} for k,v in s["files"].items()}
probe="import sys,sysconfig,json,pathlib,importlib.metadata,ctypes,ssl,sqlite3,bz2,lzma,zlib,z3,jsonschema;print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'stdlib':sysconfig.get_path('stdlib'),'packages':{n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver','setuptools','wheel')},'mapped_files':sorted({x.split()[-1] for x in pathlib.Path('/proc/self/maps').read_text().splitlines() if x.split()[-1].startswith('/')})},sort_keys=True))"

try:
 need(shutil.disk_usage(ROOT).free>=4*1024**3,"finite transport storage missing")
 raw=command("DONOR_BEFORE",ssh);before=json.loads(raw)
 need(len(before["files"])==10072,"full donor before absent")
 rsync=["/usr/bin/rsync","-rlpt","--protect-args","--checksum","--timeout=60","-e","/usr/bin/ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10","hepta-pocket4:"+cfg["source"]+"/",str(DEST)+"/"]
 command("RSYNC_COMPLETE_PREFIX",rsync)
 private=snapshot(DEST);save("PRIVATE_BEFORE.json",wire(private))
 need(logical(private)==logical(before) and set(private["directories"])==set(before["directories"]),"complete transported prefix bytes/modes/directories differ")
 probe_env=dict(ENV);probe_env["PATH"]=str(DEST/"bin")+":/usr/bin:/bin"
 report["probes"]=[]
 for label,exe in [("DIRECT",str(DEST/"bin/python3.14")),("BARE","python")]:
  raw=command(label,[exe,"-I","-B","-c",probe],probe_env);d=json.loads(raw)
  need(d["version"]==[3,14,10] and d["prefix"]==d["base_prefix"]==str(DEST) and d["stdlib"]==str(DEST/"lib/python3.14"),"actual transported Python identity")
  need(d["packages"]=={"jsonschema":"4.26.0","setuptools":"78.1.1","wheel":"0.46.3","z3-solver":"4.15.4.0"},"exact four dependency pins differ")
  need(Path(d["executable"]).parent==DEST/"bin","bare Python selected outside private prefix")
  report["probes"].append(d)
 report["files"]=len(private["files"]);report["bytes"]=sum(x["bytes"] for x in private["files"].values())
 report["status"]="PASS_TRANSPORT_ONLY"
except BaseException as ex:
 report["status"]="FAIL";report["error"]=repr(ex);save("TRACEBACK.txt",traceback.format_exc().encode())
finally:
 try:
  if before is not None:
   raw=command("DONOR_AFTER",ssh);donor_after=json.loads(raw)
   need(donor_after==before,"original donor files/directories/evidence changed during transport")
 except BaseException as ex:closure.append({"domain":"donor","error":repr(ex)})
 try:
  if private is not None:
   after=snapshot(DEST);save("PRIVATE_AFTER.json",wire(after));need(after==private,"transported full prefix changed during probes")
 except BaseException as ex:closure.append({"domain":"private_prefix","error":repr(ex)})
 report["elapsed_seconds"]=time.monotonic()-START
 if closure or time.monotonic()>=DEADLINE:report["status"]="FAIL"
 report["original_donor_unchanged"]=before is not None and donor_after==before
 rp=save("REPORT.json",wire(report))
 final={"status":report["status"],"report":rp,"elapsed_seconds":time.monotonic()-START,"closure":closure,"files":report.get("files"),"bytes":report.get("bytes"),"product_executions":0}
 save("FINAL.json",wire(final));print(json.dumps(final,sort_keys=True),flush=True)
raise SystemExit(0 if final["status"]=="PASS_TRANSPORT_ONLY" and time.monotonic()<DEADLINE else 1)
