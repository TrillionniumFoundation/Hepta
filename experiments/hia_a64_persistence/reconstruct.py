"""Recreate whole measured records from canonical fixtures and captured control fields."""
from struct import pack
from flow import pin, need
import model
import fixtures_local as f


def unpacked(record, case):
    name, src, expected, status = case
    fields = record["fields"]
    need(fields == sorted(fields) and len(set(i for i,x in fields)) == len(fields) and
         all(type(i) == int and 32 <= i < 512 and type(x) == int and 0 < x < 2**64 for i,x in fields),
         "bounded field list")
    values = dict(fields)
    need(record["name"] == name and record["source_sha256"] == pin(src) and
         values.get(33,0) == record["status"] == status and values[34] == src[0] and
         0 < values[32] < 30000, "expected transition")
    data = model.payload(expected)
    f.verify_reply(name,src[0],expected,data)
    out = pack("<512Q",*[values.get(i,0) for i in range(512)])+data
    need(record["payload_sha256"] == pin(data) and record["result_sha256"] == pin(out) and
         len(out) == record["reported"], "complete durable reply")
    return out


def rebuild(replay, observed):
    parts = [replay.reconstruct(observed["build"])]
    code = replay.programs["./service"][1]
    for item, case in zip(observed["records"], replay.events, strict=True):
        out = unpacked(item,case)
        segment = code+pack("<3Q",len(out),item["elapsed_ns"],0)+out+code
        need(pin(segment) == item["stream_sha256"], "observer record")
        parts.append(segment)
        if item["name"] in ("publish4","after"):
            parts.extend(pin(f.file_bytes(i,item["name"]=="after")).encode() for i in range(1,5))
    return b"".join(parts)
