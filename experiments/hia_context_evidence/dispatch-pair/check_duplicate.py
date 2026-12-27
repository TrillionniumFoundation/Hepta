"""Match the public duplicates to this exact pair and the private readback summaries."""
from hashlib import sha256
from pathlib import Path
import json,sys

assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
root=Path(__file__).resolve().parent
single=root.parent/"single-runtime"
def digest(raw):
    return sha256(raw).hexdigest()
for h,pin in zip("ab",("9825ac6acb3bbd12b311e90119664ab40bef413e27f14b4c6b19cc68004960a7",
                       "ac080702007d3037557cd345678d2c49a7911d724f7f7cd7da326aeb455c78a5")):
    data=(single/("dedup-"+h+".json")).read_bytes()
    assert digest(data)==pin
    row=json.loads(data)
    result=row["independent"]
    s=row["summary"]
    q=json.loads((root/("host-"+h+".json")).read_bytes())
    assert s["binary_sha256"]==q["runtime_binary_sha256"] and s["runtime"]==q["runtime"]
    assert s["head"]==q["hepta"] and s["installation_sha256"]==q["profiles"]["direct"]["installation"]["manifest_sha256"]
    assert digest((json.dumps(s,sort_keys=True,indent=2)+"\n").encode())==row["summary_sha256"]==result["summary_sha256"]
    assert row["journal_sha256"]==result["journal_sha256"] and result["outcome"]=="CONSISTENT"
    assert result["expected_driver_sha256"]==digest((single/"duplicate.py").read_bytes())
    assert result["readback_sha256"]==digest((single/"count.py").read_bytes())
    assert row["trial"]==13 and s["cleanup_ok"] and s["status"]=="PASS" and not s["executed_target"]
    assert result["controller_records"]==result["owner_directories"]==result["verified_total_chains"]==3
    assert result["distinct_accepted_handles"]==result["matching_owner_inputs"]==result["verified_work_chains"]==1
    assert result["width"]==result["initial_accepted"]==16 and result["initial_process_exit"]==-9
    assert result["second_process_exit"]==result["jobs_added_in_observed_resume_interval"]==0
    assert result["total_identical_calls"]==20 and result["completed_events"]==2 and result["accepted_events"]==18
    assert result["distinct_terminal_responses"]==result["distinct_argument_sets"]==1
    print(h, "20 calls, 1 matching job, 2 identical terminal responses")
