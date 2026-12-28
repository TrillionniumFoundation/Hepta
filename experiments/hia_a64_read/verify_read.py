"""Verify source custody, durable state, native checksums and physical Android response streams."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import pack, unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run_read import boot, canonical, prior, pin, need, sources
import read_cases as cases
import read_stream as stream
import read_x86 as linux
import verify_x86 as previous_x86
import tempfile

FIRST = "3ed70dafa64beadf0848322089fd5b32c5ee2907c32e668af2bcc517b4ddb6f9"
SECOND = "ea7db7d7cb2da8462123fb943e306713ef0aa5925606cb46059347c758baf982"
TRACE = "f85a01a0bc4f43e74eda6db6208db8871efb5cac5db359e47c7c2750f9ade8c6"
FIXED = "480115c825d110be598beb5f4ccc4f34129b0359abd61058c306b0fa52a7d8ff"
LINUX = "ba1f2a517199f3e26eb1856d6a8b85e580fae82681b6cf3a62c1d39863070b8f"
ORDER = [*prior.ORDER,14]
digest = prior.digest
load = prior.load


def stable(doc):
    plain = deepcopy(doc)
    del plain["device"]["elapsed_ns"],plain["device"]["stdout_sha256"]
    del plain["suite"]["elapsed_ns"],plain["suite"]["stream_sha256"],plain["suite"]["stream_bytes"]
    for g in plain["generations"]:
        del g["elapsed_ns"],g["response_sha256"]
    for row in plain["measured"]["build"]:
        del row["elapsed_ns"],row["stream_sha256"]
    del plain["measured"]["sessions"]
    return pin(canonical(plain))


def histories(rows,plan,android):
    need(all(x["loaded_sha256"]==plan["text_sha256"] and digest(x["stream_sha256"]) for x in rows),
         "service text custody")
    records,_ = stream.restore(rows,None,android)
    for item in rows[:4]:
        body = stream.decode(item["compressed"],item["bytes"])
        actual = [unpack_from("<Q",body,at+57*8)[0] for at in (16000,24000)]
        need(actual==[10,4], "original session continuation counts")
    need(len(records)==4,"four independent service records")
    return records


def verify(doc, prior_doc):
    need(doc["schema"] == "hepta.hia.a64-local-read.v1" and "incomplete" not in doc and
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
    need([p["number"] for p in plan["programs"]] == ORDER and len(rows) == 67 and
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
    histories(records,plan,True)
    counts = [min(i+1,4) for i in range(len(records))]
    observed = sum(r["stream_bytes"] for r in rows)+256*sum(counts)+128*len(records)+sum(2*plan["text_bytes"]+24+r["bytes"] for r in records)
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
    _,_,previous,_ = prior.retained()
    a,b = joined("first",FIRST),joined("second",SECOND)
    for d in (a,b):
        verify(d,previous)
    fresh(a,b)
    trace = load(HERE/"trace.json",TRACE)
    need(trace["schema"] == "hepta.hia.a64-local-read-trace.v1" and
         trace["counts"] == {"python":1,"git":60,"adb":70} and
         trace["results_sha256"] == SECOND and trace["transfer_order"] ==
         ["push","seed.sh","push","badseed","badchild","full"] and trace["manifest_keys"] == ["adb","device"]
         and all(trace["binaries"][k] == b[k+"_sha256"] for k in ("git","adb")) and
         trace["trace_driver_sha256"] == pin((HERE/"trace_read.py").read_bytes()), "host process trace")

    l = load(HERE/"linux.json",LINUX)
    check_linux(l,a)
    compare(a,b,l)
    return previous,a,b,l


def check_linux(doc,a):
    previous_x86.retained()
    need(doc["schema"]=="hepta.hia.x86-local-read.v1" and doc["prior"]==previous_x86.ALIGNED and
         doc["agent"]==linux.AGENT and doc["compiler"]==linux.SEED and doc["commit"]==a["commit"] and
         doc["sources"]==linux.inputs() and doc["clean"] is True and doc["observer"]==pin(linux.observer()),
         "Linux identity and cleanup")
    refs = linux.index()
    need(doc["generations"]=={k:v["generations"] for k,v in refs["chain"].items()},
         "original direct HIA producers")
    for arm,x,p in zip(a["plan"]["programs"],doc["plan"]["programs"],doc["products"],strict=True):
        need(all(arm[key]==val for key,val in x.items()) and arm["number"]==p["number"]
             and arm["core_sha256"]==p["core"] and arm["source_sha256"]==p["source"], "same admitted source and Core")
        if p["number"] not in (0,14,32):
            row = refs["products"][arm["role"]]
            need(all(row[k]==p[k] for k in ("flat_bytes","flat_sha256","object_bytes","object_sha256","source","profile")),
                 "original HIA x86-64 products")
    histories(doc["sessions"],doc,False)


def compare(a,b,l):
    seen = set()
    groups = (a["measured"]["sessions"],b["measured"]["sessions"],l["sessions"])
    for rows in groups:
        records,_ = stream.restore(rows,None,rows is not groups[-1])
        for record in records:
            need(record["request_id"] not in seen, "fresh entropy at each admission")
            seen.add(record["request_id"])
    for sessions in zip(*groups,strict=True):
        need(len({r["input_sha256"] for r in sessions})==1,"identical JSON-RPC input")
        if sessions[0]["name"] in stream.WRITES:
            need(len({r["payload_sha256"] for r in sessions})==1, "same public tool response")
        else:
            need(len({r["payload_sha256"] for r in sessions})==3, "owner-specific generated metadata")


def rebuild(root,docs):
    sys.path.insert(0,str(root))
    from plan import r
    from read_plan import Replay
    seed = r.reference(r.inputs(root)[0])[0][0]
    replay = Replay(root,seed)
    code = seed[8192:280600]
    for doc in docs:
        need(canonical(replay.report) == canonical(doc["plan"]), "regenerated layout, digests, HIA and wires")
        parts = [code+pack("<3Q",len(seed),g["elapsed_ns"],0)+seed+code for g in doc["generations"]]
        cold = boot.HEADER+b"".join(parts)
        need(boot.cold_stream(cold) == (seed,doc["generations"]) and pin(cold) == doc["device"]["stdout_sha256"],
             "Android source response")
        _,body = stream.restore(doc["measured"]["sessions"],replay.programs["./service"][1],True)
        raw = replay.reconstruct(doc["measured"]["build"])+body
        need(replay.check(raw)==doc["measured"] and pin(raw)==doc["suite"]["stream_sha256"],"native observations")
        del raw,body
    print("PASS regenerated and compared full Android session streams")


def xbuild(root,compiler,agent,doc):
    with tempfile.TemporaryDirectory() as tmp:
        compiled = {}
        _,code = linux.build(root,Path(tmp),compiler,agent,doc["plan"],compiled)
        need(all(doc[k]==v for k,v in compiled.items()),"linked x86 products")
        stream.restore(doc["sessions"],code,False)
    print("PASS regenerated and compared full Linux session streams")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root","compiler","agent","compare","compare-linux"):
        parser.add_argument("--"+key,type=Path)
    args = parser.parse_args()
    old,first,second,l = retained()
    docs = [first,second]
    if args.compare:
        observed = json.loads(args.compare.read_bytes())
        verify(observed,old)
        for d in docs:
            fresh(d,observed)
            compare(d,observed,l)
        docs.append(observed)
    linux_docs = [l]
    if args.compare_linux:
        observed = json.loads(args.compare_linux.read_bytes())
        check_linux(observed,first)
        need({k:v for k,v in observed.items() if k!="sessions"}=={k:v for k,v in l.items() if k!="sessions"},
             "same Linux products")
        compare(first,second,observed)
        previous_x86.independent(l,observed)
        linux_docs.append(observed)
    if args.root:
        root = args.root.resolve(strict=True)
        rebuild(root,docs)
        if args.compiler or args.agent:
            need(args.compiler and args.agent,"both x86 producer paths required")
            for d in linux_docs:
                xbuild(root,args.compiler.resolve(strict=True),args.agent.resolve(strict=True),d)
    print("PASS native read, corruption rejection, restoration and durable queries")
