"""Read-only reconciliation of a stopped single-runtime trial. Prints no raw frames or host paths."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HEAD = "0785eef9cebb818efdf88cfb31617acaeb839466"
OLD = "4e06bbf87b0c0e60774dc7000ac718d7de921458"
NEW = "4e06bbf87b0c0e60774dc7000ac718d7de921458"
CONTRACT = "hepta.hia.agent-native.v1"
JOB = re.compile(r"[0-9a-f]{1,32}-[0-9a-f]{1,16}-[0-9a-f]{1,16}")
HEX = re.compile(r"[0-9a-f]{64}")


class Refusal(ValueError):
    pass


def need(condition, label):
    if not condition:
        raise Refusal(label)


def canon(doc):
    return json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",",":"), sort_keys=True).encode()


def sha(data):
    return sha256(data).hexdigest()


def raw(p,cap=128*1024*1024):
    need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_size<=cap,"file")
    data=p.read_bytes()
    need(len(data)<=cap,"file")
    return data


def parse(data):
    def unique(items):
        value=dict(items)
        need(len(value)==len(items),"duplicate_key")
        return value
    value=json.loads(data, object_pairs_hook=unique)
    canon(value)
    return value


def read(p):
    return parse(raw(p))


def objects(p):
    need(p==p.resolve(strict=True) and p.is_dir(),"directory")
    return list(p.iterdir())


def unbox(result, typed=False):
    need(result.get("isError") is not True,"tool_failure")
    doc=result.get("structuredContent")
    if doc is None or typed:
        item,=result["content"]
        need(item["type"]=="text","text")
        text=parse(item["text"])
        if doc is not None:
            need(canon(text)==canon(doc),"two_renderings")
        doc=text
    need(type(doc) is dict,"response_type")
    if typed:
        need(doc["contract_version"]==CONTRACT,"contract")
    return doc


def identity(response):
    op=response["operation"]
    key=op["request_sha256"]
    jid=op["job_id"]
    need(response["status"]=="accepted" and response["request_id"]=="hia_"+key and
         response["contract_version"]==CONTRACT and op["host"]=="loopback" and
         JOB.fullmatch(jid) and HEX.fullmatch(key),"accepted_handle")
    return jid,key


def page(doc,ref):
    need(doc["artifact"]==ref and doc["encoding"] in ("utf8","base64"),"artifact")
    return (doc["content"].encode() if doc["encoding"]=="utf8"
            else base64.b64decode(doc["content"],validate=True))


def cursor(ref,end):
    return "page-"+sha(canon({"artifact":ref,"offset":end}))


def protocol(path):
    data=raw(path)
    rows=parse(data)
    seen=set()
    calls=[]
    for pair in rows:
        request,response=pair["request"],pair["response"]
        if "id" not in response and response.get("method","").startswith("notifications/"):
            continue
        ident=request["id"]
        need(type(ident) is int and type(response["id"]) is int and response["id"]==ident and
             request["jsonrpc"]==response["jsonrpc"]=="2.0" and ident not in seen,"frame_binding")
        seen.add(ident)
        if request["method"]=="tools/call":
            calls.append((request,response))
    return calls,sha(data)


def name(call):
    return call[0]["params"]["name"]


def inventory(pair):
    body=unbox(pair[1]["result"])
    ids=[item["id"] for item in body["jobs"]]
    need(body["inventory_complete"] is True and len(set(ids))==len(ids) and
         all(JOB.fullmatch(x) for x in ids),"inventory")
    return set(ids)


def manifest(calls,ref):
    chunks={}
    for frame,response in calls:
        if frame["params"]["name"]!="hia_read":
            continue
        args=frame["params"]["arguments"]
        if args["artifact"]!=ref or args["max_bytes"]!=65536:
            continue
        domain=unbox(response["result"],True)
        if domain["status"]!="completed":
            continue
        q=domain["result"]
        key=args.get("cursor")
        item=(page(q,ref),q["next_cursor"])
        need(chunks.get(key,item)==item,"manifest_repeat")
        chunks[key]=item
    output=bytearray()
    key=None
    while True:
        data,key=chunks.pop(key)
        output.extend(data)
        need(len(output)<=8*1024*1024,"manifest_limit")
        if key is None:
            break
        need(key==cursor(ref,len(output)),"manifest_cursor")
    need(not chunks and len(output)>4096 and sha(output)==ref["sha256"],"manifest_digest")
    return bytes(output)


def verify_job(p,jid,request,handle,completed,installation):
    need(JOB.fullmatch(jid),"job_id")
    ctrl=read(p/"controller-state/jobs"/(jid+".json"))
    folder=p/"owner-state/jobs"/jid
    q=read(folder/"request.json")
    stdin=raw(folder/"stdin.bin",524288)
    worker=parse(stdin)
    params=request["params"]["arguments"]
    tool=request["params"]["name"]
    need(tool in ("hia_read","hia_describe") and "observation_key" not in params and "request_key" not in params,
         "readonly_tool")
    expected=dict(schema="hia-agent-worker-request-v1",tool=tool,arguments=params,
                  catalog_sha256=installation["catalog_sha256"],profile_sha256=worker["profile_sha256"])
    key=sha(canon(expected))
    need(HEX.fullmatch(worker["profile_sha256"]) and handle==(jid,key) and
         stdin==canon({**expected,"request_sha256":key})+b"\n","worker_stdin")
    owner_key="hia-agent-"+sha(canon(dict(tool=tool,readonly_request_sha256=key)))
    need(ctrl["id"]==q["job_id"]==jid and ctrl["host"]=="loopback" and ctrl["idempotency_key"]==owner_key
         and ctrl["unit"]==q["unit"] and ctrl["remote_job_dir"]==q["job_dir"] and
         ctrl["launch_state"]=="launched","controller")
    fields=("args","cpu_quota_percent","cwd","env","executable","memory_max_bytes","nice","timeout_seconds")
    binding={k:q[k] for k in fields}
    binding.update(stdin=stdin.decode(),host=ctrl["host"])
    need(sha(canon(binding))==ctrl["request_digest"]==q["request_digest"] and
         q["env"]["HIA_TRANSPORT_ARGUMENTS_SHA256"]==sha(canon(params)),"request_digest")
    start=read(folder/"started.json")
    need(start==read(folder/"owner-intent.json"),"start_pair")
    exit_bytes=raw(folder/"exit.json",65536)
    exit_doc=parse(exit_bytes)
    witness=read(folder/"exit.witness.json")
    nonce=q["launch_nonce"]
    need(re.fullmatch("[0-9a-f]{32}",nonce) and
         all(x["job_id"]==jid and x["launch_nonce"]==nonce for x in [start,exit_doc,witness]) and
         all(type(x["terminal_publication_protocol"]) is int and x["terminal_publication_protocol"]==1
             for x in [q,exit_doc,witness]) and witness["exit_sha256"]==sha(exit_bytes),"terminal_witness")
    need(type(exit_doc["exit_code"]) is int and exit_doc["exit_code"]==0 and
         exit_doc["timed_out"] is False and exit_doc["cancelled"] is False and
         exit_doc["output_complete"] is True and exit_doc["output_durable"] is True and
         exit_doc.get("effect_outcome")!="unknown","terminal_state")
    logs={}
    for stream in ("stdout","stderr"):
        data=raw(folder/(stream+".log"),524288)
        need(exit_doc["log_errors"][stream] is None and exit_doc["log_synced"][stream] is True and
             exit_doc["log_truncated"][stream] is False and exit_doc["log_bytes"][stream]==dict(seen=len(data),stored=len(data)),"streams")
        logs[stream]=data
    report=parse(logs["stdout"])
    need(report["schema"]=="hia-agent-worker-report-v1" and report["complete"] is True and
         report["tool"]==tool and all(report[k]==worker[k] for k in
            ("request_sha256","profile_sha256","catalog_sha256")) and
         all(report[k]==installation[k] for k in ("worker_sha256","backend_sha256","catalog_sha256"))
         and canon(report["response"])==canon(completed),"worker_report")
    begin,end=start["at_unix_ms"],exit_doc["at_unix_ms"]
    need(type(begin) is int and type(end) is int and end>=begin,"clock")
    return begin,end,worker["profile_sha256"]


def overview(p,out):
    local=p/"observation"
    summary=raw(p/"summary.json")
    report=parse(summary)
    journal=raw(local/"journal.jsonl")
    events=[r for r in map(parse,journal.splitlines()) if "event" in r]
    names=("before_send","cancel","cancelled_at_admission","cancelled_but_delivered","received","resume_original")
    out.update(summary_sha256=sha(summary),journal_sha256=sha(journal),
               events={k:sum(e["event"]==k for e in events) for k in names})
    intents={e["request"]["id"]:e["request"] for e in events if e["event"]=="before_send"}
    cancelled={e["id"] for e in events if e["event"]=="cancel"}
    need(cancelled<=set(intents) and len(intents)==out["events"]["before_send"] and
         len(cancelled)==out["events"]["cancel"],"event_ids")
    targets={canon(intents[x]["params"]["arguments"]) for x in cancelled}
    owners=objects(p/"owner-state/jobs")
    controller=[read(i) for i in objects(p/"controller-state/jobs") if i.suffix==".json"]
    owner_ids=set()
    observed=0
    for folder in owners:
        if not folder.is_dir() or not JOB.fullmatch(folder.name):
            continue
        owner_ids.add(folder.name)
        if (folder/"stdin.bin").is_file():
            w=parse(raw(folder/"stdin.bin",524288))
            observed+=int(w["tool"]=="hia_read" and canon(w["arguments"]) in targets)
    out.update(controller_records=len(controller),owner_directories=len(owner_ids),
               withdrawn_matching_owner_inputs=observed)
    return report,local,events,intents,cancelled,controller,owner_ids


def reconcile(p,mode,out,owner_evidence):
    report,local,events,intents,cancelled,controller,owner_ids=overview(p,out)
    c=out["events"]
    if report.get("status")!="PASS":
        raise Refusal("trial_incomplete")
    abrupt=mode in ("abrupt-16","abrupt-32")
    width=32 if mode=="abrupt-32" else 16
    runtime=NEW if abrupt else {"resume":OLD,"cancel":NEW,"cancel-old":OLD}[mode]
    need(report["head"]==HEAD and report["runtime"]==runtime
         and report["executed_target"] is False and report["errors"]==[] and report["cleanup_ok"] is True,
         "trial_identity")
    first,second=report["phases"]
    initial,=first["bursts"]
    recovered,=second["bursts"]
    need((first["round"],second["round"],first["exit"],second["exit"])==(0,1,-9 if abrupt else 0,0),"phases")
    count=4 if mode in ("cancel","cancel-old") else 0
    need(c["before_send"]==initial["width"]==width and c["cancel"]==count and
         c["cancelled_but_delivered"]==0 and c["received"]==width-count,"journal_counts")
    ids=list(intents)
    need(ids==list(range(ids[0],ids[0]+width)) and cancelled==set(ids[width-count:]),"burst_ids")
    need([e["event"] for e in events[:width+count]]==["before_send"]*width+["cancel"]*count,"burst_order")
    explicit={e["id"] for e in events if e["event"]=="cancelled_at_admission"}
    missing=cancelled-explicit
    need(explicit<=cancelled and len(explicit)==c["cancelled_at_admission"]==initial.get("refused",0)
         and initial.get("notifications",0)==count,"missing_cancellation_reply")
    out.update(journal_explicit_cancellations=len(explicit),withdrawals_without_recorded_reply=len(missing))
    need(not missing or owner_evidence and mode=="cancel","missing_cancellation_reply")
    need(out["withdrawn_matching_owner_inputs"]==0,"withdrawn_owner_input")
    replies={e["id"]:e["reply"] for e in events if e["event"]=="received"}
    need(set(replies)==set(ids)-cancelled and initial["initial"]=={"accepted":width-count} and
         initial["order"]==[i-min(ids) for i in replies],"accepted_ids")
    handles={i:identity(v) for i,v in replies.items()}
    kept={v[0] for v in handles.values()}
    need(len(kept)==len(set(v[1] for v in handles.values()))==width-count,"duplicate_handle")
    zero,h0=protocol(local/"protocol-0.json")
    one,h1=protocol(local/"protocol-1.json")
    out["protocol_sha256"]=[h0,h1]
    rows=[q for q in zero if q[0]["id"] in intents]
    need(len(rows)==width-len(missing) and {frame["id"] for frame,_ in rows}==set(ids)-missing,
         "protocol_burst_size")
    for frame,response in rows:
        i=frame["id"]
        need(canon(frame)==canon(intents[i]),"protocol_intent")
        if i in cancelled:
            e=response["error"]
            need("result" not in response and e["code"]==-32603 and
                 "cancelled while awaiting admission" in e["message"] and
                 e["data"]["code"]=="HIA_OWNER_UNAVAILABLE" and e["data"]["tool"]=="hia_read",
                 "cancellation_error")
        else:
            need(canon(unbox(response["result"],True))==canon(replies[i]),"initial_response")
    out.update(explicit_cancellations=len(explicit),all_withdrawals_explicitly_rejected=not missing if count else None)
    ref=intents[ids[0]]["params"]["arguments"]["artifact"]
    content=manifest(zero,ref)
    installation=parse(content)["installation"]
    need(first["manifest_sha256"]==ref["sha256"] and first["manifest_bytes"]==len(content),"manifest_summary")
    expected={}
    for j,i in enumerate(ids):
        args=dict(artifact=ref,max_bytes=573+101*j,catalog_sha256=installation["catalog_sha256"])
        need(intents[i]=={"jsonrpc":"2.0","id":i,"method":"tools/call",
                          "params":dict(name="hia_read",arguments=args)},"page_plan")
        expected[i]=args
    previous,=[inventory(q) for q in zero if name(q)=="process_list"]
    before,after=[inventory(q) for q in one if name(q)=="process_list"]
    need(not kept.intersection(previous) and before==previous|kept and before==after and
         after==owner_ids=={r["id"] for r in controller} and len(controller)==len(after),"inventory_set")
    need(first["previous_jobs"]==len(previous) and second["previous_jobs"]==len(before) and
         second["total_terminal_jobs"]==len(after) and second["new_owners"]==0,"inventory_totals")
    status=[q for q in one if name(q)=="process_status"]
    seen=set()
    for request,response in status:
        jid=request["params"]["arguments"]["job_id"]
        value=unbox(response["result"])
        need(value["job_id"]==jid and jid not in seen and value["terminal_publication_confirmed"] is True and
             value["state"]=="succeeded" and value["exit_code"]==0,"terminal_status")
        seen.add(jid)
    need(seen==after,"missing_status")
    sequence=[q for q in one if name(q)=="hia_read"]
    resumed=[e for e in events if e["event"]=="resume_original"]
    need(len(sequence)==len(resumed)==recovered["additional_observations"],"resume_count")
    complete={}
    for (frame,reply),event in zip(sequence,resumed,strict=True):
        i=event["id"]
        need(i in handles and i not in complete and canon(frame["params"])==canon(intents[i]["params"]),
             "resumed_input")
        body=unbox(reply["result"],True)
        need(canon(body)==canon(event["reply"]),"resumed_reply")
        if body["status"]=="accepted":
            need(identity(body)==handles[i],"changed_handle")
            continue
        need(body["status"]=="completed","resume_nonterminal")
        size=expected[i]["max_bytes"]
        need(page(body["result"],ref)==content[:size] and
             body["result"]["next_cursor"]==cursor(ref,size),"slice_or_cursor")
        complete[i]=body
    need(set(complete)==set(handles) and len(complete)==recovered["recovered"]==recovered["exact_owner_reports"]
         and recovered["all_slices_equal"] is True,"missing_recovery")
    out.update(accepted_handles=len(handles),completed_prefixes=len(complete),post_restart_observations=len(sequence),
               max_prefix_bytes=max(expected[i]["max_bytes"] for i in complete),
               manifest_bytes=len(content),initial_jobs=len(previous),final_jobs=len(after),
               jobs_added_in_observed_resume_interval=len(after-before))
    timeline=[]
    profiles=set()
    for i,handle in handles.items():
        begin,end,profile=verify_job(p,handle[0],intents[i],handle,complete[i],installation)
        profiles.add(profile)
        if end>begin:
            timeline.extend([(begin,1),(end,-1)])
    need(len(profiles)==1,"mixed_profiles")
    profile,=profiles
    if owner_evidence:
        need(mode=="cancel","owner_scope")
        need(all(name(pair) in ("hia_describe","hia_read","process_list") for pair in zero) and
             all(name(pair) in ("hia_read","process_list","process_status") for pair in one),"unexpected_tools")
        need(all(JOB.fullmatch(f.name) and f.is_dir() for f in objects(p/"owner-state/jobs")),"owner_layout")
        setup=[(frame,response) for frame,response in zero if frame["id"]<min(ids)
               and frame["params"]["name"] in ("hia_describe","hia_read")]
        seen_setup=set()
        for jid in previous:
            w=read(p/"owner-state/jobs"/jid/"stdin.bin")
            q={"name":w["tool"],"arguments":w["arguments"]}
            matches=[(req,unbox(resp["result"],True)) for req,resp in setup if req["params"]==q]
            successful=[(req,body) for req,body in matches if body["status"]=="completed"]
            need(successful and canon(q) not in seen_setup,"unmatched_setup_request")
            seen_setup.add(canon(q))
            req,body=successful[0]
            for _,other in matches:
                need(canon(other)==canon(body) or identity(other)==(jid,w["request_sha256"]),"setup_reply")
            _,_,stamp=verify_job(p,jid,req,(jid,w["request_sha256"]),body,installation)
            need(stamp==profile,"setup_profile")
        need(seen_setup=={canon(req["params"]) for req,_ in setup},"incomplete_setup")
        out.update(verified_setup_chains=len(seen_setup),verified_total_chains=len(kept)+len(seen_setup))
    all_keys={row["idempotency_key"] for row in controller}
    for i in cancelled:
        key=sha(canon(dict(schema="hia-agent-worker-request-v1",tool="hia_read",arguments=expected[i],
                           profile_sha256=profile,catalog_sha256=installation["catalog_sha256"])))
        need("hia-agent-"+sha(canon(dict(tool="hia_read",readonly_request_sha256=key))) not in all_keys,
             "withdrawn_controller_key")
    active=peak=0
    for _,delta in sorted(timeline):
        active+=delta
        peak=max(peak,active)
    out.update(verified_owner_chains=len(handles),withdrawn_matching_controller_keys=0,
               measured_supervisor_intervals=len(timeline)//2,peak_supervisor_intervals=peak,
               ssh_peak_measured=False,process_crash_tested=abrupt,
               initial_process_exit=first["exit"],second_process_exit=second["exit"],width=width)


def run(p,mode,owner_evidence=False):
    out={"schema":"hia.dispatch-readback.v1","outcome":"INSUFFICIENT","mode":mode}
    try:
        reconcile(p.resolve(strict=True),mode,out,owner_evidence)
        out["outcome"]="OWNER_EVIDENCE_CONSISTENT" if owner_evidence else "CONSISTENT"
    except Refusal as exc:
        out["reason"]=str(exc)
    except (ValueError,TypeError,KeyError,OSError,IndexError,OverflowError,RecursionError,AttributeError,RuntimeError):
        out["reason"]="incomplete_or_invalid_input"
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("mode",choices=["resume","cancel","cancel-old","abrupt-16","abrupt-32"])
    parser.add_argument("trial",type=Path,help="Stopped private single-N directory")
    parser.add_argument("--owner-evidence",action="store_true",
                        help="cancel mode only. Check all job chains independently of missing withdrawal replies.")
    args=parser.parse_args()
    result=run(args.trial,args.mode,args.owner_evidence)
    print(json.dumps(result,indent=2,sort_keys=True))
    raise SystemExit(0 if result["outcome"] in ("CONSISTENT","OWNER_EVIDENCE_CONSISTENT") else 2)
