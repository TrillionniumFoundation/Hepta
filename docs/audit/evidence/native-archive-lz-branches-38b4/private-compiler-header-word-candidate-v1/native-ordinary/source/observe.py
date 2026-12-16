"""Own one normal compiler-component build with the unchanged 180+3 owner."""
from pathlib import Path
import hashlib,json,os,platform,sys,time
from observation_io import capture,error_record,pin,require_pin,save_json,snapshot_paths
HERE=Path(__file__).resolve().parent
INPUT_PIN={'bytes': 9997, 'git_blob': '5e20604b544e735abb6dd9c29dce95e754d7a81f', 'sha256': 'f765c4316618ed9f6ef5174741e32083471018d4d6cd9cd1328a05b2f4e69094'}
def main():
    os.umask(0o077);out=HERE/"attempt001";out.mkdir(mode=0o700)
    started=time.monotonic_ns();result={"schema":"hepta.private-header-word.ordinary-compiler-observation.v1","status":"STARTED","installed_entry_execution":False,"whole_cold_qualified":False,"performance_claimed":False,"executed_python_code_attested":False}
    before=None;paths=[HERE/"INPUTS.json",HERE/"observe.py",HERE/"phase.py",HERE/"phase_entry.py",HERE/"ordinary_frame.py",HERE/"process_owner.py",HERE/"observation_io.py"];error=None
    try:
        raw,_=capture(HERE/"INPUTS.json");require_pin(raw,INPUT_PIN);config=json.loads(raw)
        if platform.system()!="Linux" or platform.machine()!="x86_64":raise ValueError("normal image target differs")
        for name in ("phase.py","phase_entry.py","ordinary_frame.py","process_owner.py","observation_io.py"):
            data,_=capture(HERE/name);require_pin(data,config["sources"][name])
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
        phase_raw,_=capture(out/"phase/RESULT.json");phase=json.loads(phase_raw);result["phase_result"]=pin(phase_raw)
        if receipt.get("status")!="OWNED_PROCESS_COMPLETED" or receipt.get("returncode")!=0 or receipt.get("timed_out") or not receipt.get("cleanup",{}).get("complete") or not receipt.get("cleanup",{}).get("observed_echild"):
            raise RuntimeError("normal owned compiler component did not complete")
        if phase["status"]!="ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS" or len(phase["calls"])!=4 or not phase["complete_input_bytes_and_physical_identity_unchanged"]:
            raise RuntimeError("normal component result did not pass")
        result["status"]="ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS"
    except BaseException as exc:
        error=exc;result["error"]=error_record(exc);result["status"]="FAIL"
    finally:
        after=snapshot_paths(paths);result["inputs_after"]=after;save_json(out/"INPUTS_AFTER.json",after)
        result["complete_input_bytes_and_physical_identity_unchanged"]=before is not None and before==after
        if not result["complete_input_bytes_and_physical_identity_unchanged"]:result["status"]="FAIL"
        result["wall_ns"]=time.monotonic_ns()-started;save_json(out/"RESULT.json",result)
    print(json.dumps({"status":result["status"],"wall_ns":result["wall_ns"],"error":result.get("error")}))
    if error is not None:raise error
    if result["status"]!="ORDINARY_COMPILER_SELF_SOURCE_PAIR_PASS":raise RuntimeError("normal compiler observation failed")
if __name__=="__main__":main()
