from pathlib import Path
import json,tarfile,hashlib,os,gzip,time,stat
root=Path("/home/qian-qi/HeptaRuntimeTasks/hia-common-E-originals-20261203-2c4ada-v1")
source=Path("/home/qian-qi/HeptaRuntimeTasks/hia-common-D6-R6-installed-20261203-2c4ada/campaign-E-v1")
os.umask(0o077);started=time.monotonic_ns()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
r={"schema":"hepta.current-native-E-original-archive-readback.v2","status":"HOLD","original_parent_status":"HOLD","original_tree_modified":False,"earlier_reader_failure_retained":True}
try:
 raw=(root/"INDEX.json").read_bytes();assert pin(raw)["sha256"]=="a0ce5bf8a3e4bdae2d81bce00ef3fcfe94657f1029d41c081f74e2861c00fffe";r["inventory"]=pin(raw)
 nodes=json.loads(raw)["nodes"];rows={"campaign-E-v1/"+x["path"]:x for x in nodes};seen=set();verified={};payload=0;logical=0;hardlinks=[]
 for row in nodes:assert stamp((source/row["path"]).lstat())==row["stat"],"original metadata changed before readback"
 archive=root/"campaign-E-originals.tar.gz";astamp=stamp(archive.stat())
 with tarfile.open(archive,"r|gz") as tar:
  for m in tar:
   assert m.name in rows and m.name not in seen,"unexpected duplicate/path"
   row=rows[m.name];seen.add(m.name)
   assert (m.mode,m.uid,m.gid)==(stat.S_IMODE(row["stat"][2]),row["stat"][3],row["stat"][4]),"archive mode/owner changed"
   if row["kind"]=="file":
    expected={k:row[k] for k in ("bytes","sha256")}
    if m.islnk():
     assert m.linkname in verified and m.linkname in rows,"hardlink must target an earlier verified original regular file"
     assert row["stat"][:2]==rows[m.linkname]["stat"][:2] and row["stat"][5]>1,"hardlink lost physical inode binding"
     assert verified[m.linkname]==expected,"hardlink content differs"
     hardlinks.append({"path":m.name,"target":m.linkname,**expected})
    else:
     assert m.isfile(),"regular file representation";stream=tar.extractfile(m);h=hashlib.sha256();n=0
     while True:
      b=stream.read(1<<20)
      if not b:break
      h.update(b);n+=len(b)
     assert {"bytes":n,"sha256":h.hexdigest()}==expected,"full member bytes differ: "+m.name
     payload+=n
    verified[m.name]=expected;logical+=expected["bytes"]
   elif row["kind"]=="directory":assert m.isdir(),"directory representation"
   else:assert m.issym() and m.linkname==row["target"],"symlink representation"
 assert seen==set(rows),"complete member inventory"
 uncompressed=0
 with gzip.open(archive,"rb") as f:
  while True:
   b=f.read(1<<20)
   if not b:break
   uncompressed+=len(b)
 h=hashlib.sha256();g=hashlib.sha1();n=archive.stat().st_size;g.update(("blob "+str(n)+"\0").encode());chunks=[]
 with archive.open("rb") as f:
  offset=0
  while True:
   b=f.read(4<<20)
   if not b:break
   h.update(b);g.update(b);chunks.append({"offset":offset,**pin(b)});offset+=len(b)
 assert offset==n and stamp(archive.stat())==astamp,"archive changed during full reads"
 for row in nodes:assert stamp((source/row["path"]).lstat())==row["stat"],"original metadata changed after readback"
 assert hashlib.sha256((source/"acceptance/report.json").read_bytes()).hexdigest()=="4e4aa180f72db7c683e9b05db1785e8ffa9575f8cd5d95261a4c656b4eb02e16"
 r.update(status="PASS_COMPLETE_ORIGINAL_FAILURE_CUSTODY",nodes=len(nodes),regular_files=len(verified),actual_member_payload_bytes_read=payload,logical_original_regular_bytes=logical,hardlinks=hardlinks,gzip_full_eof_and_crc=True,uncompressed_archive_bytes=uncompressed,all_original_metadata_unchanged=True,archive={"path":str(archive),"bytes":n,"sha256":h.hexdigest(),"git_blob_sha1":g.hexdigest()},chunks=chunks)
except Exception as e:
 import traceback
 r["error"]=type(e).__name__+": "+str(e);r["traceback"]=traceback.format_exc()
r["wall_ns"]=time.monotonic_ns()-started
b=(json.dumps(r,sort_keys=True,indent=2)+"\n").encode()
with (root/"READBACK-v2.json").open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
print(json.dumps({"status":r["status"],"path":str(root/"READBACK-v2.json"),"pin":pin(b),"archive":r.get("archive"),"files":r.get("regular_files"),"hardlinks":len(r.get("hardlinks",[])),"wall_ns":r["wall_ns"],"error":r.get("error")},sort_keys=True))
raise SystemExit(0 if r["status"]=="PASS_COMPLETE_ORIGINAL_FAILURE_CUSTODY" else 1)
