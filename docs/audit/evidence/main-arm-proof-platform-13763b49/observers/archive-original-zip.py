import hashlib,json,os,pathlib,stat,sys,time,zipfile
p=json.load(sys.stdin);base=pathlib.Path(p["base"]);out=base/"public-controls-capsule-v1";out.mkdir(exist_ok=False)
if p.get("cpu") is not None:os.sched_setaffinity(0,{p["cpu"]})
def write(name,x):(out/name).write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
items=[];skipped=[]
for directory in p["directories"]:
 root=base/directory
 if not root.is_dir():raise RuntimeError("missing evidence directory "+directory)
 for path in sorted(root.rglob("*")):
  relative=path.relative_to(base).as_posix();s=path.lstat()
  if stat.S_ISDIR(s.st_mode):continue
  if path.name.startswith(".hepta-lock-"):
   skipped.append({"path":relative,"reason":"tool edit lock outside source; not a qualification artifact"});continue
  if not stat.S_ISREG(s.st_mode):raise RuntimeError("nonordinary evidence "+relative)
  data=path.read_bytes()
  if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=(lambda t:(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns))(path.lstat()):raise RuntimeError("changed while read "+relative)
  items.append((relative,path,data,{"path":relative,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"source_mode":oct(stat.S_IMODE(s.st_mode))}))
extras=p.get("extra_text",{})
for name,text in extras.items():
 if pathlib.PurePosixPath(name).is_absolute() or ".." in pathlib.PurePosixPath(name).parts:raise RuntimeError("extra path")
 data=text.encode();items.append((name,None,data,{"path":name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"source_mode":"audit-text"}))
if len({x[0] for x in items})!=len(items):raise RuntimeError("duplicate")
zip_path=out/"original-platform-controls.zip"
with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9,strict_timestamps=False) as z:
 for name,path,data,row in items:
  info=zipfile.ZipInfo(name,date_time=(2026,12,14,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_DEFLATED
  z.writestr(info,data)
with zipfile.ZipFile(zip_path) as z:
 if z.testzip() is not None:raise RuntimeError("zip CRC")
 if set(z.namelist())!={x[0] for x in items}:raise RuntimeError("zip set")
 for name,path,data,row in items:
  actual=z.read(name)
  if actual!=data or hashlib.sha256(actual).hexdigest()!=row["sha256"]:raise RuntimeError("member mismatch "+name)
  if path is not None and path.read_bytes()!=data:raise RuntimeError("original evidence changed "+name)
raw=zip_path.read_bytes()
report={"schema":"hepta.audit.arm-platform-controls-capsule.v1","source_commit":"13763b49c70d11d3f429a873a24e0a66ecad598c","source_tree":"32797c4a0a70ffaa738eb9eee931779970217e43","host_scope":p["scope"],"archive":{"path":str(zip_path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()},"members":[x[3] for x in items],"count":len(items),"original_uncompressed_bytes":sum(len(x[2]) for x in items),"all_member_crc_size_sha_and_original_readback":True,"skipped_tool_locks":skipped,"qualification_executed_by_archiver":False,"inherited_environment_archived":False,"venv_or_installed_source_modified":False}
write("CAPSULE.json",report)
summary={"archive":report["archive"],"count":report["count"],"original_uncompressed_bytes":report["original_uncompressed_bytes"],"capsule":{"path":str(out/"CAPSULE.json"),"bytes":(out/"CAPSULE.json").stat().st_size,"sha256":hashlib.sha256((out/"CAPSULE.json").read_bytes()).hexdigest()},"passed":True,"scope":p["scope"]}
write("RESULT.json",summary);print(json.dumps(summary,sort_keys=True),flush=True)
