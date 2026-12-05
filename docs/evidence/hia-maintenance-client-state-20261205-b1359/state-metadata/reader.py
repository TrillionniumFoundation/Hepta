"""Read only backfill status and row counts from this task's closed private state database."""
from hashlib import sha256
import json,os,re,signal,sqlite3,stat,time
from pathlib import Path
start=time.monotonic_ns()
signal.signal(signal.SIGALRM,lambda a,b:(_ for _ in ()).throw(TimeoutError("log metadata deadline")))
signal.alarm(20);os.umask(0o077)
source=Path("/tmp/hia-maintenance-client-state-prepare-desktop-20261205-b1359-v1/state")
target=Path("/tmp/hia-client-prepared-backfill-metadata-20261205-b1359-v1")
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
for name in ("state_5.sqlite","state_5.sqlite-wal"):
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
connection=sqlite3.connect((target/"state_5.sqlite").as_uri()+"?mode=ro",uri=True,timeout=2)
connection.execute("PRAGMA query_only=ON")
thread_count=connection.execute("SELECT count(*) FROM threads").fetchone()[0]
state=[{"id":row[0],"status":row[1],"last_success_at":None if row[2] is None else str(row[2]),"updated_at":str(row[3])}
 for row in connection.execute("SELECT id,status,last_success_at,updated_at FROM backfill_state ORDER BY id")]
need(len(state)==1 and state[0]["id"]==1,"original backfill singleton")
connection.close()
for name,value in originals.items():need(read(source/name)==value,"original log changed during copy read")
report={"schema":"hepta.client-startup-backfill-metadata.v1","original_job":"1a243dfe4af-e37d-cb7f",
 "originals":pins,"original_files_unchanged":True,"query_scope":"Only this task database backfill status and aggregate thread count; no message, thread id, account or credential values returned.",
 "backfill":state,"thread_row_count":thread_count,
 "native_executions":0,"model_requests":0,"credential_files_read":0,"new_private_copy":str(target),
 "elapsed_ns":str(time.monotonic_ns()-start)}
signal.alarm(0);print(json.dumps(report,sort_keys=True,indent=2))
