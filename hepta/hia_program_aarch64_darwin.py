"""Direct A64 owned-memory Core -> Mach-O object for macOS/iOS.

Business instructions remain owned by the direct backend. The explicitly
separate platform boundary is the Darwin mmap/munmap/abort C ABI and Apple's
final container linker/signature. No Linux syscall number enters this profile.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from . import hia_program_aarch64_native as scalar
from . import hia_program_aarch64_memory as memory
from .hia_machine_aarch64_macho import BEGIN, END, PLATFORMS, write_object, inspect_object

PROFILE = "hepta.hia.program.direct-aarch64-darwin-owned-memory.v1"
MACOS_TARGET = "arm64-apple-macos13.0"
IOS_TARGET = "arm64-apple-ios16.0"
_MASK = (1 << 64) - 1


def _implementation_hash():
    digest = sha256(memory._implementation_hash().encode("ascii"))
    for name in ("hia_machine_aarch64_macho.py", "hia_program_aarch64_darwin.py"):
        digest.update(name.encode("ascii") + b"\0" + Path(__file__).with_name(name).read_bytes() + b"\0")
    return digest.hexdigest()


class _Function(memory._Function):
    def allocate_buffer(self, size, out, trapping):
        c = self.c
        empty, failed, done = self.label("darwin_empty"), self.label("darwin_failed"), self.label("darwin_done")
        self.load(size, 1)
        c.compare(1, 31); c.conditional("eq", empty)
        self.compare_imm(1, (1 << 63) - 1); c.conditional("hi", failed)
        # Darwin SDK sys/mman.h: PROT_READ|PROT_WRITE=3,
        # MAP_PRIVATE|MAP_ANON=0x1002. Call the public C ABI, never raw syscalls.
        c.mov_imm(0, 0); c.mov_imm(2, 3); c.mov_imm(3, 0x1002)
        c.mov_imm(4, _MASK); c.mov_imm(5, 0)
        self.e.external_call("mmap")
        self.compare_imm(0, _MASK); c.conditional("eq", failed)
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
        done = self.label("darwin_drop_done")
        self.load(owner, 1, 1); c.compare(1, 31); c.conditional("eq", done)
        self.load(owner, 0); self.e.external_call("munmap")
        c.compare(0, 31); self.fail_if("ne")
        c.label(done)


class _Emitter(memory._Emitter):
    def __init__(self, document, exports):
        super().__init__(document, exports)
        self.relocations = []

    def external_call(self, name):
        if name not in {"mmap", "munmap", "abort"}:
            scalar._reject("unreviewed Darwin external call")
        self.relocations.append((len(self.c.data), name))
        self.c.word(0x94000000)

    def admit(self):
        super().admit()
        for fn in self.document["functions"]:
            if fn["name"] in self.exports:
                if fn["name"] in {"mmap", "munmap", "abort", "main", BEGIN, END}:
                    scalar._reject("reserved Darwin platform/loader symbol")
                # Apple packs narrow stack arguments differently from generic
                # AAPCS64. Keep this first profile to the eight register args.
                if len(fn["params"]) > 8:
                    scalar._reject("Darwin public profile admits at most eight register arguments")

    def abort(self):
        begin = len(self.c.data); self.c.label("__hia_arm_abort")
        self.external_call("abort"); self.c.brk()
        self.symbols.append(("__hia_arm_abort", begin, len(self.c.data) - begin, False))

    def render(self, target):
        self.admit()
        for index, fn in enumerate(self.document["functions"]): _Function(self, fn, index).render()
        for fn in self.document["functions"]:
            if fn["name"] in self.exports: self.wrapper(fn)
        self.abort()
        text, symbols, relocations = self.c.finalize(), tuple(self.symbols), tuple(self.relocations)
        return text, write_object(text, symbols, relocations, target=target), symbols, relocations


@dataclass(frozen=True)
class DirectAArch64DarwinObject:
    object_bytes: bytes
    text_bytes: bytes
    sha256: str
    core_sha256: str
    input_sha256: str
    implementation_sha256: str
    target: str
    exports: tuple[str, ...]
    symbols: tuple[tuple[str, int, int, bool], ...]
    relocations: tuple[tuple[int, str], ...]
    function_frames: tuple[tuple[str, int], ...]
    profile: str = PROFILE


def emit_aarch64_darwin_object(program, *, target=MACOS_TARGET):
    from .hia_program import VerifiedProgram, verify_program
    if type(target) is not str or target not in PLATFORMS:
        scalar._reject("only explicit Darwin arm64 macOS/iOS object profiles are admitted")
    if not isinstance(program, VerifiedProgram):
        scalar._reject("an immutable VerifiedProgram is required")
    before = _implementation_hash(); checked = verify_program(program)
    if checked.canonical_bytes != program.canonical_bytes or checked.input_sha256 != program.input_sha256:
        scalar._reject("verified Core identity changed")
    emitter = _Emitter(checked.as_dict(), checked.scalar_entrypoints)
    text, obj, symbols, relocations = emitter.render(target)
    observed = inspect_object(obj, target=target)
    if (obj[observed["text_offset"]:observed["text_offset"] + observed["text_bytes"]] != text
            or set(observed["relocations"]) != set(relocations)):
        scalar._reject("emitted Mach-O text or relocation binding differs")
    if _implementation_hash() != before:
        scalar._reject("Darwin emitter or verifier changed during generation")
    return DirectAArch64DarwinObject(obj, text, sha256(obj).hexdigest(), checked.sha256,
        checked.input_sha256, before, target, emitter.exports, symbols, relocations, tuple(emitter.frames))
