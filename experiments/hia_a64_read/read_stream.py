"""Verify both views of each tool reply, both private audit namespaces and the active asset files."""
import json
import re
import zlib
from base64 import b64decode
from struct import pack,unpack_from
import read_cases as inputs
from live_cases import encode,pin,need
from live_stream import files,measure,INIT,PING
import live_stream as old
from cases import canonical,f
import rpc_stream as rpc

WRITES = {k:"hia_read" for k in inputs.READS}


def decode(text,n):
    need(len(text)<=45000 and 32768<=n<=131072,"bounded public result")
    compressed = b64decode(text,validate=True)
    decoder = zlib.decompressobj()
    data = decoder.decompress(compressed,n+1)
    need(len(data)==n and decoder.eof and not decoder.unused_data,"one complete response")
    return data


def assets(label):
    return [inputs.CORRUPT if label=="changed" else inputs.DIGESTS[0],inputs.DIGESTS[1]]


def record(label,raw,last):
    request_id = raw[:64].decode()
    need(re.fullmatch("[0-9a-f]{64}", request_id), "native request id")
    owner = ("b" if label=="long" else "a")*64
    accepted = unpack_from("<Q",raw,208)[0]
    elapsed = unpack_from("<Q",raw,232)[0] if last else None
    need(1000000000000<accepted<4000000000000 and (not last or elapsed<120000),"native clocks")
    state = ("failed" if label=="changed" else "completed") if last else "unknown"
    item = dict(request_id=request_id,owner=owner,tool_name=WRITES[label],state=state,
                accepted_unix_ms=accepted,elapsed_ms=elapsed)
    need(f.record(item)==raw,"complete generated record "+label)
    return item


def replies(label,records,actual):
    if label not in WRITES:
        return old.replies(label,records)
    index = inputs.READS[label]
    failed = label=="changed"
    value = dict(contract_version="hepta.hia.agent-native.v1",request_id=inputs.rid(index))
    if failed:
        error = dict(code="E_HIA_ARTIFACT_CORRUPT",details_artifact=None,
                     message="retained artifact digest changed",phase="admission",retry_action="stop")
        value.update(status="rejected",error=error)
    else:
        try:
            msg = json.loads(actual.splitlines()[1])
            payload = msg["result"]["structuredContent"]["result"]["content"]
        except (KeyError,IndexError,TypeError) as exc:
            raise ValueError("missing read content") from exc
        need(isinstance(payload,str) and payload.isascii() and len(payload)==inputs.LENGTHS[index] and
             pin(payload.encode())==inputs.DIGESTS[index],"exact pinned HIA source")
        result = dict(artifact=inputs.reference(index),content=payload,encoding="utf8",next_cursor=None)
        value.update(status="completed",result=result)
    text = canonical(value)[:-1].decode()
    result = dict(content=[dict(type="text",text=text)],isError=failed,structuredContent=json.loads(text))
    msg = dict(jsonrpc="2.0",id=2,result=result)
    return b"\n".join(map(encode,(INIT,msg,PING)))+b"\n"


def reader(out,label,events):
    ios,active = unpack_from("<2Q",out,168)
    need(8<=ios<128 and active==0,"closed read")
    size = len(canonical(inputs.arguments(inputs.READS[label])))-1
    expected = [(10,0,2),(11,size,3),(14,4,1)]
    for phase in (2,3,4):
        expected.extend([(14,3,phase),(12,32 if phase==4 else 0,phase)])
    expected.extend((14,1,n) for n in ([5,6,7]+[8]*(ios-6)+[9,10,11]))
    for phase in (12,13,14):
        expected.extend([(14,3,phase),(12,32 if phase==14 else 0,phase)])
    expected.extend([(14,5,15),(13,0,15),(14,6,4)])
    need([(e[0],e[1],e[3]) for e in events if e[0]>=10]==expected,
         "admission, request digest, file IO, file digest, schema and dispatch")


def validate(item,records):
    label = item["name"]
    need(32768<=item["bytes"]<=131072 and item["input_sha256"]==inputs.INPUTS[label],"service selector")
    out = decode(item["compressed"],item["bytes"])
    need(pin(out)==item["result_sha256"] and pin(out[32768:])==item["payload_sha256"],"result identity")
    steps = unpack_from("<Q",out,64)[0]
    op = unpack_from("<Q",out,136)[0]
    need(1<=steps<240,"outer event count")
    events = [unpack_from("<8Q",out,256+i*64) for i in range(steps)]
    roles = [e[0] for e in events]
    need(roles[:2]==[9,7] and roles.count(4)>0 and roles.count(2)>=3 and roles.count(3)>=3, "native RPC dispatch")
    need(events[-1][:4]==(1,6,6,100) and events[-1][7]==len(out),"all lines drained")
    if label in WRITES:
        need(op==2,"both audit continuations")
        reader(out,label,events)
        begin = unpack_from("<512Q",out,16000)
        need(begin[33:35]==(0,7) and begin[57]==10 and begin[96]==1 and begin[64+278]>=1 and
             begin[64+82]>=4 and begin[64+276]>=2 and begin[64+113]>=2,"session begin, entropy, clocks and writes")
        current = record(label,out[20096:20352],False)
        need(not any(r["request_id"]==current["request_id"] for r in records),"fresh identity")
        syncs = begin[64+82]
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
    need(replies(label,records,out[32768:])==out[32768:],"all JSON-RPC reply bytes "+label)
    return out


def restore(rows,code,android):
    need([r["name"] for r in rows]==list(inputs.INPUTS),"all live requests")
    records,parts = [],[]
    for item in rows:
        out = validate(item,records)
        ns = item["elapsed_ns"]
        need(0<ns<(20 if android or item["name"] not in WRITES else 120)*10**9, "elapsed interval")
        observed = files(records)
        need(item["files_sha256"]==pin(observed), "complete receipts in both stores")
        hashes = assets(item["name"])
        need(item["asset_hashes"]==hashes,"active source bytes")
        if code is not None:
            timing = pack("<3Q",len(out),ns,0) if android else pack("<3Q",ns,item["syncs"],item["sync_ns"])
            raw = code+timing+out+code
            need(pin(code)==item["loaded_sha256"] and pin(raw)==item["stream_sha256"],"full native observation")
            if android:
                parts.extend((raw,observed,''.join(hashes).encode()))
    return records,b"".join(parts)
