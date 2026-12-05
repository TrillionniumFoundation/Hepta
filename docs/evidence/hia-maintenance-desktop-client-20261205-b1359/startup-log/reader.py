"""Read only startup log metadata from a private copy of this task's closed client database."""
from hashlib import sha256
import json,os,re,signal,sqlite3,stat,time
from pathlib import Path
start=time.monotonic_ns()
signal.signal(signal.SIGALRM,lambda a,b:(_ for _ in ()).throw(TimeoutError("log metadata deadline")))
signal.alarm(20);os.umask(0o077)
source=Path("/tmp/hia-maintenance-client-config-desktop-20261205-b1359-v1/state")
target=Path("/tmp/hia-client-startup-log-metadata-20261205-b1359-v1")
def need(v,m):
 if not v:raise ValueError(m)
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,str(s.st_mtime_ns),str(s.st_ctime_ns)]
def read(path):
 for parent in reversed(path.parents):need(stat.S_ISDIR(parent.lstat().st_mode),"noncanonical parent")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  before=os.fstat(fd);need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=8<<20,"bounded private log")
  raw=b""
  while True:
   block=os.read(fd,65536)
   if not block:break
   raw+=block;need(len(raw)<=8<<20,"extent")
  need(stamp(before)==stamp(os.fstat(fd))==stamp(path.lstat()),"original log changed")
  return raw,stamp(before)
 finally:os.close(fd)
target.mkdir(mode=0o700)
need(target.resolve(strict=True)==target,"new private copy path")
originals={};pins={}
for name in ("logs_2.sqlite","logs_2.sqlite-wal"):
 raw,physical=read(source/name);originals[name]=(raw,physical)
 fd=os.open(target/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 try:
  view=memoryview(raw)
  while view:
   n=os.write(fd,view);need(n>0,"short log copy");view=view[n:]
  os.fsync(fd)
 finally:os.close(fd)
 need((target/name).read_bytes()==raw,"private copied bytes differ")
 pins[name]={"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"physical":physical}
connection=sqlite3.connect((target/"logs_2.sqlite").as_uri()+"?mode=ro",uri=True,timeout=2)
connection.execute("PRAGMA query_only=ON")
count=connection.execute("SELECT count(*) FROM logs").fetchone()[0]
need(count<=100000,"bounded startup log inventory")
def safe(value):
 if value is None:return None
 if isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9_:/.\-]{0,512}",value):return value
 return {"sha256":sha256(str(value).encode()).hexdigest()}
groups=[]
for level,module,file,line,n in connection.execute(
 "SELECT level,target,file,line,count(*) FROM logs GROUP BY level,target,file,line ORDER BY count(*) DESC LIMIT 128"):
 groups.append({"level":safe(level),"target":safe(module),"file":safe(file),"line":line,"count":n})
latest=[]
for id,ts,ns,level,module,file,line,length in connection.execute(
 "SELECT id,ts,ts_nanos,level,target,file,line,length(feedback_log_body) FROM logs ORDER BY id DESC LIMIT 24"):
 latest.append({"id":str(id),"ts":str(ts),"ts_nanos":str(ns),"level":safe(level),"target":safe(module),
  "file":safe(file),"line":line,"message_bytes":length})
patterns={}
for term in ("timed out","timeout","initialize","backfill","migration","error","warn","failed","parse","remote control","stdio"):
 patterns[term]=connection.execute("SELECT count(*) FROM logs WHERE instr(lower(feedback_log_body),?)>0",(term,)).fetchone()[0]
connection.close()
for name,value in originals.items():need(read(source/name)==value,"original log changed during copy read")
report={"schema":"hepta.client-startup-log-metadata.v1","original_job":"1a243cb411b-e37d-c9ce",
 "originals":pins,"original_files_unchanged":True,"query_scope":"Only this task's logs table; no body, thread id, account or credential values returned.",
 "log_count":count,"source_groups":groups,"latest_metadata":latest,"literal_row_counts":patterns,
 "native_executions":0,"model_requests":0,"credential_files_read":0,"new_private_copy":str(target),
 "elapsed_ns":str(time.monotonic_ns()-start)}
signal.alarm(0);print(json.dumps(report,sort_keys=True,indent=2))
