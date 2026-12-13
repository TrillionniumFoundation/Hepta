"""Bind immutable operator selection to the actual native Worker compiler."""
from __future__ import annotations
import ast
from pathlib import Path
import re
import struct
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_compiler_product as product
from tools.generate_hia_controller_install import LINK_SOURCE
from tools.generate_hia_release_collection_release import template
from tools.generate_hia_system_jobctl_request import document
ROOT=Path(__file__).resolve().parents[1]
SOURCE="examples/hia_bootstrap/worker_compiler_bound.hepta"
PACKER_SOURCE="examples/hia_bootstrap/worker_compiler_bound_packer.hepta"
ADAPTER="tools/hia_worker_compiler_bound_syscalls.S"
REQUEST_MAGIC=b"HIAWCE01"
CONFIG_MAGIC=b"HIAWCB01"
RESULT_MAGIC=b"HIAWCER1"
PACKER_MAGIC=b"HIAWCEK1"
CONFIG_LIMIT=262144
INPUT_LIMIT=8388608+16384+64
CALLS=(("policy_hole",0),("stage_hole",1),("sha_hole",2),("config_hole",3))
C=dict(product.C,B=1300000,FROZEN=3700000,FROZEN_SIZE=3699984,NAMES=2900000,
 BOUND_MAGIC=int.from_bytes(REQUEST_MAGIC,"little"),BOUND_RESULT=int.from_bytes(RESULT_MAGIC,"little"),
 CONFIG_MAGIC=int.from_bytes(CONFIG_MAGIC,"little"))
BOOTSTRAP=r'''
def bound_start(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    constants(w)
    if length(s) < 69 or length(s) > 8405056 or uint(s, 0) != BOUND_MAGIC or uint(s, 8) == 0:
        return finish(o, w, 65)
    core = uint(s, 16)
    names = uint(s, 24)
    if core < 2 or core > 8388608 or names < 3 or names > 16384 or length(s) != 64 + core + names:
        return finish(o, w, 65)
    i = 32
    while i < 64:
        if byte(s, i) != 0:
            return finish(o, w, 65)
        i = i + 1
    if byte(s, 64) != 123 or byte(s, 63 + core) != 125:
        return finish(o, w, 65)
    present = core >= 11 and uint(s, 65) == 8319400234614023458 and byte(s, 73) == 34 and byte(s, 74) == 58
    if present == False and (core < 13 or uint(s, 65) != 8028075781168391714 or uint(s, 73) & 4294967295 != 975336302):
        return finish(o, w, 65)
    extent = get(w, FROZEN_SIZE)
    root = get(w, FROZEN + 8)
    selection = get(w, FROZEN + 16)
    runner = get(w, FROZEN + 24)
    if extent < 131 or extent > 262144 or get(w, FROZEN) != CONFIG_MAGIC:
        return finish(o, w, 65)
    if root == 0 or root > 4095 or selection == 0 or selection > 16384 or runner < 176:
        return finish(o, w, 65)
    if extent != 128 + root + selection + runner:
        return finish(o, w, 65)
    i = 96
    while i < 128:
        if byte(w, FROZEN + i) != 0:
            return finish(o, w, 65)
        i = i + 1
    if bound_names(s, w, 64 + core, names) == False:
        return finish(o, w, 65)
    put(w, B + 16, uint(s, 8))
    put(w, B + 24, core)
    put(w, B + 32, names)
    put(w, B + 40, choose(present, 0, 1))
    return call(o, w, 1001, 110, 0, 0, 0, 0, 0, 0, 0)

def bound_names(s:readbuf, w:mutbuf, start:u64, size:u64) -> bool:
    if byte(s, start) != 91 or byte(s, start + size - 1) != 93:
        return False
    at = start + 1
    end = start + size - 1
    count = 0
    out = 0
    previous = 0
    previous_size = 0
    while at < end:
        if byte(s, at) != 34 or count == 128:
            return False
        at = at + 1
        first = at
        while at < end and byte(s, at) != 34:
            value = byte(s, at)
            letter = (value >= 65 and value <= 90) or (value >= 97 and value <= 122) or value == 95
            if letter == False and (at == first or value < 48 or value > 57):
                return False
            at = at + 1
        n = at - first
        if at == end or n == 0 or n > 65536 - out - 8:
            return False
        if count != 0:
            i = 0
            common = minimum(n, previous_size)
            while i < common and byte(s, first + i) == byte(s, previous + i):
                i = i + 1
            if (i == common and n <= previous_size) or (i < common and byte(s, first + i) <= byte(s, previous + i)):
                return False
        put(w, NAMES + out, n)
        copy(s, w, NAMES + out + 8, first, n)
        out = out + 8 + n
        count = count + 1
        previous = first
        previous_size = n
        at = at + 1
        if at < end:
            if byte(s, at) != 44 or at + 1 == end:
                return False
            at = at + 1
    put(w, B + 48, count)
    put(w, B + 56, out)
    return count != 0 and at == end

def bound_clock(o:mutbuf, w:mutbuf, after:u64) -> u32:
    put(w, B + 64, after)
    return call(o, w, 1090, 228, 1, 3000, 0, 0, 0, 0, 12)

def bound(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if failed(r):
        return finish(o, w, 74)
    if phase == 1090:
        if get(w, 3000) * 1000000000 + get(w, 3008) >= get(w, B + 16):
            return finish(o, w, 65)
        return resume(s, o, w, get(w, B + 64))
    if phase == 1001:
        if r < 2 or r > 2147483647:
            return finish(o, w, 65)
        put(w, B + 8, r)
        return call(o, w, 1002, 157, 1, 9, 0, 0, 0, 0, 0)
    if phase == 1002:
        return call(o, w, 1003, 110, 0, 0, 0, 0, 0, 0, 0)
    if phase == 1003:
        if r != get(w, B + 8):
            return finish(o, w, 65)
        return bound_clock(o, w, 1004)
    if phase == 1004:
        return call(o, w, 1005, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 1005:
        if r < 3:
            return finish(o, w, 74)
        put(w, B + 72, r)
        return writing_at(o, w, r, FROZEN, get(w, FROZEN_SIZE), 0, 1006)
    if phase == 1006:
        return call(o, w, 1007, 72, get(w, B + 72), 1033, 15, 0, 0, 0, 0)
    if phase == 1007:
        return hash_view(o, w, get(w, B + 72), 0, get(w, FROZEN_SIZE), 1008)
    if phase == 1008:
        copyw(w, B + 400, 4096, 32)
        return hash_view(o, w, 0, 64, get(w, B + 24), 1009)
    if phase == 1009:
        copyw(w, B + 432, 4096, 32)
        return call(o, w, 1010, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 1010:
        if r < 3:
            return finish(o, w, 74)
        put(w, B + 80, r)
        return call(o, w, 1011, 91, r, 320, 0, 0, 0, 0, 0)
    if phase == 1011:
        at = FROZEN + 128 + get(w, FROZEN + 8) + get(w, FROZEN + 16)
        return writing_at(o, w, get(w, B + 80), at, get(w, FROZEN + 24), 0, 1012)
    if phase == 1012:
        return call(o, w, 1013, 72, get(w, B + 80), 1033, 15, 0, 0, 0, 0)
    if phase == 1013:
        return call(o, w, 1014, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 1014:
        if r < 3:
            return finish(o, w, 74)
        put(w, B + 88, r)
        return call(o, w, 1015, 91, r, 256, 0, 0, 0, 0, 0)
    if phase == 1015:
        if get(w, B + 40) == 0:
            return copying(o, w, 0, get(w, B + 88), 64, get(w, B + 24), 1021)
        put(w, FRAME_HEADER, 8390891584591569531)
        put(w, FRAME_HEADER + 8, 3809907)
        return writing_at(o, w, get(w, B + 88), FRAME_HEADER, 11, 0, 1016)
    if phase == 1016:
        return call(o, w, 1017, 8, get(w, B + 88), 11, 0, 0, 0, 0, 0)
    if phase == 1017:
        return copying(o, w, 0, get(w, B + 88), 64 + get(w, B + 24), get(w, B + 32), 1018)
    if phase == 1018:
        store(w, FRAME_HEADER, 44)
        return writing_at(o, w, get(w, B + 88), FRAME_HEADER, 1, 11 + get(w, B + 32), 1019)
    if phase == 1019:
        return call(o, w, 1020, 8, get(w, B + 88), 12 + get(w, B + 32), 0, 0, 0, 0, 0)
    if phase == 1020:
        return copying(o, w, 0, get(w, B + 88), 65, get(w, B + 24) - 1, 1021)
    if phase == 1021:
        return call(o, w, 1022, 72, get(w, B + 88), 1033, 15, 0, 0, 0, 0)
    if phase == 1022:
        return bound_clock(o, w, 1023)
    if phase == 1023:
        return call(o, w, 1024, 257, 18446744073709551516, C_ROOT, 589824, 0, 0, 0, 12)
    if phase == 1024:
        if r < 3:
            return finish(o, w, 74)
        put(w, B + 96, r)
        root = get(w, FROZEN + 8)
        choice = get(w, FROZEN + 16)
        put(w, FRAME_HEADER, REQUEST_MAGIC)
        put(w, FRAME_HEADER + 8, get(w, B + 8))
        put(w, FRAME_HEADER + 16, get(w, B + 16))
        put(w, FRAME_HEADER + 24, root)
        put(w, FRAME_HEADER + 32, choice)
        copyw(w, FRAME_HEADER + 40, FROZEN + 32, 32)
        put(w, FRAME_HEADER + 72, get(w, B + 80))
        put(w, FRAME_HEADER + 80, get(w, B + 88))
        put(w, FRAME_HEADER + 88, r)
        copyw(w, FRAME_HEADER + 96, FROZEN + 64, 32)
        put(w, FRAME_HEADER + 128, get(w, B + 48))
        put(w, FRAME_HEADER + 136, get(w, B + 56))
        put(w, FRAME_HEADER + 144, 0)
        put(w, FRAME_HEADER + 152, 0)
        copyw(w, FRAME_HEADER + 160, FROZEN + 128, root + choice)
        copyw(w, FRAME_HEADER + 160 + root + choice, NAMES, get(w, B + 56))
        put(w, B + 104, 160 + root + choice + get(w, B + 56))
        return call(o, w, 1025, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 1025:
        if r < 3:
            return finish(o, w, 74)
        put(w, B + 112, r)
        return writing_at(o, w, r, FRAME_HEADER, get(w, B + 104), 0, 1026)
    if phase == 1026:
        return call(o, w, 1027, 72, get(w, B + 112), 1033, 15, 0, 0, 0, 0)
    if phase == 1027:
        return call(o, w, 1028, 292, get(w, B + 112), 0, 0, 0, 0, 0, 0)
    if phase == 1028:
        if r != 0:
            return finish(o, w, 74)
        return call(o, w, 1029, 9, 0, get(w, B + 104), 1, 2, 0, 0, 0)
    if phase == 1029:
        if r == 0:
            return finish(o, w, 74)
        put(o, 0, r)
        put(o, 8, get(w, B + 104))
        put(w, 0, 0)
        put(w, 8, 0)
        put(w, B, 1)
        return 6
    if phase == 1100:
        return resume(s, o, w, 800)
    return finish(o, w, 65)
'''

def source_program():
    base = ast.parse(product.source_program())
    functions = {node.name: node for node in base.body}
    advance = ast.unparse(functions["advance"])
    advance = advance.replace("    if phase == 90:", "    if phase == 0 and get(w, 1300000) == 0:\n        return bound_start(s, o, w)\n    if phase >= 1000 and phase <= 1100:\n        return bound(s, o, w, phase, r)\n    if phase == 90:", 1)
    functions["advance"] = ast.parse(advance).body[0]
    publish = ast.unparse(functions["publish"])
    needle = "        put(w, 300000, " + str(product.C["PRODUCT_MAGIC"]) + ")"
    if publish.count(needle) != 1:
        raise ValueError("selected compiler publication changed")
    prefix = '''        if get(w, 1300120) == 0:
            put(w, 1300120, 1)
            put(w, 300000, BOUND_RESULT)
            put(w, 300008, get(w, 1300024))
            copyw(w, 300016, 1300432, 32)
            copyw(w, 300048, 1300400, 32)
            put(w, 300080, get(w, 1300032))
            put(w, 300088, get(w, 1300040))
            return send(o, w, 300000, 96, 1100)
'''
    functions["publish"] = ast.parse(publish.replace(needle, prefix + needle)).body[0]
    raw = "\n".join(ast.unparse(node) for node in functions.values()) + "\n" + BOOTSTRAP
    values, _ = product.capture.constants()
    values.update(C)
    for name in sorted(values, key=len, reverse=True):
        raw = re.sub(r"\b" + name + r"\b", str(values[name]), raw)
    return raw

def frozen_config(root, selection, worker_pin, runner):
    """Observer framing only; the native owner revalidates every field."""
    from hashlib import sha256
    root, selection, runner = bytes(root), bytes(selection), bytes(runner)
    return struct.pack("<8s3Q32s32s32s", CONFIG_MAGIC,len(root),len(selection),len(runner),
                       bytes(worker_pin),sha256(runner).digest(),bytes(32)) + root + selection + runner

def packer_source():
    prefix, holes, _ = template(ROOT, ADAPTER, CALLS)
    raw = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 44 or uint(s, 0, 8) != {int.from_bytes(PACKER_MAGIC, "little")}:
        return 4294967295
    policy = uint(s, 8, 8)
    parser = uint(s, 16, 8)
    sha = uint(s, 24, 8)
    config = uint(s, 32, 8)
    if policy == 0 or parser == 0 or sha == 0 or policy > 1048576 or parser > 1048576 or sha > 1048576 or config < 131 or config > 262144:
        return 4294967295
    if length(s) != 40 + policy + parser + sha + config:
        return 4294967295
    size = {len(prefix)} + policy + parser + sha + 8 + config
    if size > 2097152 or length(o) < size:
        return 4294967294
'''
    for at in range(0,len(prefix),8):
        part=prefix[at:at+8]
        raw+=f'    write(o, {at}, {int.from_bytes(part,"little")}, {len(part)})\n'
    raw+="    write(o, 96, size, 8)\n    write(o, 104, size, 8)\n"
    for name,index in CALLS:
        target=str(len(prefix))+(" + policy" if index>=1 else "")+(" + parser" if index>=2 else "")+(" + sha" if index>=3 else "")
        raw+=f"    write(o, {holes[name]}, {target} - {holes[name]+4}, 4)\n"
    raw+=f"    copy_bytes(s, o, 40, {len(prefix)}, policy + parser + sha)\n"
    raw+=f"    write(o, {len(prefix)} + policy + parser + sha, config, 8)\n"
    raw+=f"    copy_bytes(s, o, 40 + policy + parser + sha, {len(prefix)} + policy + parser + sha + 8, config)\n    return size\n"
    return raw+LINK_SOURCE[LINK_SOURCE.index("\ndef uint("):]

def render():
    return render_assembly(document(source_program(),"worker_compiler_bound"))

def render_packer():
    return render_assembly(document(packer_source(),"worker_compiler_bound_packer"))

if __name__=="__main__":
    (ROOT/SOURCE).write_text(render(),encoding="utf-8")
    (ROOT/PACKER_SOURCE).write_text(render_packer(),encoding="utf-8")
