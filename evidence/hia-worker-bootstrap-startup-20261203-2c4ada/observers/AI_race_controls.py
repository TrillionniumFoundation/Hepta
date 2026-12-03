from pathlib import Path,PurePosixPath
import hashlib,json,os,stat,tarfile
os.umask(0o077)
taskroot=Path("/home/qq/HeptaRuntimeTasks/hia-worker-bootstrap-create-root-ai395-20261203-2c4ada-v1")
transport=taskroot/"full-E-inputs-v2.tar";before=transport.stat()
assert before.st_size==307671040
with transport.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="f202b164d6c658dfc3d2c85d0690b10d74f760f11303309c2cb933e32fec5cd9"
fullroot=taskroot/"full-original-inputs-v2";fullroot.mkdir(mode=0o700,exist_ok=False)
seen=set()
with tarfile.open(transport,"r:") as tf:
 for member in tf:
  rel=PurePosixPath(member.name)
  assert member.isfile() and not rel.is_absolute() and ".." not in rel.parts and member.name not in seen
  seen.add(member.name);data=tf.extractfile(member).read();assert len(data)==member.size
  target=fullroot/member.name;target.parent.mkdir(parents=True,exist_ok=True)
  with target.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.chmod(target,member.mode&0o777)
metadata_raw=(fullroot/"REPORT.json").read_bytes();assert len(metadata_raw)==105115 and hashlib.sha256(metadata_raw).hexdigest()=="14f133f40cd94ef82df5b1f360937a06d8295284be09e215b15bd9b5d41a3b0c"
metadata=json.loads(metadata_raw);assert metadata["full_release_file_count"]==364 and metadata["release_directory_mode"]==0o500
assert seen=={"REPORT.json","bootstrap-config.bin","bootstrap-documents.bin",*("files/"+p for p in metadata["selected"])}
for rel,row in metadata["selected"].items():
 target=fullroot/"files"/rel;data=target.read_bytes();s=target.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==row["mode"]
 assert len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"]
release_directory=fullroot/"files"/metadata["release"];assert len(list(release_directory.iterdir()))==364
os.chmod(release_directory,metadata["release_directory_mode"])
assert stat.S_IMODE(release_directory.stat().st_mode)==0o500
after=transport.stat()
assert tuple(getattr(before,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns'))==tuple(getattr(after,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns'))
materialization={"passed":True,"scope":"cross-host exact archived bytes and original regular-file/release directory modes; no install execution","archive_bytes":before.st_size,"archive_sha256":"f202b164d6c658dfc3d2c85d0690b10d74f760f11303309c2cb933e32fec5cd9","full_release_files":364,"release":str(release_directory),"release_mode":"0o500","manifest_sha256":hashlib.sha256(metadata_raw).hexdigest()}
(fullroot/"MATERIALIZATION.json").write_text(json.dumps(materialization,indent=2,sort_keys=True)+"\n");print(json.dumps(materialization,sort_keys=True),flush=True)

from pathlib import Path
import fcntl,hashlib,json,os,re,signal,stat,struct,subprocess,sys,time,traceback
base=Path("/home/qq/HeptaRuntimeTasks/hia-worker-bootstrap-create-root-ai395-20261203-2c4ada-v1")
built=base/"native-build-v1";out=base/"actual-bootstrap-race-controls-v1"
out.mkdir(mode=0o700,exist_ok=False);(out/"calls").mkdir(mode=0o700);(out/"states").mkdir(mode=0o700)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def ident(p):
 s=p.lstat();return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
inputs={}
def capture(p,want=None):
 p=Path(p);before=ident(p);raw=p.read_bytes();assert ident(p)==before and stat.S_ISREG(before[2])
 if want is not None:assert pin(raw)==want,(str(p),pin(raw),want)
 inputs[str(p)]=(before,pin(raw));return raw
# Native producer report remains pinned on the original Desktop component; this host receives its exact output bytes.
origroot=base/"full-original-inputs-v2";origin=json.loads(capture(origroot/"REPORT.json",{"bytes":105115,"sha256":"14f133f40cd94ef82df5b1f360937a06d8295284be09e215b15bd9b5d41a3b0c"}));release=origroot/"files"/origin["release"]
for path,row in origin["selected"].items():
 if path.startswith(origin["release"]+"/"):capture(origroot/"files"/path,{k:row[k] for k in ("bytes","sha256")})
assert stat.S_IMODE(release.stat().st_mode)==0o500 and len(list(release.iterdir()))==364
config=capture(origroot/"bootstrap-config.bin",origin["configuration"]);docs=capture(origroot/"bootstrap-documents.bin",origin["document_pack"])
names=origin["role_order"][1:];images={name:capture(release/name,{k:origin["selected"][origin["release"]+"/"+name][k] for k in ("bytes","sha256")}) for name in names}
program=capture(base/"new-hia-agent-discovery-bootstrap-carrier",{"bytes":170114,"sha256":"48d64cbbc64f25e27f242961d5125b3c8ac2adebdda050f87c5422ec8991fb3a"})
def sealed(raw):
 fd=os.memfd_create("hia-bootstrap-control",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);at=0
 while at<len(raw):at+=os.write(fd,raw[at:])
 os.lseek(fd,0,os.SEEK_SET);fcntl.fcntl(fd,getattr(fcntl,"F_ADD_SEALS",1033),15);assert fcntl.fcntl(fd,getattr(fcntl,"F_GET_SEALS",1034))&15==15
 return fd
def snapshot(p):
 if not p.exists() and not p.is_symlink():return None
 records=[]
 def take(path,rel):
  ss=path.lstat();row={"path":rel,"identity":ident(path)}
  if stat.S_ISLNK(ss.st_mode):row["target"]=os.readlink(path)
  elif stat.S_ISREG(ss.st_mode):row.update(pin(path.read_bytes()))
  elif stat.S_ISDIR(ss.st_mode):
   records.append(row)
   for child in sorted(path.iterdir()):take(child,rel+"/"+child.name)
   return
  else:raise AssertionError(("unexpected node",str(path)))
  records.append(row)
 take(p,".");return records
calls=[];report={"schema":"hepta.bootstrap-root-filesystem-controls.v1","scope":"three actual kernel EEXIST controls on AI395; exact original E release copy and the same 170114-byte candidate; prior Desktop timeout retained separately; not a common installation qualification","limits":{"work_seconds":120,"cleanup_seconds":3},"calls":calls,"passed":False}
def run(label,state,*,success,inject=None,race=None,watch=None):
 folder=out/"calls"/label;folder.mkdir(mode=0o700);tracepath=folder/"native.trace";opened=[];triggered=False;timed=False;cleanup_error=None
 watched=Path(state) if watch is None else watch;before=snapshot(watched)
 try:
  executable=sealed(program);opened.append(executable);source=sealed(config);opened.append(source);pack=sealed(docs);opened.append(pack);fds=[]
  for name in names:fd=sealed(images[name]);opened.append(fd);fds.append(fd)
  stdoutfd=os.memfd_create("hia-bootstrap-control-output",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);opened.append(stdoutfd)
  stderrfd=os.memfd_create("hia-bootstrap-control-errors",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING);opened.append(stderrfd)
  argv=["/proc/self/fd/"+str(executable),state,str(release),str(pack),*[str(fd) for fd in fds]]
  command=["/usr/bin/strace","-f","-qq","-s","4096","-yy","-e","trace=execve,execveat,openat,newfstatat,fstat,mkdirat,getdents64,flock,fsync,exit,exit_group"]
  if inject:command+=["-e","inject="+inject]
  command+=["-o",str(tracepath),*argv]
  (folder/"command.json").write_text(json.dumps({"command":command,"argv":argv,"role_order":names,"success_expected":success,"controlled_race":race is not None},indent=2)+"\n")
  start=time.monotonic_ns();deadline=time.monotonic()+120
  p=subprocess.Popen(command,stdin=source,stdout=stdoutfd,stderr=stderrfd,pass_fds=(executable,pack,*fds),cwd=folder,env={"PATH":"","LANG":"C"},start_new_session=True)
  if race:
   while p.poll() is None and time.monotonic()<deadline:
    if tracepath.exists():
     text=tracepath.read_text()
     if any("openat(" in line and json.dumps(state) in line and "ENOENT" in line for line in text.splitlines()):
      race();triggered=True;break
    time.sleep(.005)
  try:rc=p.wait(timeout=max(.001,deadline-time.monotonic()))
  except subprocess.TimeoutExpired:
   timed=True
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   try:rc=p.wait(timeout=3)
   except BaseException as e:cleanup_error=repr(e);rc=None
  elapsed=time.monotonic_ns()-start
  assert os.fstat(stdoutfd).st_size<=32768 and os.fstat(stderrfd).st_size<=65536
  stdout=os.pread(stdoutfd,os.fstat(stdoutfd).st_size,0);stderr=os.pread(stderrfd,os.fstat(stderrfd).st_size,0);seals=fcntl.fcntl(stdoutfd,getattr(fcntl,"F_GET_SEALS",1034))
  (folder/"stdout.bin").write_bytes(stdout);(folder/"stderr.bin").write_bytes(stderr)
 finally:
  for fd in reversed(opened):os.close(fd)
 after=snapshot(watched);trace=tracepath.read_bytes();lines=trace.decode().splitlines();creation=[line for line in lines if "mkdirat(" in line]
 row={"label":label,"state":state,"watched":str(watched),"success_expected":success,"returncode":rc,"timed_out":timed,"cleanup_error":cleanup_error,"elapsed_ns":elapsed,"stdout":pin(stdout),"stdout_seals":seals,"stderr":pin(stderr),"stderr_utf8":stderr.decode(),"trace":pin(trace),"root_create_syscalls":creation,"controlled_race_triggered":triggered,"before":before,"after":after}
 calls.append(row);(folder/"REPORT.json").write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
 print(json.dumps({k:v for k,v in row.items() if k not in ("before","after","root_create_syscalls")},sort_keys=True),flush=True)
 assert not timed and cleanup_error is None
 if race:assert triggered and any("EEXIST" in line for line in creation)
 if success:
  assert rc==0 and not stderr and seals==15 and stdout[:8]==b"HIADMT01" and Path(state).is_dir() and stat.S_IMODE(Path(state).stat().st_mode)==0o700
 else:assert rc==4 and not stdout
 return row,stdout
try:
 target=out/"states"/"symlink-target";target.mkdir(mode=0o700);(target/"sentinel").write_bytes(b"unchanged\n")
 # Actual kernel EEXIST races. The strace delay changes only scheduling in this control.
 state=out/"states"/"race-valid"
 row,_=run("race-EEXIST-valid",str(state),success=True,inject="mkdirat:delay_enter=500ms:when=1",race=lambda:state.mkdir(mode=0o700))
 state=out/"states"/"race-unsafe"
 def unsafe():state.mkdir(mode=0o720);os.chmod(state,0o720)
 row,_=run("race-EEXIST-unsafe",str(state),success=False,inject="mkdirat:delay_enter=500ms:when=1",race=unsafe)
 assert Path(state).is_dir() and stat.S_IMODE(Path(state).stat().st_mode)==0o720 and list(state.iterdir())==[]
 state=out/"states"/"race-symlink";target_before=snapshot(target)
 row,_=run("race-EEXIST-symlink",str(state),success=False,inject="mkdirat:delay_enter=500ms:when=1",race=lambda:state.symlink_to(target,target_is_directory=True))
 assert state.is_symlink() and snapshot(target)==target_before
 # Every immutable installed input and source-builder result still matches.
 for path,(before,want) in inputs.items():assert ident(Path(path))==before and pin(Path(path).read_bytes())==want
 report["inputs_unchanged"]=True;report["actual_kernel_EEXIST_controls"]=3;report["passed"]=True
except BaseException as e:report["error"]=repr(e);report["traceback"]=traceback.format_exc()
report["inputs"]=[{"path":p,"identity":v[0],**v[1]} for p,v in sorted(inputs.items())]
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode();(out/"REPORT.json").write_bytes(raw)
print(json.dumps({"report":str(out/"REPORT.json"),**pin(raw),"passed":report["passed"],"error":report.get("error"),"call_count":len(calls)}),flush=True)
sys.exit(0 if report["passed"] else 1)
