"""Offline evidence check for duplicate.py. The frozen readback library must be supplied locally."""
import argparse
from collections import Counter
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

LIB="aa74041f8d560d21b59cc3c74a89ff865427b56b52144fb615be509187345899"
DRIVER="db75d6e624e016b4bcfe2d2fd87956b1e427263aabaddcf27b062c88f050ac86"


def readback(path):
    data=sys.stdin.buffer.read(131072) if str(path)=="-" else path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=LIB:
        raise ValueError("readback_digest")
    scope={"__name__":"_readback"}
    exec(compile(data,"<frozen-readback>","exec"),scope)
    return SimpleNamespace(**{k:v for k,v in scope.items() if not k.startswith("_")})


def check(p,r,out):
    need,wire=r.need,r.canon
    report,folder,events,_,_,controller,owners=r.overview(p,out)
    need(report.get("status")=="PASS","trial_incomplete")
    need(report["head"]==r.HEAD and report["runtime"]==r.NEW and report["executed_target"] is False
         and report["cleanup_ok"] is True and report["errors"]==[],"source_pair")
    a,b=report["phases"]
    need((a["round"],b["round"],a["exit"],b["exit"])==(0,1,-9,0),"exit_pair")
    initial,=a["bursts"]
    resumed,=b["bursts"]
    zero,zsha=r.protocol(folder/"protocol-0.json")
    one,osha=r.protocol(folder/"protocol-1.json")
    out["protocol_sha256"]=[zsha,osha]
    # The preparatory calls and application calls are separated by process_list.
    boundary,=[i for i,q in enumerate(zero) if r.name(q)=="process_list"]
    previous=r.inventory(zero[boundary])
    setup=zero[:boundary]
    first=zero[boundary+1:]
    need(all(r.name(q) in ("hia_describe","hia_read") for q in setup) and
         len(first)==17 and all(r.name(q)=="hia_read" for q in first),"first_phase")
    frames=[e["request"] for e in events[:16]]
    need([e["event"] for e in events[:17]]==["before_send"]*16+["burst_written"] and
         events[16]["width"]==16,"write_boundary")
    base=frames[0]["id"]
    need(base==zero[boundary][0]["id"]+1,"first_id")
    ref=frames[0]["params"]["arguments"]["artifact"]
    content=r.manifest(setup,ref)
    installation=r.parse(content)["installation"]
    need(a["manifest_sha256"]==ref["sha256"] and a["manifest_bytes"]==len(content),"manifest_summary")
    params=dict(name="hia_read",arguments=dict(max_bytes=573,artifact=ref,
                catalog_sha256=installation["catalog_sha256"]))
    def frame(i):
        return dict(jsonrpc="2.0",method="tools/call",id=i,params=params)
    need(wire(frames)==wire([frame(i) for i in range(base,base+16)]) and
         all(wire(q[0]["params"])!=wire(params) for q in setup),"identical_intents")
    handle=None
    terminal=None
    total=Counter()
    def observe(value):
        nonlocal handle,terminal
        status=value["status"]
        if status=="accepted":
            pair=r.identity(value)
            need(handle is None or handle==pair,"changed_handle")
            handle=pair
        else:
            need(status=="completed","failed_observation")
            need(r.page(value["result"],ref)==content[:573] and
                 value["result"]["next_cursor"]==r.cursor(ref,573),"prefix")
            need(terminal is None or wire(terminal)==wire(value),"changed_terminal")
            terminal=value
        total[status]+=1
        return status
    offset=17
    order=[]
    counts=Counter()
    probe=None
    anchor=None
    for req,resp in first:
        i=req["id"]
        need(base<=i<=base+16 and wire(req)==wire(frame(i)),"first_params")
        stage="after_accept" if i==base+16 else "burst"
        need(stage=="burst" or anchor is not None,"premature_probe")
        value=r.unbox(resp["result"],True)
        need(wire(events[offset])==wire(dict(event="received",id=i,stage=stage,reply=value)),
             "first_response")
        offset+=1
        status=observe(value)
        if stage=="burst":
            counts[status]+=1
            order.append(i-base)
        else:
            probe=status
        if status=="accepted" and anchor is None:
            anchor=i
            expected=[dict(event="after_accept_send",request=frame(base+16)),
                      dict(event="after_accept_written",id=base+16)]
            need(wire(events[offset:offset+2])==wire(expected),"admission_boundary")
            offset+=2
    need(anchor is not None and sorted(order)==list(range(16)) and probe is not None,"no_accepted_probe")
    need(initial["width"]==16 and initial["order"]==order and initial["initial"]==dict(counts) and
         initial["after_accept"]==probe and initial["initial_terminal_reports"]==total["completed"]
         and initial["original_owners"]==1,"initial_summary")
    out.update(initial_accepted=counts["accepted"],initial_completed=counts["completed"],
               after_accept=probe,initial_terminal_reports=total["completed"])
    jid,key=handle
    before,after=[r.inventory(q) for q in one if r.name(q)=="process_list"]
    need(jid not in previous and before==previous|{jid} and after==before==owners==
         {q["id"] for q in controller} and len(controller)==len(after),"owner_inventory")
    need(all(q.is_dir() and r.JOB.fullmatch(q.name) for q in r.objects(p/"owner-state/jobs")),"owner_layout")
    need(a["previous_jobs"]==len(previous) and b["previous_jobs"]==b["total_terminal_jobs"]==len(after)
         and b["new_owners"]==0,"inventory_summary")
    observations=events[offset:]
    n=len(observations)
    need(n>=2 and [r.name(q) for q in one]==["process_list"]+["hia_read"]*n+["process_list"]+
         ["process_status"]*len(after),"second_phase")
    for i,((req,resp),event) in enumerate(zip(one[1:n+1],observations,strict=True)):
        need(wire(req)==wire(frame(one[0][0]["id"]+i+1)),"resumed_params")
        value=r.unbox(resp["result"],True)
        stage="after_completed" if i==n-1 else "resume"
        need(wire(event)==wire(dict(event="resume_original",id=anchor,stage=stage,reply=value)),
             "resume_binding")
        status=observe(value)
        need(status==("completed" if i>=n-2 else "accepted"),"terminal_probe")
    need(resumed["all_slices_equal"] is True and resumed["additional_observations"]==n and
         resumed["exact_owner_reports"]==resumed["recovered"]==1 and
         resumed["after_completed"]=="completed","terminal_summary")
    seen=set()
    for req,response in one[2+n:]:
        job=req["params"]["arguments"]["job_id"]
        value=r.unbox(response["result"])
        need(job==value["job_id"] and value["state"]=="succeeded" and value["exit_code"]==0
             and value["terminal_publication_confirmed"] is True,"terminal_status")
        seen.add(job)
    need(seen==after,"status_inventory")
    _,_,profile=r.verify_job(p,jid,frames[0],(jid,key),terminal,installation)
    # Reconcile every other retained owner with a completed discovery call.
    known=set()
    for other in previous:
        w=r.read(p/"owner-state/jobs"/other/"stdin.bin")
        q=dict(name=w["tool"],arguments=w["arguments"])
        matched=[(req,r.unbox(resp["result"],True)) for req,resp in setup
                 if wire(req["params"])==wire(q)]
        done=[(req,body) for req,body in matched if body["status"]=="completed"]
        need(done and wire(q) not in known,"setup_match")
        req,body=done[0]
        known.add(wire(q))
        for _,v in matched:
            need(wire(v)==wire(body) or r.identity(v)==(other,w["request_sha256"]),"setup_response")
        _,_,tag=r.verify_job(p,other,req,(other,w["request_sha256"]),body,installation)
        need(tag==profile,"setup_profile")
    need(known=={wire(req["params"]) for req,_ in setup},"setup_coverage")
    owners_for_read=sum(wire(r.read(p/"owner-state/jobs"/j/"stdin.bin")["arguments"])==
                        wire(params["arguments"]) for j in owners)
    need(owners_for_read==1 and len({q["idempotency_key"] for q in controller})==len(controller),
         "duplicate_owner")
    out.update(width=16,distinct_argument_sets=1,matching_owner_inputs=owners_for_read,
               initial_process_exit=a["exit"],second_process_exit=b["exit"],
               accepted_events=total["accepted"],completed_events=total["completed"],
               distinct_accepted_handles=1,distinct_terminal_responses=1,after_completed="completed",
               resume_calls=n-1,post_terminal_probes=1,total_identical_calls=17+n,
               jobs_added_in_observed_resume_interval=len(after-before),
               verified_setup_chains=len(known),verified_work_chains=1,verified_total_chains=len(after),
               observed_terminal_before_restart=out["initial_terminal_reports"]>0,
               owner_running_at_kill_proven=False)


def run(p,r):
    out=dict(schema="hia.duplicate-readback.v1",outcome="INSUFFICIENT",readback_sha256=LIB,
             expected_driver_sha256=DRIVER)
    try:
        check(p.resolve(strict=True),r,out)
        out["outcome"]="CONSISTENT"
    except r.Refusal as exc:
        out["reason"]=str(exc)
    except (ValueError,TypeError,KeyError,OSError,IndexError,OverflowError,RecursionError,AttributeError,RuntimeError):
        out["reason"]="incomplete_or_invalid_input"
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("trial",type=Path)
    parser.add_argument("--readback",type=Path,default=Path("count.py"),help="Frozen count.py or - for stdin")
    args=parser.parse_args()
    try:
        result=run(args.trial,readback(args.readback))
    except (OSError,ValueError):
        result={"outcome":"INSUFFICIENT","reason":"frozen_readback_unavailable"}
    print(json.dumps(result,indent=2,sort_keys=True))
    raise SystemExit(0 if result["outcome"]=="CONSISTENT" else 2)
