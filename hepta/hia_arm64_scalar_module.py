"""Opt-in hosted scalar module object delivery for macOS/Android LP64.

Every public leaf remains a closed straight-line function; one actual object
contains all leaves and no imports/relocations. The old scalar profiles and
their selected MCP/Runtime owners remain unchanged. No device execution,
linking or backend-refinement proof is claimed by the emitter.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import tempfile

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_arm64_scalar import _ScalarA64, _package_source_snapshot, _require_hosted_selection, MacOSArm64ScalarRejected
from .hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import write_macho_object
from .hia_program import VerifiedProgram, verify_program

TARGETS = {"arm64-apple-macos13": ("macos", "MACHO64"),
           "aarch64-linux-android": ("android", "ELF64")}
MACOS_MODULE_PROFILE = "hepta.hia.program.macos-arm64-scalar-module-object-hosted.v1"
ANDROID_MODULE_PROFILE = "hepta.hia.program.android-arm64-scalar-module-object-hosted.v1"
MODULE_OBJECT_PROFILES = {"arm64-apple-macos13": MACOS_MODULE_PROFILE,
                          "aarch64-linux-android": ANDROID_MODULE_PROFILE}
CORE_SCHEMA = "hepta.hia.program.v8"
WIDTHS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64}
OPCODES = frozenset({"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "int.cast"})
MAX_FUNCTIONS = 8
MAX_OPERATIONS_PER_FUNCTION = 64
MAX_OBJECT_BYTES = 65536
_RESERVED = frozenset({"main", "start", "_start", "_init", "_fini", "__gmon_start__", "__cxa_finalize", "__dso_handle"})


class Arm64ScalarModuleRejected(ValueError):
    pass


def _need(ok, message):
    if not ok:
        raise Arm64ScalarModuleRejected("E_HIA_ARM64_SCALAR_MODULE: " + message)


def require_hosted_module_selection():
    try:
        _require_hosted_selection()
    except MacOSArm64ScalarRejected as error:
        raise Arm64ScalarModuleRejected("E_HIA_ARM64_SCALAR_MODULE: " +
            str(error).removeprefix("E_HIA_MACOS_ARM64_SCALAR: ")) from error


def _source_snapshot():
    require_hosted_module_selection()
    return _package_source_snapshot()


def module_profile(target):
    _need(type(target) is str and target in TARGETS, "explicit reviewed ARM64 module target required")
    _, fmt = TARGETS[target]
    return {"profile": MODULE_OBJECT_PROFILES[target],
            "target": target, "format": fmt, "producer": "hosted-python", "core_schemas": [CORE_SCHEMA],
            "scalar_types": sorted(WIDTHS), "opcodes": sorted(OPCODES), "functions": MAX_FUNCTIONS,
            "blocks": 1, "max_parameters": 6, "max_operations": MAX_OPERATIONS_PER_FUNCTION,
            "results": 1, "effects": [], "kind": "object", "limits_per_function": True,
            "exact_all_public_exports": True, "cast_modes": ["wrap"], "usize_width": 64,
            "permitted_imports": [], "relocations": 0, "publication": "new-path-only",
            "mcp_producer_available": False, "llvm_ir_used": False, "external_assembler_used": False,
            "external_linker_used": False, "fallback_used": False, "self_hosted": False,
            "backend_refinement_proved": False, "native_execution_established": False,
            "whole_native_delivery_qualified": False, "bionic_jni_or_app_delivery_qualified": False}


def _admit(program):
    _need(isinstance(program, VerifiedProgram) and program.structured_bytes is None,
          "immutable explicit primitive VerifiedProgram required")
    checked = verify_program(program)
    _need(checked.canonical_bytes == program.canonical_bytes and checked.input_sha256 == program.input_sha256,
          "reverified Core identity changed")
    document = checked.as_dict()
    functions = document["functions"]
    _need(document["schema"] == CORE_SCHEMA and 1 <= len(functions) <= MAX_FUNCTIONS,
          "bounded primitive v8 module required")
    _need(checked.scalar_entrypoints == frozenset(f["name"] for f in functions),
          "all functions must be exported; no hidden/private bodies")
    for f in functions:
        _need(f["name"] not in _RESERVED and not f["name"].startswith("__") and not f["effects"]
              and len(f["params"]) <= 6 and len(f["returns"]) == 1 and f["returns"][0] in WIDTHS
              and all(p["type"] in WIDTHS for p in f["params"]) and len(f["blocks"]) == 1,
              "outside the closed unsigned LP64 scalar ABI")
        b = f["blocks"][0]
        _need(b["id"] == f["entry"] and b["params"] == f["params"] and b["term"]["op"] == "ret"
              and len(b["term"]["values"]) == 1 and len(b["ops"]) <= MAX_OPERATIONS_PER_FUNCTION,
              "bounded independent straight-line function required")
        for op in b["ops"]:
            _need(op["op"] in OPCODES and len(op["out"]) == 1 and op["out"][0]["type"] in WIDTHS
                  and (op["op"] != "int.cast" or op["attrs"] == {"mode": "wrap"}),
                  "outside unsigned arithmetic or wrapping cast profile")
    return checked, functions


class _ModuleA64(_ScalarA64):
    def normalize(self, register, typ):
        # Both selected ABIs are LP64. Already normalized narrow values widen
        # by zero-extension; wrap casts simply normalize the destination width.
        super().normalize(register, "u64" if typ == "usize" else typ)


def _lower(function):
    block = function["blocks"][0]
    values = list(block["params"]) + [op["out"][0] for op in block["ops"]]
    slots = {value["name"]: 8 * (i + 1) for i, value in enumerate(values)}
    frame = (len(values) * 8 + 15) & -16
    code = _ModuleA64()
    code.word(0xa9bf7bfd)
    code.word(0x910003fd)
    if frame:
        code.word(0xd10003ff | (frame << 10))
    for index, p in enumerate(block["params"]):
        code.move(9, index)
        code.normalize(9, p["type"])
        code.store(slots[p["name"]], 9)
    for op in block["ops"]:
        output = op["out"][0]
        if op["op"] == "const":
            code.constant(9, op["attrs"]["value"])
        elif op["op"] == "int.cast":
            code.load(9, slots[op["args"][0]])
        else:
            code.load(9, slots[op["args"][0]])
            code.load(10, slots[op["args"][1]])
            opcode = {"int.add.wrap": 0xab000000, "int.sub.wrap": 0xeb000000, "int.mul.wrap": 0x9b007c00}[op["op"]]
            code.word(opcode | (10 << 16) | (9 << 5) | 9)
        code.normalize(9, output["type"])
        code.store(slots[output["name"]], 9)
    code.load(0, slots[block["term"]["values"][0]])
    code.normalize(0, function["returns"][0])
    code.word(0x910003bf)
    code.word(0xa8c17bfd)
    code.word(0xd65f03c0)
    return bytes(code.data), frame


def emit_arm64_scalar_module_object(program, *, target, native_selection=None):
    """Return the actual combined immutable object and its independent structure binding."""
    profile = module_profile(target)
    before = _source_snapshot()
    checked, functions = _admit(program)
    native_receipt = {}
    if native_selection is not None:
        from .hia_arm64_scalar_module_native import NativeArm64ScalarModuleSelection
        from .hia_arm64_scalar_module_flat_native import NativeArm64ScalarModuleFlatSelection
        _need(type(native_selection) in (NativeArm64ScalarModuleSelection, NativeArm64ScalarModuleFlatSelection),
              "exact explicit native module development selection required")
        obj, text, symbols, frames, native_receipt = native_selection.emit(checked, functions, target)
        flat = type(native_selection) is NativeArm64ScalarModuleFlatSelection
        profile = {**profile, "profile": profile["profile"].replace("-hosted.v1", "-native-flat-development.v1" if flat else "-native-development.v1"),
                   "producer": "native-hia-flat-development" if flat else "native-hia-development"}
    else:
        code, symbols, frames = bytearray(), [], {}
        for function in functions:
            text, frame = _lower(function)
            symbols.append({"name": function["name"], "offset": len(code), "size": len(text), "global": True})
            frames[function["name"]] = frame
            code.extend(text)
        text = bytes(code)
        obj = (write_macho_object(text, symbols, [], platform="macos")
               if target == "arm64-apple-macos13" else write_elf_object(text, symbols, []))
    _need(len(obj) <= MAX_OBJECT_BYTES, "combined object byte limit exceeded")
    actual_text, bound = bind_arm64_scalar_module_object(obj, tuple(row["name"] for row in symbols), target)
    _need(actual_text == text and all(bound["exports"][row["name"]]["offset"] == row["offset"]
          and bound["exports"][row["name"]]["size"] == row["size"] for row in symbols),
          "independent combined object layout differs from emission")
    _need(_source_snapshot() == before, "hosted source changed during emission")
    return obj, {"schema": "hepta.hia.arm64-scalar-module-object-build.v1", **profile,
                 "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                 "artifact_sha256": bound["object_sha256"], "artifact_bytes": len(obj),
                 "text_sha256": bound["text_sha256"], "text_bytes": len(text),
                 "exports": [f["name"] for f in functions], "object_binding": bound, "frame_bytes_by_export": frames,
                 "source_snapshot_sha256": before, "loaded_python_correspondence_proved": False, **native_receipt}


def build_arm64_scalar_module_object(document, output, *, target, native_selection=None):
    """Public create-only object route, with independent structure check before publication."""
    require_hosted_module_selection()
    if native_selection is None:
        obj, receipt = emit_arm64_scalar_module_object(verify_program(document), target=target)
    else:
        obj, receipt = emit_arm64_scalar_module_object(verify_program(document), target=target, native_selection=native_selection)
    dest = Path(output).absolute()
    _need(not dest.exists() and not dest.is_symlink(), "object output must be a new path")
    dest.parent.mkdir(parents=True, exist_ok=True)
    _need(dest.parent.resolve() == dest.parent, "object output parent must not traverse a symlink")
    with tempfile.TemporaryDirectory(prefix=".hia-arm64-module-", dir=dest.parent) as directory:
        stage = Path(directory) / "program.o"
        with stage.open("xb") as stream:
            stream.write(obj)
            stream.flush()
            os.fsync(stream.fileno())
        _need(_source_snapshot() == receipt["source_snapshot_sha256"], "hosted source changed before publication")
        if native_selection is not None:
            native_selection.check()
        published = False
        try:
            custody = publish_verified(stage, dest, obj)
            published = True
            _need(_source_snapshot() == receipt["source_snapshot_sha256"], "hosted source changed during publication")
            verify_published(stage, dest, obj)
            if native_selection is not None:
                native_selection.check()
        except BaseException:
            if published:
                withdraw_own_link(stage, dest)
            raise
    return {**receipt, "ok": True, "status": ("hosted_direct_arm64_scalar_module_object_published" if native_selection is None
                       else "native_development_arm64_scalar_module_object_published"),
            "output": str(dest), "publication_receipt": custody, "source_files_stable": True}
