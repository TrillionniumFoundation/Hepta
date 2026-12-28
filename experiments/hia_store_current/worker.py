"""Run the official v4 Worker in fresh processes against two private journals."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fixture import guarded,need,pin,prepare


def child(current,old,build,codec,work,bundle,expected,stats):
    sys.addaudithook(guarded)
    service,store,counts=prepare(current,old,build,codec,work,standalone=False)
    from hepta.hia_agent_worker import main
    original=service.HIAAgentService._hia_artifact

    def interrupted(self,args):
        reply=original(self,args)
        marker=stats.with_suffix(".effect")
        with marker.open("xb") as out:
            out.write(json.dumps(reply,sort_keys=True).encode())
            out.flush()
            os.fsync(out.fileno())
        os._exit(93)

    with patch.object(service,"AgentStore",store):
        if stats.name=="interrupted.stats":
            with patch.object(service.HIAAgentService,"_hia_artifact",interrupted):
                rc=main(flags(work,bundle,expected))
        elif stats.name in ("unknown.stats","unknown-again.stats","changed.stats"):
            with patch.object(service.HIAAgentService,"_hia_artifact",side_effect=AssertionError("effect reissued")):
                rc=main(flags(work,bundle,expected))
        else:
            rc=main(flags(work,bundle,expected))
    stats.write_text(json.dumps(counts,sort_keys=True)+"\n")
    return rc


def flags(work,bundle,expected):
    return ["--state-root",str(work/"state"),"--artifact-root",str(work/"input"),
            "--native-helpers-manifest",str(bundle),"--expected-native-helpers-sha256",expected,
            "--request-json-stdin"]


def snapshot(path):
    return {str(p.relative_to(path)):pin(p) for p in path.rglob("*") if p.is_file()}


def run(mode,current,old,build,codec,work,bundle,expected):
    sys.path.insert(0,str(current))
    from hepta.hia_agent_contract import installation_manifest
    from hepta.hia_agent_store import wire
    identity=installation_manifest()
    need(pin(bundle)==expected,"operator pin")
    root=work/mode
    root.mkdir(mode=0o700,parents=True)
    files=root/"input"
    files.mkdir(mode=0o700)
    state=root/"state"
    trials=[]
    def envelope(tool,args):
        row=dict(schema="hia-agent-worker-request-v1",tool=tool,arguments=args,
                 catalog_sha256=identity["catalog_sha256"],profile_sha256="a"*64)
        row["request_sha256"]=sha256(wire(row)).hexdigest()
        return row

    def invoke(name,body,bad=False):
        target=root/(name+".json")
        report=root/(name+".log")
        check=("1" if expected[0]!="1" else "2")+expected[1:] if bad else expected
        stats=root/(name+".stats")
        if mode=="store":
            cmd=[sys.executable,"-IB",__file__,"child",current,old,build,codec,root,bundle,check,stats]
        else:
            cmd=[sys.executable,"-B","-E","-s","-m","hepta.hia_agent_worker",*flags(root,bundle,check)]
        result=subprocess.run(cmd,cwd=current,input=wire(body),capture_output=True,timeout=150)
        target.write_bytes(result.stdout)
        report.write_bytes(result.stderr)
        counts=json.loads(stats.read_text()) if stats.is_file() else {}
        print(name,result.returncode,len(result.stdout),len(result.stderr),counts,flush=True)
        trials.append(dict(case=name,returncode=result.returncode,output_bytes=len(result.stdout),
                           output_sha256=pin(target),stderr_bytes=len(result.stderr),counts=counts))
        if name=="interrupted":
            need(result.returncode==93 and not result.stdout and not result.stderr and not counts,"interruption")
            marker=stats.with_suffix(".effect")
            trials[-1]["effect_sha256"]=pin(marker)
            return json.loads(marker.read_text())
        if bad:
            need(result.returncode==2 and not result.stdout and result.stderr and not counts,"pin refusal")
            return
        need(result.returncode==0 and not result.stderr,"worker")
        if mode=="store":
            need(counts["opens"]==1 and not counts["native_transport"] and counts["statements"]>0,"Store use")
            need((state/"store/namespace.bin").is_file() and not list(state.glob("state.sqlite3*")),"state")
        else:
            need((state/"state.sqlite3").is_file(),"SQLite")
        row=json.loads(result.stdout)
        need(row["schema"]=="hia-agent-worker-report-v1" and row["complete"] is True and
             row["native_helpers_sha256"]==expected and all(row[k]==body[k] for k in
             ("request_sha256","profile_sha256","catalog_sha256","tool")) and
             all(row[k]==identity[k] for k in ("backend_sha256","worker_sha256")),"terminal report")
        return row["response"]

    describe=envelope("hia_describe",{"section":"manifest"})
    invoke("bad",describe,True)
    need(not state.exists(),"bad pin reached journal")
    first=invoke("describe",describe)
    need(first["status"]=="completed","discovery")
    path=files/"content"
    payload=b"source captured once for a durable Worker request"
    path.write_bytes(payload)
    digest=sha256(payload).hexdigest()
    args=dict(catalog_sha256=identity["catalog_sha256"],request_key="capture",
              artifact_profile=first["result"]["artifact_profiles"][0],
              source=dict(kind="path",path=str(path),expected_sha256=digest,max_bytes=4096))
    body=envelope("hia_artifact",args)
    saved=invoke("capture",body)
    need(saved["status"]=="completed" and saved["result"]["artifact"]["sha256"]==digest
         and (state/"artifacts"/digest).read_bytes()==payload,"capture")
    path.write_bytes(b"modified after commit")
    before=snapshot(state)
    need(invoke("replay",body)==saved and (root/"capture.json").read_bytes()==(root/"replay.json").read_bytes(),"replay")
    if mode=="store":
        need(snapshot(state)==before,"replay changed Store bytes")
    changed=envelope("hia_artifact",dict(args,source={"kind":"utf8","text":"changed request"}))
    conflict=invoke("conflict",changed)
    need(conflict["status"]=="rejected" and conflict["error"]["code"]=="E_HIA_REQUEST_CONFLICT","conflict")
    need(invoke("again",body)==saved,"second replay")
    if mode=="store":
        extra=b"visible artifact before loss of the Worker report"
        problem=envelope("hia_artifact",dict(args,request_key="interrupt",source=dict(kind="utf8",text=extra.decode())))
        effect=invoke("interrupted",problem)
        address=sha256(extra).hexdigest()
        item=state/"artifacts"/address
        need(effect["artifact"]["sha256"]==address and item.read_bytes()==extra,"missing durable effect")
        from hepta.hia_agent_store import digest as record_digest
        sys.addaudithook(guarded)
        _entry,reader,_counts=prepare(current,old,build,codec,root,standalone=False)
        key=record_digest({"tool":"hia_artifact","key":"interrupt"})
        def view():
            journal=reader(state)
            try:
                with journal.transaction():
                    request=journal.db.journal_lookup(key)
                    costs=journal.db.context_costs("unassigned")
                    generation=journal.db.generation
                need(request and request["state"]=="running" and request["response"] is None,"intent")
                return tuple(request),[tuple(r) for r in costs],generation
            finally:
                journal.close()
        original,rows,generation=view()
        before=snapshot(state/"artifacts")
        def cost_only(response):
            nonlocal rows,generation
            request,later,now=view()
            need(request==original and snapshot(state/"artifacts")==before,"original intent or artifact changed")
            need(len(later)==len(rows)+1 and later[:-1]==rows and now==generation+1,"expected one audit write")
            _,context,tool,identifier,elapsed,status,details=later[-1]
            need(context is None and tool=="hia_artifact" and identifier==response["request_id"]
                 and int(elapsed)>=0 and status=="rejected" and json.loads(details)==
                 {"error":response["error"],"replayed":False},"audit row")
            trials[-1]["cost_rows"]=len(later)
            trials[-1]["observed_generation"]=now
            trials[-1]["intent_sha256"]=record_digest(list(request))
            trials[-1]["error"]=response["error"]["code"]
            rows,generation=later,now
        for case in ("unknown","unknown-again"):
            response=invoke(case,problem)
            need(response["status"]=="rejected" and response["error"]["code"]=="E_HIA_REQUEST_UNKNOWN"
                 and response["error"]["retry_action"]=="observe_original","missing uncertainty")
            cost_only(response)
        changed=envelope("hia_artifact",dict(args,request_key="interrupt"))
        conflict=invoke("changed",changed)
        need(conflict["status"]=="rejected" and conflict["error"]["code"]=="E_HIA_REQUEST_CONFLICT","conflict after interruption")
        cost_only(conflict)
        need(item.read_bytes()==extra,"prior effect lost")
    need(pin(bundle)==expected and installation_manifest()==identity,"identity drift")
    record=dict(route=mode,invocations=trials,bundle=expected,payload=digest,fixture=pin(HERE/"fixture.py"),
                observer=pin(Path(__file__)),identical_replay=True,original_input_replaced=True,
                sqlite_used=(mode=="sqlite"),production_activated=False)
    (root/"result.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    mode=sys.argv[1]
    paths=[Path(p).resolve() for p in sys.argv[2:8]]
    if mode=="child":
        sys.exit(child(*paths,sys.argv[8],Path(sys.argv[9])))
    need(mode in ("store","sqlite"),"mode")
    run(mode,*paths,sys.argv[8])
