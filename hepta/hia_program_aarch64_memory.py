"""Direct AArch64 Linux owned buffers, loans, bulk bytes and v9 word memory.

This hosted development backend extends the retained scalar/control lowering
with two-word buffer descriptors and direct Linux mmap/munmap. It emits every
instruction and the static ELF itself. No libc, LLVM, assembler, external linker
or evaluator implements a target operation. Public entrypoints remain scalar;
owned/borrowed descriptors travel only through checked internal calls and edges.

The scalar backend stays closed and unchanged. Chains, composites, foreign
borrowed-buffer entrypoints, mobile ABIs and self-hosted ARM compilation remain
outside this separate profile.
"""
from hashlib import sha256
from pathlib import Path

from . import hia_program_aarch64_native as scalar
from .hia_machine_aarch64_memory import Code
from .hia_machine_aarch64_elf import write_executable

TARGET = scalar.TARGET
PROFILE = "hepta.hia.program.direct-aarch64-linux-owned-memory.v1"
BUFFERS = frozenset({"buffer", "readbuf", "mutbuf"})
WORD_OPS = frozenset(f"buffer.{mode}.u64.{order}"
                    for mode in ("load", "store") for order in ("le", "be"))
MEMORY_OPS = frozenset({
    "buffer.new", "buffer.try_new", "buffer.len", "borrow.read", "borrow.mut",
    "loan.end", "owner.move", "owner.drop", "buffer.load", "buffer.store",
    "buffer.fill", "buffer.copy", "buffer.move_within", "buffer.swap",
    "buffer.copy_range", "buffer.fill_range",
}) | WORD_OPS
# Linux asm-generic/unistd.h: munmap=215, mmap=222. AArch64 uses this LP64 table.
# https://github.com/torvalds/linux/blob/master/include/uapi/asm-generic/unistd.h
SYS_MUNMAP, SYS_MMAP = 215, 222
_MASK = (1 << 64) - 1


def _words(typ):
    return 2 if typ in BUFFERS else 1


def _implementation_hash():
    digest = sha256(scalar._implementation_hash().encode("ascii"))
    for name in ("hia_machine_aarch64_memory.py", "hia_program_aarch64_memory.py"):
        digest.update(name.encode("ascii") + b"\0" + Path(__file__).with_name(name).read_bytes() + b"\0")
    return digest.hexdigest()


class _Function(scalar._Function):
    def __init__(self, emitter, fn, index):
        self.e, self.c, self.fn, self.index = emitter, emitter.c, fn, index
        self.blocks = {b["id"]: b for b in fn["blocks"]}
        self.slots, self.types, self.cursor = {}, {}, 32
        for block in fn["blocks"]:
            for value in block["params"] + [v for op in block["ops"] for v in op["out"]]:
                self.slots[value["name"]] = self.allocate(_words(value["type"]))
                self.types[value["name"]] = value["type"]
        calls = [op for block in fn["blocks"] for op in block["ops"] if op["op"] == "call"]
        self.edge_slot = self.allocate(max((sum(_words(p["type"]) for p in b["params"])
                                             for b in fn["blocks"]), default=0))
        self.call_slot = self.allocate(max((sum(_words(self.types[a]) for a in op["args"])
                                             for op in calls), default=0))
        self.result_slot = self.allocate(max((sum(_words(v["type"]) for v in op["out"])
                                               for op in calls), default=0))
        self.frame = (self.cursor + 15) & -16
        if self.frame > scalar.MAX_FRAME_BYTES:
            scalar._reject("owned-memory function exceeds the unchanged 32752-byte frame: " + fn["name"])
        self.trap = "__hia_arm_abort"

    def load(self, name, register=9, word=0):
        self.c.memory(True, register, 29, self.slots[name] + word * 8)

    def store(self, name, register=9, word=0):
        self.c.memory(False, register, 29, self.slots[name] + word * 8)

    def copy(self, source, destination):
        for word in range(_words(self.types[source])):
            self.load(source, word=word)
            self.store(destination, word=word)

    def literal(self, name, value, word=0):
        self.c.mov_imm(9, value & _MASK)
        self.store(name, word=word)

    def edge(self, target, arguments):
        count = 0
        for name in arguments:
            for word in range(_words(self.types[name])):
                self.load(name, word=word)
                self.c.memory(False, 9, 29, self.edge_slot + count * 8)
                count += 1
        count = 0
        for param in self.blocks[target]["params"]:
            for word in range(_words(param["type"])):
                self.c.memory(True, 9, 29, self.edge_slot + count * 8)
                self.store(param["name"], word=word)
                count += 1
        self.c.branch(self.block(target))

    def internal_call(self, op):
        c, count = self.c, 0
        for name in op["args"]:
            for word in range(_words(self.types[name])):
                self.load(name, word=word)
                c.memory(False, 9, 29, self.call_slot + count * 8)
                count += 1
        c.memory(True, 2, 29, 24)
        c.compare(2, 31); self.fail_if("eq")
        c.immediate("sub", 2, 2, 1)
        self.address(0, self.call_slot); self.address(1, self.result_slot)
        c.branch(self.e.symbol(op["attrs"]["function"]), link=True)
        count = 0
        for value in op["out"]:
            for word in range(_words(value["type"])):
                c.memory(True, 9, 29, self.result_slot + count * 8)
                self.store(value["name"], word=word)
                count += 1

    def allocate_buffer(self, size, out, trapping):
        c = self.c
        empty, failed, done = self.label("alloc_empty"), self.label("alloc_failed"), self.label("alloc_done")
        self.load(size, 1)
        c.compare(1, 31); c.conditional("eq", empty)
        self.compare_imm(1, (1 << 63) - 1); c.conditional("hi", failed)
        # mmap(NULL, n, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0).
        c.mov_imm(0, 0); c.mov_imm(2, 3); c.mov_imm(3, 34)
        c.mov_imm(4, _MASK); c.mov_imm(5, 0); c.mov_imm(8, SYS_MMAP); c.svc()
        self.compare_imm(0, (-4095) & _MASK); c.conditional("cs", failed)
        self.store(out[0], 0)
        self.load(size); self.store(out[0], word=1)
        if not trapping: self.literal(out[1], 1)
        c.branch(done)
        c.label(empty)
        self.literal(out[0], 0); self.literal(out[0], 0, 1)
        if not trapping: self.literal(out[1], 1)
        c.branch(done)
        c.label(failed)
        if trapping:
            c.branch(self.trap)
        else:
            self.literal(out[0], 0); self.literal(out[0], 0, 1); self.literal(out[1], 0)
        c.label(done)

    def drop_buffer(self, owner):
        c = self.c
        done = self.label("drop_done")
        self.load(owner, 1, 1)
        c.compare(1, 31); c.conditional("eq", done)
        self.load(owner, 0)
        c.mov_imm(8, SYS_MUNMAP); c.svc()
        c.compare(0, 31); self.fail_if("ne")
        c.label(done)

    def range_guard(self, view, offset, size):
        c = self.c
        self.load(view, 9, 1); self.load(offset, 10)
        c.compare(10, 9); self.fail_if("hi")
        c.arithmetic("sub", 9, 9, 10)
        self.load(size, 10); c.compare(10, 9); self.fail_if("hi")

    def count_guard(self, view, size):
        self.load(view, 9, 1); self.load(size, 10)
        self.c.compare(10, 9); self.fail_if("hi")

    def pointer(self, view, offset, register):
        self.load(view, register)
        if offset is not None:
            self.load(offset, 14)
            self.c.arithmetic("add", register, register, 14)

    def bulk(self, code, args):
        c = self.c
        done, forward, backward = self.label("bulk_done"), self.label("bulk_forward"), self.label("bulk_backward")
        if code == "buffer.fill":
            self.load(args[0], 11, 1)
            destination_offset = None
        elif code == "buffer.fill_range":
            self.range_guard(args[0], args[1], args[2]); self.load(args[2], 11)
            destination_offset = args[1]
        elif code == "buffer.copy":
            for view in args[:2]: self.count_guard(view, args[2])
            self.load(args[2], 11)
            destination_offset = source_offset = None
        elif code == "buffer.move_within":
            self.range_guard(args[0], args[1], args[3])
            self.range_guard(args[0], args[2], args[3]); self.load(args[3], 11)
            destination_offset, source_offset = args[1:3]
        else:
            self.range_guard(args[0], args[2], args[4])
            self.range_guard(args[1], args[3], args[4]); self.load(args[4], 11)
            destination_offset, source_offset = args[2:4]
        c.compare(11, 31); c.conditional("eq", done)
        self.pointer(args[0], destination_offset, 9)
        fill = code in {"buffer.fill", "buffer.fill_range"}
        if fill:
            self.load(args[1] if code == "buffer.fill" else args[3], 12)
        else:
            self.pointer(args[0] if code == "buffer.move_within" else args[1], source_offset, 10)
            c.compare(9, 10); c.conditional("hi", backward)
        c.label(forward)
        if not fill: c.byte(True, 12, 10); c.immediate("add", 10, 10, 1)
        c.byte(False, 12, 9); c.immediate("add", 9, 9, 1)
        c.immediate("sub", 11, 11, 1)
        c.compare(11, 31); c.conditional("ne", forward)
        c.branch(done)
        if not fill:
            c.label(backward)
            c.arithmetic("add", 9, 9, 11); c.arithmetic("add", 10, 10, 11)
            loop = self.label("bulk_backward_loop"); c.label(loop)
            c.immediate("sub", 9, 9, 1); c.immediate("sub", 10, 10, 1)
            c.byte(True, 12, 10); c.byte(False, 12, 9)
            c.immediate("sub", 11, 11, 1)
            c.compare(11, 31); c.conditional("ne", loop)
        c.label(done)

    def word_memory(self, code, args, out):
        c = self.c
        self.load(args[0], 9, 1); self.load(args[1], 10)
        c.compare(10, 9); self.fail_if("hi")
        c.arithmetic("sub", 9, 9, 10)
        self.compare_imm(9, 8); self.fail_if("cc")
        self.load(args[0], 9); c.arithmetic("add", 9, 9, 10)
        load = code.startswith("buffer.load.")
        if load: c.mov_imm(10, 0)
        else: self.load(args[2], 10)
        for offset in range(8):
            shift = 8 * (offset if code.endswith(".le") else 7 - offset)
            if load:
                c.byte(True, 11, 9, offset)
                if shift:
                    c.mov_imm(12, shift); c.shift("lsl", 11, 11, 12)
                c.logical("or", 10, 10, 11)
            else:
                c.mov(11, 10)
                if shift:
                    c.mov_imm(12, shift); c.shift("lsr", 11, 11, 12)
                c.byte(False, 11, 9, offset)
        if load: self.store(out[0], 10)

    def operation(self, op):
        c, code, args = self.c, op["op"], op["args"]
        out = [v["name"] for v in op["out"]]
        if code == "call":
            self.internal_call(op)
        elif code in {"borrow.read", "borrow.mut", "owner.move"}:
            self.copy(args[0], out[0])
        elif code == "loan.end":
            pass
        elif code in {"buffer.new", "buffer.try_new"}:
            self.allocate_buffer(args[0], out, code == "buffer.new")
        elif code == "owner.drop":
            self.drop_buffer(args[0])
        elif code == "buffer.len":
            self.load(args[0], word=1); self.store(out[0])
        elif code in {"buffer.load", "buffer.store"}:
            self.load(args[0], 9, 1); self.load(args[1], 10)
            c.compare(10, 9); self.fail_if("cs")
            self.load(args[0], 9); c.arithmetic("add", 9, 9, 10)
            if code == "buffer.load":
                c.byte(True, 10, 9); self.store(out[0], 10)
            else:
                self.load(args[2], 10); c.byte(False, 10, 9)
        elif code == "buffer.swap":
            self.load(args[0], 11, 1)
            self.load(args[1], 10); c.compare(10, 11); self.fail_if("cs")
            self.load(args[2], 14); c.compare(14, 11); self.fail_if("cs")
            self.load(args[0], 9); c.arithmetic("add", 9, 9, 10)
            self.load(args[0], 10); c.arithmetic("add", 10, 10, 14)
            c.byte(True, 11, 9); c.byte(True, 12, 10)
            c.byte(False, 12, 9); c.byte(False, 11, 10)
        elif code in WORD_OPS:
            self.word_memory(code, args, out)
        elif code in MEMORY_OPS:
            self.bulk(code, args)
        else:
            super().operation(op)

    def render(self):
        c = self.c
        begin = len(c.data); c.label(self.e.symbol(self.fn["name"]))
        scalar._prologue(c, self.frame)
        c.memory(False, 1, 29, 16); c.memory(False, 2, 29, 24)
        count = 0
        for param in self.fn["params"]:
            for word in range(_words(param["type"])):
                c.memory(True, 9, 0, count * 8); self.store(param["name"], word=word); count += 1
        c.branch(self.block(self.fn["entry"]))
        for block in self.fn["blocks"]:
            c.label(self.block(block["id"]))
            for op in block["ops"]: self.operation(op)
            term = block["term"]
            if term["op"] == "jump":
                self.edge(term["target"], term["args"])
            elif term["op"] == "branch":
                other = self.label("else")
                self.load(term["cond"]); c.compare(9, 31); c.conditional("eq", other)
                self.edge(term["then"]["target"], term["then"]["args"])
                c.label(other); self.edge(term["else"]["target"], term["else"]["args"])
            elif term["op"] == "ret":
                c.memory(True, 10, 29, 16); count = 0
                for name in term["values"]:
                    for word in range(_words(self.types[name])):
                        self.load(name, word=word); c.memory(False, 9, 10, count * 8); count += 1
                scalar._epilogue(c, self.frame)
            elif term["op"] == "trap":
                c.branch(self.trap)
            else:
                scalar._reject("unreviewed owned-memory terminator")
        self.e.symbols.append((self.e.symbol(self.fn["name"]), begin, len(c.data)-begin, False))
        self.e.frames.append((self.fn["name"], self.frame))


class _Emitter(scalar._Emitter):
    def __init__(self, document, exports):
        super().__init__(document, exports)
        self.c = Code()

    def admit(self):
        if self.document["schema"] not in scalar.SCHEMAS:
            scalar._reject("unreviewed Core schema")
        if not 1 <= len(self.exports) <= 128 or any(
                name == "_start" or name.startswith("__hia_arm_") for name in self.exports):
            scalar._reject("invalid or reserved public scalar entrypoint")
        if set(self.document.get("exports", self.exports)) != set(self.exports):
            scalar._reject("owned-memory public entrypoints must have scalar signatures")
        for fn in self.document["functions"]:
            typed = fn["params"] + [p for b in fn["blocks"] for p in b["params"]]
            typed += [v for b in fn["blocks"] for op in b["ops"] for v in op["out"]]
            types = {p["name"]:p["type"] for p in typed}
            if any(t not in scalar.SCALARS | BUFFERS for t in (*types.values(), *fn["returns"])):
                scalar._reject("unreviewed owned-memory type")
            for block in fn["blocks"]:
                if block["term"]["op"] not in {"ret", "jump", "branch", "trap"}:
                    scalar._reject("unreviewed owned-memory terminator")
                for op in block["ops"]:
                    if op["op"] not in scalar.OPCODES | MEMORY_OPS:
                        scalar._reject("unreviewed owned-memory opcode: " + op["op"])
                    if op["op"] in scalar.OPCODES - {"call"} and any(
                            types[a] in BUFFERS for a in op["args"]):
                        scalar._reject("resource operands require an explicit owned-memory lowering")
            if fn["name"] in self.exports and (
                    len(fn["params"]) > 16 or len(fn["returns"]) > 1
                    or any(p["type"] not in scalar.SCALARS - {"unit"} for p in fn["params"])
                    or any(t not in scalar.SCALARS for t in fn["returns"])):
                scalar._reject("public signature exceeds retained Linux AAPCS64 scalar profile")

    def render(self, entry, arguments):
        self.admit(); self.startup(entry, arguments)
        for index, fn in enumerate(self.document["functions"]): _Function(self, fn, index).render()
        for fn in self.document["functions"]:
            if fn["name"] in self.exports: self.wrapper(fn)
        self.abort()
        text = self.c.finalize(); symbols = tuple(self.symbols)
        return text, write_executable(text, symbols), symbols


def emit_aarch64_memory_executable(program, *, entrypoint, arguments=(), target=TARGET):
    """Emit the same immutable Core with a separate owned-memory profile."""
    from .hia_program import VerifiedProgram, scalar_value_valid, verify_program
    from .hia_aarch64_elf import inspect_direct_aarch64_elf
    if target != TARGET: scalar._reject("only AArch64 Linux owned memory is admitted")
    if not isinstance(program, VerifiedProgram): scalar._reject("an immutable VerifiedProgram is required")
    before = _implementation_hash(); checked = verify_program(program)
    if checked.canonical_bytes != program.canonical_bytes or checked.input_sha256 != program.input_sha256:
        scalar._reject("verified Core identity changed")
    if type(entrypoint) is not str or entrypoint not in checked.scalar_entrypoints:
        scalar._reject("selected entrypoint is not an admitted public scalar function")
    document = checked.as_dict(); fn = next(f for f in document["functions"] if f["name"] == entrypoint)
    if (type(arguments) is not tuple or len(arguments) != len(fn["params"])
            or any(not scalar_value_valid(v, p["type"]) for v,p in zip(arguments,fn["params"]))):
        scalar._reject("entry arguments do not match the exact Core signature")
    emitter = _Emitter(document, checked.scalar_entrypoints)
    text, elf, symbols = emitter.render(entrypoint, arguments)
    inspect_direct_aarch64_elf(elf, emitter.exports)
    if _implementation_hash() != before: scalar._reject("verifier or owned-memory emitter changed")
    return scalar.DirectAArch64Image(elf, text, sha256(elf).hexdigest(), checked.sha256,
        checked.input_sha256, before, entrypoint, arguments, emitter.exports, symbols,
        tuple(emitter.frames), profile=PROFILE)
