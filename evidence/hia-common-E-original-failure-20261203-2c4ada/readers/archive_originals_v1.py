from pathlib import Path
import os,json,hashlib,tarfile,time,stat,subprocess
os.umask(0o077)
source=Path("/home/qian-qi/HeptaRuntimeTasks/hia-common-D6-R6-installed-20261203-2c4ada/campaign-E-v1")
output=Path("/home/qian-qi/HeptaRuntimeTasks/hia-common-E-originals-20261203-2c4ada-v1")
output.mkdir(mode=0o700)
started=time.monotonic_ns()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def digest_file(path):
 h=hashlib.sha256();n=0
 with path.open("rb") as f:
  while True:
   b=f.read(1<<20)
   if not b:break
   h.update(b);n+=len(b)
 return {"bytes":n,"sha256":h.hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def save(p,v):
 b=(json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return pin(b)
report={"schema":"hepta.current-native-E-original-failure-archive.v1","status":"HOLD","source":str(source),"original_parent_status":"HOLD","whole_parent_qualified":False,"original_tree_modified":False}
try:
 expected={"report.json":"f56ee520749fca5ec3179463d000c05427f940710c51ceeba1fdc308e38245e5","acceptance/report.json":"4e4aa180f72db7c683e9b05db1785e8ffa9575f8cd5d95261a4c656b4eb02e16","acceptance/native-worker-install.stdout":"83e5c678f24a4eacd7f05dab59f25a19739e968f3d5a20eb0f3823f3405d6fc8"}
 for name,sha in expected.items():assert digest_file(source/name)["sha256"]==sha,name
 nodes=[];total=0
 for base,dirs,files in os.walk(source,followlinks=False):
  for name in sorted(dirs+files):
   p=Path(base)/name;s=p.lstat();rel=p.relative_to(source).as_posix();row={"path":rel,"stat":stamp(s)}
   if stat.S_ISREG(s.st_mode):row.update(kind="file",**digest_file(p));total+=row["bytes"]
   elif stat.S_ISDIR(s.st_mode):row["kind"]="directory"
   elif stat.S_ISLNK(s.st_mode):row.update(kind="symlink",target=os.readlink(p))
   else:raise ValueError("unreviewed special original node: "+rel)
   assert stamp(p.lstat())==row["stat"],"input changed during original inventory"
   nodes.append(row)
 nodes.sort(key=lambda x:x["path"])
 report["original_inventory"]={"nodes":len(nodes),"regular_files":sum(x["kind"]=="file" for x in nodes),"regular_bytes":total,"symlinks":sum(x["kind"]=="symlink" for x in nodes)}
 fs=os.statvfs(output);report["free_bytes_before_archive"]=fs.f_bavail*fs.f_frsize
 assert report["free_bytes_before_archive"]>total+(1<<30),"insufficient owned archive space"
 report["inventory"]=save(output/"INDEX.json",{"schema":"hepta.complete-original-tree.v1","source":str(source),"nodes":nodes})
 archive=output/"campaign-E-originals.tar.gz"
 with tarfile.open(archive,"x:gz",compresslevel=1,dereference=False) as tar:
  for row in nodes:
   p=source/row["path"];assert stamp(p.lstat())==row["stat"],"source changed before archive"
   tar.add(p,arcname="campaign-E-v1/"+row["path"],recursive=False)
 with archive.open("rb") as f:os.fsync(f.fileno())
 originals={"campaign-E-v1/"+r["path"]:r for r in nodes};seen=set();regular_read=0
 with tarfile.open(archive,"r|gz") as tar:
  for member in tar:
   assert member.name in originals and member.name not in seen,"unexpected or duplicate archive path"
   row=originals[member.name];seen.add(member.name)
   if row["kind"]=="file":
    assert member.isfile() or member.islnk(),"regular file not represented"
    stream=tar.extractfile(member);h=hashlib.sha256();n=0
    while True:
     b=stream.read(1<<20)
     if not b:break
     h.update(b);n+=len(b)
    assert {"bytes":n,"sha256":h.hexdigest()}=={k:row[k] for k in ("bytes","sha256")},"archive bytes differ: "+member.name
    regular_read+=n
   elif row["kind"]=="directory":assert member.isdir(),"directory representation"
   else:assert member.issym() and member.linkname==row["target"],"symlink representation"
 assert seen==set(originals) and regular_read==total,"incomplete archive inventory"
 for row in nodes:assert stamp((source/row["path"]).lstat())==row["stat"],"original tree changed after full readback"
 for name,sha in expected.items():assert digest_file(source/name)["sha256"]==sha,name
 report["archive"]={"path":str(archive),**digest_file(archive)}
 report["all_members_full_readback"]=True
 report["all_original_metadata_unchanged"]=True
 report["status"]="PASS_COMPLETE_ORIGINAL_FAILURE_CUSTODY"
except Exception as e:
 import traceback
 report["error"]=type(e).__name__+": "+str(e);report["traceback"]=traceback.format_exc()
report["wall_ns"]=time.monotonic_ns()-started
report_pin=save(output/"REPORT.json",report)
print(json.dumps({"status":report["status"],"report":str(output/"REPORT.json"),"pin":report_pin,"inventory":report.get("original_inventory"),"archive":report.get("archive"),"error":report.get("error"),"wall_ns":report["wall_ns"]},sort_keys=True))
raise SystemExit(0 if report["status"]=="PASS_COMPLETE_ORIGINAL_FAILURE_CUSTODY" else 1)
