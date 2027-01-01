"""Author the bounded production Record JSON codec without changing frozen audit owners.

The source owns valid Record object/sequence decoding, full u128 values, the
three DurableState variants (including externally tagged unit maps), borrowed
wire spans and Serde-compatible compact JSON rendering. Authoring is not native
qualification. Rust retains the original negative diagnostic error carrier.
"""
import argparse
import hashlib
import json
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_mcp_json_decode import source_program as json_source
from tools.generate_hia_mcp_service import document as author_document

MAX_RECORD_BYTES = 2048
PACKET_BYTES = 128
WORKSPACE_BYTES = 16384
OUTPUT_BYTES = MAX_RECORD_BYTES * 6 + 512
NONE = (1 << 64) - 1
MAGIC = int.from_bytes(b"HARC0001", "little")
SOURCE = r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) < 16384 or length(o) < 12800:
        return 4294967294
    operation = get(w,0)
    if operation == 0:
        if length(s) > 2048:
            return 2
        return audit_decode(s,o,w)
    if operation == NONE:
        if length(s) < 128:
            return 4294967295
        if length(s) > 2176:
            return 2
        return audit_encode(s,o,w)
    return 4294967295

def audit_decode(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    # Every accepted Record has at most eight nodes, including a unit-enum map.
    # Larger/deeper graphs cannot match the original scalar-field schema.
    put(w,48,8)
    put(w,56,8)
    result = widen(decode_json(s,o,w))
    if result >= 4294967292:
        return 1
    if get(o,0) != JSON_MAGIC or get(o,8) == 0:
        return 4294967295
    index = 0
    while index < 6:
        put(w,index*8,NONE)
        index = index+1
    kind = get(o,64)
    if kind == 6:
        seen = 0
        child = get(o,88)
        while child != NONE:
            row = 64+child*72
            key = audit_key(o,get(o,row+40),get(o,row+48))
            if key == 0:
                return 1
            bit = 1 << (key-1)
            if (seen & bit) != 0:
                return 1
            seen = seen | bit
            put(w,(key-1)*8,row)
            child = get(o,row+16)
        if (seen & 31) != 31:
            return 1
    elif kind == 5:
        if get(o,96) != 6:
            return 1
        child = get(o,88)
        index = 0
        while index < 6:
            if child == NONE:
                return 4294967295
            row = 64+child*72
            put(w,index*8,row)
            child = get(o,row+16)
            index = index+1
        if child != NONE:
            return 4294967295
    else:
        return 1
    index = 0
    while index < 128:
        store(w,8192+index,0)
        index = index+1
    put(w,8192,MAGIC)
    put(w,8200,1)
    put(w,8304,length(s))
    at = 8320
    index = 0
    while index < 3:
        row = get(w,index*8)
        if row == NONE or get(o,row) != 4:
            return 1
        size = get(o,row+32)
        if size > 2048 or at+size > 10368:
            return 4294967295
        put(w,8256+index*8,size)
        start = get(o,row+24)
        offset = 0
        while offset < size:
            store(w,at+offset,byte(o,start+offset))
            offset = offset+1
        raw = get(o,row+56)
        raw_size = get(o,row+64)
        borrowed = NONE
        if raw_size == size+2 and raw+raw_size <= length(s):
            borrowed = raw+1
            offset = 0
            while offset < size:
                if byte(s,raw+1+offset) == 92 or byte(s,raw+1+offset) != byte(o,start+offset):
                    borrowed = NONE
                offset = offset+1
        put(w,8280+index*8,borrowed)
        at = at+size
        index = index+1
    state = get(w,24)
    state_kind = get(o,state)
    state_value = NONE
    if state_kind == 4:
        state_value = audit_state(o,get(o,state+24),get(o,state+32))
    elif state_kind == 6:
        if get(o,state+32) == 1:
            child = get(o,state+24)
            if child != NONE:
                row = 64+child*72
                if get(o,row) == 0 and get(o,row+16) == NONE:
                    state_value = audit_state(o,get(o,row+40),get(o,row+48))
    if state_value == NONE:
        return 1
    put(w,8216,state_value)
    if audit_unsigned(s,o,w,get(w,32),8224) == False:
        return 1
    elapsed = get(w,40)
    if elapsed != NONE:
        if get(o,elapsed) != 0:
            if audit_unsigned(s,o,w,elapsed,512) == False or get(w,520) != 0:
                return 1
            put(w,8240,1)
            put(w,8248,get(w,512))
    put(w,8208,at-8192)
    index = 0
    while index < at-8192:
        store(o,index,byte(w,8192+index))
        index = index+1
    return 0

def audit_unsigned(s:readbuf,o:mutbuf,w:mutbuf,row:u64,target:u64) -> bool:
    if row == NONE or get(o,row) != 3:
        return False
    start = get(o,row+24)
    size = get(o,row+32)
    if size == 0 or size > 39 or start > length(s) or size > length(s)-start:
        return False
    lo = 0
    hi = 0
    index = 0
    while index < size:
        ch = byte(s,start+index)
        if ch < 48 or ch > 57:
            return False
        digit = ch-48
        if hi > 1844674407370955161 or (hi == 1844674407370955161 and lo > 11068046444225730969):
            return False
        if hi == 1844674407370955161 and lo == 11068046444225730969 and digit > 5:
            return False
        lower = (lo & 4294967295)*10+digit
        upper = (lo >> 32)*10+(lower >> 32)
        lo = (upper << 32) | (lower & 4294967295)
        hi = hi*10+(upper >> 32)
        index = index+1
    put(w,target,lo)
    put(w,target+8,hi)
    return True

def audit_load(s:readbuf,index:u64) -> u64:
    value = 0
    offset = 0
    while offset < 8:
        value = value | (byte(s,index+offset) << (offset*8))
        offset = offset+1
    return value

def audit_part(o:mutbuf,index:u64,size:u64) -> u64:
    value = 0
    offset = 0
    while offset < size:
        value = value | (byte(o,index+offset) << (offset*8))
        offset = offset+1
    return value

def audit_encode(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if audit_load(s,0) != MAGIC or audit_load(s,8) != 1 or audit_load(s,16) != length(s):
        return 4294967295
    state = audit_load(s,24)
    present = audit_load(s,48)
    elapsed = audit_load(s,56)
    if state > 2 or present > 1 or (present == 0 and elapsed != 0):
        return 4294967295
    if audit_load(s,88) != NONE or audit_load(s,96) != NONE or audit_load(s,104) != NONE:
        return 4294967295
    if audit_load(s,112) != 0 or audit_load(s,120) != 0:
        return 4294967295
    cursor = 128
    index = 0
    while index < 3:
        size = audit_load(s,64+index*8)
        if cursor > length(s) or size > length(s)-cursor:
            return 4294967295
        cursor = cursor+size
        index = index+1
    if cursor != length(s):
        return 4294967295
    at = audit_text_id(o,0)
    cursor = 128
    size = audit_load(s,64)
    at = audit_quote(s,o,cursor,size,at)
    cursor = cursor+size
    at = audit_text_owner(o,at)
    size = audit_load(s,72)
    at = audit_quote(s,o,cursor,size,at)
    cursor = cursor+size
    at = audit_text_tool(o,at)
    size = audit_load(s,80)
    at = audit_quote(s,o,cursor,size,at)
    at = audit_text_state(o,at)
    if state == 0:
        at = audit_text_unknown(o,at)
    elif state == 1:
        at = audit_text_completed(o,at)
    else:
        at = audit_text_failed(o,at)
    at = audit_text_time(o,at)
    at = audit_decimal(o,w,at,audit_load(s,32),audit_load(s,40))
    at = audit_text_elapsed(o,at)
    if present == 0:
        at = audit_text_null(o,at)
    else:
        at = audit_decimal(o,w,at,elapsed,0)
    store(o,at,125)
    put(w,8,at+1)
    return 0

def audit_quote(s:readbuf,o:mutbuf,start:u64,size:u64,at:u64) -> u64:
    store(o,at,34)
    at = at+1
    index = 0
    while index < size:
        point = byte(s,start+index)
        if point == 34 or point == 92:
            store(o,at,92)
            store(o,at+1,point)
            at = at+2
        elif point == 8 or point == 9 or point == 10 or point == 12 or point == 13:
            store(o,at,92)
            letter = 98
            if point == 9:
                letter = 116
            elif point == 10:
                letter = 110
            elif point == 12:
                letter = 102
            elif point == 13:
                letter = 114
            store(o,at+1,letter)
            at = at+2
        elif point < 32:
            store(o,at,92)
            store(o,at+1,117)
            store(o,at+2,48)
            store(o,at+3,48)
            store(o,at+4,audit_hex(point >> 4))
            store(o,at+5,audit_hex(point & 15))
            at = at+6
        else:
            store(o,at,point)
            at = at+1
        index = index+1
    store(o,at,34)
    return at+1

def audit_hex(value:u64) -> u64:
    if value < 10:
        return value+48
    return value+87

def audit_decimal(o:mutbuf,w:mutbuf,at:u64,lo:u64,hi:u64) -> u64:
    if lo == 0 and hi == 0:
        store(o,at,48)
        return at+1
    count = 0
    while lo != 0 or hi != 0:
        part = hi >> 32
        a = part // 10
        rem = part % 10
        part = (rem << 32)+(hi & 4294967295)
        b = part // 10
        rem = part % 10
        part = (rem << 32)+(lo >> 32)
        c = part // 10
        rem = part % 10
        part = (rem << 32)+(lo & 4294967295)
        d = part // 10
        rem = part % 10
        hi = (a << 32)|b
        lo = (c << 32)|d
        store(w,4096+count,48+rem)
        count = count+1
    while count != 0:
        count = count-1
        store(o,at,byte(w,4096+count))
        at = at+1
    return at
'''

def source_program():
    source = SOURCE.replace("JSON_MAGIC", "5208772604367785521")
    source = source.replace("MAGIC", str(MAGIC)).replace("NONE", str(NONE))
    for function, values in (
        ("key", ("request_id", "owner", "tool_name", "state", "accepted_unix_ms", "elapsed_ms")),
        ("state", ("unknown", "completed", "failed")),
    ):
        source += f"\ndef audit_{function}(o:mutbuf,at:u64,size:u64) -> u64:\n"
        for index, name in enumerate(values):
            raw = name.encode()
            checks = [
                f"(audit_part(o,at+{offset},{len(raw[offset:offset+8])}) ^ "
                f"{int.from_bytes(raw[offset:offset+8], 'little')})"
                for offset in range(0, len(raw), 8)
            ]
            value = index + 1 if function == "key" else index
            source += f"    if size == {len(raw)} and (" + " | ".join(checks) + f") == 0:\n        return {value}\n"
        source += f"    return {0 if function == 'key' else NONE}\n"
    literals = {
        "id": b'{"request_id":', "owner": b',"owner":', "tool": b',"tool_name":',
        "state": b',"state":', "time": b',"accepted_unix_ms":', "elapsed": b',"elapsed_ms":',
        "unknown": b'"unknown"', "completed": b'"completed"', "failed": b'"failed"', "null": b"null",
    }
    for name, raw in literals.items():
        source += f"\ndef audit_text_{name}(o:mutbuf,at:u64) -> u64:\n"
        for offset, value in enumerate(raw):
            source += f"    store(o,at+{offset},{value})\n"
        source += f"    return at+{len(raw)}\n"
    return source + json_source(wire_spans=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("author output must be a fresh directory")
    args.output.mkdir(parents=True)
    pseudo = source_program()
    document = author_document(pseudo, "request_audit_record_json_v1")
    assembly = render_assembly(document).encode()
    (args.output / "request_audit_record_json_v1.pseudo").write_text(pseudo)
    (args.output / "request_audit_record_json_v1.hepta").write_bytes(assembly)
    report = {
        "schema": "hepta.request-audit-record-json.author.v1",
        "source": {"bytes":len(assembly),"sha256":hashlib.sha256(assembly).hexdigest()},
        "author_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "functions": len(document["functions"]), "authoring_cfg": "Core compact_authoring_cfg with ordinary verifier",
        "original_record_byte_bound": MAX_RECORD_BYTES, "packet_header_bytes": PACKET_BYTES,
        "workspace_bytes": WORKSPACE_BYTES, "output_bytes": OUTPUT_BYTES,
        "native_executed": False, "frozen_a58_differential_passed": False,
        "production_integrated": False, "whole_runtime_replaced": False,
        "diagnostic_error_carrier": "original Serde Err only after native schema rejection; no successful Rust fallback",
    }
    (args.output / "author.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps({key: report[key] for key in ("source","functions","native_executed")}),flush=True)

if __name__ == "__main__":
    main()
