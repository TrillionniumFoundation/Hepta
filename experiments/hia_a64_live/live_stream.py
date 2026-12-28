"""Reconstruct public replies and the exact receipt files from observed HIA-generated identities."""
import json
import re
from struct import unpack_from,pack
from collections import Counter
import live_cases as inputs
from live_cases import cases,encode,pin,need
from cases import canonical, f, model
import rpc_stream as rpc

WRITES = dict(describe="hia_describe",read="hia_read",artifact="hia_artifact",interrupted="hia_describe")
INIT = dict(jsonrpc="2.0",id=1,result=dict(protocolVersion="2025-06-18",
           capabilities=dict(tools={},resources={}),serverInfo=dict(name="hepta-hia",version="1")))
PING = dict(jsonrpc="2.0",id=3,result={})


def measure(label,request,out,raw,ns,code,**extras):
    return dict(name=label,input_sha256=request,elapsed_ns=ns,bytes=len(out),loaded_sha256=code,
                stream_sha256=pin(raw),result_sha256=pin(out),payload_sha256=pin(out[32768:]),
                compressed=rpc.header(out),**extras)


def record(label,raw,last):
    request_id = raw[:64].decode()
    need(re.fullmatch("[0-9a-f]{64}", request_id), "native request id")
    owner = ("b" if label=="interrupted" else "a")*64
    accepted = unpack_from("<Q",raw,208)[0]
    elapsed = unpack_from("<Q",raw,232)[0] if last else None
    need(1000000000000<accepted<4000000000000 and (not last or elapsed<120000),"native clocks")
    state = "failed" if last and label in ("describe","read") else "unknown"
    item = dict(request_id=request_id,owner=owner,tool_name=WRITES[label],state=state,
                accepted_unix_ms=accepted,elapsed_ms=elapsed)
    need(f.record(item)==raw,"complete generated record "+label)
    return item


def files(records):
    pairs = sorted((r["request_id"],pin(encode(r))) for r in records)
    return b"".join((k+v).encode() for k,v in pairs)*2


def metadata(label,records):
    owner,method = label.split("-",1)
    items = [{k:v for k,v in r.items() if k!="owner"} for r in records if r["owner"]==owner*64]
    items.sort(key=lambda r:(r["accepted_unix_ms"],r["request_id"]))
    common = dict(contains_parameters_or_output=False,coverage=model.COVERAGE)
    if method=="usage_stats":
        selected = dict(active=0,**{s:sum(r["state"]==s for r in items) for s in f.STATES},
                   first_accepted_unix_ms=items[0]["accepted_unix_ms"],last_accepted_unix_ms=items[-1]["accepted_unix_ms"],
                   schema="hepta-private-usage-v1",retention="archive_metadata_not_evicted_with_hot_cache",
                   scope="same_verified_credential_or_native_session",
                   semantics="dispatch_observation_not_transport_delivery_or_business_success",
                   tool_counts=dict(Counter(r["tool_name"] for r in items)),total_requests=len(items),**common)
    else:
        selected = dict(automatic_operation_retry=False,history_is_live=True,next_after_id=None,requests=items)
        if method=="request_history":
            selected.update(cross_session_resume=False,retention={"global":512,"per_session":128},
                        session_scope="native_mcp_session_only",
                        status_semantics="native_request_dispatch_observation_not_side_effect_delivery_or_business_success")
        else:
            selected.update(archive_retention="no_automatic_metadata_eviction",total=len(items),**common)
    return selected


def replies(label,records):
    if label=="interrupted":
        return b""
    msg = dict(jsonrpc="2.0",id=2)
    if label in ("describe","read"):
        field = "section" if label=="describe" else "catalog_sha256"
        desc = "HIA input does not match its advertised contract: arguments."+field+": required field is absent"
        msg["error"] = dict(code=-32602,message=desc)
    else:
        if label=="artifact":
            failure = dict(code="HIA_CATALOG_CHANGED",details_artifact=None,
                           message="HIA catalog changed; discover the current contract before creating a request",
                           phase="runtime_admission",retry_action="refresh_context")
            value = dict(contract_version="hepta.hia.agent-native.v1",error=failure,
                         request_id="hia_"+inputs.ADMISSION,status="rejected")
        else:
            value = metadata(label,records)
        text = canonical(value)[:-1].decode()
        result = dict(content=[dict(type="text",text=text)],isError=label=="artifact")
        if label=="artifact":
            result.update(structuredContent=value)
        msg["result"] = result
    return b"\n".join(map(encode,(INIT,msg,PING)))+b"\n"


def validate(item,records):
    label = item["name"]
    need(32768<=item["bytes"]<=65536 and item["input_sha256"]==inputs.INPUTS[label],"service selector")
    out = rpc.decode(item["compressed"],item["bytes"])
    need(pin(out)==item["result_sha256"] and pin(out[32768:])==item["payload_sha256"],"result identity")
    steps = unpack_from("<Q",out,64)[0]
    op = unpack_from("<Q",out,136)[0]
    need(1<=steps<240,"outer event count")
    events = [unpack_from("<8Q",out,256+i*64) for i in range(steps)]
    roles = [e[0] for e in events]
    need(roles[:2]==[9,7] and roles.count(4)>0 and roles.count(2)>=3 and roles.count(3)>=3, "native RPC dispatch")
    if label!="interrupted":
        need(events[-1][:4]==(1,6,6,100) and events[-1][7]==len(out),"all lines drained")
    if label in WRITES:
        interrupted = label=="interrupted"
        need(op==(1 if interrupted else 2),"native begin and finish continuations")
        begin = unpack_from("<512Q",out,16000)
        need(begin[33:35]==(0,7) and begin[57]>0 and begin[96]==1 and begin[64+278]>=1 and
             begin[64+82]>=4 and begin[64+276]>=2 and begin[64+113]>=2,"session begin, entropy, clocks and writes")
        current = record(label,out[20096:20352],False)
        need(not any(r["request_id"]==current["request_id"] for r in records),"fresh identity")
        syncs = begin[64+82]
        if interrupted:
            need(out[24000:28352]==bytes(4352) and 10 not in roles and 11 not in roles,
                 "stopped after reservation before processing")
        else:
            end = unpack_from("<512Q",out,24000)
            need(end[33:35]==(0,8) and end[57]>0 and end[64+82]>=4 and end[64+38]==2 and
                 end[64+113]>=1 and roles.count(10)==1 and roles.count(5)>0, "session complete and fsync")
            final = record(label,out[28096:28352],True)
            need(current==dict(final,state="unknown",elapsed_ms=None),"same native request and initial time")
            current = final
            syncs += end[64+82]
            if label=="artifact":
                need(roles.count(11)==1 and roles.count(12)==3 and roles.count(13)==1,
                     "admission, streaming request digest and output-schema validation")
                need([(t[0],t[1]) for t in events if t[0]>=10] ==
                     [(10,0),(11,4294967265),(12,0),(12,0),(12,32),(13,0)],
                     "valid input, explicit catalog mismatch, digest phases and valid output")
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
    need(replies(label,records)==out[32768:],"all JSON-RPC reply bytes "+label)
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
        if code is not None:
            timing = pack("<3Q",len(out),ns,0) if android else pack("<3Q",ns,item["syncs"],item["sync_ns"])
            raw = code+timing+out+code
            need(pin(code)==item["loaded_sha256"] and pin(raw)==item["stream_sha256"],"full native observation")
            if android:
                parts.extend((raw,observed))
    return records,b"".join(parts)
