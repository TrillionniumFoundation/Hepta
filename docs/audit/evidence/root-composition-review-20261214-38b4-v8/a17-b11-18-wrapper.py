"""A17 consumer B11: both original generation checks and the 18 source controls affected by the new physical receipt, 900+3."""
from __future__ import annotations
import hashlib,json,os,re,stat,subprocess,sys,time,traceback
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{31})
BASE=Path("/home/qq/hia-audit-38b4-20261213/current-observed-author-a17-consumer-b11-38b4")
SOURCE=BASE/"Hepta";OUT=BASE/"source-gate-v1"
HEAD="333e708e00ff2cdd432be8fd9b21e97ef65d4b3c"
TREE="070c218081ee6bda4333aa12080189fc046b25fb"
FREEZE_PIN={"bytes":11236,"sha256":"f095c8ceb6df20ad48706af35c6c53302ef845ffd3c728bd553fe9d0aa5539aa"}
assert FREEZE_PIN is not None,"exact current source-freeze receipt is not bound"
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
COMMANDS=[
 [sys.executable,"-I","-B","tools/generate_hia_current_prepare_c6_source_history.py","--predecessors","/home/qq/hia-audit-38b4-20261213/cfa0-ordinary-prepare-38b4/source-history-preimages-v1","--check"],
 [sys.executable,"-I","-B","tools/generate_hia_selfhost_contract.py","--check"],
 [sys.executable,"-B","tools/run_hia_unittest_gate.py",
  "tests.test_hia_current_constructor_preparation.CurrentSourceGenerationConstructionSourceTests",
  "tests.test_hia_current_publication_root_ordinary.CurrentPublicationRootOrdinaryTests",
  "tests.test_hia_current_constructor_preparation.CurrentConstructorPreparationSourceTests.test_missing_new_evidence_never_falls_back_to_old_record",
  "tests.test_hia_current_constructor_preparation.CurrentConstructorPreparationSourceTests.test_original_physical_capture_guard_still_refuses_current_source"]]
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def write(name,value,replace=False):
 raw=wire(value);path=OUT/name
 if replace:
  temp=OUT/(name+".new")
  with temp.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
  os.replace(temp,path)
 else:
  with path.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def git(*args):return subprocess.check_output(["git","-c","core.fsmonitor=false","-C",str(SOURCE),*args],timeout=60)
def snapshot(label):
 assert git("rev-parse","HEAD").decode().strip()==HEAD
 assert git("rev-parse","HEAD^{tree}").decode().strip()==TREE
 assert git("status","--porcelain","--untracked-files=all")==b""
 hashes,physical={},{}
 for row in git("ls-files","--stage","-z").split(b"\0"):
  if not row:continue
  header,sep,name=row.partition(b"\t");mode,blob,stage=header.split()
  assert stage==b"0" and mode in (b"100644",b"100755")
  name=name.decode();path=SOURCE/name
  assert path.resolve(strict=True)==path
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
  try:
   before=os.fstat(fd)
   assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
   assert stat.S_IMODE(before.st_mode)==(0o644 if mode==b"100644" else 0o755)
   digest=hashlib.sha256();count=0
   while True:
    data=os.read(fd,1<<20)
    if not data:break
    digest.update(data);count+=len(data)
   after=os.fstat(fd);stamp=tuple(getattr(before,k)for k in FIELDS)
   assert stamp==tuple(getattr(after,k)for k in FIELDS) and count==before.st_size
  finally:os.close(fd)
  hashes[name]=digest.hexdigest();physical[name]=list(stamp)
 assert len(hashes)==11027
 result={"files":11027,"head":HEAD,"tree":TREE,"source_map":write(label+".SOURCE_SHA256.json",hashes),"physical_map":write(label+".SOURCE_PHYSICAL.json",physical),"clean":True}
 return result,hashes,physical
if sys.argv[1:]==["--commands"]:
 rows=[]
 for i,command in enumerate(COMMANDS,1):
  started=time.monotonic()
  with (OUT/(str(i)+".stdout.raw")).open("xb") as stdout,(OUT/(str(i)+".stderr.raw")).open("xb") as stderr:
   p=subprocess.run(command,cwd=SOURCE,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,check=False)
  row={"index":i,"command":command,"returncode":p.returncode,"elapsed_seconds":time.monotonic()-started,
   "stdout":pin((OUT/(str(i)+".stdout.raw")).read_bytes()),"stderr":pin((OUT/(str(i)+".stderr.raw")).read_bytes())}
  rows.append(row);write("COMMANDS.json",rows,replace=i>1)
  print(json.dumps(row,sort_keys=True),flush=True)
  if p.returncode!=0:raise SystemExit(p.returncode or 1)
 raise SystemExit(0)
assert sys.argv[1:]==[]
assert len(HEAD)==40 and len(TREE)==40 and all(c in "0123456789abcdef" for c in HEAD+TREE)
assert not OUT.exists()
OUT.mkdir(mode=0o700);TMP=OUT/"tmp";TMP.mkdir(mode=0o700)
os.environ["TMPDIR"]=str(TMP);os.environ["PYTHONDONTWRITEBYTECODE"]="1"
sys.path.insert(0,str(SOURCE))
from tools import hia_reference_fixture_process_owner as owner
started=time.monotonic();before=None
result={"schema":"hepta.audit.a17-consumer-source-owned.v1","passed":False,"source":{"head":HEAD,"tree":TREE,"files":11027},
 "budget_seconds":900,"cleanup_seconds":3,"unit_tests_expected":18,"native_calls":0,
 "new_cold_executed":False,"new_component_gate_executed":False,"whole_ordinary_qualified":False,
 "producer_qualification_transferred":False,
 "commands":[],"exception":None,"cpu_affinity":sorted(os.sched_getaffinity(0)),"python":sys.version}
try:
 freeze_raw=(BASE/"source-freeze-v1/RESULT.json").read_bytes();freeze=json.loads(freeze_raw)
 assert pin(freeze_raw)==FREEZE_PIN
 assert freeze["passed"] and freeze["head"]==HEAD and freeze["tree"]==TREE and freeze["tracked"]==11027
 before,hashes,physical=snapshot("before")
 assert before["source_map"]==freeze["source_map"] and before["physical_map"]==freeze["physical_map"]
 result["source_before"]=before;result["source_freeze"]=pin(freeze_raw)
 relation=owner.source_relation()
 assert relation["qualification_seconds"]==1830 and relation["cleanup_seconds"]==3
 assert relation["ordinary_cold_budget_seconds"]==180 and relation["complete_byte_inverse_verified"] is True
 result["owner_source_relation"]=relation
 command=[sys.executable,"-I","-B",str(Path(__file__).resolve()),"--commands"]
 write("INTENT.json",{"source":result["source"],"commands":COMMANDS,"budget_seconds":900,"cleanup_seconds":3,
  "prior_producer_controls":117,"consumer_constructor_controls":14,"ordinary_source_controls":4,
  "whole_121_suite_executed":False,"native_calls":0,
  "inherited_environment_request_retained_privately":True,"environment_keys":sorted(os.environ),
  "source_freeze":pin(freeze_raw)})
 returned=owner.run_owned(command,cwd=SOURCE,env=dict(os.environ),stdout_path=OUT/"stdout.raw",
  stderr_path=OUT/"stderr.raw",receipt_path=OUT/"OWNER.json",qualification_seconds=900,cleanup_seconds=3)
 write("OWNER_RETURNED.json",returned);result["owner"]=returned
 if (OUT/"COMMANDS.json").exists():result["commands"]=json.loads((OUT/"COMMANDS.json").read_bytes())
 report=(OUT/"3.stderr.raw").read_text(errors="strict") if (OUT/"3.stderr.raw").exists() else ""
 counts=re.findall(r"^Ran (\d+) tests? in ([0-9.]+)s$",report,re.M)
 result["unit_tests"]=int(counts[-1][0]) if counts else None
 result["unittest_elapsed_seconds"]=float(counts[-1][1]) if counts else None
 result["skipped"]=0 if not re.search(r"skipped[= ]",report) else None
 after,after_hashes,after_physical=snapshot("after");result["source_after"]=after
 checks={
  "owned_completed":returned.get("status")=="OWNED_PROCESS_COMPLETED",
  "returncode_zero":returned.get("returncode")==0 and returned.get("supervisor_returncode")==0,
  "original_900_plus3_budget":returned.get("qualification_seconds")==900 and returned.get("cleanup_seconds")==3 and returned.get("timed_out") is False and returned.get("exit_observed_before_deadline") is True,
  "cleanup_complete":returned.get("cleanup",{}).get("complete") is True and returned.get("cleanup",{}).get("observed_echild") is True,
  "all_three_original_commands_zero":len(result["commands"])==3 and all(row["command"]==COMMANDS[i] and row["returncode"]==0 for i,row in enumerate(result["commands"])),
  "all_18_controls_zero_skip":result["unit_tests"]==18 and result["skipped"]==0 and re.search(r"^OK$",report,re.M) is not None,
  "whole_source_bytes_and_physical_unchanged":before==after and hashes==after_hashes and physical==after_physical}
 result["checks"]=checks;result["passed"]=all(checks.values())
except BaseException:
 result["exception"]=traceback.format_exc();result["passed"]=False
finally:
 if before is not None and "source_after" not in result:
  try:result["source_after"]=snapshot("after")[0]
  except BaseException:result["after_error"]=traceback.format_exc()
 result["elapsed_seconds"]=time.monotonic()-started
 result["artifacts"]={p.name:pin(p.read_bytes()) for p in OUT.iterdir() if p.is_file() and p.name!="RESULT.json"}
 write("RESULT.json",result)
 print(json.dumps({"passed":result["passed"],"source":result["source"],"checks":result.get("checks"),"exception":result["exception"],"elapsed_seconds":result["elapsed_seconds"]},sort_keys=True),flush=True)
raise SystemExit(0 if result["passed"] else 1)

