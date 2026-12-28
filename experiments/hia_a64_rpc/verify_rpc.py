"""Verify source custody, durable state, native checksums and physical Android response streams."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import pack, unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run_rpc import boot, canonical, prior, pin, need, sources
import cases
import rpc_stream as stream

FIRST = "a0fa937734c6c8903df5ec04be325947ad4496847429c0eab71f67117cdf2c28"
SECOND = "9607f255030f9624a93b705fb9c0d70dce7875a51f353aa07c7aac87d461a622"
TRACE = "1c7b411195ed45030bc6daf68c1fe706b474c460c8d25510e649c35a91d7d44a"
FIXED = "30a9d3bb13e157e9617dae44dfbcc1b990f540950992a584aaf831100fe41f19"
ORDER = [0,1,2,3,4,5,6,7,8,9,32,33,34,35,36,37,38,39,40,43,48,50,51,52,47]
digest = prior.digest
load = prior.load


def stable(doc):
    plain = deepcopy(doc)
    del plain["device"]["elapsed_ns"],plain["device"]["stdout_sha256"]
    del plain["suite"]["elapsed_ns"],plain["suite"]["stream_sha256"]
    for g in plain["generations"]:
        del g["elapsed_ns"],g["response_sha256"]
    for kind in ("build","sessions"):
        for row in plain["measured"][kind]:
            del row["elapsed_ns"],row["stream_sha256"]
    return pin(canonical(plain))


def transitions(rows,plan):
    need(len(rows) == len(cases.records()), "complete RPC sequence")
    for item,case in zip(rows,cases.records(),strict=True):
        name,src,_,status = case
        out = stream.restored(item,case)
        fields = unpack_from("<512Q",out,stream.LOG if src is None else 0)
        need(item["loaded_sha256"] == plan["text_sha256"], "service text custody")
        counts = {i:fields[64+i] for i in (17,32,38,56,64,82,174,276)}
        need(counts[17] == counts[32] == counts[174] == 1 and counts[56] >= 1, "bound root and lock")
        if name.startswith("publish") or name == "complete":
            need(fields[48] > 0 and counts[64] >= 2 and counts[82] >= 4, "store and sync both copies")
            need(counts[38 if name == "complete" else 276] >= 2, "publish to both namespaces")
        else:
            need(counts[38] == counts[64] == counts[276] == 0, "read or refusal without publication")
        if src is None:
            need(unpack_from("<Q",out,64)[0] == (34 if status else 35), "RPC call count")


def verify(doc, prior_doc):
    need(doc["schema"] == "hepta.hia.a64-rpc-durable.v1" and "incomplete" not in doc and
         doc["commit"] == prior_doc["commit"] and doc["prior"] == prior.SECOND and doc["sources"] == sources(),
         "retained source identities")
    device = doc["device"]
    for key in ("api","abi","awk_sha256","awk_version","sources","stdout_bytes"):
        need(device[key] == prior_doc["device"][key], "same physical profile")
    need(device["pin_rechecked"] is True and device["cleanup_confirmed"] is True and "failure" not in device
         and digest(device["stdout_sha256"]) and 0 < device["elapsed_ns"] <= 240000000000, "physical cleanup")
    need([g["generation"] for g in doc["generations"]] == [1,2,3] and
         all(g["loaded_before"] == g["loaded_after"] == boot.TEXT and g["output_sha256"] == boot.IMAGE and
             0 < g["elapsed_ns"] <= 20000000000 and digest(g["response_sha256"]) for g in doc["generations"]) and
         sum(g["elapsed_ns"] for g in doc["generations"]) < device["elapsed_ns"], "native source generations")
    plan,suite,measure = doc["plan"],doc["suite"],doc["measured"]
    rows,records = measure["build"],measure["sessions"]
    need([p["number"] for p in plan["programs"]] == ORDER and len(rows) == 55 and
         all(r["before"] == r["after"] for r in rows) and all(0 < r["elapsed_ns"] <= 20000000000 and digest(r["stream_sha256"])
             for r in rows+records), "ARM64 text before and after")
    for i,part in enumerate(plan["programs"]):
        body,hashrow = rows[2+2*i:4+2*i]
        need(body["name"] == "p"+str(ORDER[i]) and hashrow["name"] == "digest-"+body["name"]
             and body["output_sha256"] == part["text_sha256"] == hashrow["input_sha256"] and
             hashrow["output_sha256"] == pin(bytes.fromhex(body["output_sha256"])) and
             hashrow["before"] == plan["checksum"]["text_sha256"] and hashrow["rc"] == 32,
             "on-device HIA digest "+str(i))
    need([r["name"] for r in rows[-3:]] == ["layout","invalid-size","invalid-digest"] and
         all(r["before"] == plan["linker"]["text_sha256"] for r in rows[-3:]) and rows[-3]["rc"] == 8216 and
         all(r["rc"] == 0xffffffff and r["output_unchanged"] and r["output_bytes"] == 0 for r in rows[-2:]),
         "native layout and controls")
    need(measure["snapshots"] == [stream.snapshots(changed) for changed in (False,True)],
         "initial and final hot and archive identities")
    transitions(records,plan)
    observed = sum(r["stream_bytes"] for r in rows)+1024+sum(2*plan["text_bytes"]+24+r["bytes"] for r in records)
    need(suite["controls"] == {"badseed":91,"badchild":92} and suite["stream_bytes"] == observed and
         digest(suite["stream_sha256"]) and sum(r["elapsed_ns"] for r in rows+records)<suite["elapsed_ns"],
         "completed physical run")
    need(stable(doc) == FIXED, "stable operational semantics")


def fresh(a,b):
    need(a["device"]["stdout_sha256"] != b["device"]["stdout_sha256"] and
         a["suite"]["stream_sha256"] != b["suite"]["stream_sha256"], "independent physical observations")
    for kind in ("build","sessions"):
        left,right = (d["measured"][kind] for d in (a,b))
        need(sum(x["stream_sha256"] != y["stream_sha256"] for x,y in zip(left,right,strict=True))
             >= len(left)-3, "independent clock samples")


def joined(label,expected):
    def part(suffix):
        raw = (HERE/(label+suffix+".json")).read_bytes()
        doc = json.loads(raw)
        need(raw == canonical(doc), "canonical evidence part")
        return doc

    doc = part("")
    need("sessions" not in doc["measured"], "separate sessions")
    doc["measured"]["sessions"] = part(".sessions")
    need(pin(canonical(doc)) == expected, "complete original response identity")
    return doc


def retained():
    _,_,previous = prior.retained()
    a,b = joined("first",FIRST),joined("second",SECOND)
    for d in (a,b):
        verify(d,previous)
    fresh(a,b)
    trace = load(HERE/"trace.json",TRACE)
    need(trace["schema"] == "hepta.hia.a64-rpc-durable-trace.v1" and
         trace["counts"] == {"python":1,"git":60,"adb":68} and
         trace["results_sha256"] == SECOND and trace["transfer_order"] ==
         ["push","seed.sh","push","badseed","badchild","full"] and trace["manifest_keys"] == ["adb","device"]
         and all(trace["binaries"][k] == b[k+"_sha256"] for k in ("git","adb")) and
         trace["trace_driver_sha256"] == pin((HERE/"trace_rpc.py").read_bytes()), "host process trace")
    return previous,a,b


def rebuild(root,docs):
    sys.path.insert(0,str(root))
    from plan import r
    from rpc_plan import Replay
    seed = r.reference(r.inputs(root)[0])[0][0]
    replay = Replay(root,seed)
    code = seed[8192:280600]
    for doc in docs:
        need(canonical(replay.report) == canonical(doc["plan"]), "regenerated layout, digests, HIA and wires")
        parts = [code+pack("<3Q",len(seed),g["elapsed_ns"],0)+seed+code for g in doc["generations"]]
        cold = boot.HEADER+b"".join(parts)
        need(boot.cold_stream(cold) == (seed,doc["generations"]) and pin(cold) == doc["device"]["stdout_sha256"],
             "Android source response")
        raw = stream.rebuild(replay,doc["measured"])
        need(replay.check(raw) == doc["measured"] and pin(raw) == doc["suite"]["stream_sha256"],
             "complete physical stream")
        del raw
    print("PASS reconstructed full source and RPC observations for",len(docs),"trials")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path)
    parser.add_argument("--compare",type=Path)
    args = parser.parse_args()
    old,first,second = retained()
    docs = [first,second]
    if args.compare:
        doc = json.loads(args.compare.read_bytes())
        verify(doc,old)
        for item in docs:
            fresh(item,doc)
        docs.append(doc)
    if args.root:
        rebuild(args.root.resolve(strict=True),docs)
    print("PASS Android JSON-RPC and durable audit,",len(docs),"physical runs,",len(cases.records()),"processes per run")
