"""Two explicit diagnostic variants; never substitute for an original gate."""
from pathlib import Path
import json,os,signal,subprocess,sys,time,hashlib
ROOT=Path(__file__).resolve().parent
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def main():
    order=sys.argv[1]
    assert order in ("original-first","target-first")
    variants=("original","target") if order=="original-first" else ("target","original")
    observed=[]
    for variant in variants:
        start=time.monotonic()
        process=subprocess.Popen([sys.executable,"-I","-B",str(ROOT/variant/"run.py")],
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        timeout=False
        try:stdout,stderr=process.communicate(timeout=70)
        except subprocess.TimeoutExpired:
            timeout=True
            os.killpg(process.pid,signal.SIGKILL)
            stdout,stderr=process.communicate(timeout=3)
        (ROOT/(variant+".stdout")).write_bytes(stdout)
        (ROOT/(variant+".stderr")).write_bytes(stderr)
        observed.append({"variant":variant,"returncode":process.returncode,"timed_out":timeout,
                         "elapsed_seconds":time.monotonic()-start,"stdout":pin(stdout),"stderr":pin(stderr)})
    reports={name:json.loads((ROOT/name/"report.json").read_bytes())
             for name in variants if (ROOT/name/"report.json").is_file()}
    equal=len(reports)==2 and all(reports["original"].get(key)==reports["target"].get(key)
                                 for key in ("text","holes","object_sha256","checked_in_packer_binding"))
    success=equal and all(row["returncode"]==0 and not row["timed_out"] for row in observed)
    value={"schema":"hepta.nm-explicit-target-comparison.v1","order":order,"actual":observed,
           "complete_object_text_holes_and_checked_in_binding_equal":equal,
           "status":"DIAGNOSTIC_PASS" if success else "HOLD","old_original_gate_relabelled":False,
           "whole_source_gate_qualified":False,"whole_cold_qualified":False}
    (ROOT/"comparison.json").write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
    print(json.dumps(value,sort_keys=True),flush=True)
    raise SystemExit(0 if success else 1)
if __name__=="__main__":main()
