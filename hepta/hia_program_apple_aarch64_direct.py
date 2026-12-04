"""Explicit hosted direct arm64 Mach-O backend for macOS and iOS.

This target owns Apple's packed scalar stack arguments, Mach-O metadata and
closed prefixed runtime ABI. Core lowering and A64 arithmetic reuse the exact
Linux reference implementation. No Linux object is relabeled for Apple.
"""
from __future__ import annotations

from hashlib import sha256
import json
from .hia_machine_aarch64_direct import A64Code, A64EncodingRejected
from .hia_machine_aarch64_macho import write_macho_object, PLATFORMS, CPU_TYPE_ARM64
from .hia_program_aarch64_direct import (
    _Emitter, _Function, _normalize, _prologue, _TYPES, WIDTHS, IMPORTS,
    CORE_SCHEMAS, SUPPORTED_OPCODES, MAX_FRAME_BYTES, MAX_ARTIFACT_BYTES,
    HIAProgramAArch64Machine,
)

PROFILE = "hepta.hia.program.direct-apple-aarch64-reference.v1"
RUNTIME_PREFIX = "hia_apple_rt_"
APPLE_IMPORTS = frozenset(RUNTIME_PREFIX + name for name in IMPORTS)
SOURCE_SCOPE = "declared-primitive-policy-apple-a64-emitter-and-object-checkers.v1"


class HIAProgramAppleAArch64Rejected(ValueError):
    """The exact target/Core/ABI is outside this explicit Apple profile."""


def _reject(message, code="E_HIA_PROGRAM_APPLE_AARCH64"):
    raise HIAProgramAppleAArch64Rejected(code + ": " + message)


def scalar_stack_layout(types):
    """Return offsets and exact widths for Apple's nonvariadic scalar arguments."""
    if type(types) not in (list, tuple) or any(t not in set(WIDTHS) | {"bool"} for t in types):
        _reject("stack layout requires supported nonvariadic scalar types")
    cursor, result = 0, []
    for typ in types[8:]:
        width = 1 if typ == "bool" else WIDTHS[typ] // 8
        cursor = (cursor + width - 1) & -width
        result.append((cursor, width))
        cursor += width
    return tuple(result)


class _AppleCode(A64Code):
    def load_scalar(self, destination, base, displacement, width):
        if type(width) is not int or width not in (1, 2, 4, 8):
            raise A64EncodingRejected("unreviewed Apple scalar load width")
        rn = self._address(base, displacement)
        opcode = {1: 0x39400000, 2: 0x79400000, 4: 0xb9400000, 8: 0xf9400000}[width]
        self._word(opcode | (rn << 5) | self._reg(destination))

    def call(self, symbol):
        if type(symbol) is not str or not symbol:
            raise A64EncodingRejected("invalid Apple call symbol")
        actual = RUNTIME_PREFIX + symbol if symbol in IMPORTS else symbol
        self.relocations.append({"offset": len(self.data), "symbol": actual, "type": 2, "addend": 0})
        self._word(0x94000000)
        self.mov_rr("x9", "x0")
        self.flags = None


class _AppleEmitter(_Emitter):
    def __init__(self, document, allowed_exports, target):
        super().__init__(document, allowed_exports)
        self.c, self.target = _AppleCode(), target

    def wrapper(self, fn):
        name = fn["name"]
        if (name not in self.allowed_exports
                or any(p["type"] not in set(WIDTHS) | {"bool"} for p in fn["params"])
                or len(fn["returns"]) > 1
                or any(t not in set(WIDTHS) | {"bool", "unit"} for t in fn["returns"])):
            return
        if (name in IMPORTS or name in APPLE_IMPORTS or name.startswith(("__hia_", RUNTIME_PREFIX))
                or name in {"main", "start", "_start", "dyld_stub_binder"}):
            _reject("export conflicts with the closed runtime or process ABI")
        count = len(fn["params"])
        frame = ((count + 1) * 8 + 15) & -16
        if frame > MAX_FRAME_BYTES:
            _reject("entry wrapper exceeds the retained 64 KiB stack budget")
        c, begin = self.c, len(self.c.data)
        _prologue(c, frame)
        input_slot, result_slot = -frame, -8
        stack = scalar_stack_layout([p["type"] for p in fn["params"]])
        for index, param in enumerate(fn["params"]):
            if index < 8:
                c.mov_rr("x9", "x" + str(index))
            else:
                offset, width = stack[index - 8]
                # Read only the actual stack argument, including a last byte
                # immediately before an inaccessible guard page.
                c.load_scalar("x9", "x29", 16 + offset, width)
            _normalize(c, "x9", param["type"])
            c.store("x29", input_slot + index * 8, "x9")
        c.lea("x0", "x29", input_slot)
        c.lea("x1", "x29", result_slot)
        c.call(self.function_symbol(name))
        if fn["returns"] and fn["returns"] != ["unit"]:
            c.load("x0", "x29", result_slot)
            _normalize(c, "x0", fn["returns"][0])
        c.leave()
        c.ret()
        self.symbols.append({"name": name, "offset": begin,
                             "size": len(c.data) - begin, "global": True})
        self.exports.append(name)

    def render(self):
        if self.document["schema"] not in CORE_SCHEMAS:
            _reject("Core schema lacks a reviewed Apple lowering")
        for fn in self.document["functions"]:
            types = [p["type"] for p in fn["params"]] + fn["returns"]
            for block in fn["blocks"]:
                types.extend(p["type"] for p in block["params"])
                if block["term"]["op"] not in {"ret", "jump", "branch", "trap"}:
                    _reject("terminator lacks a reviewed lowering")
                for instruction in block["ops"]:
                    if instruction["op"] not in SUPPORTED_OPCODES:
                        _reject("opcode lacks a reviewed lowering")
                    types.extend(p["type"] for p in instruction["out"])
            if any(typ not in _TYPES for typ in types):
                _reject("type lacks a reviewed lowering")
        for fn in self.document["functions"]:
            self.c.align(4)
            _Function(self, fn, self.indices[fn["name"]]).render()
        for fn in self.document["functions"]:
            self.c.align(4)
            self.wrapper(fn)
        missing = set(self.document.get("exports", [])) - set(self.exports)
        if missing:
            _reject("explicit exports are outside the Apple scalar ABI: " + ", ".join(sorted(missing)))
        if not 1 <= len(self.exports) <= 128:
            _reject("between 1 and 128 scalar entrypoints are required")
        text, relocations = self.c.finalize()
        return write_macho_object(text, self.symbols, relocations, target=self.target)


def _implementation_identity():
    from .hia_loaded_source import loaded_source_identity
    from .hia_verified_input_identity import INPUT_SOURCE_FILES
    files = ("hia_machine_aarch64_direct.py", "hia_machine_aarch64_elf.py",
             "hia_program_aarch64_direct.py", "hia_machine_aarch64_macho.py",
             "hia_program_apple_aarch64_direct.py", "object_symbols.py",
             "object_structure.py", "hia_default_native.py", *INPUT_SOURCE_FILES)
    identity = loaded_source_identity(__name__, files)
    return sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def emit_program_apple_aarch64_direct(program, *, target, machine_plan=None,
                                       foreign_buffer_exports=()):
    """Reverify primitive Core, then emit direct Apple arm64 object bytes.

    Fixed profiles are macOS 11+ and iOS 15+ arm64 LP64, not arm64e or a simulator.
    External runtime imports use hia_apple_rt_* so a finite caller cannot
    interpose the allocator used by dyld, the C library or the host process.
    """
    from .hia_program import VerifiedProgram, verify_program, _VERIFIED_ADMISSION
    from .hia_verified_input_identity import input_execution_scope
    from .hia_json_preflight_native import _CURRENT_CHECKER_IMAGE_OBSERVERS
    from .object_symbols import inspect_object_symbols
    if type(target) is not str or target not in PLATFORMS:
        _reject("the target must be an explicit supported Apple arm64 profile")
    if machine_plan is not None or foreign_buffer_exports != ():
        _reject("machine plans and foreign-buffer wrappers are outside this profile")
    if not isinstance(program, VerifiedProgram) or program.structured_bytes is not None:
        _reject("an immutable VerifiedProgram for primitive Core is required")
    if _VERIFIED_ADMISSION.get() is not None:
        _reject("a caller-owned admission callback is outside this profile")
    before = _implementation_identity()
    with input_execution_scope() as input_scope:
        def observe_current(manifest, source, schema, factory, selected, origin):
            input_scope.observe(manifest, source, schema, factory, selected)
        token = _CURRENT_CHECKER_IMAGE_OBSERVERS.set(
            (*_CURRENT_CHECKER_IMAGE_OBSERVERS.get(), observe_current))
        try:
            checked = verify_program(program)
            if (checked.canonical_bytes != program.canonical_bytes
                    or checked.input_sha256 != program.input_sha256):
                _reject("verified Core identity changed")
            emitter = _AppleEmitter(checked.as_dict(), checked.scalar_entrypoints, target)
            text, obj = emitter.render()
            if len(obj) > MAX_ARTIFACT_BYTES:
                _reject("Apple object exceeds the retained byte budget")
            exports = tuple(sorted(emitter.exports))
            inventory = inspect_object_symbols(obj, "MACHO64", CPU_TYPE_ARM64)
            if (inventory.get("defined") != frozenset(exports)
                    or not inventory.get("undefined", frozenset()) <= APPLE_IMPORTS):
                _reject("Apple object import/export inventory differs from the closed ABI")
            digest, core_digest, input_digest = sha256(obj).hexdigest(), checked.sha256, checked.input_sha256
            if _implementation_identity() != before:
                _reject("loaded verifier/emitter source changed during emission")
            execution = json.dumps(input_scope.finish(), sort_keys=True,
                                   separators=(",", ":"), ensure_ascii=True).encode("utf-8")
            return HIAProgramAArch64Machine(obj, text, digest, core_digest, before,
                exports, PROFILE, target, input_digest, tuple(emitter.frames),
                input_execution_bytes=execution, source_identity_scope=SOURCE_SCOPE)
        finally:
            _CURRENT_CHECKER_IMAGE_OBSERVERS.reset(token)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)

