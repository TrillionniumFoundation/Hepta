#!/usr/bin/env python3
"""Run existing common-source preparation; never infer a native qualification."""
from pathlib import Path
from hashlib import sha1, sha256
import argparse, json, os, re, shutil, stat, subprocess, sys, time, traceback
# Match the original CI checkout/generator modes; keep strict 0644 custody checks.
TASK_INITIAL_UMASK=os.umask(0o022)
ROOT=Path("/home/qq/hia-main-controls-7be5-20261205")
VENDOR=Path("/home/qq/hia-release-7be5b2c0120d")
CACHE=ROOT/"committed-source-v1"
CARRIER="10d5d035788cf61cad9db5cb83063d4d0e777fa7"
PARENT="5622dafbcfa10ad0c6f99214994ee7dcf71523e0"
ROOTS=(
 ("hia-seed-assembly",2253647,"671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c"),
 ("hia-seed-projector",418284,"bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369"),
 ("hia-seed-backend",150975,"d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb"),
 ("hia-seed-filter-pack",14373,"bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0"),
 ("hia-cold-qualification-driver",515477,"a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de"),
 ("hia-independent-subprocess",155730,"85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b"),
 ("hia-cold-process-owner",169691,"c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6"),
)
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--head",required=True)
parser.add_argument("--run-name",required=True)
parser.add_argument("--mode",choices=("author","frozen-preparation"),required=True)
args=parser.parse_args()
assert re.fullmatch(r"[a-f0-9]{40}",args.head)
assert re.fullmatch(r"[a-z0-9-]{1,80}",args.run_name)
OUT=ROOT/args.run_name
OUT.mkdir(mode=0o700)
SOURCE=OUT/"source"
python_report=json.loads((VENDOR/"python-3.12.14-relocated-v2/report.json").read_bytes())
assert python_report["passed"] and python_report["downloaded"]==python_report["expected"]
WORKFLOW_PREREQUISITES=VENDOR/"source-workflow-prerequisites-v1/report.json"
workflow_dependencies=json.loads(WORKFLOW_PREREQUISITES.read_bytes())
assert workflow_dependencies["passed"] and workflow_dependencies["qualification_performed"] is False
assert workflow_dependencies["pinned_versions"]=={"attrs":"26.1.0","jsonschema":"4.26.0","jsonschema-specifications":"2025.9.1","packaging":"26.4","pip":"25.0.1","referencing":"0.37.0","rpds-py":"2026.9.1","setuptools":"78.1.1","typing_extensions":"4.16.0","wheel":"0.46.3","z3-solver":"4.15.4.0"}
assert workflow_dependencies["probe"]["packages"]==workflow_dependencies["pinned_versions"]
assert workflow_dependencies["probe"]["z3_runtime"]=="4.15.4" and workflow_dependencies["probe"]["actual_sat_and_unsat"]
PYTHON=workflow_dependencies["python_executable"]
assert PYTHON==str(VENDOR/"source-workflow-venv-v1/bin/python3.12")
ENV=os.environ.copy()
ENV.pop("PYTHONPATH",None);ENV.pop("PYTHONHOME",None);ENV.pop("LD_LIBRARY_PATH",None)
ENV.update(python_report["environment"])
ENV["GIT_OPTIONAL_LOCKS"]="0"
report={"schema":"hia.common-source-native-preparation-orchestration.v1","passed":False,
 "mode":args.mode,"requested_head":args.head,"source":str(SOURCE),"output":str(OUT),
 "python_executable":PYTHON,"source_workflow_prerequisites":str(WORKFLOW_PREREQUISITES),
 "source_workflow_prerequisites_sha256":sha256(WORKFLOW_PREREQUISITES.read_bytes()).hexdigest(),"interpreter_evidence":str(VENDOR/"python-3.12.14-relocated-v2/report.json"),
 "outer_python":sys.version,"steps":[],"started_unix_ns":time.time_ns(),
 "initial_umask":oct(TASK_INITIAL_UMASK),"execution_umask":"0o022",
 "whole_cold_qualified":False,"whole_native_delivery_qualified":False,
 "historical_qualification_reused":False,"source_derivation_only":True}
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def fpin(path):
 h=sha256();n=0
 with Path(path).open("rb") as f:
  for raw in iter(lambda:f.read(1048576),b""):h.update(raw);n+=len(raw)
 return {"bytes":n,"sha256":h.hexdigest()}
def write(name,value):(OUT/name).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
def save():write("orchestration.json",report)
def git(cwd,*argv):
 p=subprocess.run(["/usr/bin/git","--no-replace-objects",*argv],cwd=cwd,env=ENV,capture_output=True,timeout=90)
 if p.returncode:raise RuntimeError((argv,p.returncode,p.stderr.decode(errors="replace")))
 return p.stdout
def snapshot():
 return {"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)),"load":os.getloadavg(),
         "memory":Path("/proc/meminfo").read_text(),"disk_free_bytes":shutil.disk_usage(OUT).free,
         "pressure":{k:(Path("/proc/pressure")/k).read_text() for k in ("cpu","memory","io")},
         "cgroup":{k:(Path("/sys/fs/cgroup")/k).read_text() for k in ("cpu.max","cpu.stat","memory.max") if (Path("/sys/fs/cgroup")/k).is_file()}}
def call(label,argv,required=True):
 started=time.monotonic_ns()
 out=OUT/(label+".stdout");err=OUT/(label+".stderr")
 with out.open("xb") as a,err.open("xb") as b:
  p=subprocess.run(argv,cwd=SOURCE,env=ENV,stdout=a,stderr=b)
 row={"label":label,"argv":argv,"returncode":p.returncode,"wall_ns":time.monotonic_ns()-started,
      "stdout":fpin(out),"stderr":fpin(err)}
 report["steps"].append(row);save()
 print("COMMON_SOURCE_STEP",label,p.returncode,flush=True)
 if required and p.returncode:raise RuntimeError(row)
 return p.returncode
def tool(label,name,argv,required=True):
 return call(label,[PYTHON,"-I","-B",str(SOURCE/"tools"/name),*map(str,argv)],required)
save()
try:
 assert not git(CACHE,"status","--porcelain=v1","--untracked-files=no")
 assert git(CACHE,"rev-parse","HEAD").decode().strip()==args.head
 git(CACHE,"worktree","add","--detach",str(SOURCE),args.head)
 identity={"head":git(SOURCE,"rev-parse","HEAD").decode().strip(),"tree":git(SOURCE,"rev-parse","HEAD^{tree}").decode().strip(),
           "tracked_status":git(SOURCE,"status","--porcelain=v1","--untracked-files=no").decode()}
 assert identity["head"]==args.head and not identity["tracked_status"]
 assert not list(SOURCE.rglob("*.pyc")) and not list(SOURCE.rglob("*.pyo"))
 write("source-identity.json",identity);report["source_identity"]=identity
 agents=git(SOURCE,"ls-files","*AGENTS.md").decode().splitlines()
 assert not agents,("Review new AGENTS.md before running source:",agents)
 raw=(SOURCE/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
 assert pin(raw)=={"bytes":115086,"sha256":"6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45"}
 paths=json.loads(raw)["paths"];assert len(paths)==1910
 metadata=json.loads((SOURCE/"docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())
 cold=metadata["native_cold_qualification"]
 assert cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3
 before_phases=cold["phase_plan_catalog"]
 assert len(before_phases)==60 and len({x["id"] for x in before_phases})==60
 assert all(isinstance(x["node_count"],int) and x["node_count"]>0 for x in before_phases)
 phase_identity=lambda xs:[(x["id"],x["kind"],x["family"],x["label"]) for x in xs]
 report["native_domain_before_author"]={"paths":1910,"phases":60,"nodes":sum(x["node_count"] for x in before_phases),"work_seconds":180,"cleanup_seconds":3}
 write("phase-catalog-before-author.json",before_phases)
 report["workflow"]=fpin(SOURCE/".github/workflows/hia-native-source-derivation.yml")
 write("hardware-before.json",snapshot())
 commit=git(SOURCE,"cat-file","commit",CARRIER)
 assert sha1(b"commit "+str(len(commit)).encode()+b"\0"+commit).hexdigest()==CARRIER
 assert [x.split()[1] for x in commit.decode().splitlines() if x.startswith("parent ")]==[PARENT]
 assert git(SOURCE,"rev-parse",PARENT+"^{tree}").decode().strip()=="3987d656b5baf0138abe2ad8500f798a72bd45f5"
 roots=OUT/"original-roots";roots.mkdir(mode=0o700);rows=[];custody=[]
 for name,size,digest in ROOTS:
  member="native/bootstrap/linux-x86_64/bin/"+name
  blob=git(SOURCE,"rev-parse",CARRIER+":"+member).decode().strip()
  raw=git(SOURCE,"cat-file","blob",blob)
  assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
  assert pin(raw)=={"bytes":size,"sha256":digest}
  target=roots/name
  with target.open("xb") as f:f.write(raw)
  target.chmod(0o500);s=target.lstat()
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and target.read_bytes()==raw
  rows.append({"name":name,"path":str(target),**pin(raw)})
  custody.append({"name":name,"member":member,"git_blob":blob,**pin(raw)})
 write("original-roots/original-roots.json",{"schema":"hepta.hia.native-cold-bootstrap-inputs.v1","historical_qualification_reused":False,"bootstrap":rows})
 write("original-roots/custody.json",{"carrier_commit":CARRIER,"actual_parent":PARENT,"commit_object":pin(commit),"source":identity,"historical_qualification_reused":False,"files":custody})
 tool("source-input","capture_hia_front_word_c2_source_manifest.py",[
  "--authority-profile","inline-read-guarded-word-c2-1910","--source",SOURCE,
  "--expected-head",args.head,"--expected-tree",identity["tree"],"--output",OUT/"source-input"])
 call("trace-preflight",["/usr/bin/strace","-D","-f","--seccomp-bpf","-qq","-e","trace=execve,execveat","-o",str(OUT/"trace-preflight.trace"),"/usr/bin/true"])
 assert not (OUT/"trace-preflight.stderr").read_bytes() and b'execve("/usr/bin/true"' in (OUT/"trace-preflight.trace").read_bytes()
 tool("preseed","hia_native_cold_preseed.py",["--source",SOURCE,"--output",OUT/"preseed","--root-receipt",roots/"original-roots.json"])
 seeds=json.loads((OUT/"preseed/report.json").read_bytes())
 assert seeds["passed"] and len(seeds["sources"])==14 and len(seeds["invocations"])==53
 prep_rc=tool("preparation","hia_native_front_word_c2_prepare.py",[
  "--frontend-vm-profile","inline-read-guarded-word-c2-v1","--source",SOURCE,
  "--base",args.head,"--preseed",OUT/"preseed","--output",OUT/"preparation"],required=False)
 capture_rc=tool("preparation-products","capture_hia_native_preparation_products.py",[
  "--source",SOURCE,"--expected-head",args.head,"--preparation",OUT/"preparation",
  "--source-input",OUT/"source-input","--output",OUT/"preparation-products"],required=False)
 assert prep_rc==0 and capture_rc==0,(prep_rc,capture_rc)
 prep=json.loads((OUT/"preparation/report.json").read_bytes())
 after_cold=json.loads((SOURCE/"docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())["native_cold_qualification"]
 after_phases=after_cold["phase_plan_catalog"]
 assert after_cold["qualification_wall_limit_seconds"]==180 and after_cold["cleanup_wall_limit_seconds"]==3
 assert phase_identity(after_phases)==phase_identity(before_phases)
 assert all(isinstance(x["node_count"],int) and x["node_count"]>0 for x in after_phases)
 nodes=sum(x["node_count"] for x in after_phases)
 assert prep["passed"] and prep["source_count"]==1910 and prep["phase_count"]==60 and prep["qualification_nodes"]==nodes
 report["native_domain"]={"paths":1910,"phases":60,"nodes":nodes,"work_seconds":180,"cleanup_seconds":3}
 write("phase-catalog-after-author.json",after_phases)
 assert prep["frontend_vm_profile"]=="inline-read-guarded-word-c2-v1"
 assert (SOURCE/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()==(git(SOURCE,"show",args.head+":docs/HIA_NATIVE_SOURCE_AUTHORITY.json"))
 report["changed_sources"]=prep["changed_sources"]
 report["changed_development_artifacts"]=prep["changed_development_artifacts"]
 diff=git(SOURCE,"diff","--binary","--abbrev=40")
 (OUT/"normal-author-products.patch").write_bytes(diff)
 report["patch"]=pin(diff)
 status=git(SOURCE,"status","--porcelain=v1","--untracked-files=no").decode()
 report["source_after_status"]=status
 if args.mode=="frozen-preparation":
  assert not prep["changed_sources"] and not prep["changed_development_artifacts"] and not status
  captured=json.loads((OUT/"source-input/report.json").read_bytes())
  assert captured["source_before"]==captured["source_after"]==identity
  assert (OUT/"preparation/source-manifest.hiasxm").read_bytes()==(OUT/"source-input/source-manifest.hiasxm").read_bytes()
  assert prep["source_manifest"]==captured["manifest"]
 report["passed"]=True
 write("hardware-after.json",snapshot());save()
 print(json.dumps({k:report[k] for k in ("passed","mode","source_identity","native_domain","changed_sources","changed_development_artifacts","patch","source_after_status")},sort_keys=True),flush=True)
 print("NORMAL_COMMON_SOURCE_PREPARATION_PASSED",flush=True)
except BaseException:
 report["error"]=traceback.format_exc()
 try:write("hardware-failure.json",snapshot())
 except BaseException:pass
 save();raise
