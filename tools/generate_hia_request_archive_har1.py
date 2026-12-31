"""Author the production HAR1 archive-row codec with the original field domain.

The generated HIA source owns binary framing, identifier parsing/rendering,
full-width integer and stamp conversion, UTF-8 refusal ordering and borrowed
tool spans. The author does not qualify native execution, migration or redb.
"""
import argparse
import hashlib
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_mcp_service import document as author_document

INPUT_BYTES = 352
OUTPUT_BYTES = 416
WORKSPACE_BYTES = 64
INPUT_MAGIC = int.from_bytes(b"HAH1IN01", "little")
OUTPUT_MAGIC = int.from_bytes(b"HAH1OUT1", "little")
SOURCE = r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) < 64 or length(o) < 416:
        return 4294967294
    operation = get(w,0)
    if operation == 0:
        return har_encode(s,o,w)
    if operation == 18446744073709551615:
        return har_view(s,o,w)
    return 4294967295

def get(w:mutbuf,at:u64) -> u64:
    value = byte(w,at)
    value = value | (byte(w,at+1) << 8)
    value = value | (byte(w,at+2) << 16)
    value = value | (byte(w,at+3) << 24)
    value = value | (byte(w,at+4) << 32)
    value = value | (byte(w,at+5) << 40)
    value = value | (byte(w,at+6) << 48)
    value = value | (byte(w,at+7) << 56)
    return value

def put(w:mutbuf,at:u64,value:u64) -> u64:
    store(w,at,value)
    store(w,at+1,value >> 8)
    store(w,at+2,value >> 16)
    store(w,at+3,value >> 24)
    store(w,at+4,value >> 32)
    store(w,at+5,value >> 40)
    store(w,at+6,value >> 48)
    store(w,at+7,value >> 56)
    return value

def har_le(s:readbuf,at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s,at+index) << (index*8))
        index = index+1
    return value

def har_be(s:readbuf,at:u64,size:u64) -> u64:
    value = 0
    index = 0
    while index < size:
        value = (value << 8) | byte(s,at+index)
        index = index+1
    return value

def har_write_be(o:mutbuf,at:u64,size:u64,value:u64) -> u64:
    index = 0
    while index < size:
        store(o,at+size-index-1,value & 255)
        value = value >> 8
        index = index+1
    return 0

def har_digit(value:u64) -> u64:
    if value >= 48 and value <= 57:
        return value-48
    if value >= 97 and value <= 102:
        return value-87
    return 256

def har_hex(value:u64) -> u64:
    if value < 10:
        return value+48
    return value+87

def har_tool(s:readbuf,at:u64,size:u64) -> bool:
    if size == 0 or size > 64:
        return False
    index = 0
    while index < size:
        value = byte(s,at+index)
        if value != 95 and (value < 97 or value > 122):
            return False
        index = index+1
    return True

def har_identity(s:readbuf,at:u64,size:u64) -> u64:
    if size != 64:
        return 5
    index = 0
    while index < 64:
        if har_digit(byte(s,at+index)) == 256:
            return 6
        index = index+1
    return 0

def har_encode(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) != 352:
        return 4294967295
    if har_le(s,0) != INPUT_MAGIC or har_le(s,8) != 1:
        return 4294967295
    state = har_le(s,40)
    present = har_le(s,64)
    elapsed = har_le(s,72)
    if state > 2 or present > 1 or (present == 0 and elapsed != 0):
        return 4294967295
    if har_le(s,96) > 4294967295 or har_le(s,104) > 4294967295:
        return 4294967295
    size = har_le(s,32)
    if har_tool(s,288,size) == False:
        return 4
    result = har_identity(s,160,har_le(s,16))
    if result == 5:
        return 5
    if result == 6:
        return 6
    result = har_identity(s,224,har_le(s,24))
    if result == 5:
        return 5
    if result == 6:
        return 6
    store(o,0,72)
    store(o,1,65)
    store(o,2,82)
    store(o,3,49)
    index = 0
    while index < 32:
        store(o,4+index,(har_digit(byte(s,160+index*2)) << 4) | har_digit(byte(s,161+index*2)))
        store(o,36+index,(har_digit(byte(s,224+index*2)) << 4) | har_digit(byte(s,225+index*2)))
        index = index+1
    unused = har_write_be(o,68,8,har_le(s,56))
    unused = har_write_be(o,76,8,har_le(s,48))
    store(o,84,present)
    unused = har_write_be(o,85,8,elapsed)
    store(o,93,state)
    unused = har_write_be(o,94,8,har_le(s,80))
    unused = har_write_be(o,102,8,har_le(s,88))
    unused = har_write_be(o,110,4,har_le(s,96))
    unused = har_write_be(o,114,4,har_le(s,104))
    index = 0
    while index < 6:
        unused = har_write_be(o,118+index*8,8,har_le(s,112+index*8))
        index = index+1
    store(o,166,size)
    index = 0
    while index < size:
        store(o,167+index,byte(s,288+index))
        index = index+1
    put(w,8,167+size)
    return 0

def har_utf8(s:readbuf,w:mutbuf,at:u64,size:u64) -> bool:
    index = 0
    while index < size:
        first = byte(s,at+index)
        if first < 128:
            index = index+1
        else:
            width = 0
            if first >= 194 and first <= 223:
                width = 2
            elif first >= 224 and first <= 239:
                width = 3
            elif first >= 240 and first <= 244:
                width = 4
            put(w,16,index)
            if width == 0:
                put(w,24,1)
                return False
            part = 1
            while part < width:
                if index+part >= size:
                    put(w,24,0)
                    return False
                value = byte(s,at+index+part)
                invalid = value < 128 or value > 191
                if part == 1:
                    if first == 224 and value < 160:
                        invalid = True
                    if first == 237 and value > 159:
                        invalid = True
                    if first == 240 and value < 144:
                        invalid = True
                    if first == 244 and value > 143:
                        invalid = True
                if invalid:
                    put(w,24,part)
                    return False
                part = part+1
            index = index+width
    put(w,16,0)
    put(w,24,0)
    return True

def har_view(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 167:
        return 1
    if byte(s,0) != 72 or byte(s,1) != 65 or byte(s,2) != 82 or byte(s,3) != 49:
        return 1
    size = byte(s,166)
    if size == 0 or size > 64 or length(s) != 167+size:
        return 1
    present = byte(s,84)
    elapsed = har_be(s,85,8)
    if present > 1 or (present == 0 and elapsed != 0):
        return 2
    state = byte(s,93)
    if state > 2:
        return 3
    if har_utf8(s,w,167,size) == False:
        return 7
    if har_tool(s,167,size) == False:
        return 4
    index = 0
    while index < 416:
        store(o,index,0)
        index = index+1
    put(o,0,OUTPUT_MAGIC)
    put(o,8,1)
    put(o,16,length(s))
    put(o,24,size)
    put(o,32,state)
    put(o,40,present)
    put(o,48,har_be(s,76,8))
    put(o,56,har_be(s,68,8))
    put(o,64,elapsed)
    put(o,72,har_be(s,94,8))
    put(o,80,har_be(s,102,8))
    put(o,88,har_be(s,110,4))
    put(o,96,har_be(s,114,4))
    index = 0
    while index < 6:
        put(o,104+index*8,har_be(s,118+index*8,8))
        index = index+1
    put(o,152,167)
    index = 0
    while index < 32:
        identity = byte(s,4+index)
        owner = byte(s,36+index)
        store(o,160+index,identity)
        store(o,192+index,owner)
        store(o,224+index*2,har_hex(identity >> 4))
        store(o,225+index*2,har_hex(identity & 15))
        store(o,288+index*2,har_hex(owner >> 4))
        store(o,289+index*2,har_hex(owner & 15))
        index = index+1
    index = 0
    while index < size:
        store(o,352+index,byte(s,167+index))
        index = index+1
    put(w,8,416)
    return 0
'''


def source_program():
    return SOURCE.replace("INPUT_MAGIC", str(INPUT_MAGIC)).replace(
        "OUTPUT_MAGIC", str(OUTPUT_MAGIC)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    pseudo = source_program()
    document = author_document(pseudo, "request_archive_har1_v1")
    assembly = render_assembly(document).encode()
    (args.output / "request_archive_har1_v1.pseudo").write_text(pseudo)
    (args.output / "request_archive_har1_v1.hepta").write_bytes(assembly)
    report = {
        "schema": "hepta.request-archive-har1.author.v1",
        "source": {"bytes": len(assembly), "sha256": hashlib.sha256(assembly).hexdigest()},
        "author_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "functions": len(document["functions"]),
        "authoring_cfg": "Core compact_authoring_cfg with ordinary verifier",
        "original_har1_fixed_bytes": 167,
        "original_tool_max_bytes": 64,
        "typed_encode_packet_bytes": INPUT_BYTES,
        "typed_view_packet_bytes": OUTPUT_BYTES,
        "workspace_bytes": WORKSPACE_BYTES,
        "typed_encode_length_policy": "retain complete original lengths; bytes omitted only when that exact field length is already invalid in the original codec",
        "native_executed": False,
        "original_codec_differential_passed": False,
        "migration_qualified": False,
        "production_integrated": False,
        "whole_runtime_replaced": False,
        "diagnostic_error_carrier": "original Utf8Error only after HIA UTF-8 refusal with identical valid_up_to/error_len; no successful Rust fallback",
    }
    (args.output / "author.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("source", "functions", "native_executed")}), flush=True)


if __name__ == "__main__":
    main()
