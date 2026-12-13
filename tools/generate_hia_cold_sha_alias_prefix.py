"""HIA-owned bounded AMD64 encoding of the original cold SHA alias prefix.

The host supplies typed instruction records, never assembled machine bytes.
HIA owns register encoding, labels, short branches, and the two rel32 holes.
The retained .S is used only by independent source controls.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path
import struct

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/cold_sha256_alias_prefix.hepta"
MAGIC = int.from_bytes(b"HIASAP01", "little")
INVALID, NO_SPACE = 0xffffffff, 0xfffffffe
MAX_RECORDS, MAX_LABELS, MAX_CODE = 64, 8, 512
LABEL, TEST, MOV, ADD, CMP, JCC, JMP, EXTERNAL = range(8)
START, OLD, FAST, SOURCE_OUTPUT, SOURCE_STATE = range(5)

# Register IDs are the AMD64 encoding numbers. Branch records name labels;
# their displacement bytes and REX/ModRM fields are computed only by HIA.
RECORDS = (
    (LABEL, START, 0),
    (TEST, 6, 6), (JCC, 4, OLD),
    (TEST, 1, 1), (JCC, 4, OLD),
    (TEST, 9, 9), (JCC, 4, OLD),
    (MOV, 10, 7), (ADD, 10, 6), (JCC, 2, OLD),
    (MOV, 11, 2), (ADD, 11, 1), (JCC, 2, OLD),
    (CMP, 10, 2), (JCC, 6, SOURCE_OUTPUT),
    (CMP, 11, 7), (JCC, 6, SOURCE_OUTPUT), (JMP, OLD, 0),
    (LABEL, SOURCE_OUTPUT, 0),
    (MOV, 11, 8), (ADD, 11, 9), (JCC, 2, OLD),
    (CMP, 10, 8), (JCC, 6, SOURCE_STATE),
    (CMP, 11, 7), (JCC, 6, SOURCE_STATE), (JMP, OLD, 0),
    (LABEL, SOURCE_STATE, 0),
    (MOV, 10, 2), (ADD, 10, 1),
    (CMP, 10, 8), (JCC, 6, FAST), (CMP, 11, 2), (JCC, 6, FAST),
    (LABEL, OLD, 0), (EXTERNAL, 0, 0),
    (LABEL, FAST, 0), (EXTERNAL, 1, 0),
)

HIA = '''def encode(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32:
        return 4294967295
    if uint(s, 0) != MAGIC or uint(s, 24) != 0:
        return 4294967295
    count = uint(s, 8)
    labels = uint(s, 16)
    if count == 0 or count > 64 or labels == 0 or labels > 8:
        return 4294967295
    if length(s) != 32 + count * 24:
        return 4294967295
    seen = 0
    roles = 0
    size = 0
    old_hole = 0
    fast_hole = 0
    index = 0
    while index < count:
        at = 32 + index * 24
        kind = uint(s, at)
        a = uint(s, at + 8)
        b = uint(s, at + 16)
        if kind == 0:
            if a >= labels or b != 0:
                return 4294967295
            bit = 1 << a
            if (seen & bit) != 0:
                return 4294967295
            seen = seen | bit
        else:
            if kind <= 4:
                if a > 15 or b > 15:
                    return 4294967295
            else:
                if kind == 5:
                    if (a != 2 and a != 4 and a != 6) or b >= labels:
                        return 4294967295
                else:
                    if kind == 6:
                        if a >= labels or b != 0:
                            return 4294967295
                    else:
                        if kind != 7 or a > 1 or b != 0:
                            return 4294967295
                        bit = 1 << a
                        if (roles & bit) != 0:
                            return 4294967295
                        roles = roles | bit
                        if a == 0:
                            old_hole = size + 1
                        else:
                            fast_hole = size + 1
        size = size + width(kind)
        if size > 512:
            return 4294967295
        index = index + 1
    if seen != (1 << labels) - 1 or roles != 3:
        return 4294967295
    position = 0
    index = 0
    while index < count:
        at = 32 + index * 24
        kind = uint(s, at)
        if kind == 5 or kind == 6:
            destination = uint(s, at + 8)
            if kind == 5:
                destination = uint(s, at + 16)
            target = label_position(s, count, destination)
            if relative(target, position + 2) > 255:
                return 4294967295
        position = position + width(kind)
        index = index + 1
    if length(o) < 24 + size:
        return 4294967294
    put(o, 0, size, 8)
    put(o, 8, old_hole, 8)
    put(o, 16, fast_hole, 8)
    position = 0
    index = 0
    while index < count:
        at = 32 + index * 24
        kind = uint(s, at)
        a = uint(s, at + 8)
        b = uint(s, at + 16)
        if kind != 0:
            if kind <= 4:
                store(o, 24 + position, 72 | ((b >> 3) << 2) | (a >> 3))
                store(o, 25 + position, opcode(kind))
                store(o, 26 + position, 192 | ((b & 7) << 3) | (a & 7))
            else:
                if kind == 5:
                    store(o, 24 + position, 112 + a)
                    store(o, 25 + position, relative(label_position(s, count, b), position + 2))
                else:
                    if kind == 6:
                        store(o, 24 + position, 235)
                        store(o, 25 + position, relative(label_position(s, count, a), position + 2))
                    else:
                        store(o, 24 + position, 233)
                        put(o, 25 + position, 0, 4)
        position = position + width(kind)
        index = index + 1
    return 24 + size

def width(kind:u64) -> u64:
    if kind == 0:
        return 0
    if kind <= 4:
        return 3
    if kind <= 6:
        return 2
    return 5

def opcode(kind:u64) -> u64:
    if kind == 1:
        return 133
    if kind == 2:
        return 137
    if kind == 3:
        return 1
    return 57

def label_position(s:readbuf, count:u64, label:u64) -> u64:
    index = 0
    position = 0
    while index < count:
        at = 32 + index * 24
        kind = uint(s, at)
        if kind == 0 and uint(s, at + 8) == label:
            return position
        position = position + width(kind)
        index = index + 1
    return 18446744073709551615

def relative(target:u64, next:u64) -> u64:
    if target >= next:
        delta = target - next
        if delta > 127:
            return 4294967295
        return delta
    delta = next - target
    if delta > 128:
        return 4294967295
    return 256 - delta

def uint(s:readbuf, at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s, at + index) << (8 * index))
        index = index + 1
    return value

def put(o:mutbuf, at:u64, value:u64, size:u64) -> u64:
    index = 0
    while index < size:
        store(o, at + index, (value >> (8 * index)) & 255)
        index = index + 1
    return 0
'''


def source_program():
    return HIA.replace("MAGIC", str(MAGIC))


def document():
    # Retain the original checked HIA authoring language and its complete CFG
    # checks. Importing here avoids an author cycle when the old packer calls us.
    from tools.generate_hia_cold_sha_alias import document as checked_document
    return checked_document(source_program(), "cold_sha256_alias_prefix")


def packet(records=RECORDS, *, labels=5):
    return (struct.pack("<4Q", MAGIC, len(records), labels, 0)
            + b"".join(struct.pack("<3Q", *row) for row in records))


@lru_cache(maxsize=1)
def checked_image(raw):
    return assemble_program(raw)


def invoke(payload, capacity=24 + MAX_CODE, *, root=ROOT):
    """Execute the actual physical HIA author; no machine encoding is in Python."""
    path = Path(root) / SOURCE
    raw = path.read_bytes()
    if raw != render_assembly(document()).encode():
        raise ValueError("current cold SHA prefix HIA differs from its complete author")
    checked = checked_image(raw)
    source = _Owner(-61, bytearray(payload))
    output = _Owner(-62, bytearray(b"\xa5" * capacity))
    workspace = _Owner(-63, bytearray(b"\x5a" * 32))
    machine = _Machine(checked, 2000000, 64 << 20, None, 256)
    result = machine.invoke(checked.as_dict()["functions"][0],
                            [_View(source, False), _View(output, True), _View(workspace, True)])[0]
    if source.data != bytearray(payload) or workspace.data != bytearray(b"\x5a" * 32):
        raise ValueError("HIA prefix encoder changed input or unused workspace")
    if path.read_bytes() != raw:
        raise ValueError("current cold SHA prefix HIA changed during execution")
    return result, bytes(output.data)


def template(*, root=ROOT):
    result, output = invoke(packet(), root=root)
    if not 34 <= result <= 24 + MAX_CODE:
        raise ValueError("HIA prefix encoder rejected its original structured instruction records")
    size, old, fast = struct.unpack_from("<3Q", output)
    if result != 24 + size or output[result:] != b"\xa5" * (len(output) - result):
        raise ValueError("HIA prefix encoder returned a different bounded frame")
    code = output[24:result]
    if (old == fast or any(not 1 <= at <= len(code) - 4 for at in (old, fast))
            or any(code[at - 1:at + 4] != b"\xe9" + bytes(4) for at in (old, fast))):
        raise ValueError("HIA prefix external jump holes differ")
    return code, old, fast


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    target = ROOT / SOURCE
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit("cold SHA prefix HIA source differs")
    else:
        target.write_bytes(raw)
    print(SOURCE, len(raw))


if __name__ == "__main__":
    main()
