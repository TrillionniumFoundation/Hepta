"""Closed differential. Only pinned successful input frames and fixed start-state controls."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import pack
import sys
import lzma

HERE=Path(__file__).resolve().parent
INVENTORY="0d9340677de5cf003c2a1d5127a1b51e6bbdfb88d4505474930035536cddd708"
CHILD="4af674c8c565059363cc5ad0f393088b3e731cbcb29c063834a4957caac1fd6a"
TIMEOUT=5

def need(ok,why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return sha256(data).hexdigest()

def bind():
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__ and
         sys.platform=="linux" and os.uname().machine=="x86_64","isolated Linux")
    need(sha((HERE/"child.py").read_bytes())==CHILD,"fixed worker")
    static=HERE.parent/"native-resume-image"
    manifest=(static/"SHA256SUMS").read_bytes()
    need(sha(manifest)==INVENTORY,"static verification inventory")
    for line in manifest.decode().splitlines():
        digest,name=line.split("  ")
        path=static/name
        need(path.parent==static and path.resolve()==path and sha(path.read_bytes())==digest,"previous evidence")
    return static

def call(h,table,image,frame,ordinal,case,*,refuse=None):
    from hepta.clang_capture import run_bounded
    from hepta.hia_native_byte_runner import MAX_WIRE,_runner_identity
    import child
    script=HERE/"child.py"
    need(sha(script.read_bytes())==CHILD and _runner_identity()==child.RUNNER,"fixed invoker")
    def encode(data):
        return base64.b64encode(data).decode("ascii")
    payload=dict(table=encode(table),image=encode(image),frame=encode(frame),ordinal=ordinal,case=case)
    observation=run_bounded([sys.executable,"-I","-S","-B",str(script),str(os.getpid())],cwd=h,
                 env={"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1","GIT_OPTIONAL_LOCKS":"0"},
                 input_text=json.dumps(payload,separators=(",",":")),timeout=TIMEOUT,stdin_limit=MAX_WIRE,
                 stdout_limit=MAX_WIRE,stderr_limit=65536)
    need(not observation.raw_stderr and sha(script.read_bytes())==CHILD and
         _runner_identity()==child.RUNNER,"worker errors "+observation.stderr[-512:])
    if refuse:
        need(observation.returncode==3 and observation.raw_stdout==(refuse+"\n").encode(),"preload refusal")
        return None
    need(observation.returncode==0,"worker exit "+str(observation.returncode))
    data=json.loads(observation.raw_stdout)
    expected,short=child.change(frame,case)
    need(set(data)=={"pid","status","frame","short","output"} and data["short"]==short and
         data["frame"]==sha(expected) and type(data["pid"]) is int and data["pid"]!=os.getpid() and
         type(data["status"]) is int and 0<=data["status"]<=0xffffffff,"child and ABI status")
    output=base64.b64decode(data["output"],validate=True)
    need(len(output)==4*child.PAGE,"output snapshot")
    return data["pid"],pack("<Q",data["status"])+output

def preflight(h,table,image,frame):
    def flip(raw):
        return raw[:-1]+bytes([raw[-1]^1])
    checks=[]
    for a,b,c,index,label,reason in (
            (table,image,flip(frame),1,"normal","frame identity"),
            (table,image,frame,2,"normal","frame identity"),
            (flip(table),image,frame,1,"normal","ledger identity"),
            (table,flip(image),frame,1,"normal","image identity"),
            (table,image,frame,1,"other","case")):
        call(h,a,b,c,index,label,refuse=reason)
        checks.append(reason)
    return checks

def refusals(ctrl,h,table,image,frame,record):
    import child,replay
    tests={}
    for case in (*child.SHORT,*child.CHANGE):
        _,response=call(h,table,image,frame,1,case)
        actual,short=child.change(frame,case)
        code,state,a,b,_=replay.transact(ctrl,actual,short=short)
        need(state is None and not (a or b) and code==record["refusals"][case][0] and
             response==pack("<Q",code)+b"\xa5"*(4*child.PAGE),"same refusal and unchanged pages")
        tests[case]=[code,sha(actual),sha(response)]
    return tests

def measure(e,ctrl,kind,h,image,verbose):
    import pin,oracle,replay,relay,child
    previous=pin.folder(e,"resume")
    table=(pin.HERE/(kind+".json")).read_bytes()
    need(sha(table)==child.PINS[kind]==oracle.CAPTURE[kind],"frozen VM")
    ledger=json.loads(table)
    expected=json.loads((pin.HERE/("oracle-"+kind+".json")).read_bytes())
    raw,record=replay.material(e,kind)
    session=relay.start(relay.ZERO,record["job"])
    rows=[]
    pids=[]
    transcript=sha256()
    initial=replay.request(raw,session)
    faults=preflight(h,table,image,initial)
    rejected=refusals(ctrl,h,table,image,initial,ledger)
    if verbose:
        print(kind,"controls",len(rejected),len(faults),file=sys.stderr,flush=True)
    for i,(row,old) in enumerate(zip(ledger["ledger"],record["ledger"],strict=True),1):
        frame=replay.request(raw,session)
        need(row[0]==i==old[0] and sha(frame)==row[6] and row[1]==old[2] and row[7]==old[7],"session continuity")
        pid,reply=call(h,table,image,frame,i,"normal")
        pids.append(pid)
        code,state,a,b=oracle.readback(reply,row)
        need(sha(state)==old[7] and len(reply)==8+(4<<20),"old session")
        need(reply==replay.transact(ctrl,frame,full=True),"fresh VM differs at "+str(i))
        transcript.update(frame)
        transcript.update(reply)
        if i==3:
            restored=lzma.decompress((previous/(kind+".checkpoint.xz")).read_bytes(),memlimit=32<<20)
            need(restored==state,"frozen durable state")
            state=restored
        if i==4:
            need(pid!=pids[2] and session["prev"]==restored and session["reply"]==relay.NO_REPLY,
                 "fresh fourth child")
        session=relay.install(session,code,state,a,b,raw)
        if code in (2,3):
            prior,=[k for k in record["service"] if k["ordinal"]==i]
            need(prior["payloads"]==[sha(a),sha(b)] and prior["reply"]==sha(session["reply"][3]),
                 "approved service")
        need((code==0)==(i==len(ledger["ledger"])),"terminal order")
        rows.append([i,code,sha(frame),sha(reply),sha(state)])
        if verbose:
            print(kind,i,code,rows[-1][-1][:12],file=sys.stderr,flush=True)
    need(sha(state)==record["terminal"]==expected["terminal"] and transcript.hexdigest()==expected["transcript"]
         and len(rows)==expected["pairs"] and len(set(pids))==len(pids),"complete native/VM transcript")
    return dict(source=sha(raw),fixed_ledger=sha(table),columns=["step","code","input","status_and_pages","state"],
                ledger=rows,steps=len(rows),distinct_processes=len(set(pids)),restored_step=4,
                checkpoint_sha=sha(restored),terminal=sha(state),transcript=transcript.hexdigest(),
                official_page_digests=record["approved_pages"],preload_refusals=faults,refusals=rejected,
                unsupported_native_faults=[k for k in ledger["refusals"] if k not in rejected])

def main():
    static=bind()
    sys.path[:0]=[str(HERE),str(static)]
    import pin,emit,child,oracle,replay
    p=pin.parser()
    p.add_argument("kind",choices=sorted(child.PINS))
    p.add_argument("--verbose",action="store_true")
    args=p.parse_args()
    args.evidence_root=args.evidence_root.resolve(strict=True)
    h=args.checkout.resolve(strict=True)
    args.export="image"
    image=emit.run(args,scratch=HERE)
    need(sha(image)==emit.IMAGE==child.IMAGE and child.CORE==pin.CORE and emit.ENTRY==child.TARGET,"image identity")
    e,_,ctrl,_=pin.setup(args)
    result=measure(e,ctrl,args.kind,h,image,args.verbose)
    pin.verify()
    bind()
    return dict(schema="hia.resume-native-diff.v1",image=sha(image),core=ctrl.sha256,static=INVENTORY,
                compiler=pin.COMPILER,helper=CHILD,runner=child.RUNNER,entry=child.TARGET,
                native_bytes=child.PAGE,wall_seconds=TIMEOUT,cpu_seconds=child.CPU,address_space=child.MEMORY,
                guard_pages=16,read_only_inputs=4,result=result,kind=args.kind,
                user_target_loaded=False,whole_310_approved=False)

if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
