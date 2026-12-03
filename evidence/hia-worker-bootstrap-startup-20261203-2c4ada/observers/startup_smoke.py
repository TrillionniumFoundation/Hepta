from pathlib import Path
import hashlib,json,os,stat
taskroot=Path("/home/qian-qi/HeptaRuntimeTasks/hia-worker-bootstrap-create-root-desktop-20261203-2c4ada-v2")
transport=taskroot/"full-E-inputs-v2.tar";fullroot=taskroot/"full-original-inputs-v2"
def identity(p):
 s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
before=identity(transport);assert before[6]==307671040
with transport.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="f202b164d6c658dfc3d2c85d0690b10d74f760f11303309c2cb933e32fec5cd9"
metadata_raw=(fullroot/"REPORT.json").read_bytes();assert len(metadata_raw)==105115 and hashlib.sha256(metadata_raw).hexdigest()=="14f133f40cd94ef82df5b1f360937a06d8295284be09e215b15bd9b5d41a3b0c"
metadata=json.loads(metadata_raw)
assert metadata["full_release_file_count"]==364 and metadata["release_directory_mode"]==0o500
for rel,row in metadata["selected"].items():
 p=fullroot/"files"/rel;s=p.lstat();first=identity(p)
 assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==row["mode"]
 with p.open("rb") as f:observed=hashlib.file_digest(f,"sha256").hexdigest()
 assert observed==row["sha256"] and s.st_size==row["bytes"] and identity(p)==first
release_directory=fullroot/"files"/metadata["release"]
assert {p.name for p in release_directory.iterdir()}=={Path(rel).name for rel in metadata["selected"] if rel.startswith(metadata["release"]+"/")}
assert len(list(release_directory.iterdir()))==364 and stat.S_IMODE(release_directory.stat().st_mode)==0o500
assert identity(transport)==before
r={"passed":True,"scope":"revalidate the complete copied original E fixture after prior full-stat observer failure before any native execution","previous_job":"1a23b9558bc-e37d-449f","previous_assertion_included_atime":True,"immutable_identity_excludes_only_atime":True,"full_release_files":364,"release":str(release_directory),"release_mode":"0o500","archive_sha256":"f202b164d6c658dfc3d2c85d0690b10d74f760f11303309c2cb933e32fec5cd9","manifest_sha256":hashlib.sha256(metadata_raw).hexdigest()}
with (taskroot/"FULL-INPUTS-READBACK-v3.json").open("x") as f:f.write(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps(r,sort_keys=True),flush=True)


from pathlib import Path
import fcntl,hashlib,json,os,signal,stat,struct,subprocess,sys,time,traceback
base=Path("/home/qian-qi/HeptaRuntimeTasks/hia-worker-bootstrap-create-root-desktop-20261203-2c4ada-v2")
built=base/"native-build-v1";out=base/"actual-bootstrap-smoke-v3";out.mkdir(mode=0o700,exist_ok=False)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def st(p):
 s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
inputs={}
def capture(p,want=None):
 p=Path(p);before=st(p);raw=p.read_bytes();assert st(p)==before and stat.S_ISREG(before[2])
 if want is not None:assert pin(raw)==want,(str(p),pin(raw),want)
 inputs[str(p)]=(before,pin(raw));return raw
build=json.loads(capture(built/"REPORT.json",{"bytes":28762,"sha256":"0aa59c59e3ddd84c99b83d07b8d46fb73f47d125fefa1c7d4919d37b126c42d7"}));assert build["passed"] is True
origroot=base/"full-original-inputs-v2";origin=json.loads(capture(origroot/"REPORT.json"));release=origroot/"files"/origin["release"]
for path,row in origin["selected"].items():
 if path.startswith(origin["release"]+"/"):capture(origroot/"files"/path,{k:row[k] for k in ("bytes","sha256")})
assert stat.S_IMODE(release.stat().st_mode)==0o500 and len(list(release.iterdir()))==364
config=capture(origroot/"bootstrap-config.bin",origin["configuration"]);docs=capture(origroot/"bootstrap-documents.bin",origin["document_pack"])
names=origin["role_order"][1:]
images={name:capture(release/name,{k:origin["selected"][origin["release"]+"/"+name][k] for k in ("bytes","sha256")}) for name in names}
programs={name:capture(row["path"],{k:row[k] for k in ("bytes","sha256")}) for name,row in build["packs"].items()}
def sealed(data):
 fd=os.memfd_create("hia-bootstrap-component",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);at=0
 while at<len(data):at+=os.write(fd,data[at:])
 os.lseek(fd,0,os.SEEK_SET);fcntl.fcntl(fd,getattr(fcntl,"F_ADD_SEALS",1033),15)
 assert fcntl.fcntl(fd,getattr(fcntl,"F_GET_SEALS",1034))&15==15
 return fd
calls=[];r={"schema":"hepta.bootstrap-root-actual-carrier-smoke.v1","scope":"actual original/new bootstrap carrier, immutable original E roles/config/docs; new private roots on Desktop, no Worker business key or E qualification","limits":{"work_seconds":120,"cleanup_seconds":3},"calls":calls,"passed":False}
def run(label,program,precreate):
 folder=out/label;folder.mkdir(mode=0o700);state=folder/"private-state"
 if precreate:state.mkdir(mode=0o700)
 assert state.exists()==precreate
 opened=[];timed=False;cleanup_error=None
 try:
  executable=sealed(programs[program]);opened.append(executable)
  source=sealed(config);opened.append(source);pack=sealed(docs);opened.append(pack)
  rolefds=[]
  for name in names:fd=sealed(images[name]);opened.append(fd);rolefds.append(fd)
  stdoutfd=os.memfd_create("hia-bootstrap-output",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);opened.append(stdoutfd)
  stderrfd=os.memfd_create("hia-bootstrap-errors",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);opened.append(stderrfd)
  argv=["/proc/self/fd/"+str(executable),str(state),str(release),str(pack),*[str(fd) for fd in rolefds]]
  command=["/usr/bin/strace","-f","-qq","-s","4096","-yy","-e","trace=execve,execveat,openat,newfstatat,fstat,mkdirat,getdents64,flock,fsync,exit,exit_group","-o",str(folder/"native.trace"),*argv]
  (folder/"command.json").write_text(json.dumps({"argv":argv,"command":command,"program":program,"role_order":names,"precreated":precreate},indent=2)+"\n")
  started=time.monotonic_ns()
  p=subprocess.Popen(command,stdin=source,stdout=stdoutfd,stderr=stderrfd,pass_fds=(executable,pack,*rolefds),env={"PATH":"","LANG":"C"},start_new_session=True,cwd=folder)
  try:rc=p.wait(timeout=120)
  except subprocess.TimeoutExpired:
   timed=True
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   try:rc=p.wait(timeout=3)
   except BaseException as e:cleanup_error=repr(e);rc=None
  elapsed=time.monotonic_ns()-started
  assert os.fstat(stdoutfd).st_size<=32768 and os.fstat(stderrfd).st_size<=65536
  stdout=os.pread(stdoutfd,os.fstat(stdoutfd).st_size,0);stderr=os.pread(stderrfd,os.fstat(stderrfd).st_size,0)
  seals=fcntl.fcntl(stdoutfd,getattr(fcntl,"F_GET_SEALS",1034))
  (folder/"stdout.bin").write_bytes(stdout);(folder/"stderr.bin").write_bytes(stderr)
 finally:
  for fd in reversed(opened):os.close(fd)
 trace=(folder/"native.trace").read_bytes();files=[]
 if state.exists():
  for p in sorted(state.rglob("*")):
   ss=p.lstat()
   if stat.S_ISREG(ss.st_mode):files.append({"path":p.relative_to(state).as_posix(),**pin(p.read_bytes())})
   else:assert stat.S_ISDIR(ss.st_mode)
 row={"label":label,"program":program,"state":str(state),"precreated":precreate,"exists_after":state.exists(),"mode_after":oct(stat.S_IMODE(state.stat().st_mode)) if state.exists() else None,"returncode":rc,"timed_out":timed,"cleanup_error":cleanup_error,"elapsed_ns":elapsed,"stdout_seals":seals,"stdout":pin(stdout),"stderr":pin(stderr),"stderr_utf8":stderr.decode(),"trace":pin(trace),"file_count":len(files),"files":files}
 calls.append(row);(folder/"REPORT.json").write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
 print(json.dumps({k:v for k,v in row.items() if k!="files"},sort_keys=True),flush=True)
 return row,stdout
try:
 oldmissing,_=run("old-missing-root","old",False)
 assert oldmissing["returncode"]==4 and not oldmissing["exists_after"] and oldmissing["stdout"]["bytes"]==0 and not oldmissing["timed_out"]
 oldexisting,expected=run("old-precreated-0700","old",True)
 assert oldexisting["returncode"]==0 and oldexisting["stderr"]["bytes"]==0 and oldexisting["stdout_seals"]==15 and expected[:8]==b"HIADMT01"
 for label,precreate in [("new-missing-root",False),("new-precreated-0700",True)]:
  result,stdout=run(label,"new",precreate)
  assert result["returncode"]==0 and not result["timed_out"] and result["cleanup_error"] is None and result["stderr"]["bytes"]==0 and result["stdout_seals"]==15
  assert result["mode_after"]=="0o700" and stdout==expected
  assert [x for x in result["files"] if x["path"].startswith("artifacts/")]==[x for x in oldexisting["files"] if x["path"].startswith("artifacts/")]
 for path,(before,want) in inputs.items():assert st(Path(path))==before and pin(Path(path).read_bytes())==want
 r["inputs_unchanged"]=True;r["new_missing_matches_original_precreated_output_and_artifact_bytes"]=True;r["passed"]=True
except BaseException as e:r["error"]=repr(e);r["traceback"]=traceback.format_exc()
r["inputs"]=[{"path":p,"stat":v[0],**v[1]} for p,v in sorted(inputs.items())]
raw=(json.dumps(r,indent=2,sort_keys=True)+"\n").encode();(out/"REPORT.json").write_bytes(raw)
print(json.dumps({"report":str(out/"REPORT.json"),"pin":pin(raw),"passed":r["passed"],"error":r.get("error")},sort_keys=True),flush=True)
sys.exit(0 if r["passed"] else 1)
