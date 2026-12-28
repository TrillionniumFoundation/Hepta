# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Translation validation for actual A64 byte-graph images, from entry to RET.

Each block starts with arbitrary typed inputs. Every defining record must
preserve the slot invariant for all live values. Calls use induction over
strictly forward function edges. No emitter or emulator is run.
"""
from collections import Counter
from functools import cache
from hashlib import sha256
from struct import iter_unpack
from typing import NamedTuple

import z3 as z

BASE, ENTRY = 0x400000, 256
# Fixed ELF header and sweep harness, excluding the two segment-size fields.
PREFIX = bytes.fromhex(
    "7f454c460201010000000000000000000200b70001000000b000400000000000"
    "4000000000000000000000000000000000000000400038000200000000000000"
    "0100000005000000000000000000000000004000000000000000400000000000"
    "00000000000000000000000000000000000001000000000051e5746406000000"
    "0000000000000000000000000000000000000000000000000000000000000000"
    "00000000000000001000000000000000ff0304d1130080d2f4030091e00313aa"
    "1000009480160038730600917f0204f161ffff54200080d2e1030091022080d2"
    "080880d2010000d41f0004f1e0079f9aa80b80d2010000d4400080d2fdffff17"
)


def need(test, reason):
    if not test:
        raise ValueError(reason)


class Instruction(NamedTuple):
    pc: int
    op: str
    arg: int = 0
    offset: int = 0


# Rigid register fields are part of the decoded subset (W0, W1, W2, SP, X30).
_SINGLE = {
    0x0b010000: "add", 0x4b010000: "sub", 0x1b017c00: "mul",
    0x2a2003e0: "mvn", 0x4a010000: "eor", 0x0a010000: "and",
    0x2a010000: "orr", 0x52000000: "eor_one", 0x6b01001f: "cmp",
    0x7100001f: "cmp_zero", 0xd65f03c0: "ret",
}


def _instruction(pc, word):
    if word in _SINGLE:
        return Instruction(pc, _SINGLE[word])
    top = word & 0xffc003e0
    if top in (0xb90003e0, 0xb94003e0, 0xf90003e0, 0xf94003e0):
        wide = bool(word & (1 << 30))
        op = "ldr" if word & (1 << 22) else "str"
        return Instruction(pc, op + ("x" if wide else "w"), word & 31,
                           ((word >> 10) & 4095) * (8 if wide else 4))
    if word & 0xffc003ff in (0xd10003ff, 0x910003ff):
        return Instruction(pc, "decr" if word & (1 << 30) else "incr", (word >> 10) & 4095)
    if word & 0xffe0001f == 0x52800000:
        return Instruction(pc, "movz", (word >> 5) & 65535)
    if word & 0xffff83ff == 0x53000000:  # UBFM W0, W0, #0, #imms
        return Instruction(pc, "ubfm", (word >> 10) & 31)
    if word & 0xffff0fff in (0x1a9f07e0, 0x1a820020):
        op = "csinc" if word & 0x400 else "csel"
        return Instruction(pc, op, (word >> 12) & 15)
    if word & 0xfc000000 in (0x14000000, 0x94000000):
        return Instruction(pc, "bl" if word >> 31 else "b", word & 0x3ffffff)
    if word & 0xff00001f in (0x34000000, 0x35000000):
        return Instruction(pc, "cbnz" if word & 0x01000000 else "cbz", (word >> 5) & 0x7ffff)
    raise ValueError(f"unsupported A64 word at {pc}")


def decode(image: bytes):
    need(type(image) is bytes and ENTRY < len(image) < 65536 and len(image) % 4 == 0, "image extent")
    need(image[96:112] == len(image).to_bytes(8, "little") * 2, "ELF segment extents")
    need(image[:96] + bytes(16) + image[112:ENTRY] == PREFIX, "ELF or harness")
    return [_instruction(ENTRY + 4*i, word) for i, (word,) in enumerate(iter_unpack("<I", image[ENTRY:]))]


def bv(number, width=64):
    return z.BitVecVal(number, width)


def word(term):
    return z.ZeroExt(32 - term.size(), term)


def _prove(obligations):
    """A satisfiable counterexample, a solver failure or unknown all reject."""
    solver = z.SolverFor("QF_UFBV")
    solver.set(timeout=10000)
    solver.add(z.Or(*(z.Not(formula) for _, formula in obligations)))
    result = solver.check()
    if result == z.sat:
        model = solver.model()
        for label, formula in obligations:
            if z.is_false(model.eval(formula, model_completion=True)):
                raise ValueError("A64 counterexample: " + label)
    need(result == z.unsat, "A64 obligations unresolved")


@cache
def _frame_proof():
    """Negation of the aligned, non-wrapping stack invariant at arbitrary depth."""
    top, level, depth, i, j = z.BitVecs("initial_sp level depth slot_i slot_j", 64)
    frame = top - (level << 7)
    end = frame + 128
    saved = frame + 120
    a, b = frame + (i << 2), frame + (j << 2)
    valid = z.And(z.UGE(top, depth << 7), top & 15 == 0, z.UGE(level, 1),
                  z.ULE(level, depth), z.ULE(depth, 4),
                  z.ULT(i, 27), z.ULT(j, 27))
    prop = z.And(
        frame & 15 == 0, z.UGE(frame, top - (depth << 7)), z.ULT(frame, end), z.ULE(end, top),
        saved + 8 == end, z.UGE(saved, frame), saved & 7 == 0,
        a & 3 == 0, z.UGE(a, frame), z.ULT(a + 3, saved),
        z.Implies(i != j, z.Or(z.ULT(a + 3, b), z.ULT(b + 3, a))),
        z.Implies(z.ULT(level, depth), z.ULT(top - ((level + 1) << 7) + 127, frame)))
    obligations = [("stack separation", z.Implies(valid, prop))]

    # Byte 0 is the low byte of this 128-byte little-endian frame. A local
    # write may happen after any earlier writes, with any link value.
    prior = z.BitVec("frame_before", 1024)
    lr = z.BitVec("saved_x30", 64)
    value = z.BitVec("stored_w", 32)
    linked = z.Concat(lr, z.Extract(959, 0, prior))
    for slot in range(27):
        bit = slot * 32
        mask = bv(0xffffffff << bit, 1024)
        after = (linked & ~mask) | (z.ZeroExt(992, value) << bit)
        read = z.Concat(*(z.Extract(k+7, k, after) for k in range(bit+24, bit-1, -8)))
        unchanged = z.And(read == value, (after & ~mask) == (linked & ~mask),
                          z.Extract(1023, 960, after) == lr)
        obligations.append((f"slot {slot} write", unchanged))
    _prove(obligations)
    return len(obligations)


def _source(op, args):
    """The wire uses width-one booleans and unsigned width-eight integers."""
    a = args[0]
    if op in (7, 19):
        return ~a
    b = args[1]
    if op == 20:
        return z.If(a == 1, b, args[2])
    if 11 <= op <= 16:
        condition = (a == b, a != b, z.ULT(a, b), z.ULE(a, b), z.UGT(a, b), z.UGE(a, b))[op - 11]
        return z.If(condition, bv(1, 1), bv(0, 1))
    return {4: a+b, 5: a-b, 6: a*b, 8: a^b, 9: a&b, 10: a|b, 17: a&b, 18: a|b}[op]


def _condition(left, right, cond):
    """SUBS WZR, left, right. Only the Z and C flags are consumed here."""
    flags = z.ZeroExt(1, left) + z.ZeroExt(1, ~right) + 1
    zero = z.Extract(31, 0, flags) == 0
    carry = z.Extract(32, 32, flags) == 1
    choices = {0: zero, 1: z.Not(zero), 2: carry, 3: z.Not(carry),
               8: z.And(carry, z.Not(zero)), 9: z.Or(z.Not(carry), zero)}
    need(cond in choices, "unsupported A64 condition")
    return choices[cond]


def _branch(ins):
    width = 19 if ins.op in ("cbz", "cbnz") else 26
    disp = z.SignExt(64 - width, bv(ins.arg, width)) << 2
    return bv(BASE + ins.pc) + disp


class _Validation:
    def __init__(self, rows, code):
        self.rows = rows
        self.code = code
        self.index = 0
        self.labels = []
        self.fixups = []
        self.obligations = []
        self.canonical = True
        self.max_slots = 0
        self.callees = {}

    def claim(self, label, expression):
        self.obligations.append((f"row {self.row} {label}", expression))

    def pc(self):
        return ENTRY + self.index * 4

    def take(self, *allowed):
        need(self.index < len(self.code), "truncated instruction sequence")
        ins = self.code[self.index]
        self.index += 1
        need(ins.op in allowed, f"wrong instruction at {ins.pc}")
        return ins

    def store(self, reg, width):
        ins = self.take("strw")
        slot = len(self.values)
        need(slot < 27 and ins.arg == reg and ins.offset == 4*slot, "incorrect local store")
        # Fresh universally tested values strengthen the next invariant: no
        # dependency on constant folding or reachability within this graph.
        self.values.append(z.BitVec(f"r{self.row}s{slot}", width))
        self.max_slots = max(self.max_slots, slot+1)

    def load(self, slots):
        result = []
        for reg, slot in enumerate(slots):
            ins = self.take("ldrw")
            need(ins.arg == reg and ins.offset // 4 < len(self.values), "register or uninitialized load")
            self.canonical &= ins.offset == 4*(slot-1)
            result.append(word(self.values[ins.offset // 4]))
        return result

    def header(self, row):
        if row[0] == 1:
            self.fn = self.row
            self.callees[self.fn] = []
            self.size = self.take("decr").arg
            self.link = self.take("strx")
            need(self.size == 128 and (self.link.arg, self.link.offset) == (30, 120), "frame allocation")
        self.values = []
        for reg, typ in enumerate(row[2:5].rstrip(b"\0")):
            self.store(reg, 8 if typ == 1 else 1)

    def transfer(self, fields, call=False):
        target = fields[0]
        slots = fields[1:].rstrip(b"\0")
        registers = self.load(slots)
        ins = self.take("bl" if call else "b")
        self.fixups.append((self.row, ins, target))
        for actual, slot in zip(registers, slots):
            self.claim("edge arguments", actual == word(self.values[slot-1]))
        if call:
            self.callees[self.fn].append(target)
            # The callee gets these exact arguments and must restore LR and
            # SP. The unique continuation is the following store to this frame.
            need(self.pc() == ins.pc + 4, "call continuation")
            width = 8 if self.rows[target][1] == 1 else 1
            # Universal summary, never an assumed concrete implementation.
            # The target is separately proved to be exactly this callee.
            signature = [z.BitVecSort(32)] * len(slots)
            summary = z.Function(f"callee_{target}", *signature, z.BitVecSort(width))
            inputs = [word(self.values[s-1]) for s in slots]
            self.claim("call result", word(summary(*registers)) == word(summary(*inputs)))
            self.store(0, width)

    def finish(self, row):
        if row[0] == 22:
            result, = self.load(row[1:2])
            link = self.take("ldrx")
            size = self.take("incr").arg
            self.take("ret")
            need(link.arg == 30 and link.offset == self.link.offset and size == self.size,
                 "link or stack restoration")
            bound = 255 if self.rows[self.fn][1] == 1 else 1
            self.claim("return", z.And(result == word(self.values[row[1]-1]), z.ULE(result, bound)))
        elif row[0] == 23:
            self.transfer(row[1:5])
        else:
            cond, = self.load(row[1:2])
            test = self.take("cbz", "cbnz")
            yes = bv(BASE + self.pc())
            self.transfer(row[2:6])
            no = bv(BASE + self.pc())
            self.transfer(row[6:10])
            taken = cond == 0 if test.op == "cbz" else cond != 0
            actual = z.If(taken, _branch(test), bv(BASE + test.pc + 4))
            expected = z.If(self.values[row[1]-1] == 1, yes, no)
            self.claim("conditional target", actual == expected)

    def operation(self, row):
        op = row[0]
        if op == 3:
            expect = bv(row[1], 8 if row[2] == 1 else 1)
            value = bv(self.take("movz").arg, 32)
        else:
            slots = row[1:4].rstrip(b"\0")
            expect = _source(op, [self.values[s-1] for s in slots])
            args = self.load(slots)
            a = args[0]
            if 11 <= op <= 16:
                self.take("cmp")
                cond = self.take("csinc").arg
                # CSINC W0, WZR, WZR, cond returns zero on a true condition.
                value = z.If(_condition(a, args[1], cond), bv(0, 32), bv(1, 32))
                self.canonical &= cond == (1, 0, 2, 8, 9, 3)[op - 11]
            elif op == 20:
                self.take("cmp_zero")
                cond = self.take("csel").arg
                value = z.If(_condition(a, bv(0, 32), cond), args[1], args[2])
                self.canonical &= cond == 1
            else:
                if len(args) == 1:
                    name = self.take("mvn", "eor_one").op
                    value = ~a if name == "mvn" else a ^ 1
                else:
                    name = self.take("add", "sub", "mul", "eor", "and", "orr").op
                    b = args[1]
                    value = {"add": a+b, "sub": a-b, "mul": a*b, "eor": a^b, "and": a&b, "orr": a|b}[name]
                self.canonical &= name == {4: "add", 5: "sub", 6: "mul", 7: "mvn", 8: "eor",
                                          9: "and", 10: "orr", 17: "and", 18: "orr", 19: "eor_one"}[op]
                if 4 <= op <= 7:
                    high = self.take("ubfm").arg
                    value = z.ZeroExt(31-high, z.Extract(high, 0, value))
                    self.canonical &= high == 7
        self.claim("result", value == word(expect))
        self.store(0, expect.size())

    def validate(self):
        for self.row, row in enumerate(self.rows):
            self.labels.append(self.pc())
            if row[0] <= 2:
                self.header(row)
            elif row[0] <= 20:
                self.operation(row)
            elif row[0] == 21:
                self.transfer(row[1:5], call=True)
            else:
                self.finish(row)
        need(self.index == len(self.code), "unconsumed A64 words")
        for row, ins, target in self.fixups:
            self.row = row
            self.claim(ins.op + " target", _branch(ins) == bv(BASE + self.labels[target]))
        depths = {}
        for fn, calls in reversed(self.callees.items()):
            need(all(t in depths for t in calls), "cyclic calls")
            depths[fn] = 1 + max((depths[t] for t in calls), default=0)
        need(max(depths.values()) <= 4, "stack depth")
        _prove(self.obligations)
        need(self.canonical, "noncanonical equivalent encoding")
        shared = _frame_proof()
        return dict(words=len(self.code), records=len(self.rows), max_slots=self.max_slots,
                    functions=len(depths), entry_stack_bound=128 * depths[0],
                    obligations=len(self.obligations), shared_frame_lemmas=shared,
                    counts=dict(Counter(str(r[0]) for r in self.rows)))


def verify(wire: bytes, image: bytes) -> dict:
    """Check immutable wire-to-code correspondence. No authority for the wire itself."""
    from reference import _check
    need(z.get_version_string() == "4.15.4", "unqualified Z3 version")
    stats = _Validation(_check(wire), decode(image)).validate()
    return dict(schema="hia.a64.byte-graph-refinement.v1", wire=sha256(wire).hexdigest(),
                elf=sha256(image).hexdigest(), z3=z.get_version_string(), counterexamples="unsat",
                caller_proved=False, target_native_execution=False, release_authority=False, **stats)


def verify_program(program, image: bytes) -> dict:
    """Bind the image to an independently readmitted v9 primitive graph."""
    from hepta.hia_program import verify_program as readmit
    from reference import encode
    checked = readmit(program)
    return dict(verify(encode(checked), image), core=checked.sha256)
