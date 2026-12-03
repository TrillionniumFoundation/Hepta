"""Own bounded evidence phases; preserve each raw terminal result before admission."""
from __future__ import annotations
import argparse,hashlib,json,os,signal,subprocess,sys,time,traceback
from pathlib import Path
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    with path.open("xb") as f:os.fchmod(f.fileno(),0o600);f.write(raw);f.flush();os.fsync(f.fileno())
    if path.read_bytes()!=raw:raise ValueError("outer durable output differs")
    return pin(raw)
def absent(pid):
    try:os.killpg(pid,0)
    except ProcessLookupError:return True
    return False
def run(argv,root,name,deadline):
    before=time.monotonic_ns();process=None;timed=False;error=None;returncode=None
    with (root/(name+".stdout")).open("xb") as stdout,(root/(name+".stderr")).open("xb") as stderr:
        try:
            process=subprocess.Popen(argv,stdout=stdout,stderr=stderr,start_new_session=True)
            remaining=deadline-time.monotonic()
            if remaining<=0:raise subprocess.TimeoutExpired(argv,0)
            returncode=process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            timed=True
        except BaseException as e:error={"type":type(e).__name__,"error":str(e)}
        cleanup_start=time.monotonic();cleanup_deadline=cleanup_start+3
        cleanup_error=None
        try:
            if process is not None and process.poll() is None:
                os.killpg(process.pid,signal.SIGTERM)
                remaining=cleanup_deadline-time.monotonic()
                if remaining>0:
                    try:process.wait(timeout=remaining)
                    except subprocess.TimeoutExpired:pass
                if process.poll() is None:
                    os.killpg(process.pid,signal.SIGKILL)
                    process.wait(timeout=max(.001,cleanup_deadline-time.monotonic()))
            if process is not None:returncode=process.returncode
        except BaseException as e:cleanup_error={"type":type(e).__name__,"error":str(e)}
        stdout.flush();stderr.flush();os.fsync(stdout.fileno());os.fsync(stderr.fileno())
        ended=time.monotonic_ns()
    group_absent=process is not None and process.returncode is not None and absent(process.pid)
    reaped=False
    if process is not None and process.returncode is not None:
        try:os.waitpid(process.pid,os.WNOHANG)
        except ChildProcessError:reaped=True
    row={"argv":argv,"started_monotonic_ns":str(before),"ended_monotonic_ns":str(ended),
         "deadline_monotonic_ns":str(int(deadline*1e9)),"pid":None if process is None else process.pid,
         "returncode":returncode,"timed_out":timed,"error":error,"cleanup_error":cleanup_error,
         "cleanup_seconds":time.monotonic()-cleanup_start,"group_absent":group_absent,"leader_reaped":reaped,
         "stdout":pin((root/(name+".stdout")).read_bytes()),"stderr":pin((root/(name+".stderr")).read_bytes())}
    save(root/(name+".outer.json"),row)
    if timed or error or cleanup_error or returncode!=0 or not group_absent or not reaped or row["cleanup_seconds"]>3 or time.monotonic()>deadline:
        raise RuntimeError("actual outer phase HOLD: "+name)
    return row
def main():
    ap=argparse.ArgumentParser()
    for name in ("root","source","observer"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--self-sha256",required=True);ap.add_argument("--pins-sha256",required=True)
    a=ap.parse_args();started=time.monotonic();deadline=started+300
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    observer=a.observer.absolute();root=a.root.absolute();source=a.source.absolute()
    assert source!=root and source not in root.parents
    root.mkdir(mode=0o700)
    sys.path.insert(0,str(Path(__file__).absolute().parent))
    import run_opcode_source as c
    c.DEADLINE=deadline
    own,own_version=c.held(Path(__file__).absolute())
    if pin(own)["sha256"]!=a.self_sha256:raise ValueError("full source phase owner pin")
    pins_raw,pins_version=c.held(observer/"observer-pins.json")
    if pin(pins_raw)["sha256"]!=a.pins_sha256:raise ValueError("full observer manifest")
    pins=json.loads(pins_raw);inputs={}
    for name,wanted in pins.items():
        actual,version=c.held(observer/name)
        if pin(actual)!=wanted:raise ValueError("full observer source "+name)
        inputs[name]=(actual,version)
    result={"schema":"hepta.preflight-zero-table.source-outer.v1","passed":False,
            "budget_seconds":300,"cleanup_seconds":3,"native_qualified":False,
            "whole_cold_qualified":False,"observer_source_pins":pins,"child_rows":[]}
    try:
        script=observer/".github/scripts/observe_preflight_zero_table.py";work=root/"source"
        argv=[sys.executable,"-I","-B",str(script),"--source",str(source),"--output",str(work),
              "--self-sha256",pins[".github/scripts/observe_preflight_zero_table.py"]["sha256"],
              "--deadline-ns",str(int(deadline*1e9))]
        result["child_rows"].append(run(argv,root,"source",deadline))
        report_raw,version=c.held(work/"report.json",4<<20);report=json.loads(report_raw)
        if not report["passed"] or (work/"failure.json").exists():raise ValueError("source observer HOLD")
        for name,value in inputs.items():
            if c.held(observer/name)!=value:raise ValueError("full source observer changed")
        if c.held(observer/"observer-pins.json")!=(pins_raw,pins_version):raise ValueError("manifest changed")
        if c.held(Path(__file__).absolute())!=(own,own_version):raise ValueError("phase owner source changed")
        result.update(passed=True,report=pin(report_raw),elapsed_seconds=time.monotonic()-started)
        save(root/"terminal.json",result)
        if time.monotonic()>deadline:raise TimeoutError("source phase durable terminal late")
        print("ZERO_TABLE_OUTER_TERMINAL "+json.dumps(result,sort_keys=True),flush=True)
        if time.monotonic()>deadline:raise TimeoutError("source phase terminal flush late")
    except BaseException as error:
        result.update(passed=False,error_type=type(error).__name__,error=str(error),
                      traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-started)
        save(root/"HOLD.json",result)
        print("ZERO_TABLE_OUTER_HOLD "+json.dumps(result,sort_keys=True),flush=True)
        raise
if __name__=="__main__":main()
