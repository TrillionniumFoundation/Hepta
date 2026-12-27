"""Closed-register QF_BV translation. No plan, annotation or recorded decoding is read."""
from dataclasses import dataclass

BV = "(_ BitVec 64)"
MASK = (1 << 64) - 1
X86 = ("rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi",
       "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15")
# Conservative intersection for arm64, including Apple and Windows reserved x18.
ABI = {
    "sysv": ((7,6,2), frozenset((0,1,2,6,7,8,9,10,11))),
    "win": ((1,2,8), frozenset((0,1,2,8,9,10,11))),
    "arm": ((0,1,2), frozenset(range(18))),
}


def need(valid, reason):
    if not valid:
        raise ValueError(reason)


def bv(number):
    return f"#x{number & MASK:016x}"


def app(op, *args):
    return "(" + " ".join((op, *args)) + ")"


class Circuit:
    def __init__(self, prefix):
        self.prefix = prefix
        self.rows = []

    def let(self, expression, kind=BV):
        name = f"{self.prefix}v{len(self.rows)}"
        self.rows.append(f"(define-fun {name} () {kind} {expression})")
        return name


def sign(word):
    return app("=", app("(_ extract 63 63)", word), "#b1")


@dataclass(frozen=True)
class Flags:
    n: str
    z: str
    c: str
    v: str

    def fields(self):
        return self.n, self.z, self.c, self.v

    def arm(self, condition):
        # Architectural C on subtraction means no borrow.
        table = {0:self.z, 3:app("not", self.c),
                 8:app("and", self.c, app("not", self.z)),
                 9:app("or", app("not", self.c), self.z),
                 11:app("distinct", self.n, self.v),
                 13:app("or", self.z, app("distinct", self.n, self.v))}
        need(condition in table, "unsupported ARM condition")
        return table[condition]

    def x64(self, condition):
        # Here c is x86 CF, true on borrow.
        table = {0:self.v, 2:self.c, 4:self.z,
                 7:app("and", app("not", self.c), app("not", self.z)),
                 12:app("distinct", self.n, self.v), 13:app("=", self.n, self.v),
                 15:app("and", app("not", self.z), app("=", self.n, self.v))}
        need(condition in table, "unsupported x64 condition")
        return table[condition]


class Leaf:
    def __init__(self, asm, abi):
        self.asm = asm
        self.abi = abi
        args, self.permitted = ABI[abi]
        self.reg = dict(zip(args, ("p","l","u"), strict=True))
        if abi == "arm":
            self.reg[31] = bv(0)  # XZR only. SP addressing forms never admitted.
        self.flags = None
        self.written = set()
        self.trace = []

    def name(self, i):
        return f"x{i}" if self.abi == "arm" else X86[i]

    def read(self, i):
        need(i in self.reg, "uninitialized GPR")
        return self.reg[i]

    def write(self, i, expression):
        need(i in self.permitted, "ABI write")
        self.reg[i] = self.asm.let(expression)
        self.written.add(i)

    def compare(self, a, b):
        result = self.asm.let(app("bvsub", a, b))
        overflow = app("and", app("distinct", sign(a), sign(b)),
                       app("distinct", sign(a), sign(result)))
        carry = app("bvuge" if self.abi == "arm" else "bvult", a, b)
        return Flags(sign(result), app("=", result, bv(0)), carry, overflow)

    def logic(self, word):
        self.flags = Flags(sign(word), app("=", word, bv(0)), "false", "false")

    def condition(self, k):
        need(self.flags is not None, "undefined flags")
        return self.flags.arm(k) if self.abi == "arm" else self.flags.x64(k)

    def x86(self, raw):
        # Only MOV imm32/64, CMP, XOR, CMOVcc and a single near RET.
        pc = 0
        while pc < len(raw):
            start = pc

            def get(width=1, signed=False):
                nonlocal pc
                need(pc + width <= len(raw), "truncated x64 instruction")
                pc += width
                return int.from_bytes(raw[pc-width:pc], "little", signed=signed)

            op = get()
            if op == 0xc3:
                need(pc == len(raw), "early RET")
                self.trace.append((start,pc,"ret"))
                return
            rex = 0
            if 0x40 <= op <= 0x4f:
                rex, op = op, get()
            need(not (rex & 2), "unused REX.X")
            if 0xb8 <= op <= 0xbf:
                need(not (rex & 4), "unused REX.R")
                width = 8 if rex & 8 else 4
                # A 32-bit write zero-extends the full architectural register.
                self.write((op & 7) | ((rex & 1)<<3), bv(get(width)))
                label = "mov"
            else:
                need(rex & 8 and op in (0x39,0x83,0x31,0x0f), "x64 opcode or width")
                second = get() if op == 0x0f else None
                modrm = get()
                need(modrm >> 6 == 3, "x64 memory operand")
                r = ((modrm >> 3) & 7) | ((rex & 4)<<1)
                m = (modrm & 7) | ((rex & 1)<<3)
                if op == 0x39:
                    self.flags = self.compare(self.read(m), self.read(r))
                    label = "cmp"
                elif op == 0x83:
                    need(r == 7, "expected CMP /7")
                    self.flags = self.compare(self.read(m), bv(get(signed=True)))
                    label = "cmp.i8"
                elif op == 0x31:
                    self.write(m, app("bvxor", self.read(m), self.read(r)))
                    self.logic(self.read(m))
                    label = "xor"
                else:
                    need(0x40 <= second <= 0x4f, "CMOVcc")
                    cc = second & 15
                    self.write(r, app("ite", self.condition(cc), self.read(m), self.read(r)))
                    label = f"cmov.{cc}"
            self.trace.append((start, pc, label))
        raise ValueError("missing x64 RET")

    def arm(self, raw):
        need(len(raw) % 4 == 0, "ARM instruction extent")
        for pc in range(0, len(raw), 4):
            w = int.from_bytes(raw[pc:pc+4], "little")
            d, n, m = w & 31, (w >> 5) & 31, (w >> 16) & 31
            cc = (w >> 12) & 15
            if w == 0xd65f03c0:
                need(pc + 4 == len(raw), "early RET")
                self.trace.append((pc,pc+4,"ret"))
                return
            if w & 0xff800000 == 0xd2800000:
                self.write(d, bv(((w >> 5) & 65535) << (16*((w >> 21) & 3))))
                label = "movz"
            elif w & 0xffe0fc1f == 0xeb00001f:
                self.flags = self.compare(self.read(n), self.read(m))
                label = "cmp"
            elif w & 0xffc0001f == 0xf100001f:
                need(n != 31, "SP operand")
                self.flags = self.compare(self.read(n), bv((w >> 10) & 4095))
                label = "cmp.i"
            elif w & 0xfffffc1f == 0xf240f81f:
                # ANDS XZR,Xn,#0x7fffffffffffffff (N=1, immr=0, imms=62).
                self.logic(self.asm.let(app("bvand", self.read(n), bv(MASK >> 1))))
                label = "tst.mag"
            elif w & 0xffe00800 == 0x9a800000:
                alt = self.read(m)
                inc = bool(w & (1 << 10))
                if inc:
                    alt = app("bvadd", alt, bv(1))
                self.write(d, app("ite", self.condition(cc), self.read(n), alt))
                label = ("csinc." if inc else "csel.") + str(cc)
            elif w & 0xffe00c10 == 0xfa400000:
                take = self.asm.let(self.condition(cc), "Bool")
                new = self.compare(self.read(n), self.read(m))
                self.flags = Flags(*(self.asm.let(app("ite", take, flag,
                    "true" if w & bit else "false"), "Bool")
                    for bit,flag in zip((8,4,2,1),new.fields(),strict=True)))
                label = f"ccmp.{cc}"
            else:
                raise ValueError(f"unsupported ARM word at {pc}")
            self.trace.append((pc,pc+4,label))
        raise ValueError("missing ARM RET")

    def translate(self, raw):
        need(type(raw) is bytes and 1 <= len(raw) <= 128, "finite leaf only")
        if self.abi == "arm":
            self.arm(raw)
        else:
            self.x86(raw)
        need(0 in self.written, "no explicit return register write")
        return self.read(0)
