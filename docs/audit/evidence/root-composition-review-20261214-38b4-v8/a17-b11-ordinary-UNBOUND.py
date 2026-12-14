"""A17 B11 ordinary gate from the exact recovered B8 driver; original fifteen predicates and 1830+3 remain unchanged."""
from __future__ import annotations
import hashlib,json,os,stat,subprocess,sys,time,traceback
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{31})
ROOT=Path("/home/qq/hia-audit-38b4-20261213/current-observed-author-a17-consumer-b11-38b4")
PRODUCER_AUDIT=Path("/home/qq/hia-audit-38b4-20261213/current-observed-source-author-a17-r2-38b4")
SOURCE=ROOT/"Hepta"
OUT=ROOT/"ordinary-v1"
HEAD="333e708e00ff2cdd432be8fd9b21e97ef65d4b3c"
TREE="070c218081ee6bda4333aa12080189fc046b25fb"
MAP="3f354fcc4085a0e12ef5da75d42f69f08479f62a364c590c1fa9026524b8550a"
SOURCE_GATE_SHA="UNBOUND"
FREEZE_PIN=None
assert FREEZE_PIN is not None,"source freeze and the complete affected18 consumer gate are not bound"
PRODUCER={"commit":"b456a2dd12b3808f0b3be6994f5c088767634e53","tree":"bf726799c1f6bab1aa303053b48d93ae348fc660"}
SUPPLIER=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1")
INPUTS={"compiler":SUPPLIER/"native-cold-storage/cold/qualification/base/B3.flat",
 "source_builder":SUPPLIER/"chain/source-bootstrap/hia-source-build",
 "cold_report":SUPPLIER/"native-cold-storage/cold/final-cold.json",
 "post_release_report":SUPPLIER/"chain/qualification.json",
 "publication_report":SUPPLIER/"canonical-publication-v1/OWNER.json"}
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
assert len(HEAD)==40 and set(HEAD)<=set("0123456789abcdef")
assert len(SOURCE_GATE_SHA)==64 and set(SOURCE_GATE_SHA)<=set("0123456789abcdef")
assert not OUT.exists(),"one new ordinary output directory is required"
OUT.mkdir(mode=0o700)
TMP=OUT/"tmp";TMP.mkdir(mode=0o700);os.environ["TMPDIR"]=str(TMP)
sys.path.insert(0,str(SOURCE))
from tools import hia_reference_fixture_process_owner as owner
from tools import hia_current_constructor_component_replay as binding
from tools import hia_current_constructor_physical_evidence as physical_evidence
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
result={"schema":"hepta.audit.current-unified1889-ordinary-preparation-owned.v1","passed":False,
 "qualification_seconds":1830,"cleanup_seconds":3,
 "source":{"commit":HEAD,"tree":TREE,"files":11027,"source_map_sha256":MAP},
 "producer_component_source":PRODUCER,"whole_native_delivery_qualified":False,
 "new_component_gate_executed":False,"new_cold_executed":False,"exception":None,
 "resources":{"cpu_affinity":sorted(os.sched_getaffinity(0)),"nice":os.getpriority(os.PRIO_PROCESS,0),
  "additional_address_space_or_memory_limit":False,"python":sys.version,
  "available_filesystem_bytes":os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize}}
before=before_inputs=None
try:
 freeze_raw=(ROOT/"source-freeze-v1/RESULT.json").read_bytes();freeze=json.loads(freeze_raw)
 gate_raw=(ROOT/"source-gate-v1/RESULT.json").read_bytes();gate=json.loads(gate_raw)
 assert pin(gate_raw)["sha256"]==SOURCE_GATE_SHA and pin(freeze_raw)==FREEZE_PIN
 assert freeze["schema"]=="hepta.audit.a17-consumer-exact-object-source-materialization.v1"
 assert freeze["passed"] is True and freeze["head"]==HEAD and freeze["tree"]==TREE and freeze["tracked"]==11027
 assert freeze["source_map"]["sha256"]==MAP and freeze["source_gate_expected"]==18
 assert freeze["git_clean"] is True and freeze["git_bytes_and_physical_unchanged"] is True
 assert freeze["git_custody"]["alternates"] is False and freeze["git_custody"]["all_git_files_regular_single_link"] is True
 assert len(freeze["checks"])==10 and all(value is True for value in freeze["checks"].values())
 assert gate["schema"]=="hepta.audit.a17-consumer-source-owned.v1"
 assert gate["passed"] is True and gate["unit_tests"]==18 and gate["skipped"]==0
 assert gate["native_calls"]==0 and gate["budget_seconds"]==900 and gate["cleanup_seconds"]==3
 assert gate["new_cold_executed"] is False and gate["new_component_gate_executed"] is False
 assert gate["whole_ordinary_qualified"] is False and gate["producer_qualification_transferred"] is False
 assert gate["source"]=={"head":HEAD,"tree":TREE,"files":11027}
 assert gate["source_freeze"]==pin(freeze_raw)
 assert gate["source_before"]==gate["source_after"]
 gate_source=gate["source_before"]
 assert gate_source["head"]==HEAD and gate_source["tree"]==TREE and gate_source["files"]==11027 and gate_source["clean"] is True
 assert gate_source["source_map"]==freeze["source_map"] and gate_source["physical_map"]==freeze["physical_map"]
 expected_commands=[
  [sys.executable,"-I","-B","tools/generate_hia_current_prepare_c6_source_history.py","--predecessors","/home/qq/hia-audit-38b4-20261213/cfa0-ordinary-prepare-38b4/source-history-preimages-v1","--check"],
  [sys.executable,"-I","-B","tools/generate_hia_selfhost_contract.py","--check"],
  [sys.executable,"-B","tools/run_hia_unittest_gate.py",
   "tests.test_hia_current_constructor_preparation.CurrentSourceGenerationConstructionSourceTests",
   "tests.test_hia_current_publication_root_ordinary.CurrentPublicationRootOrdinaryTests",
   "tests.test_hia_current_constructor_preparation.CurrentConstructorPreparationSourceTests.test_missing_new_evidence_never_falls_back_to_old_record",
   "tests.test_hia_current_constructor_preparation.CurrentConstructorPreparationSourceTests.test_original_physical_capture_guard_still_refuses_current_source"]]
 assert len(gate["commands"])==3 and all(row["command"]==expected_commands[index] and row["returncode"]==0 for index,row in enumerate(gate["commands"]))
 gate_owner=gate["owner"]
 assert gate_owner["status"]=="OWNED_PROCESS_COMPLETED" and gate_owner["returncode"]==0 and gate_owner["supervisor_returncode"]==0
 assert gate_owner["qualification_seconds"]==900 and gate_owner["cleanup_seconds"]==3
 assert gate_owner["timed_out"] is False and gate_owner["exit_observed_before_deadline"] is True
 assert gate_owner["cleanup"]["complete"] is True and gate_owner["cleanup"]["observed_echild"] is True
 expected_gate_checks={"owned_completed","returncode_zero","original_900_plus3_budget","cleanup_complete","all_three_original_commands_zero","all_18_controls_zero_skip","whole_source_bytes_and_physical_unchanged"}
 assert set(gate["checks"])==expected_gate_checks and all(value is True for value in gate["checks"].values())
 result["source_gate"]=pin(gate_raw);result["source_freeze"]=pin(freeze_raw)
 producer_gate_raw=(PRODUCER_AUDIT/"source-gate-v1/RESULT.json").read_bytes()
 component_gate_raw=(PRODUCER_AUDIT/"native-components-v1/RESULT.json").read_bytes()
 assert pin(producer_gate_raw)=={"bytes":10959,"sha256":"adc2be9e937264d413ea0b2bc8bcf7f7af86c6a453d4e504fd22f74677801675"}
 assert pin(component_gate_raw)=={"bytes":9409,"sha256":"9d448ab46ab9ca047275a51dbf71183f708e93713d8c06d60c026816b6923238"}
 producer_gate=json.loads(producer_gate_raw);component_gate=json.loads(component_gate_raw)
 assert producer_gate["passed"] is True and producer_gate["unit_tests"]==117 and producer_gate["skipped"]==0
 assert producer_gate["source"]=={"head":PRODUCER["commit"],"tree":PRODUCER["tree"],"files":11027}
 assert component_gate["passed"] is True and component_gate["native_calls_observed"]==368 and component_gate["source_capture_count"]==2209
 assert component_gate["source"]["commit"]==PRODUCER["commit"] and component_gate["source"]["tree"]==PRODUCER["tree"]
 assert len(component_gate["checks"])==17 and all(value is True for value in component_gate["checks"].values())
 result["producer_source_gate"]=pin(producer_gate_raw);result["producer_component_gate"]=pin(component_gate_raw)
 before,hashes,physical=snapshot("before");before_inputs=inputs_snapshot("before")
 assert before["source_map"]==freeze["source_map"] and before["physical"]==freeze["physical_map"]
 result["source_before"]=before
 assert physical_evidence.SOURCE_STATE==PRODUCER and physical_evidence.SOURCE_CAPTURE_COUNT==2209
 assert physical_evidence.MANIFEST_PIN=={"bytes":1121,"sha256":"7a458ebe2bf26074e57edf628412b2b83c11c2898978dfd806fd26d87dcbf94b"}
 assert physical_evidence.EXPANDED_PIN=={"bytes":3960845,"sha256":"dba81ccede4121efd89b0b0fea9f8263cb8e14774d267876c3e53edcee5a587a"}
 current_report=physical_evidence._REPORT_VALUE
 assert current_report["passed"] is True and current_report["source_before"]==current_report["source_after"]==PRODUCER
 assert len(current_report["native_calls"])==368 and len(current_report["source_inputs"])==2209
 for n,p in current_report["source_inputs"].items():assert pin((SOURCE/n).read_bytes())==p,n
 relation=owner.source_relation()
 assert relation["qualification_seconds"]==1830 and relation["cleanup_seconds"]==3
 assert relation["profile_source"]["sha256"]=="65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544"
 assert relation["complete_byte_inverse_verified"] is True and relation["ordinary_cold_budget_seconds"]==180
 result["owner_source_relation"]=relation
 command=[sys.executable,"-I","-B",str(SOURCE/"tools/hia_native_final_proof_consumer_prepare.py"),"--root",str(SOURCE)]
 env=dict(os.environ);env["TMPDIR"]=str(TMP);env["PYTHONDONTWRITEBYTECODE"]="1"
 write("INTENT.json",{"source":{"commit":HEAD,"tree":TREE},"command":command,"qualification_seconds":1830,
  "cleanup_seconds":3,"ordinary_write":False,"borrowed_suite":False,"expected_retained_authors":14,
  "expected_current_paths":37,"expected_relations":50,"producer_component_source":PRODUCER,
  "producer_source_capture_count":2209,"producer_actual_native_calls":368,
  "producer_source_controls":117,"affected_consumer_source_controls":18,"combined_121_suite_executed":False,
  "source_gate":pin(gate_raw),"physical_manifest":physical_evidence.MANIFEST_PIN,
  "environment_keys":sorted(env),"private_temporary_directory":str(TMP),
  "inherited_environment_request_retained_privately":True,
  "new_component_gate_executed":False,"new_cold_executed":False,"whole_native_delivery_qualified":False})
 returned=owner.run_owned(command,cwd=SOURCE,env=env,stdout_path=OUT/"stdout.raw",
  stderr_path=OUT/"stderr.raw",receipt_path=OUT/"OWNER.json",qualification_seconds=1830,cleanup_seconds=3)
 write("OWNER_RETURNED.json",returned);result["owner"]=returned
 stdout=(OUT/"stdout.raw").read_bytes();stderr=(OUT/"stderr.raw").read_bytes()
 report=json.loads(stdout) if returned.get("returncode")==0 and stdout else {}
 result["ordinary_report"]=pin(stdout);result["ordinary_stderr"]=pin(stderr)
 after,after_hashes,after_physical=snapshot("after");after_inputs=inputs_snapshot("after")
 result["source_after"]=after
 selection=report.get("native_final_publication_policy_selection",{})
 current=report.get("native_final_prepare_compiler_selection",{})
 construction=current.get("complete_physical_graph_construction",{})
 proof=report.get("native_final_proof_selection",{})
 retained=report.get("retained_preparation",{})
 publication=json.loads(INPUTS["publication_report"].read_bytes())
 checks={
 "no_audit_exception":True,
 "owned_completed":returned.get("status")=="OWNED_PROCESS_COMPLETED",
 "returncode_zero":returned.get("returncode")==0 and returned.get("supervisor_returncode")==0,
 "original_owner_deadline":returned.get("qualification_seconds")==1830 and returned.get("cleanup_seconds")==3 and returned.get("exit_observed_before_deadline") is True and returned.get("timed_out") is False,
 "complete_cleanup":returned.get("cleanup",{}).get("complete") is True and returned.get("cleanup",{}).get("observed_echild") is True,
 "original_fourteen_authors_replayed":retained.get("retained_graphs_replayed")==14,
 "complete_original_function_inverse":report.get("complete_original_function_inverse_verified") is True,
 "physical_capture_not_rewritten":report.get("physical_capture_rewritten") is False and proof.get("physical_capture_rewritten") is False,
 "actual_current_thirty_seven_paths_and_fifty_relations":selection.get("complete_unique_paths")==37 and selection.get("complete_relation_edges")==50,
 "actual_current_component_producer_preserved":construction.get("source")==PRODUCER and construction.get("native_calls")==368 and construction.get("complete_actual_source_captures")==2209 and construction.get("strict_replays_per_graph")==2,
 "actual_current_component_report_pins":construction.get("report")=={"path":physical_evidence.REPORT,"compressed":physical_evidence.REPORT_PIN,"expanded":physical_evidence.EXPANDED_PIN},
 "whole_source_bytes_modes_physical_unchanged":after==before and after_hashes==hashes and after_physical==physical,
 "native_supplier_bytes_and_physical_unchanged":after_inputs==before_inputs,
 "all_thirteen_current_canonical_assets_unchanged":len(publication["portable_files"])==13 and all(pin((SOURCE/n).read_bytes())=={k:r[k] for k in ("bytes","sha256")} for n,r in publication["portable_files"].items()),
 "no_native_or_historical_scope_upgrade":proof.get("native_execution_claimed") is False and proof.get("whole_cold_qualified") is False and proof.get("whole_native_delivery_qualified") is False and current.get("historical_qualification_transferred") is False and selection.get("current_whole_source_execution_qualified") is False,
 }
 result["checks"]=checks;result["passed"]=all(checks.values())
except BaseException:
 result["exception"]=traceback.format_exc()
 result.setdefault("checks",{})["no_audit_exception"]=False;result["passed"]=False
finally:
 if before is not None and "source_after" not in result:
  try:
   after,_,_=snapshot("after");result["source_after"]=after;result["after_inputs"]=inputs_snapshot("after")
  except BaseException:result["after_error"]=traceback.format_exc()
 result["elapsed_seconds"]=time.monotonic()-started
 result["artifacts"]={p.name:pin(p.read_bytes()) for p in OUT.iterdir() if p.is_file() and p.name!="RESULT.json"}
 write("RESULT.json",result)
 print(json.dumps({"passed":result["passed"],"source":result["source"],"checks":result.get("checks",{}),"exception":result.get("exception")},sort_keys=True),flush=True)
raise SystemExit(0 if result["passed"] else 1)
