"""Original owner bounded current patch correctness and instrumented attribution."""
import argparse,json,hashlib,subprocess,sys
from pathlib import Path
def sha(x):return hashlib.sha256(x).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def child(a):
    a.output.mkdir(mode=0o700);rows=[]
    for side in ("original","candidate"):
        package=a.projection/side
        for stage,cmd in (
            ("controls",[sys.executable,"-I","-S","-B",str(a.projection/"run_controls.py"),"--root",str(a.root),"--package",str(package),"--output",str(a.output/(side+"-controls.json"))]),
            ("profile",[sys.executable,"-I","-S","-B",str(a.projection/"reference_worker.py"),"--root",str(a.root),"--package",str(package),"--cold",str(a.cold),
                        "--expected",str(a.evidence/"independent-exports-reference.json"),"--worker",str(a.evidence/"reference-exports.worker.json"),"--output",str(a.output/(side+"-profile")),"--profile"])):
            c=subprocess.run(cmd,cwd=a.output,capture_output=True);name=side+"-"+stage
            (a.output/(name+".stdout.log")).write_bytes(c.stdout);(a.output/(name+".stderr.log")).write_bytes(c.stderr)
            rows.append({"stage":name,"returncode":c.returncode,"stdout_sha256":sha(c.stdout),"stderr_sha256":sha(c.stderr)})
            need(c.returncode==0,("original current control failed",name))
    old=json.loads((a.output/"original-controls.json").read_bytes());new=json.loads((a.output/"candidate-controls.json").read_bytes())
    need(old["successful"] and new["successful"] and old["tests"]==new["tests"] and old["tests"]>=65 and old["skipped"]==new["skipped"]==0,"exact same current original unit suites")
    before=json.loads((a.output/"original-profile/receipt.json").read_bytes());after=json.loads((a.output/"candidate-profile/receipt.json").read_bytes())
    need(before["reference_sha256"]==after["reference_sha256"] and before["reference_calls"]==after["reference_calls"]==281,"actual complete original reference")
    def calls(r,path,name):
        return sum(x["total_calls"] for x in r["profile_selected"] if x["path"]==path and x["function"]==name)
    profile_counts={}
    for path,name in (("package/hepta/hia_program.py","verify_program"),("package/hepta/hia_program.py","_decode"),
                      ("package/hepta/hia_program.py","as_dict"),("package/hepta/hia_program.py","_structure"),("package/hepta/hia_program_runtime.py","execute_program"),
                      ("package/hepta/hia_program.py","_verify_function")):
        profile_counts[name]={"original":calls(before,path,name),"candidate":calls(after,path,name)}
    for name in ("verify_program","_decode","execute_program","_verify_function","_structure","as_dict"):
        need(profile_counts[name]["original"]==profile_counts[name]["candidate"],("fresh mandatory call inventory changed",name))
    need(before["shape_diagnostic"]==after["shape_diagnostic"] and before["shape_diagnostic"]["empty_containers"]>0,"exact observed private graph shape")
    jw(a.output/"report.json",{"status":"SCOPED_EXACT_STRUCTURE_EMPTY_CORRECTNESS_PASS","original_controls":old,"candidate_controls":new,
        "exact_independent_reference_sha256":before["reference_sha256"],"fresh_profile_call_counts":profile_counts,"shape_diagnostic":before["shape_diagnostic"],"profile_timing_not_performance_claim":True,
        "profile_receipt_sha256":{side:sha((a.output/(side+"-profile")/"receipt.json").read_bytes()) for side in ("original","candidate")},
        "processes":rows,"cross_call_cache":False,"full_fresh_verifier_retained":True,"matching_current_cold_qualified":False,"authority":"DENY_ALL"})
def main():
    p=argparse.ArgumentParser()
    for k in ("root","projection","cold","evidence","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",action="store_true");a=p.parse_args()
    for k in ("root","projection","cold","evidence","output"):setattr(a,k,getattr(a,k).resolve())
    if a.child:child(a);return
    sys.path.insert(0,str(a.root));from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","projection","cold","evidence","output"):cmd.extend(["--"+k,str(a.output/"candidate" if k=="output" else getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    r=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",receipt_path=a.output/"owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/"candidate/report.json";complete=r["status"]=="OWNED_PROCESS_COMPLETED" and r["cleanup"]["complete"] and r["cleanup"]["observed_echild"] and report.is_file()
    jw(a.output/"qualification.json",{"status":"SCOPED_EXACT_STRUCTURE_EMPTY_CORRECTNESS_PASS" if complete else "REFUSED_OR_INCOMPLETE","owner":r,
        "report_sha256":sha(report.read_bytes()) if report.is_file() else None,"matching_current_cold_qualified":False,"authority":"DENY_ALL"})
    need(complete,"bounded current original/candidate correctness failed; preserve partial")
if __name__=="__main__":main()
