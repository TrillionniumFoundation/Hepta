# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Test-only Clang reference, u32 interpreter and Linux AArch64 call harness."""
from hashlib import sha256
import itertools
import random
from struct import pack, unpack_from
from subprocess import run

from arm_read import require

MASK = 0xffffffff
MAP = ("w9", "w0", "w1", "w2", "w3", "w4", "w5", "w10", "w11")
COND = dict(ceq="eq", cne="ne", clt="lo", cge="hs", cgt="hi", cle="ls")
CARRY = dict(clt="cs", cge="cc")
ALU = {"add":"adds", "sub":"subs", "mul":"mul", "xor":"eor", "ior":"orr", "and":"and"}


def interpret(body, args):
    regs = {"r"+str(i+1):x & MASK for i, x in enumerate(args)}
    condition = {}
    for line in body:
        op, d, *other = line.split()
        if op == "lit":
            regs[d] = int(other[0], 16)
            continue
        if op == "inv":
            regs[d] ^= MASK
            continue
        b = regs[other[0]]
        if op == "mov":
            regs[d] = b
            continue
        a = regs[d]
        if op in COND:
            if condition[op]:
                regs[d] = b
            continue
        if op in ("cmp", "sub"):
            condition = dict(clt=a<b, cge=a>=b, ceq=a==b, cne=a!=b, cle=a<=b, cgt=a>b)
        elif op == "add":
            condition = dict(clt=a+b>MASK, cge=a+b<=MASK)
        else:
            condition = {}
        if op != "cmp":
            regs[d] = {"add":a+b, "sub":a-b, "mul":a*b, "and":a&b, "ior":a|b, "xor":a^b}[op] & MASK
    return regs["r0"]


def instructions(body):
    conditions = {}
    for line in body:
        op, d, *other = line.split()
        dst = MAP[int(d[1:])]
        if op == "lit":
            hi, lo = divmod(int(other[0], 16), 65536)
            if hi == 65535:
                yield f"movn {dst}, #{lo ^ 65535}"
            elif not hi:
                yield f"movz {dst}, #{lo}"
            elif not lo:
                yield f"movz {dst}, #{hi}, lsl #16"
            elif lo == 65535:
                yield f"movn {dst}, #{hi ^ 65535}, lsl #16"
            else:
                yield f"movz {dst}, #{lo}"
                yield f"movk {dst}, #{hi}, lsl #16"
            continue
        if op == "inv":
            yield f"mvn {dst}, {dst}"
            continue
        src = MAP[int(other[0][1:])]
        if op in COND:
            yield f"csel {dst}, {src}, {dst}, {conditions[op]}"
        elif op == "mov":
            yield f"mov {dst}, {src}"
        elif op == "cmp":
            yield f"cmp {dst}, {src}"
            conditions = COND
        else:
            yield f"{ALU[op]} {dst}, {dst}, {src}"
            conditions = {"add":CARRY, "sub":COND}.get(op, {})
    yield "mov w0, w9"
    yield "ret"


def text(elf):
    # Extract a linked or Clang reference .text using only the ELF section table.
    offset, = unpack_from("<Q", elf, 40)
    stride, count, labels = unpack_from("<3H", elf, 58)
    def row(i):
        pos = offset + stride*i
        name, = unpack_from("<I", elf, pos)
        begin, size = unpack_from("<QQ", elf, pos+24)
        return name, elf[begin:begin+size]
    names = row(labels)[1]
    blocks = [data for name, data in map(row, range(count)) if names[name:].startswith(b".text\0")]
    require(len(blocks) == 1, "expected one .text")
    return blocks[0]


def compile_asm(path, lines):
    run(["clang", "--target=aarch64-linux-gnu", "-c", "-x", "assembler", "-o", path, "-"],
        input=("\n".join(lines)+"\n").encode(), check=True, timeout=15)


def reference(work, bodies):
    lines = [".text"]
    sizes = []
    for body in bodies:
        seq = list(instructions(body))
        lines.extend(seq)
        sizes.append(4*len(seq))
    path = work / "reference.o"
    compile_asm(path, lines)
    code = text(path.read_bytes())
    require(sum(sizes) == len(code), "unexpected Clang output size")
    offsets = list(itertools.accumulate(sizes, initial=0))
    return [code[i:j] for i,j in zip(offsets, offsets[1:])]


def examples():
    rng = random.Random(73991)
    bounds = (0, 1, 2, 0x7fffffff, 0x80000000, 0xfffffffe, MASK)
    rows = [(a, b) for a in bounds for b in bounds]
    rows += [(rng.getrandbits(32), rng.getrandbits(32)) for _ in range(64-len(rows))]
    for a,b in rows:
        yield [(rng.getrandbits(32)<<32)|a, (rng.getrandbits(32)<<32)|b,
               *(rng.getrandbits(64) for _ in range(4))]


class Harness:
    """Execute only trusted built-in cases after reference bytes and both modeled returns agree."""
    def __init__(self, work):
        self.work = work
        self.rows = list(examples())
        self.digest = sha256()
        self.calls = 0
        n = len(self.rows)
        assembly = f"""
.text
.global _start
_start:
    adrp x19, inputs
    add x19, x19, :lo12:inputs
    adrp x20, outputs
    add x20, x20, :lo12:outputs
    mov w21, #{n}
1:
    ldp x0, x1, [x19], #16
    ldp x2, x3, [x19], #16
    ldp x4, x5, [x19], #16
    bl checked_leaf
    str x0, [x20], #8
    subs w21, w21, #1
    b.ne 1b

    mov x0, #1
    sub x1, x20, #{8*n}
    mov x2, #{8*n}
    mov x8, #64
    svc #0
    cmp x0, #{8*n}
    cset x0, ne
    mov x8, #93
    svc #0
.bss
.balign 8
outputs: .skip {8*n}
.section .rodata
.balign 8
inputs:
"""
        lines = [assembly] + [".quad "+",".join(map(str, row)) for row in self.rows]
        compile_asm(work / "call.o", lines)

    def check(self, symbol, arity, body, obj, expected_code):
        leaf = self.work / "leaf.o"
        exe = self.work / "demo"
        leaf.write_bytes(obj)
        run(["ld.lld", "-m", "aarch64elf", "-static", "--threads=1", "--build-id=none",
             "--defsym=checked_leaf="+symbol, "-o", exe, leaf, self.work / "call.o"],
            check=True, timeout=10)
        linked = text(exe.read_bytes())
        require(linked.startswith(expected_code), "linker changed leaf bytes")
        expected = b"".join(pack("<Q", interpret(body, row[:arity])) for row in self.rows)
        out = run(["qemu-aarch64", exe], capture_output=True, check=True, timeout=6)
        require(not out.stderr and out.stdout == expected, ("QEMU return", symbol, body[:5]))
        self.digest.update(out.stdout)
        self.calls += len(self.rows)
