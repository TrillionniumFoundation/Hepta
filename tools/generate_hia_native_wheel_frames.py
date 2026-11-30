"""Author the bounded native wheel coordinator's pure request/check owner.

This is a development author. The generated HIA policy runs inside a native
source kit and owns every length, equality and byte-layout decision below.
"""
from pathlib import Path
import argparse


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = "examples/hia_bootstrap/native_wheel_frames.hepta"
WRITER_DRIVER_PATH = "examples/hia_bootstrap/native_wheel_writer_driver.hepta"
FRAME_MAGIC = int.from_bytes(b"HIAWFR01", "little")
COLD_MAGIC = int.from_bytes(b"HIACLD01", "little")
PACK_MAGIC = int.from_bytes(b"HIAWSP01", "little")

SOURCE = r'''def policy(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 256:
        return 17
    phase = get(w, 0)
    mode = get(w, 16)
    if phase == 0 and mode == 0:
        if length(s) != 21 or uint(s, 0) != 1 or uint(s, 8) != 5:
            return 16
        if byte(s, 16) != 98 or byte(s, 17) != 117 or byte(s, 18) != 105 or byte(s, 19) != 108 or byte(s, 20) != 100:
            return 16
        put(w, 16, 1)
        return 0
    if phase == 2 and mode == 3:
        return 3
    if phase != 1 or mode != 1:
        return 16
    size = frame(s, o, w)
    if size == 4294967294:
        return 17
    if size == 4294967295:
        return 16
    put(w, 88, size)
    put(w, 16, 3)
    return 0

def frame(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    size = length(s)
    if size < 32 or size > 67108864 or uint(s, 0) != FRAME_MAGIC:
        return 4294967295
    operation = uint(s, 8)
    a = uint(s, 16)
    b = uint(s, 24)
    if operation == 3:
        if a == 0 or a > 1048576 or b != 0 or a != size - 32:
            return 4294967295
        if length(o) < size:
            return 4294967294
        put(o, 0, PACK_MAGIC)
        put(o, 8, a)
        put(o, 16, 0)
        put(o, 24, 0)
        copy(s, o, 32, 32, a)
        return size
    if operation == 5:
        return cold_mutation(s, o, a, b)
    if a == 0 or b == 0 or a > size - 32 or b != size - 32 - a:
        return 4294967295
    if length(o) < b:
        return 4294967294
    if operation == 1:
        if same(s, 32, a, 32 + a, b) == 1:
            return 4294967295
    elif operation == 2:
        if b < 176 or b > 4194304 or elf(s, 32 + a, b) == 0:
            return 4294967295
        if same(s, 32, a, 32 + a, b) == 1:
            return 4294967295
    elif operation == 4:
        if a > 1048576 or b <= 176 or b > a + 65536 or elf(s, 32 + a, b) == 0:
            return 4294967295
        if b < a or same(s, 32, a, 32 + b, a) == 0:
            return 4294967295
    else:
        return 4294967295
    copy(s, o, 0, 32 + a, b)
    return b

def cold_mutation(s:readbuf, o:mutbuf, variant:u64, size:u64) -> u64:
    if variant != 1 and variant != 2:
        return 4294967295
    if size < 64 or size != length(s) - 32 or uint(s, 32) != COLD_MAGIC:
        return 4294967295
    cold = uint(s, 40)
    inventory = uint(s, 48)
    contract = uint(s, 56)
    if cold > size - 64 or inventory > size - 64 - cold or contract != size - 64 - cold - inventory:
        return 4294967295
    if inventory < 56 or contract == 0 or length(o) < size:
        return 4294967295
    offset = 32
    if variant == 2:
        offset = 64 + cold + 24
    copy(s, o, 0, 32, size)
    store(o, offset, byte(s, 32 + offset) ^ 1)
    return size

def elf(s:readbuf, at:u64, size:u64) -> u64:
    if size < 176 or at > length(s) or size > length(s) - at:
        return 0
    if byte(s, at) != 127 or byte(s, at + 1) != 69 or byte(s, at + 2) != 76 or byte(s, at + 3) != 70:
        return 0
    if byte(s, at + 4) != 2 or byte(s, at + 5) != 1 or byte(s, at + 6) != 1:
        return 0
    return 1

def same(s:readbuf, a:u64, an:u64, b:u64, bn:u64) -> u64:
    if an != bn:
        return 0
    i = 0
    while i + 8 <= an:
        if uint(s, a + i) != uint(s, b + i):
            return 0
        i = i + 8
    while i < an:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def copy(s:readbuf, o:mutbuf, target:u64, source:u64, count:u64) -> u64:
    i = 0
    while i + 8 <= count:
        put(o, target + i, uint(s, source + i))
        i = i + 8
    while i < count:
        store(o, target + i, byte(s, source + i))
        i = i + 1
    return 0

def uint(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | byte(s, at + i) << (i * 8)
        i = i + 1
    return value

def get(w:mutbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | byte(w, at + i) << (i * 8)
        i = i + 1
    return value

def put(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value >> (i * 8) & 255)
        i = i + 1
    return 0
'''

# Source-build's mechanical ABI calls the application owner only after the
# policy has selected it (phase 2/result 2), provided the exact frame (phase 4)
# and then received the actual application return in state+72 (phase 5).
# This explicit driver replaces the former Python ctypes packer invocation.
WRITER_DRIVER = r'''def policy(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 256:
        return 17
    phase = get(w, 0)
    mode = get(w, 16)
    if phase == 0 and mode == 0:
        if length(s) != 21 or uint(s, 0) != 1 or uint(s, 8) != 5:
            return 16
        if byte(s, 16) != 98 or byte(s, 17) != 117 or byte(s, 18) != 105 or byte(s, 19) != 108 or byte(s, 20) != 100:
            return 16
        put(w, 16, 1)
        return 0
    if phase == 1 and mode == 1:
        if length(s) < 33 or uint(s, 0) != PACK_MAGIC or uint(s, 16) != 0 or uint(s, 24) != 0:
            return 16
        size = uint(s, 8)
        if size == 0 or size > 1048576 or length(s) != 32 + size:
            return 16
        put(w, 40, length(s))
        put(w, 16, 2)
        return 0
    if length(s) != get(w, 40):
        return 16
    if phase == 2 and mode == 2:
        put(w, 16, 6)
        return 2
    if phase == 4 and mode == 6:
        if length(o) < length(s):
            return 17
        copy(s, o, 0, 0, length(s))
        put(w, 80, length(s))
        put(w, 16, 8)
        return 0
    if phase == 5 and mode == 8:
        size = get(w, 72)
        if size < 176 or size > uint(s, 8) + 65536 or size > length(o):
            return 18
        put(w, 88, size)
        put(w, 16, 7)
        return 0
    return 16
'''


def policy_source():
    result = SOURCE
    for name, value in (("FRAME_MAGIC", FRAME_MAGIC), ("COLD_MAGIC", COLD_MAGIC),
                        ("PACK_MAGIC", PACK_MAGIC)):
        result = result.replace(name, str(value))
    return result


def render():
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_artifact_publication import document
    return render_assembly(document(policy_source(), "native_wheel_frames"))


def writer_driver_source():
    helpers = SOURCE[SOURCE.index('\ndef copy('):]
    return (WRITER_DRIVER + helpers).replace('PACK_MAGIC', str(PACK_MAGIC))


def render_writer_driver():
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_artifact_publication import document
    return render_assembly(document(writer_driver_source(), 'native_wheel_writer_driver'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, expected in ((SOURCE_PATH, render().encode()),
                           (WRITER_DRIVER_PATH, render_writer_driver().encode())):
        path = ROOT / name
        if args.check:
            if path.read_bytes() != expected:
                raise ValueError("native wheel frame owner is stale: " + name)
        else:
            path.write_bytes(expected)
        print(name, len(expected))


if __name__ == "__main__":
    main()
