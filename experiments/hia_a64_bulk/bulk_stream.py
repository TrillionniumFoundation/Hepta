"""Reconstruct native RPC output, all cursor and payload files and both receipt namespaces."""
import json
import re
from struct import pack,unpack_from
import bulk_cases as inputs
from live_cases import encode,pin,need
from live_stream import INIT,PING
import live_stream as old
from cases import f
import rpc_stream as rpc

WRITES = {k:"hia_read" for k in inputs.READS}


def measure(label,request,out,raw,ns,code,**extras):
    return dict(name=label,input_sha256=request,elapsed_ns=ns,bytes=len(out),loaded_sha256=code,
                stream_sha256=pin(raw),result_sha256=pin(out),payload_sha256=pin(out[32768:]),
                header=rpc.header(out[:32768]),**extras)


def listing(entries):
    return "".join(k+entries[k] for k in sorted(entries)).encode()


def assets(label):
    return listing(inputs.snapshots(label))


def record(label,raw,last):
    request_id = raw[:64].decode()
    need(re.fullmatch("[0-9a-f]{64}", request_id), "native request id")
    owner = inputs.READS[label][0]*64
    accepted = unpack_from("<Q",raw,208)[0]
    elapsed = unpack_from("<Q",raw,232)[0] if last else None
    need(1000000000000<accepted<4000000000000 and (not last or elapsed<120000),"native clocks")
    state = ("failed" if label in inputs.ERRORS else "completed") if last else "unknown"
    item = dict(request_id=request_id,owner=owner,tool_name=WRITES[label],state=state,
                accepted_unix_ms=accepted,elapsed_ms=elapsed)
    need(f.record(item)==raw,"complete generated record "+label)
    return item


def replies(label,records):
    if label not in WRITES:
        return old.replies(label,records)
    if label=="stop":
        return b""
    failed = label in inputs.ERRORS
    value = dict(contract_version="hepta.hia.agent-native.v1",request_id=inputs.rid(label))
    if failed:
        code,message = inputs.ERRORS[label]
        error = dict(code=code,details_artifact=None,message=message,phase="admission",retry_action="correct_input")
        value.update(status="rejected",error=error)
    else:
        value.update(status="completed",result=inputs.page(label)[0])
    text = inputs.wire(value).decode()
    result = dict(content=[dict(type="text",text=text)],isError=failed,structuredContent=json.loads(text))
    msg = dict(jsonrpc="2.0",id=2,result=result)
    return b"\n".join((encode(INIT),json.dumps(msg,ensure_ascii=False,separators=(",",":")).encode(),encode(PING)))+b"\n"


def files(records):
    return b"".join(old.files([r for r in records if r["owner"]==actor*64]) for actor in ("a","b"))


def progress(row):
    h = rpc.decode(row["header"],32768)
    return unpack_from("<12Q",h,160)


def concurrent(rows):
    pair = [progress(r) for r in rows if r["name"] in inputs.PAIRS]
    need(len(pair)==2 and sorted(p[0] for p in pair)==[0,1],"exactly one staged recovery")
    a,b = sorted(pair,key=lambda p:p[10])
    need(a[0]==1 and max(a[8],b[8])<min(a[9],b[9]) and a[11]<=b[10],"overlapping work and serialized publication")
    return dict(overlap_ns=min(a[9],b[9])-max(a[8],b[8]),separation_ns=b[10]-a[11])


def reader(out,label,events):
    recovered,ios,active,stop,n,kept,blocks,hashes,start,waiting,held,end = unpack_from("<12Q",out,160)
    need(2<=ios<2048 and active==0 and stop==int(label=="stop"),"file IO continuation")
    need(recovered==0 or (recovered==1 and label in inputs.PAIRS),"staged file")
    size = len(inputs.wire(inputs.args(label)))
    expected = [(10,0,2),(11,size,3),(14,4,1)]

    def io(*phases):
        expected.extend((14,1,p) for p in phases)

    def digest():
        for phase in (20,21,22):
            expected.extend([(14,3,phase),(12,32 if phase==22 else 0,phase)])

    digest()
    io(5,52,53)
    _,key,cursor = inputs.READS[label]
    if cursor:
        io(6)
        if label!="unpublished":
            io(7,8,8,9,10,11)
            digest()
    if label!="unpublished":
        io(6,7)
    streamed = label not in ("unpublished","limit")
    if streamed:
        need(n==inputs.SIZES[key] and kept==65536 and hashes==blocks==(n+65534)//65535 and start>0,
             "whole-file scan and bounded page")
        io(27)
        expected.extend([(14,3,28),(12,0,28),(14,3,31),(12,32,31)])
        io(9,10,11)
    else:
        need(not any((n,kept,blocks,hashes,start)),"no data released")
        if label=="limit":
            io(26)
    if label not in inputs.ERRORS:
        digest()
        io(32,33,36,34,35,40)
        if recovered:
            io(6,7,8,8,9,10,11)
        else:
            io(41,42,43)
        expected.append((14,7,44))
        need(start<waiting<=held and (end==0 if stop else held<end),"publication timing")
        if not stop:
            io(45,46,47,48,37,38)
    else:
        need(not any((waiting,held,end)),"rejection without publication")
    if not stop:
        expected.extend([(14,5,50),(13,0,50),(14,6,4)])
    need([(e[0],e[1],e[3]) for e in events if e[0]>=10]==expected,
         "admission, streaming, IO, publication, schema "+label)
    need(ios==sum(e[:2]==(14,1) for e in expected)+(blocks+1 if streamed else 0),"all IO including EOF")
    return sum(e[:2]==(14,1) and e[2] in (42,47) for e in expected)


def validate(item,records):
    label = item["name"]
    need(32768<=item["bytes"]<=300000 and item["input_sha256"]==inputs.INPUTS[label],"service selector")
    out = rpc.decode(item["header"],32768)+replies(label,records)
    need(len(out)==item["bytes"] and pin(out)==item["result_sha256"] and pin(out[32768:])==item["payload_sha256"],"result identity")
    steps = unpack_from("<Q",out,64)[0]
    op = unpack_from("<Q",out,136)[0]
    need(1<=steps<240,"outer event count")
    events = [unpack_from("<8Q",out,256+i*64) for i in range(steps)]
    roles = [e[0] for e in events]
    need(roles[:2]==[9,7] and roles.count(4)>0 and roles.count(2)>=3 and roles.count(3)>=3, "native RPC dispatch")
    stopped = label=="stop"
    if stopped:
        need(events[-1][:4]==(14,7,4,44) and out[24000:28352]==bytes(4352),"stopped before rename")
    else:
        need(events[-1][:4]==(1,6,6,100) and events[-1][7]==len(out),"all lines drained")
    if label in WRITES:
        need(op==(1 if stopped else 2),"audit continuations")
        syncs = reader(out,label,events)
        begin = unpack_from("<512Q",out,16000)
        need(begin[33:35]==(0,7) and begin[57]==10 and begin[96]==1 and begin[64+278]>=1 and
             begin[64+82]>=4 and begin[64+276]>=2 and begin[64+113]>=2,"session begin, entropy, clocks and writes")
        current = record(label,out[20096:20352],False)
        need(not any(r["request_id"]==current["request_id"] for r in records),"fresh identity")
        syncs += begin[64+82]
        if not stopped:
            end = unpack_from("<512Q",out,24000)
            need(end[33:35]==(0,8) and end[57]==4 and end[64+82]>=4 and end[64+38]==2 and
                 end[64+113]>=1 and roles.count(10)==1 and roles.count(5)>0, "session complete and fsync")
            final = record(label,out[28096:28352],True)
            need(current==dict(final,state="unknown",elapsed_ms=None),"same native request and initial time")
            current = final
            syncs += end[64+82]
        records.append(current)
    else:
        expected = dict(request_history=3,request_archive=4,usage_stats=5)[label[2:]]
        h = unpack_from("<512Q",out,24000)
        need(op==expected and h[33:35]==(0,6 if op==3 else op) and h[64+32]==1 and
             h[64+38]==h[64+64]==h[64+82]==h[64+276]==0, "locked read without publication")
        need(h[55] if op==3 else h[56] and h[58] and h[60] and h[64+68], "history or archive index")
        syncs = 0
    if "syncs" in item:
        need(syncs==item["syncs"] and 0<=item["sync_ns"]<item["elapsed_ns"] and
             bool(syncs)==bool(item["sync_ns"]), "host sync observations")
    return out


def restore(rows,code,android):
    need([r["name"] for r in rows]==list(inputs.INPUTS),"all live requests")
    records,parts = [],[]
    for item in rows:
        out = validate(item,records)
        ns = item["elapsed_ns"]
        need(0<ns<=600*10**9,"elapsed interval")
        observed = b"" if item["name"]=="left" else files(records)
        need(item["files_sha256"]==pin(observed), "complete receipts in both stores")
        hashes = b"" if item["name"]=="left" else assets(item["name"])
        need(item["assets_sha256"]==pin(hashes),"active source bytes")
        if code is not None:
            timing = pack("<3Q",len(out),ns,0) if android else pack("<3Q",ns,item["syncs"],item["sync_ns"])
            raw = code+timing+out+code
            need(pin(code)==item["loaded_sha256"] and pin(raw)==item["stream_sha256"],"full native observation")
            if android:
                parts.extend((raw,observed,hashes))
    concurrent(rows)
    return records,b"".join(parts)
