"""Independent, limited translation validation of eight linked A64 word fixtures.

The inputs are frozen by the earlier emulation record. Model the integer subset
seen on paths from the exported entry, not ELF loading or the entire ISA. Use a
separate, private stack, ordinary little-endian memory and a non-returning abort.
This experiment grants no execution authority.
"""
import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from elftools.elf.elffile import ELFFile
import z3 as z

CODE, ABORT, RETURN, STACK = 0x100000, 0x140000, 0x200000, 0x400000
MASK = (1 << 64) - 1
INITIAL = [z.BitVec("x%d" % i, 64) for i in range(30)] + [z.BitVecVal(RETURN, 64)]
MEM = z.Array("data", z.BitVecSort(64), z.BitVecSort(8))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bv(x):
    return z.BitVecVal(x, 64)


def number(x):
    v = z.simplify(x)
    require(z.is_bv_value(v), "concrete address required")
    return v.as_long()


def signed(x, n):
    return (x ^ (1 << (n-1))) - (1 << (n-1))


def widen(x):
    return z.ZeroExt(1, x)


def solve(expr):
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(z.simplify(expr))
    answer = solver.check()
    require(answer != z.unknown, "solver did not decide the query")
    return str(answer)


@dataclass
class State:
    pc: int
    registers: list
    stack: dict
    path: object
    sp: int = STACK
    zero: object = None
    carry: object = None
    data: object = MEM
    events: tuple = ()
    steps: int = 0

    def read(self, i):
        return bv(0) if i == 31 else self.registers[i]

    def write(self, i, value):
        if i != 31:
            self.registers[i] = z.simplify(value)

    def access(self, address, register, load):
        # Only concrete, aligned private frame accesses and symbolic external
        # addresses occur in this closed set of linked programs.
        address = z.simplify(address)
        if z.is_bv_value(address):
            a = number(address)
            require(a % 8 == 0 and self.sp <= a < STACK, "frame bounds")
            if load:
                self.write(register, self.stack.setdefault(a, z.BitVec("stack_%x" % a, 64)))
            else:
                self.stack[a] = self.read(register)
            return
        if load:
            value = z.Concat(*(z.Select(self.data, address + i) for i in reversed(range(8))))
            self.write(register, value)
        else:
            value = self.read(register)
            for i in range(8):
                self.data = z.Store(self.data, address + i, z.Extract(i*8+7, i*8, value))
        self.events += (("read" if load else "write", address, value),)

    def condition(self, code):
        require(self.zero is not None and self.carry is not None, "undefined flags")
        return {0: self.zero, 1: z.Not(self.zero), 2: self.carry, 3: z.Not(self.carry),
                9: z.Or(z.Not(self.carry), self.zero)}[code]


def paths(text, entry):
    work = [State(entry, INITIAL.copy(), {}, z.BoolVal(True))]
    leaves, reached = [], set()
    while work:
        s = work.pop()
        require(len(work) + len(leaves) < 128, "path bound")
        while s.pc not in (ABORT, RETURN):
            pc = s.pc
            require(CODE <= pc <= CODE + len(text) - 4 and pc % 4 == 0 and s.steps < 256, "PC or step bound")
            reached.add(pc)
            w, = struct.unpack_from("<I", text, pc-CODE)
            s.pc += 4
            s.steps += 1
            d, n, m = w & 31, (w >> 5) & 31, (w >> 16) & 31
            a, b = s.read(n), s.read(m)
            if w == 0xa9bf7bfd:  # stp x29,x30,[sp,#-16]!
                s.sp -= 16
                s.access(bv(s.sp), 29, False)
                s.access(bv(s.sp + 8), 30, False)
            elif w == 0xa8c17bfd:  # ldp x29,x30,[sp],#16
                s.access(bv(s.sp), 29, True)
                s.access(bv(s.sp + 8), 30, True)
                s.sp += 16
            elif w == 0xd65f03c0:
                s.pc = number(s.read(30))
            elif w & 0x7c000000 == 0x14000000:  # B/BL
                if w >> 31:
                    s.write(30, bv(pc + 4))
                s.pc = pc + 4 * signed(w & 0x3ffffff, 26)
            elif w & 0xff000010 == 0x54000000:
                taken = s.condition(w & 15)
                target = pc + 4 * signed((w >> 5) & 0x7ffff, 19)
                work.append(replace(s, pc=target, registers=s.registers.copy(), stack=s.stack.copy(),
                                    path=z.And(s.path, taken)))
                s.path = z.And(s.path, z.Not(taken))
            elif w & 0xffc00000 in (0x91000000, 0xd1000000):
                imm = (w >> 10) & 4095
                src = bv(s.sp) if n == 31 else a
                value = src - imm if w & 0x40000000 else src + imm
                if d == 31:
                    s.sp = number(value)
                else:
                    s.write(d, value)
            elif w & 0xfffffc00 in (0xf9400000, 0xf9000000):
                s.access(bv(s.sp) if n == 31 else a, d, bool(w & 0x400000))
            elif w & 0xffe0ffe0 == 0xaa0003e0:
                s.write(d, b)
            elif w & 0xff800000 in (0xd2800000, 0xf2800000):
                shift = 16 * ((w >> 21) & 3)
                old = s.read(d) & bv(MASK ^ (65535 << shift)) if w & 0x20000000 else bv(0)
                s.write(d, old | bv(((w >> 5) & 65535) << shift))
            elif w & 0xffe0fc00 in (0xab000000, 0xeb000000, 0xea000000):
                if w >> 24 == 0xab:
                    value, s.carry = a + b, z.ULT(a+b, a)
                elif w >> 24 == 0xeb:
                    value, s.carry = a - b, z.UGE(a, b)
                else:
                    value, s.carry = a & b, z.BoolVal(False)
                s.zero = value == 0
                s.write(d, value)
            elif w & 0xffffffe0 == 0x9a9f17e0:  # CSET EQ
                s.write(d, z.If(s.condition(0), bv(1), bv(0)))
            elif w & 0xfffffc00 == 0xdac00c00:
                s.write(d, z.Concat(*(z.Extract(i+7, i, a) for i in range(0, 64, 8))))
            elif w & 0xfffffc00 in (0xd3607c00, 0xd360fc00):
                s.write(d, a << 32 if not (w & 0x8000) else z.LShR(a, 32))
            else:
                raise ValueError("unmodeled instruction %08x at %x" % (w, pc))
            require(STACK - 4096 <= s.sp <= STACK and s.sp % 16 == 0, "stack geometry")
        leaves.append(s)
    return leaves, reached

def specification(row):
    """Independent interface equations, with sums widened before comparisons."""
    pointer, length, offset, first, other, target = INITIAL[:6]
    store, load = row["write"], row["read"]
    reader = other if row["kind"] == "overlap" else offset
    compare = first if row["kind"] == "load" else target
    too_long = z.UGT(length, 64)
    null = z.And(length != 0, pointer == 0)
    wraps = z.UGT(widen(pointer) + widen(length), MASK)
    accepted = z.Not(z.Or(too_long, null, wraps))
    valid = z.ULE(widen(offset) + 8, widen(length))
    read_valid = z.ULE(widen(reader) + 8, widen(length))
    data, events = MEM, []
    if store:
        # The spec defines the byte at each increasing position, independently
        # of the CPU's native word representation and REV instruction.
        octets = [z.Extract(8*i+7, 8*i, first) for i in range(8)]
        if store == "be":
            octets.reverse()
        for i, byte in enumerate(octets):
            data = z.Store(data, pointer + offset + i, byte)
        events.append((z.And(accepted, valid), "write", pointer + offset, z.Concat(*reversed(octets))))
    result = bv(0)
    if load:
        octets = [z.Select(data, pointer + reader + i) for i in range(8)]
        events.append((z.And(accepted, valid, read_valid), "read", pointer + reader,
                       z.Concat(*reversed(octets))))
        value = z.Concat(*(octets if load == "be" else reversed(octets)))
        result = z.If(value == compare, bv(1), bv(0))
    trap = z.And(accepted, z.Not(z.And(valid, read_valid)))
    returned = z.If(too_long, bv(1 << 32), z.If(null, bv(2 << 32), z.If(wraps, bv(3 << 32), result)))
    return trap, returned, events


def obligations(leaves, row):
    trap, result, expected = specification(row)
    errors = {"termination_and_result": [], "ordered_byte_effects": [], "callee_state": []}
    for state in leaves:
        fail = [trap != (state.pc == ABORT)]
        if state.pc == RETURN:
            fail.append(state.read(0) != result)
            bad = [state.sp != STACK] + [state.read(i) != INITIAL[i] for i in range(18, 30)]
            errors["callee_state"].append(z.And(state.path, z.Or(*bad)))
        errors["termination_and_result"].append(z.And(state.path, z.Or(*fail)))
        mismatch = [len(state.events) > len(expected)]
        for i, (happens, op, address, data) in enumerate(expected):
            mismatch.append(happens != (i < len(state.events)))
            if i < len(state.events):
                kind, found, value = state.events[i]
                mismatch.extend([kind != op, found != address, value != data])
        errors["ordered_byte_effects"].append(z.And(state.path, z.Or(*mismatch)))
    return {**{k: z.Or(*v) for k, v in errors.items()},
            "coverage": z.Not(z.Or(*(state.path for state in leaves)))}


def check(source, linker):
    require(subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"], text=True).strip()
            == "cb9167f7ccb31016b0b93e3b73fe09821dc56a27", "Hepta revision")
    require(not subprocess.check_output(["git", "-C", source, "status", "--porcelain"]), "source drift")
    sys.path.insert(0, str(source))
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tests.test_hia_safe_core_word_memory import word_document
    baseline = json.loads((source / "benchmarks/hia_aarch64_word/observations.json").read_bytes())
    require(sha256(linker.read_bytes()).hexdigest() == baseline["linker"], "linker changed")
    records = []
    for row in baseline["observations"]:
        kind = row["kind"]
        core = verify_program(word_document(kind, row["write"] or row["read"], row["read"] or "le"))
        image = emit_program_aarch64_direct(core, foreign_buffer_exports=(("word_access", 64),))
        require(core.sha256 == row["core"] and image.sha256 == row["object"], "input changed")
        with tempfile.TemporaryDirectory() as work:
            (Path(work) / "case.o").write_bytes(image.object_bytes)
            subprocess.run([linker, "-flavor", "gnu", "-m", "aarch64elf", "--entry=word_access",
                            "-Ttext=" + hex(CODE), "--defsym=abort=" + hex(ABORT), "-o", "case", "case.o"],
                           cwd=work, timeout=10, check=True)
            elf = ELFFile(BytesIO((Path(work) / "case").read_bytes()))
            section = elf.get_section_by_name(".text")
            text = section.data()
            require(elf["e_machine"] == "EM_AARCH64" and elf.little_endian and section["sh_addr"] == CODE
                    and sha256(text).hexdigest() == row["linked_text"], "linked text changed")
            leaves, reached = paths(text, elf["e_entry"])
        results = {k: solve(expr) for k, expr in obligations(leaves, row).items()}
        require(set(results.values()) == {"unsat"}, "unproved property: " + str(results))
        wrong = row.copy()
        field = "write" if row["write"] else "read"
        wrong[field] = "be" if row[field] == "le" else "le"
        control = solve(z.Or(*obligations(leaves, wrong).values()))
        require(control == "sat", "different endian contract should be distinguishable")
        records.append({"kind": kind, "write": row["write"], "read": row["read"],
                        "core": core.sha256, "object": image.sha256, "linked_text": row["linked_text"],
                        "entry": elf["e_entry"], "decoded_offsets": len(reached),
                        "syntactic_paths": len(leaves), "longest_path_steps": max(s.steps for s in leaves),
                        "counterexample_queries": results, "opposite_endian_control": control})
    require(len(records) == 8, "incomplete suite")
    return {"z3": z.get_version_string(), "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "linker": baseline["linker"], "records": records,
            "scope": "eight linked fixed word_access programs, 64-byte extent, entry to RET or abort",
            "assumptions": ["A64 subset as modeled, private aligned stack, fixed return sentinel",
                            "disjoint valid ordinary caller storage if accepted, no concurrent changes",
                            "little-endian unaligned scalar memory, no platform or hardware faults"],
            "full_translation_proved": False, "physical_execution_observed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("rust_lld", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.source.resolve(), args.rust_lld.resolve()), sort_keys=True, indent=2))
