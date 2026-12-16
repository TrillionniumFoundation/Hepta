"""Own two positive native projector calls with the unchanged 180+3 owner."""
from pathlib import Path
import hashlib,json,os,platform,sys,time
from observation_io import capture,error_record,pin,require_pin,save_json,snapshot_paths
HERE=Path(__file__).resolve().parent
INPUT_PIN={'bytes': 256565, 'sha256': '4e77c992600289e0e1def6500483923a3c27d562bc248c09a3dfe77fe2bf43c2', 'git_blob': 'c255ea821c330c9cb0d62ef89fedcdcc6c264209'}
SHELL_PINS={'phase.py': {'bytes': 25515, 'sha256': 'b3163b3e39fe26a89a335d3a1496bc077f9280b6dbccb4fb9f0fdbbcb31932fb', 'git_blob': 'ade81bc00dab38abe6f658a95c6cafa337050882'}, 'component_phase.py': {'bytes': 11443, 'sha256': 'c440ff176be8f3eeb0cfe09612ebad83d29c206aae6bf6948686b84e11de9d58', 'git_blob': 'ef0c6fc8bb8c14bd9a314dabedd89675d65b5d20'}, 'phase_entry.py': {'bytes': 165, 'sha256': '54b456cdb6d11c20f2e7fdf800faec8c3eb93d2bd98f61055dbf3f6ecd44c99a', 'git_blob': '9fa4feaab1eed08582560cdb126024f702bafed7'}, 'process_owner.py': {'bytes': 17601, 'sha256': '36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2', 'git_blob': '6f600ab75894859b9840c0311cc8891a67b6c53a'}, 'observation_io.py': {'bytes': 5992, 'sha256': '78b06df1de800045a59ddf54a233d50c9b357f089d9088f0e78251d546d260a8', 'git_blob': 'e05f32426fd720e2141bb1f918d1bfe2aa29ed3e'}, 'HOST_INTERPRETER.json': {'bytes': 615, 'sha256': '41974bb63fa97fffe1ea716cd13741c43c7cde22ed6b1f105fc4aa32d640f43a', 'git_blob': '87b08d0f9a0518c2566a4d48ba2470a74685be62'}}
def main():
    os.umask(0o077);out=HERE/"attempt001";out.mkdir(mode=0o700)
    started=time.monotonic_ns();result={"schema":"hepta.native-budgeted-projector.two-input-observation.v1","status":"STARTED","projector_execution_requested":True,"emitted_module_requests_executed":False,"normal_component_production":False,"whole_cold_qualified":False,"performance_claimed":False,"executed_python_code_attested":False}
    before=None;paths=[HERE/"INPUTS.json",HERE/"observe.py",HERE/"phase.py",HERE/"phase_entry.py",HERE/"process_owner.py",HERE/"observation_io.py",HERE/"component_phase.py",HERE/"HOST_INTERPRETER.json"];error=None
    try:
        raw,_=capture(HERE/"INPUTS.json");require_pin(raw,INPUT_PIN);config=json.loads(raw)
        if platform.system()!="Linux" or platform.machine()!="x86_64":raise ValueError("normal image target differs")
        for name in SHELL_PINS:
            data,_=capture(HERE/name);require_pin(data,SHELL_PINS[name])
        paths.extend(Path(x["path"]) for x in config["inputs"].values())
        before=snapshot_paths(paths);result["inputs_before"]=before;save_json(out/"INPUTS_BEFORE.json",before)
        if before["errors"]:raise ValueError("normal inputs could not be captured completely")
        import process_owner
        if process_owner.QUALIFICATION_SECONDS!=180 or process_owner.CLEANUP_SECONDS!=3:raise ValueError("original owner limits differ")
        receipt=process_owner.run_owned([sys.executable,"-I","-S","-B",str(HERE/"phase_entry.py"),str(out/"phase"),hashlib.sha256(raw).hexdigest()],
            cwd=HERE,env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","PYTHONDONTWRITEBYTECODE":"1"},
            stdout_path=out/"phase.stdout",stderr_path=out/"phase.stderr",receipt_path=out/"owner.json",
            qualification_seconds=180,cleanup_seconds=3)
        result["owner"]=receipt
        phase_raw,_=capture(out/"phase/RESULT.json");phase=json.loads(phase_raw);result["phase_result"]=pin(phase_raw);result["observed_completed_projector_calls"]=phase["completed_native_component_calls"]
        if receipt.get("status")!="OWNED_PROCESS_COMPLETED" or receipt.get("returncode")!=0 or receipt.get("timed_out") or not receipt.get("cleanup",{}).get("complete") or not receipt.get("cleanup",{}).get("observed_echild"):
            raise RuntimeError("normal owned compiler component did not complete")
        if phase["status"]!="NATIVE_BUDGETED_PROJECTOR_TWO_INPUTS_PASS" or len(phase["cases"])!=2 or phase["completed_native_component_calls"]!=2 or not phase["complete_input_bytes_and_physical_identity_unchanged"]:
            raise RuntimeError("normal component result did not pass")
        result["status"]="NATIVE_BUDGETED_PROJECTOR_TWO_INPUTS_PASS"
    except BaseException as exc:
        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"
    finally:
        after=snapshot_paths(paths);result["inputs_after"]=after;save_json(out/"INPUTS_AFTER.json",after)
        result["complete_input_bytes_and_physical_identity_unchanged"]=before is not None and before==after
        if not result["complete_input_bytes_and_physical_identity_unchanged"]:result["status"]="FAIL"
        result["wall_ns"]=time.monotonic_ns()-started;save_json(out/"RESULT.json",result)
    print(json.dumps({"status":result["status"],"wall_ns":result["wall_ns"],"error":result.get("error")}))
    if error is not None:raise error
    if result["status"]!="NATIVE_BUDGETED_PROJECTOR_TWO_INPUTS_PASS":raise RuntimeError("normal compiler observation failed")
if __name__=="__main__":main()
