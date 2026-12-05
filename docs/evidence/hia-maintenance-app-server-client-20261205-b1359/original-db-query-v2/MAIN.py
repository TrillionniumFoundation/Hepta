"""Read only the terminated original public-fixture thread's private log records."""
from hashlib import sha256
import json,os,re,resource,signal,sqlite3,stat,time
from pathlib import Path
START=time.monotonic_ns()
PATH=Path("/tmp/hia-maintenance-native-app-server-preflight-desktop-20261205-b1359-v2/state/logs_2.sqlite")
THREAD="01a24424-7079-7030-8a88-fc1d2a6b26d6"
EXPECTED="aae6236204d1cf6902c2750c6e87c0c937a6bdebb00bd603145b77925761baba"
def need(x,m):
 if not x:raise ValueError(m)
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,str(s.st_mtime_ns),str(s.st_ctime_ns)]
def read():
 for p in PATH.parents:need(stat.S_ISDIR(p.lstat().st_mode),"canonical fixed parents")
 fd=os.open(PATH,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==49152,"fixed original DB extent")
  raw=b""
  while True:
   block=os.read(fd,65536)
   if not block:break
   raw+=block;need(len(raw)<=49152,"bounded DB")
  need(stamp(s)==stamp(os.fstat(fd))==stamp(PATH.lstat()) and sha256(raw).hexdigest()==EXPECTED,"fixed original DB changed")
  return raw,stamp(s)
 finally:os.close(fd)
resource.setrlimit(resource.RLIMIT_CORE,(0,0));signal.alarm(25)
raw,physical=read()
need(not PATH.with_name(PATH.name+"-wal").exists(),"original log WAL must be absent after native close")
connection=sqlite3.connect(PATH.as_uri()+"?mode=ro&immutable=1",uri=True,timeout=1)
connection.execute("PRAGMA query_only=ON")
rows=connection.execute("SELECT id,ts,ts_nanos,level,target,feedback_log_body FROM logs WHERE thread_id=? ORDER BY id LIMIT 257",(THREAD,)).fetchall()
need(len(rows)<=256,"bounded exact original thread records")
out=[]
for identifier,ts,ns,level,target,body in rows:
 need(type(body) in (str,type(None)),"log body type")
 body=body or "";need(len(body.encode())<=65536,"bounded selected body")
 matches=[]
 for match in re.finditer(r"\b(input_tokens|output_tokens|cached_input_tokens|cache_write_input_tokens|reasoning_output_tokens|total_tokens|totalTokens|inputTokens|outputTokens|cachedInputTokens|cacheWriteInputTokens|reasoningOutputTokens)\b\s*[=:]\s*(\d{1,19})\b",body):
  matches.append({"field":match.group(1),"decimal":match.group(2)})
 out.append({"id":str(identifier),"ts":str(ts),"ts_nanos":str(ns),"level":level,"target":target,"body_pin":{"bytes":len(body.encode()),"sha256":sha256(body.encode()).hexdigest()},"counter_candidates":matches})
connection.close()
need(read()==(raw,physical),"original private log DB changed during projection")
print(json.dumps({"schema":"hepta.original-public-preflight-log-projection.v1","original_job":"1a244244033-e37d-cfd4","thread_id":THREAD,"source_db":{"bytes":len(raw),"sha256":EXPECTED,"physical":physical},"selected_rows":out,"raw_log_bodies_published":False,"credentials_read":False,"model_requests":0,"original_model_usage_qualified":False,"missing_log_counter_is_not_zero_usage":True,"elapsed_ns":str(time.monotonic_ns()-START)},sort_keys=True,indent=2))
