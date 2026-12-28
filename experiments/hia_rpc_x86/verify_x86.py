"""Verify that both x86 runs replayed the complete physical Android service cases."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from struct import pack, unpack_from
import sys
import tempfile
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run_x86 import AGENT, SEED, INDEX, HBR, build, index, phone, pin, canonical, need, sources, stream, cases

FIRST = "effbdebc989a607fcc89978ae739e2ec3c5232933e18eb17d555f998e6770c2d"
SECOND = "c0baab79ab97e3f6553841b5837e9ec2dcee763b8fca5d34a719f62bca26bae4"
ALIGNED = "027ea014b6d8dc38c074b30c64140a6fa8004464d41d0e04eb81c09a2d42e711"
MATCHED = "ba8fa40c87fcfe1cd9e3ab2f6031dee66b933cc976a3ee6cc4e858d8939b3777"
FIXED = "4cfea7ca108a7a3497cbad3f69d7c0b4f46c13d8bdecbb198234775a3af9cbbb"
PILOT = "2837773136d956fb01c79fc2f23efe89588e4ca3cf22a3abda0ff410bc1a18cc"
DIAG = "e0f1f5ff501b06339ca0a62adb4008ce6bfc6e5a5e18a3fe77cbe679e7e9ac80"


def common(doc):
    stripped = deepcopy(doc)
    for row in stripped["sessions"]:
        del row["elapsed_ns"],row["stream_sha256"],row["sync_ns"],row["exceeds_20s"]
    return pin(canonical(stripped))


def verify(doc,prior):
    inventory = index()
    need(doc["schema"]=="hepta.hia.x86-rpc-durable.v1" and doc["clean"] is True
         and doc["sources"]==sources() and doc["agent"]==AGENT and doc["compiler"]==SEED
         and doc["index"]==INDEX and doc["commit"]==prior["commit"] and doc["prior"]==phone.SECOND,
         "source and producer identities")
    need(doc["generations"]=={k:v["generations"] for k,v in inventory["chain"].items()},
         "HIA compiler sequence")
    need(doc["text_bytes"]==sum(x["flat_bytes"] for x in doc["products"]) and
         len(doc["products"])==len(phone.ORDER), "complete x86 body inventory")
    for p,r in zip(doc["products"],prior["plan"]["programs"],strict=True):
        k = r["number"]
        need(p["number"]==k and p["core"]==r["core_sha256"] and p["source"]==r["source_sha256"]
             and p["profile"]==("HBR1" if k in HBR else "ordinary"),"same HIA and calling profile")
        if k not in (0,32):
            ref = inventory["products"][r["role"]]
            need(all(p[t]==ref[t] for t in ("flat_bytes","flat_sha256","object_bytes","object_sha256",
                                           "profile","source")), "original HIA direct product")
    need(doc["snapshots"]==prior["measured"]["snapshots"], "all sixteen physical file observations")
    phone.transitions(doc["sessions"],doc)
    for row,other in zip(doc["sessions"],prior["measured"]["sessions"],strict=True):
        need(all(row[t]==other[t] for t in ("name","bytes","status","input_sha256","payload_sha256")),
             "same wire, output and status "+row["name"])
        publishing = row["name"].startswith("publish") or row["name"]=="complete"
        ns = row["elapsed_ns"]
        need(0<ns<(120 if publishing else 20)*10**9 and row["exceeds_20s"] is (ns>=20000000000)
             and phone.digest(row["stream_sha256"]), "timed native observation")
        rpc = row["bytes"]>=stream.TRACE
        head = stream.decode(row["header"],stream.TRACE if rpc else 4096)
        count = unpack_from("<Q",head,(stream.LOG if rpc else 0)+8*(64+82))[0]
        need(row["syncs"]==count and (count>0 and 0<row["sync_ns"]<ns if publishing
             else count==row["sync_ns"]==0), "HIA sync report and host observations")
    need(common(doc) in (FIXED,MATCHED), "fixed replay semantics")


def compare_headers(doc,prior,aligned):
    need(common(doc)==(MATCHED if aligned else FIXED), "observed directory profile")
    for row,ref in zip(doc["sessions"],prior["measured"]["sessions"],strict=True):
        case = next(c for c in cases.records() if c[0]==row["name"])
        before,after = (stream.restored(item,case) for item in (ref,row))
        if aligned:
            need(before==after and row["result_sha256"]==ref["result_sha256"], "complete owner and RPC bytes")
            continue
        at = stream.LOG if case[1] is None else 0
        need(before[:at]==after[:at] and before[at+4096:]==after[at+4096:], "outer controller bytes")
        old,new = (unpack_from("<512Q",d,at) for d in (before,after))
        walks = 2 if old[34]==6 else 1
        expected = {32:7*walks,46:4*walks,120:walks,121:walks,144:walks}
        diff = {i:y-x for i,(x,y) in enumerate(zip(old,new)) if x!=y and not (352<=i<416)}
        need(diff==expected, "one extra root component per walk")
        if not row["status"]:
            need(old[352:416]==new[352:416]==(0,)*64,"empty success diagnostics")


def retained():
    _,_,previous = phone.retained()
    pilot = phone.load(HERE/"pilot.json",PILOT)
    trace = phone.load(HERE/"diagnostic.json",DIAG)
    observations = trace["fsync_return_and_microseconds"]
    need(pilot["incomplete"]=="TimeoutExpired" and not pilot["sessions"] and
         len(observations)==8 and observations[-1] is None and all(v[0]==0 and v[1]>0 for v in observations[:-1]),
         "retained timeout and diagnostic")
    docs = []
    for label,identity in (("first",FIRST),("second",SECOND),("aligned",ALIGNED)):
        doc = phone.load(HERE/(label+".json"),identity)
        verify(doc,previous)
        compare_headers(doc,previous,label=="aligned")
        need(doc["products"]==pilot["products"],"same compiled HIA products on retry")
        for earlier in docs:
            independent(doc,earlier)
        docs.append(doc)
    return previous,docs


def independent(a,b):
    need(all(x["elapsed_ns"]!=y["elapsed_ns"] and x["stream_sha256"]!=y["stream_sha256"]
             for x,y in zip(a["sessions"],b["sessions"],strict=True)), "distinct clock samples")


def rebuild(root,compiler,agent,previous,docs):
    sys.path.insert(0,str(root))
    with tempfile.TemporaryDirectory() as tmp:
        rebuilt = {}
        _,code = build(root,Path(tmp),compiler,agent,previous["plan"],rebuilt)
        events = cases.Packets(root).cases()
        for doc in docs:
            need(all(doc[k]==v for k,v in rebuilt.items()),"recompiled x86 identity")
            for row,case,event in zip(doc["sessions"],cases.records(),events,strict=True):
                body = stream.restored(row,case)
                raw = code+pack("<3Q",row["elapsed_ns"],row["syncs"],row["sync_ns"])+body+code
                need(pin(event[1])==row["input_sha256"] and pin(raw)==row["stream_sha256"],
                     "complete x86 child observation")
    print("PASS rebuilt 25 x86 HIA bodies and all observations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","agent","compare"):
        parser.add_argument("--"+name,type=Path)
    args = parser.parse_args()
    old,items = retained()
    if args.compare:
        candidate = json.loads(args.compare.read_bytes())
        verify(candidate,old)
        compare_headers(candidate,old,common(candidate)==MATCHED)
        for other in items:
            independent(candidate,other)
        items.append(candidate)
    if args.root:
        need(args.compiler and args.agent,"both native producers required")
        rebuild(*[x.resolve(strict=True) for x in (args.root,args.compiler,args.agent)],old,items)
    print("PASS x86 / ARM64 JSON-RPC and persistence,",len(items),"x86 runs")
