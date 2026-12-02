"""Author a direct AArch64 cross-backend in the original finite HIA seed domain.

The complete reference-wire admission, virtual registers, parallel edges and
borrowed-buffer operations are inherited from the independent seed. Only its
numeric instruction emitter, frame and branch relocation change. The generated
HIA program is executable by the original x86-64 seeds and can emit its own
AArch64 implementation without an assembler, LLVM, C compiler or linker.
This is a component, not a general Core backend or a Linux installation claim.
"""
from pathlib import Path
import ast

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_seed_backend import PROGRAM, EMIT, program as parent_program

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/hia_bootstrap/seed_aarch64_backend.hepta"

# Register numbers in the inherited emitter are private numeric roles. Preserve
# the six public argument roles while reserving x16 for address construction.
# x18 and every callee-saved register other than the saved frame/link pair are
# untouched. x9 holds the inherited accumulator and is moved to x0 on return.
AARCH64 = r'''
def a64_reg(r:u64) -> u64:
    if r == 0:
        return 9
    if r == 1:
        return 3
    if r == 2:
        return 2
    if r == 3:
        return 14
    if r == 4:
        return 31
    if r == 5:
        return 29
    if r == 6:
        return 1
    if r == 7:
        return 0
    if r == 8:
        return 4
    if r == 9:
        return 5
    if r == 10:
        return 15
    if r == 11:
        return 13
    if r == 12:
        return 17
    if r == 13:
        return 6
    if r == 14:
        return 7
    return 8

def a64_condition(condition:u64) -> u64:
    if condition == 4:
        return 0
    if condition == 5:
        return 1
    if condition == 2:
        return 3
    if condition == 3:
        return 2
    if condition == 6:
        return 9
    return 8

def a64(o:mutbuf, w:mutbuf, instruction:u64) -> u64:
    return little(o, w, instruction, 4)

def a64_immediate(o:mutbuf, w:mutbuf, r:u64, value:u64) -> u64:
    a64(o, w, 3531603968 | ((value & 65535) << 5) | r)
    i = 1
    while i < 4:
        a64(o, w, 4068474880 | (i << 21) | (((value >> (i * 16)) & 65535) << 5) | r)
        i = i + 1
    return 0

def a64_address(o:mutbuf, w:mutbuf, r:u64, base:u64, displacement:u64) -> u64:
    opcode = 2432696320
    amount = displacement
    if displacement >> 63 != 0:
        opcode = 3506438144
        amount = 0 - displacement
    if amount > 16777215:
        put(w, 16, 2)
        return 0
    a64(o, w, opcode | ((amount & 4095) << 10) | (base << 5) | r)
    if amount >= 4096:
        a64(o, w, opcode | 4194304 | ((amount >> 12) << 10) | (r << 5) | r)
    return 0

def enc(o:mutbuf, w:mutbuf, command:u64, r:u64, m:u64, value:u64, auxiliary:u64, mode:u64) -> u64:
    if r > 15 or m > 15:
        put(w, 16, 2)
        return 0
    rd = a64_reg(r)
    rm = a64_reg(m)
    if command == 2:
        a64(o, w, 2852127712 | (rm << 16) | rd)
    elif command == 3:
        a64_immediate(o, w, rd, value)
    elif command >= 4 and command <= 8:
        a64_address(o, w, choose(command == 6, rd, 16), rm, value)
        if command == 4:
            a64(o, w, 4181721088 | (16 << 5) | rd)
        elif command == 5:
            a64(o, w, 4177526784 | (16 << 5) | rd)
        elif command == 7:
            a64(o, w, 960495616 | (16 << 5) | rd)
        elif command == 8:
            a64(o, w, 956301312 | (16 << 5) | rd)
    elif command >= 9 and command <= 15:
        opcode = 2868903936
        target = rd
        if command == 10 or command == 14:
            opcode = 3942645760
        elif command == 11:
            opcode = 2315255808
        elif command == 12:
            opcode = 2852126720
        elif command == 13:
            opcode = 3388997632
        elif command == 15:
            opcode = 3925868544
        if command == 14 or command == 15:
            target = 31
        a64(o, w, opcode | (rm << 16) | (rd << 5) | target)
    elif command == 16:
        if value > 4095 or (auxiliary != 0 and auxiliary != 3):
            put(w, 16, 2)
            return 0
        a64(o, w, choose(auxiliary == 0, 2969567232, 4043309056) | (value << 10) | (rd << 5) | rd)
    elif command == 17:
        if auxiliary > 1 or mode > 1 or (mode == 0 and value >= 64):
            put(w, 16, 2)
            return 0
        if mode == 1:
            a64(o, w, choose(auxiliary == 0, 2596282368, 2596283392) | (3 << 16) | (rd << 5) | rd)
        elif auxiliary == 0:
            a64(o, w, 3544186880 | (((64 - value) & 63) << 16) | ((63 - value) << 10) | (rd << 5) | rd)
        else:
            a64(o, w, 3544251392 | (value << 16) | (rd << 5) | rd)
    elif command == 18:
        a64(o, w, 2600500224 | (rm << 16) | (rd << 5) | rd)
    elif command == 24:
        a64(o, w, 2854224864 | (rd << 16) | rd)
    elif command == 26 or command == 27:
        if auxiliary < 2 or auxiliary > 7:
            put(w, 16, 2)
            return 0
        condition = a64_condition(auxiliary)
        if command == 26:
            a64(o, w, 2594113504 | ((condition ^ 1) << 12) | rd)
        else:
            a64(o, w, 2592079872 | (rd << 16) | (condition << 12) | (rm << 5) | rd)
    elif command == 30:
        a64(o, w, 2852717536)
        a64(o, w, 3596551104)
    elif command == 31:
        a64(o, w, 2432697279)
        a64(o, w, 2831252477)
    elif command == 32:
        a64(o, w, 0)
    else:
        put(w, 16, 2)
    return 0

def patch(o:mutbuf, w:mutbuf, prefix:u64, condition:u64, target:u64) -> u64:
    index = get(w, 24)
    if index >= 32768:
        put(w, 16, 3)
        return 18446744073709551615
    put(w, 147456 + index * 16, get(w, 0))
    put(w, 147464 + index * 16, target)
    put(w, 24, index + 1)
    if prefix == 33:
        a64(o, w, 335544320)
    elif prefix == 35:
        a64(o, w, 2483027968)
    elif prefix == 34 and condition >= 2 and condition <= 7:
        a64(o, w, 1409286144 | a64_condition(condition))
    else:
        put(w, 16, 2)
    return index

def resolve(o:mutbuf, w:mutbuf) -> u64:
    index = 0
    while index < get(w, 24):
        position = get(w, 147456 + index * 16)
        tagged = get(w, 147464 + index * 16)
        kind = tagged >> 62
        target = tagged & 4611686018427387903
        if kind == 0:
            if target < get(w, 40) or target >= get(w, 48) or (target - get(w, 40)) & 63 != 0:
                return 0
            target = get(w, 8192 + ((target - get(w, 40)) >> 6) * 8)
        elif kind == 2:
            if target >= get(w, 72):
                return 0
            target = get(w, 264 + target * 32)
        elif kind == 3:
            target = get(w, 32)
        if position > get(w, 0) or get(w, 0) - position < 4 or target >= get(w, 0) or (position | target) & 3 != 0:
            return 0
        instruction = get(o, position) & 4294967295
        delta = target - position
        if instruction & 4278190096 == 1409286144:
            if (target >= position and target - position > 1048572) or (target < position and position - target > 1048576):
                return 0
            instruction = instruction | (((delta >> 2) & 524287) << 5)
        elif instruction == 335544320 or instruction == 2483027968:
            if (target >= position and target - position > 134217724) or (target < position and position - target > 134217728):
                return 0
            instruction = instruction | ((delta >> 2) & 67108863)
        else:
            return 0
        i = 0
        while i < 4:
            store(o, position + i, (instruction >> (i * 8)) & 255)
            i = i + 1
        index = index + 1
    return 1

def prologue(o:mutbuf, w:mutbuf, frame:u64) -> u64:
    a64(o, w, 2847898621)
    a64(o, w, 2432697341)
    while frame != 0:
        piece = choose(frame > 4096, 4096, frame)
        if piece == 4096:
            a64(o, w, 3510634495)
        else:
            a64(o, w, 3506439167 | (piece << 10))
        a64(o, w, 4181722095)
        frame = frame - piece
    return 0
'''


def program():
    inherited = ast.parse(parent_program()).body
    names = {node.name for node in ast.parse(PROGRAM + EMIT).body}
    names.update(("word", "get", "put", "little"))
    replacement = {node.name: node for node in ast.parse(AARCH64).body}
    output = []
    for node in inherited:
        if node.name not in names:
            continue
        if node.name in replacement:
            node = replacement.pop(node.name)
        if node.name == "seed_backend":
            node.name = "seed_aarch64_backend"
        output.append(node)
    output.extend(replacement.values())
    return "\n\n".join(ast.unparse(node) for node in output) + "\n"


def main():
    doc = document(program(), "seed_aarch64_backend")
    raw = render_assembly(doc).encode()
    SOURCE.write_bytes(raw)
    print("AARCH64_SEED_SOURCE", len(raw), len(doc["functions"]),
          sum(len(f["blocks"]) for f in doc["functions"]),
          sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]))


if __name__ == "__main__":
    main()
