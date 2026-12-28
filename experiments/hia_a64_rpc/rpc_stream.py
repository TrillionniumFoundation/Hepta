"""Check and reconstruct both the RPC control state and the physical owner report."""
from base64 import b64encode,b64decode
from struct import unpack_from,pack
import zlib
import cases
from flow import pin,need

TRACE,LOG = 32768,24000


def header(blob):
    return b64encode(zlib.compress(blob,9)).decode()


def decode(text,n):
    compressed = b64decode(text,validate=True)
    need(len(compressed) <= 4096,"bounded header")
    decoder = zlib.decompressobj()
    data = decoder.decompress(compressed,n+1)
    need(len(data)==n and decoder.eof and not decoder.unused_data,"one bounded state")
    return data


def check(out,case,diagnostics=False):
    name,src,spec,status = case
    rpc = src is None
    start = LOG if rpc else 0
    cut = TRACE if rpc else 4096
    need(len(out) >= cut,"complete control trace "+name)
    fields = unpack_from("<512Q",out,start)
    if diagnostics and fields[33] != status:
        print("status mismatch",name,status,fields[32:39],[(i,x) for i,x in enumerate(fields[40:61],1) if x],flush=True)
    need(fields[33] == status and 0 < fields[32] < 30000 and fields[96] == 1,"locked archive "+name)
    if not rpc:
        need(fields[34] == src[0],"direct fixture selector")
        cases.f.verify_reply(name,src[0],spec,out[cut:])
        return cut
    op = spec["op"]
    steps,end = unpack_from("<2Q",out,64)
    need(16 <= steps <= 360 and end == len(out),"RPC lengths")
    events = [unpack_from("<8Q",out,256+k*64) for k in range(steps)]
    roles = [v[0] for v in events]
    need(roles.count(2)==4 and roles.count(3)==4 and roles.count(4) >= 3 and roles.count(8)==1 and
         roles.count(9)==1 and roles.count(7)>=2 and events[-1][:4]==(1,6,6,100) and
         events[-1][7]==end and all(v[4] == int(i>=5) for i,v in enumerate(events)),"RPC pipeline")
    need(unpack_from("<Q",out,136)[0] == op and fields[34] == (6 if op==3 else op) and
         fields[51] and fields[41] and fields[42] and fields[43] and fields[45] and fields[47],
         "real audit owner dispatch")
    if op == 3:
        need(fields[55] and not fields[56],"original hot history")
    else:
        need(fields[56] and fields[58],"original archive")
        if not status:
            need(fields[60] and fields[91] >= 2 and fields[132], "physical index pages and watches")
    expected = cases.reply(spec,status)
    if diagnostics and expected != out[cut:]:
        actual = out[cut:]
        j = next((i for i,(x,y) in enumerate(zip(expected,actual)) if x != y),min(len(actual),len(expected)))
        print("reply mismatch",name,j,pin(expected),pin(actual),len(actual),len(expected),flush=True)
    need(expected == out[cut:],"all protocol and reply bytes "+name)
    return cut


def restored(item,case):
    name,src,spec,status = case
    rpc = src is None
    head = decode(item["header"],TRACE if rpc else 4096)
    payload = cases.reply(spec,status) if rpc else spec or b""
    out = head+payload
    check(out,case)
    need(item["name"] == name and item["status"] == status and item["bytes"] == len(out) and
         item["result_sha256"] == pin(out) and item["payload_sha256"] == pin(payload), "regenerated owner result")
    return out


def snapshots(changed):
    # Both namespaces have the same canonical file bytes at the two checkpoints.
    return [pin(cases.f.file_bytes(i,changed)) for i in range(1,5)]*2


def rebuild(replay,results):
    parts = [replay.reconstruct(results["build"])]
    code = replay.programs["./service"][1]
    for item,case in zip(results["sessions"],cases.records(),strict=True):
        blob = restored(item,case)
        part = code+pack("<3Q",len(blob),item["elapsed_ns"],0)+blob+code
        need(pin(part) == item["stream_sha256"], "full native observation")
        parts.append(part)
        if case[0] in ("publish4","after"):
            parts.extend(s.encode() for s in snapshots(case[0]=="after"))
    return b"".join(parts)
