"""Explicit hosted Core-to-Win64 scalar COFF emission, with no external codegen.

The finite domain is shared with the macOS/Android scalar object producers.
The machine lowering is separate: Microsoft x64 has four register parameters,
stack parameters after the caller's shadow space, and mandatory unwind data
for this framed function. This API returns immutable bytes; it does not grant
native publication, executable loading, MCP selection or selfhosting authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from .hia_arm64_scalar import (
    CORE_SCHEMA, WIDTHS, OPCODES, MAX_PARAMS, MAX_OPERATIONS, MAX_OBJECT_BYTES,
    MacOSArm64ScalarRejected, _checked_scalar, _source_snapshot,
)
from .hia_machine_x64 import Code
from .hia_machine_x64_coff import AMD64, scalar_unwind_info, write_scalar_coff
from .hia_windows_x64_scalar_verify import (
    SCHEMA as VALIDATION_SCHEMA, WindowsX64ScalarVerification,
    WindowsX64VerificationRejected, verify_windows_x64_scalar_object,
)
from .object_symbols import inspect_object_symbols

TARGET = "x86_64-pc-windows-msvc"
PROFILE = "hepta.hia.program.windows-x64-scalar-object-hosted.v1"
_ARG_REGISTERS = ("rcx", "rdx", "r8", "r9")


class WindowsX64ScalarRejected(ValueError):
    """The request is outside the explicit hosted Windows scalar object profile."""


def _reject(message):
    raise WindowsX64ScalarRejected("E_HIA_WINDOWS_X64_SCALAR: " + message)


def _shared(function, *args):
    try:
        return function(*args)
    except MacOSArm64ScalarRejected as error:
        message = str(error).removeprefix("E_HIA_MACOS_ARM64_SCALAR: ")
        raise WindowsX64ScalarRejected("E_HIA_WINDOWS_X64_SCALAR: " + message) from error


def windows_x64_scalar_object_profile():
    """Detached scope discovery; native observations never become capabilities."""
    return {
        "profile": PROFILE, "target": TARGET, "producer": "hosted-python",
        "core_schemas": [CORE_SCHEMA], "scalar_types": sorted(WIDTHS),
        "opcodes": sorted(OPCODES), "functions": 1, "blocks": 1,
        "max_parameters": MAX_PARAMS, "max_operations": MAX_OPERATIONS,
        "results": 1, "effects": [], "kind": "object", "format": "COFF",
        "machine": AMD64, "relocations": 3, "unwind_version": 1,
        "publication": "immutable-in-memory-only",
        "native_helper_selections": "rejected",
        "machine_plan_supported": False, "foreign_buffer_exports_supported": False,
        "llvm_ir_used": False, "external_assembler_used": False,
        "external_linker_used": False, "fallback_used": False,
        "self_hosted": False, "mcp_producer_available": False,
        "backend_refinement_proved": False, "native_execution_established": False,
        "whole_native_delivery_qualified": False,
        "source_identity_scope": "hosted-python-file-snapshot.v1",
        "translation_validation": VALIDATION_SCHEMA,
        "abi_scope": "unsigned scalars, four register and at most two stack arguments; no calls or FP/SIMD",
    }


@dataclass(frozen=True)
class WindowsX64ScalarObject:
    object_bytes: bytes
    text_bytes: bytes
    unwind_bytes: bytes
    core_sha256: str
    input_sha256: str
    source_snapshot_sha256: str
    exports: tuple[str, ...]
    frame_bytes: int
    verification: WindowsX64ScalarVerification
    profile: str = PROFILE
    target: str = TARGET

    @property
    def sha256(self):
        return sha256(self.object_bytes).hexdigest()


def _normalize(code, register, typ):
    width = WIDTHS[typ]
    if width < 64:
        code.shift_imm("shl", register, 64 - width)
        code.shift_imm("shr", register, 64 - width)


def _lower_checked_scalar(function, block):
    values = list(block["params"]) + [operation["out"][0] for operation in block["ops"]]
    slots = {value["name"]: 8 * index for index, value in enumerate(values)}
    # The incoming return address leaves RSP == 8 (mod 16). Allocate enough
    # slots and restore 16-byte alignment throughout the ordinary function body.
    frame = ((8 * len(values) + 8 + 15) & -16) - 8
    code = Code()
    code.alu_imm("sub", "rsp", frame)
    for index, parameter in enumerate(block["params"]):
        if index < 4:
            code.mov_rr("rax", _ARG_REGISTERS[index])
        else:
            # Before our allocation: return address, 32-byte shadow store,
            # then argument five and six. Reading uses the adjusted RSP.
            code.load("rax", "rsp", frame + 40 + 8 * (index - 4))
        _normalize(code, "rax", parameter["type"])
        code.store("rsp", slots[parameter["name"]], "rax")
    for operation in block["ops"]:
        result = operation["out"][0]
        if operation["op"] == "const":
            code.mov_imm("rax", operation["attrs"]["value"])
        else:
            code.load("rax", "rsp", slots[operation["args"][0]])
            code.load("r10", "rsp", slots[operation["args"][1]])
            operation_method = {"int.add.wrap": code.add, "int.sub.wrap": code.sub,
                                "int.mul.wrap": code.imul}[operation["op"]]
            operation_method("rax", "r10")
        _normalize(code, "rax", result["type"])
        code.store("rsp", slots[result["name"]], "rax")
    code.load("rax", "rsp", slots[block["term"]["values"][0]])
    _normalize(code, "rax", function["returns"][0])
    code.alu_imm("add", "rsp", frame)
    code.ret()
    text, relocations = code.finalize()
    if relocations:
        _reject("the scalar lowering must not emit code relocations")
    return text, frame


def emit_windows_x64_scalar_object(program, *, target=TARGET, machine_plan=None,
                                   foreign_buffer_exports=()):
    """Reverify immutable current Core and directly return one Win64 COFF object."""
    if type(target) is not str or target != TARGET:
        _reject("only the explicit Windows x64 scalar object target is supported")
    if machine_plan is not None or foreign_buffer_exports != ():
        _reject("machine plans and foreign-buffer public exports are unsupported")
    before = _shared(_source_snapshot)
    checked, function, block = _shared(_checked_scalar, program)
    text, frame = _lower_checked_scalar(function, block)
    symbol = function["name"]
    obj = write_scalar_coff(text, symbol, frame)
    if len(obj) > MAX_OBJECT_BYTES:
        _reject("Windows scalar object exceeds its byte budget")
    inventory = inspect_object_symbols(obj, "COFF", AMD64)
    if inventory["defined"] != frozenset({symbol}) or inventory["undefined"]:
        _reject("object export/import inventory differs from the scalar contract")
    try:
        verification = verify_windows_x64_scalar_object(checked, obj)
    except WindowsX64VerificationRejected as error:
        _reject("independent translation validation refused actual object bytes: " + str(error))
    if _shared(_source_snapshot) != before:
        _reject("hosted source snapshot changed during emission")
    return WindowsX64ScalarObject(obj, text, scalar_unwind_info(frame), checked.sha256,
                                 checked.input_sha256, before, (symbol,), frame, verification)
