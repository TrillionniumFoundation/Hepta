import hashlib,io,json,os,pathlib,sys,tarfile,zipfile
p=json.load(sys.stdin);base=pathlib.Path(p["base"]);prior=base/"public-controls-capsule-v1";out=base/"public-controls-solid-v1";out.mkdir(exist_ok=False)
if p.get("cpu") is not None:os.sched_setaffinity(0,{p["cpu"]})
original=json.loads((prior/"CAPSULE.json").read_bytes());zp=prior/"original-platform-controls.zip";zbytes=zp.read_bytes()
if hashlib.sha256(zbytes).hexdigest()!=original["archive"]["sha256"]:raise RuntimeError("original archive changed")
rows=original["members"];index={x["path"]:x for x in rows}
target=out/"original-platform-controls.tar.xz"
with zipfile.ZipFile(io.BytesIO(zbytes)) as z, tarfile.open(target,"w:xz",preset=6) as tar:
 if len(z.namelist())!=len(index) or set(z.namelist())!=set(index):raise RuntimeError("zip member set")
 for name in sorted(index):
  path=pathlib.PurePosixPath(name)
  if path.is_absolute() or ".." in path.parts:raise RuntimeError("unsafe archive name")
  data=z.read(name);row=index[name]
  if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]:raise RuntimeError("original member mismatch")
  info=tarfile.TarInfo(name);info.size=len(data);info.mtime=0;info.mode=0o644;info.uid=info.gid=0;info.uname=info.gname=""
  tar.addfile(info,io.BytesIO(data))
seen=set()
with tarfile.open(target,"r:xz") as tar:
 for member in tar:
  if not member.isfile() or member.name not in index or member.name in seen:raise RuntimeError("tar domain")
  data=tar.extractfile(member).read();row=index[member.name]
  if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]:raise RuntimeError("tar member mismatch")
  seen.add(member.name)
if seen!=set(index):raise RuntimeError("tar complete set")
data=target.read_bytes();result=dict(original)
result.pop("all_member_crc_size_sha_and_original_readback")
result.update(schema="hepta.audit.arm-platform-controls-solid-capsule.v1",format="tar.xz",
 archive={"path":str(target),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()},
 original_zip_archive=original["archive"],original_zip_crc_size_sha_verified=True,all_tar_members_size_sha256_verified=True,
 qualification_rerun=False,old_archive_modified=False)
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(out/"CAPSULE.json").write_bytes(raw)
summary={"passed":True,"archive":result["archive"],"members":len(rows),"original_uncompressed_bytes":original["original_uncompressed_bytes"],"capsule":{"path":str(out/"CAPSULE.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}}
(out/"RESULT.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n");print(json.dumps(summary,sort_keys=True))
