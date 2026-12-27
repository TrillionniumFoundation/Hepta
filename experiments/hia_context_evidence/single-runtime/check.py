"""Authenticate local receipt contents against fixed digests and cross-check the counts."""
import json, sys, runpy
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parent
HEAD="9628db1b819d5b7c1d2ea5fdb2836c347795802a"
REVS=("dab7c2f4d615133fbb17995a52e2c8f86f85060f",
      "8e7c3fc43bfe36c10a6e00a2216d83a548a6f4f4",
      "4334fd2a23041b5e565cfdca1a8bd82b140b857b")
PINS={"a":"25444cec48e87e207fde7f83c21e4c88a1b58c54431538102605d7519a403ae4",
      "b":"3a3d0adf0f1d7196504b8cc7e53e19fdaa639eed36ebfcf50f7253a4538d3141"}
DRIVERS=["","original","limited","limited","limited","attempt","resume","resume",
         "cancel-old","cancel","cancel","abrupt","wide"]
def sha(b):
    return sha256(b).hexdigest()

def main():
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -B")
    get=runpy.run_path(str(ROOT/"freeze.py"))["read_driver"]
    counter=sha((ROOT/"count.py").read_bytes())
    totals=Counter()
    for host,pin in PINS.items():
        raw=(ROOT/("host-"+host+".json")).read_bytes()
        assert sha(raw)==pin
        rows=json.loads(raw)
        assert [r["trial"] for r in rows]==[i for i in range(1,13) if not (host=="a" and i==5)]
        ref=json.loads((ROOT.parent/"unified"/("host-"+host+".json")).read_bytes())
        seen={}
        for row in rows:
            n=row["trial"]
            s=row["summary"]
            assert sha((json.dumps(s,sort_keys=True,indent=2)+"\n").encode())==row["summary_sha256"]
            ix=0 if n==1 else (1 if n<9 else 2)
            script=get(DRIVERS[n])
            compile(script,"<driver>","exec")
            assert s["runtime"]==REVS[ix] and REVS[ix].encode() in script and s["head"]==HEAD
            assert s["binary_sha256"]==seen.setdefault(ix,s["binary_sha256"])
            assert s["original_report_sha256"]==ref["transport"]["direct"]["report_sha256"]
            assert s["installation_sha256"]==ref["profiles"]["direct"]["installation"]["manifest_sha256"]
            assert s["cleanup_ok"] and not s["executed_target"]
            assert (s["status"],bool(s["errors"]))==(("HOLD",True) if n in (1,5,8) else ("PASS",False))
            assert row["remote_exits"]=={"0":row["launches"]["launched"]}
            first,second=s["phases"]
            assert first["manifest_bytes"]==17690
            totals[s["status"]]+=1
            if n==1:
                assert row["drop_count"]==row["maxstartups_drops"]==3
                assert row["unknown_codes"]=={"HIA_OPERATION_UNKNOWN":1} and row["unknown_absent"]==1
                assert row["missing"]=={"launch_unknown":1 if host=="a" else 3}
                assert row["sent"]==41 and row["statuses"]["completed"]==25
                assert first["total_terminal_jobs"]==second["previous_jobs"]==15
                assert [x["width"] for x in first["bursts"]+second["bursts"]]==[1,4,8,4,8]
                continue
            assert not row["drop_count"] and not row["missing"] and not row["unknown_codes"]
            if n<=4:
                bursts=first["bursts"]+second["bursts"]
                assert [v["width"] for v in bursts]==[1,4,8,4,8,16]
                assert all(v["all_slices_equal"] and sorted(v["order"])==list(range(v["width"])) for v in bursts)
                assert first["total_terminal_jobs"]==second["previous_jobs"]==15 and first["exit"]==second["exit"]==0
                assert second["total_terminal_jobs"]==row["launches"]["launched"]==43
                assert row["sent"]==row["statuses"]["completed"]==41
                totals["ordered_restart_pages"]+=41
                continue
            if n==5:
                assert s["errors"]==["AssertionError"] and row["sent"]==16
                continue
            review=row["independent"]
            assert review["trial"]==n and review["source"]==counter
            v=review["result"]
            assert v["journal_sha256"]==row["journal_sha256"] and v["summary_sha256"]==row["summary_sha256"]
            if n==8:
                assert v["outcome"]=="INSUFFICIENT" and review["code"]==2 and v["reason"]=="trial_incomplete"
                assert v["withdrawn_matching_owner_inputs"]==v["events"]["cancel"]==4
                totals["old_withdrawn_found"]+=4
                continue
            cancelled=n in (9,10)
            total=12 if cancelled else (32 if n==12 else 16)
            assert v["outcome"]==("OWNER_EVIDENCE_CONSISTENT" if cancelled else "CONSISTENT") and review["code"]==0
            assert row["sent"]==v["width"]==total+(4 if cancelled else 0)
            assert v["accepted_handles"]==v["verified_owner_chains"]==v["completed_prefixes"]==total
            assert first["exit"]==(-9 if n>=11 else 0) and second["exit"]==0
            assert v["process_crash_tested"]==(n>=11) and v["jobs_added_in_observed_resume_interval"]==0
            assert v["final_jobs"]==v["owner_directories"]==row["launches"]["launched"]==total+2
            if cancelled:
                assert v["events"]["cancel"]==v["withdrawals_without_recorded_reply"]==4
                assert v["explicit_cancellations"]==v["withdrawn_matching_controller_keys"]==v["withdrawn_matching_owner_inputs"]==0
                assert v["verified_setup_chains"]==2 and v["verified_total_chains"]==14
                assert v["all_withdrawals_explicitly_rejected"] is False
                totals["new_withdrawn_absent"]+=4
            totals["abrupt_pages" if n>=11 else ("other_cancel_batch_pages" if cancelled else "accepted_restart_pages")]+=total
        assert len(set(seen.values()))==3
    print(json.dumps(totals,sort_keys=True))
if __name__=="__main__":
    main()
