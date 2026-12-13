from pathlib import Path
import hashlib,json,stat,zipfile,os
base=Path("/home/qq/hia-audit-38b4-20261213/core08-enum-nominal-custody-38b4")
original=base/"actual-consumer-v2";root=base/"Hepta";out=base/"retained-consumer-capsule-v1"
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def enc(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
review_raw=(original/"INDEPENDENT_RETAINED_REVIEW_V2.json").read_bytes()
assert pin(review_raw)=={"bytes":12041,"sha256":"e90e5bc115ec0e11b9d3c4ad1f09fe27de44f8c1b8464898ed1e9f2881f2bcde"}
review=json.loads(review_raw);q=json.loads((original/"qualification.json").read_bytes())
assert review["passed"] and review["total_full_rax_observations"]==5120 and len(review["negative_cases"])==13
assert not out.exists();out.mkdir(mode=0o700);os.sched_setaffinity(0,{27})
files={}
def add(name,path,expected=None):
 assert name not in files and not name.startswith("/") and ".." not in Path(name).parts
 st=path.lstat();assert stat.S_ISREG(st.st_mode) and not path.is_symlink()
 raw=path.read_bytes();assert len(raw)<=16*1024*1024
 if expected is not None:assert pin(raw)==expected,(name,pin(raw),expected)
 files[name]=(path,raw,pin(raw))
for name in ("RESULT.json","qualification.json","SOURCE_BEFORE.json","SOURCE_AFTER.json","components.json","enum-consumers.stdout","enum-consumers.stderr","INDEPENDENT_RETAINED_REVIEW_V2.json","nominal/build.json","nominal/program-manifest.json"):
 add(name,original/name)
positive={p["name"]:p for p in review["programs"]}
negative={p["name"]:p for p in review["negative_cases"]}
rows={r["name"]:r for r in q["observations"] if "name" in r}
for name in (*positive,*negative):
 directory=original/"observations"/name
 prefix="observations/"+name+"/"
 add(prefix+"observation.json",directory/"observation.json",negative[name]["observation"] if name in negative else None)
 for filename,expected in rows[name]["buffers"].items():
  assert Path(filename).name==filename
  add(prefix+filename,directory/filename,expected)
 if name in positive:
  p=positive[name]
  for filename,field in (("consumer.json","consumer"),("subject.o","object"),("subject.so","shared")):
   add(prefix+filename,directory/filename,p[field])
  add(prefix+"delivery.json",directory/"delivery.json")
  stdout=list((original/"observations").glob("*-"+name+"-consumer.stdout"));assert len(stdout)==1
  add("consumer-stdout/"+stdout[0].name,stdout[0],p["stdout"])
source_map=json.loads((original/"SOURCE_BEFORE.json").read_bytes())
for name in ("tests/fixtures/hia_enum_workspace_consumer.c","tests/hia_enum_workspace_cases.py","tests/test_hia_enum_workspace_native.py"):
 raw=(root/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==source_map[name]
 add("source/"+name,root/name)
assert files["SOURCE_BEFORE.json"][1]==files["SOURCE_AFTER.json"][1]
index={"schema":"hepta.audit.enum-1888-retained-consumer-capsule.v1","source_head":review["source_head"],"source_tree":review["candidate_tree"],"native_cold_source_head":review["native_cold_source_head"],"native_cold":review["native_cold_report"],"files":{n:p for n,(_,_,p) in sorted(files.items())},"programs":5,"full_rax_observations":5120,"negative_cases":13,"new_native_execution":False,"all_input_soundness_proved":False,"whole_native_delivery_qualified":False,"included_complete_source_maps":True,"included_entire_compiler_images":False,"included_full_cold_phase_archives":False}
archive=out/"retained-consumer-originals.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,(_,raw,_) in sorted(files.items()):
  info=zipfile.ZipInfo(name,date_time=(2026,12,13,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
  z.writestr(info,raw,compresslevel=9)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and set(z.namelist())==set(files)
 for name,(_,raw,expected) in files.items():assert z.read(name)==raw and pin(z.read(name))==expected
for name,(path,raw,_) in files.items():assert path.read_bytes()==raw,name
index.update(archive=pin(archive.read_bytes()),members=len(files),uncompressed_bytes=sum(p["bytes"] for _,_,p in files.values()),all_crc_and_member_sha256_verified=True,all_original_bytes_unchanged=True)
body=enc(index)
with (out/"CAPSULE.json").open("xb") as f:f.write(body)
print(json.dumps({"archive":str(archive),"archive_pin":index["archive"],"index":str(out/"CAPSULE.json"),"index_pin":pin(body),"members":index["members"],"uncompressed_bytes":index["uncompressed_bytes"],"native_executed":False},sort_keys=True))
