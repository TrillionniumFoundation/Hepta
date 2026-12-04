import gzip,hashlib,io,json,os,pathlib,subprocess,sys,tarfile,time
root=pathlib.Path("/Users/qianqi/HeptaRuntimeTasks/hia-workspace-native-lifecycle-originals-20261203-2c4ada-v1")
original_root=root
root=root/"readback-v2";root.mkdir(mode=0o700,exist_ok=False)
specs=[
 {"label":"development","host":"rog","path":"/home/qian-qi/HeptaRuntimeTasks/hia-workspace-native-lifecycle-development-evidence-20261203-2c4ada-v1/original-evidence.tar.gz","bytes":788945,"sha256":"7bd98bd4118366c421d4c2f79eef0a88355d022161577c734df6e9b9882085f5","files":237,"logical_bytes":4513809},
 {"label":"D14","host":"ai395","path":"/home/qq/HeptaRuntimeTasks/hia-workspace-native-lifecycle-D14-evidence-20261203-2c4ada-v1/original-evidence.tar.gz","bytes":2098033,"sha256":"7aef2e1a807e1bf3f731f6443992686b7e5b95d5f68b39652b975ba9256f2e87","files":229,"logical_bytes":10184111}]
def pin(data):return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def save(p,data):
 if not isinstance(data,bytes):data=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
 with p.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
 return pin(data)
save(root/"SPEC.json",{"archives":specs,"native_calls":0,"observer_head":"941b7bb03dbf74a01ca4c3be9ed79bfb707622a9","parent_campaign_promoted":False})
started=time.monotonic_ns();reports={}
for s in specs:
 command="import pathlib,sys\nsys.stdout.buffer.write(pathlib.Path("+repr(s["path"])+").read_bytes())\n"
 archive=original_root/(s["label"]+"-original-evidence.tar.gz")
 if archive.exists():
  archive_bytes=archive.read_bytes();transport_reused=True
 else:
  proc=subprocess.run(["/usr/bin/ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ForwardAgent=no",s["host"],"/usr/bin/python3","-I","-B","-"],input=command.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
  save(root/(s["label"]+"-transport-stderr.bin"),proc.stderr)
  assert proc.returncode==0,s["label"]
  archive_bytes=proc.stdout;save(archive,archive_bytes);transport_reused=False
 assert pin(archive_bytes)=={"bytes":s["bytes"],"sha256":s["sha256"]},s["label"]
 tarbytes=gzip.decompress(archive_bytes)
 seen={};body={};modes={};end=0
 with tarfile.open(fileobj=io.BytesIO(tarbytes),mode="r:") as tf:
  for m in tf:
   assert m.isfile() and m.name not in seen and not m.name.startswith("/") and ".." not in pathlib.PurePosixPath(m.name).parts,m.name
   data=tf.extractfile(m).read();assert len(data)==m.size
   seen[m.name]=pin(data);modes[m.name]=m.mode;body[m.name]=data;end=max(end,m.offset_data+((m.size+511)//512)*512)
 assert len(tarbytes)>=end+1024 and not any(tarbytes[end:]),"tar trailing data/EOF"
 inv=json.loads(body["INVENTORY.json"])
 assert len(inv)==s["files"] and sum(v["bytes"] for v in inv.values())==s["logical_bytes"]
 assert set(seen)==set(inv)|{"SPEC.json","INVENTORY.json"}
 for name,r in inv.items():assert seen[name]=={k:r[k] for k in ("bytes","sha256")} and modes[name]==r["mode"],name
 archive_blob=hashlib.sha1(b"blob "+str(len(archive_bytes)).encode()+b"\0"+archive_bytes).hexdigest()
 reports[s["label"]]=dict(s,git_blob=archive_blob,archive_path=str(archive),tar=pin(tarbytes),members=len(seen),all_member_bytes_and_modes=True,tar_eof=True,transport_reused=transport_reused)
 if s["label"]=="D14":
  selected={"D14-PUBLIC-READBACK.json":"evidence/public-D14-v1-readback-v1/REPORT.json",
   "D14-PUBLIC-QUALIFIER.json":"evidence/public-D14-v1/REPORT.json",
   "D14-PUBLIC-OWNER.json":"evidence/public-D14-v1-owner/REPORT.json",
   "D14-PUBLIC-SPEC.json":"evidence/public-D14-v1-owner/SPEC.json",
   "D14-PUBLIC-READER.py":"evidence/public-independent-reader-v1.py"}
 else:
  selected={"DEVELOPMENT-READBACK.json":"evidence/component-E-v2-readback-v1/REPORT.json",
   "DEVELOPMENT-QUALIFIER.json":"evidence/component-E-v2/REPORT.json",
   "DEVELOPMENT-OWNER.json":"evidence/component-E-v2-owner/REPORT.json",
   "KERNEL-CONTROLS.json":"evidence/draft-v5/controls-v1/REPORT.json",
   "PIPE-ORIGINAL-HOLD.json":"evidence/component-E-v1-owner/REPORT.json",
   "DEVELOPMENT-READER.py":"evidence/independent-reader-v1.py"}
 for dest,member in selected.items():
  if member not in body:raise ValueError("missing expected original "+member)
  save(root/dest,body[member])
 result={"schema":"hia.workspace.native-lifecycle.cross-host-original-readback.v1","passed":True,"archives":reports,"new_native_calls":0,"parent_campaign_promoted":False,"prior_v1_observer_failure":"Mac case-insensitive DEVELOPMENT-READBACK vs development-READBACK exclusive-create collision; original H1a23e4f5ecf preserved, no native rerun","elapsed_ns":time.monotonic_ns()-started}
 save(root/("CROSS-HOST-"+s["label"]+".json"),result)
save(root/"REPORT.json",result);print(json.dumps(result,sort_keys=True))
