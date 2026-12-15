"""Create two bounded ASCII transport windows from the same retained capsule."""
import base64,fcntl,hashlib,json,os,stat,sys
from pathlib import Path
request=json.loads(sys.stdin.read())
source=Path(request["source"]);destination=Path(request["destination"])
assert source==Path("/home/qq/hia-audit-38b4-20261213/core03-input-transport-v2/payload.tar.xz")
assert destination.parent==Path("/home/qq/hia-audit-38b4-20261213") and destination.name.startswith("core03-ascii-transport-v1-p")
assert len(request["parts"])==2 and len({r["index"] for r in request["parts"]})==2
def version(s):return ":".join(map(str,(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)))
def digest(raw):return hashlib.sha256(raw).hexdigest()
def regular(s):assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o400
fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
try:
 before=os.fstat(fd);regular(before);assert version(before)==request["version"]
 whole=hashlib.sha256()
 while block:=os.read(fd,1048576):whole.update(block)
 assert whole.hexdigest()==request["sha256"] and before.st_size==request["bytes"]
 encoded=[]
 for row in request["parts"]:
  assert row["offset"]==row["index"]*1048576 and row["bytes"]==min(1048576,before.st_size-row["offset"]) and row["bytes"]>0
  raw=os.pread(fd,row["bytes"],row["offset"])
  assert len(raw)==row["bytes"] and digest(raw)==row["sha256"] and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["git_blob"]
  for i,at in enumerate(range(0,len(raw),49152)):
   text=base64.b64encode(raw[at:at+49152])
   assert 0<len(text)<=65536
   encoded.append((f"part-{row['index']:03d}/text-{i:02d}.b64",text,row["index"],at))
 assert version(os.fstat(fd))==request["version"]==version(os.stat(source,follow_symlinks=False))
finally:os.close(fd)
lockpath=destination.parent/"transport-capacity.lock"
lock=os.open(lockpath,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
try:
 st=os.fstat(lock);assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600
 fcntl.flock(lock,fcntl.LOCK_EX)
 v=os.statvfs(destination.parent);available=v.f_bavail*v.f_frsize
 needed=sum(len(row[1]) for row in encoded)
 assert available-needed-1048576>=256*1024*1024,"preserve 256 MiB after transport window"
 os.umask(0o077);destination.mkdir(mode=0o700)
 def save(path,raw):
  handle=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(handle,"wb") as out:
   out.write(raw);out.flush();os.fchmod(out.fileno(),0o400);os.fsync(out.fileno())
  assert path.read_bytes()==raw
  current=path.stat(follow_symlinks=False);regular(current)
  return dict(bytes=len(raw),sha256=digest(raw),version=version(current))
 files=[]
 for name,raw,index,offset in encoded:
  path=destination/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  files.append(dict(path=name,index=index,raw_offset=offset,**save(path,raw)))
 v=os.statvfs(destination.parent)
 result=dict(schema="hepta.audit.capsule-ascii-window.v1",passed=True,source=str(source),source_version=request["version"],
  source_sha256=request["sha256"],source_bytes=request["bytes"],root=str(destination),parts=request["parts"],files=files,
  free_before=available,free_after=v.f_bavail*v.f_frsize,encoded_bytes=needed,file_count=len(files))
 raw=(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode()
 pin=save(destination/"RESULT.json",raw)
 print(json.dumps(dict(passed=True,root=str(destination),result=pin,encoded_bytes=needed),sort_keys=True),flush=True)
finally:os.close(lock)
