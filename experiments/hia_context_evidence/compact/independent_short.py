#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Recheck one pinned ET_REL via GNU objdump, explicit control stack and a direct 65-bit objective.

No project modules are imported. No supplied machine code is executed. Trusted
components include the interpreter, GNU binutils, this model, Z3 and the host's
normal x86-64 SysV call environment. Requires an aligned, private, nonwrapping
1240-byte writable/readable stack interval and an intact readable caller return.
"""

import argparse
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import subprocess
import sys
import z3 as z

PIN = "8ce9545bf7fb6a6d997805f777b65e279eb33933f58ea86275ef9446c323261f"
TEXT = "90bf55ee18ee8cdf2b3184f381df2c421bcb83d43dd969a53b30ae307c877d15"
ENTRY = 0x2B5


def must(value, msg):
    if not value:
        raise ValueError(msg)


def tool(argv):
    return subprocess.check_output(
        argv, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, text=True, timeout=10
    )


def disassemble(obj):
    must(len(obj) == 1448 and sha256(obj).hexdigest() == PIN, "object pin")
    text = obj[64 : 64 + 792]
    must(sha256(text).hexdigest() == TEXT, "text pin")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "selector.o"
        path.write_bytes(obj)
        elf = tool(["/usr/bin/readelf", "-WhSsr", str(path)])
        must(
            all(re.search(p, elf) for p in (
                r"Class:\s+ELF64", r"Data:\s+2.s complement, little endian",
                r"Type:\s+REL ", r"Machine:\s+Advanced Micro Devices X86-64",
            )), "wrong ELF type, architecture or byte order"
        )
        must(
            re.search(
                r"\[\s*1\]\s+\.text\s+PROGBITS\s+0+\s+000040\s+000318\s+00\s+AX", elf
            ),
            "wrong executable section",
        )
        must(
            re.search(r"00000000000002b5\s+99 FUNC\s+GLOBAL DEFAULT\s+1 choose\b", elf)
            and "There are no relocations in this file." in elf,
            "wrong export or relocations",
        )
        dump = tool(
            ["/usr/bin/objdump", "-dw", "-j", ".text", "-M", "intel", str(path)]
        )
    decoded = {}
    pos = 0
    for line in dump.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:\t", line):
            continue
        address, raw, asm = line.strip().split("\t")
        data = bytes.fromhex(raw)
        must(
            int(address[:-1], 16) == pos and data == text[pos : pos + len(data)],
            "uncovered or changed bytes",
        )
        parts = asm.strip().split(None, 1)
        decoded[pos] = (
            pos + len(data),
            parts[0],
            parts[1].split(",") if len(parts) > 1 else [],
        )
        pos += len(data)
    must(pos == 792 and len(decoded) == 144, "coverage")
    return decoded


def interpret(ins, words):
    caller_rbp, caller_return = object(), object()
    r = dict(zip(("rdi", "rsi", "rdx", "rcx", "r8", "r9"), words, strict=True))
    r.update(rbp=caller_rbp, rsp=0)
    stack = {0: caller_return}
    visited = set()
    reads, writes, control_reads, control_writes = [], [], [], []
    flags = None
    pc = ENTRY

    def address(operand):
        match = re.fullmatch(r"\[(rbp|rsp|rdi|rdx)([+-]0x[0-9a-f]+)?\]", operand)
        must(match is not None, "unknown address mode")
        base = match[1]
        must(type(r[base]) is int, "untyped address")
        at = r[base] + int(match[2] or "0", 0)
        must(
            at % 8 == 0 and (-1240 <= at <= -192 or -168 <= at <= -16),
            "data overlaps control or external memory",
        )
        if base == "rdi":
            must(at in range(-168, -87, 16), "input argument interval")
        if base == "rdx":
            must(at == -72, "result pointer")
        if base == "rbp":
            must(
                (r[base] == -8 and at >= -168) or (r[base] == -184 and at <= -192),
                "frame isolation",
            )
        return at

    def value(operand):
        if operand.startswith("QWORD PTR "):
            at = address(operand[10:])
            reads.append(at)
            if at not in stack:
                must(
                    at == -1240 and pc == 11 and operand == "QWORD PTR [rsp]",
                    "uninitialized data read",
                )
                return z.BitVec("arbitrary_probe", 64)
            return stack[at]
        if operand.startswith("0x"):
            return z.BitVecVal(int(operand, 16), 64)
        return r[operand]

    def put(operand, v):
        if operand.startswith("QWORD PTR "):
            at = address(operand[10:])
            must(
                operand.startswith("QWORD PTR [rbp")
                or (operand == "QWORD PTR [rdx+0x0]" and at == -72),
                "unreviewed destination",
            )
            writes.append(at)
            stack[at] = v
        else:
            must(
                operand in ("rax", "rcx", "rdx", "rdi", "rsi", "rbp"), "register write"
            )
            r[operand] = v

    def push(v):
        r["rsp"] -= 8
        addr = r["rsp"]
        must(addr in (-8, -176, -184) and addr not in stack, "implicit write")
        control_writes.append(addr)
        stack[addr] = v

    def pop():
        at = r["rsp"]
        must(at in (-8, -176, -184, 0), "implicit read")
        control_reads.append(at)
        r["rsp"] += 8
        return stack[at]

    while pc is not caller_return:
        must(pc in ins and pc not in visited, "control flow")
        visited.add(pc)
        nxt, op, a = ins[pc]
        if op == "push":
            must(a == ["rbp"], "frame save")
            push(r["rbp"])
        elif op == "call":
            must(
                pc == 0x30A and nxt == 0x30F and r["rsp"] == -168
                and (8 + r["rsp"]) % 16 == 0
                and a[0].split()[0] == "0",
                "private ABI",
            )
            must(r["rdi"] == -168 and r["rsi"] == -72, "wrapper pointers")
            push(nxt)
            nxt = 0
        elif op == "leave":
            r["rsp"] = r["rbp"]
            r["rbp"] = pop()
        elif op == "ret":
            nxt = pop()
            must(
                nxt is caller_return
                or (nxt == 0x30F and r["rbp"] == -8 and r["rsp"] == -168),
                "control return",
            )
        elif op == "lea":
            put(a[0], address(a[1]))
        elif op in ("mov", "movabs"):
            put(a[0], value(a[1]))
        elif op == "sub" and a[0] == "rsp":
            r["rsp"] -= int(a[1], 16)
            must(
                (pc, r["rsp"]) in ((0x2B9, -168), (4, -1240))
                and (r["rsp"] + 8) % 16 == 0,
                "frame allocation",
            )
        elif op in ("sub", "add", "and"):
            x, y = map(value, a)
            put(a[0], {"sub": x - y, "add": x + y, "and": x & y}[op])
            flags = None
        elif op == "cmp":
            x, y = map(value, a)
            difference = z.ZeroExt(1, x) - z.ZeroExt(1, y)
            flags = {
                "cf": z.Extract(64, 64, difference) == 1,
                "zf": z.Extract(63, 0, difference) == 0,
            }
        elif op in ("seta", "setae", "setb", "setbe"):
            must(a == ["al"], "byte register")
            cf, zf = flags["cf"], flags["zf"]
            bit = {
                "seta": z.Not(z.Or(cf, zf)),
                "setae": z.Not(cf),
                "setb": cf,
                "setbe": z.Or(cf, zf),
            }[op]
            r["rax"] = z.Concat(
                z.Extract(63, 8, r["rax"]),
                z.If(bit, z.BitVecVal(1, 8), z.BitVecVal(0, 8)),
            )
            flags = None
        elif op == "movzx":
            must(a == ["eax", "al"], "unsigned extension")
            r["rax"] = z.ZeroExt(56, z.Extract(7, 0, r["rax"]))
        elif op == "test":
            x, y = map(value, a)
            flags = {"zf": (x & y) == 0}
        elif op == "cmovne":
            put(a[0], z.If(flags["zf"], value(a[0]), value(a[1])))
            flags = None
        else:
            raise ValueError(op)
        pc = nxt
    must(
        visited == set(ins) and r["rbp"] is caller_rbp and r["rsp"] == 8,
        "ABI preservation",
    )
    must(
        control_reads == [-184, -176, -8, 0] and control_writes == [-8, -176, -184],
        "control trace",
    )
    must(
        min(reads) == -1240 and reads[-1] == writes[-1] == -72,
        "private interval and result chain",
    )
    return r["rax"], dict(
        instructions=len(visited),
        body_bytes=ENTRY, wrapper_bytes=792-ENTRY,
        body_instructions=sum(pc < ENTRY for pc in visited),
        wrapper_instructions=sum(pc >= ENTRY for pc in visited),
        private_stack_bytes=1240, body_frame_bytes=1056, wrapper_frame_bytes=160,
        probe_read_offset=-1240, wrapper_return_pc=0x30F,
        explicit_qword_reads=len(reads),
        explicit_qword_writes=len(writes),
        implicit_reads=control_reads,
        implicit_writes=control_writes,
        final_rsp_delta=8,
        caller_rbp_restored=True,
        caller_return_preserved=True,
    )


def problem(ins):
    """RAX versus economic choice, using exact unsigned 65-bit costs without saturation."""
    words = [z.BitVec(k, 64) for k in ("d", "p", "l", "pfee", "lfee", "gain")]
    actual, shape = interpret(ins, words)
    d, p, l, pfee, lfee, gain = [z.ZeroExt(1, w) for w in words]
    unknown = (1 << 64) - 1
    # The largest sum of two u64 values is 2**65 - 2. No 65-bit carry escapes.
    total_p, total_l = p + pfee, l + lfee
    active = z.And(d != unknown, gain != 0, z.ULE(gain, d))
    valid_p = z.And(p != 0, p != unknown, pfee != unknown)
    valid_l = z.And(l != 0, l != unknown, lfee != unknown)
    planned = z.And(active, valid_p, z.ULE(total_p, d - gain),
                    z.Or(z.Not(valid_l), z.ULT(total_p, total_l)))
    leaf = z.And(active, valid_l, z.ULE(total_l, d - gain),
                 z.Or(z.Not(valid_p), z.ULT(total_l, total_p)))
    expected = z.If(planned, z.BitVecVal(1, 64),
                    z.If(leaf, z.BitVecVal(2, 64), z.BitVecVal(0, 64)))
    solver = z.SolverFor("QF_BV")
    solver.add(z.Or(actual != expected, z.And(planned, leaf)))
    solver.set(timeout=15000)
    return solver, shape


def check(obj):
    must(z.get_version_string() == "4.15.4", "unexpected Z3 version")
    solver, shape = problem(disassemble(obj))
    query = (solver.sexpr() + "\n(check-sat)\n").encode("ascii")
    answer = solver.check()
    must(answer == z.unsat, "inconclusive or incorrect model")
    return dict(
        scope="Fixed ET_REL object and x86-64 SysV ABI; no provenance, linking or execution claim",
        schema="hia.short-selector-independent.v1", object_sha256=PIN,
        object_bytes=len(obj), text_sha256=TEXT, text_bytes=792,
        independent_objective_bits=65, solver="Z3", version=z.get_version_string(),
        disagreement=str(answer), query_sha256=sha256(query).hexdigest(),
        disassembler=tool(["/usr/bin/objdump", "--version"]).splitlines()[0],
        structure=shape,
    ), query


def read_object(stream):
    def unique(items):
        must(len(items) == len(dict(items)), "duplicate field")
        return dict(items)
    raw = stream.read(16385)
    must(len(raw) <= 16384, "input limit")
    info = json.loads(raw, object_pairs_hook=unique)
    must(type(info) is dict and type(info.get("object_hex")) is str
         and re.fullmatch("[0-9a-f]{2896}", info["object_hex"]), "expected 1448 bytes")
    obj = bytes.fromhex(info["object_hex"])
    must(sha256(obj).hexdigest() == PIN and info.get("object", PIN) == PIN
         and info.get("size", len(obj)) == len(obj), "object pin")
    return obj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--query", action="store_true", help="emit regenerated SMT-LIB")
    args = parser.parse_args()
    with args.record.open("rb") as stream:
        result, source = check(read_object(stream))
    if args.query:
        sys.stdout.buffer.write(source)
    else:
        expected = Path(__file__).resolve().with_name("short-direct.smt2").read_bytes()
        must(source == expected, "query differs from the retained bytes")
        print(json.dumps(result, indent=2, sort_keys=True))
