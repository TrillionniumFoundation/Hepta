# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Finite arithmetic model of the instruction subset, with no executable mappings."""
from struct import unpack
from effect_reference import need

MASK = (1 << 64)-1
STACK = 128 << 10
EXTERNAL = 1 << 20


def signed(x, bits):
    return x - ((x >> (bits-1)) << bits)


def observe(text, start, args, payload, writable):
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

    def cond(code):
        return {0: zero, 1: not zero, 2: carry, 3: not carry,
                8: carry and not zero, 9: not carry or zero}[code]

    def view(addr, write):
        if sp <= addr < STACK:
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
        if ins == 0xd4200000:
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
            need(rn == 31 and sp % 16 == 0 and rd < 31, "stack mode")
            address = sp + imm12*8
            need(sp <= address <= STACK-8, "word access")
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
            if rd != 31:
                registers[rd] = value & MASK
        elif ins >> 24 in (0x8a, 0xaa, 0xca):
            registers[rd] = {0x8a: lhs & rhs, 0xaa: lhs | rhs, 0xca: lhs ^ rhs}[ins >> 24]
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
