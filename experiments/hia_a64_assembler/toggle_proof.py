"""Independent, restricted A64 small-step checks for the device-generated toggle ELF."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys
import z3 as z

IMAGE = "36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb"
MUTANT = "4556d43dd286c46f158f06d23ac4e1a4333c3ae8e20a822be4a36bc06a372c7e"
SOURCE = "a66f142b730da5782579d886aa26b3fdce46d5c77beff4bf18c0b117fd080198"
USB = "e54e3362a2fef868ed3be4bb074cba4caed25e419fb2dea40b47d26cdbfdb655"
BASE, BODY, LIMIT, LOOP = 0x400000, 0x2000, 0x2334, 0x20f8
SRC, DST, WORK, CAP = 0x500000, 0x710000, 0x820000, 1 << 20
FRAME, RET = 32784, BASE + 0x1bc
TRAPS = {0x21d8, 0x21dc, 0x21e0, 0x2238, 0x223c, 0x2240}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def pin(data):
    return sha256(data).hexdigest()


def header(data):
    need(len(data) == 65536, "ELF extent")
    values = unpack_from("<16sHHIQQQIHHHHHH", data)
    need(values == (b"\x7fELF\x02\x01\x01" + bytes(9), 2, 183, 1, BASE + 240, 64, 0, 0,
                    64, 56, 3, 0, 0, 0), "ELF header")
    rx, rw, stack = [unpack_from("<II6Q", data, 64 + 56*k) for k in range(3)]
    need(rx == (1, 5, 0, BASE, BASE, LIMIT, LIMIT, 65536), "RX segment")
    need(rw == (1, 6, 65536, SRC, SRC, 0, 0x540000, 65536), "RW segment")
    need(stack == (0x6474e551, 6, 0, 0, 0, 0, 0, 16), "non-executable stack")
    need(SRC + CAP + 1 <= DST and DST + CAP <= WORK and WORK + CAP <= rw[3] + rw[6], "region boundaries")
    need(not any(data[LIMIT:]), "tail")
    for site in (0x21d8, 0x2238):
        need(unpack_from("<3I", data, site) == (0xd2800ac0, 0xd2800bc8, 0xd4000001), "trap shape")


def bv(x, bits=64):
    return z.BitVecVal(x, bits)


def sext(x, bits):
    return x - (1 << bits) if x & (1 << (bits-1)) else x


def load64(w, old):
    # AArch64 move-wide immediate instructions, 64-bit form only.
    mask = 65535 << (16 * ((w >> 21) & 3))
    imm = ((w >> 5) & 65535) << (16 * ((w >> 21) & 3))
    if w & 0xff800000 == 0xd2800000:
        return bv(imm)
    need(w & 0xff800000 == 0xf2800000, "move wide")
    return (old & bv(~mask)) | bv(imm)


def caller(data, n):
    registers = [z.BitVec("caller_" + str(i), 64) for i in range(31)]
    registers[19] = n
    for pc in range(0x184, 0x1b8, 4):
        w = unpack_from("<I", data, pc)[0]
        rd = w & 31
        need(rd < 31, "invalid target")
        if w == 0x91000261:  # add x1,x19,#0
            registers[1] = registers[19]
        else:
            registers[rd] = load64(w, registers[rd])
    need(unpack_from("<I", data, 0x1b8)[0] == 0xd63f0120, "BLR X9")
    registers[30] = bv(RET)
    return registers


class State:
    def __init__(self, data, regs, stack_top, memory, *, loop=False):
        self.data = data
        self.r = list(regs)
        self.top = stack_top
        self.mem = memory
        self.pc = LOOP if loop else BODY
        self.sp = -FRAME if loop else 0
        self.stack = {}
        self.trace = []
        self.branches = []
        self.flags = None
        self.access = []
        self.extra = []

    def seed_loop(self, n, i):
        # Only the invariant's live slots may be read at the loop cut.
        self.stack = {-16: self.r[29], -8: self.r[30]}
        self.r[29] = self.top - 16
        for k, value in enumerate(self.live(n, i)):
            self.stack[-FRAME + 1136 + 8*k] = value
        for k in range(18):
            self.r[k] = z.BitVec("loop_scratch_" + str(k), 64)

    @staticmethod
    def live(n, i):
        return [bv(SRC), n, bv(DST), bv(CAP), i, bv(0), n, bv(0)]

    def invariant(self, regs, n, i):
        need(self.sp == -FRAME, "frame size")
        pairs = [self.stack[-FRAME + 1136 + 8*k] == value for k, value in enumerate(self.live(n, i))]
        return [self.r[29] == self.top - 16, self.stack[-16] == regs[29], self.stack[-8] == regs[30],
                *(self.r[k] == regs[k] for k in range(18, 29)), *pairs]

    def returned(self, regs, answer):
        need(self.sp == 0 and self.pc == RET - BASE, "restored SP and return")
        return [self.r[0] == answer, *(self.r[k] == regs[k] for k in range(18, 31))]

    def test(self, condition):
        need(self.flags is not None, "flags unavailable")
        a, b = self.flags
        if condition == 0:
            return a == b
        if condition == 3:
            return z.ULT(a, b)
        if condition == 9:
            return z.ULE(a, b)
        raise ValueError("unmodeled condition")

    def advance(self, decisions, stop):
        while True:
            need(len(self.trace) < 205 and BODY <= self.pc < LIMIT and self.pc % 4 == 0, "unexpected control flow")
            site = self.pc
            w = unpack_from("<I", self.data, site)[0]
            self.trace.append(site)
            self.pc += 4
            d, a = w & 31, (w >> 5) & 31
            if w == 0xa9bf7bfd:  # stp x29,x30,[sp,#-16]!
                need(self.sp == 0 and not self.stack, "paired push")
                self.sp = -16
                self.stack[-16], self.stack[-8] = self.r[29], self.r[30]
            elif w == 0x910003fd:
                self.r[29] = self.top + self.sp
            elif w == 0xd14023ff:
                need(self.sp == -16, "frame allocation")
                self.sp -= 8 << 12
            elif w == 0x910003bf:
                self.extra.append(self.r[29] == self.top - 16)
                self.sp = -16
            elif w == 0xa8c17bfd:
                need(self.sp == -16, "paired pop")
                self.r[29], self.r[30] = self.stack[-16], self.stack[-8]
                self.sp = 0
            elif w == 0xd65f03c0:
                self.extra.append(self.r[30] == RET)
                self.pc = RET - BASE
            elif w & 0xffc003e0 in (0xf94003e0, 0xf90003e0):
                # Only aligned private slots. The saved FP/LR are disjoint.
                at = self.sp + 8 * ((w >> 10) & 4095)
                need(self.sp == -FRAME and -FRAME <= at <= -24 and at % 8 == 0, "stack bounds")
                if w & (1 << 22):
                    need(d < 31 and at in self.stack, "uninitialized slot")
                    self.r[d] = self.stack[at]
                else:
                    self.stack[at] = bv(0) if d == 31 else self.r[d]
            elif w & 0xff800000 in (0xd2800000, 0xf2800000):
                need(d < 31, "move register")
                self.r[d] = load64(w, self.r[d])
            elif w & 0xffe0fc1f == 0xeb00001f:
                b = (w >> 16) & 31
                need(a < 31 and b < 31, "compare registers")
                self.flags = self.r[a], self.r[b]
            elif w & 0xffc0001f == 0xf100001f:
                need(a < 31, "compare immediate")
                self.flags = self.r[a], bv((w >> 10) & 4095)
            elif w in (0x9a9f87e9, 0x9a9f27e9):
                self.r[9] = z.If(self.test(9 if w == 0x9a9f87e9 else 3), bv(1), bv(0))
            elif w & 0xfc000000 == 0x14000000:
                self.pc = site + 4 * sext(w & 0x3ffffff, 26)
            elif w & 0xff000010 == 0x54000000:
                predicate = self.test(w & 15)
                taken = decisions[site]
                self.branches.append(predicate if taken else z.Not(predicate))
                if taken:
                    self.pc = site + 4 * sext((w >> 5) & 0x7ffff, 19)
            elif w == 0xab0a0129:
                self.r[9] = self.r[9] + self.r[10]
                self.flags = None
            elif w == 0x39400129:
                self.access.append(("read", self.r[9]))
                self.r[9] = z.ZeroExt(56, z.Select(self.mem, self.r[9]))
            elif w == 0x3900012b:
                self.access.append(("write", self.r[9]))
                self.mem = z.Store(self.mem, self.r[9], z.Extract(7, 0, self.r[11]))
            elif w == 0x53001d29:
                self.r[9] = z.ZeroExt(56, z.Extract(7, 0, self.r[9]))
            elif w == 0xca0a0129:
                self.r[9] = self.r[9] ^ self.r[10]
            elif w == 0x2a0903e9:
                self.r[9] = z.ZeroExt(32, z.Extract(31, 0, self.r[9]))
            else:
                raise ValueError("unmodeled A64 word at " + hex(site))
            if self.pc == stop:
                need(len(self.branches) == len(decisions), "branch count")
                return


def prove(data, *, control=False):
    header(data)
    need(pin(data) == (MUTANT if control else IMAGE), "ELF pin")
    n, i, p, top = z.BitVecs("length index address stack_top", 64)
    initial = z.Array("initial", z.BitVecSort(64), z.BitVecSort(8))
    mem = z.Array("current", z.BitVecSort(64), z.BitVecSort(8))
    regs = caller(data, n)
    context = [top & 15 == 0, z.UGE(top, SRC + 0x540000 + FRAME)]
    legal = [*context, z.ULE(n, CAP)]
    all_sites = set()
    checks = []

    def check(name, assumptions, conclusions, state=None):
        facts = list(conclusions)
        if state:
            all_sites.update(state.trace)
            facts += state.extra + state.branches
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(*assumptions)
        need(solver.check() == z.sat, "empty or unknown preconditions " + name)
        solver.add(z.Not(z.And(*facts)))
        query = pin(solver.sexpr().encode())
        result = solver.check()
        need(result == z.unsat, "failed or unknown proof " + name)
        checks.append(dict(name=name, assumptions="sat", violation="unsat", query_sha256=query,
                           words_visited=len(state.trace) if state else 0))

    def spec(addr, count):
        changed = z.And(z.UGE(addr, DST), z.ULT(addr, DST + count))
        return z.If(changed, z.Select(initial, addr - DST + SRC) ^ bv(32, 8), z.Select(initial, addr))

    check("call-site", legal, [regs[k] == v for k, v in enumerate([SRC, n, DST, CAP, WORK, CAP])]
          + [regs[9] == BASE + BODY, regs[30] == RET])
    entry = State(data, regs, top, initial)
    entry.advance({0x206c: False}, LOOP)
    need(not entry.access, "unexpected entry access")
    check("base", legal, entry.invariant(regs, n, bv(0)) + [z.Select(entry.mem, p) == spec(p, bv(0))], entry)
    # p is arbitrary. Instantiate the prefix invariant at p and the
    # current source address. Both are required for the inductive step.
    step = State(data, regs, top, mem, loop=True)
    step.seed_loop(n, i)
    step.advance({0x2118: False, 0x21d4: True, 0x2234: True}, LOOP)
    need([a for a, _ in step.access] == ["read", "write"], "loop memory footprint")
    domain = [*legal, z.ULT(i, n), z.Select(mem, p) == spec(p, i),
              z.Select(mem, SRC+i) == spec(SRC+i, i)]
    read, write = [addr for _, addr in step.access]
    step_facts = step.invariant(regs, n, i+1) + [
        read == SRC+i, write == DST+i, z.UGE(read, SRC), z.ULT(read, SRC+n),
        z.UGE(write, DST), z.ULT(write, DST+CAP), z.ULE(i+1, n), z.ULT(n-(i+1), n-i)]
    check("step-addresses-guards-rank", domain, step_facts, step)
    observed, expected = z.Select(step.mem, p), spec(p, i+1)
    if control:
        witness = z.Solver()
        witness.set(timeout=15000)
        witness.add(*domain, *step.branches, n == 1, i == 0, p == DST, z.Select(initial, bv(SRC)) == bv(0, 8),
                    observed != expected)
        need(witness.check() == z.sat, "missing semantic witness")
        model = witness.model()
        return dict(status="counterexample", image_sha256=pin(data), input_hex="00",
                    expected=model.eval(expected).as_long(), observed=model.eval(observed).as_long(),
                    changed_word_offset=0x21f8)
    check("prefix-and-unchanged-other-data", domain, [observed == expected])
    end = State(data, regs, top, mem, loop=True)
    end.seed_loop(n, n)
    end.advance({0x2118: True}, RET - BASE)
    need(not end.access, "unexpected exit access")
    check("exit", [*legal, z.Select(mem, p) == spec(p, n)],
          end.returned(regs, n) + [z.Select(end.mem, p) == spec(p, n)], end)
    overflow = State(data, regs, top, initial)
    overflow.advance({0x206c: True}, RET - BASE)
    need(not overflow.access, "unexpected oversize access")
    check("function-only-capacity-plus-one", [*context, n == CAP+1],
          overflow.returned(regs, 0xffffffff) + [overflow.mem == initial], overflow)
    need(set(range(BODY, LIMIT, 4)) - all_sites == TRAPS, "unexplored body words")
    return dict(image_sha256=pin(data), body_sha256=pin(data[BODY:LIMIT]), checks=checks,
                decoded_reachable_body_words=len(all_sites), unreachable_guard_words=len(TRAPS),
                length_interval=[0, CAP], arbitrary_8bit_input=True, stack_bytes=FRAME,
                status="restricted-toggle-function-verified", syscall_loop_proved=False,
                full_program_proved=False, arbitrary_source_proved=False)


def verify(image, source, usb):
    need(pin(source) == SOURCE and pin(usb) == USB, "pinned source and mobile observation required")
    receipt = json.loads(usb)
    rows = [r for r in receipt["calls"] if r["name"] == "build-toggle"]
    need(len(rows) == 1 and rows[0]["input_sha256"] == SOURCE and rows[0]["output_sha256"] == IMAGE,
         "source/device ELF binding")
    result = prove(image)
    changed = bytearray(image)
    need(unpack_from("<I", changed, 0x21f8)[0] == 0xd2800409, "exact XOR operand")
    changed[0x21f8:0x21fc] = (0xd2800429).to_bytes(4, "little")
    counterexample = prove(bytes(changed), control=True)
    need((counterexample["expected"], counterexample["observed"]) == (32, 33), "known negative result")
    result.update(schema="hia.experimental.a64-toggle-final-elf.v1", source_sha256=SOURCE,
                  device_receipt_sha256=USB, counterexample=counterexample,
                  z3=z.get_version_string(), verifier_sha256=pin(Path(__file__).read_bytes()))
    return result


if __name__ == "__main__":
    need(len(sys.argv) == 4, "supply ELF, toggle.hepta and usb.json")
    print(json.dumps(verify(*(Path(p).read_bytes() for p in sys.argv[1:])), sort_keys=True, indent=2))
