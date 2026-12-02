"""Closed A64 scalar instruction encoder used by the direct Core backend.

Instruction words are generated here, without an assembler or LLVM. Only the
reviewed 64-bit integer forms below are admitted. Branches remain symbolic until
all targets have been defined; no external relocation is silently synthesized.
"""
from __future__ import annotations

import struct

MAX_TEXT_BYTES = 16 * 1024 * 1024
CONDITIONS = {"eq": 0, "ne": 1, "cs": 2, "cc": 3, "mi": 4, "pl": 5,
              "vs": 6, "vc": 7, "hi": 8, "ls": 9, "ge": 10, "lt": 11,
              "gt": 12, "le": 13}


class AArch64EncodingError(ValueError):
    pass


def _integer(value, lower, upper, what):
    if type(value) is not int or not lower <= value < upper:
        raise AArch64EncodingError("invalid " + what)
    return value


def _register(value):
    return _integer(value, 0, 32, "A64 register")


def _condition(value):
    if type(value) is not str or value not in CONDITIONS:
        raise AArch64EncodingError("unsupported A64 condition")
    return CONDITIONS[value]


class Code:
    """Fixed-width little-endian A64 text with checked local branch fixups.

    Register 31 means ZR for register arithmetic and SP for load/store or
    immediate add/sub, following the ISA. The compiler uses x9--x12 as scratch,
    preserves x29/x30, and never uses platform register x18.
    """
    def __init__(self):
        self.data = bytearray()
        self.labels = {}
        self.fixups = []

    def word(self, value):
        _integer(value, 0, 1 << 32, "A64 instruction word")
        if len(self.data) + 4 > MAX_TEXT_BYTES:
            raise AArch64EncodingError("direct A64 text exceeds 16 MiB")
        self.data.extend(struct.pack("<I", value))

    def label(self, name):
        if type(name) is not str or not name or name in self.labels:
            raise AArch64EncodingError("invalid or duplicate A64 label")
        self.labels[name] = len(self.data)

    def mov_imm(self, rd, value):
        _integer(rd, 0, 31, "MOV destination")
        _integer(value, 0, 1 << 64, "MOV immediate")
        self.word(0xd2800000 | ((value & 0xffff) << 5) | rd)
        for shift in (16, 32, 48):
            part = (value >> shift) & 0xffff
            if part:
                self.word(0xf2800000 | ((shift // 16) << 21) | (part << 5) | rd)

    def mov(self, rd, rn):
        self.word(0xaa0003e0 | (_register(rn) << 16) | _register(rd))

    def immediate(self, op, rd, rn, value):
        bases = {"add": 0x91000000, "sub": 0xd1000000}
        if op not in bases:
            raise AArch64EncodingError("unsupported immediate arithmetic")
        _integer(value, 0, 0x1000000, "arithmetic immediate")
        shift = 0
        if value > 4095:
            if value % 4096 or value // 4096 > 4095:
                raise AArch64EncodingError("unencodable A64 arithmetic immediate")
            value //= 4096
            shift = 1
        self.word(bases[op] | (shift << 22) | (value << 10)
                  | (_register(rn) << 5) | _register(rd))

    def arithmetic(self, op, rd, rn, rm, *, flags=False):
        bases = {"add": 0x8b000000, "sub": 0xcb000000}
        if op not in bases or type(flags) is not bool:
            raise AArch64EncodingError("unsupported register arithmetic")
        self.word(bases[op] | (int(flags) << 29) | (_register(rm) << 16)
                  | (_register(rn) << 5) | _register(rd))

    def compare(self, rn, rm):
        self.arithmetic("sub", 31, rn, rm, flags=True)

    def logical(self, op, rd, rn, rm):
        bases = {"and": 0x8a000000, "or": 0xaa000000, "xor": 0xca000000,
                 "orn": 0xaa200000}
        if op not in bases:
            raise AArch64EncodingError("unsupported logical instruction")
        self.word(bases[op] | (_register(rm) << 16)
                  | (_register(rn) << 5) | _register(rd))

    def multiply(self, op, rd, rn, rm):
        bases = {"mul": 0x9b007c00, "smulh": 0x9b407c00,
                 "umulh": 0x9bc07c00}
        if op not in bases:
            raise AArch64EncodingError("unsupported multiply instruction")
        self.word(bases[op] | (_register(rm) << 16)
                  | (_register(rn) << 5) | _register(rd))

    def divide(self, signed, rd, rn, rm):
        if type(signed) is not bool:
            raise AArch64EncodingError("division signedness must be exact bool")
        self.word((0x9ac00c00 if signed else 0x9ac00800)
                  | (_register(rm) << 16) | (_register(rn) << 5) | _register(rd))

    def msub(self, rd, rn, rm, ra):
        self.word(0x9b008000 | (_register(rm) << 16) | (_register(ra) << 10)
                  | (_register(rn) << 5) | _register(rd))

    def shift(self, op, rd, rn, rm):
        bases = {"lsl": 0x9ac02000, "lsr": 0x9ac02400, "asr": 0x9ac02800}
        if op not in bases:
            raise AArch64EncodingError("unsupported variable shift")
        self.word(bases[op] | (_register(rm) << 16)
                  | (_register(rn) << 5) | _register(rd))

    def bitfield(self, signed, rd, rn, immr, imms):
        if type(signed) is not bool:
            raise AArch64EncodingError("bitfield signedness must be exact bool")
        self.word((0x93400000 if signed else 0xd3400000)
                  | (_integer(immr, 0, 64, "bitfield rotate") << 16)
                  | (_integer(imms, 0, 64, "bitfield mask") << 10)
                  | (_register(rn) << 5) | _register(rd))

    def cset(self, rd, condition):
        self.word(0x9a9f07e0 | ((_condition(condition) ^ 1) << 12) | _register(rd))

    def csel(self, rd, rn, rm, condition):
        self.word(0x9a800000 | (_register(rm) << 16)
                  | (_condition(condition) << 12) | (_register(rn) << 5) | _register(rd))

    def memory(self, load, rt, rn, offset):
        if type(load) is not bool or type(offset) is not int or offset % 8:
            raise AArch64EncodingError("unaligned A64 stack word access")
        _integer(offset, 0, 32768, "word access offset")
        self.word((0xf9400000 if load else 0xf9000000) | ((offset // 8) << 10)
                  | (_register(rn) << 5) | _register(rt))

    def branch(self, target, *, link=False):
        if type(target) is not str or not target or type(link) is not bool:
            raise AArch64EncodingError("invalid A64 branch")
        self.fixups.append((len(self.data), target, link))
        self.word(0x94000000 if link else 0x14000000)

    def conditional(self, condition, target):
        # The inverse condition skips an unconditional B. This admits the
        # complete 16 MiB text bound without a hidden +/-1 MiB conditional limit.
        self.word(0x54000000 | (2 << 5) | (_condition(condition) ^ 1))
        self.branch(target)

    def ret(self):
        self.word(0xd65f03c0)

    def svc(self):
        self.word(0xd4000001)

    def brk(self):
        self.word(0xd4200000)

    def finalize(self):
        if not self.data or len(self.data) % 4 or len(self.data) > MAX_TEXT_BYTES:
            raise AArch64EncodingError("invalid A64 text extent")
        result = bytearray(self.data)
        for offset, target, link in self.fixups:
            if target not in self.labels:
                raise AArch64EncodingError("undefined A64 branch target: " + target)
            delta = self.labels[target] - offset
            if delta % 4 or not -(1 << 27) <= delta < (1 << 27):
                raise AArch64EncodingError("out-of-range A64 branch")
            base = 0x94000000 if link else 0x14000000
            if struct.unpack_from("<I", result, offset)[0] != base:
                raise AArch64EncodingError("mutated A64 branch placeholder")
            struct.pack_into("<I", result, offset, base | ((delta // 4) & 0x3ffffff))
        return bytes(result)
