"""Author a descriptor-owned HIA capture of an explicit compiler selection.

The retained syscall adapter translates offsets and performs requested syscalls.
HIA owns path opening, metadata checks, bounded captures, sealing, admission,
fresh path readback and the terminal bundle. No selected compiler is executed
by this capture component, and no repository path is modified.
"""
from __future__ import annotations

import ast
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_compiler_selection as selection
from tools import generate_hia_worker_config_bind as mechanics
from tools.generate_hia_controller_install import COMMON, POLICY as CONTROLLER
from tools.generate_hia_release_owner import POLICY as RELEASE
from tools.generate_hia_worker_config_json import document

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/worker_compiler_capture.hepta"
PACKER_SOURCE = "examples/hia_bootstrap/worker_compiler_capture_packer.hepta"
REQUEST_MAGIC = b"HIAWCS01"
BUNDLE_MAGIC = b"HIAWCSB1"
PACKER_MAGIC = b"HIAWCSK1"
STATE_BYTES = 4194304
PLAN_BYTES = 128

C = {
    "REQUEST_MAGIC": int.from_bytes(REQUEST_MAGIC, "little"),
    "BUNDLE_MAGIC": int.from_bytes(BUNDLE_MAGIC, "little"),
    "SELECTION_MAGIC": int.from_bytes(selection.INPUT_MAGIC, "little"),
    "INTAKE_MAGIC": int.from_bytes(selection.INTAKE_MAGIC, "little"),
    "RESULT_MAGIC": int.from_bytes(selection.OUTPUT_MAGIC, "little"),
    "M": 1100000, "RECORDS": 2500000, "DIGESTS": 2510000,
    "PATHS": 3000000, "FRAME_HEADER": 300000,
    "SELECT_OUTPUT": 2000000, "SELECT_WORK": 2162688,
    "SELECT_WORK_BYTES": selection.WORKSPACE_BYTES,
    "SELECT_OUTPUT_BYTES": selection.OUTPUT_BYTES,
    "SOURCE_ROOT": 3500000,
    "NONE": (1 << 64) - 1,
}

POLICY = r'''
def advance(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != 128 or length(w) != 4194304:
        return 0
    phase = get(w, 0)
    r = get(w, 8)
    if phase == 90:
        if failed(r) or get(w, 3000) * 1000000000 + get(w, 3008) >= uint(s, 16):
            return finish(o, w, 65)
        return resume(s, o, w, get(w, M + 120))
    if phase < 100:
        return admission(s, o, w, phase, r)
    if phase >= 200 and phase < 250:
        return transfer(s, o, w, phase, r)
    if phase >= 250 and phase < 300:
        return hashing(s, o, w, phase, r)
    if phase >= 400 and phase < 420:
        return framing(s, o, w, phase, r)
    if phase >= 500 and phase < 520:
        return captured(s, o, w, phase, r)
    if phase >= 600 and phase < 620:
        return selected(s, o, w, phase, r)
    if phase >= 700 and phase < 720:
        return recheck(s, o, w, phase, r)
    if phase >= 800 and phase < 820:
        return publish(s, o, w, phase, r)
    return finish(o, w, 65)

def admission(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 0:
        constants(w)
        if length(s) < 130 or uint(s, 0) != REQUEST_MAGIC or uint(s, 8) < 2 or uint(s, 16) == 0:
            return finish(o, w, 65)
        root = uint(s, 24)
        data = uint(s, 32)
        if root == 0 or root > 4095 or data == 0 or data > 16384 or length(s) != 128 + root + data:
            return finish(o, w, 65)
        i = 72
        while i < 128:
            if byte(s, i) != 0:
                return finish(o, w, 65)
            i = i + 1
        copy(s, w, SOURCE_ROOT, 128, root)
        store(w, SOURCE_ROOT + root, 0)
        if normal_path(w, SOURCE_ROOT, root, True) == False or valid_utf8(w, SOURCE_ROOT, root) == 0:
            return finish(o, w, 65)
        return call(o, w, 1, 110, 0, 0, 0, 0, 0, 0, 0)
    if failed(r):
        return finish(o, w, 74)
    if phase == 1:
        if r != uint(s, 8):
            return finish(o, w, 65)
        put(w, M + 8, r)
        return call(o, w, 2, 157, 1, 9, 0, 0, 0, 0, 0)
    if phase == 2:
        return call(o, w, 3, 110, 0, 0, 0, 0, 0, 0, 0)
    if phase == 3:
        if r != get(w, M + 8):
            return finish(o, w, 65)
        return call(o, w, 4, 107, 0, 0, 0, 0, 0, 0, 0)
    if phase == 4:
        put(w, 24, r)
        return deadline(o, w, 5)
    if phase == 5:
        return call(o, w, 6, 257, 18446744073709551516, C_ROOT, 589824, 0, 0, 0, 12)
    if phase == 6:
        if r < 3:
            return finish(o, w, 74)
        put(w, M, r)
        return pointer(o, w, M + 80, SELECT_OUTPUT, 7)
    if phase == 7:
        return pointer(o, w, M + 88, SELECT_WORK, 8)
    if phase == 8:
        return begin_frame(s, o, w, 3)
    return finish(o, w, 65)

def deadline(o:mutbuf, w:mutbuf, after:u64) -> u32:
    put(w, M + 120, after)
    return call(o, w, 90, 228, 1, 3000, 0, 0, 0, 0, 12)

def begin_frame(s:readbuf, o:mutbuf, w:mutbuf, mode:u64) -> u32:
    put(w, M + 16, mode)
    put(w, FRAME_HEADER, SELECTION_MAGIC)
    put(w, FRAME_HEADER + 8, mode)
    put(w, FRAME_HEADER + 16, uint(s, 32))
    count = choose(mode == 1, 7, choose(mode == 2, 2, 1))
    size = 104 + uint(s, 32)
    index = 1
    while index < 7:
        n = 0
        if index < count:
            n = get(w, record(index - 1) + 16)
        put(w, FRAME_HEADER + 16 + index * 8, n)
        size = size + n
        index = index + 1
    copy(s, w, FRAME_HEADER + 72, 40, 32)
    put(w, M + 32, size)
    put(w, M + 48, count)
    put(w, M + 56, 0)
    return call(o, w, 400, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)

def framing(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if failed(r):
        return finish(o, w, 74)
    if phase == 400:
        if r < 3:
            return finish(o, w, 74)
        put(w, M + 24, r)
        return writing_at(o, w, r, FRAME_HEADER, 104, 0, 401)
    if phase == 401:
        return call(o, w, 402, 8, get(w, M + 24), 104, 0, 0, 0, 0, 0)
    if phase == 402 or phase == 403:
        index = get(w, M + 56)
        if index == get(w, M + 48):
            return call(o, w, 404, 72, get(w, M + 24), 1033, 15, 0, 0, 0, 0)
        put(w, M + 56, index + 1)
        if index == 0:
            return copying(o, w, 0, get(w, M + 24), 128 + uint(s, 24), uint(s, 32), 403)
        row = record(index - 1)
        return copying(o, w, get(w, row + 8), get(w, M + 24), 0, get(w, row + 16), 403)
    if phase == 404:
        return call(o, w, 405, 9, 0, get(w, M + 32), 1, 2, get(w, M + 24), 0, 0)
    if phase == 405:
        if r == 0:
            return finish(o, w, 74)
        put(w, M + 40, r)
        put(o, 0, r)
        put(o, 8, get(w, M + 32))
        put(o, 16, get(w, M + 80))
        put(o, 24, SELECT_OUTPUT_BYTES)
        put(o, 32, get(w, M + 88))
        put(o, 40, SELECT_WORK_BYTES)
        put(w, 0, 600)
        return 5
    return finish(o, w, 65)

def selected(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 600:
        if r < 128 or r > SELECT_OUTPUT_BYTES:
            return finish(o, w, 65)
        put(w, M + 96, r)
        mode = get(w, M + 16)
        if mode == 1:
            if get(w, SELECT_OUTPUT) != RESULT_MAGIC or get(w, SELECT_OUTPUT + 8) != r:
                return finish(o, w, 65)
            put(w, M + 64, 0)
            return deadline(o, w, 700)
        if get(w, SELECT_OUTPUT) != INTAKE_MAGIC or get(w, SELECT_OUTPUT + 8) != mode or get(w, SELECT_OUTPUT + 16) != r:
            return finish(o, w, 65)
        path = get(w, SELECT_OUTPUT + 24)
        name = get(w, SELECT_OUTPUT + 32)
        if path == 0 or path > 4095 or name > 4095 or r != 128 + path + name:
            return finish(o, w, 65)
        if mode == 3:
            if name != 0 or get(w, SELECT_OUTPUT + 40) != 0:
                return finish(o, w, 65)
            copyw(w, PATHS, SELECT_OUTPUT + 128, path)
            store(w, PATHS + path, 0)
            put(w, M + 104, path)
            put(w, M + 64, 0)
            return capture(o, w, 0, 610)
        if mode != 2 or path != get(w, M + 104) or same(w, SELECT_OUTPUT + 128, PATHS, path) == 0:
            return finish(o, w, 65)
        parent = path
        while parent > 0 and byte(w, PATHS + parent - 1) != 47:
            parent = parent - 1
        if parent == 0 or name == 0 or parent + name > 4095:
            return finish(o, w, 65)
        copyw(w, PATHS + 4096, PATHS, parent)
        copyw(w, PATHS + 4096 + parent, SELECT_OUTPUT + 128 + path, name)
        store(w, PATHS + 4096 + parent + name, 0)
        index = 0
        while index < 4:
            if source_path(w, index, uint(s, 24)) == False:
                return finish(o, w, 65)
            index = index + 1
        put(w, M + 64, 1)
        return capture(o, w, 1, 611)
    if phase == 610:
        return deadline(o, w, 612)
    if phase == 612:
        return begin_frame(s, o, w, 2)
    if phase == 611:
        return deadline(o, w, 613)
    if phase == 613:
        index = get(w, M + 64) + 1
        put(w, M + 64, index)
        if index == 6:
            return begin_frame(s, o, w, 1)
        return capture(o, w, index, 611)
    return finish(o, w, 65)

def record(index:u64) -> u64:
    return RECORDS + index * 256

def capture(o:mutbuf, w:mutbuf, index:u64, after:u64) -> u32:
    put(w, M + 128, index)
    put(w, M + 136, after)
    path_index = choose(index < 6, index, index - 6)
    path = PATHS + path_index * 4096
    put(w, record(index) + 24, path)
    put(w, 3088, 657408)
    put(w, 3096, 0)
    put(w, 3104, 14)
    return call(o, w, 500, 437, get(w, M), path + 1, 3088, 24, 0, 0, 60)

def captured(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if failed(r):
        return finish(o, w, 65)
    index = get(w, M + 128)
    row = record(index)
    if phase == 500:
        if r < 3:
            return finish(o, w, 74)
        put(w, row, r)
        return call(o, w, 501, 5, r, 1200, 0, 0, 0, 0, 12)
    if phase == 501:
        uid = getn(w, 1228, 4)
        size = get(w, 1248)
        original = choose(index < 6, index, index - 6)
        if getn(w, 1224, 4) & 61440 != 32768 or get(w, 1216) != 1 or getn(w, 1224, 4) & 18 != 0:
            return finish(o, w, 65)
        if (uid != 0 and uid != get(w, 24)) or size == 0 or size > choose(original == 0, 16384, 1048576):
            return finish(o, w, 65)
        put(w, row + 16, size)
        copyw(w, row + 32, 1200, 144)
        return call(o, w, 502, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 502:
        if r < 3:
            return finish(o, w, 74)
        put(w, row + 8, r)
        return call(o, w, 503, 91, r, 256, 0, 0, 0, 0, 0)
    if phase == 503:
        return copying(o, w, get(w, row), get(w, row + 8), 0, get(w, row + 16), 504)
    if phase == 504:
        return call(o, w, 505, 5, get(w, row), 1200, 0, 0, 0, 0, 12)
    if phase == 505:
        if same(w, row + 32, 1200, 72) == 0 or same(w, row + 120, 1288, 32) == 0:
            return finish(o, w, 65)
        return call(o, w, 506, 72, get(w, row + 8), 1033, 15, 0, 0, 0, 0)
    if phase == 506:
        return hash_view(o, w, get(w, row + 8), 0, get(w, row + 16), 507)
    if phase == 507:
        copyw(w, DIGESTS + index * 32, 4096, 32)
        return resume(s, o, w, get(w, M + 136))
    return finish(o, w, 65)

def recheck(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 700:
        index = get(w, M + 64)
        if index == 6:
            return deadline(o, w, 800)
        return capture(o, w, index + 6, 701)
    if phase == 701:
        index = get(w, M + 64)
        first = record(index)
        second = record(index + 6)
        if get(w, first + 16) != get(w, second + 16) or same(w, first + 32, second + 32, 72) == 0 or same(w, first + 120, second + 120, 32) == 0:
            return finish(o, w, 65)
        if same(w, DIGESTS + index * 32, DIGESTS + (index + 6) * 32, 32) == 0:
            return finish(o, w, 65)
        put(w, M + 64, index + 1)
        return deadline(o, w, 700)
    return finish(o, w, 65)

def publish(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 800:
        put(w, FRAME_HEADER, BUNDLE_MAGIC)
        put(w, FRAME_HEADER + 8, get(w, M + 96))
        put(w, FRAME_HEADER + 16, get(w, M + 32))
        return send(o, w, FRAME_HEADER, 24, 801)
    if phase == 801:
        return send(o, w, SELECT_OUTPUT, get(w, M + 96), 802)
    if phase == 802:
        return copying(o, w, get(w, M + 24), 1, 0, get(w, M + 32), 803)
    if phase == 803:
        return finish(o, w, 0)
    if phase == 810:
        if r == 18446744073709551612:
            return call(o, w, 810, 1, 1, get(w, M + 144), get(w, M + 152), 0, 0, 0, 12)
        if failed(r) or r == 0 or r > get(w, M + 152):
            return finish(o, w, 74)
        put(w, M + 144, get(w, M + 144) + r)
        put(w, M + 152, get(w, M + 152) - r)
        if get(w, M + 152) != 0:
            return call(o, w, 810, 1, 1, get(w, M + 144), get(w, M + 152), 0, 0, 0, 12)
        return resume(s, o, w, get(w, M + 160))
    return finish(o, w, 65)

def send(o:mutbuf, w:mutbuf, at:u64, size:u64, after:u64) -> u32:
    put(w, M + 144, at)
    put(w, M + 152, size)
    put(w, M + 160, after)
    return call(o, w, 810, 1, 1, at, size, 0, 0, 0, 12)

def normal_path(w:mutbuf, at:u64, n:u64, root:bool) -> bool:
    if n == 0 or n > 4095 or byte(w, at) != 47:
        return False
    if n == 1:
        return root
    first = 1
    i = 1
    while i <= n:
        if i < n and byte(w, at + i) == 0:
            return False
        if i == n or byte(w, at + i) == 47:
            size = i - first
            if size == 0 or (size == 1 and byte(w, at + first) == 46) or (size == 2 and byte(w, at + first) == 46 and byte(w, at + first + 1) == 46):
                return False
            first = i + 1
        i = i + 1
    return True

def finish(o:mutbuf, w:mutbuf, code:u64) -> u32:
    return call(o, w, 99999, 60, code, 0, 0, 0, 0, 0, 0)
'''


def constants():
    strings = {"C_ROOT": b"/\0", "C_MEMFD": b"hia-worker-compiler-capture\0"}
    strings.update({"C_SOURCE_" + str(i): name.encode() + b"\0"
                    for i, name in enumerate(selection.SOURCE_FILES)})
    values = dict(C)
    rows = ["def constants(w:mutbuf) -> u64:"]
    at = 600000
    for name, raw in strings.items():
        values[name] = at
        for i, value in enumerate(raw):
            rows.append(f"    store(w, {at + i}, {value})")
        at += (len(raw) + 7) & ~7
    rows.extend(("    return 0", "", "def source_path(w:mutbuf, index:u64, n:u64) -> bool:",
                 "    target = PATHS + (index + 2) * 4096",
                 "    copyw(w, target, SOURCE_ROOT, n)",
                 "    if n != 1:", "        store(w, target + n, 47)", "        n = n + 1"))
    for i, path in enumerate(selection.SOURCE_FILES):
        rows.extend((f"    if index == {i}:", f"        if n + {len(path)} > 4095:",
                     "            return False", f"        copyw(w, target + n, C_SOURCE_{i}, {len(path) + 1})",
                     "        return True"))
    rows.append("    return False")
    return values, "\n".join(rows) + "\n"


def source_program():
    values, initial = constants()
    own = POLICY + "\n" + initial
    available = {}
    for raw in (RELEASE, CONTROLLER, COMMON, mechanics.POLICY):
        for node in ast.parse(raw).body:
            if isinstance(node, ast.FunctionDef):
                available[node.name] = ast.unparse(node)
    names = {node.name for node in ast.parse(own).body}
    needed = set()
    pending = [own]
    while pending:
        for node in ast.walk(ast.parse(pending.pop())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                name = node.func.id
                if name in available and name not in names and name not in needed:
                    needed.add(name)
                    pending.append(available[name])
    source = own + "\n" + "\n".join(available[name] for name in available if name in needed)
    nodes = ast.parse(source).body
    for index, node in enumerate(nodes):
        if node.name == "get":
            nodes[index] = ast.parse("def get(w:mutbuf, at:u64) -> u64:\n    return word_load(w, at)\n").body[0]
        elif node.name == "put":
            nodes[index] = ast.parse("def put(w:mutbuf, at:u64, value:u64) -> u64:\n    word_store(w, at, value)\n    return 0\n").body[0]
    source = "\n".join(ast.unparse(node) for node in nodes) + "\n"
    for name in sorted(values, key=len, reverse=True):
        source = re.sub(r"\b" + name + r"\b", str(values[name]), source)
    if re.findall(r"\b(?:C|MAGIC)_[A-Z_0-9]+\b", source):
        raise ValueError("unbound capture constant")
    return source


def packer_source():
    return mechanics.packer_source().replace(str(int.from_bytes(b"HIAWCBK1", "little")),
                                             str(int.from_bytes(PACKER_MAGIC, "little")))


def render():
    return render_assembly(document(source_program(), "worker_compiler_capture"))


def render_packer():
    return render_assembly(document(packer_source(), "worker_compiler_capture_packer"))


if __name__ == "__main__":
    (ROOT / SOURCE).write_text(render(), encoding="utf-8")
    (ROOT / PACKER_SOURCE).write_text(render_packer(), encoding="utf-8")
