"""Three bounded ordinary source/data calls; no product/native/installed entry."""
import hashlib,json,os,pathlib,sys,time,traceback
BASE=pathlib.Path(__file__).resolve().parent
SOURCE=BASE/"source"
OUT=BASE/"normal-catalog-and-controls-001"
sys.path.insert(0,str(SOURCE))
from tools.hia_selfhost_process_owner import run_owned

def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def snapshot():
 result={}
 for p in sorted(SOURCE.rglob("*")):
  if p.is_dir():continue
  st=p.lstat()
  if not p.is_file() or p.is_symlink():raise ValueError("source is not ordinary")
  b=p.read_bytes();end=p.lstat()
  stamp=lambda x:[x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_uid,x.st_gid,x.st_size,x.st_mtime_ns,x.st_ctime_ns]
  if stamp(st)!=stamp(end):raise ValueError("source changed while captured")
  result[p.relative_to(SOURCE).as_posix()]={"pin":pin(b),"physical":stamp(st)}
 return result
def save(path,value):
 path.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")
def call(label,command,seconds):
 target=OUT/label;target.mkdir(mode=0o700)
 start=time.monotonic_ns()
 owner=run_owned(command,cwd=SOURCE,env={"PATH":"","LC_ALL":"C"},stdout_path=target/"stdout.bin",stderr_path=target/"stderr.bin",receipt_path=target/"OWNER.json",qualification_seconds=seconds,cleanup_seconds=3)
 success=(owner.get("status")=="OWNED_PROCESS_COMPLETED" and owner.get("returncode")==0
  and owner.get("supervisor_returncode")==0 and owner.get("cleanup",{}).get("complete") is True
  and owner.get("cleanup",{}).get("observed_echild") is True)
 row={"label":label,"command":command,"qualification_seconds":seconds,"cleanup_seconds":3,
  "elapsed_ns":time.monotonic_ns()-start,"success":success,"owner":owner,
  "stdout":pin((target/"stdout.bin").read_bytes()),"stderr":pin((target/"stderr.bin").read_bytes())}
 save(target/"RESULT.json",row);report["calls"].append(row);save(OUT/"RESULT.json",report)
 if not success:raise ValueError("original bounded source/data call failed: "+label)
 return row
def module_args(check=False):
 name="tools.hia_private_header_core_pipeline_native_profile"
 args=["--source",str(SOURCE)]+(["--check"] if check else [])
 code="import runpy,sys;sys.path.insert(0,"+repr(str(SOURCE))+");sys.argv=["+repr(name)+"]+"+repr(args)+";runpy.run_module("+repr(name)+",run_name='__main__')"
 return [sys.executable,"-I","-S","-B","-c",code]

spec=json.loads((BASE/"OBSERVATION_INPUTS.json").read_bytes())
OUT.mkdir(mode=0o700)
before=snapshot();save(OUT/"BEFORE.json",before)
if set(before)!=set(spec["source_pins"]):raise ValueError("complete declared source inventory differs")
for name,expected in spec["source_pins"].items():
 if any(before[name]["pin"][k]!=v for k,v in expected.items()):raise ValueError("fixed public source differs: "+name)
report={"schema":"hepta.hia.private-header-pipeline-authority-source-data.v1","source":spec["source"],
 "source_scope":spec["scope"],"source_file_count":len(before),"success":False,"calls":[],
 "native_calls":0,"ndu_constructor_executed":False,"normal_11_executed":False,
 "whole_cold_qualified":False,"installed_fixture":False}
last_verified=before
start=time.monotonic_ns()
try:
 call("generate",module_args(),120)
 generated=snapshot();save(OUT/"AFTER_GENERATE.json",generated)
 changed=sorted(name for name in before if before[name]["pin"]!=generated[name]["pin"])
 if changed!=sorted(spec["expected_catalogs"]):raise ValueError("normal writer changed other bytes")
 if set(generated)!=set(before):raise ValueError("normal writer changed the source inventory")
 for name,row in generated.items():
  if name in spec["expected_catalogs"]:
   if row["pin"]!=spec["expected_catalogs"][name]:raise ValueError("complete normal catalog bytes differ")
  elif row!=before[name]:raise ValueError("unrelated source physical state changed: "+name)
 last_verified=generated
 report["generated_changes"]=changed
 target=OUT/"generated";target.mkdir(mode=0o700)
 for name in changed:
  path=target/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((SOURCE/name).read_bytes())
 call("check",module_args(True),120)
 checked=snapshot();save(OUT/"AFTER_CHECK.json",checked)
 if checked!=generated:raise ValueError("normal check changed source state")
 last_verified=checked
 command=[sys.executable,"-I","-S","-B",str(SOURCE/"tools/run_hia_unittest_gate.py"),"tests.test_hia_private_header_core_pipeline"]
 call("controls",command,180)
 controlled=snapshot();save(OUT/"AFTER_CONTROLS.json",controlled)
 if controlled!=checked:raise ValueError("source/data controls changed source state")
 last_verified=controlled
 stderr=(OUT/"controls/stderr.bin").read_text()
 if "Ran 11 tests in " not in stderr or not stderr.rstrip().endswith("OK") or "skipped=" in stderr:
  raise ValueError("exact eleven controls did not all pass without skip")
 report.update(success=True,tests=11,skips=0,source_unchanged_except_declared_normal_outputs=True)
except BaseException:
 report["error"]=traceback.format_exc()
finally:
 try:
  final=snapshot();save(OUT/"FINAL.json",final)
  if final!=last_verified:raise ValueError("final source differs from last complete checked physical map")
  report["final_physical_match"]=True
 except BaseException:
  report["success"]=False
  report["final_physical_match"]=False
  report["final_error"]=traceback.format_exc()
 report["elapsed_ns"]=time.monotonic_ns()-start
 save(OUT/"RESULT.json",report)
 print(json.dumps(report,sort_keys=True))
sys.exit(0 if report["success"] else 1)
