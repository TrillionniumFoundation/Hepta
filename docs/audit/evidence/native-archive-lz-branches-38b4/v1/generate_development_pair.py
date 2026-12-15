"""Unselected development source pair through the original normal document author.

This emits HIA text and performs hosted assembly/verification only. It does not
execute either native image, replace the normal author or grant qualification.
"""
from pathlib import Path
import ast, gzip, hashlib, json, os, runpy, stat, sys, time
ROOT=Path(__file__).resolve().parent
BASE=ROOT/"baseline"
PACKAGE=Path("/tmp/hia-main-native-composition-38b4/source-original")
sys.dont_write_bytecode=True
sys.path[:0]=[str(BASE),str(ROOT),str(PACKAGE)]
SOURCE_MAP=Path("/tmp/native1913-frontend19-originals-v1/members/SOURCE_BEFORE.json.gz")
MAPPING=json.loads(gzip.decompress(SOURCE_MAP.read_bytes()))
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def capture():
 result={}
 for scope,base in (("baseline",BASE),("package",PACKAGE/"hepta")):
  for p in sorted(base.rglob("*.py")):
   rel=str(p.relative_to(BASE)) if scope=="baseline" else "hepta/"+str(p.relative_to(base))
   raw=p.read_bytes(); row=pin(raw); expected={k:MAPPING[rel][k] for k in row}
   assert row==expected,rel
   s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1,rel
   result[scope+"/"+rel]={**row,"physical":[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]}
 for name in ("tools/hia_cold_archive_lz_branches.py","generate_development_pair.py"):
  p=ROOT/name;raw=p.read_bytes();s=p.lstat()
  result["development/"+name]={**pin(raw),"physical":[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]}
 return result
def stats(doc):
 return {"functions":len(doc["functions"]),"blocks":sum(len(f["blocks"]) for f in doc["functions"]),"operations":sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"])}
output=ROOT/"normal-pair-v1"
output.mkdir(exist_ok=False)
before=capture()
(output/"SOURCE_BEFORE.json").write_text(json.dumps(before,sort_keys=True,indent=2)+"\n")
result={"schema":"native.archive-lz-branches.normal-source-pair.v1","scope":"development source generation and hosted assembly only","native_executed":False,"started_ns":time.monotonic_ns(),"status":"running"}
original_error=None
try:
 from tools import generate_hia_cold_master_archive as original
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 selected=runpy.run_path(str(ROOT/"tools/hia_cold_archive_lz_branches.py"))
 old_source=original.source()
 assert old_source==(ROOT/"original-policy.py.txt").read_text()
 new_source=selected["specialize_archive_lz_branches"](old_source)
 assert new_source==(ROOT/"candidate-policy.py.txt").read_text()
 assert selected["restore_archive_lz_branches"](new_source)==old_source
 old=original.document(old_source,module="cold_master_archive")
 new=original.document(new_source,module="cold_master_archive")
 assert old["schema"]==new["schema"] and old["module"]==new["module"]
 assert len(old["functions"])==len(new["functions"])
 changed=[a["name"] for a,b in zip(old["functions"],new["functions"]) if a!=b]
 source_nodes=ast.parse(old_source).body
 target=[i for i,node in enumerate(source_nodes) if node.name=="archive_unpack_chunk"]
 assert len(target)==1 and changed==["f"+str(target[0])]
 result["changed_functions"]=changed
 result["products"]={}
 for label,doc,path in (("original",old,"examples/hia_bootstrap/cold_master_archive.hepta"),("candidate",new,None)):
  raw=render_assembly(doc).encode()
  assemble_program(raw)
  if path:
   assert pin(raw)=={k:MAPPING[path][k] for k in ("bytes","sha256","git_blob")}
  (output/(label+".hepta")).write_bytes(raw)
  (output/(label+".json")).write_text(json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n")
  result["products"][label]={**pin(raw),**stats(doc),"hosted_assembled":True}
 packer=original.document(original.packer(b"HIAQAP01"),module="cold_master_archive_packer")
 packer_raw=render_assembly(packer).encode()
 assemble_program(packer_raw)
 expected=MAPPING["examples/hia_bootstrap/cold_master_archive_packer.hepta"]
 assert pin(packer_raw)=={k:expected[k] for k in ("bytes","sha256","git_blob")}
 (output/"packer.hepta").write_bytes(packer_raw)
 result["products"]["packer"]={**pin(packer_raw),**stats(packer),"complete_original_bytes_equal":True,"hosted_assembled":True}
 result["status"]="passed"
except BaseException as e:
 original_error=e
 result["status"]="failed";result["error"]=repr(e)
 raise
finally:
 try:
  after=capture()
  (output/"SOURCE_AFTER.json").write_text(json.dumps(after,sort_keys=True,indent=2)+"\n")
  result["source_unchanged"]=after==before
  if after!=before:raise AssertionError("source changed")
 except BaseException as e:
  result["source_after_error"]=repr(e);result["status"]="failed"
  if original_error is None:original_error=e
 result["finished_ns"]=time.monotonic_ns()
 result["elapsed_ns"]=result["finished_ns"]-result["started_ns"]
 (output/"RESULT.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
 print(json.dumps(result,sort_keys=True))
 if original_error is not None and sys.exc_info()[0] is None:raise original_error
