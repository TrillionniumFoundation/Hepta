# Preparation only: exact artifact-gate pins must be supplied after the original E omitted install has passed.
EXPECTED_ARTIFACT_GATE_BYTES = 212786
EXPECTED_ARTIFACT_GATE_SHA256 = 'eccb71c98b36a245308563750b36125402f0594032de8145862e1923d10470f6'
EXPECTED_INSTALLED_OBSERVER_SHA256 = '0a065c5d4f1cd629e3e4e21e1a8b89c4eba145ade0bd2d6da666711301400b73'
from pathlib import Path
from hashlib import sha256
import os,sys,json,time,subprocess,traceback,signal,stat
base=Path("/home/qian-qi/HeptaRuntimeTasks/hia-D6-canonical-E-exec-release-20261203-2c4ada-v1")
source=Path("/home/qian-qi/HeptaRuntimeTasks/hia-common-D6-R6-installed-20261203-2c4ada/hepta")
case=Path("/home/qian-qi/HeptaRuntimeTasks/hia-common-D6-R6-installed-20261203-2c4ada/campaign-E-v1/acceptance/default-distribution/omitted")
python="/home/qian-qi/hia-compiler-gates-20261202-a0c846c577cc-env/bin/python"
head="c981ee2e9a51406803735c230177321c5cdf59b4";tree="77e7e208f67ed5cfd6369548164e316feaf8cc17"
out=base/"attempt-v1";out.mkdir(mode=0o700)
tmp=out/"private-tmp";tmp.mkdir(mode=0o700)
os.environ["TMPDIR"]=str(tmp);os.environ["PYTHONDONTWRITEBYTECODE"]="1"
os.environ.pop("HEPTA_HIA_EXEC_RELEASE_DEVELOPMENT",None)
os.environ.pop("HEPTA_HIA_EXEC_RELEASE_COMPILER_SHA256",None)
report={"schema":"hepta.D6.canonical-E.exec-release-connection-owner.v1","status":"HOLD","parent_campaign_status_granted":False,"whole_native_delivery_qualified":False,"steps":[]}
started=time.monotonic_ns();cold_inputs=None;captures={}
def need(value,message):
 if not value:raise AssertionError(message)
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def save(path,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
 with path.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def content(row):return {k:row[k] for k in ("bytes","sha256")}
def bound(path):
 path=Path(path).absolute();row=fingerprint(path)
 before=captures.setdefault(str(path),row);need(before==row,"physical input changed "+str(path))
 return {"path":str(path),**content(row)}
def run(label,args,timeout):
 row={"label":label,"argv":args,"outer_observer_timeout_seconds":timeout}
 stamp=time.monotonic_ns()
 with (out/(label+".stdout")).open("xb") as stdout,(out/(label+".stderr")).open("xb") as stderr:
  child=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,cwd=source,
      env=dict(os.environ,PYTHONNOUSERSITE="1"),start_new_session=True)
  try:child.wait(timeout=timeout);row["outer_timed_out"]=False
  except subprocess.TimeoutExpired:
   row["outer_timed_out"]=True;os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
  stdout.flush();os.fsync(stdout.fileno());stderr.flush();os.fsync(stderr.fileno())
 row.update(returncode=child.returncode,wall_ns=time.monotonic_ns()-stamp,
     stdout=pin((out/(label+".stdout")).read_bytes()),stderr=pin((out/(label+".stderr")).read_bytes()))
 report["steps"].append(row);save(out/(label+".json"),row)
 print(json.dumps({"phase":label,**row}),flush=True)
 need(row["returncode"]==0 and not row["outer_timed_out"],label+" actual gate failed")
try:
 need(sys.version_info[:3]==(3,14,4),"approved Python version differs")
 for name,digest in {"exec_release5.py":"aa5c629fca93f6f04752743bfdfc229b743ff36904609d3721ad95f3e2b153ba","installed_release.py":EXPECTED_INSTALLED_OBSERVER_SHA256}.items():
  need(sha256((base/"inputs"/name).read_bytes()).hexdigest()==digest,"external observer changed")
 def git(*args):
  p=subprocess.run(["/usr/bin/git","-C",str(source),*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
  need(p.returncode==0 and not p.stderr,"Git failed");return p.stdout
 need(git("rev-parse","HEAD").strip().decode()==head and git("rev-parse","HEAD^{tree}").strip().decode()==tree and git("status","--porcelain","--untracked-files=all")==b"","common source identity changed")
 sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
 from tools.build_hia_native_distribution import fingerprint,WHEEL_NAME
 from tools.qualify_hia_native_default_distribution import producer_inputs
 from tools.hia_cold_compiler import read_cold_build_inputs
 from tools.build_hia_json_preflight import current_sources
 cold=case/"work-0/cold.json";cold_inputs=read_cold_build_inputs(cold)
 need(cold_inputs.sources==current_sources() and cold_inputs.source_head==head,"cold current source/head mismatch")
 compiler=cold_inputs.compiler;index=cold_inputs.location_path
 need(compiler==case/"work-0/cold.native-cold/cold/qualification/base/B3.flat","actual B3 location differs")
 wheel=case/"wheels"/WHEEL_NAME;producer_path=case/"work-0/release/wheel/build.json"
 installation=case/"artifact-gate/result.json"
 observed=bound(installation)
 need(observed["bytes"]==EXPECTED_ARTIFACT_GATE_BYTES and observed["sha256"]==EXPECTED_ARTIFACT_GATE_SHA256,"original omitted artifact gate pin differs")
 installed=json.loads(installation.read_bytes())
 need(installed["passed"] is True and installed["scope"]=="COMPLETE_NATIVE_WHEEL_PIP_INSTALL_AND_ORIGINAL_7_CLI" and installed["original_cli_cases"]==7
      and all(installed[k] is True for k in ("all_installed_native_members_identical","no_hosted_runtime_files","terminal_inputs_unchanged")),"actual omitted install not qualified")
 producer,dispatch,archive,inputs=producer_inputs(source,wheel,producer_path,compiler,cold)
 for p,expected in inputs.items():need(fingerprint(Path(p))==expected,"producer input changed")
 need(installed["archive"]==archive and installed["producer"]==content(bound(producer_path)),"original installed archive differs")
 ordinary=case/"ordinary-depot"/producer["package"]["sha256"]
 actual=case/"artifact-gate/installed/bin"
 roles={}
 for name in ("hia-release","hia-workspace-compile","hia-elf-link-direct-shared","hia-core-json"):
  a=bound(actual/name);b=bound(ordinary/name);m=archive["members"][name]
  need(content(a)==content(b)==content(m)==installed["installed"]["bin/"+name],"actual shipped role differs "+name)
  need(bool(fingerprint(actual/name)["mode"]&0o111),"installed role not executable")
  roles[name]={"installed":a,"ordinary":b,"wheel_member":m}
 pre={"schema":"hepta.D6.canonical-E.actual-installed-precheck.v1","status":"PASS_ORIGINAL_E_OMITTED_INSTALL_READBACK",
      "source":{"path":str(source),"head":head,"tree":tree},
      "cold":bound(cold),"index":bound(index),"compiler":bound(compiler),"wheel":bound(wheel),
      "producer":bound(producer_path),"installation":observed,"roles":roles,"original_install_passed":True,
      "parent_campaign_status_granted":False,"whole_native_delivery_qualified":False,
      "generations":[bound(p) for p,raw in cold_inputs.generations]}
 need(len(pre["generations"])==3 and all(content(x)==content(pre["compiler"]) for x in pre["generations"]),"B1/B2/B3 differ")
 save(out/"PRECHECK.json",pre);print(json.dumps({"phase":"precheck","status":pre["status"],"output":str(out),"inputs":{k:pre[k] for k in ("cold","index","compiler","wheel","producer","installation")},"roles":roles}),flush=True)
 five_args=[python,"-I","-B",str(base/"inputs/exec_release5.py"),"--source",str(source),"--cold",str(cold),"--wheel",str(wheel),"--output",str(out/"native-five-connection"),
     "--expected-head",head,"--expected-tree",tree,"--expected-cold-sha256",pre["cold"]["sha256"],
     "--expected-index-sha256",pre["index"]["sha256"],"--expected-compiler-sha256",pre["compiler"]["sha256"],
     "--expected-wheel-sha256",pre["wheel"]["sha256"],"--canonical-campaign","canonical-E"]
 run("native-five",five_args,3600)
 five_result=out/"native-five-connection/RESULT.json"
 five=json.loads(five_result.read_bytes());need(five["status"]=="PASS_CANONICAL_CURRENT_COLD_EXEC_RELEASE_NATIVE5","original Native5 failed")
 binding={"schema":"hepta.hia.installed-exec-release-binding.v1","campaign":"canonical-E","source":pre["source"],
    **{k:pre[k] for k in ("cold","index","compiler","wheel","producer","installation")},
    "ordinary_release":roles["hia-release"]["ordinary"],"installed_release":roles["hia-release"]["installed"],
    "five_connection":bound(five_result)}
 binding_pin=save(out/"binding.json",binding)
 run("actual-installed-release",[python,"-I","-B",str(base/"inputs/installed_release.py"),"--binding",str(out/"binding.json"),
     "--binding-sha256",binding_pin["sha256"],"--output",str(out/"actual-installed-release")],3600)
 actual_result=json.loads((out/"actual-installed-release/RESULT.json").read_bytes())
 need(actual_result["status"]=="PASS_ACTUAL_INSTALLED_RELEASE_ORIGINAL_CONTROLS","actual installed entry control failed")
 report.update(status="PASS_E_OMITTED_NATIVE5_AND_ACTUAL_INSTALLED_RELEASE_COMPONENT",
     native_five=bound(five_result),actual_installed=bound(out/"actual-installed-release/RESULT.json"),
     observed={"original_native_five":five["observed"],"actual_installed_entry":actual_result["observed"]})
except BaseException as e:
 report.update(status="HOLD",error=type(e).__name__+": "+str(e),traceback=traceback.format_exc())
finally:
 try:
  if cold_inputs is not None:cold_inputs.unchanged()
  for p,expected in captures.items():need(fingerprint(Path(p))==expected,"final physical input changed "+p)
 except BaseException:report["status"]="HOLD";report["terminal_custody_error"]=traceback.format_exc()
 report["wall_ns"]=time.monotonic_ns()-started
 final=save(out/"RESULT.json",report)
 print(json.dumps({"status":report["status"],"result":str(out/"RESULT.json"),**final,"observed":report.get("observed"),"error":report.get("error")}),flush=True)
raise SystemExit(0 if report["status"]=="PASS_E_OMITTED_NATIVE5_AND_ACTUAL_INSTALLED_RELEASE_COMPONENT" else 1)
