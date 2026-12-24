"""Paired exact same-current full independent exports reference, fresh processes."""
import argparse,hashlib,json,os,resource,subprocess,sys,time
from pathlib import Path
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return r.ru_utime+r.ru_stime
def child(a):
    q=json.loads((a.correctness/"qualification.json").read_bytes());p=(a.correctness/"candidate/report.json").read_bytes();c=json.loads(p)
    need(q["status"]=="SCOPED_EXACT_STRUCTURE_EMPTY_CORRECTNESS_PASS" and q["report_sha256"]==sha(p) and q["owner"]["cleanup"]["complete"] and q["owner"]["cleanup"]["observed_echild"] and c["full_fresh_verifier_retained"] and c["cross_call_cache"] is False,"exact current correctness receipt")
    a.output.mkdir(mode=0o700);rows=[];expected=None
    for i,side in enumerate(("original","candidate","candidate","original","candidate","original","original","candidate")):
        d=a.output/f"{i}-{side}";cmd=[sys.executable,"-I","-S","-B",str(a.projection/"reference_worker.py"),"--root",str(a.root),"--package",str(a.projection/side),
                "--cold",str(a.cold),"--expected",str(a.evidence/"independent-exports-reference.json"),"--worker",str(a.evidence/"reference-exports.worker.json"),"--output",str(d)]
        host_before={"affinity":sorted(os.sched_getaffinity(0)),"loadavg":list(os.getloadavg())}
        t=time.monotonic_ns();b=cpu();r=subprocess.run(cmd,cwd=a.output,capture_output=True);elapsed=time.monotonic_ns()-t;cost=cpu()-b
        (a.output/f"{i}-{side}.stdout.log").write_bytes(r.stdout);(a.output/f"{i}-{side}.stderr.log").write_bytes(r.stderr)
        need(r.returncode==0,("actual fresh reference arm refusal",i,side))
        raw=(d/"reference.json").read_bytes();qraw=(d/"receipt.json").read_bytes();x=json.loads(qraw)
        need(x["status"]=="EXACT_ORIGINAL_CURRENT_EXPORTS_REFERENCE_PAYLOAD_PASS" and x["reference_calls"]==281 and x["reference_sha256"]==sha(raw)==c["exact_independent_reference_sha256"] and not x["profile_instrumented"] and x["fresh_process"],"exact current quality and fresh uninstrumented arm")
        if expected is None:expected=raw
        else:need(raw==expected,"complete paired reference payload bytes differ")
        rows.append({"arm":i,"side":side,"fresh_process_wall_ns":elapsed,"reaped_process_tree_CPU_seconds":cost,
                     "host_before":host_before,"host_after":{"affinity":sorted(os.sched_getaffinity(0)),"loadavg":list(os.getloadavg())},
                     "receipt_sha256":sha(qraw),"reference_sha256":sha(raw),"builder_wall_ns":x["builder_wall_elapsed_ns"],"builder_CPU_ns":x["builder_process_CPU_ns"],
                     "program_sha256":x["program_sha256"],"runtime_sha256":x["runtime_sha256"]})
    pairs=[]
    for i,j in ((0,1),(3,2),(5,4),(6,7)):
        old,new=rows[i],rows[j];pairs.append({"original_arm":i,"candidate_arm":j,
            "candidate_over_original_builder_CPU":new["builder_CPU_ns"]/old["builder_CPU_ns"],
            "candidate_over_original_builder_wall":new["builder_wall_ns"]/old["builder_wall_ns"],
            "candidate_over_original_fresh_process_CPU":new["reaped_process_tree_CPU_seconds"]/old["reaped_process_tree_CPU_seconds"],
            "candidate_over_original_fresh_process_wall":new["fresh_process_wall_ns"]/old["fresh_process_wall_ns"]})
    jw(a.output/"report.json",{"status":"SCOPED_EXACT_CURRENT_EXPORTS_REFERENCE_ABBA_BAAB_PASS","original_current_cold_status":"COLD_SELFHOST_REPLAY_PASS","reference_sha256":sha(expected),
        "reference_calls_per_arm":281,"same_complete_reference_bytes":True,"fresh_full_reference_processes":8,
        "benchmark_scope":"actual unchanged independent reference builder, fresh process per arm; separate builder and full fresh-process wall/CPU; ABBA and BAAB, not original parent reference worker snapshot or full cold",
        "prior_current_correctness_report_sha256":sha(p),"arms":rows,"pairs":pairs,"cross_call_cache":False,"full_fresh_verifier_retained":True,"authority":"DENY_ALL","matching_current_cold_qualified":False})
def main():
    p=argparse.ArgumentParser()
    for k in ("root","projection","cold","evidence","correctness","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",action="store_true");a=p.parse_args()
    for k in ("root","projection","cold","evidence","correctness","output"):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.root));from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","projection","cold","evidence","correctness","output"):cmd.extend(["--"+k,str(a.output/"candidate" if k=="output" else getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    r=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",receipt_path=a.output/"owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/"candidate/report.json";complete=r["status"]=="OWNED_PROCESS_COMPLETED" and r["cleanup"]["complete"] and r["cleanup"]["observed_echild"] and report.is_file()
    jw(a.output/"qualification.json",{"status":"SCOPED_EXACT_CURRENT_EXPORTS_REFERENCE_ABBA_BAAB_PASS" if complete else "REFUSED_OR_INCOMPLETE","owner":r,
        "report_sha256":sha(report.read_bytes()) if report.is_file() else None,"matching_current_cold_qualified":False,"authority":"DENY_ALL"})
    need(complete,"bounded paired reference comparison failed; no retry")
if __name__=="__main__":main()
