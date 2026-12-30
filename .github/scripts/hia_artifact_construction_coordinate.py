from __future__ import annotations
import hashlib, json, os, subprocess, sys, time, traceback
from pathlib import Path
BASE, STAGE, OUT, RENDER = (Path(value).resolve(strict=True) for value in sys.argv[1:5])
START=time.monotonic_ns()
def require(value,message):
    if not value: raise ValueError(message)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def wire(value): return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def create(path,raw):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as stream:
        require(stream.write(raw)==len(raw),"incomplete generation coordinator evidence")
        stream.flush();os.fsync(stream.fileno())
def pin(path):
    raw=path.read_bytes();return {"path":str(path),"bytes":len(raw),"sha256":digest(raw)}
result={"schema":"hepta.audit.explicit-current-construction-coordinate.v1","status":"FAIL",
        "generation_owner_seconds":180,"cleanup_seconds":3,"base":str(BASE),"stage":str(STAGE),
        "native_v2_missing_author_substituted":False,
        "original_91009_wrapper_replayed":False,"source_author_complete_gate_qualified":False,
        "ordinary_source_qualified":False,"native_calls":0,"cold_qualified":False,
        "release_qualified":False,"phases":[]}
try:
    require(BASE!=STAGE and BASE not in STAGE.parents and STAGE not in BASE.parents,
            "independent complete published and candidate source trees required")
    before_renderer=RENDER.read_bytes()
    result["renderer"]=pin(RENDER)
    for label,root,mode in (("published-golden",BASE,"compare-published"),
                            ("candidate-generation",STAGE,"generate-empty-slots")):
        phase=OUT/label;phase.mkdir(mode=0o700,exist_ok=False)
        command=[sys.executable,"-I","-B",str(RENDER),str(root),str(phase),mode]
        remaining=180-(time.monotonic_ns()-START)/1e9
        require(remaining>0,"original aggregate generation owner window exhausted")
        started=time.monotonic_ns()
        completed=subprocess.run(command,cwd=OUT,env=dict(os.environ),stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=remaining,check=False)
        create(phase/"stdout.bin",completed.stdout);create(phase/"stderr.bin",completed.stderr)
        row={"label":label,"command":command,"returncode":completed.returncode,
             "started_ns":started,"finished_ns":time.monotonic_ns(),
             "stdout":pin(phase/"stdout.bin"),"stderr":pin(phase/"stderr.bin")}
        result["phases"].append(row)
        require(completed.returncode==0 and completed.stderr==b"","exact public construction rendering failed")
        observed=json.loads((phase/"REPORT.json").read_bytes())
        row["report"]=pin(phase/"REPORT.json")
        require(observed["mode"]==mode and observed["root"]==str(root)
                and observed["status"]==("PASS_EXACT_PUBLISHED_GENERATION"
                    if mode=="compare-published" else "PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION")
                and observed["closure_errors"]==[] and observed["native_calls"]==0
                and observed["native_v2_missing_author_substituted"] is False,
                "complete current rendering result differs")
        if label=="published-golden":
            result["published_golden"]=observed["generated"]
            for index,name in enumerate(observed["slots"]):
                require((phase/("OUTPUT_"+str(index)+".bin")).read_bytes()==(BASE/name).read_bytes(),
                        "complete published golden bytes differ from replay")
        else:
            result["candidate"]=observed
            result["candidate_report"]=pin(phase/"REPORT.json")
            for index,name in enumerate(observed["slots"]):
                require((phase/("OUTPUT_"+str(index)+".bin")).read_bytes()==(STAGE/name).read_bytes(),
                        "actual candidate generated slot differs from complete captured output")
    require(RENDER.read_bytes()==before_renderer,"renderer changed")
    result["status"]="PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION"
except BaseException as error:
    result.update(error=repr(error),traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    result["elapsed_ns"]=time.monotonic_ns()-START
    if result["elapsed_ns"]>180_000_000_000:
        result["status"]="FAIL";result["deadline_exceeded"]=True
    create(OUT/"REPORT.json",wire(result))
print(json.dumps(result,sort_keys=True),flush=True)
raise SystemExit(0 if result["status"]=="PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION" else 1)
