"""Closed decoder for G3's portable x86-64 scalar bodies and SysV wrappers.

This module consumes linked .text bytes. It imports no HIA assembler, lowerer,
emitter or instruction decoder. The instruction semantics here are trusted.
"""
import z3


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def low32(x):
    return z3.ZeroExt(32, z3.Extract(31, 0, x))


class Region:
    def __init__(self, text, start, end):
        self.code = text[start:end]
        self.start = start
        self.pc = 0
        self.expect("55 48 89 e5 48 81 ec")   # push rbp; mov rbp,rsp; sub rsp,imm32
        self.frame = self.disp()
        require(0 < self.frame <= 4096 and self.frame % 16 == 0, "stack frame")

    def take(self, n):
        data = self.code[self.pc:self.pc + n]
        require(len(data) == n, "short instruction")
        self.pc += n
        return data

    def accept(self, hexcode):
        data = bytes.fromhex(hexcode)
        if self.code.startswith(data, self.pc):
            self.pc += len(data)
            return True
        return False

    def expect(self, hexcode):
        require(self.accept(hexcode), f"expected {hexcode} at .text+{self.start + self.pc}")

    def disp(self):
        return int.from_bytes(self.take(4), "little", signed=True)

    def slot(self):
        loc = self.disp()
        require(-self.frame <= loc <= -8 and loc % 8 == 0, "stack slot")
        return loc

    def normalize(self, value):
        if self.accept("48 25"):  # AND rax, sign-extended imm32
            return value & self.disp()
        if self.accept("89 c0"):  # MOV eax,eax
            return low32(value)
        return value

    def finish(self):
        self.expect("c9 c3")  # leave; ret
        require(self.pc == len(self.code), "trailing bytes")


def body(region, inputs):
    # The first read is a stack probe. Its previous contents are unconstrained.
    region.expect("48 8b 04 24")
    rax = z3.BitVec("probe", 64)
    rcx = None
    region.expect("48 89 b5")  # save RSI, the sole result pointer
    saved = region.slot()
    slots = {}
    while not region.accept("48 8b 95"):  # restore saved RSI into RDX
        if region.accept("48 8b 87"):      # mov rax,[rdi+disp32]
            off = region.disp()
            require(off in inputs, "input offset")
            rax = inputs[off]
        elif region.accept("48 89 85"):    # mov [rbp+disp32],rax
            off = region.slot()
            require(off != saved, "result pointer overwrite")
            slots[off] = rax
        elif region.accept("48 8b 85"):
            off = region.slot()
            require(off in slots, "uninitialized rax source")
            rax = slots[off]
        elif region.accept("48 8b 8d"):
            off = region.slot()
            require(off in slots, "uninitialized rcx source")
            rcx = slots[off]
        elif region.accept("48 b8"):
            rax = z3.BitVecVal(int.from_bytes(region.take(8), "little"), 64)
        elif region.accept("48 b9"):
            rcx = z3.BitVecVal(int.from_bytes(region.take(8), "little"), 64)
        elif region.accept("48 25"):
            rax = rax & region.disp()
        else:
            require(rcx is not None, "uninitialized rcx")
            wide = region.accept("48")
            if region.accept("01 c8"):
                rax = rax + rcx
            elif region.accept("29 c8"):
                rax = rax - rcx
            elif region.accept("0f af c1"):
                rax = rax * rcx  # low product is the same for signed IMUL
            else:
                raise Rejected("unsupported arithmetic")
            if not wide:
                rax = low32(rax)
    require(region.slot() == saved, "result pointer restore")
    region.expect("48 89 82 00 00 00 00")  # exactly one mov [rdx+0],rax
    region.finish()
    return rax


# MOV rax,<source> encodings, in SysV argument order.
MOVES = ("48 89 f8", "48 89 f0", "48 89 d0", "48 89 c8", "4c 89 c0", "4c 89 c8")
REGS = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")


def interpret(text, entry, count):
    require(0 < entry < len(text) <= 1024 and count in (0, 1, 6), "extent or arity")
    wrapper = Region(text, entry, len(text))
    inner = Region(text, 0, entry)
    registers = [z3.BitVec(reg, 64) for reg in REGS]
    cells = {}
    for _ in range(count):
        reg = next((i for i, opcode in enumerate(MOVES) if wrapper.accept(opcode)), None)
        require(reg is not None, "wrapper argument register")
        value = wrapper.normalize(registers[reg])
        wrapper.expect("48 89 85")
        loc = wrapper.slot()
        require(loc not in cells, "duplicate argument slot")
        cells[loc] = value
    wrapper.expect("48 8d bd")  # lea rdi,[rbp+disp32]
    base = wrapper.slot()
    wrapper.expect("48 8d b5")  # lea rsi,[rbp+disp32]
    result = wrapper.slot()
    require(result not in cells, "result aliases input")
    inputs = {loc - base: value for loc, value in cells.items()}
    require(set(inputs) == {16 * i for i in range(count)}, "argument layout")
    wrapper.expect("e8")
    offset = wrapper.disp()
    require(entry + wrapper.pc + offset == 0, "call target")
    output = body(inner, inputs)
    wrapper.expect("48 8b 85")
    require(wrapper.slot() == result, "result reload")
    rax = wrapper.normalize(output)
    wrapper.finish()
    # In addition to the two allocations, push rbp twice and one call PC.
    return registers[:count], rax, wrapper.frame + inner.frame + 24
