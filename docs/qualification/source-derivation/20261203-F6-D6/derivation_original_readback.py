from pathlib import Path
from hashlib import sha256,sha1
import base64,io,json,stat,struct,sys,tarfile,time,urllib.request,zipfile
inp=json.load(sys.stdin);root=Path("/Users/qianqi/HeptaRuntimeTasks/hia-F6-preparation-20261203-2c4ada-v1")
out=root/"F6-0156b19-derivation-original-readback-v1";out.mkdir(mode=0o700,exist_ok=False)
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
specs={"delivery":{"bytes":509089,"sha256":"2b17b7f270d6b00c01d4e2cfe3eead40fbc660c0ba898d4a1aa0f2d183d2e415"},
"evidence":{"bytes":48749379,"sha256":"749680e7e2488891a30e6342566c47f495798f843fffe8f1f86cd2ad4acd43f0"}}
members={};archive_rows=[];started=time.monotonic()
for kind in ("delivery","evidence"):
 t=time.monotonic()
 with urllib.request.urlopen(inp["urls"][kind],timeout=120) as response:raw=response.read()
 assert pin(raw)==specs[kind]
 (out/(kind+".zip")).write_bytes(raw);zrows={}
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None
  for m in z.infolist():
   if m.is_dir():continue
   assert not Path(m.filename).is_absolute() and ".." not in Path(m.filename).parts and m.filename not in zrows
   rawfile=z.read(m);zrows[m.filename]=pin(rawfile)
   if m.filename in members:assert members[m.filename]==rawfile
   members[m.filename]=rawfile
 archive_rows.append({"kind":kind,**pin(raw),"files":zrows,"download_and_read_seconds":time.monotonic()-t})
 print(json.dumps({"phase":"ZIP-all-member-CRC-and-SHA-pass","kind":kind,"files":len(zrows),"bytes":len(raw)}),flush=True)
def member(name):
 names=[n for n in members if n==name or n.endswith("/"+name)]
 assert len(names)==1,(name,names)
 return members[names[0]]
manifest_raw=member("delivery-manifest.json");delivery=json.loads(manifest_raw)
assert delivery==inp["delivery_expected"]
identity={"head":"0156b19db428094aaf8db1997ea722011b80c46b","tree":"3804c492da381309a3db83d08d700f1161b30953","tracked_status":""}
assert delivery["passed"] and delivery["source"]==identity and delivery["source_derivation_only"]
assert not delivery["whole_cold_qualified"] and not delivery["whole_native_delivery_qualified"] and not delivery["historical_qualification_reused"]
assert delivery["github_run_id"]=="47050849567" and delivery["github_run_attempt"]=="1"
assert len(delivery["files"])==13 and sum("/bootstrap/" in n for n in delivery["files"])==9 and sum("/frontend/" in n for n in delivery["files"])==4
reports={}
for name,expected in delivery["reports"].items():
 raw=member(name);assert pin(raw)==expected
 obj=json.loads(raw);assert obj["passed"] is True,name
 reports[name]=obj
 path=out/"reports"/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
assert set(reports)=={"preseed/report.json","preparation/report.json","authoring/report.json","build/qualification.json","bootstrap.export.json","frontend/qualification.json"}
pre=reports["preseed/report.json"];assert len(pre["sources"])==14 and len(pre["invocations"])==53 and not pre["target_or_successor_compiler_used"]
prep=reports["preparation/report.json"];assert prep["source_count"]==1882 and prep["phase_count"]==60 and prep["qualification_nodes"]==479882 and prep["changed_sources"]==[]
assert prep["plan_regeneration_twice_exact"] and not prep["whole_cold_qualified"]
source_manifest=member("preparation/source-manifest.hiasxm")
assert pin(source_manifest)==prep["source_manifest"]=={"bytes":188299,"sha256":"ec118e5581d998f31943585dfd6ec42b53a2922bf7b5e06b29ed8fb5e3ff03e2"}
assert source_manifest[:8]==b"HIASXM01" and struct.unpack_from("<3Q",source_manifest,8)==(1882,1,0)
at=32;input_rows={}
for _ in range(1882):
 n,size=struct.unpack_from("<2Q",source_manifest,at);digest=source_manifest[at+16:at+48].hex();name=source_manifest[at+48:at+48+n].decode("ascii");at+=48+n
 assert name not in input_rows;input_rows[name]={"bytes":size,"sha256":digest}
assert at==len(source_manifest) and list(input_rows)==sorted(input_rows)
assert input_rows["docs/HIA_SELFHOST_CORE_SUPPORT.json"]=={"bytes":369551,"sha256":"fd87f5579783ed08120b28d90ce48433ced8bcb1c1bb6cf3e67d45cca15f558a"}
front=reports["frontend/qualification.json"]
assert front["source_before"]==front["source_after"]==identity and front["independent_rebuilds"]==2 and front["complete_product_bytes_equal"] is True
tarraw=member("delivery.tar");assert pin(tarraw)==delivery["archive"];files={}
with tarfile.open(fileobj=io.BytesIO(tarraw),mode="r:") as tar:
 for m in tar:
  assert m.isfile() and m.name not in files
  raw=tar.extractfile(m).read();expected=delivery["files"][m.name]
  assert pin(raw)=={k:expected[k] for k in ("bytes","sha256")} and m.mode==expected["mode"]
  assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected["git_blob"]
  assert ("100755" if m.mode&0o100 else "100644")==expected["git_mode"]
  evidence_name=("bootstrap/" if "/bootstrap/" in m.name else "frontend/frontend/")+m.name.split("/linux-x86_64/",1)[1]
  assert member(evidence_name)==raw,evidence_name
  target=out/"delivery"/m.name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);target.chmod(m.mode)
  assert target.read_bytes()==raw and target.stat().st_nlink==1
  files[m.name]=raw
assert set(files)==set(delivery["files"])
old=json.loads(Path("/Users/qianqi/hia-F5-native-derivation-originals-20261203-2c4ada-v1/delivery-manifest.json").read_bytes())
assert set(old["files"])==set(files)
changed={name for name in files if old["files"][name]["git_blob"]!=delivery["files"][name]["git_blob"]}
assert changed=={"native/bootstrap/linux-x86_64/manifest.json","native/frontend/linux-x86_64/manifest.json"}
source_before=json.loads(member("source-identity.json"));assert source_before==identity
outcome=json.loads(member("ci-outcomes.json"));assert outcome["expected_head"]==identity["head"]
for stage in ("inputs","tracing","preseed","preparation","authoring","construction","bootstrap","frontend","delivery"):assert outcome["steps"][stage]=={"outcome":"success","conclusion":"success"},stage
(out/"delivery-manifest.json").write_bytes(manifest_raw);(out/"delivery.tar").write_bytes(tarraw)
(out/"source-manifest.hiasxm").write_bytes(source_manifest)
(out/"ZIP-MEMBERS.json").write_text(json.dumps(archive_rows,indent=2,sort_keys=True)+"\n")
r={"schema":"hepta.hia.F6-derivation-independent-delivery-readback.v1","status":"F6_ALL_ORIGINAL_ZIP_REPORTS_AND_13_DELIVERY_BYTES_PASS","source":identity,"run_id":47050849567,"job_id":144062104158,"artifact_ids":{"delivery":15693046451,"evidence":15692713987},"artifacts":specs,"zip_files_total":sum(len(a["files"]) for a in archive_rows),"unique_files":len(members),"all_zip_crc_and_sha256_read":True,"original_reports":delivery["reports"],"original_preseed_sources":14,"original_preseed_invocations":53,"source_count":1882,"phase_count":60,"qualification_nodes":479882,"source_manifest":pin(source_manifest),"actual_construction":reports["build/qualification.json"],"delivery":delivery,"only_changed_delivery_files":sorted(changed),"original_budget_or_gate_changes":False,"whole_cold_qualified":False,"whole_native_delivery_qualified":False,"elapsed_seconds":time.monotonic()-started}
(out/"READBACK.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
summary={k:r[k] for k in ("schema","status","source","run_id","job_id","zip_files_total","unique_files","source_count","phase_count","qualification_nodes","source_manifest","only_changed_delivery_files","elapsed_seconds","whole_cold_qualified")}
summary["report"]={"path":str(out/"READBACK.json"),**pin((out/"READBACK.json").read_bytes())}
summary["construction_keys"]=list(reports["build/qualification.json"])
summary["construction_duration_fields"]={k:v for k,v in reports["build/qualification.json"].items() if any(w in k for w in ("elapsed","wall","cleanup","limit"))}
(out/"SUMMARY.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
newfiles={name:files[name].decode() for name in sorted(changed)}
(out/"NEW-JSON-BLOBS.json").write_text(json.dumps(newfiles,sort_keys=True)+"\n")
print(json.dumps({"summary":summary,"new_json_blobs":newfiles},sort_keys=True),flush=True)
