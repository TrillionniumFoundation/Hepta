"""Direct verified Core scalar/control-flow -> A64 -> Linux ELF executable.

This development profile owns instruction selection, parallel block transfers,
internal calls, Linux AAPCS64 scalar wrappers, and the complete static ELF. It
does not invoke LLVM, an assembler, a linker, libc, or a hosted evaluator.

Admission is deliberately closed: primitive Core v1--v9, scalar/unit values,
all scalar opcodes, and at most 16 scalar public parameters/one scalar result.
Owned memory, composite values, machine plans and mobile containers require
separate implementations. This backend is hosted, not yet a self-hosted ARM
compiler. Execution receipts must distinguish Linux hardware, QEMU and Darwin
instruction diagnostics.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from .hia_machine_aarch64 import Code
from .hia_machine_aarch64_elf import TEXT_OFFSET, write_executable

TARGET = "aarch64-unknown-linux-gnu"
PROFILE = "hepta.hia.program.direct-aarch64-linux-scalar.v1"
WIDTHS = {**{f"{s}{n}": n for s in ("i", "u") for n in (8, 16, 32, 64)},
          "isize": 64, "usize": 64}
SCALARS = frozenset(WIDTHS) | {"bool", "unit"}
SCHEMAS = frozenset(f"hepta.hia.program.v{v}" for v in range(1, 10))
OPCODES = frozenset({
    "const", "int.cast", "int.neg.checked", "select", "bool.not", "bool.and", "bool.or",
    "bit.and", "bit.or", "bit.xor", "bit.not", "call",
    "compare.eq", "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge",
    "int.add.checked", "int.sub.checked", "int.mul.checked",
    "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
    "int.div.checked", "int.rem.checked", "int.shl.checked", "int.shr.checked",
})
MAX_FRAME_BYTES = 32752
MAX_CALL_DEPTH = 256
_MASK = (1 << 64) - 1


class DirectAArch64Rejected(ValueError):
    pass


def _reject(message):
    raise DirectAArch64Rejected("E_HIA_DIRECT_AARCH64: " + message)


def _implementation_hash():
    root = Path(__file__).parent
    digest = sha256()
    for name in ("hia_machine_aarch64.py", "hia_machine_aarch64_elf.py",
                 "hia_program_aarch64_native.py", "hia_aarch64_elf.py",
                 "hia_schema.py", "hia_program.py", "hia_capability_flow.py",
                 "hia_opcodes.py", "hia_json_preflight.py", "hia_json_decode.py"):
        digest.update(name.encode("ascii") + b"\0" + (root / name).read_bytes() + b"\0")
    return digest.hexdigest()


def _bounds(typ):
    bits = WIDTHS[typ]
    return (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if typ.startswith("i") else (0, (1 << bits) - 1)


def _normalize(c, register, typ):
    if typ == "unit":
        c.mov_imm(register, 0)
    elif typ == "bool":
        c.bitfield(False, register, register, 0, 0)
    elif WIDTHS[typ] < 64:
        c.bitfield(typ.startswith("i"), register, register, 0, WIDTHS[typ] - 1)


def _prologue(c, frame):
    if frame % 16 or not 32 <= frame <= MAX_FRAME_BYTES:
        _reject("invalid or oversized stack frame")
    # Probe every 4 KiB interval before any subsequent frame allocation.
    remaining = frame
    while remaining:
        amount = min(4096, remaining)
        c.immediate("sub", 31, 31, amount)
        c.memory(True, 9, 31, 0)
        remaining -= amount
    c.memory(False, 29, 31, 0)
    c.memory(False, 30, 31, 8)
    c.immediate("add", 29, 31, 0)


def _epilogue(c, frame):
    c.memory(True, 30, 29, 8)
    c.memory(True, 29, 29, 0)
    remaining = frame
    while remaining:
        amount = min(4096, remaining)
        c.immediate("add", 31, 31, amount)
        remaining -= amount
    c.ret()


class _Function:
    def __init__(self, emitter, fn, index):
        self.e, self.c, self.fn, self.index = emitter, emitter.c, fn, index
        self.blocks = {b["id"]: b for b in fn["blocks"]}
        self.slots, self.types = {}, {}
        self.cursor = 32  # saved fp/lr, output-array pointer, remaining call depth
        for b in fn["blocks"]:
            for value in b["params"] + [v for op in b["ops"] for v in op["out"]]:
                self.slots[value["name"]] = self.allocate(1)
                self.types[value["name"]] = value["type"]
        calls = [op for b in fn["blocks"] for op in b["ops"] if op["op"] == "call"]
        self.edge_slot = self.allocate(max((len(b["params"]) for b in fn["blocks"]), default=0))
        self.call_slot = self.allocate(max((len(op["args"]) for op in calls), default=0))
        self.result_slot = self.allocate(max((len(op["out"]) for op in calls), default=0))
        self.frame = (self.cursor + 15) & -16
        if self.frame > MAX_FRAME_BYTES:
            _reject("function exceeds the 32752-byte stack-frame bound: " + fn["name"])
        self.trap = "__hia_arm_abort"

    def allocate(self, words):
        start = self.cursor
        self.cursor += 8 * max(1, words)
        return start

    def label(self, name):
        return self.e.label("fn" + str(self.index) + "_" + name)

    def block(self, name):
        return "__hia_arm_fn" + str(self.index) + "_block_" + name

    def load(self, name, register=9):
        self.c.memory(True, register, 29, self.slots[name])

    def store(self, name, register=9):
        self.c.memory(False, register, 29, self.slots[name])

    def compare_imm(self, register, value):
        self.c.mov_imm(12, value & _MASK)
        self.c.compare(register, 12)

    def fail_if(self, condition):
        self.c.conditional(condition, self.trap)

    def range_check(self, register, typ, source):
        lo, hi = _bounds(typ)
        before_lo, before_hi = _bounds(source)
        signed = source.startswith("i")
        if lo > before_lo:
            self.compare_imm(register, lo)
            self.fail_if("lt" if signed else "cc")
        if hi < before_hi:
            self.compare_imm(register, hi)
            self.fail_if("gt" if signed else "hi")

    def narrow(self, typ, checked=False):
        if checked and WIDTHS[typ] < 64:
            self.range_check(9, typ, "i64" if typ.startswith("i") else "u64")
        _normalize(self.c, 9, typ)

    def edge(self, target, args):
        for index, name in enumerate(args):
            self.load(name)
            self.c.memory(False, 9, 29, self.edge_slot + index * 8)
        for index, param in enumerate(self.blocks[target]["params"]):
            self.c.memory(True, 9, 29, self.edge_slot + index * 8)
            self.store(param["name"])
        self.c.branch(self.block(target))

    def operation(self, op):
        c = self.c
        code, args, attrs = op["op"], op["args"], op["attrs"]
        out = [v["name"] for v in op["out"]]
        typ = self.types[args[0]] if args else None
        if code == "const":
            c.mov_imm(9, int(attrs["value"] or 0) & _MASK)
        elif code.startswith("int.") and code.split(".")[1] in {"add", "sub", "mul"}:
            action, mode = code.split(".")[1:]
            checked = mode == "checked"
            signed = typ.startswith("i")
            self.load(args[0]); self.load(args[1], 10)
            if action == "mul":
                if checked:
                    c.multiply("smulh" if signed else "umulh", 11, 9, 10)
                c.multiply("mul", 9, 9, 10)
                if checked:
                    if signed:
                        c.bitfield(True, 12, 9, 63, 63)
                    else:
                        c.mov_imm(12, 0)
                    c.compare(11, 12); self.fail_if("ne")
            else:
                c.arithmetic(action, 9, 9, 10, flags=checked)
                if checked:
                    self.fail_if("vs" if signed else "cs" if action == "add" else "cc")
            self.narrow(typ, checked)
        elif code in {"int.div.checked", "int.rem.checked"}:
            self.load(args[0]); self.load(args[1], 10)
            c.compare(10, 31); self.fail_if("eq")
            signed = typ.startswith("i")
            if signed:
                safe = self.label("division")
                self.compare_imm(9, _bounds(typ)[0]); c.conditional("ne", safe)
                self.compare_imm(10, -1); self.fail_if("eq")
                c.label(safe)
            c.divide(signed, 11, 9, 10)
            if code == "int.rem.checked":
                c.msub(9, 11, 10, 9)
            else:
                c.mov(9, 11)
        elif code in {"int.shl.checked", "int.shr.checked"}:
            self.load(args[0]); self.load(args[1], 10)
            self.compare_imm(10, WIDTHS[typ]); self.fail_if("cs")
            c.shift("lsl" if code == "int.shl.checked" else "asr" if typ.startswith("i") else "lsr",
                    9, 9, 10)
            self.narrow(typ)
        elif code == "int.neg.checked":
            self.load(args[0])
            if typ.startswith("i"):
                c.arithmetic("sub", 9, 31, 9, flags=True)
                self.fail_if("vs"); self.narrow(typ, True)
            else:
                c.compare(9, 31); self.fail_if("ne")
        elif code.startswith("bit."):
            self.load(args[0])
            action = code.split(".")[1]
            if action == "not":
                c.logical("orn", 9, 31, 9)
            else:
                self.load(args[1], 10)
                c.logical(action, 9, 9, 10)
            self.narrow(typ)
        elif code.startswith("compare."):
            self.load(args[0]); self.load(args[1], 10)
            c.compare(9, 10)
            conditions = ({"eq": "eq", "ne": "ne", "lt": "lt", "le": "le", "gt": "gt", "ge": "ge"}
                          if typ.startswith("i") else
                          {"eq": "eq", "ne": "ne", "lt": "cc", "le": "ls", "gt": "hi", "ge": "cs"})
            c.cset(9, conditions[code.split(".")[1]])
        elif code.startswith("bool."):
            self.load(args[0])
            if code == "bool.not":
                c.mov_imm(10, 1); c.logical("xor", 9, 9, 10)
            else:
                self.load(args[1], 10)
                c.logical("and" if code == "bool.and" else "or", 9, 9, 10)
        elif code == "int.cast":
            self.load(args[0])
            target = self.types[out[0]]
            if attrs["mode"] == "checked":
                self.range_check(9, target, typ)
            _normalize(c, 9, target)
        elif code == "select":
            self.load(args[0]); c.compare(9, 31)
            self.load(args[1], 10); self.load(args[2], 11)
            c.csel(9, 10, 11, "ne")
        elif code == "call":
            for index, name in enumerate(args):
                self.load(name); c.memory(False, 9, 29, self.call_slot + index * 8)
            c.memory(True, 2, 29, 24)
            c.compare(2, 31); self.fail_if("eq")
            c.immediate("sub", 2, 2, 1)
            self.address(0, self.call_slot)
            self.address(1, self.result_slot)
            c.branch(self.e.symbol(attrs["function"]), link=True)
            for index, name in enumerate(out):
                c.memory(True, 9, 29, self.result_slot + index * 8); self.store(name)
            return
        else:
            _reject("unreviewed scalar opcode")
        self.store(out[0])

    def address(self, register, offset):
        # Address formation may exceed the ADD immediate's low 12-bit field.
        self.c.mov_imm(register, offset)
        self.c.arithmetic("add", register, 29, register)

    def render(self):
        c = self.c
        begin = len(c.data)
        c.label(self.e.symbol(self.fn["name"]))
        _prologue(c, self.frame)
        c.memory(False, 1, 29, 16)
        c.memory(False, 2, 29, 24)
        for index, p in enumerate(self.fn["params"]):
            c.memory(True, 9, 0, index * 8)
            self.store(p["name"])
        c.branch(self.block(self.fn["entry"]))
        for b in self.fn["blocks"]:
            c.label(self.block(b["id"]))
            for op in b["ops"]:
                self.operation(op)
            term = b["term"]
            if term["op"] == "jump":
                self.edge(term["target"], term["args"])
            elif term["op"] == "branch":
                other = self.label("else")
                self.load(term["cond"]); c.compare(9, 31); c.conditional("eq", other)
                self.edge(term["then"]["target"], term["then"]["args"])
                c.label(other)
                self.edge(term["else"]["target"], term["else"]["args"])
            elif term["op"] == "ret":
                c.memory(True, 10, 29, 16)
                for index, name in enumerate(term["values"]):
                    self.load(name); c.memory(False, 9, 10, index * 8)
                _epilogue(c, self.frame)
            elif term["op"] == "trap":
                c.branch(self.trap)
            else:
                _reject("unreviewed scalar terminator")
        self.e.symbols.append((self.e.symbol(self.fn["name"]), begin, len(c.data) - begin, False))
        self.e.frames.append((self.fn["name"], self.frame))


class _Emitter:
    def __init__(self, document, exports):
        self.document, self.exports = document, tuple(sorted(exports))
        self.c, self.symbols, self.frames = Code(), [], []
        self.indices = {fn["name"]: i for i, fn in enumerate(document["functions"])}
        self.serial = 0

    def label(self, name):
        self.serial += 1
        return "__hia_arm_" + name + "_" + str(self.serial)

    def symbol(self, name):
        return "__hia_arm_fn_" + str(self.indices[name])

    def admit(self):
        if self.document["schema"] not in SCHEMAS:
            _reject("unreviewed Core schema")
        if not 1 <= len(self.exports) <= 128 or "_start" in self.exports:
            _reject("invalid public scalar entrypoint inventory")
        for fn in self.document["functions"]:
            types = [p["type"] for p in fn["params"]] + fn["returns"]
            for b in fn["blocks"]:
                types += [p["type"] for p in b["params"]]
                if b["term"]["op"] not in {"ret", "jump", "branch", "trap"}:
                    _reject("unreviewed terminator")
                for op in b["ops"]:
                    if op["op"] not in OPCODES:
                        _reject("unreviewed opcode: " + op["op"])
                    types += [p["type"] for p in op["out"]]
            if any(t not in SCALARS for t in types):
                _reject("only scalar/unit types are implemented")
            if fn["name"] in self.exports and (
                    len(fn["params"]) > 16 or len(fn["returns"]) > 1
                    or any(p["type"] == "unit" for p in fn["params"])):
                _reject("public signature exceeds Linux AAPCS64 scalar profile")

    def wrapper(self, fn):
        c = self.c
        count = len(fn["params"])
        frame = (16 + 8 * (count + 1) + 15) & -16
        begin = len(c.data)
        c.label(fn["name"])
        _prologue(c, frame)
        for index, p in enumerate(fn["params"]):
            if index < 8:
                c.mov(9, index)
            else:
                c.memory(True, 9, 29, frame + 8 * (index - 8))
            _normalize(c, 9, p["type"])
            c.memory(False, 9, 29, 16 + index * 8)
        c.immediate("add", 0, 29, 16)
        c.immediate("add", 1, 29, 16 + count * 8)
        c.mov_imm(2, MAX_CALL_DEPTH)
        c.branch(self.symbol(fn["name"]), link=True)
        if fn["returns"] and fn["returns"] != ["unit"]:
            c.memory(True, 0, 29, 16 + count * 8)
            _normalize(c, 0, fn["returns"][0])
        else:
            c.mov_imm(0, 0)
        _epilogue(c, frame)
        self.symbols.append((fn["name"], begin, len(c.data) - begin, True))

    def startup(self, entry, arguments):
        c = self.c
        begin = len(c.data)
        c.label("_start")
        # Initial Linux SP is aligned. Reserve outgoing stack arguments and one
        # output word; the callee sees its ninth parameter at this exact SP.
        stack_words = max(0, len(arguments) - 8)
        frame = (8 * (stack_words + 1) + 15) & -16
        c.immediate("sub", 31, 31, frame)
        for index, value in enumerate(arguments):
            register = index if index < 8 else 9
            c.mov_imm(register, int(value) & _MASK)
            if index >= 8:
                c.memory(False, register, 31, (index - 8) * 8)
        c.branch(entry, link=True)
        c.memory(False, 0, 31, stack_words * 8)
        c.immediate("add", 1, 31, stack_words * 8)
        c.mov_imm(0, 1); c.mov_imm(2, 8); c.mov_imm(8, 64); c.svc()
        c.mov_imm(9, 8); c.compare(0, 9)
        failed = self.label("write_failure")
        c.conditional("ne", failed)
        c.mov_imm(0, 0); c.mov_imm(8, 94); c.svc(); c.brk()
        c.label(failed)
        c.mov_imm(0, 74); c.mov_imm(8, 94); c.svc(); c.brk()
        self.symbols.append(("_start", begin, len(c.data) - begin, True))

    def abort(self):
        c = self.c
        begin = len(c.data)
        c.label("__hia_arm_abort")
        # Linux tgkill(getpid(), gettid(), SIGABRT), with exit_group fallback.
        c.mov_imm(8, 172); c.svc(); c.mov(9, 0)
        c.mov_imm(8, 178); c.svc(); c.mov(1, 0); c.mov(0, 9)
        c.mov_imm(2, 6); c.mov_imm(8, 131); c.svc()
        c.mov_imm(0, 134); c.mov_imm(8, 94); c.svc(); c.brk()
        self.symbols.append(("__hia_arm_abort", begin, len(c.data) - begin, False))

    def render(self, entry, arguments):
        self.admit()
        self.startup(entry, arguments)
        for index, fn in enumerate(self.document["functions"]):
            _Function(self, fn, index).render()
        for fn in self.document["functions"]:
            if fn["name"] in self.exports:
                self.wrapper(fn)
        self.abort()
        text = self.c.finalize()
        symbols = tuple(self.symbols)
        return text, write_executable(text, symbols), symbols


@dataclass(frozen=True)
class DirectAArch64Image:
    elf_bytes: bytes
    text_bytes: bytes
    sha256: str
    core_sha256: str
    input_sha256: str
    implementation_sha256: str
    entrypoint: str
    arguments: tuple
    exports: tuple[str, ...]
    symbols: tuple[tuple[str, int, int, bool], ...]
    function_frames: tuple[tuple[str, int], ...]
    profile: str = PROFILE
    target: str = TARGET
    text_offset: int = TEXT_OFFSET


def emit_aarch64_executable(program, *, entrypoint, arguments=(), target=TARGET):
    """Reverify immutable Core; emit a self-contained Linux ELF and exact text.

    On success stdout is one little-endian 64-bit result word and process status
    is zero. Arithmetic/user traps abort the process. These execution properties
    must be tested on an explicitly identified executor; ELF inspection alone
    does not establish them.
    """
    from .hia_program import VerifiedProgram, scalar_value_valid, verify_program
    from .hia_aarch64_elf import inspect_direct_aarch64_elf
    if target != TARGET:
        _reject("only the explicit AArch64 Linux target is admitted")
    if not isinstance(program, VerifiedProgram):
        _reject("an immutable VerifiedProgram is required")
    before = _implementation_hash()
    checked = verify_program(program)
    if checked.canonical_bytes != program.canonical_bytes or checked.input_sha256 != program.input_sha256:
        _reject("verified Core identity changed")
    if type(entrypoint) is not str or entrypoint not in checked.scalar_entrypoints:
        _reject("selected entrypoint is not an admitted public scalar function")
    document = checked.as_dict()
    fn = next(f for f in document["functions"] if f["name"] == entrypoint)
    if (type(arguments) is not tuple or len(arguments) != len(fn["params"])
            or any(not scalar_value_valid(v, p["type"]) for v, p in zip(arguments, fn["params"]))):
        _reject("entry arguments do not match the exact Core signature")
    emitter = _Emitter(document, checked.scalar_entrypoints)
    text, elf, symbols = emitter.render(entrypoint, arguments)
    inspect_direct_aarch64_elf(elf, emitter.exports)
    if _implementation_hash() != before:
        _reject("verifier or emitter changed during generation")
    return DirectAArch64Image(elf, text, sha256(elf).hexdigest(), checked.sha256,
                              checked.input_sha256, before, entrypoint, arguments,
                              emitter.exports, symbols, tuple(emitter.frames))
