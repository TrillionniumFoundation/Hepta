#!/usr/bin/env python3
"""Static transcript audit and direct Safe Core recheck. No Worker, linker or executable mapping."""
import argparse
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from demo import Worker, discover, run, read_objects, require, wire, digest, text_size


def audit(summary, calls, catalog):
    from jsonschema import Draft202012Validator
    installed=summary["installation"]
    expected=sha256(catalog).hexdigest()
    require(installed["catalog_sha256"]==expected,"wrong Runtime catalog")
    schemas={t["name"]:t for t in json.loads(catalog)["tools"]}
    allowed={"hia_describe","hia_read","hia_context","hia_artifact","hia_inspect",
             "hia_candidate","hia_verify","hia_emit"}
    require(len(calls)==summary["calls"] and calls[0]["request"]["tool"]=="hia_describe"
            and calls[0]["request"]["arguments"]=={"section":"manifest"},"missing initial discovery")
    require(summary["mcp"] is False and summary["target_executed"] is False
            and summary["adopted"] is False and not summary["net_benefit_proved"],"changed scope")
    active=None
    assets={}
    programs=set()
    receipts={}
    builds={}
    checked=set()
    seen=set()
    counts=Counter()
    denials=[]
    core_proofs={}
    ctx=[]
    profile=calls[0]["request"]["profile_sha256"]
    for item in calls:
        req,rep=item["request"],item["report"]
        name,args=req["tool"],req["arguments"]
        require(name in allowed and req["schema"]=="hia-agent-worker-request-v1"
                and req["catalog_sha256"]==expected and req["profile_sha256"]==profile, "wrong call")
        counts[name]+=1
        require(digest({k:v for k,v in req.items() if k!="request_sha256"})==req["request_sha256"],
                "Worker request hash")
        response=rep["response"]
        require(wire(rep)==wire(dict(schema="hia-agent-worker-report-v1",tool=name,
                request_sha256=req["request_sha256"],profile_sha256=profile,complete=True,
                response=response,**installed)), "Worker report binding")
        Draft202012Validator(schemas[name]["inputSchema"]).validate(args)
        Draft202012Validator(schemas[name]["outputSchema"]).validate(response)
        if "request_key" in args:
            require(args["request_key"] not in seen,"unexpected replay")
            seen.add(args["request_key"])
        if "context" in args:
            require(args["context"]==ctx[-1], "context drift")
        if response["status"]=="rejected":
            denials.append([name,response["error"]["code"]])
            continue
        require(response["status"]=="completed", "unresolved response")
        value=response["result"]
        if name=="hia_read":
            ref=args["artifact"]
            require(value["artifact"]==ref,"wrong page reference")
            if active is None:
                active=(ref,None,bytearray())
            current,cursor,block=active
            require(args.get("cursor")==cursor and ref==current,"page order")
            chunk=value["content"].encode() if value["encoding"]=="utf8" else b64decode(value["content"],validate=True)
            require(len(chunk)<=args["max_bytes"],"oversize page")
            block.extend(chunk)
            if value["next_cursor"] is None:
                require(sha256(block).hexdigest()==ref["sha256"],"changed artifact bytes")
                assets[ref["sha256"]]=bytes(block)
                active=None
            else:
                token="page-"+digest(dict(artifact=ref,offset=len(block)))
                require(token==value["next_cursor"],"bad cursor")
                active=(ref,token,block)
        elif name=="hia_artifact":
            source=args["source"]["text"].encode()
            require(sha256(source).hexdigest()==value["artifact"]["sha256"]
                    and len(source)==int(value["byte_length"]) and not value["execution_authority_granted"]
                    and not value["content_admitted_as_program"], "changed input artifact")
        elif name=="hia_context":
            require(not value["context_is_execution_authority"],"unexpected authority")
            if ctx:
                require(args["baseline_program"]["sha256"] in programs,"unadmitted baseline")
            ctx.append(value["context"])
        elif name=="hia_candidate":
            require(value["core_admitted"] and not value["adopted"] and not value["behavior_equivalence_proved"],
                    "invalid admission")
            programs.add(value["candidate"]["sha256"])
        elif name=="hia_verify":
            require(value["candidate"]==args["candidate"] and value["subject"]==args["subject"]
                    and value["candidate"]["sha256"] in programs,"changed proof binding")
            claims={row["claim"]:row["status"] for row in value["checks"]}
            require(list(claims)==args["claims"],"claim substitution")
            receipts[digest(value["verification_receipt"])]=(args,claims)
            if args["subject"]["kind"]=="core":
                core_proofs[args["candidate"]["sha256"]]=(args,claims)
            if args["subject"]["kind"]=="native_artifact":
                native=args["subject"]["native_artifact"]
                artifact=builds[native["sha256"]]
                require(artifact["native_artifact"]==native
                        and artifact["build_receipt"]==args["subject"]["build_receipt"]
                        and artifact["candidate"]==args["candidate"] and
                        claims=={"encoding_check":"proved","lowering_refinement":"proved"},
                        "native evidence was not qualified")
                checked.add(native["sha256"])
        elif name=="hia_emit":
            require(not value["native_execution_observed"] and not value["adopted"]
                    and value["candidate"]==args["candidate"] and args["output_kind"]=="shared"
                    and value["codegen_backend"]=="hia-direct" and not value["external_assembler_used"]
                    and not value["llvm_codegen_used"],"unexpected emission")
            for ref in args["verification_receipts"]:
                proof,claims=receipts[digest(ref)]
                require(proof["candidate"]==args["candidate"] and proof["context"]==ctx[-1]
                        and set(claims.values())=={"proved"},"stale or unproved emission")
            code=args["codegen"]
            if code["kind"]=="agent_plan":
                proof,claims=receipts[digest(code["verification_receipt"])]
                require(proof["candidate"]==args["candidate"] and proof["context"]==ctx[-1]
                    and claims=={"lowering_refinement":"proved"} and proof["subject"]["plan"]==code["plan"]
                    and code["plan"]["sha256"]==digest(summary["plan"]), "wrong machine plan")
            builds[value["native_artifact"]["sha256"]]=value
    require(active is None and assets[expected]==catalog, "missing discovered catalog")
    require(len(ctx)==2 and ctx==[summary["bootstrap"],summary["context"]], "context changes")
    require(denials==[["hia_candidate","E_HIA_REJECTED"],["hia_verify","E_HIA_SCHEMA"],
                      ["hia_emit","E_HIA_PLAN_RECEIPT"]],"missing negative controls")
    original=digest(summary["original_task"])
    revision=digest(summary["example"]["core"])
    bad=summary["negative_controls"]["wrong_core"]
    require(len({original,revision,bad})==3 and core_proofs[original][1]=={"core_admission":"proved"},
            "missing original check")
    for target,expected_status in ((revision,"proved"),(bad,"refuted")):
        args,claims=core_proofs[target]
        require(args["base_program"]["sha256"]==original and claims=={"core_admission":"proved",
            "behavior_equivalence":expected_status},"missing anchored equivalence")
    require(len(checked)==len(builds)==3 and checked=={r["elf_sha256"] for r in summary["builds"].values()}
            and all(v["candidate"]["sha256"]!=bad for v in builds.values()),"unqualified builds")
    return assets,dict(counts)


class ArchivedCalls(Worker):
    """Consume a fixed transcript only. No request synthesis, transport or database access."""
    def __init__(self, calls, installation):
        self.records = calls
        self.pins = installation
        self.resources = {}
        self.calls = []

    def run(self, *args):
        raise RuntimeError("no Worker in transcript replay")

    def call(self, tool, args, status="completed"):
        offset = len(self.calls)
        require(offset < len(self.records), "incomplete transcript")
        item = self.records[offset]
        req, response = item["request"], item["report"]["response"]
        require(req["tool"] == tool and wire(req["arguments"]) == wire(args)
                and response["status"] == status, "policy disagrees at call "+str(offset+1))
        self.calls.append(item)
        return response["result" if status=="completed" else "error"]


def check_policy(summary,calls,runtime):
    # Recompute every request argument from the issued resources, including
    # all plan/register choices and the SHA-bound patch. The archive is the
    # only source of responses and has no authority in a running service.
    history = ArchivedCalls(calls,summary["installation"])
    discover(history,runtime)
    external = json.loads((HERE/"weighted.plan.json").read_bytes())
    result = run(history,external)
    read_objects(history,result)
    result["calls"] = len(history.calls)
    require(result["calls"] == len(calls) and wire(result) == wire(summary),
            "summary or decision differs from deterministic policy")


def recheck(summary, assets, checkout):
    sys.path.insert(0,str(checkout))
    from hepta.hia_safe_core import validate_safe_core_artifact,ARTIFACT_OBLIGATIONS
    result={}
    for name,row in summary["builds"].items():
        origin=summary["original_task"] if name=="baseline" else summary["example"]["core"]
        require(digest(origin)==row["core_sha256"],"wrong Core identity")
        obj=assets[row["object_sha256"]]
        elf=assets[row["elf_sha256"]]
        require(len(obj)==row["object_bytes"] and len(elf)==row["elf_bytes"]
                and text_size(elf)==text_size(obj)==row["text_bytes"],"wrong size")
        proved=validate_safe_core_artifact(origin,obj,elf,timeout_ms=60000)
        checks=[(c["name"],c["result"]) for c in proved["obligations"]]
        require(tuple(checks)==ARTIFACT_OBLIGATIONS,"proof not established")
        result[name]=dict(obligations=dict(checks), model_counts=proved["model_counts"])
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("evidence","hepta","runtime"):
        p.add_argument("--"+arg,required=True,type=Path)
    a=p.parse_args()
    require(not any(k.startswith(("HIA_","HEPTA_")) for k in os.environ),"unset backend selectors")
    summary=json.loads((a.evidence/"summary.json").read_bytes())
    with gzip.open(a.evidence/"transcript.json.gz") as f:
        data=f.read(8*1024*1024+1)
    require(len(data)<=8*1024*1024,"oversized transcript")
    calls=json.loads(data)
    require(wire(calls)==data,"noncanonical transcript")
    catalog=(a.runtime/"src/mcp/hia_tool_catalog.json").read_bytes()
    assets,counts=audit(summary,calls,catalog)
    check_policy(summary,calls,a.runtime)
    print(json.dumps(dict(policy_rechecked=True,tools=counts, archived_calls=len(calls), verified_artifacts=len(assets),
             native_recheck=recheck(summary,assets,a.hepta.resolve()),mcp=False,executed=False),
             indent=2,sort_keys=True))
