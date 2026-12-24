"""Additional actual harmless fresh-supervisor wake boundary controls."""
import argparse,json,os,signal,subprocess,sys,time
from pathlib import Path
PROG=r'''
import errno,json,os,sys,time
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);mode=sys.argv[3];sys.path.insert(0,str(root))
from tools import hia_selfhost_process_owner as owner
if mode=="overflow":owner.MAX_EVENTS=1  # test-only bound injection, not product
if mode=="pidfd-unavailable":
    def unavailable(*args):raise OSError(errno.ENOSYS,"test unavailable")
    owner.os.pidfd_open=unavailable
cmd=[sys.executable,"-I","-S","-B","-c","import os;os.write(1,b'fixed\\x00');os.write(2,b'err\\xff')"]
if mode=="interruption":
    cmd=[sys.executable,"-I","-S","-B","-c","import pathlib,sys,time;pathlib.Path(sys.argv[1]).write_text('ready');time.sleep(20)",str(out/"ready")]
for key in ("stdout.log","stderr.log"):(out/key).write_bytes(b"")
started=time.monotonic_ns()
request={"parent_pid":os.getppid(),"qualification_seconds":1e-9 if mode=="expired" else 5,"cleanup_seconds":3,
         "started_ns":started,"deadline_ns":started+(1 if mode=="expired" else 5_000_000_000),
         "stdout_path":str(out/"stdout.log"),"stderr_path":str(out/"stderr.log"),
         "command":cmd,"cwd":str(out),"env":{"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}}
r=owner.supervise(request);print(json.dumps(r,sort_keys=True))
'''
def need(v,m):
    if not v:raise ValueError(m)
def run(root,d,mode):
    d.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B","-c",PROG,str(root),str(d),mode]
    with subprocess.Popen(cmd,cwd=d,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as p:
        if mode=="interruption":
            end=time.monotonic()+5
            while not (d/"ready").exists():
                need(p.poll() is None and time.monotonic()<end,"actual interruption readiness")
                time.sleep(.002)
            p.send_signal(signal.SIGTERM)
        stdout,stderr=p.communicate(timeout=10)
        need(p.returncode==0 and stderr==b"","direct actual control supervisor result")
    (d/"report.json").write_bytes(stdout);r=json.loads(stdout)
    expected={"pidfd-unavailable":"OWNED_PROCESS_COMPLETED","overflow":"CLEANUP_HOLD","expired":"QUALIFICATION_TIMEOUT","interruption":"QUALIFICATION_INTERRUPTED"}[mode]
    need(r["status"]==expected and r["cleanup"]["complete"] is True and r["cleanup"]["observed_echild"] is True and
         r["cleanup"]["remaining_direct_children"]==[],"original exact control cleanup")
    if mode=="overflow":need(r["event_overflow"] is True and r["returncode"]==0,"test-only event overflow cannot admit")
    if mode=="expired":need(r["qualification_started"] is False and r["exit_observed_before_deadline"] is False and r["returncode"] is None,"expired original deadline refused before launch")
    if mode=="interruption":need(r["interrupted_signals"]==[signal.SIGTERM] and r["returncode"]==-9 and r["exit_observed_before_deadline"] is False,"interruption preserved")
    if mode=="pidfd-unavailable":need((d/"stdout.log").read_bytes()==b"fixed\x00" and (d/"stderr.log").read_bytes()==b"err\xff","unsupported optional wake exact raw output")
    for item in r["direct_and_adopted_children"]:
        need(not Path("/proc/%d"%item["pid"]).exists(),"owned PID not gone")
    return {"mode":mode,"status":r["status"],"returncode":r["returncode"],"exit_observed_before_deadline":r["exit_observed_before_deadline"],
            "cleanup":{k:r["cleanup"][k] for k in ("complete","observed_echild","leader_reaped","deadline_exceeded","errors","remaining_direct_children")},
            "event_overflow":r["event_overflow"],"qualification_started":r["qualification_started"],"interrupted_signals":r["interrupted_signals"],
            "stdout_hex":(d/"stdout.log").read_bytes().hex(),"stderr_hex":(d/"stderr.log").read_bytes().hex()}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--projection",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.mkdir(mode=0o700);rows={}
    for side in ("original","candidate"):
        root=(a.projection/side).resolve();d=a.output/side;d.mkdir(mode=0o700)
        rows[side]=[run(root,d/m,m) for m in ("pidfd-unavailable","overflow","expired","interruption")]
    need(rows["original"]==rows["candidate"],"extra owner semantic mismatch")
    (a.output/"qualification.json").write_text(json.dumps({"status":"PASS","test_only_event_bound_injection":True,"rows":rows},indent=2,sort_keys=True)+"\n")
