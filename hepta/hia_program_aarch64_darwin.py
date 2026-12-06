"""Separate direct Apple arm64 primitive-Core reference target.

This uses the reviewed A64 integer instructions and private argument/result
arrays, then writes native Mach-O from fresh call-site records. Public Apple
ABI admission is narrower than the Linux backend: at most eight integer or
pointer-width scalar parameters, at most one scalar result, no variadics,
stack arguments, aggregates, FP/SIMD, arm64e, nominal types, or foreign-buffer
wrappers. x18 is unavailable to the encoder; x19-x28 are untouched. Paired
x29/x30 records and sixteen-byte stack alignment are retained. Incoming narrow
integers are normalized even though Apple callers already extend to 32 bits.
"""
from __future__ import annotations
from hashlib import sha256
import json
from .hia_program_aarch64_direct import (
    _Emitter, HIAProgramAArch64Machine, IMPORTS, WIDTHS, MAX_ARTIFACT_BYTES,
)
from .hia_machine_aarch64_macho import write_macho_object, CPU_TYPE_ARM64

TARGETS = {"arm64-apple-macos13": "macos", "arm64-apple-ios16": "ios"}
PROFILE = "hepta.hia.program.direct-apple-arm64-scalar-reference.v1"


class HIAProgramDarwinAArch64Rejected(ValueError):
    pass


def _reject(message):
    raise HIAProgramDarwinAArch64Rejected("E_HIA_DARWIN_ARM64: " + message)


def _implementation_identity():
    from .hia_loaded_source import loaded_source_identity
    from .hia_verified_input_identity import INPUT_SOURCE_FILES
    names = ("hia_machine_aarch64_direct.py", "hia_machine_aarch64_elf.py",
        "hia_machine_aarch64_macho.py", "hia_program_aarch64_direct.py",
        "hia_program_aarch64_darwin.py", "object_symbols.py", "object_structure.py",
        "hia_default_native.py", *INPUT_SOURCE_FILES)
    return sha256(json.dumps(loaded_source_identity(__name__, names),
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def emit_program_aarch64_darwin(program, *, target, machine_plan=None,
                               foreign_buffer_exports=()):
    from .hia_program import VerifiedProgram, verify_program, _VERIFIED_ADMISSION
    from .hia_verified_input_identity import input_execution_scope
    from .hia_json_preflight_native import _CURRENT_CHECKER_IMAGE_OBSERVERS
    from .object_symbols import inspect_object_symbols
    if type(target) is not str or target not in TARGETS:
        _reject("explicit macOS 13 or iOS 16 arm64 target required")
    if machine_plan is not None or foreign_buffer_exports != ():
        _reject("machine plans and foreign-buffer wrappers are outside this profile")
    if not isinstance(program, VerifiedProgram) or program.structured_bytes is not None:
        _reject("immutable explicit primitive VerifiedProgram required")
    if _VERIFIED_ADMISSION.get() is not None:
        _reject("caller-owned admission callable is outside this source-bound profile")
    before = _implementation_identity()
    with input_execution_scope() as scope:
        def observe(manifest, source, schema, factory, selected, origin):
            scope.observe(manifest, source, schema, factory, selected)
        token = _CURRENT_CHECKER_IMAGE_OBSERVERS.set(
            (*_CURRENT_CHECKER_IMAGE_OBSERVERS.get(), observe))
        try:
            checked = verify_program(program)
            if checked.canonical_bytes != program.canonical_bytes or checked.input_sha256 != program.input_sha256:
                _reject("verified Core identity changed")
            document = checked.as_dict(); allowed = checked.scalar_entrypoints
            for function in document["functions"]:
                if function["name"] not in allowed:
                    continue
                if (len(function["params"]) > 8
                        or any(p["type"] not in set(WIDTHS) | {"bool"} for p in function["params"])
                        or len(function["returns"]) > 1
                        or any(t not in set(WIDTHS) | {"bool", "unit"} for t in function["returns"])):
                    _reject("public function is outside reviewed Apple register scalar ABI")
                if function["name"] in {"main", "start", "_start"}:
                    _reject("business export cannot replace the native application entry")
            emitter = _Emitter(document, allowed)
            text, sites = emitter.render_machine()
            calls = []
            for row in sites:
                if type(row["type"]) is not int or row["type"] != 283:
                    _reject("fresh lowerer call record lacks reviewed BL semantics")
                calls.append({"offset": row["offset"], "symbol": row["symbol"],
                              "kind": "branch26", "addend": row["addend"]})
            obj = write_macho_object(text, emitter.symbols, calls, platform=TARGETS[target])
            if len(obj) > MAX_ARTIFACT_BYTES:
                _reject("Mach-O exceeds retained 64 MiB artifact limit")
            exports = tuple(sorted(emitter.exports))
            inventory = inspect_object_symbols(obj, "MACHO64", CPU_TYPE_ARM64)
            if (inventory["defined"] != frozenset(exports) or not inventory["undefined"] <= IMPORTS):
                _reject("Mach-O public or runtime imports differ from the closed ABI")
            if _implementation_identity() != before:
                _reject("loaded verifier/emitter source changed")
            execution = json.dumps(scope.finish(), sort_keys=True,
                separators=(",", ":"), ensure_ascii=True).encode()
            return HIAProgramAArch64Machine(obj, text, sha256(obj).hexdigest(), checked.sha256,
                before, exports, PROFILE, target, checked.input_sha256, tuple(emitter.frames),
                input_execution_bytes=execution,
                source_identity_scope="declared-primitive-policy-apple-arm64-emitter-and-object-checkers.v1")
        finally:
            _CURRENT_CHECKER_IMAGE_OBSERVERS.reset(token)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
