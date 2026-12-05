#!/usr/bin/env python3
"""Execute existing F-to-D producers after a fresh unchanged-source preparation."""
from pathlib import Path
from hashlib import sha1, sha256
import argparse, json, os, platform, shutil, stat, subprocess, sys, tarfile, time, traceback
# Match the original CI checkout/generator modes; keep strict 0644 custody checks.
TASK_INITIAL_UMASK=os.umask(0o022)
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--preparation-root",type=Path,required=True)
args=parser.parse_args()
P=args.preparation_root.resolve(strict=True)
assert P.parent==ROOT and not P.is_symlink()
prior=json.loads((P/"orchestration.json").read_bytes())
assert prior["passed"] and prior["mode"]=="frozen-preparation"
SOURCE=Path(prior["source"]);HEAD=prior["source_identity"]["head"];TREE=prior["source_identity"]["tree"]
assert SOURCE==P/"source"
OUT=P/"derivation";OUT.mkdir(mode=0o700)
config=json.loads((ROOT/"python-3.12.14-relocated-v2/report.json").read_bytes())
assert config["passed"] and config["downloaded"]==config["expected"]
PYTHON=config["python_executable"]
ENV=os.environ.copy();ENV.pop("PYTHONPATH",None);ENV.pop("PYTHONHOME",None);ENV.pop("LD_LIBRARY_PATH",None)
ENV.update(config["environment"]);ENV["GIT_OPTIONAL_LOCKS"]="0"
report={"schema":"hia.remote-normal-f-to-d-producers.v1","passed":False,
 "source":prior["source_identity"],"host":platform.node(),"source_directory":str(SOURCE),
 "python_executable":PYTHON,"started_unix_ns":time.time_ns(),"steps":[],
 "initial_umask":oct(TASK_INITIAL_UMASK),"execution_umask":"0o022",
 "source_derivation_only":True,"whole_cold_qualified":False,"whole_native_delivery_qualified":False,
 "historical_qualification_reused":False,"production_authority_changed":False}
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def fpin(p):
 h=sha256();n=0
 with Path(p).open("rb") as f:
  for raw in iter(lambda:f.read(1048576),b""):h.update(raw);n+=len(raw)
 return {"bytes":n,"sha256":h.hexdigest()}
def write(name,data):(OUT/name).write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
def save():write("orchestration.json",report)
def git(*a):
 return subprocess.check_output(["/usr/bin/git","--no-replace-objects",*a],cwd=SOURCE,env=ENV,timeout=30)
def clean():
 assert git("rev-parse","HEAD").decode().strip()==HEAD
 assert git("rev-parse","HEAD^{tree}").decode().strip()==TREE
 assert not git("status","--porcelain=v1","--untracked-files=no")
def snapshot():
 return {"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)),
  "load_average":os.getloadavg(),"memory":Path("/proc/meminfo").read_text(),
  "disk_free_bytes":shutil.disk_usage(OUT).free,
  "pressure":{k:(Path("/proc/pressure")/k).read_text() for k in ("cpu","memory","io")},
  "cgroup":{k:(Path("/sys/fs/cgroup")/k).read_text() for k in ("cpu.max","cpu.stat","memory.max") if (Path("/sys/fs/cgroup")/k).is_file()}}
def call(label,argv):
 started=time.monotonic_ns();out=OUT/(label+".stdout");err=OUT/(label+".stderr")
 with out.open("xb") as a,err.open("xb") as b:
  p=subprocess.run(argv,cwd=SOURCE,env=ENV,stdout=a,stderr=b)
 row={"label":label,"argv":argv,"returncode":p.returncode,"wall_ns":time.monotonic_ns()-started,"stdout":fpin(out),"stderr":fpin(err)}
 report["steps"].append(row);save();print("NORMAL_DERIVATION_STEP",label,p.returncode,flush=True)
 assert p.returncode==0,row
 return row
def tool(label,name,argv):
 return call(label,[PYTHON,"-I","-B",str(SOURCE/"tools"/name),*map(str,argv)])
def gate(label,modules,prefix=()):
 return call(label,[*prefix,PYTHON,"-B",str(SOURCE/"tools/run_hia_unittest_gate.py"),*modules])
save()
try:
 clean()
 prep=json.loads((P/"preparation/report.json").read_bytes())
 captured=json.loads((P/"source-input/report.json").read_bytes())
 seeds=json.loads((P/"preseed/report.json").read_bytes())
 assert prep["passed"] and not prep["changed_sources"] and not prep["changed_development_artifacts"]
 cold=json.loads((SOURCE/"docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())["native_cold_qualification"]
 phases=cold["phase_plan_catalog"]
 assert len(phases)==60 and len({x["id"] for x in phases})==60
 assert all(isinstance(x["node_count"],int) and x["node_count"]>0 for x in phases)
 assert cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3
 nodes=sum(x["node_count"] for x in phases)
 assert prep["source_count"]==1910 and prep["phase_count"]==60 and prep["qualification_nodes"]==nodes
 assert prior["native_domain"]=={"paths":1910,"phases":60,"nodes":nodes,"work_seconds":180,"cleanup_seconds":3}
 assert phases==json.loads((P/"phase-catalog-after-author.json").read_bytes())
 report["native_domain"]=prior["native_domain"]
 assert prep["frontend_vm_profile"]=="inline-read-guarded-word-c2-v1"
 assert seeds["passed"] and len(seeds["sources"])==14 and len(seeds["invocations"])==53
 assert captured["source_before"]==captured["source_after"]==prior["source_identity"]
 assert (P/"preparation/source-manifest.hiasxm").read_bytes()==(P/"source-input/source-manifest.hiasxm").read_bytes()
 assert prep["source_manifest"]==captured["manifest"]
 report["workflow"]=fpin(SOURCE/".github/workflows/hia-native-source-derivation.yml")
 gate("direct-edge-source-tests",[
  "tests.test_hia_seed_direct_edges","tests.test_hia_native_source_manifest",
  "tests.test_hia_front_word_c2_source_capture","tests.test_hia_front_word_c2_profile",
  "tests.test_hia_front_inline_reads","tests.test_hia_reference_word_access",
  "tests.test_hia_front_word_c2_workflow","tests.test_hia_cold_source_phase_plans",
  "tests.test_hia_native_prepare_process","tests.test_hia_cold_catalog_consumers",
  "tests.test_hia_native_preparation_products","tests.test_hia_seed_private_literals",
  "tests.test_hia_seed_endian_composition","tests.test_hia_artifact_page_native_source_profile",
  "tests.test_hia_caller_qualifier_source_gate","tests.test_hia_service_bootstrap_sources",
  "tests.test_hia_agent_proof_source_history"])
 call("endian-composition-native",["/usr/bin/timeout","--signal=TERM","--kill-after=3s","240s",
  PYTHON,"-I","-B",str(SOURCE/"tools/qualify_hia_seed_endian_composition.py"),
  "--bootstrap",str(P/"original-roots"),"--output",str(OUT/"endian-composition-native")])
 gate("digest-memo-source-tests",[
  "tests.test_hia_cold_chunk_digest_memo","tests.test_hia_cold_driver_frame",
  "tests.test_hia_cold_bulk_word","tests.test_hia_cold_driver_frame_current"])
 cache=OUT/"digest-memo-empty-cache";cache.mkdir(mode=0o700)
 code="import runpy,sys;sys.path.insert(0,"+repr(str(SOURCE))+");sys.argv=['tools.qualify_hia_cold_driver_frame','--bootstrap',"+repr(str(P/"original-roots"))+",'--output',"+repr(str(OUT/"digest-memo-native-frame"))+",'--mode','current-source-compiler'];runpy.run_module('tools.qualify_hia_cold_driver_frame',run_name='__main__')"
 call("digest-memo-native-frame",[PYTHON,"-I","-B","-X","pycache_prefix="+str(cache),"-c",code])
 gate("page-source-tests",["tests.test_hia_artifact_page_native_source_profile",
  "tests.test_hia_native_page_composition","tests.test_hia_page_profile_composition"])
 gate("worker-source-tests",["tests.test_hia_worker_release_alias",
  "tests.test_hia_worker_install_owner_generation","tests.test_hia_release_owner_constants",
  "tests.test_hia_job_control_v1_release"],
  prefix=("/usr/bin/timeout","--signal=TERM","--kill-after=3s","120s"))
 tool("authoring","author_hia_native_distribution_frontend.py",[
  "--source",SOURCE,"--expected-head",HEAD,"--expected-tree",TREE,"--output",OUT/"authoring"])
 write("construction-hardware-before.json",snapshot())
 tool("construction","hia_native_cold_construct.py",[
  "--source",SOURCE,"--head",HEAD,"--preparation",P/"preparation",
  "--preseed",P/"preseed","--output",OUT/"build"])
 write("construction-hardware-after.json",snapshot())
 tool("bootstrap","export_hia_native_cold_bootstrap.py",[
  "--source",SOURCE,"--expected-head",HEAD,"--expected-tree",TREE,
  "--preseed",P/"preseed","--preseed-sha256",fpin(P/"preseed/report.json")["sha256"],
  "--preparation",P/"preparation","--preparation-sha256",fpin(P/"preparation/report.json")["sha256"],
  "--build",OUT/"build","--build-sha256",fpin(OUT/"build/qualification.json")["sha256"],
  "--output",OUT/"bootstrap"])
 tool("frontend","construct_hia_native_distribution_frontend.py",[
  "--source",SOURCE,"--bootstrap",OUT/"bootstrap/bin",
  "--bootstrap-manifest",OUT/"bootstrap/manifest.json",
  "--bootstrap-manifest-sha256",fpin(OUT/"bootstrap/manifest.json")["sha256"],
  "--initial-root-receipt",P/"original-roots/original-roots.json",
  "--initial-root-receipt-sha256",fpin(P/"original-roots/original-roots.json")["sha256"],
  "--expected-head",HEAD,"--expected-tree",TREE,
  "--authoring-report",OUT/"authoring/report.json",
  "--authoring-report-sha256",fpin(OUT/"authoring/report.json")["sha256"],
  "--output",OUT/"frontend"])
 reports={"preseed/report.json":P/"preseed/report.json","preparation/report.json":P/"preparation/report.json",
  "authoring/report.json":OUT/"authoring/report.json","build/qualification.json":OUT/"build/qualification.json",
  "bootstrap.export.json":OUT/"bootstrap.export.json","frontend/qualification.json":OUT/"frontend/qualification.json"}
 for label,path in reports.items():assert json.loads(path.read_bytes())["passed"] is True,label
 frontend=json.loads((OUT/"frontend/qualification.json").read_bytes())
 assert frontend["source_before"]==frontend["source_after"]==prior["source_identity"]
 assert frontend["independent_rebuilds"]==2 and frontend["complete_product_bytes_equal"]
 delivery=OUT/"delivery";delivery.mkdir(mode=0o700);files={}
 for original,relative in ((OUT/"bootstrap","native/bootstrap/linux-x86_64"),(OUT/"frontend/frontend","native/frontend/linux-x86_64")):
  for path in sorted(original.rglob("*")):
   if path.is_dir():continue
   info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
   name=relative+"/"+path.relative_to(original).as_posix();raw=path.read_bytes()
   target=delivery/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
   with target.open("xb") as f:f.write(raw)
   target.chmod(stat.S_IMODE(info.st_mode));assert target.read_bytes()==raw
   files[name]={**pin(raw),"mode":stat.S_IMODE(info.st_mode),"git_mode":"100755" if info.st_mode&0o100 else "100644",
    "git_blob":sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
 assert len(files)==13 and sum("/bootstrap/" in n for n in files)==9 and sum("/frontend/" in n for n in files)==4
 clean()
 archive=OUT/"delivery.tar"
 with tarfile.open(archive,"w",format=tarfile.USTAR_FORMAT) as tar:
  for name in sorted(files):tar.add(delivery/name,arcname=name,recursive=False)
 with tarfile.open(archive,"r:") as tar:
  assert set(tar.getnames())==set(files) and len(tar.getmembers())==13
  for member in tar.getmembers():
   raw=tar.extractfile(member).read()
   assert member.isfile() and pin(raw)=={k:files[member.name][k] for k in ("bytes","sha256")}
   assert member.mode==files[member.name]["mode"]
 manifest={"schema":"hepta.hia.native-source-derivation-delivery.v1","passed":True,
  "source":prior["source_identity"],"source_derivation_only":True,"whole_cold_qualified":False,
  "whole_native_delivery_qualified":False,"historical_qualification_reused":False,
  "production_authority_changed":False,"files":files,"archive":fpin(archive),
  "reports":{label:fpin(path) for label,path in reports.items()},
  "remote_execution":{"host":platform.node(),"directory":str(OUT),"python":PYTHON,"github_actions_execution":False}}
 write("delivery-manifest.json",manifest)
 report["delivery_manifest"]=fpin(OUT/"delivery-manifest.json")
 report["archive"]=manifest["archive"];report["passed"]=True;save()
 print(json.dumps(manifest,sort_keys=True),flush=True)
 print("NORMAL_F_TO_D_13_DELIVERY_INPUTS_PASSED",flush=True)
except BaseException:
 report["error"]=traceback.format_exc()
 try:write("hardware-failure.json",snapshot())
 except BaseException:pass
 save();raise
