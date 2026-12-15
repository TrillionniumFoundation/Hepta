"""Read one existing failed Actions artifact as data; execute no product."""
import hashlib, io, json, os, pathlib, sys, time, urllib.request, zipfile
SIZE=212372123
SHA="4fb961040678fbca6622ca893dce5b29f84443601d53fa491aa8aa556f9d3455"
OUT=pathlib.Path("/tmp/native1913-da664-fullcold-originals-49550659308-v3")
def pin(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def save(n,b):
 p=OUT/n;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return {"path":str(p),**pin(b)}
def js(v):return (json.dumps(v,indent=2,sort_keys=True)+"\n").encode()
assert not OUT.exists(),"unique reader output already exists"
st=os.statvfs(OUT.parent);assert st.f_bavail*st.f_frsize>=16777216,"data reader metadata space"
OUT.mkdir(mode=0o700)
t=time.monotonic()
result={"schema":"hepta.audit.failed-fullcold-original-data-reader.v1","run_id":49550659308,"artifact_id":16887431522,"passed":False,"native_executed":False,"business_gate_repeated":False,"local_download_session":83192,"local_download_state":"UNKNOWN","original_source":"da664843dc2673e731a3d3cc0086ca8d3741c4e8"}
try:
 private=json.loads(sys.argv[1]);url=private["download_url"];assert url.startswith("https://")
 stream=(OUT/"original.zip").open("x+b");digest=hashlib.sha256();n=0
 with urllib.request.urlopen(url,timeout=90) as r:
  assert r.status==200
  while True:
   b=r.read(1048576)
   if not b:break
   n+=len(b);assert n<=SIZE
   stream.write(b);digest.update(b)
 del private,url
 stream.flush();os.fsync(stream.fileno())
 assert n==SIZE and digest.hexdigest()==SHA
 result["archive"]={"bytes":n,"sha256":digest.hexdigest()}
 git=hashlib.sha1(b"blob "+str(n).encode()+b"\0");stream.seek(0)
 while True:
  b=stream.read(1048576)
  if not b:break
  git.update(b)
 result["archive"]["git_blob"]=git.hexdigest();stream.seek(0)
 with zipfile.ZipFile(stream) as z:
  infos=z.infolist();names=[i.filename for i in infos]
  assert len(names)==len(set(names))
  assert all(not i.is_dir() and not i.filename.startswith("/") and ".." not in pathlib.PurePosixPath(i.filename).parts for i in infos)
  manifest=[];selected={};expanded=0
  for i in infos:
   sha=hashlib.sha256();g=hashlib.sha1(b"blob "+str(i.file_size).encode()+b"\0");size=0
   with z.open(i) as f:
    while True:
     b=f.read(1048576)
     if not b:break
     size+=len(b);sha.update(b);g.update(b)
   assert size==i.file_size
   expanded+=size
   row={"path":i.filename,"bytes":size,"sha256":sha.hexdigest(),"git_blob":g.hexdigest(),"crc32":i.CRC,"compressed_bytes":i.compress_size,"archive_mode":i.external_attr}
   manifest.append(row)
   keep=(i.filename in ("chain/qualification.json","chain/cold/process-owner.receipt","observation/RESULT.json","observation/SOURCE_BEFORE.json.gz","observation/SOURCE_AFTER.json.gz","observation/original-full-cold-post-chain.stderr","observation/original-full-cold-post-chain.stdout") or ("scalar-casts" in i.filename and i.filename.endswith(".journal")) or ("/cold_plans/" in i.filename and i.filename.endswith(".hiacases")))
   if keep:
    assert size<=134217728
    selected[i.filename]=save("members/"+i.filename,z.read(i))
  result.update(member_count=len(manifest),expanded_bytes=expanded,all_members_crc_sha_git_checked=True,selected=selected)
  result["manifest"]=save("MANIFEST.json",js({"schema":"hepta.audit.actions-zip-full-member-pins.v1","run_id":49550659308,"artifact_id":16887431522,"archive":result["archive"],"members":manifest}))
  result["selected_inventory"]=[r for r in manifest if r["path"].startswith("chain/") or r["path"]=="RESULT.json"]
  result["passed"]=True
except BaseException as e:
 result["error"]=type(e).__name__+": "+str(e).split("?")[0]
 raise
finally:
 result["seconds"]=time.monotonic()-t
 receipt=save("RESULT.json",js(result))
 print(json.dumps({"reader_result":receipt,"passed":result["passed"],"archive":result.get("archive"),"members":result.get("member_count"),"selected":result.get("selected"),"selected_count":len(result.get("selected",{})),"error":result.get("error")},sort_keys=True))
