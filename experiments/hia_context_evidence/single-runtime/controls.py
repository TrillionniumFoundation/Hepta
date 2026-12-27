"""Local tests on artificial inputs only. No server, job or SSH is started."""
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
r=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"count.py")).items() if not k.startswith("_")})
wire,sha=r.canon,r.sha


def store(p,doc):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_bytes(doc if type(doc) is bytes else wire(doc))


def params(i,name,args):
    return dict(jsonrpc="2.0",id=i,method="tools/call",params=dict(name=name,arguments=args))


def result(req,body,*,error=False):
    reply=dict(jsonrpc="2.0",id=req["id"])
    if error:
        reply["error"]=body
    else:
        reply["result"]={"isError":False,"structuredContent":body,
                         "content":[{"type":"text","text":wire(body).decode()}]}
    return dict(request=req,response=reply)


def build(root,cancel,width=16,abrupt=False):
    local=root/"observation"
    n=width-4 if cancel else width
    pins={"worker_sha256":"a"*64,"catalog_sha256":"b"*64,"backend_sha256":"c"*64}
    raw=wire({"installation":pins,"padding":"A"*4500})
    ref={"id":"test-reference","sha256":sha(raw)}
    profile="d"*64
    cversion=r.CONTRACT
    def readparams(i,size):
        return params(i,"hia_read",dict(artifact=ref,catalog_sha256=pins["catalog_sha256"],max_bytes=size))
    def terminal(size):
        page=dict(artifact=ref,encoding="utf8",content=raw[:size].decode(),
                  next_cursor=r.cursor(ref,size) if size<len(raw) else None)
        return dict(status="completed",contract_version=cversion,request_id="test",result=page)
    def inventory(i,ids):
        return result(params(i,"process_list",{"host":"loopback"}),
                      dict(inventory_complete=True,jobs=[dict(id=x) for x in ids]))
    start=7
    intents=[readparams(start+i,573+i*101) for i in range(width)]
    events=[dict(event="before_send",request=f) for f in intents]
    zero=[result(readparams(5,65536),terminal(65536)),inventory(6,[f"1-a-{n:x}"])]
    one=[]
    jobs=[]
    for req in intents[n:]:
        events.append(dict(event="cancel",id=req["id"]))
    for req in intents[n:]:
        events.append(dict(event="cancelled_at_admission",id=req["id"]))
        zero.append(result(req,dict(code=-32603,message="HIA dispatch cancelled while awaiting admission",
                          data=dict(code="HIA_OWNER_UNAVAILABLE",tool="hia_read")),error=True))
    resume=[]
    for i,req in enumerate([*intents[:n],readparams(5,65536)]):
        jid=f"1-a-{i:x}"
        jobs.append(jid)
        folder=root/"owner-state/jobs"/jid
        spec=req["params"]["arguments"]
        worker=dict(schema="hia-agent-worker-request-v1",tool="hia_read",catalog_sha256=pins["catalog_sha256"],
                    arguments=spec,profile_sha256=profile)
        key=sha(wire(worker))
        pending=dict(status="accepted",request_id="hia_"+key,contract_version=cversion,
                     operation=dict(host="loopback",job_id=jid,request_sha256=key))
        final=terminal(spec["max_bytes"])
        if i<n:
            zero.append(result(req,pending))
            events.append(dict(event="received",id=req["id"],reply=pending))
            resume.append(dict(event="resume_original",id=req["id"],reply=final))
            one.append(result({**req,"id":10+i},final))
        worker["request_sha256"]=key
        stdin=wire(worker)+b"\n"
        store(folder/"stdin.bin",stdin)
        binding=dict(args=[],cpu_quota_percent=100,cwd="dummy",
                     env={"HIA_TRANSPORT_ARGUMENTS_SHA256":sha(wire(spec))},executable="dummy",
                     memory_max_bytes=1073741824,nice=0,timeout_seconds=120)
        identity=dict(job_id=jid,launch_nonce=f"{i:032x}")
        meta=dict(terminal_publication_protocol=1,**identity)
        body=dict(unit="unit-"+jid,request_digest=sha(wire(dict(**binding,stdin=stdin.decode(),host="loopback"))))
        path="dummy/"+jid
        store(folder/"request.json",dict(job_dir=path,**body,**binding,**meta))
        control=dict(id=jid,host="loopback",launch_state="launched",remote_job_dir=path,**body,
                     idempotency_key="hia-agent-"+sha(wire(dict(tool="hia_read",readonly_request_sha256=key))))
        store(root/"controller-state/jobs"/(jid+".json"),control)
        for name in ["owner-intent.json","started.json"]:
            store(folder/name,dict(at_unix_ms=i,**identity))
        output=wire(dict(tool="hia_read",schema="hia-agent-worker-report-v1",complete=True,
                         request_sha256=key,profile_sha256=profile,response=final,**pins))+b"\n"
        store(folder/"stdout.log",output)
        store(folder/"stderr.log",b"")
        ended=wire(dict(exit_code=0,cancelled=False,timed_out=False,at_unix_ms=i+6,
                        output_complete=True,output_durable=True,log_errors=dict(stdout=None,stderr=None),
                        log_synced=dict(stdout=True,stderr=True),log_truncated=dict(stdout=False,stderr=False),
                        log_bytes=dict(stdout=dict(seen=len(output),stored=len(output)),stderr=dict(seen=0,stored=0)),
                        **meta))
        store(folder/"exit.json",ended)
        store(folder/"exit.witness.json",dict(exit_sha256=sha(ended),**meta))
    for i,jid in enumerate(jobs):
        request=params(i+100,"process_status",dict(host="loopback",job_id=jid))
        one.append(result(request,dict(job_id=jid,state="succeeded",exit_code=0,terminal_publication_confirmed=True)))
    one.insert(0,inventory(3,jobs))
    one.insert(n+1,inventory(80,jobs))
    store(local/"protocol-0.json",zero)
    store(local/"protocol-1.json",one)
    store(local/"journal.jsonl",b"".join(wire(e)+b"\n" for e in events+resume))
    stats=dict(width=width,initial={"accepted":n},order=list(range(n)))
    if cancel:
        stats.update(notifications=4,refused=4)
    phases=[dict(round=0,exit=-9 if abrupt else 0,bursts=[stats],manifest_bytes=len(raw),manifest_sha256=sha(raw),previous_jobs=1),
            dict(round=1,exit=0,bursts=[dict(additional_observations=n,recovered=n,exact_owner_reports=n,all_slices_equal=True)],
                 previous_jobs=n+1,total_terminal_jobs=n+1,new_owners=0)]
    store(root/"summary.json",dict(status="PASS",head=r.HEAD,runtime=r.NEW if cancel or abrupt else r.OLD,
                                  executed_target=False,cleanup_ok=True,errors=[],phases=phases))


def checks(root):
    build(root,True)
    def check(reason):
        d=r.run(root,"cancel")
        assert d["outcome"]=="INSUFFICIENT" and d["reason"]==reason,(reason,d)
        return reason
    good=r.run(root,"cancel")
    assert good["outcome"]=="CONSISTENT" and good["peak_supervisor_intervals"]==6 and good["explicit_cancellations"]==4,good
    failures=[]
    local=root/"observation"
    job=root/"owner-state/jobs/1-a-0"
    def negative(path,edit,reason):
        raw=path.read_bytes()
        data=r.parse(raw)
        edit(data)
        store(path,data)
        failures.append(check(reason))
        store(path,raw)
    negative(root/"summary.json",lambda d:d["phases"][0]["bursts"][0].update(refused=3),"missing_cancellation_reply")
    negative(local/"protocol-0.json",lambda d:d[2]["response"]["error"].update(message="different"),"cancellation_error")
    negative(local/"protocol-0.json",lambda d:d.pop(2),"protocol_burst_size")
    negative(local/"protocol-1.json",lambda d:d[1]["request"]["params"]["arguments"].update(max_bytes=572),"resumed_input")
    negative(local/"protocol-1.json",lambda d:d[1]["response"]["result"]["structuredContent"].update(request_id="changed"),"two_renderings")
    negative(job/"exit.witness.json",lambda d:d.update(exit_sha256="0"*64),"terminal_witness")
    negative(job/"started.json",lambda d:d.update(launch_nonce="0"*31+"1"),"start_pair")
    negative(job/"request.json",lambda d:d.update(timeout_seconds=119),"request_digest")
    negative(job/"stdin.bin",lambda d:d.update(profile_sha256="0"*64),"worker_stdin")
    negative(job/"stdout.log",lambda d:d.update(complete=False),"worker_report")
    negative(root/"controller-state/jobs/1-a-0.json",lambda d:d.update(idempotency_key="stale"),"controller")
    negative(root/"summary.json",lambda d:d.update(status="HOLD"),"trial_incomplete")
    assert r.run(root,"cancel")==good
    assert r.run(root,"cancel",True)["verified_total_chains"]==13
    journal=local/"journal.jsonl"
    events=[r.parse(row) for row in journal.read_bytes().splitlines()]
    journal.write_bytes(b"".join(wire(e)+b"\n" for e in events if e["event"]!="cancelled_at_admission"))
    protocol=local/"protocol-0.json"
    rows=[row for row in r.read(protocol) if "error" not in row["response"]]
    store(protocol,rows)
    summary=r.read(root/"summary.json")
    summary["phases"][0]["bursts"][0]["refused"]=0
    store(root/"summary.json",summary)
    failures.append(check("missing_cancellation_reply"))
    narrow=r.run(root,"cancel",True)
    assert narrow["outcome"]=="OWNER_EVIDENCE_CONSISTENT" and narrow["verified_total_chains"]==13,narrow
    assert narrow["explicit_cancellations"]==0 and narrow["withdrawals_without_recorded_reply"]==4
    assert narrow["all_withdrawals_explicitly_rejected"] is False
    # Removing an uncancelled tool reply cannot pass under the alternative scope.
    store(protocol,rows[:-1])
    blocked=r.run(root,"cancel",True)
    assert blocked["reason"]=="protocol_burst_size"
    failures.append("missing_uncancelled_reply")
    store(protocol,rows)
    witness=root/"owner-state/jobs/1-a-c/exit.witness.json"
    witness.write_bytes(witness.read_bytes().replace(b'"exit_sha256":"',b'"exit_sha256":"0'))
    blocked=r.run(root,"cancel",True)
    assert blocked["reason"]=="terminal_witness",blocked
    failures.append("setup_witness")
    return failures


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("Use -I -S -B")
    with tempfile.TemporaryDirectory(dir=HERE) as path:
        root=Path(path)
        build(root/"resume",False)
        assert r.run(root/"resume","resume")["outcome"]=="CONSISTENT"
        rejected=checks(root/"cancel")
        for width in (16,32):
            case=root/str(width)
            build(case,False,width,True)
            verdict=r.run(case,f"abrupt-{width}")
            assert verdict["outcome"]=="CONSISTENT" and verdict["verified_owner_chains"]==width,verdict
            assert verdict["initial_process_exit"]==-9 and verdict["second_process_exit"]==0
            assert r.run(case,f"abrupt-{48-width}")["outcome"]=="INSUFFICIENT"
            rejected.append(f"abrupt_wrong_width_{width}")
            stats=r.read(case/"summary.json")
            stats["phases"][0]["exit"]=0
            store(case/"summary.json",stats)
            assert r.run(case,f"abrupt-{width}")["reason"]=="phases"
            rejected.append(f"abrupt_normal_exit_{width}")
    print(json.dumps({"synthetic_only":True,"private_trials_run":0,"offline_positive_cases":6,
                      "negative_controls":rejected},sort_keys=True,indent=2))
