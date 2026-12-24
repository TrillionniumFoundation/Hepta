"""Opt-in hosted direct Microsoft x64 scalar leaf COFF object producer.

This finite profile never invokes a compiler, assembler or linker. It is a
separate API, not a default backend, installed worker or Windows PE producer.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import struct
import tempfile

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_program import verify_program
from .object_symbols import inspect_object_symbols

TARGET = "x86_64-pc-windows-msvc"
PROFILE = "hepta.hia.program.windows-x64-coff-scalar-leaf-hosted.v1"
CORE_SCHEMA = "hepta.hia.program.v8"
OPCODES = frozenset({"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap"})
MAX_OPERATIONS = 3
MAX_SOURCE_BYTES = 128 * 1024
MAX_TEXT_BYTES = 64
MAX_OBJECT_BYTES = 512
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")
_RESERVED = {"main", "start", "_start", "WinMain", "wWinMain", "DllMain",
             "mainCRTStartup", "WinMainCRTStartup", "_DllMainCRTStartup"}


class WindowsX64ScalarRejected(ValueError):
    pass


def _require(condition, why):
    if not condition:
        raise WindowsX64ScalarRejected("E_HIA_WINDOWS_X64_SCALAR: " + why)


def windows_x64_scalar_object_profile():
    return {
        "profile": PROFILE, "target": TARGET, "format": "COFF", "isa": "x86-64",
        "abi": "Microsoft x64 integer register leaf", "producer": "hosted-python",
        "core_schemas": [CORE_SCHEMA], "kind": "object", "functions": 1, "blocks": 1,
        "scalar_types": ["u64"], "max_parameters": 4, "max_operations": MAX_OPERATIONS,
        "opcodes": sorted(OPCODES), "results": 1, "effects": [], "permitted_imports": [],
        "stack_frame_bytes": 0, "native_helper_selections": "rejected",
        "publication": "new-path-only", "external_assembler_used": False,
        "llvm_ir_used": False, "external_linker_used": False, "self_hosted": False,
        "mcp_producer_available": False, "native_windows_execution_established": False,
        "final_image_qualified": False, "whole_native_delivery_qualified": False,
    }


def _source_snapshot():
    # Refuse every existing native selection rather than silently falling back.
    from .hia_native_helpers import native_helpers_identity
    from .hia_arm64_scalar import _package_source_snapshot
    selected = [key for key, value in os.environ.items()
                if key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") and value]
    _require(not selected and not native_helpers_identity(),
             "hosted COFF profile refuses selected native helpers")
    return _package_source_snapshot()


def _admit(source):
    _require(type(source) is bytes and 0 < len(source) <= MAX_SOURCE_BYTES,
             "bounded immutable Core JSON bytes required")
    checked = verify_program(source)
    doc = checked.as_dict()
    _require(checked.structured_bytes is None and doc["schema"] == CORE_SCHEMA
             and len(doc["functions"]) == 1, "one primitive v8 function required")
    function = doc["functions"][0]
    name = function["name"]
    _require(_NAME.fullmatch(name) is not None and name not in _RESERVED
             and not name.startswith("__") and checked.scalar_entrypoints == frozenset({name}),
             "one ordinary public C-compatible function identity required")
    _require(not function["effects"] and len(function["params"]) <= 4
             and all(p["type"] == "u64" for p in function["params"])
             and function["returns"] == ["u64"] and len(function["blocks"]) == 1,
             "effect-free register-only u64 leaf required")
    block = function["blocks"][0]
    _require(block["id"] == function["entry"] and block["params"] == function["params"]
             and block["term"]["op"] == "ret" and len(block["term"]["values"]) == 1
             and len(block["ops"]) <= MAX_OPERATIONS, "bounded straight-line leaf required")
    _require(all(op["op"] in OPCODES and len(op["out"]) == 1
                 and op["out"][0]["type"] == "u64" for op in block["ops"]),
             "operation is outside the closed wrapping arithmetic profile")
    return checked, function, block


def _regreg(opcode, dst, src, *, imul=False):
    # All selected registers are Microsoft x64 volatile GPRs. No memory operand.
    if imul:
        reg, rm = dst, src
    else:
        reg, rm = src, dst
    rex = 0x48 | ((reg >> 3) << 2) | (rm >> 3)
    return bytes((rex,)) + opcode + bytes((0xc0 | ((reg & 7) << 3) | (rm & 7),))


def _lower(block):
    # RCX, RDX, R8, R9 are the four Win64 integer argument registers.
    regs = {p["name"]: register for p, register in zip(block["params"], (1, 2, 8, 9))}
    code = bytearray()
    for op, dst in zip(block["ops"], (0, 10, 11)):
        name = op["op"]
        if name == "const":
            code.extend(bytes((0x48 | (dst >> 3), 0xb8 | (dst & 7))))
            code.extend(struct.pack("<Q", op["attrs"]["value"]))
        else:
            left, right = (regs[a] for a in op["args"])
            code.extend(_regreg(b"\x89", dst, left))
            if name == "int.mul.wrap":
                code.extend(_regreg(b"\x0f\xaf", dst, right, imul=True))
            else:
                code.extend(_regreg(b"\x01" if name == "int.add.wrap" else b"\x29", dst, right))
        regs[op["out"][0]["name"]] = dst
    result = regs[block["term"]["values"][0]]
    if result != 0:
        code.extend(_regreg(b"\x89", 0, result))
    code.append(0xc3)  # RET; no frame, nonvolatile saves, calls or unwind actions.
    _require(0 < len(code) <= MAX_TEXT_BYTES, "text extent exceeds profile")
    return bytes(code)


def _coff(text, export):
    # Deterministic ordinary AMD64 COFF, no optional PE header or relocations.
    raw_name = export.encode("ascii")
    name = raw_name.ljust(8, b"\0") if len(raw_name) <= 8 else struct.pack("<II", 0, 4)
    strings = b"" if len(raw_name) <= 8 else raw_name + b"\0"
    raw_at = 60
    symbols_at = (raw_at + len(text) + 3) & -4
    header = struct.pack("<HHIIIHH", 0x8664, 1, 0, symbols_at, 1, 0, 0)
    section = struct.pack("<8sIIIIIIHHI", b".text\0\0\0", 0, 0, len(text),
                          raw_at, 0, 0, 0, 0, 0x60500020)
    symbol = struct.pack("<8sIhHBB", name, 0, 1, 0x20, 2, 0)
    return (header + section + text + bytes(symbols_at - raw_at - len(text))
            + symbol + struct.pack("<I", 4 + len(strings)) + strings)


@dataclass(frozen=True)
class WindowsX64ScalarObject:
    object_bytes: bytes
    text_bytes: bytes
    core_sha256: str
    source_sha256: str
    source_snapshot_sha256: str
    export: str


def emit_windows_x64_scalar_object(source, *, target=TARGET):
    _require(type(target) is str and target == TARGET, "exact Windows MSVC x64 target required")
    before = _source_snapshot()
    checked, function, block = _admit(source)
    text = _lower(block)
    export = function["name"]
    obj = _coff(text, export)
    _require(len(obj) <= MAX_OBJECT_BYTES, "object extent exceeds profile")
    inventory = inspect_object_symbols(obj, "COFF", 0x8664)
    _require(inventory["defined"] == frozenset({export}) and not inventory["undefined"],
             "object export/import inventory differs")
    _require(_source_snapshot() == before, "hosted source changed during emission")
    return WindowsX64ScalarObject(obj, text, checked.sha256, sha256(source).hexdigest(), before, export)


def build_windows_x64_scalar_object(source, output, *, target=TARGET, timeout_ms=15000):
    """Publish only a new object with an independent supplied-byte proof."""
    from .hia_windows_x64_scalar_validation import validate_windows_x64_scalar_object
    image = emit_windows_x64_scalar_object(source, target=target)
    proof = validate_windows_x64_scalar_object(source, image.object_bytes, target=target,
                                                 timeout_ms=timeout_ms)
    _require(proof["ok"], "independent supplied-object validation did not establish the profile")
    _require(proof["core_sha256"] == image.core_sha256
             and proof["input_sha256"] == image.source_sha256
             and proof["object_sha256"] == sha256(image.object_bytes).hexdigest(),
             "independent receipt does not bind exact source/object")
    destination = Path(output).absolute()
    _require(not destination.exists() and not destination.is_symlink(), "object output must be new")
    _require(destination.parent.is_dir() and destination.parent.resolve() == destination.parent,
             "pre-existing ordinary output parent required")
    with tempfile.TemporaryDirectory(prefix=".hia-windows-x64-scalar-", dir=destination.parent) as tmp:
        stage = Path(tmp) / "program.obj"
        with stage.open("xb") as stream:
            stream.write(image.object_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        _require(_source_snapshot() == image.source_snapshot_sha256, "hosted source changed before publication")
        published = False
        try:
            receipt = publish_verified(stage, destination, image.object_bytes)
            published = True
            _require(_source_snapshot() == image.source_snapshot_sha256, "hosted source changed during publication")
            verify_published(stage, destination, image.object_bytes)
        except BaseException:
            if published:
                withdraw_own_link(stage, destination)
            raise
    return {**windows_x64_scalar_object_profile(), "ok": True,
            "status": "hosted_direct_coff_object_smt_validated_not_executed",
            "output": str(destination), "artifact_sha256": sha256(image.object_bytes).hexdigest(),
            "artifact_bytes": len(image.object_bytes), "text_sha256": sha256(image.text_bytes).hexdigest(),
            "text_bytes": len(image.text_bytes), "core_sha256": image.core_sha256,
            "input_sha256": image.source_sha256, "source_snapshot_sha256": image.source_snapshot_sha256,
            "exports": [image.export], "publication_receipt": receipt, "validation": proof}
