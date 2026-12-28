"""Verify source custody, durable state, native checksums and physical Android response streams."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run_persist import boot, canonical, prior, pin, need, sources
import fixtures_local as f
import reconstruct

FIRST = "93b1cdbec3f4af83007e1594db53527862776576ff9f087b438186c1be44f845"
SECOND = "26d784e516cc9df50ae65bc07136bf6ecb2ef245178a48d97a6d4b426ad90ae0"
TRACE = "983197203c11b21e1e2c865136d92ca7a917b0a3bc8d46d0e007055e8dbfa175"
FIXED = "c5666fc448d18067c0148b7c97534595d9fb9576faf2f0142232d99b748bf63e"
PILOTS = {"pilot.json":"eb15bfcb2a0a0e3da2a4441e3d63b0a998aa00d12b65b4c5a6d592f193f3c1f3",
          "pilot2.json":"e21e10cca7f024fcb50590edeea24e392cd1b06d3fd417c3639f4751c469b82c"}
ORDER = [0,1,2,3,4,5,6,7,8,11,16,18,19,20]
digest = prior.digest
load = prior.prior.audit.load


def stable(doc):
    plain = deepcopy(doc)
    del plain["device"]["elapsed_ns"],plain["device"]["stdout_sha256"]
    del plain["suite"]["elapsed_ns"],plain["suite"]["stream_sha256"]
    for g in plain["generations"]:
        del g["elapsed_ns"],g["response_sha256"]
    for kind in ("build","records"):
        for row in plain["measured"][kind]:
            del row["elapsed_ns"],row["stream_sha256"]
            if kind == "records":
                # Directory enumeration order and the location of a rejected
                # original can change the internal call counts between runs.
                del row["fields"],row["result_sha256"]
    return pin(canonical(plain))


def transitions(rows,plan):
    need(len(rows) == len(f.cases()), "complete archive sequence")
    for item,case in zip(rows,f.cases(),strict=True):
        name,src,_,status = case
        fields = dict(item["fields"])
        reconstruct.unpacked(item,case)
        need(item["before"] == item["after"] == plan["text_sha256"], "service text custody")
        counts = {i:fields.get(64+i,0) for i in (17,26,27,32,38,56,57,61,64,67,68,79,80,82,113,174,276)}
        need(counts[17] == counts[32] == counts[174] == 1 and counts[56] >= 1, "bound root and lock")
        if name == "expired":
            need(status == 37 and counts[113] >= 2, "actual deadline")
            continue
        need(all(fields.get(40+i,0) > 0 for i in (1,3,4,5,6,7,11,19)), "all archive and file owners")
        if status == 0:
            need(fields.get(35,0) == fields.get(36,0) == 0 and not any(352 <= j < 416 for j in fields),
                 "clean completion")
        if name.startswith("publish") or name == "complete":
            need(fields.get(48,0) > 0 and counts[64] > 0 and counts[82] >= 2, "store and sync")
            need(counts[38 if name == "complete" else 276] >= 1, "atomic publication")
        elif name in ("idempotent","reject-terminal","reject-owner","reject-duplicate"):
            need(counts[38] == counts[64] == counts[276] == 0 and not fields.get(48,0), "no publication")
        if src[0] in (4,5) and status == 0:
            need(all(fields.get(40+k,0)>0 for k in (16,18,20)) and counts[26] >= 1 and counts[27] >= 2
                 and counts[61] >= 2 and counts[67] and counts[68] and counts[113] > 2,
                 "unmodified query, directory watches, disposable index and clocks")


def verify(doc, prior_doc):
    need(doc["schema"] == "hepta.hia.a64-persistence.v1" and "incomplete" not in doc and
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
    rows,records = measure["build"],measure["records"]
    need([p["number"] for p in plan["programs"]] == ORDER and len(rows) == 33 and
         all(r["before"] == r["after"] and 0 < r["elapsed_ns"] <= 20000000000 and digest(r["stream_sha256"])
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
    need(measure["snapshots"] == [[pin(f.file_bytes(i,changed)) for i in range(1,5)] for changed in (False,True)],
         "initial and final file identities")
    transitions(records,plan)
    observed = sum(r["stream_bytes"] for r in rows)+512+sum(2*plan["text_bytes"]+24+r["reported"] for r in records)
    need(suite["controls"] == {"badseed":91,"badchild":92} and suite["stream_bytes"] == observed and
         digest(suite["stream_sha256"]) and sum(r["elapsed_ns"] for r in rows+records)<suite["elapsed_ns"],
         "completed physical run")
    need(stable(doc) == FIXED, "stable operational semantics")


def fresh(a,b):
    need(a["device"]["stdout_sha256"] != b["device"]["stdout_sha256"] and
         a["suite"]["stream_sha256"] != b["suite"]["stream_sha256"], "independent physical observations")
    for kind in ("build","records"):
        left,right = (d["measured"][kind] for d in (a,b))
        need(sum(x["stream_sha256"] != y["stream_sha256"] for x,y in zip(left,right,strict=True))
             >= len(left)-3, "independent clock samples")


def retained():
    _,_,previous = prior.retained()
    for name,digest_value in PILOTS.items():
        pr = load(HERE/name,digest_value)
        need(pr["device"]["cleanup_confirmed"] is True and pr["device"]["pin_rechecked"] is True and
             pr["incomplete"] == "ValueError" and "measured" not in pr, "failed physical pilot")
    need(pin((HERE/"pilot2.txt").read_bytes()) == "cbb5466ad6446e246e52190cc4105de82b62ad62c7c08bf66de7ec09333235e1",
         "Android hard link refusal")
    a,b = load(HERE/"first.json",FIRST),load(HERE/"second.json",SECOND)
    for d in (a,b):
        verify(d,previous)
    fresh(a,b)
    trace = load(HERE/"trace.json",TRACE)
    need(trace["schema"] == "hepta.hia.a64-persistence-trace.v1" and
         trace["counts"] == {"python":1,"git":60,"adb":66} and
         trace["results_sha256"] == SECOND and trace["transfer_order"] ==
         ["push","seed.sh","push","badseed","badchild","full"] and trace["manifest_keys"] == ["adb","device"]
         and all(trace["binaries"][k] == b[k+"_sha256"] for k in ("git","adb")) and
         trace["trace_driver_sha256"] == pin((HERE/"trace_persist.py").read_bytes()), "host process trace")
    return previous,a,b


def rebuild(root,docs):
    sys.path.insert(0,str(root))
    from persist_plan import r, Replay
    seed = r.reference(r.inputs(root)[0])[0][0]
    replay = Replay(root,seed)
    code = seed[8192:280600]
    for doc in docs:
        need(canonical(replay.report) == canonical(doc["plan"]), "regenerated layout, digests, HIA and wires")
        parts = [code+pack("<3Q",len(seed),g["elapsed_ns"],0)+seed+code for g in doc["generations"]]
        cold = boot.HEADER+b"".join(parts)
        need(boot.cold_stream(cold) == (seed,doc["generations"]) and pin(cold) == doc["device"]["stdout_sha256"],
             "Android source response")
        raw = reconstruct.rebuild(replay,doc["measured"])
        need(replay.check(raw) == doc["measured"] and pin(raw) == doc["suite"]["stream_sha256"],
             "complete physical stream")
    print("PASS reconstructed full source and archive observations for",len(docs),"trials")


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
    print("PASS original Android archive programs,",len(docs),"physical runs, 24 processes per run")
