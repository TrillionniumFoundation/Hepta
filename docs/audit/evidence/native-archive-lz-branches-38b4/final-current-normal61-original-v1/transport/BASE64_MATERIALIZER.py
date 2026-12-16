import base64,hashlib,json,os,stat,sys,time
from pathlib import Path
C=json.load(sys.stdin)
H=Path(C["source"])
D=H/"git-transport-text-v1"
D.mkdir(mode=0o700)
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def stamp(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink]
rows=[]
start=time.monotonic_ns()
for p in C["parts"]:
 f=H/p["path"]
 assert not f.is_symlink()
 before=f.stat()
 assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
 b=f.read_bytes()
 assert pin(b)=={k:p[k] for k in ("bytes","sha256","git_blob")}
 s=base64.b64encode(b)
 chunks=[]
 for n,o in enumerate(range(0,len(s),63000)):
  body=s[o:o+63000];q=D/(p["path"]+".b64.%03d"%n)
  with q.open("xb") as w:w.write(body)
  q.chmod(0o400)
  chunks.append(dict(path=q.name,**pin(body)))
 assert stamp(f.stat())==stamp(before) and f.read_bytes()==b
 rows.append(dict(path=p["path"],original=pin(b),base64_bytes=len(s),chunks=chunks,source_unchanged=True))
raw=(json.dumps(rows,sort_keys=True,indent=2)+"\n").encode()
(D/"CHUNKS.json").write_bytes(raw)
result=dict(schema="hepta.audit.fixed-original-zip-base64-transport.v1",passed=True,project_imports=0,product_executions=0,source=str(H),directory=str(D),chunk_table=pin(raw),parts=[dict(path=r["path"],original=r["original"],base64_bytes=r["base64_bytes"],chunk_count=len(r["chunks"]),source_unchanged=r["source_unchanged"]) for r in rows],elapsed_ns=time.monotonic_ns()-start)
(D/"RESULT.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps(result,sort_keys=True))
