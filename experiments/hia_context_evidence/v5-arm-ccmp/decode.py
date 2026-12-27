"""LLVM 19 listing plus a separate closed A64 decoder. No target loading."""

import ctypes as c


from core import need as require


def decode(text):
    require(
        type(text) is bytes and 0 < len(text) <= 512 and len(text) % 4 == 0, "text_size"
    )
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
    step.argtypes = [
        c.c_void_p,
        c.c_char_p,
        c.c_uint64,
        c.c_uint64,
        c.c_char_p,
        c.c_size_t,
    ]
    step.restype = c.c_size_t
    llvm.LLVMDisasmDispose.argtypes = [c.c_void_p]
    llvm.LLVMDisasmDispose.restype = None
    engine = create(b"aarch64-linux-gnu", None, 0, None, None)
    require(engine, "AArch64 disassembler unavailable")
    lines = []
    try:
        for offset in range(0, len(text), 4):
            data = text[offset : offset + 4]
            out = c.create_string_buffer(128)
            require(
                len(data) == 4 and step(engine, data, 4, offset, out, 128) == 4,
                "incomplete instruction",
            )
            lines.append(" ".join(out.value.decode("ascii").split()))
    finally:
        llvm.LLVMDisasmDispose(engine)
    return ".".join(str(x.value) for x in version), lines


def word(raw):
    """Decode exact bit fields independently of the encoder and return a plan-shaped tuple."""
    require(len(raw) == 4, "word_size")
    u = int.from_bytes(raw, "little")
    rd, rn, ra, rm = (u >> shift & 31 for shift in (0, 5, 10, 16))

    def reg(n, zero=False):
        if n == 31 and zero:
            return "xzr"
        require(n < 8 or 9 <= n <= 13, "unavailable_register")
        return "x" + str(n)

    def cc(index):
        codes = {0: "eq", 1: "ne", 2: "hs", 3: "lo", 8: "hi", 9: "ls"}
        require(index in codes, "condition")
        return codes[index]

    if u == 0xD65F03C0:
        return ["ret"]
    if u & 0xFF800000 == 0xD2800000:
        shift = ((u >> 21) & 3) * 16
        return ["movz", reg(rd), str(((u >> 5) & 65535) << shift), str(shift)]
    if u & 0xFFFF0FE0 == 0x9A9F07E0:
        return ["cset." + cc(((u >> 12) & 15) ^ 1), reg(rd)]
    if u & 0xFFE00C00 == 0x9A800000:
        return ["csel." + cc((u >> 12) & 15), reg(rd), reg(rn, True), reg(rm, True)]
    if u & 0xFFE00C10 == 0xFA400000:
        return ["ccmp." + cc((u >> 12) & 15), reg(rn), reg(rm), str(u & 15)]
    if u & 0xFFE00C10 == 0xFA400800:
        return ["ccmp." + cc((u >> 12) & 15), reg(rn), str(rm), str(u & 15)]
    if u & 0xFFC0001F == 0xF100001F:
        return ["cmp.i", reg(rn), str((u >> 10) & 4095)]
    if u & 0xFFC00000 == 0xD1000000:
        return ["sub.i", reg(rd), reg(rn), str((u >> 10) & 4095)]
    if u & 0xFFE0FC00 == 0xEB000000:
        if rd == 31:
            return ["cmp", reg(rn), reg(rm)]
        require(rd == rn, "tied_subs")
        return ["subs", reg(rd), reg(rm)]
    if u & 0xFFE0FC00 == 0xEA000000:
        require(rd == rn, "tied_ands")
        return ["ands", reg(rd), reg(rm)]
    if u & 0xFFE0FC00 == 0x8A200000:
        return ["bic", reg(rd), reg(rn), reg(rm)]
    if u & 0xFFE00000 == 0xAA000000:
        return ["orr", reg(rd), reg(rn), reg(rm), str((u >> 10) & 63)]
    if u & 0xFFE08000 == 0x9B000000:
        return ["madd", reg(rd), reg(rn), reg(rm), reg(ra)]
    require(False, "unsupported_word")


def assembly(form):
    op, *a = form
    if op == "ret":
        return "ret"
    if op == "movz":
        value = int(a[1])
        return f"mov {a[0]}, #{value - 2**64 if value >= 2**63 else value}"
    if op in ("subs", "ands"):
        return f"{op} {a[0]}, {a[0]}, {a[1]}"
    if op.startswith("ccmp."):
        second = a[1] if a[1].startswith("x") else "#"+a[1]
        return f"ccmp {a[0]}, {second}, #{a[2]}, {op[5:]}"
    if op in ("cmp.i", "sub.i"):
        a[-1] = "#" + a[-1]
        op = op.split(".")[0]
    elif op.startswith(("cset.", "csel.")):
        op, cc = op.split(".")
        a.append(cc)
    elif op == "orr":
        shift = a.pop()
        if shift != "0":
            a.append("lsl #" + shift)
    return op + " " + ", ".join(a)


def inspect(text, steps):
    require(len(text) == len(steps) * 4 and 0 < len(steps) <= 128, "steps")
    forms = []
    for i, step in enumerate(steps):
        form = word(text[4 * i : 4 * i + 4])
        require((form == ["ret"]) == (i == len(steps) - 1), "single_return")
        require(form == step["form"], "wrong_form", plan_line=step["line"])
        forms.append(form)
    version, listing = decode(text)
    require(
        version == "19.1.7" and [assembly(f) for f in forms] == listing,
        "llvm_disagreement",
    )
    return forms, listing
