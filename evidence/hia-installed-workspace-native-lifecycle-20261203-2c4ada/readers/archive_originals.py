import hashlib,io,json,os,pathlib,stat,sys,tarfile,time
cfg=json.loads(sys.stdin.buffer.read());base=pathlib.Path(cfg["base"]);dest=pathlib.Path(cfg["dest"]);dest.mkdir(mode=0o700,exist_ok=False)
started=time.monotonic_ns()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def filepin(p):
 h=hashlib.sha256();n=0
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b);n+=len(b)
 return {"bytes":n,"sha256":h.hexdigest()}
def save(p,value):
 data=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
 with p.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
 return pin(data)
paths={}
for p in sorted(base.rglob("*")):
 st=p.lstat()
 if stat.S_ISREG(st.st_mode):paths["evidence/"+p.relative_to(base).as_posix()]=p
 elif stat.S_ISDIR(st.st_mode):pass
 else:raise ValueError("special evidence node "+str(p))
for job in cfg["jobs"]:
 folder=pathlib.Path(cfg["jobs_root"])/job
 req=folder/"request.json";request=json.loads(req.read_bytes());assert request["job_id"]==job
 for p in sorted(folder.iterdir()):
  if p.is_file() and not p.is_symlink() and p.name not in ("stdin","stdin.bin"):
   if p.stat().st_size>2<<20:raise ValueError("large job metadata")
   paths["original-jobs/"+job+"/"+p.name]=p
 stdin=request.get("stdin_path")
 if stdin:
  p=pathlib.Path(stdin)
  if p.is_file():paths["original-jobs/"+job+"/original-stdin.bin"]=p
assert sum(p.stat().st_size for p in paths.values())<128<<20,"unexpected large evidence root"
inventory={}
for name,p in paths.items():
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 inventory[name]=dict(filepin(p),mode=stat.S_IMODE(st.st_mode),source=str(p))
invraw=(json.dumps(inventory,sort_keys=True,indent=2)+"\n").encode()
save(dest/"INVENTORY.json",invraw)
spec={"schema":"hia.workspace.native-lifecycle.original-archive.v1","base":str(base),"jobs":cfg["jobs"],"source_scope":cfg["scope"],"native_calls":0,"whole_native_delivery_qualified":False,"parent_campaign_promoted":False}
specraw=(json.dumps(spec,sort_keys=True,indent=2)+"\n").encode();save(dest/"SPEC.json",specraw)
archive=dest/"original-evidence.tar.gz"
with tarfile.open(archive,"x:gz",compresslevel=6,format=tarfile.PAX_FORMAT,dereference=True) as tf:
 for name,p in paths.items():
  info=tf.gettarinfo(str(p),arcname=name);assert info.isfile()
  with p.open("rb") as f:tf.addfile(info,f)
 for name,raw in (("INVENTORY.json",invraw),("SPEC.json",specraw)):
  info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o600;info.mtime=0
  tf.addfile(info,io.BytesIO(raw))
verified={}
with tarfile.open(archive,"r:gz") as tf:
 for m in tf:
  assert m.isfile() and m.name not in verified and not m.name.startswith("/") and ".." not in pathlib.PurePosixPath(m.name).parts
  f=tf.extractfile(m);h=hashlib.sha256();n=0
  for b in iter(lambda:f.read(1<<20),b""):h.update(b);n+=len(b)
  actual={"bytes":n,"sha256":h.hexdigest()};verified[m.name]=actual
  if m.name in inventory:assert actual=={k:inventory[m.name][k] for k in ("bytes","sha256")} and m.mode==inventory[m.name]["mode"]
  else:assert actual==pin(invraw if m.name=="INVENTORY.json" else specraw)
assert set(verified)==set(inventory)|{"INVENTORY.json","SPEC.json"}
for name,p in paths.items():assert filepin(p)=={k:inventory[name][k] for k in ("bytes","sha256")}
report=dict(spec,passed=True,files=len(inventory),logical_bytes=sum(r["bytes"] for r in inventory.values()),archive=dict(filepin(archive),path=str(archive)),inventory=pin(invraw),full_member_readback=True,inputs_unchanged=True,elapsed_ns=time.monotonic_ns()-started)
save(dest/"REPORT.json",report);print(json.dumps(report,sort_keys=True))
