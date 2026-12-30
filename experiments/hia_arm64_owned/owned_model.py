# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Finite arithmetic model of the instruction subset, with no executable mappings."""
from struct import unpack
from owned_reference import need

MASK = (1 << 64)-1
STACK = 128 << 10
EXTERNAL = 1 << 20


def signed(x, bits):
    return x - ((x >> (bits-1)) << bits)


def observe(text, start, args, payload, writable, audit=None):
    words = unpack("<"+"I"*(len(text)//4), text)
    registers = [0x3535353535353535]*31 + [0]
    registers[:len(args)] = args
    registers[30] = MASK
    memory = bytearray(b"\xa5"*STACK)
    data = bytearray(payload)
    pc = start // 4
    sp = STACK
    deepest = STACK
    carry = False
    zero = False
    writes = 0
    signed_lt = False
    nodes = set()
    audit = {} if audit is None else audit
    payloads = bytearray(STACK)

    def cond(code):
        return {0: zero, 1: not zero, 2: carry, 3: not carry,
                8: carry and not zero, 9: not carry or zero,
                10: not signed_lt, 11: signed_lt, 12: not signed_lt and not zero, 13: signed_lt or zero}[code]

    def view(addr, write):
        if sp <= addr < STACK:
            need(payloads[addr], ("unallocated byte", addr))
            return memory, addr
        need(EXTERNAL <= addr < EXTERNAL+len(data), ("address", addr))
        need(not write or writable, "external permission")
        return data, addr-EXTERNAL

    for step in range(1, 400001):
        need(0 <= pc < len(words), "instruction address")
        ins = words[pc]
        next_pc = pc + 1
        rd, rn, rm = ins & 31, ins >> 5 & 31, ins >> 16 & 31
        lhs, rhs = registers[rn], registers[rm]
        branch = ins >> 5 & 0x7ffff
        imm12 = ins >> 10 & 4095
        if ins & 0xffe0001f == 0xd4200000:
            reason = (ins >> 5) & 65535
            audit["trap"] = {1: "user", 2: "bounds", 3: "allocation",
                             4: "overflow", 5: "division_by_zero"}[reason]
            return None, bytes(data), writes, step, STACK-deepest
        if ins == 0xd65f03c0:
            if registers[30] == MASK:
                need(sp == STACK, "stack restored")
                return registers[0], bytes(data), writes, step, STACK-deepest
            need(registers[30] % 4 == 0, "LR alignment")
            next_pc = registers[30] // 4
        elif ins >> 26 in (5, 37):
            if ins >> 26 == 37:
                registers[30] = next_pc*4
            next_pc = pc + signed(ins & 0x3ffffff, 26)
        elif ins >> 24 == 0x54:
            if cond(ins & 15):
                next_pc = pc + signed(branch, 19)
        elif ins >> 24 in (0xb4, 0xb5):
            if bool(registers[rd]) == bool((ins >> 24) & 1):
                next_pc = pc + signed(branch, 19)
        elif ins >> 24 == 0xf9:
            need(sp % 16 == 0 and rd < 31, "stack mode")
            address = (sp if rn == 31 else lhs) + imm12*8
            need(sp <= address <= STACK-8, "word access")
            if rn != 31:
                need(imm12 in (0, 1, 2), "chain field")
                if ins >> 22 & 1:
                    need(rn == 0 and lhs in nodes, "unknown node")
                    if imm12 == 0:
                        nodes.remove(lhs)
                        audit["pop"] = audit.get("pop", 0)+1
                else:
                    need(rn == 9 and registers[10] <= lhs <= registers[11]-24, "node allocation")
                    if imm12 == 0:
                        need(lhs not in nodes and lhs % 8 == 0, "node alignment")
                        nodes.add(lhs)
                        audit["push"] = audit.get("push", 0)+1
            if ins >> 22 & 1:
                registers[rd] = int.from_bytes(memory[address:address+8], "little")
            else:
                memory[address:address+8] = registers[rd].to_bytes(8, "little")
        elif ins >> 24 == 0x38:
            post = (ins >> 10 & 3) == 1
            offset = 0 if post else rhs
            store = (ins >> 22 & 1) == 0
            region, index = view(lhs+offset, store)
            if store:
                region[index] = registers[rd] & 255
                writes += region is data
            else:
                registers[rd] = region[index]
            if post:
                registers[rn] += signed(ins >> 12 & 511, 9)
        elif ins >> 24 in (0xd2, 0xf2):
            shift = (ins >> 21 & 3)*16
            keep = registers[rd] & ~(65535 << shift) if ins >> 24 == 0xf2 else 0
            registers[rd] = keep | (((ins >> 5) & 65535) << shift)
        elif ins == 0x927df129:
            registers[rd] = lhs & ~7
        elif ins & 0xfffffc00 == 0x93407c00:
            registers[rd] = signed(lhs & 0xffffffff, 32) & MASK
        elif ins >> 22 == 0xd3400000 >> 22:
            low, high = (ins >> 16 & 63), (ins >> 10 & 63)
            need(low <= high, "UBFM profile")
            registers[rd] = (lhs >> low) & ((1 << (high-low+1))-1)
        elif ins >> 24 in (0x91, 0xd1):
            value = sp if rn == 31 else lhs
            delta = imm12 << (12 if ins >> 22 & 1 else 0)
            value += delta if ins >> 24 == 0x91 else -delta
            if rd == 31:
                sp = value
                need(0 <= sp <= STACK and sp % 16 == 0, "stack extent")
                deepest = min(sp, deepest)
            else:
                registers[rd] = value & MASK
        elif ins >> 24 in (0x8b, 0xcb, 0xab, 0xeb, 0xf1):
            add = ins >> 24 in (0x8b, 0xab)
            if ins >> 24 == 0xf1:
                rhs = imm12
            value = lhs+rhs if add else lhs-rhs
            if (ins >> 29) & 1:
                zero = (value & MASK) == 0
                carry = value > MASK if add else value >= 0
                signed_lt = signed(lhs,64) < signed(rhs,64)
            if ins == 0x8b01014a:
                need(STACK-16368 <= lhs <= value <= registers[11] == STACK, "payload allocation")
                payloads[lhs:value] = b"\x01"*rhs
                audit["payload"] = audit.get("payload", 0) + rhs
            if rd != 31:
                registers[rd] = value & MASK
        elif ins >> 24 in (0x8a, 0xaa, 0xca):
            registers[rd] = {0x8a: lhs & rhs, 0xaa: lhs | rhs, 0xca: lhs ^ rhs}[ins >> 24]
        elif ins == 0x9ac12400:
            registers[rd] = lhs >> (rhs & 63)
        elif ins == 0x9ac10800:
            registers[rd] = lhs // rhs if rhs else 0
        elif ins >> 24 == 0x9a:
            yes = cond(ins >> 12 & 15)
            registers[rd] = lhs if yes else (rhs + ((ins >> 10) & 1)) & MASK
        elif ins == 0x9bc17c02:
            registers[rd] = lhs*rhs >> 64
        elif ins >> 24 == 0x9b:
            registers[rd] = lhs*rhs & MASK
        else:
            raise ValueError(("unmodeled", hex(ins)))
        need(registers[31] == 0, "zero register")
        pc = next_pc
    raise ValueError("instruction limit")
