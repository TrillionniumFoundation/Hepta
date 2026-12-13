"""Author the native selected canonical compiler process lifecycle.

This owner retains the real compiler/source file captures across sealed native
compiler execution, checks complete subprocess evidence and exact ELF symbol
closure, then reopens and rechecks every selected file before publication.
It is a private Worker stage, not a new public compiler-selection surface.
"""
from __future__ import annotations

import ast
from pathlib import Path
import re

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_compiler_capture as capture
from tools.generate_hia_controller_install import COMMON
from tools.generate_hia_system_jobctl_request import document

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "examples/hia_bootstrap/worker_compiler_product.hepta"
PACKER_SOURCE = "examples/hia_bootstrap/worker_compiler_product_packer.hepta"
REQUEST_MAGIC = b"HIAWCP01"
OUTPUT_MAGIC = b"HIAWCPB1"
PACKER_MAGIC = b"HIAWCPK1"

C = dict(capture.C, REQUEST_MAGIC=int.from_bytes(REQUEST_MAGIC, "little"),
         PRODUCT_MAGIC=int.from_bytes(OUTPUT_MAGIC, "little"),
         OBJECT_MAGIC=int.from_bytes(b"HIAOEL01", "little"),
         OBJECT_REPLY=int.from_bytes(b"HIAOER01", "little"),
         MAGIC_SUB=int.from_bytes(b"HIASUB01", "little"),
         MAGIC_PASS=int.from_bytes(b"HIAPFD01", "little"),
         MAGIC_SUBRECEIPT=int.from_bytes(b"HIASBR01", "little"),
         P=1200000, RESULT_SAVE=3600000)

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
    if phase < 180:
        return execution(s, o, w, phase, r)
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
    if phase >= 900 and phase < 950:
        return product(s, o, w, phase, r)
    return finish(o, w, 65)

def valid_request(s:readbuf) -> bool:
    if length(s) < 170 or uint(s, 0) != REQUEST_MAGIC or uint(s, 8) < 2 or uint(s, 8) > 2147483647 or uint(s, 16) == 0:
        return False
    root = uint(s, 24)
    data = uint(s, 32)
    count = uint(s, 128)
    names = uint(s, 136)
    if root == 0 or root > 4095 or data == 0 or data > 16384 or names == 0 or names > 65536:
        return False
    if count == 0 or count > 128 or uint(s, 144) != 0 or uint(s, 152) != 0 or length(s) != 160 + root + data + names:
        return False
    index = 0
    while index < 3:
        fd = uint(s, 72 + index * 8)
        if fd < 3 or fd > 2147483647:
            return False
        prior = 0
        while prior < index:
            if fd == uint(s, 72 + prior * 8):
                return False
            prior = prior + 1
        index = index + 1
    at = 160 + root + data
    index = 0
    while index < count:
        if length(s) - at < 8:
            return False
        size = uint(s, at)
        at = at + 8
        if size == 0 or size > length(s) - at:
            return False
        i = 0
        while i < size:
            if byte(s, at + i) == 0 or byte(s, at + i) > 127:
                return False
            i = i + 1
        at = at + size
        index = index + 1
    return at == length(s)

def admission(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 0:
        constants(w)
        if valid_request(s) == False:
            return finish(o, w, 65)
        root = uint(s, 24)
        copy(s, w, SOURCE_ROOT, 160, root)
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
        return call(o, w, 9, 39, 0, 0, 0, 0, 0, 0, 0)
    if phase == 9:
        if r < 2:
            return finish(o, w, 74)
        put(w, 16, r)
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

def product(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if failed(r):
        return finish(o, w, 74)
    if phase == 900:
        put(w, P + 8, 0)
        return call(o, w, 901, 5, uint(s, 72), 1200, 0, 0, 0, 0, 12)
    if phase == 901:
        index = get(w, P + 8)
        if index == 2:
            if getn(w, 1224, 4) & 61440 != 16384:
                return finish(o, w, 65)
            return hash_view(o, w, uint(s, 72), 0, get(w, P + 24), 903)
        size = get(w, 1248)
        if getn(w, 1224, 4) & 61440 != 32768 or size == 0 or size > choose(index == 0, 2097152, 8388608):
            return finish(o, w, 65)
        if index == 0:
            copyw(w, P + 32, 1200, 16)
            put(w, P + 24, size)
        else:
            if same(w, P + 32, 1200, 16) != 0:
                return finish(o, w, 65)
            put(w, P + 16, size)
        return call(o, w, 902, 72, uint(s, 72 + index * 8), 1034, 0, 0, 0, 0, 0)
    if phase == 902:
        if r & 15 != 15:
            return finish(o, w, 65)
        index = get(w, P + 8) + 1
        put(w, P + 8, index)
        return call(o, w, 901, 5, uint(s, 72 + index * 8), 1200, 0, 0, 0, 0, 12)
    if phase == 903:
        if same_input(s, w, 96, 4096, 32) == 0:
            return finish(o, w, 65)
        copyw(w, P + 544, 4096, 32)
        return hash_view(o, w, uint(s, 80), 0, get(w, P + 16), 904)
    if phase == 904:
        copyw(w, P + 512, 4096, 32)
        exec_args(w, C_COMPILER, 13)
        return start_exec(o, w, get(w, record(1) + 8), uint(s, 80), uint(s, 88), 0, 0, 0, 920)
    if phase == 920:
        if get(w, 168) != 0 or get(w, 152) < 64 or get(w, 152) > 1048576:
            return finish(o, w, 65)
        put(w, P + 48, get(w, 144))
        put(w, P + 56, get(w, 152))
        copyw(w, P + 640, 5376, 128)
        return deadline(o, w, 921)
    if phase == 921:
        return hash_view(o, w, get(w, P + 48), 0, get(w, P + 56), 922)
    if phase == 922:
        copyw(w, P + 576, 4096, 32)
        put(w, FRAME_HEADER, OBJECT_MAGIC)
        put(w, FRAME_HEADER + 8, 62)
        put(w, FRAME_HEADER + 16, get(w, P + 56))
        put(w, FRAME_HEADER + 24, uint(s, 128))
        index = 32
        while index < 64:
            put(w, FRAME_HEADER + index, 0)
            index = index + 8
        put(w, P + 72, 64 + get(w, P + 56) + uint(s, 136))
        return call(o, w, 923, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 923:
        if r < 3:
            return finish(o, w, 74)
        put(w, P + 64, r)
        return writing_at(o, w, r, FRAME_HEADER, 64, 0, 924)
    if phase == 924:
        return call(o, w, 925, 8, get(w, P + 64), 64, 0, 0, 0, 0, 0)
    if phase == 925:
        return copying(o, w, get(w, P + 48), get(w, P + 64), 0, get(w, P + 56), 926)
    if phase == 926:
        return copying(o, w, 0, get(w, P + 64), 160 + uint(s, 24) + uint(s, 32), uint(s, 136), 927)
    if phase == 927:
        return call(o, w, 928, 72, get(w, P + 64), 1033, 15, 0, 0, 0, 0)
    if phase == 928:
        return call(o, w, 929, 9, 0, get(w, P + 72), 1, 2, get(w, P + 64), 0, 0)
    if phase == 929:
        if r == 0:
            return finish(o, w, 74)
        put(o, 0, r)
        put(o, 8, get(w, P + 72))
        put(o, 16, get(w, M + 80))
        put(o, 24, SELECT_OUTPUT_BYTES)
        put(o, 32, get(w, M + 88))
        put(o, 40, SELECT_WORK_BYTES)
        put(w, 0, 930)
        return 5
    if phase == 930:
        if r < 64 or r > SELECT_OUTPUT_BYTES or get(w, SELECT_OUTPUT) != OBJECT_REPLY or get(w, SELECT_OUTPUT + 8) != 0:
            return finish(o, w, 65)
        if get(w, SELECT_OUTPUT + 24) != uint(s, 128) or r != 64 + get(w, SELECT_OUTPUT + 16) * 24:
            return finish(o, w, 65)
        put(w, P + 80, r)
        put(w, P, 2)
        put(w, M + 64, 0)
        return deadline(o, w, 700)
    return finish(o, w, 65)

def publish(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 800:
        if get(w, P) == 0:
            copyw(w, RESULT_SAVE, SELECT_OUTPUT, get(w, M + 96))
            put(w, P, 1)
            return resume(s, o, w, 900)
        if get(w, P) != 2:
            return finish(o, w, 65)
        put(w, FRAME_HEADER, PRODUCT_MAGIC)
        put(w, FRAME_HEADER + 8, get(w, M + 96))
        put(w, FRAME_HEADER + 16, get(w, P + 56))
        put(w, FRAME_HEADER + 24, get(w, P + 16))
        put(w, FRAME_HEADER + 32, uint(s, 128))
        put(w, FRAME_HEADER + 40, uint(s, 136))
        put(w, FRAME_HEADER + 48, get(w, P + 80))
        put(w, FRAME_HEADER + 56, 128)
        copyw(w, FRAME_HEADER + 64, P + 512, 32)
        copyw(w, FRAME_HEADER + 96, P + 576, 32)
        copyw(w, FRAME_HEADER + 128, P + 544, 32)
        return send(o, w, FRAME_HEADER, 160, 801)
    if phase == 801:
        return send(o, w, RESULT_SAVE, get(w, M + 96), 802)
    if phase == 802:
        return copying(o, w, get(w, P + 48), 1, 0, get(w, P + 56), 803)
    if phase == 803:
        return copying(o, w, 0, 1, 160 + uint(s, 24) + uint(s, 32), uint(s, 136), 804)
    if phase == 804:
        return send(o, w, SELECT_OUTPUT, get(w, P + 80), 805)
    if phase == 805:
        return send(o, w, P + 640, 128, 806)
    if phase == 806:
        return deadline(o, w, 807)
    if phase == 807:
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
'''


def source_program():
    values, literals = capture.constants()
    values.update(C)
    extra = {"C_EMPTY": b"\0", "C_COMPILER": b"hia-core-json\0",
             "C_RUNNER": b"hia-subprocess\0", "C_CHILD": b"hia-compiler-child\0", "C_ENV": b"PATH=\0"}
    stores = []
    at = 620000
    for name, raw in extra.items():
        values[name] = at
        stores.extend(f"    store(w, {at + i}, {value})" for i, value in enumerate(raw))
        at += (len(raw) + 7) & ~7
    literals = literals.replace("    return 0\n", "\n".join(stores) + "\n    return 0\n", 1)
    own = {node.name: node for node in ast.parse(POLICY + "\n" + literals).body}
    base = {node.name: ast.unparse(node) for node in ast.parse(capture.POLICY).body}
    for name, raw in base.items():
        if name in own:
            continue
        if name == "framing":
            old = "128 + uint(s, 24)"
            if raw.count(old) != 1:
                raise ValueError("capture selection offset changed")
            raw = raw.replace(old, "160 + uint(s, 24)")
        elif name == "captured":
            old = "r, 256, 0, 0, 0, 0, 0)"
            if raw.count(old) != 1:
                raise ValueError("capture sealed-mode admission changed")
            raw = raw.replace(old, "r, choose(index == 1, 320, 256), 0, 0, 0, 0, 0)")
        own[name] = ast.parse(raw).body[0]
    available = {}
    for raw in (capture.RELEASE, capture.CONTROLLER, capture.mechanics.POLICY, capture.source_program()):
        available.update({node.name: ast.unparse(node) for node in ast.parse(raw).body
                          if isinstance(node, ast.FunctionDef)})
    for node in ast.parse(COMMON).body:
        raw = ast.unparse(node)
        if node.name == "execution":
            old = "minimum(uint(s, 16), now + get(w, 1510152))"
            if raw.count(old) != 1:
                raise ValueError("native subprocess deadline derivation changed")
            raw = raw.replace(old, "uint(s, 16)")
        elif node.name == "exec_child":
            old = "uint(s, 48)"
            if raw.count(old) != 1:
                raise ValueError("native subprocess runner selector changed")
            raw = raw.replace(old, "uint(s, 72)")
        if node.name in ("exec_request", "exec_receipt", "execution"):
            raw = raw.replace("67108864", "1048576")
        available[node.name] = raw
    needed = set()
    pending = [ast.unparse(node) for node in own.values()]
    while pending:
        for node in ast.walk(ast.parse(pending.pop())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                name = node.func.id
                if name in available and name not in own and name not in needed:
                    needed.add(name); pending.append(available[name])
    source = "\n".join(ast.unparse(node) for node in own.values()) + "\n"
    source += "\n".join(available[name] for name in available if name in needed) + "\n"
    for name in sorted(values, key=len, reverse=True):
        source = re.sub(r"\b" + name + r"\b", str(values[name]), source)
    if re.findall(r"\b(?:C|MAGIC)_[A-Z_0-9]+\b", source):
        raise ValueError("unbound product constant")
    return source


def packer_source():
    return capture.packer_source().replace(str(int.from_bytes(capture.PACKER_MAGIC, "little")),
                                           str(int.from_bytes(PACKER_MAGIC, "little")))


def render():
    return render_assembly(document(source_program(), "worker_compiler_product"))


def render_packer():
    return render_assembly(document(packer_source(), "worker_compiler_product_packer"))


if __name__ == "__main__":
    (ROOT / SOURCE).write_text(render(), encoding="utf-8")
    (ROOT / PACKER_SOURCE).write_text(render_packer(), encoding="utf-8")
