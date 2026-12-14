from pathlib import Path
import hashlib,json,os,subprocess,sys,time,traceback
base=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4")
root=base/"Hepta";run=base/"frozen-81635e24-v1";out=run/"ledger-current-cold-v1"
head="81635e24f56c18120f7430bece161452324a6718";tree="d882544cdfd624fa88a1f675dacbc87bc5276cea"
cold_path=run/"native-cold-storage/cold/final-cold.json";compiler=cold_path.parent/"qualification/base/B3.flat"
ledger=root/"examples/hia_bootstrap/installed_release_ledger.hepta"
subject=Path("/home/qq/hia-audit-38b4-20261213/core06-worker-release-subject-38b4/actual-preparation-v2/worker-release-subject.json")
os.umask(0o022);os.sched_setaffinity(0,{28,29,30});os.nice(10)
env={"PATH":"/usr/bin:/bin","LC_ALL":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1","GIT_NO_LAZY_FETCH":"1","GIT_OPTIONAL_LOCKS":"0"}
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def enc(value):return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
def git(*args):return subprocess.check_output(["git","--no-replace-objects",*args],cwd=root,env=env)
def source_map():return {name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in git("ls-files","-z").decode().split("\0")[:-1]}
def check():
 assert git("rev-parse","HEAD").decode().strip()==head and git("rev-parse","HEAD^{tree}").decode().strip()==tree
 assert not git("status","--porcelain") and source_map()==before
 assert cold_path.read_bytes()==cold_raw and compiler.read_bytes()==compiler_raw and subject.read_bytes()==subject_raw and ledger.read_bytes()==source_raw
def save():
 pending=out/"RESULT.pending.json";pending.write_bytes(enc(report));pending.replace(out/"RESULT.json")
before=source_map();assert len(before)==11025 and pin(enc(before))=={"bytes":1395108,"sha256":"54fa9484db4870d8c8372758bc0b6629e7794f8a50ffffaf48a849ae5363d0e6"}
cold_raw=cold_path.read_bytes();compiler_raw=compiler.read_bytes();source_raw=ledger.read_bytes();subject_raw=subject.read_bytes()
assert pin(cold_raw)=={"bytes":260558,"sha256":"54106a932eb6fdbcd08e379fcc3fb355c121f478ab8708831235e8dbfec72198"}
assert pin(compiler_raw)=={"bytes":646696,"sha256":"cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
assert pin(source_raw)=={"bytes":70936,"sha256":"699fc626434ab5420a938e6565a05e8c71f2add1697e2c970908b331b48eb46d"}
assert pin(subject_raw)=={"bytes":138267,"sha256":"b317fd820bfe2deacc8f73797c737cf6d9630c16704157ad4bce294210d99be6"}
cold=json.loads(cold_raw);contract_raw=(root/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes();contract=json.loads(contract_raw)
native=dict(contract["source_identity"]["files"]);native["docs/HIA_SELFHOST_CORE_SUPPORT.json"]=pin(contract_raw)["sha256"]
assert len(native)==1889 and cold["source_manifest"]==native and all(before[name]==digest for name,digest in native.items())
assert cold["status"]=="NATIVE_COLD_SELFHOST_REPLAY_PASS" and cold["returncode"]==0 and len(cold["checks"])==14 and all(v is True for v in cold["checks"].values())
assert cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3
assert len(cold["phases"])==60 and len(cold["qualification_families"])==19 and cold["generation_sha256"]==[pin(compiler_raw)["sha256"]]*3
assert native["examples/hia_bootstrap/installed_release_ledger.hepta"]==pin(source_raw)["sha256"]
prior=json.loads((run/"public-native-chain-owner/RESULT.json").read_bytes())
assert prior["passed"] is True and prior["all_source_unchanged"] is True and prior["head"]==head and prior["tree"]==tree and prior["source_after"]==pin(enc(before))
check();out.mkdir(mode=0o700,exist_ok=False);(out/"tmp").mkdir(mode=0o700);env["TMPDIR"]=str(out/"tmp")
driver=sys.orig_argv[sys.orig_argv.index("-c")+1].encode();(out/"DRIVER.py").write_bytes(driver)
(out/"SOURCE_BEFORE.json").write_bytes(enc(before))
report={"schema":"hepta.audit.same-cold-installed-release-ledger.v1","passed":False,"source_head":head,"source_tree":tree,"source_files":len(before),"source_before":pin(enc(before)),"driver":pin(driver),"native_source_count":1889,"cold_source_count":1888,"cold":{"path":str(cold_path),**pin(cold_raw)},"compiler":{"path":str(compiler),**pin(compiler_raw)},"ledger_source":{"path":str(ledger),**pin(source_raw)},"finite_helper_subject":{"path":str(subject),**pin(subject_raw)},"helper_subject_scope":"exact retained c703 subject; fresh synthetic local operator authority and journal","stages":[],"whole_native_delivery_qualified":False,"worker_business_executed":False,"installed_worker_selection_qualified":False,"retirement_or_deletion_executed":False,"production_activated":False,"new_cold_executed":False}
started=time.monotonic_ns()
def stage(label,argv,path):
 check();tick=time.monotonic_ns();row={"label":label,"argv":argv};report["stages"].append(row);save()
 with (out/(label+".stdout")).open("xb") as so,(out/(label+".stderr")).open("xb") as se:
  child=subprocess.Popen(argv,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=so,stderr=se);row["pid"]=child.pid;save();child.wait()
 row.update(returncode=child.returncode,leader_terminal=True,elapsed_ns=time.monotonic_ns()-tick,stdout=pin((out/(label+".stdout")).read_bytes()),stderr=pin((out/(label+".stderr")).read_bytes()))
 raw=path.read_bytes();value=json.loads(raw);row["report"]={"path":str(path),**pin(raw)};save();assert child.returncode==0;check();return value
try:
 image_dir=out/"native-build"
 built=stage("build",[sys.executable,"-B","-m","tools.build_hia_installed_release_ledger_candidate","--compiler",str(compiler),"--compiler-sha256",pin(compiler_raw)["sha256"],"--source",str(ledger),"--source-sha256",pin(source_raw)["sha256"],"--output",str(image_dir)],image_dir/"build.json")
 assert built["status"]=="NATIVE_CANDIDATE_BUILT"
 image=image_dir/built["manifest"]["image_path"];image_raw=image.read_bytes()
 assert pin(image_raw)=={"bytes":107165,"sha256":"7c686dc9677a38bad9b6be18799d3e7349fa6614351e5b88d8cee474813117d1"}
 assert built["manifest"]["compiler_sha256"]==pin(compiler_raw)["sha256"] and built["manifest"]["source_sha256"]==pin(source_raw)["sha256"]
 report["stages"][-1]["passed"]=True;save()
 q=stage("ledger-controls",[sys.executable,"-B","-m","tools.qualify_hia_installed_release_ledger","--image",str(image),"--image-sha256",pin(image_raw)["sha256"],"--source",str(ledger),"--source-sha256",pin(source_raw)["sha256"],"--output",str(out/"ledger-controls")],out/"ledger-controls/RESULT.json")
 assert q["status"]=="PASS" and q["tests_run"]==16 and q["failures"]==q["errors"]==q["skipped"]==0 and q["actual_native_policy"] is True and q["python_policy_fallback"] is False and q["complete_input_bytes_unchanged"] is True
 report["stages"][-1]["passed"]=True;save()
 h=stage("helper-controls",[sys.executable,"-I","-S","-B",str(root/"tools/qualify_hia_installed_release_ledger_helper.py"),"--subject",str(subject),"--image",str(image),"--output",str(out/"helper-controls")],out/"helper-controls/RESULT.json")
 assert h["passed"] is True and h["tests"]==9 and h["failures"]==h["errors"]==h["skips"]==0 and h["source_unchanged"] is True
 assert h["synthetic_local_operator_authority_and_journal"] is True and h["worker_business_executed"] is False and h["full_worker_lifecycle_qualified"] is False
 report["stages"][-1]["passed"]=True;save()
 check();assert image.read_bytes()==image_raw
 report.update(passed=True,image={"path":str(image),**pin(image_raw)},native_candidate_compiled_from_current_cold=True,ledger_controls=16,helper_controls=9,helper_process_observations=len(h["observations"]),operator_bundle_published=False)
except BaseException:
 report["error"]=traceback.format_exc();raise
finally:
 after=source_map();(out/"SOURCE_AFTER.json").write_bytes(enc(after));report.update(source_after=pin(enc(after)),all_source_unchanged=after==before,git_clean=not git("status","--porcelain"),elapsed_ns=time.monotonic_ns()-started)
 report["passed"]=report["passed"] and report["all_source_unchanged"] and report["git_clean"];save();print(json.dumps({k:v for k,v in report.items() if k!="stages"},sort_keys=True),flush=True)
