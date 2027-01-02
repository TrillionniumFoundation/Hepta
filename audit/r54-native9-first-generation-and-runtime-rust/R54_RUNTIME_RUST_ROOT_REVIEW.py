import base64,hashlib,io,json,time,zipfile,zlib
from pathlib import Path
R=Path("/tmp/hia-root-r52-a79e-r1");start=time.monotonic();I=json.loads((R/"R54_RUNTIME_RUST_RAW.json").read_bytes())
def pin(p,b):
 assert len(b)==p["bytes"]
 assert hashlib.sha256(b).hexdigest()==p["sha256"]
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==p["git_blob"]
specs={"exact":{"bytes":1083931,"sha256":"e2377627755a2f4a53d870ffea12d9f93a2ca019b270cb5b951e7bc9871a8fc4","git_blob":"1faede2852c4221540fc1c0d684fa3f474a772cc"},"pending":{"bytes":1844366,"sha256":"8635ca0f2f26291649839b8fea09116e5d28f8a87185e214271fb3cbdcb2a674","git_blob":"fead92efd92c461d412b3cb9839cbac3f457522d"}}
P={};embedded=total=0;zip_rows=[]
for key,spec in specs.items():
 raw=I[key].encode();pin(spec,raw);o=json.loads(raw);files={}
 assert o["runtime"]=="b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b" and o["run_id"]==53271436369
 for f in o["files"]:
  if f["encoding"]=="utf-8":b=f["utf8"].encode()
  else:
   assert f["encoding"]=="zlib+base64"
   b=zlib.decompress(base64.b64decode(f["base64"],validate=True))
  pin(f,b);assert f["name"] not in files;files[f["name"]]=b;embedded+=1;total+=len(b)
  if f["name"].endswith(".zip"):
   with zipfile.ZipFile(io.BytesIO(b)) as z:
    assert z.testzip() is None;zip_rows.append({"name":f["name"],"bytes":len(b),"members":len(z.infolist()),"all_CRC_verified":True})
 P[key]={"object":o,"files":files}
a=P["exact"];b=P["pending"]
assert embedded==46 and len(zip_rows)==4 and sum(x["members"] for x in zip_rows)==44
assert a["object"]["provider_result"]=="SUCCESS32"
assert a["object"]["natural_counts"]["all_features_pass"]==3608 and a["object"]["natural_counts"]["no_default_pass"]==3561
assert b["object"]["pending_v1"]["provider"]=="SUCCESS22" and b["object"]["pending_v2"]["provider"]=="SUCCESS23"
assert b["object"]["summary"]["three_actual_rust_jobs_success"]==[32,22,23]
assert b["object"]["summary"]["six_natural_pass_counts"]==[3608,3561,3615,3568,3615,3568]
one=b["files"]["PENDING_V1_ACTUAL_PACKAGE.list"];two=b["files"]["PENDING_V2_ACTUAL_PACKAGE.list"]
assert one==two and len(one)==170191 and hashlib.sha256(one).hexdigest()=="fa707f335af84b5b8bf3ca0716b0691cb18bacd495d3a04f37631a2f02fd614e"
paths=one.decode().splitlines();assert len(paths)==len(set(paths))==2745
prefix="src/mcp/runtime/fixtures/hia_pending_transition_v1/"
assert prefix+"README.txt" in paths and prefix+"README.md" not in paths
fixtures=[p for p in paths if p.startswith(prefix)]
assert len([p for p in fixtures if p.endswith(".bin")])==2
report={"schema":"hia.root.runtime-b5ef-three-rust-originals-review.v1","status":"PASS_RAW_PIN_AND_RETAINED_PACKAGE_BINDINGS","runtime":"b5ef09d2ce8d73d14fdb6d1fb3fc1bcd8424293b","original_core":"43f93b153cf2342e11b0e041eac1078a9b9d2107","run":53271436369,"attempt":1,"jobs":{"164972860679":32,"164972860785":22,"164972860799":23},"raw_carriers_verified":2,"embedded_files_verified":embedded,"embedded_bytes":total,"original_zip_CRC":zip_rows,"retained_natural_pass_counts":[3608,3561,3615,3568,3615,3568],"exact_reported_skips":a["object"]["natural_counts"]["skipped_reported"],"actual_package_list":{"rows":2745,"bytes":170191,"sha256":hashlib.sha256(one).hexdigest(),"two_jobs_identical":True,"fixture_paths":fixtures},"project_executions":0,"native_executions":0,"qualification_inherited":False,"reader_elapsed_seconds":time.monotonic()-start,"scope":"Complete carrier and embedded byte/pin/CRC validation, observed original job terminals and exact source-crate inventory binding. Detailed natural execution transcript interpretation remains in the retained original agent reader. This is not registry release support, Mac qualification, whole-Worker deployment, or successor qualification."}
(R/"R54_RUNTIME_RUST_ROOT_REVIEW.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(report))

