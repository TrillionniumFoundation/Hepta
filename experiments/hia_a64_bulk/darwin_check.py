"""Verify the Darwin boundary using original ARM64 fragments and hosted service reply bytes."""
import json
from pathlib import Path
from struct import pack
import bulk_cases as cases
import bulk_stream as stream
import darwin_run as runner
from bulk_cases import need,pin

HERE = Path(__file__).resolve().parent


def payload(label):
    if label=="stop":
        return b""
    raw = stream.replies(label,[])
    msg = json.loads(raw.splitlines()[1])
    return cases.wire(msg["result"]["structuredContent"])


def verify(doc,programs,code=None):
    roles = {str(r["number"]):dict(size=r["text_bytes"],sha256=r["text_sha256"])
             for r in programs if r["number"] in (8,12,13,14)}
    need(doc["schema"]=="hepta.hia.darwin-bulk.v1" and doc["driver"]==pin((HERE/"darwin_run.py").read_bytes())
         and doc["c_sha256"]==pin((HERE/"darwin.c").read_bytes()) and doc["clean"] is True and
         doc["bundle"]==runner.PIN and doc["cpu"]=="Apple M5" and doc["roles"]==roles and
         doc["text_bytes"]==sum(r["size"] for r in roles.values()) and doc["service_bytes"]>doc["text_bytes"]
         and doc["compiler"].startswith("Apple clang version "),"Mac and HIA identities")
    if code is not None:
        need(pin(code)==doc["text_sha256"],"all four linked ARM64 bodies")
    pair = []
    for label,row in zip(cases.READS,doc["sessions"],strict=True):
        _,key,offset = cases.READS[label]
        reply = payload(label)
        stop = label=="stop"
        live = label not in cases.ERRORS
        body = label not in ("unpublished","limit")
        size = cases.SIZES[key] if body else 0
        chunks = (size+65534)//65535
        n,ns,stopped,ios,init,updates,final,decoded,schema,total,page,blocks,hashed,start,wait,held,end,staged,syncs,phase = row["fields"]
        need(row["name"]==label and pin(cases.wire(cases.args(label)))==row["input_sha256"] and
             pin(reply)==row["payload_sha256"] and n==len(reply),"complete Mac file response "+label)
        need(0<ns<600000000000 and stopped==stop and phase==(44 if stop else 4) and
             (decoded,schema)==(1,int(not stop)),"original JSON and result schema")
        need(total==size and page==(65536 if body else 0) and blocks==hashed==chunks,
             "Mac read and SHA chunks")
        count = 1+int(body)+int(label=="next")+int(live)
        need(init==final==count and updates==count-int(body)+chunks,"all streamed digest calls")
        need(start>0 if body else not start,"Mac scan start")
        if live:
            need(start<wait<=held and (end==0 if stop else held<end<=start+ns),"Mac transaction times")
        else:
            need(wait==held==end==0,"error without publication")
        need(staged==0 or (staged==1 and label in cases.PAIRS),"staged file policy")
        if label in cases.PAIRS:
            pair.append((staged,start,wait,held,end))
        calls = 3
        if offset:
            calls += 1 if label=="unpublished" else 7
        if label=="limit":
            calls += 3
        if body:
            calls += 7+chunks
        if live:
            calls += 6+(7 if staged else 3)+(0 if stop else 6)
        need(ios==calls and syncs==(int(not staged)+int(not stop) if live else 0),"Mac IO trace")
        if label!="left":
            need(row["assets_sha256"]==pin(stream.assets(label)),"complete private Mac snapshots")
        else:
            need("assets_sha256" not in row,"snapshot only at join")
        if code is not None:
            raw = code+pack("<20Q",*row["fields"])+reply+code
            need(pin(raw)==row["stream_sha256"],"complete Mac stream")
    first,second = sorted(pair,key=lambda p:p[3])
    need(first[0]==1 and second[0]==0 and first[4]<=second[3] and
         max(p[1] for p in pair)<min(p[2] for p in pair),"Mac producer overlap and lock discipline")


def rebuild(root,docs,plan):
    import darwin_pack
    blob,_ = darwin_pack.packet(root)
    _,fragments,_,_ = runner.parse(blob)
    for doc in docs:
        verify(doc,plan,b"".join(fragments.values()))
    print("PASS regenerated Mac bundle and all native owner streams")
