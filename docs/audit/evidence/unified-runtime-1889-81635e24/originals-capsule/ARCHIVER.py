from pathlib import Path
import hashlib,json,os,stat,sys,zipfile
os.umask(0o022)
run=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1");out=run/"public-originals-capsule-v1"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
files={};origins={}
def add(name,path,expected=None):
 path=Path(path);st=path.lstat()
 assert stat.S_ISREG(st.st_mode) and not path.is_symlink()
 raw=path.read_bytes()
 assert path.stat().st_ino==st.st_ino and path.stat().st_size==st.st_size
 if expected is not None:assert pin(raw)=={k:expected[k] for k in ("bytes","sha256")},name
 assert name not in files and not name.startswith("/") and ".." not in Path(name).parts
 files[name]=raw;origins[name]={"path":str(path),"mode":stat.S_IMODE(st.st_mode),**pin(raw)}
 return json.loads(raw) if name.endswith(".json") else raw
q=add("canonical/OWNER.json",run/"canonical-publication-v1/OWNER.json",{"bytes":20387,"sha256":"ec962de36c596c280fe94b5d05e73e410238eae5ee585ce2694154437fb7785f"})
assert q["passed"] is True and q["source_files"]==11025 and q["head"]=="81635e24f56c18120f7430bece161452324a6718"
add("canonical/OUTER_RESULT.json",run/"canonical-attempt-v1/RESULT.json",{"bytes":1471,"sha256":"1a2b84729e7097ea1aa8a15627c0f14ed919e436e05125dae54710eb895a70ec"})
add("canonical/EXECUTED_OBSERVER.py",run/"canonical-attempt-v1/EXECUTED_OBSERVER.py",{"bytes":13173,"sha256":"ad3118cb431e0f0278a1c1f3b2564cf84a27ba2f07bc85079feecdb31ffca7c0"})
for stage in q["stages"]:
 name=stage["label"];assert stage["passed"] is True and stage["returncode"]==0
 receipt=Path(stage["receipt"]["path"]);rel=receipt.relative_to(run/"canonical-publication-v1")
 add("canonical/"+str(rel),receipt,stage["receipt"])
 for stream in ("stdout","stderr"):add("canonical/"+name+"."+stream,run/("canonical-publication-v1/"+name+"."+stream),stage[stream])
for name in ("SOURCE_BEFORE.json","SOURCE_AFTER.json"):
 add("canonical/"+name,run/"canonical-publication-v1"/name,q["source_before"])
assert files["canonical/SOURCE_BEFORE.json"]==files["canonical/SOURCE_AFTER.json"]
add("canonical/projection-report.original.json",run/"canonical-portable-v1/projection-report.private.json",q["portable_projection"])
add("canonical/delivery-manifest.json",run/"canonical-publication-v1/delivery-manifest.json",{"bytes":5201,"sha256":"de402b802e28e79b02f299f89de2209df00f7f31585419ab6614da3463ac5ca0"})
l=add("ledger/RESULT.json",run/"ledger-current-cold-v1/RESULT.json",{"bytes":7293,"sha256":"50a9348488b778070de9b9e976e81d3b692ffa4e034b4f3f5bc88a4724f68f1a"})
assert l["passed"] is True and l["helper_process_observations"]==50
for stage in l["stages"]:
 name=stage["label"];receipt=Path(stage["report"]["path"]);rel=receipt.relative_to(run/"ledger-current-cold-v1")
 add("ledger/"+str(rel),receipt,stage["report"])
 for stream in ("stdout","stderr"):add("ledger/"+name+"."+stream,run/("ledger-current-cold-v1/"+name+"."+stream),stage[stream])
add("ledger/EXECUTED_OBSERVER.py",run/"ledger-current-cold-v1/DRIVER.py",l["driver"])
for name in ("SOURCE_BEFORE.json","SOURCE_AFTER.json"):add("ledger/"+name,run/"ledger-current-cold-v1"/name,l["source_before"])
assert files["ledger/SOURCE_BEFORE.json"]==files["ledger/SOURCE_AFTER.json"]==files["canonical/SOURCE_BEFORE.json"]
h=json.loads(files["ledger/helper-controls/RESULT.json"])
for i,call in enumerate(h["observations"]):
 args=call["argv"];directory=Path(args[args.index("--config")+1]).parent
 directory.relative_to(run/"ledger-current-cold-v1/helper-controls")
 for stream in ("stdout","stderr"):
  add("ledger/helper-call-streams/"+str(i)+"."+stream,directory/("call-"+str(i)+"."+stream),{"bytes":call[stream+"_bytes"],"sha256":call[stream+"_sha256"]})
add("ledger/helper-tests.stdout",run/"ledger-current-cold-v1/helper-controls/tests.stdout")
add("ledger/ledger-tests.stdout",run/"ledger-current-cold-v1/ledger-controls/tests.stdout")
add("source/qualify_hia_installed_release_ledger.py",Path(q["source"])/"tools/qualify_hia_installed_release_ledger.py")
add("source/qualify_hia_installed_release_ledger_helper.py",Path(q["source"])/"tools/qualify_hia_installed_release_ledger_helper.py")
assert not out.exists();out.mkdir(mode=0o700)
report={"schema":"hepta.audit.unified-1889-original-canonical-ledger-capsule.v1","passed":False,"producer_head":q["head"],"producer_tree":q["tree"],"whole_source_files":11025,"native_source_count":1889,"cold_source_count":1888,"source_before":q["source_before"],"source_after":q["source_after"],"canonical_stages":7,"helper_stream_pairs":50,"native_executed_by_archiver":False,"source_tree_modified":False,"old_reports_modified":False,"portable_assets_public_commit":"25c0909dfc0c726078cc637ecc99738c8a2adc24","portable_assets":q["portable_files"],"excluded_large_originals":["cold phase archives and journals","335966164-byte original and rebuilt packages"],"members":dict(origins)}
files["ARCHIVER.py"]=sys.orig_argv[sys.orig_argv.index("-c")+1].encode()
report["members"]["ARCHIVER.py"]={"source":"exact -c program",**pin(files["ARCHIVER.py"])}
archive=out/"original-receipts.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,raw in sorted(files.items()):
  i=zipfile.ZipInfo(name,(2026,12,14,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o400)<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,raw)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and set(z.namelist())==set(files)
 assert all(z.read(n)==b for n,b in files.items())
for name,origin in origins.items():assert Path(origin["path"]).read_bytes()==files[name]
report.update(passed=True,archive={"path":str(archive),**pin(archive.read_bytes())},member_count=len(files),expanded_bytes=sum(map(len,files.values())),all_original_bytes_unchanged=True,all_crc_and_member_bytes_checked=True)
(out/"CAPSULE.json").write_bytes(enc(report));print(json.dumps({k:v for k,v in report.items() if k not in ("members","portable_assets")},sort_keys=True),flush=True)
