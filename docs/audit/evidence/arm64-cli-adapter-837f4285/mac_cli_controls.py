"""Source-matched proof-only CLI host controls; no supplied ARM bytes are executed."""
from pathlib import Path
import argparse,hashlib,json,os,platform,subprocess,sys,time,unittest
ap=argparse.ArgumentParser()
ap.add_argument("--repo",required=True);ap.add_argument("--output",required=True)
args=ap.parse_args()
repo=Path(args.repo).resolve();out=Path(args.output).resolve()
out.mkdir(mode=0o700,parents=False,exist_ok=False)
expected_commit="837f428583b8c2c781385220b2e18531b9cfc2ed"
expected_tree="a776963e320ae41b522c78125d241a101bed17a2"
def git(*argv):return subprocess.check_output(["git",*argv],cwd=repo,text=True).strip()
assert git("rev-parse","HEAD")==expected_commit
assert git("rev-parse","HEAD^{tree}")==expected_tree
assert not git("status","--porcelain")
files=subprocess.check_output(["git","ls-files","-z"],cwd=repo).split(b"\0")
def snapshot():
 return {x.decode():hashlib.sha256((repo/x.decode()).read_bytes()).hexdigest() for x in files if x}
def save(name,q):
 p=out/name;p.write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");return hashlib.sha256(p.read_bytes()).hexdigest()
before=snapshot();save("source-before.json",before)
summary={"schema":"hepta.hia.arm64-object-cli-host-controls.v1","source_commit":expected_commit,"source_tree":expected_tree,"tracked_files":len(before),"status":"RUNNING","native_execution_observed":False,"host":{"system":platform.system(),"machine":platform.machine(),"python":sys.version,"python_executable_sha256":hashlib.sha256(Path(sys.executable).resolve().read_bytes()).hexdigest()},"unit_tests":{},"commands":[]}
save("summary.json",summary)
os.chdir(repo);sys.path.insert(0,str(repo))
unit=out/"unit";unit.mkdir()
os.environ["HEPTA_HIA_ARM64_VALIDATION_EVIDENCE"]=str(unit)
from tests.test_hia_arm64_object_validation import Arm64SuppliedObjectValidationTests, identity_core, raw_object, canonical, ENTRY, EXIT, TARGETS
from hepta.clang_capture import run_bounded
names=[
"test_public_command_retains_actual_inputs_queries_and_owned_terminal",
"test_command_inherits_native_helper_selection_and_refuses_it",
"test_command_pin_failure_preserves_capture_and_original_reason",
"test_capture_failure_retains_prefix_and_does_not_invent_cleanup",
"test_command_final_publication_is_inside_the_original_owner_deadline",
"test_fresh_validator_import_does_not_load_a_producer"]
started=time.monotonic()
with (out/"unittest.log").open("w") as log:
 result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.TestSuite(Arm64SuppliedObjectValidationTests(n) for n in names))
summary["unit_tests"]={"tests":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),"elapsed_seconds":time.monotonic()-started,"names":names,"log_sha256":hashlib.sha256((out/"unittest.log").read_bytes()).hexdigest()}
save("summary.json",summary)
if not result.wasSuccessful() or result.skipped:
 summary["status"]="FAIL";save("summary.json",summary);print(json.dumps(summary));raise SystemExit(1)
source=out/"identity.core.json";source.write_bytes(canonical(identity_core()))
for index,target in enumerate(TARGETS):
 obj=out/("identity-"+str(index)+".o");obj.write_bytes(raw_object(ENTRY+EXIT,target))
 attempt=out/("cli-"+str(index))
 argv=[sys.executable,"-B",str(repo/"tools/check_hia_arm64_scalar_object.py"),"--source",str(source),"--object",str(obj),"--target",target,"--output",str(attempt),"--source-sha256",hashlib.sha256(source.read_bytes()).hexdigest(),"--object-sha256",hashlib.sha256(obj.read_bytes()).hexdigest()]
 begun=time.monotonic()
 result=run_bounded(argv,cwd=repo,timeout=22,stdout_limit=65536,stderr_limit=131072)
 elapsed=time.monotonic()-begun
 stdout=result.raw_stdout if result.raw_stdout is not None else result.stdout.encode()
 stderr=result.raw_stderr if result.raw_stderr is not None else result.stderr.encode()
 (out/("cli-"+str(index)+".stdout")).write_bytes(stdout);(out/("cli-"+str(index)+".stderr")).write_bytes(stderr)
 terminal=json.loads(stdout)
 receipt=(attempt/"attempt.json").read_bytes();record=json.loads(receipt)
 checks={"actual_command_exit_zero":result.returncode==0,"terminal_ok":terminal["ok"] is True,"terminal_receipt_sha256_matches":terminal["receipt_sha256"]==hashlib.sha256(receipt).hexdigest(),"receipt_ok":record["ok"] is True,"receipt_input_source_sha_matches":record["inputs"]["source"]["sha256"]==hashlib.sha256(source.read_bytes()).hexdigest(),"receipt_input_object_sha_matches":record["inputs"]["object"]["sha256"]==hashlib.sha256(obj.read_bytes()).hexdigest(),"owned_worker_exit_zero":record["process"]["returncode"]==0,"owned_leader_reaped":record["process"]["leader_reaped"] is True,"owned_cleanup_confirmed":record["process"]["cleanup_confirmed"] is True,"owner_identity_unchanged":record["owner_before"]==record["owner_after"],"five_obligations":len(record["validation"]["obligations"])==5,"original_sat_and_four_unsat": [q["result"] for q in record["validation"]["obligations"]]==["sat","unsat","unsat","unsat","unsat"],"original_15000ms_owner_budget":record["timeout_ms"]==15000,"owner_on_time":record["elapsed_seconds"]<15,"no_native_execution":record["native_execution_observed"] is False,"no_linker":record["linker_invoked"] is False,"no_compiler":record["compiler_invoked"] is False,"no_activation":record["adopted"] is False}
 summary["commands"].append({"target":target,"argv":argv,"elapsed_seconds":elapsed,"returncode":result.returncode,"checks":checks,"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"object_sha256":hashlib.sha256(obj.read_bytes()).hexdigest(),"receipt_sha256":hashlib.sha256(receipt).hexdigest(),"stdout_sha256":hashlib.sha256(stdout).hexdigest(),"stderr_sha256":hashlib.sha256(stderr).hexdigest(),"platform_process_capture":record["owner_before"].get("platform_process_capture"),"receipt_path":str(attempt/"attempt.json")})
 save("summary.json",summary)
 if not all(checks.values()):raise RuntimeError("actual CLI terminal control failed")
after=snapshot();save("source-after.json",after)
summary["source_bytes_unchanged"]=before==after
summary["git_clean_after"]=not git("status","--porcelain")
summary["status"]="PASS" if before==after and summary["git_clean_after"] else "FAIL"
save("summary.json",summary)
print(json.dumps({"status":summary["status"],"source_commit":expected_commit,"source_tree":expected_tree,"host":summary["host"],"tests":summary["unit_tests"],"actual_commands":[{"target":q["target"],"elapsed_seconds":q["elapsed_seconds"],"checks":q["checks"],"receipt_sha256":q["receipt_sha256"],"platform_process_capture":q["platform_process_capture"]} for q in summary["commands"]],"summary_path":str(out/"summary.json"),"summary_sha256":hashlib.sha256((out/"summary.json").read_bytes()).hexdigest(),"source_bytes_unchanged":summary["source_bytes_unchanged"],"git_clean_after":summary["git_clean_after"]},sort_keys=True))
raise SystemExit(0 if summary["status"]=="PASS" else 1)
