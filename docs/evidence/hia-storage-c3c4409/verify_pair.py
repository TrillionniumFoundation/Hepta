"""Join both Android readback trials, their host traces and historical observations."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
D=HERE.parents[2]/"experiments/hia_a64_store"
sys.path.insert(0,str(D))
import verify_store as store
from verify_store import canonical, need, pin

DIGESTS={
    "store":"65dec272d3568b30431c30345df0c74dabc5fe12f813b288f35f81e58a0db8fd",
    "read":"9542307e0444171a974108729a8032cecf53d30f91eb23daac12b0e7dc3b58e4",
}


def load(path):
    raw=path.read_bytes()
    doc=json.loads(raw)
    need(canonical(doc)==raw,"canonical "+path.name)
    return doc


def verify(name,mod,root,seen):
    old,first,second,linux=mod.retained()
    android=load(HERE/name/"results.json")
    need(pin(canonical(android))==DIGESTS[name],"independent Android receipt")
    mod.verify(android,old)
    for prior in (first,second):
        mod.fresh(prior,android)
        mod.compare(prior,android,linux)
    trace=load(HERE/name/"trace.json")
    reference=load(mod.HERE/"trace.json")
    need(pin(canonical(reference))==mod.TRACE and
         trace==dict(reference,results_sha256=DIGESTS[name]),"observed host order and tools")
    rows=[(d["measured"]["sessions"],True) for d in (first,second,android)]
    rows.append((linux["sessions"],False))
    if name=="store":
        rows.append((mod.second_cpu(first,second,linux)["sessions"],False))
    for sessions,arm in rows:
        records,_=mod.stream.restore(sessions,None,arm)
        need(len(records)==(15 if name=="store" else 4),"audit count")
        for record in records:
            key=record["request_id"]
            need(key not in seen,"audit ID reused across trials")
            seen.add(key)
    if root:
        mod.rebuild(root,[first,second,android])
    return android


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path)
    args=p.parse_args()
    root=args.root.resolve(strict=True) if args.root else None
    ids=set()
    read=verify("read",store.prior,root,ids)
    paged=verify("store",store,root,ids)
    need(len(ids)==91,"all trials")
    need(read["device"]["stdout_sha256"]!=paged["device"]["stdout_sha256"] and
         read["device"]["sources"]==paged["device"]["sources"],"two independent cold starts")
    for doc in (read,paged):
        ms=sum(s["elapsed_ns"] for s in doc["measured"]["sessions"])/1e6
        print(doc["schema"],doc["suite"]["stream_bytes"],"bytes",f"{ms:.3f} ms")
    print("PASS 31 new Android sessions, two traces, 91 distinct audit IDs including references")


if __name__=="__main__":
    main()
