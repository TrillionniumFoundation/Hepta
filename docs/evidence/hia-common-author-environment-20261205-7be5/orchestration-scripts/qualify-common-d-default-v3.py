#!/usr/bin/env python3
"""Execute the original native-default installation gate on an exact derived D."""
from pathlib import Path
from hashlib import sha1,sha256
import argparse,importlib.metadata,json,os,platform,re,shutil,stat,subprocess,sys,time,traceback
# Match the original CI checkout/generator modes; keep strict 0644 custody checks.
TASK_INITIAL_UMASK=os.umask(0o022)
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--head",required=True)
parser.add_argument("--derivation-root",type=Path,required=True)
parser.add_argument("--run-name",required=True)
args=parser.parse_args()
assert re.fullmatch(r"[0-9a-f]{40}",args.head)
assert re.fullmatch(r"[a-z0-9-]{1,80}",args.run_name)
DERIVATION=args.derivation_root.resolve(strict=True)
assert DERIVATION.name=="derivation" and DERIVATION.parent.parent==ROOT
delivery_raw=(DERIVATION/"delivery-manifest.json").read_bytes()
delivery=json.loads(delivery_raw)
derivation=json.loads((DERIVATION/"orchestration.json").read_bytes())
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def fpin(p):return pin(Path(p).read_bytes())
assert delivery["passed"] and derivation["passed"]
assert pin(delivery_raw)==derivation["delivery_manifest"]
assert fpin(DERIVATION/"delivery.tar")==delivery["archive"]==derivation["archive"]
assert len(delivery["files"])==13
assert sum("/bootstrap/" in n for n in delivery["files"])==9
assert sum("/frontend/" in n for n in delivery["files"])==4
F=delivery["source"]["head"]
assert re.fullmatch(r"[0-9a-f]{40}",F) and F!=args.head
OUT=ROOT/args.run_name
OUT.mkdir(mode=0o700)
SOURCE=OUT/"source"
report={"schema":"hia.exact-derived-default-install-orchestration.v1","passed":False,
 "requested_D":args.head,"qualified_source":delivery["source"],"derivation_manifest":pin(delivery_raw),
 "source_directory":str(SOURCE),"host":platform.node(),"started_unix_ns":time.time_ns(),
 "initial_umask":oct(TASK_INITIAL_UMASK),"execution_umask":"0o022",
 "whole_native_delivery_qualified":False,"worker_business_qualified":False,
 "outer_workflow_timeout_seconds":21600,"inner_cold_work_seconds":180,"inner_cold_cleanup_seconds":3,
 "historical_qualification_reused":False,"github_actions_execution":False}
ENV=os.environ.copy();ENV.pop("PYTHONPATH",None);ENV.pop("PYTHONHOME",None);ENV.pop("LD_LIBRARY_PATH",None)
config=json.loads((ROOT/"python-3.12.14-relocated-v2/report.json").read_bytes())
ENV.update(config["environment"]);ENV["PYTHONDONTWRITEBYTECODE"]="1";ENV["GIT_OPTIONAL_LOCKS"]="0"
PYTHON=str(ROOT/"native-install-venv-relocated-v1/bin/python3.12")
ENV["PATH"]=str(Path(PYTHON).parent)+os.pathsep+ENV.get("PATH","")
def write(name,value):(OUT/name).write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
def save():write("orchestration.json",report)
def git(cwd,*a):
 p=subprocess.run(["/usr/bin/git","--no-replace-objects",*a],cwd=cwd,env=ENV,capture_output=True,timeout=90)
 if p.returncode:raise RuntimeError((a,p.returncode,p.stderr.decode(errors="replace")))
 return p.stdout
def prepare_original_workflow_source():
 # Preserve the exact private-source preparation from the original separate CI step.
 # Its umask 077 does not carry into the subsequent build shell (normal umask 022).
 assert not git(SOURCE,"status","--porcelain=v1")
 tracked=git(SOURCE,"ls-files","-z").split(b"\0")
 tracked=[os.fsdecode(p) for p in tracked if p]
 expected={};before={}
 for name in tracked:
  target=SOURCE/name;s=target.lstat()
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1,("tracked source custody",name)
  before[name]={"mode":oct(stat.S_IMODE(s.st_mode)),**fpin(target)}
  expected[name]=0o500 if s.st_mode&0o111 else 0o400
 old_umask=os.umask(0o077)
 try:
  for start in range(0,len(tracked),128):
   p=subprocess.run(["/usr/bin/chmod","u=rX,go=","--",*tracked[start:start+128]],cwd=SOURCE,env=ENV,capture_output=True)
   assert p.returncode==0,(p.returncode,p.stderr)
  for current,directories,_files in os.walk(SOURCE,followlinks=False):
   current_path=Path(current)
   if current_path==SOURCE:
    directories[:]=[d for d in directories if d!=".git"]
   for name in directories:
    assert not (current_path/name).is_symlink(),("source directory symlink",current_path/name)
   current_path.chmod(0o700)
  private_tmp=OUT/"hia-native-default-tmp"
  private_tmp.mkdir(mode=0o700)
 finally:os.umask(old_umask)
 assert old_umask==0o022
 counts={}
 for name in tracked:
  target=SOURCE/name;s=target.lstat()
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
  assert stat.S_IMODE(s.st_mode)==expected[name],name
  assert fpin(target)=={k:before[name][k] for k in ("bytes","sha256")},name
  key=oct(expected[name]);counts[key]=counts.get(key,0)+1
 assert not git(SOURCE,"status","--porcelain=v1")
 assert stat.S_IMODE(private_tmp.stat().st_mode)==0o700
 ENV["TMPDIR"]=str(private_tmp)
 executables={}
 for name in ("strace","as","objcopy"):
  selected=shutil.which(name,path=ENV["PATH"]);assert selected,name
  executables[name]=selected
 p=subprocess.run([PYTHON,"-B","-m","pip","--version"],cwd=SOURCE,env=ENV,capture_output=True)
 (OUT/"workflow-prerequisites.stdout").write_bytes(p.stdout)
 (OUT/"workflow-prerequisites.stderr").write_bytes(p.stderr)
 assert p.returncode==0,(p.returncode,p.stderr)
 return {"original_workflow":fpin(SOURCE/".github/workflows/hia-native-default-install.yml"),
 "tracked_files":len(tracked),"source_modes":counts,"source_content_unchanged":True,
 "directory_mode":"0o700","prepare_umask":"0o077","build_umask":"0o022",
 "private_tmp":str(private_tmp),"required_executables":executables,
 "pip_probe":{"returncode":p.returncode,"stdout":pin(p.stdout),"stderr":pin(p.stderr)}}
def snapshot():
 return {"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)),"load_average":os.getloadavg(),
 "memory":Path("/proc/meminfo").read_text(),"disk_free_bytes":shutil.disk_usage(OUT).free,
 "pressure":{k:(Path("/proc/pressure")/k).read_text() for k in ("cpu","memory","io")}}
save()
try:
 assert sys.version_info[:3]==(3,12,14),sys.version
 assert Path(sys.executable).absolute()==Path(PYTHON)
 assert config["passed"] and config["downloaded"]==config["expected"]
 pins={"setuptools":"78.1.1","wheel":"0.46.3","jsonschema":"4.26.0"}
 observed={k:importlib.metadata.version(k) for k in pins}
 assert observed==pins,observed
 report["python"]={"executable":PYTHON,"version":sys.version,"pinned_dependencies":observed}
 cache=ROOT/"source-6070"
 assert not git(cache,"status","--porcelain=v1","--untracked-files=no")
 git(cache,"fetch","--no-tags","--depth=2","origin",args.head)
 git(cache,"worktree","add","--detach",str(SOURCE),args.head)
 identity={"head":git(SOURCE,"rev-parse","HEAD").decode().strip(),
           "tree":git(SOURCE,"rev-parse","HEAD^{tree}").decode().strip()}
 assert identity["head"]==args.head
 commit=git(SOURCE,"cat-file","commit",args.head)
 assert sha1(b"commit "+str(len(commit)).encode()+b"\0"+commit).hexdigest()==args.head
 parents=[s.split()[1] for s in commit.decode().splitlines() if s.startswith("parent ")]
 assert parents==[F],parents
 assert git(SOURCE,"rev-parse",F+"^{tree}").decode().strip()==delivery["source"]["tree"]
 changed=git(SOURCE,"diff-tree","--no-commit-id","--name-only","-r",F,args.head).decode().splitlines()
 assert set(changed)<=set(delivery["files"]) and changed,changed
 for name,expected in delivery["files"].items():
  raw=(SOURCE/name).read_bytes()
  assert pin(raw)=={k:expected[k] for k in ("bytes","sha256")},name
  assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected["git_blob"],name
  tree_row=git(SOURCE,"ls-tree","HEAD","--",name).decode().split()
  assert tree_row[0]==expected["git_mode"] and tree_row[2]==expected["git_blob"],name
 assert not git(SOURCE,"status","--porcelain=v1","--untracked-files=no")
 assert not git(SOURCE,"ls-files","*AGENTS.md"),"Review new AGENTS.md before execution"
 workflow=SOURCE/".github/workflows/hia-native-default-install.yml"
 assert fpin(workflow)=={"bytes":3625,"sha256":"ea9dd21f124487da15203fe4c24a7667cfb7fa6342ff96185671bcc1fd8e2b80"}
 cold=json.loads((SOURCE/"docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())["native_cold_qualification"]
 assert cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3
 phases=cold["phase_plan_catalog"]
 assert len(phases)==60 and len({p["id"] for p in phases})==60
 report["native_domain"]={"paths":len(json.loads((SOURCE/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())["paths"]),
 "phases":60,"nodes":sum(p["node_count"] for p in phases),"work_seconds":180,"cleanup_seconds":3}
 assert report["native_domain"]["paths"]==1910
 report["D_identity"]=identity;report["D_only_changes"]=changed
 report["default_workflow"]=fpin(workflow)
 report["workflow_source_preparation"]=prepare_original_workflow_source()
 qualifier=SOURCE/"tools/qualify_hia_native_default_distribution.py"
 report["actual_original_qualifier"]=fpin(qualifier)
 report["command"]=[PYTHON,"-B",str(qualifier),"--source",str(SOURCE),
 "--output",str(OUT/"default-install"),"--build-default","--reuse-cold-for-false"]
 write("hardware-before.json",snapshot());save()
 started=time.monotonic_ns()
 with (OUT/"default-install.stdout").open("xb") as stdout,(OUT/"default-install.stderr").open("xb") as stderr:
  result=subprocess.run(report["command"],cwd=SOURCE,env=ENV,stdout=stdout,stderr=stderr)
 report["execution"]={"returncode":result.returncode,"wall_ns":time.monotonic_ns()-started,
 "stdout":fpin(OUT/"default-install.stdout"),"stderr":fpin(OUT/"default-install.stderr")}
 save()
 assert result.returncode==0,report["execution"]
 qualification_path=OUT/"default-install/result.json"
 qualification=json.loads(qualification_path.read_bytes())
 assert qualification["passed"] and qualification["source_head"]==args.head
 assert qualification["public_default_calls"]==2 and qualification["actual_native_builds"]==2
 assert qualification["reference_build_called"] is False and qualification["terminal_source_unchanged"] is True
 assert len(qualification["cases"])==2 and [c["name"] for c in qualification["cases"]]==["omitted","explicit-false"]
 assert not qualification["cases"][0]["qualified_first_cold_reused"]
 assert qualification["cases"][1]["qualified_first_cold_reused"]
 for case in qualification["cases"]:
  artifact=case["artifact_gate"]
  assert artifact["passed"] and artifact["original_cli_cases"]==7
  assert artifact["all_installed_native_members_identical"] and artifact["no_hosted_runtime_files"]
  assert artifact["terminal_inputs_unchanged"]
  assert len(case["actual_native_adapter_calls"])==1 and not case["observed_reference_calls"]
 assert git(SOURCE,"rev-parse","HEAD").decode().strip()==args.head
 assert git(SOURCE,"rev-parse","HEAD^{tree}").decode().strip()==identity["tree"]
 assert not git(SOURCE,"status","--porcelain=v1","--untracked-files=no")
 report["original_qualification_result"]=fpin(qualification_path)
 report["public_default_calls"]=2;report["actual_native_builds"]=2
 report["original_cli_cases_per_installation"]=7
 report["passed"]=True
 write("hardware-after.json",snapshot());save()
 print(json.dumps(report,sort_keys=True),flush=True)
 print("ORIGINAL_NATIVE_DEFAULT_AND_FALSE_INSTALLATION_GATE_PASSED",flush=True)
except BaseException:
 report["error"]=traceback.format_exc()
 try:write("hardware-failure.json",snapshot())
 except BaseException:pass
 save();raise
