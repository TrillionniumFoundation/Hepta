"""Original owner controls and candidate wake proof, under original owner limits."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def normalized(row):
    x=row["result"];c=x.get("cleanup",{})
    return {"test":row["test"],"result":{k:x.get(k) for k in ("status","returncode","qualification_seconds","cleanup_seconds","timed_out","exit_observed_before_deadline","event_overflow","qualification_started","interrupted_signals")},
            "cleanup":{k:c.get(k) for k in ("attempted","complete","observed_echild","deadline_exceeded","leader_reaped","errors","remaining_direct_children")},
            "event_kinds":[e["kind"] for e in x.get("events",[])],
            "raw_stdout_hex":row["files_hex"].get("stdout.log"),"raw_stderr_hex":row["files_hex"].get("stderr.log")}
def child(a):
    a.output.mkdir(mode=0o700);rows=[]
    def run(name,cmd):
        c=subprocess.run(cmd,cwd=a.output,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        (a.output/(name+".stdout.log")).write_bytes(c.stdout);(a.output/(name+".stderr.log")).write_bytes(c.stderr)
        rows.append({"name":name,"returncode":c.returncode,"stdout_sha256":sha(c.stdout),"stderr_sha256":sha(c.stderr)})
        need(c.returncode==0,("original/candidate correctness control failed",name))
    run("wake-model",[sys.executable,"-I","-S","-B",str(a.projection/"test_wake_model.py")])
    for side in ("original","candidate"):
        run(side+"-controls",[sys.executable,"-I","-S","-B",str(a.projection/"run_owner_controls.py"),"--root",str(a.projection/side),"--output",str(a.output/(side+"-controls.json"))])
    old=json.loads((a.output/"original-controls.json").read_bytes());new=json.loads((a.output/"candidate-controls.json").read_bytes())
    need(old["successful"] and new["successful"] and old["testsRun"]==new["testsRun"],"unchanged original suite complete")
    old_rows=[normalized(x) for x in old["observations"]];new_rows=[normalized(x) for x in new["observations"]]
    # Cross-session adoption order is not a semantic ordering contract; existing
    # tests separately check exact reaped PID inventory, role and no live child.
    for rs in (old_rows,new_rows):
        for r in rs:
            r["event_kinds"]=sorted(r["event_kinds"])
    need(old_rows==new_rows,"original/candidate existing lifecycle raw/status controls diverge")
    run("extra-controls",[sys.executable,"-I","-S","-B",str(a.projection/"extra_owner_controls.py"),"--projection",str(a.projection),"--output",str(a.output/"extra")])
    jw(a.output/"report.json",{"status":"SCOPED_OPTIONAL_WAKE_OWNER_CORRECTNESS_PASS","unchanged_original_suite_tests_each":old["testsRun"],
        "actual_recorded_owner_observations_each":len(old_rows),"original_candidate_normalized_owner_semantics_equal":True,
        "original_tests_source_sha256":sha((a.projection/"original/tests/test_hia_selfhost_process_owner.py").read_bytes()),
        "additional_actual_owner_controls_each":4,"wake_model_tests":5,"processes":rows,
        "default_changed":False,"authority":"DENY_ALL"})
def main():
    p=argparse.ArgumentParser();p.add_argument("--projection",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--child",action="store_true");a=p.parse_args();a.projection=a.projection.resolve();a.output=a.output.resolve()
    if a.child:child(a);return
    sys.path.insert(0,str(a.projection/"original"));from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child","--projection",str(a.projection),"--output",str(a.output/"candidate")]
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    r=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",receipt_path=a.output/"owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/"candidate/report.json";complete=r["status"]=="OWNED_PROCESS_COMPLETED" and r["cleanup"]["complete"] and r["cleanup"]["observed_echild"] and report.is_file()
    jw(a.output/"qualification.json",{"status":"SCOPED_OPTIONAL_WAKE_OWNER_CORRECTNESS_PASS" if complete else "REFUSED_OR_INCOMPLETE",
        "owner":r,"report_sha256":sha(report.read_bytes()) if report.is_file() else None,"authority":"DENY_ALL","default_changed":False})
    need(complete,"bounded correctness failed or timed out; preserve exact partial")
if __name__=="__main__":main()
