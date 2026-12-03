import gzip,hashlib,io,json,os,shutil,stat,tarfile,time
from pathlib import Path
ROOT=Path("/home/qian-qi/HeptaRuntimeTasks/hia-cold-decoder-inline-20261203-2c4ada-v1")
OUT=Path("/home/qian-qi/HeptaRuntimeTasks/hia-cold-decoder-inline-originals-20261203-2c4ada-v1")
OUT.mkdir(mode=0o700,exist_ok=False)
fields=("st_dev","st_ino","st_size","st_mode","st_uid","st_gid","st_nlink","st_mtime_ns","st_ctime_ns")
def identity(s):return {k:getattr(s,k) for k in fields}
def sha(b):return hashlib.sha256(b).hexdigest()
def js(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def read(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid()
  chunks=[]
  while True:
   b=os.read(fd,1<<20)
   if not b:break
   chunks.append(b)
  b=b"".join(chunks);after=os.fstat(fd);assert identity(a)==identity(after)==identity(p.lstat())
  assert len(b)==a.st_size;return b,identity(a)
 finally:os.close(fd)
nodes={}
def add_tree(p,name):
 st=p.lstat();assert st.st_uid==os.getuid()
 assert name not in nodes
 if stat.S_ISDIR(st.st_mode):
  nodes[name]={"path":str(p),"kind":"directory","stat":identity(st)}
  for child in sorted(p.iterdir(),key=lambda x:x.name):add_tree(child,name+"/"+child.name)
 elif stat.S_ISREG(st.st_mode):
  b,seen=read(p);nodes[name]={"path":str(p),"kind":"file","stat":seen,"bytes":len(b),"sha256":sha(b)}
 else:raise AssertionError((str(p),"nonregular input"))
began=time.monotonic_ns()
for child in sorted(ROOT.iterdir(),key=lambda x:x.name):
 if child.name!="source":add_tree(child,"task/"+child.name)
changed=["tools/hia_cold_codec_loops.py","tests/test_hia_cold_decoder_inline.py",
 "tests/test_hia_cold_codec_loops.py","tools/qualify_hia_cold_decoder_inline.py",
 "examples/hia_bootstrap/cold_master_archive.hepta","examples/hia_bootstrap/cold_qualification_driver.hepta"]
for relative in changed:
 add_tree(ROOT/"source"/relative,"source-changes/"+relative)
jobroot=Path("/home/qian-qi/.local/state/hepta-runtime-mac-worker/jobs")
jobs=["1a23ddeb43d-e37d-6997","1a23ddf9752-e37d-69a1","1a23de21c0f-e37d-69b9",
 "1a23de374bb-e37d-69be","1a23dead739-e37d-69f8","1a23deb2459-e37d-69fd",
 "1a23df3ecda-e37d-6a3b","1a23df5420a-e37d-6a45","1a23df73aab-e37d-6a55"]
for job in jobs:add_tree(jobroot/job,"jobs/rog/"+job)
total=sum(r.get("bytes",0) for r in nodes.values())
assert shutil.disk_usage(OUT).free>total*2+(128<<20)
index={"schema":"hepta.hia.cold-decoder-originals-index.v1","scope":"all component task originals except Git-backed full source clone, plus six exact changed sources and nine original durable job directories; no native re-execution",
 "source_commit":"f053de4c188778484d1f7ca890c49f8186dab534","source_tree":"7d0909b46d22241972ed244d0f4aaccf1c9f3fb7",
 "plan_commit":"e1dd729a01bc14b7d46c6263274a9a34be022993","original_root":str(ROOT),
 "file_count":sum(r["kind"]=="file" for r in nodes.values()),"node_count":len(nodes),
 "logical_bytes":total,"nodes":nodes,"atime_excluded":"reading is allowed to update access time; all other captured identities remain exact"}
index_raw=js(index);(OUT/"INDEX.json").write_bytes(index_raw);(OUT/"INDEX.json").chmod(0o400)
archive=OUT/"component-originals.tar.gz"
class Meter:
 def __init__(self,f):self.f=f;self.h=hashlib.sha256();self.n=0
 def write(self,b):self.h.update(b);self.n+=len(b);return self.f.write(b)
 def flush(self):return self.f.flush()
with archive.open("xb") as f:
 with gzip.GzipFile(fileobj=f,mode="wb",compresslevel=1,mtime=0) as gz:
  stream=Meter(gz)
  with tarfile.open(fileobj=stream,mode="w|",format=tarfile.PAX_FORMAT) as t:
   for name,row in sorted(nodes.items()):
    p=Path(row["path"]);ti=tarfile.TarInfo(name);ti.uid=row["stat"]["st_uid"];ti.gid=row["stat"]["st_gid"]
    ti.mode=stat.S_IMODE(row["stat"]["st_mode"]);ti.mtime=0
    if row["kind"]=="directory":
     assert identity(p.lstat())==row["stat"];ti.type=tarfile.DIRTYPE;t.addfile(ti)
    else:
     b,seen=read(p);assert seen==row["stat"] and sha(b)==row["sha256"]
     ti.size=len(b);t.addfile(ti,io.BytesIO(b))
   ti=tarfile.TarInfo("INDEX.json");ti.mode=0o400;ti.uid=ti.gid=os.getuid();ti.size=len(index_raw);t.addfile(ti,io.BytesIO(index_raw))
 f.flush();os.fsync(f.fileno())
archive.chmod(0o400)
for row in nodes.values():assert identity(Path(row["path"]).lstat())==row["stat"]
compressed=archive.read_bytes()
# Independent full gzip EOF/CRC and tar-member verification, without native calls.
unpacked=gzip.decompress(compressed);assert len(unpacked)==stream.n and sha(unpacked)==stream.h.hexdigest()
seen=set()
with tarfile.open(fileobj=io.BytesIO(unpacked),mode="r:") as t:
 for m in t.getmembers():
  assert m.name not in seen;seen.add(m.name)
  if m.name=="INDEX.json":
   assert t.extractfile(m).read()==index_raw;continue
  row=nodes[m.name];assert m.mode==stat.S_IMODE(row["stat"]["st_mode"])
  assert m.uid==row["stat"]["st_uid"] and m.gid==row["stat"]["st_gid"]
  if row["kind"]=="directory":assert m.isdir()
  else:
   assert m.isfile();b=t.extractfile(m).read();assert len(b)==row["bytes"] and sha(b)==row["sha256"]
assert seen==set(nodes)|{"INDEX.json"}
report={"schema":"hepta.hia.cold-decoder-originals-archive.v1","passed":True,
 "archive":{"path":str(archive),"bytes":len(compressed),"sha256":sha(compressed)},
 "index":{"path":str(OUT/"INDEX.json"),"bytes":len(index_raw),"sha256":sha(index_raw)},
 "decoded_tar_bytes":len(unpacked),"decoded_tar_sha256":sha(unpacked),
 "file_count":index["file_count"],"node_count":index["node_count"],"logical_bytes":total,
 "original_nodes_unchanged":True,"native_calls":0,"elapsed_ns":time.monotonic_ns()-began}
b=js(report);(OUT/"REPORT.json").write_bytes(b);(OUT/"REPORT.json").chmod(0o400)
print(json.dumps(report,sort_keys=True))
