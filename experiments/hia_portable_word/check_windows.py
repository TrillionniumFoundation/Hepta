# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Restricted COFF and Microsoft x64 supplied-code checks for the word experiment."""
from hashlib import sha256
from struct import unpack_from

from hepta.hia_program import verify_program


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read_library(data, name):
    need(0 < len(data) < 65536 and data.startswith(b"!<arch>\n"), "archive header")
    offset = 8
    rows = []
    for label, mode in ((b"/", b"0"), (b"/", b"0"), (b"word.obj/", b"644")):
        fields = unpack_from("<16s12s6s6s8s10s2s", data, offset)
        need(fields[:5] == (label.ljust(16), b"0".ljust(12), b"0".ljust(6), b"0".ljust(6),
                            mode.ljust(8)) and fields[6] == b"\x60\n", "archive member")
        count = int(fields[5])
        start = offset+60
        end = start+count
        need(0 < count <= len(data)-start and fields[5] == str(count).encode().ljust(10) and
             (not count % 2 or data[end:end+1] == b"\n"), "archive extent")
        rows.append((offset, data[start:end]))
        offset = end + count % 2
    (_, first), (_, second), (where, obj) = rows
    symbol = name.encode("ascii") + b"\0"
    symbol = symbol.ljust((len(symbol)+1) & ~1, b"\0")
    need(offset == len(data) and unpack_from(">II", first) == (1, where) and
         unpack_from("<IIIH", second) == (1, where, 1, 1) and
         first[8:] == second[14:] == symbol, "archive index or tail")
    return obj


def read_object(data, machine, name):
    need(machine in (0x8664, 0xaa64) and 82 <= len(data) < 65536, "Windows object")
    section = unpack_from("<8sIIIIIIHHI", data, 20)
    n = section[3]
    need(0 < n <= 4096 and section == (b".text\0\0\0", 0, 0, n, 60, 0, 0, 0, 0, 0x60500020)
         and unpack_from("<HHIIIHH", data) == (machine, 1, 0, 60+n, 1, 0, 0), "COFF section")
    fields = unpack_from("<8sIhHBBI", data, 60+n)
    need(fields[1:6] == (0, 1, 0x20, 2, 0) and len(data) == 78+n+fields[6], "COFF function")
    raw = name.encode("ascii")
    if len(raw) <= 8:
        need(fields[0] == raw.ljust(8, b"\0") and fields[6] == 4, "COFF short symbol")
    else:
        need(unpack_from("<II", fields[0]) == (0,4) and data[82+n:] == raw+b"\0", "COFF string")
    return data[60:60+n]


def x64(z, text, initial, widths):
    """Decode the exact allowed instructions, including high-bit and stack behavior."""
    need(text[-1:] == b"\xc3", "return")
    volatile = {0,1,2,8,9,10,11}
    regs = dict(zip((1,2,8,9), initial[:4]))
    stack = {40+8*i: item for i, item in enumerate(initial[4:])}
    slots = {40+8*i: width for i, width in enumerate(widths[4:])}
    home = {8,16,24,32}
    flags = None
    faults = []
    cursor = accesses = instructions = 0
    while cursor < len(text)-1:
        instructions += 1
        start = cursor
        rex, op = text[cursor:cursor+2]
        cursor += 2
        need(rex in (0x40,0x44,0x48,0x49,0x4c,0x4d), "REX")
        if op == 0xb8 and rex == 0x48:
            regs[0] = z.BitVecVal(unpack_from("<Q", text, cursor)[0], 64)
            cursor += 8
            continue  # MOV preserves flags.
        if op == 0x0f:
            op = 0xf00 + text[cursor]
            cursor += 1
        modrm = text[cursor]
        cursor += 1
        reg = ((modrm >> 3) & 7) + (8 if rex & 4 else 0)
        rm = (modrm & 7) + (8 if rex & 1 else 0)
        prior, flags = flags, None
        if modrm & 0xc7 == 0x84:
            need(rm == 4 and text[cursor] == 0x24, "RSP only")
            displacement = unpack_from("<i", text, cursor+1)[0]
            cursor += 5
            accesses += 1
            if op == 0x89:
                need(rex == 0x48 and reg == 0 and displacement in home, "home slot write")
                stack[displacement] = regs[0]
            else:
                need(reg in (0,10,11) and displacement in stack, "initialized slot")
                bits = 64 if displacement in home else slots[displacement]
                need(op == (0xfb6 if bits == 8 else 0x8b) and bool(rex & 8) == (bits != 32),
                     "load width")
                regs[reg] = stack[displacement] & ((1 << bits)-1)
            continue
        need(modrm >= 0xc0 and rm in volatile, "register-only form")
        if rex == 0x40 and modrm == 0xc0 and 0xf92 <= op <= 0xf97:
            need(prior and prior[0] == "compare", "SETcc source")
            _, a, b = prior
            cond = {2:z.ULT(a,b), 3:z.UGE(a,b), 4:a == b, 5:a != b,
                    6:z.ULE(a,b), 7:z.UGT(a,b)}[op & 15]
            regs[0] = (regs[0] & ~255) | z.If(cond, z.BitVecVal(1,64), z.BitVecVal(0,64))
            continue
        need(rex & 8, "64-bit instruction")
        if op == 0x89:
            need(reg in volatile, "move source")
            regs[rm] = regs[reg]
        elif op == 0xc1:
            need(reg in (4, 5) and text[cursor] < 64, "shift")
            count = text[cursor]
            cursor += 1
            regs[rm] = regs[rm] << count if reg == 4 else z.LShR(regs[rm], count)
        elif op in (0x01,0x29,0x21,0x09,0x31,0x39):
            need(reg in volatile, "arithmetic register")
            if op == 0x31 and reg == rm:
                regs[rm] = z.BitVecVal(0,64)
            else:
                a, b = regs[rm], regs[reg]
                if op == 0x39:
                    flags = "compare", a, b
                else:
                    regs[rm] = {1:a+b, 0x29:a-b, 0x21:a & b, 9:a | b, 0x31:a ^ b}[op]
        elif op == 0xfaf:
            need(reg in volatile, "multiply destination")
            regs[reg] = regs[reg]*regs[rm]
        elif op == 0xf7 and reg == 2:
            regs[rm] = ~regs[rm]
        elif op == 0xf7 and reg == 6:
            need(rm == 10, "divisor register")
            faults.extend((regs[2] != 0, regs[10] == 0))
            regs[0] = z.UDiv(regs[0], regs[10])
            regs.pop(2)  # Remainder cannot be read without a fresh definition.
        elif op == 0x85 and reg == rm == 11:
            flags = "zero", regs[11] == 0
        elif op == 0xf44:
            need(reg == 0 and rm == 10 and prior and prior[0] == "zero", "CMOVE source")
            regs[reg] = z.If(prior[1], regs[rm], regs[reg])
        else:
            raise ValueError("unmodeled instruction at " + str(start))
    need(cursor == len(text)-1, "truncated code")
    return regs[0], faults, instructions+1, accesses


def validate(checker, core, data, machine):
    import z3 as z
    need(z.get_version_string() == "4.15.4", "Z3 version")
    p = verify_program(core.canonical_bytes)
    fn, = p.as_dict()["functions"]
    text = read_object(data, machine, fn["name"])
    widths = [int(a["type"][1:]) for a in fn["params"]]
    initial = [z.BitVec("arg" + str(i), 64) for i in range(len(widths))]
    expected, faults = checker["expected"](z, fn, initial)
    if machine == 0x8664:
        actual, arithmetic, instructions, accesses = x64(z, text, initial, widths)
        faults.extend(arithmetic)
    else:
        actual = checker["decoded"](z, text, initial)
        instructions, accesses = len(text)//4, 0
    solver = z.Solver()
    solver.add(z.Or(expected != actual, *faults))
    query = solver.to_smt2().encode()
    solver.set(timeout=15000)
    return dict(result=str(solver.check()), query_sha256=sha256(query).hexdigest(),
                object_sha256=sha256(data).hexdigest(), text_sha256=sha256(text).hexdigest(),
                core_sha256=p.sha256, instructions=instructions, stack_accesses=accesses,
                modeled_faults=len(faults))
