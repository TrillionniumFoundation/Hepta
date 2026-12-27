"""Validate the summaries against the paired installation, workload and full reconcilers."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

here=Path(__file__).resolve().parent
assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
def sha(raw):
    return sha256(raw).hexdigest()
def data(file):
    return json.loads(file.read_bytes())

pair=here.parent/"paired-196"
subprocess.run([sys.executable,"-I","-B",str(pair/"check.py")],check=True)
lib=sha((here/"count.py").read_bytes())
trials=(2,6,9,11,12,13)
drivers={t:sha(subprocess.check_output([sys.executable,"-I","-B",str(here/"freeze.py"),str(t)])) for t in trials}
for host in ("a","b"):
    outer=data(pair/("host-"+host+".json"))
    assert sha((here/("host-"+host+".json")).read_bytes()) == {"a":"2065939d262ff9cbf71cd14c3b16a1dada67d848f0f1c45f340ae2adf48e2aba","b":"21ff16c60100b403483b570c45d2ccc418eaa7fd0a4b4260c90b572a1d0cc8c5"}[host]
    records=data(here/("host-"+host+".json"))
    rows={v["trial"]:v for v in records["inspect"]}
    assert tuple(rows)==trials and len(records["inspect"])==len(trials)
    for index,n in zip(trials,(43,18,14,18,34,3),strict=True):
        v=rows[index]
        r=v["summary"]
        assert r["head"]==outer["hepta"] and r["runtime"]==outer["runtime"]
        assert r["binary_sha256"]==outer["runtime_binary_sha256"]
        assert r["original_report_sha256"]==outer["transport"]["direct"]["report_sha256"]
        assert r["installation_sha256"]==outer["profiles"]["direct"]["installation"]["manifest_sha256"]
        assert r["status"]=="PASS" and r["cleanup_ok"] and not r["errors"] and not r["executed_target"]
        assert v["remote_exits"]=={"0":n} and v["launches"]=={"launched":n}
        assert not any(v[k] for k in ("missing","unknown_absent","unknown_codes","drop_count","maxstartups_drops"))
        a,b=r["phases"]
        assert a["manifest_bytes"]==17690 and (a["exit"],b["exit"])==(-9 if index in (11,12,13) else 0,0)
        if index==2:
            assert v["sent"]==v["statuses"]["completed"]==41
            assert [[g["width"] for g in x["bursts"]] for x in (a,b)]==[[1,4,8],[4,8,16]]
            assert all(g["all_slices_equal"] for x in (a,b) for g in x["bursts"])
    assert [t["trial"] for t in records["trials"]]==[6,9,11,12]
    for record in records["trials"]:
        index,t=record["trial"],record["result"]
        assert record["code"]==0 and record["source"]==lib
        assert t["outcome"]==("OWNER_EVIDENCE_CONSISTENT" if index==9 else "CONSISTENT")
        assert t["summary_sha256"]==rows[index]["summary_sha256"] and t["journal_sha256"]==rows[index]["journal_sha256"]
        assert t["completed_prefixes"]=={6:16,9:12,11:16,12:32}[index]
        assert t["second_process_exit"]==t["jobs_added_in_observed_resume_interval"]==0
        assert t["withdrawn_matching_owner_inputs"]==t["withdrawn_matching_controller_keys"]==0
        assert t["withdrawals_without_recorded_reply"]==(4 if index==9 else 0)
        assert t["initial_process_exit"]==(-9 if index>10 else 0)
    dup=records["dup"]
    assert dup["outcome"]=="CONSISTENT" and dup["readback_sha256"]==lib
    assert dup["expected_driver_sha256"]==drivers[13]
    assert dup["summary_sha256"]==rows[13]["summary_sha256"] and dup["journal_sha256"]==rows[13]["journal_sha256"]
    assert dup["verified_work_chains"]==dup["matching_owner_inputs"]==dup["distinct_argument_sets"]==1
    assert dup["distinct_accepted_handles"]==dup["distinct_terminal_responses"]==1
    assert dup["jobs_added_in_observed_resume_interval"]==0 and dup["width"]==16
    observed=rows[13]["summary"]["phases"][1]["bursts"][0]
    assert dup["resume_calls"]+1==observed["additional_observations"]
    assert dup["post_terminal_probes"]==1 and observed["after_completed"]=="completed"
    assert dup["total_identical_calls"]==dup["width"]+1+observed["additional_observations"]
    assert dup["total_identical_calls"]=={"a":21,"b":20}[host]
    assert dup["completed_events"]+dup["accepted_events"]==dup["total_identical_calls"]
    print(host, "PASS", "width-32 supervisor peak",t["peak_supervisor_intervals"],"identical calls",dup["total_identical_calls"])
