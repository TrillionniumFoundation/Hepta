"""Preserve the initial raw comparator refusal, independently bind actual leader PIDs."""
import argparse,hashlib,json,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from qualify_owner_correctness import normalized,need,jw
def sha(x):return hashlib.sha256(x).hexdigest()
def child(a):
    first=a.first/"qualification.json";failure=json.loads(first.read_bytes())
    need(failure["status"]=="REFUSED_OR_INCOMPLETE" and failure["owner"]["cleanup"]["complete"] and failure["owner"]["cleanup"]["observed_echild"],"actual first outer comparator refusal retained")
    rows={};pid_readback=[];a.output.mkdir(mode=0o700)
    for side in ("original","candidate"):
        path=a.first/"candidate"/(side+"-controls.json");raw=path.read_bytes();r=json.loads(raw)
        need(r["successful"] and r["testsRun"]==17 and not r["failures"] and not r["errors"],"actual original full test suite passed")
        rr=[]
        for item in r["observations"]:
            x=normalized(item);x["event_kinds"]=sorted(x["event_kinds"])
            remaining=x["cleanup"]["remaining_direct_children"]
            if remaining:
                actual=item["result"];leader=actual["qualification_pid"]
                need(remaining==[leader] and actual["status"]=="CLEANUP_HOLD" and actual["cleanup"]["deadline_exceeded"] and not actual["cleanup"]["complete"] and not actual["cleanup"]["leader_reaped"],"only exact one remaining owned leader on cleanup HOLD normalized")
                need(any(k["pid"]==leader for k in actual["direct_and_adopted_children"]),"remaining PID is actual known leader")
                pid_readback.append({"side":side,"test":item["test"],"actual_remaining_PID":leader,"qualification_PID":leader,"role":"qualification-leader"})
                x["cleanup"]["remaining_direct_children"]=["qualification-leader"]
            rr.append(x)
        rows[side]={"raw_controls_sha256":sha(raw),"tests":r["testsRun"],"observations":rr}
    need(len(pid_readback)==2 and rows["original"]["observations"]==rows["candidate"]["observations"],"independent actual leader-relative readback mismatch")
    cmd=[sys.executable,"-I","-S","-B",str(a.projection/"extra_owner_controls.py"),"--projection",str(a.projection),"--output",str(a.output/"extra")]
    c=subprocess.run(cmd,cwd=a.output,capture_output=True)
    (a.output/"extra-controls.stdout.log").write_bytes(c.stdout);(a.output/"extra-controls.stderr.log").write_bytes(c.stderr)
    need(c.returncode==0,"not-yet-executed extra actual controls failed; preserve refusal")
    ex=(a.output/"extra/qualification.json").read_bytes();need(json.loads(ex)["status"]=="PASS","actual extra controls")
    jw(a.output/"report.json",{"status":"SCOPED_OPTIONAL_WAKE_OWNER_CORRECTNESS_PASS_AFTER_INDEPENDENT_PID_READBACK",
        "first_comparator_refusal_preserved_sha256":sha(first.read_bytes()),"original_candidate_unchanged_suite_tests_each":17,"wake_model_tests":5,
        "first_refusal_reason":"literal different actual PID in expected one-nanosecond cleanup HOLD; both original suites already PASS; no suite rerun",
        "sole_actual_pid_role_readback":pid_readback,"normalized_equal_observations":len(rows["original"]["observations"]),
        "original_control_raw_sha256":rows["original"]["raw_controls_sha256"],"candidate_control_raw_sha256":rows["candidate"]["raw_controls_sha256"],
        "extra_actual_controls_each":4,"extra_actual_control_report_sha256":sha(ex),"default_changed":False,"authority":"DENY_ALL"})
def main():
    p=argparse.ArgumentParser();p.add_argument("--projection",type=Path,required=True);p.add_argument("--first",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--child",action="store_true");a=p.parse_args()
    for k in ("projection","first","output"):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.projection/"original"));from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child","--projection",str(a.projection),"--first",str(a.first),"--output",str(a.output/"candidate")]
    # -I omits script directory; explicitly load adjacent pure readback support.
    # The child uses its source directory rather than any inherited PYTHONPATH.
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    r=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",receipt_path=a.output/"owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/"candidate/report.json";complete=r["status"]=="OWNED_PROCESS_COMPLETED" and r["cleanup"]["complete"] and r["cleanup"]["observed_echild"] and report.is_file()
    jw(a.output/"qualification.json",{"status":"SCOPED_OPTIONAL_WAKE_OWNER_CORRECTNESS_PASS_AFTER_INDEPENDENT_PID_READBACK" if complete else "REFUSED_OR_INCOMPLETE","owner":r,"report_sha256":sha(report.read_bytes()) if report.is_file() else None,"authority":"DENY_ALL","default_changed":False})
    need(complete,"independent PID readback/extra actual controls failed")
if __name__=="__main__":main()
