from pathlib import Path
from hashlib import sha256,sha1
import base64,io,json,struct,subprocess,tarfile,time,zipfile,sys,urllib.request
root=Path("/Users/qianqi/HeptaRuntimeTasks/hia-F6-preparation-20261203-2c4ada-v1")
out=root/"author-706a5f8-original-readback-v2";out.mkdir(mode=0o700,exist_ok=False)
gh="/opt/homebrew/bin/gh";source_head="706a5f8d08648a2589c1e48350bd87e18217e580";source_tree="cef56d28b92de40ed9c0e781710fe0e22e18d358"
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def api(label,endpoint,input=None,timeout=90):
 argv=[gh,"api",endpoint]
 if input is not None:argv.extend(("--method","POST","--input","-"))
 attempts=[]
 for i in range(3):
  t=time.monotonic();p=subprocess.run(argv,input=input,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
  (out/(label+f".attempt-{i}.stderr")).write_bytes(p.stderr);attempts.append({"returncode":p.returncode,"elapsed_seconds":time.monotonic()-t,"stderr":p.stderr.decode(errors="replace")})
  if p.returncode==0:
   (out/(label+".stdout")).write_bytes(p.stdout)
   return p.stdout,attempts
  if not any(s in p.stderr for s in (b"HTTP 502",b"HTTP 503",b"i/o timeout",b"connection reset",b"TLS handshake timeout")):break
 raise RuntimeError((label,attempts))
download_request=json.load(sys.stdin)
started_download=time.monotonic()
with urllib.request.urlopen(download_request["download_url"],timeout=60) as response:raw=response.read()
download=[{"transport":"GitHub connector signed artifact byte reference","elapsed_seconds":time.monotonic()-started_download}]
assert pin(raw)=={"bytes":6648299,"sha256":"704b6f9ff5648d2e7e7a8c64c80db3e80c4b388bb27fb9d14dca520110080276"}
(out/"author-evidence.zip").write_bytes(raw)
members={}
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 assert z.testzip() is None
 for m in z.infolist():
  if m.is_dir():continue
  assert m.filename not in members and not Path(m.filename).is_absolute() and ".." not in Path(m.filename).parts
  content=z.read(m);members[m.filename]=content
def member(suffix):
 names=[n for n in members if n==suffix or n.endswith("/"+suffix)]
 assert len(names)==1,(suffix,names)
 return members[names[0]]
author_raw=member("native-source-authoring.json");author=json.loads(author_raw)
assert author["passed"] is True and author["source"]=={"head":source_head,"tree":source_tree,"tracked_status":""}
assert author["source_count"]==1882 and author["phase_count"]==60 and author["qualification_nodes"]==479882
assert not author["qualification_granted"] and not author["whole_cold_qualified"] and not author["whole_native_delivery_qualified"]
prep=json.loads(member("preparation/report.json"));preseed=json.loads(member("preseed/report.json"))
assert prep["passed"] and prep["plan_regeneration_twice_exact"] and prep["development_authoring"] and not prep["whole_cold_qualified"]
assert preseed["passed"] and len(preseed["sources"])==14 and len(preseed["invocations"])==53
assert not preseed["target_or_successor_compiler_used"]
for name,p in author["reports"].items():assert pin(member(name))==p
tarraw=member("authored-source.tar");files={}
with tarfile.open(fileobj=io.BytesIO(tarraw),mode="r:") as tar:
 for m in tar:
  assert m.isfile() and m.name not in files and not Path(m.name).is_absolute() and ".." not in Path(m.name).parts
  content=tar.extractfile(m).read();p=author["authored_files"][m.name]
  assert pin(content)=={k:p[k] for k in ("bytes","sha256")}
  blob=sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest()
  assert blob==p["git_blob"] and ("100755" if m.mode & 0o100 else "100644")==p["git_mode"]
  files[m.name]=content
assert set(files)==set(author["authored_files"])
contract_name="docs/HIA_SELFHOST_CORE_SUPPORT.json";contract_raw=files[contract_name];contract=json.loads(contract_raw)
assert contract_raw==member("preparation/native-contract-producer.stdout") and pin(contract_raw)==prep["native_contract"]
manifest=member("preparation/source-manifest.hiasxm");assert pin(manifest)==prep["source_manifest"]==author["source_manifest"]
assert manifest[:8]==b"HIASXM01" and struct.unpack_from("<3Q",manifest,8)==(1882,1,0)
at=32;maprows={}
for _ in range(1882):
 length,size=struct.unpack_from("<2Q",manifest,at);digest=manifest[at+16:at+48].hex();name=manifest[at+48:at+48+length].decode("ascii");at+=48+length
 assert name not in maprows;maprows[name]={"bytes":size,"sha256":digest}
assert at==len(manifest) and list(maprows)==sorted(maprows)
after=json.loads(member("preparation/after-source-pins.json"))
assert all(after[name]==p for name,p in maprows.items())
assert contract["source_identity"]["files"]=={n:p["sha256"] for n,p in maprows.items() if n!=contract_name}
assert maprows[contract_name]==pin(contract_raw)
before_bytes=(root/"original-log-native-contract-readback-v1/before-contract.json").read_bytes()
assert sha256(before_bytes).hexdigest()=="fd1de642a4057e93e3da04af30e06be1edf8a53ca77b7c72c1a84280702ae4d4"
assert sha1(b"blob "+str(len(before_bytes)).encode()+b"\0"+before_bytes).hexdigest()=="893551e41fe540fe8f8b5ecfd1a5bf22a300be91"
assert contract_raw==(root/"original-log-native-contract-readback-v1/native-contract-producer.json").read_bytes()
assert pin(before_bytes)==author["authored_files"][contract_name]["before"]
before=json.loads(before_bytes);expected=json.loads(before_bytes);expected["source_identity"]["files"]=contract["source_identity"]["files"]
assert expected==contract and len(before["source_identity"]["files"])==1881
changed_contract={n for n,d in contract["source_identity"]["files"].items() if before["source_identity"]["files"][n]!=d}
patch={"examples/hia_bootstrap/source_artifact_page_manifest.hepta","examples/hia_bootstrap/artifact_page_manifest_tables.hiastd","examples/hia_bootstrap/worker_install_profile.hiastd","examples/hia_bootstrap/worker_install_v2_profile.hiastd"}
assert changed_contract==patch|(set(prep["changed_sources"])-{contract_name})
assert set(prep["changed_sources"])<=set(files)
(out/"authored-source.tar").write_bytes(tarraw);(out/"native-source-authoring.json").write_bytes(author_raw)
(out/"source-manifest.hiasxm").write_bytes(manifest)
(out/"native-contract-producer.stdout").write_bytes(contract_raw)
for name,content in files.items():
 p=out/"authored"/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
rows=[]
for name,content in sorted(files.items()):
 assert name==contract_name and author["authored_files"][name]["git_blob"]=="24b55ef2a561225ccc9d1f496c07f567b6dfcbb2"
 rows.append({"path":name,**author["authored_files"][name],"previously_published_exact_blob":"24b55ef2a561225ccc9d1f496c07f567b6dfcbb2","uploaded_again":False})
 print(json.dumps({"phase":"authored-blob-bound","path":name,"blob":author["authored_files"][name]["git_blob"]}),flush=True)
r={"schema":"hepta.hia.F6-native-author-original-readback.v1","status":"F6_NATIVE_AUTHOR_ALL_ORIGINALS_AND_AUTHORED_BLOBS_PASS","source":author["source"],"run_id":47049401954,"job_id":144057204011,"artifact_id":15691997018,"artifact":pin(raw),"zip_files":len(members),"all_zip_crc_and_bytes_read":True,"original_preseed_sources":14,"original_preseed_invocations":53,"source_count":1882,"phase_count":60,"qualification_nodes":479882,"original_metadata_and_acceptance_unchanged":True,"original_source_path_set_unchanged":True,"native_patch_paths":sorted(patch),"changed_contract_inputs":sorted(changed_contract),"changed_sources":prep["changed_sources"],"changed_development_artifacts":prep["changed_development_artifacts"],"files":rows,"source_manifest":pin(manifest),"native_contract":pin(contract_raw),"qualification_granted":False,"download_attempts":download}
(out/"READBACK.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print(json.dumps(r,sort_keys=True),flush=True)
