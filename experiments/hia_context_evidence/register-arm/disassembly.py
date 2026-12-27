"""LLVM 19 disassembly and an unsigned comparison semantics for its printed A64."""
import ctypes as c
from hashlib import sha256
import re

TEXT_SHA256 = "188e46df8be6f8df81d3c6a526d4e40713928f27ce481b65a00d7c38540d8934"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def decode(text):
    require(type(text) is bytes and len(text) == 76 and sha256(text).hexdigest() == TEXT_SHA256,
            "refuse unreviewed disassembly subject")
    llvm = c.CDLL("libLLVM.so.19.1")
    version = [c.c_uint() for _ in range(3)]
    llvm.LLVMGetVersion(*(c.byref(x) for x in version))
    for name in ("TargetInfo", "TargetMC", "Disassembler"):
        init = getattr(llvm, "LLVMInitializeAArch64" + name)
        init.restype = None
        init()
    create = llvm.LLVMCreateDisasm
    create.argtypes = [c.c_char_p, c.c_void_p, c.c_int, c.c_void_p, c.c_void_p]
    create.restype = c.c_void_p
    step = llvm.LLVMDisasmInstruction
    step.argtypes = [c.c_void_p, c.c_char_p, c.c_uint64, c.c_uint64, c.c_char_p, c.c_size_t]
    step.restype = c.c_size_t
    llvm.LLVMDisasmDispose.argtypes = [c.c_void_p]
    llvm.LLVMDisasmDispose.restype = None
    engine = create(b"aarch64-linux-gnu", None, 0, None, None)
    require(engine, "AArch64 disassembler unavailable")
    lines = []
    try:
        for offset in range(0, len(text), 4):
            data = text[offset:offset+4]
            out = c.create_string_buffer(128)
            require(len(data) == 4 and step(engine, data, 4, offset, out, 128) == 4,
                    "incomplete instruction")
            lines.append(" ".join(out.value.decode("ascii").split()))
    finally:
        llvm.LLVMDisasmDispose(engine)
    return ".".join(str(x.value) for x in version), lines


def parse(lines):
    """Read the independent listing, accepting only the fixed leaf subset."""
    require(len(lines) == 19 and lines[-1] == "ret", "one final RET through LR required")

    def register(token):
        if token == "xzr":
            return 31
        require(re.fullmatch("x[0-7]", token), "unreviewed register")
        return int(token[1])

    def cc(token):
        require(token in ("hi", "lo", "ls"), "unreviewed condition")
        return token

    decoded = []
    for line in lines[:-1]:
        op, operands = line.split(" ", 1)
        args = operands.split(", ")
        if op == "cmp":
            a, b = args
            row = op, register(a), register(b)
        elif op == "ccmp":
            a, b, nzcv, condition = args
            require(re.fullmatch("#([0-9]|1[0-5])", nzcv), "invalid fallback flags")
            row = op, register(a), register(b), int(nzcv[1:]), cc(condition)
        else:
            d = register(args[0])
            require(d != 31, "write to XZR")
            if op == "mov":
                _, literal = args
                require(literal in ("#-1", "#2"), "unreviewed immediate")
                row = op, d, int(literal[1:]) % (1 << 64)
            elif op in ("add", "sub"):
                _, a, b = args
                row = op, d, register(a), register(b)
            elif op == "cset":
                _, condition = args
                row = op, d, cc(condition)
            else:
                require(op == "csel", "unreviewed opcode")
                _, a, b, condition = args
                row = op, d, register(a), register(b), cc(condition)
        decoded.append(row)
    return tuple(decoded + [("ret",)])


def evaluate(decoded, words, z):
    """Unsigned conditions inspect C and Z. N and V are never read."""
    ctx = words[0].ctx
    bv = lambda value: z.BitVecVal(value, 64, ctx=ctx)
    regs = dict(enumerate(words))
    regs[31] = bv(0)
    carry = zero = None

    def read(index):
        require(index in regs, "read before definition")
        return regs[index]

    def condition(code):
        require(carry is not None and zero is not None, "read undefined NZCV")
        return {"lo": z.Not(carry), "hi": z.And(carry, z.Not(zero)),
                "ls": z.Or(z.Not(carry), zero)}[code]

    for op, *args in decoded[:-1]:
        if op in ("cmp", "ccmp"):
            a, b = read(args[0]), read(args[1])
            c, eq = z.UGE(a, b), a == b
            if op == "ccmp":
                fallback, pred = args[2], condition(args[3])
                c = z.If(pred, c, bool(fallback & 2))
                eq = z.If(pred, eq, bool(fallback & 4))
            carry, zero = c, eq
        elif op == "mov":
            regs[args[0]] = bv(args[1])
        elif op in ("add", "sub"):
            a, b = read(args[1]), read(args[2])
            regs[args[0]] = a + b if op == "add" else a - b
        elif op == "cset":
            regs[args[0]] = z.If(condition(args[1]), bv(1), bv(0))
        else:
            require(op == "csel", "unmodeled instruction")
            regs[args[0]] = z.If(condition(args[3]), read(args[1]), read(args[2]))
    return read(0)
