"""Exact A12-r2 current profile-owner C6 component gate; original reference-fixture 1830+3 owner."""
from __future__ import annotations
import hashlib,json,os,stat,subprocess,sys,time,traceback
from pathlib import Path
os.umask(0o022)
os.sched_setaffinity(0,{31})
ROOT=Path("/home/qq/hia-audit-38b4-20261213/current-profile-owner-a12-r2-38b4")
SOURCE=ROOT/"Hepta"
OUT=ROOT/"native-components-v1"
HEAD="a6f51265b222ef9491b5ef9b222d742d8ead0b91"
TREE="70b6e2cff7ab7b8e09a65775c18a34ca56c68ef7"
MAP="8ec5e79f7095df2015d9faded40c6afbc0d33e9d8cd9a9114b07f7fda93817e0"
SOURCE_GATE_PIN={"bytes":10874,"sha256":"b52c8936c15a5c1f03066b69e4eb07f9af91a43e711a877a2b3db00d1ef911c2"} # fixed to the complete original successful source gate before execution
SUPPLIER=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1")
INPUTS={
 "compiler":SUPPLIER/"native-cold-storage/cold/qualification/base/B3.flat",
 "source_builder":SUPPLIER/"chain/source-bootstrap/hia-source-build",
 "cold_report":SUPPLIER/"native-cold-storage/cold/final-cold.json",
 "post_release_report":SUPPLIER/"chain/qualification.json",
 "publication_report":SUPPLIER/"canonical-publication-v1/OWNER.json"}
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
assert not OUT.exists(),"one new output directory is required"
OUT.mkdir(mode=0o700)
TMP=OUT/"tmp";TMP.mkdir(mode=0o700)
os.environ["TMPDIR"]=str(TMP)
sys.path.insert(0,str(SOURCE))
from tools import hia_reference_fixture_process_owner as owner
from tools import hia_current_constructor_component_replay as binding
from tools import build_hia_current_publication_root as constructor
def wire(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def write(name,value):
 raw=wire(value);p=OUT/name
 with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def git(*args):
 return subprocess.check_output(["git","-c","core.fsmonitor=false","-C",str(SOURCE),*args],timeout=60)
def snapshot(label):
 assert git("rev-parse","HEAD").decode().strip()==HEAD
 assert git("rev-parse","HEAD^{tree}").decode().strip()==TREE
 assert git("status","--porcelain","--untracked-files=all")==b""
 hashes={};physical={}
 entries=git("ls-files","--stage","-z").split(b"\0")
 for row in entries:
  if not row:continue
  header,sep,name=row.partition(b"\t")
  mode,blob,stage=header.split()
  assert sep and stage==b"0" and mode in (b"100644",b"100755")
  name=name.decode()
  path=SOURCE/name
  assert Path(name).as_posix()==name and not Path(name).is_absolute() and ".." not in Path(name).parts
  assert path.resolve(strict=True)==path
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
  try:
   before=os.fstat(fd)
   assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
   assert stat.S_IMODE(before.st_mode)==(0o755 if mode==b"100755" else 0o644)
   digest=hashlib.sha256();total=0
   while True:
    raw=os.read(fd,1<<20)
    if not raw:break
    total+=len(raw);digest.update(raw)
   after=os.fstat(fd)
   stamp=tuple(getattr(before,n) for n in FIELDS)
   assert stamp==tuple(getattr(after,n) for n in FIELDS) and total==before.st_size
  finally:os.close(fd)
  hashes[name]=digest.hexdigest();physical[name]=list(stamp)
 assert len(hashes)==11027
 assert pin(wire(hashes))["sha256"]==MAP
 map_pin=write(label+".SOURCE_SHA256.json",hashes)
 physical_pin=write(label+".SOURCE_PHYSICAL.json",physical)
 return {"commit":HEAD,"tree":TREE,"files":len(hashes),"clean":True,"source_map":map_pin,"physical":physical_pin},hashes,physical
def inputs_snapshot(label):
 rows={}
 for name,path in INPUTS.items():
  raw,stamp=binding.previous._physical_read(path)
  assert pin(raw)==binding._input_identities(binding.UNIFIED_INPUT_PROFILE)[name]
  rows[name]={"path":str(path),**pin(raw),"physical_stamp":list(stamp)}
 write(label+".INPUTS.json",rows)
 return rows
started=time.monotonic()
result={"schema":"hepta.audit.current-constructor-components-owned.v1","passed":False,
 "qualification_seconds":1830,"cleanup_seconds":3,"per_native_call_seconds":120,
 "source":{"commit":HEAD,"tree":TREE,"files":11027,"source_map_sha256":MAP},
 "whole_release_qualified":False,"exception":None,
 "resources":{"cpu_affinity":sorted(os.sched_getaffinity(0)),"nice":os.getpriority(os.PRIO_PROCESS,0),
  "additional_address_space_or_memory_limit":False,"python":sys.version,
  "available_filesystem_bytes":os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize}}
before=before_inputs=None
try:
 freeze_raw=(ROOT/"source-freeze-v1/RESULT.json").read_bytes()
 freeze=json.loads(freeze_raw)
 assert freeze["passed"] is True and freeze["head"]==HEAD and freeze["tree"]==TREE and freeze["tracked"]==11027 and freeze["source_map"]["sha256"]==MAP
 assert pin(freeze_raw)=={"bytes":680,"sha256":"21007795122957988a92587dc1a9fd2e691ac4565d5d5eba5ef9ecdf46155e37"}
 controls_raw=(ROOT/"source-gate-v1/RESULT.json").read_bytes()
 controls=json.loads(controls_raw)
 assert SOURCE_GATE_PIN is not None and pin(controls_raw)==SOURCE_GATE_PIN
 assert controls["schema"]=="hepta.audit.a12-producer-source-owned.v1"
 assert controls["passed"] is True and controls["unit_tests"]==87 and controls["skipped"]==0 and controls["native_calls"]==0
 assert controls["source"]=={"head":HEAD,"tree":TREE,"files":11027}
 assert controls["budget_seconds"]==900 and controls["cleanup_seconds"]==3
 assert controls["source_freeze"]==pin(freeze_raw)
 assert controls["new_cold_executed"] is False and controls["new_component_gate_executed"] is False and controls["whole_ordinary_qualified"] is False
 expected_controls={"owned_completed","returncode_zero","original_900_plus3_budget","cleanup_complete","all_three_original_commands_zero","all_87_controls_zero_skip","whole_source_bytes_and_physical_unchanged"}
 assert set(controls["checks"])==expected_controls and all(value is True for value in controls["checks"].values())
 assert controls["source_before"]==controls["source_after"]
 assert controls["source_before"]["source_map"]==freeze["source_map"] and controls["source_before"]["physical_map"]==freeze["physical_map"]
 before,hashes,physical=snapshot("before")
 assert before["source_map"]==freeze["source_map"] and before["physical"]==freeze["physical_map"]
 result["source_gate"]=pin(controls_raw)
 result["source_freeze"]=pin(freeze_raw)
 before_inputs=inputs_snapshot("before")
 result["source_before"]=before
 relation=owner.source_relation()
 assert relation["qualification_seconds"]==1830 and relation["cleanup_seconds"]==3
 assert relation["profile_source"]["sha256"]=="65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544"
 assert relation["complete_byte_inverse_verified"] is True and relation["ordinary_cold_budget_seconds"]==180
 result["owner_source_relation"]=relation
 expected_state=constructor.source_state(HEAD)
 command=[sys.executable,"-B",str(SOURCE/binding.OBSERVER),"--base",HEAD,
          "--native-input-profile",binding.UNIFIED_INPUT_PROFILE]
 for name in ("compiler","source_builder","post_release_report","publication_report","cold_report"):
  command.extend(("--"+name.replace("_","-"),str(INPUTS[name])))
 command.extend(("--output",str(OUT/"construction")))
 env=dict(os.environ);env["TMPDIR"]=str(TMP);env["PYTHONDONTWRITEBYTECODE"]="1"
 write("INTENT.json",{"source":expected_state,"command":command,"qualification_seconds":1830,
   "cleanup_seconds":3,"per_native_call_seconds":120,"input_profile":binding.UNIFIED_INPUT_PROFILE,
   "input_pins":binding._input_identities(binding.UNIFIED_INPUT_PROFILE),
   "environment_keys":sorted(env),"private_temporary_directory":str(TMP),
   "inherited_environment_request_retained_privately":True,
   "component_only":True,"new_cold_executed":False,"whole_release_qualified":False})
 returned=owner.run_owned(command,cwd=SOURCE,env=env,
   stdout_path=OUT/"stdout.raw",stderr_path=OUT/"stderr.raw",receipt_path=OUT/"OWNER.json",
   qualification_seconds=1830,cleanup_seconds=3)
 write("OWNER_RETURNED.json",returned);result["owner"]=returned
 report_path=OUT/"construction/report.json"
 report_raw=report_path.read_bytes() if report_path.is_file() else b""
 report=json.loads(report_raw) if report_raw else {}
 result["original_component_report"]=pin(report_raw)
 result["native_calls_observed"]=len(report.get("native_calls",[]))
 after,after_hashes,after_physical=snapshot("after")
 after_inputs=inputs_snapshot("after")
 result["source_after"]=after
 captures=report.get("source_inputs",{})
 result["source_capture_count"]=len(captures)
 provenance_ok=False
 if report.get("passed") is True:
  binding.check_provenance(report["input_provenance"],report["inputs"],
    native_contract=report["source_binding"]["source_generation"]["source_generation"]["native_contract"])
  provenance_ok=True
 future={"tools/hia_current_constructor_physical_evidence.py",
         "docs/hia_current_constructor_prepare_evidence/physical-manifest.json",
         "docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz",
         "tests/test_hia_current_publication_root_ordinary.py"}
 publication=json.loads(INPUTS["publication_report"].read_bytes())
 readback=report.get("consumption",{}).get("readback",{})
 checks={
  "no_audit_exception":True,
  "owned_completed":returned.get("status")=="OWNED_PROCESS_COMPLETED",
  "returncode_zero":returned.get("returncode")==0 and returned.get("supervisor_returncode")==0,
  "original_owner_deadline":returned.get("qualification_seconds")==1830 and returned.get("cleanup_seconds")==3 and returned.get("exit_observed_before_deadline") is True and returned.get("timed_out") is False,
  "complete_cleanup":returned.get("cleanup",{}).get("complete") is True and returned.get("cleanup",{}).get("observed_echild") is True,
  "current_component_report_passed":report.get("schema")==binding.SCHEMA and report.get("scope")==binding.SCOPE and report.get("passed") is True,
  "actual_source_report":report.get("source_before")==expected_state==report.get("source_after"),
  "all_368_actual_calls":len(report.get("native_calls",[]))==368,
  "all_three_stages_twice":set(report.get("strict_replays",{}))==set(binding.STAGES) and all(len(report["strict_replays"][s])==2 and report["strict_replays"][s][0]==report["strict_replays"][s][1] for s in binding.STAGES),
  "complete_cas_byte_readback":readback.get("ordered_calls")==368 and readback.get("strict_graph_replays")==6 and readback.get("native_calls_executed_by_readback")==0 and readback.get("all_image_argument_input_output_bytes_checked") is True and readback.get("all_original_graph_operations_and_comparisons_replayed") is True and readback.get("execution_authority_granted") is False,
  "original_internal_budgets":report.get("budget_seconds")==1830 and report.get("per_native_call_seconds")==120 and type(report.get("elapsed_seconds")) in (int,float) and 0<report["elapsed_seconds"]<1830,
  "actual_native1889_input_domain":provenance_ok and report.get("input_provenance",{}).get("input_domain")==binding.UNIFIED_INPUT_PROFILE and report.get("input_provenance",{}).get("native_source_count")==1889,
  "source_full_bytes_modes_and_physical_unchanged":after==before and after_hashes==hashes and after_physical==physical,
  "native_supplier_bytes_and_physical_unchanged":after_inputs==before_inputs,
  "all_thirteen_current_canonical_assets_captured":all(captures.get(n)=={k:r[k] for k in ("bytes","sha256")} for n,r in publication["portable_files"].items()) and len(publication["portable_files"])==13,
  "source_successor_capture_boundary":not(set(captures)&future) and all(name in captures for name in (binding.SELF,binding.OBSERVER,"tools/hia_current_constructor_release_binding.py")),
  "no_whole_release_or_execution_authority_transfer":all(report.get(n) is False for n in binding.FALSE_CLAIMS) and report.get("current_products")==binding.PRODUCTS,
 }
 result["checks"]=checks
 result["passed"]=all(checks.values())
except BaseException:
 result["exception"]=traceback.format_exc()
 result.setdefault("checks",{})["no_audit_exception"]=False
 result["passed"]=False
finally:
 if before is not None and "source_after" not in result:
  try:
   after,_,_=snapshot("after");result["source_after"]=after
   result["after_inputs"]=inputs_snapshot("after")
  except BaseException:result["after_error"]=traceback.format_exc()
 result["elapsed_seconds"]=time.monotonic()-started
 result["artifacts"]={p.name:pin(p.read_bytes()) for p in OUT.iterdir() if p.is_file() and p.name!="RESULT.json"}
 write("RESULT.json",result)
 print(json.dumps({"passed":result["passed"],"native_calls_observed":result.get("native_calls_observed",0),"source":result["source"],"checks":result.get("checks",{}),"exception":result.get("exception")},sort_keys=True),flush=True)
raise SystemExit(0 if result["passed"] else 1)
