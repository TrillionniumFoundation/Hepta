"""Explicit finite hosted borrowed-byte objects for macOS and Android arm64.

The current Core checker, direct A64 lowerer and borrowed-byte guards are reused.
This separate profile does not reinterpret either original scalar profile.
Synchronous caller pointer liveness and exclusive mutable access remain
obligations. Object publication is not native execution or formal proof.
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
from .hia_arm64_scalar import _source_snapshot
from .hia_machine_aarch64_elf import write_elf_object
from .hia_machine_aarch64_macho import CPU_TYPE_ARM64, write_macho_object
from .hia_native_aarch64_byte_abi import normalize_exports
from .hia_program import VerifiedProgram, verify_program
from .hia_program_aarch64_direct import _Emitter, _Function
from .object_symbols import inspect_object_symbols

TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")
PROFILES = {
    TARGETS[0]: "hepta.hia.program.macos-arm64-borrowed-bytes-object-hosted.v1",
    TARGETS[1]: "hepta.hia.program.android-arm64-borrowed-bytes-object-hosted.v1",
}
SCHEMA = "hepta.hia.program.v8"
SCALARS = frozenset({"u8", "u32", "u64", "usize", "bool"})
LOANS = frozenset({"readbuf", "mutbuf"})
TYPES = SCALARS | LOANS
OPCODES = frozenset({
    "const", "int.cast", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
    "compare.eq", "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge",
    "bool.not", "bool.and", "bool.or", "bit.and", "bit.or", "bit.xor", "bit.not",
    "select", "buffer.len", "buffer.load", "buffer.store", "buffer.swap", "loan.end",
})
MAX_EXTENT = 4096
MAX_WORDS = 6
MAX_LOANS = 2
MAX_BLOCKS = 16
MAX_OPERATIONS = 128
MAX_FRAME_BYTES = 4096
MAX_TEXT_BYTES = 65536
MAX_OBJECT_BYTES = 131072
_RESERVED = frozenset({"main", "start", "_start", "_init", "_fini", "abort"})


class Arm64BorrowedRejected(ValueError):
    """The exact input or selection is outside this separate bounded profile."""


def require(condition, message):
    if not condition:
        raise Arm64BorrowedRejected("E_HIA_ARM64_BORROWED: " + message)


def borrowed_object_profile(target):
    require(type(target) is str and target in TARGETS, "explicit supported OS target")
    return {
        "profile": PROFILES[target], "target": target, "producer": "hosted-python",
        "core_schemas": [SCHEMA], "functions": 1, "max_blocks": MAX_BLOCKS,
        "max_operations": MAX_OPERATIONS, "acyclic_control_flow": True,
        "scalar_types": sorted(SCALARS), "loan_types": sorted(LOANS),
        "opcodes": sorted(OPCODES), "results": ["u32"], "max_abi_words": MAX_WORDS,
        "max_borrowed_ranges": MAX_LOANS, "max_extent_bytes": MAX_EXTENT,
        "format": "MACHO64" if target == TARGETS[0] else "ELF64", "kind": "object",
        "foreign_buffer_exports": "one explicit immutable (function, extent) tuple",
        "return_encoding": "(ABI status << 32) | Core u32 result",
        "abi_status": {"ok": 0, "extent": 1, "null": 2, "address": 3, "mutable_alias": 4},
        "trap": "local A64 BRK; nonreturning fallback loop; no language exception recovery",
        "external_imports": [], "heap_allocation": False, "resource_escape": False,
        "recursive_calls": False, "machine_plan_supported": False,
        "native_helper_selections": "rejected", "publication": "new-path-only",
        "direct_machine_code": True, "external_assembler_used": False,
        "llvm_codegen_used": False, "external_linker_used": False, "fallback_used": False,
        "self_hosted": False, "mcp_producer_available": False,
        "default_profile_selected": False, "native_execution_established": False,
        "whole_native_delivery_qualified": False, "backend_refinement_proved": False,
        "source_identity_scope": "hosted-python-file-snapshot.v1",
        "caller_obligations": [
            "each nonempty pointer names a live correctly sized allocation during the call",
            "mutable ranges are exclusive; shared ranges are not concurrently mutated",
            "numeric guards do not establish pointer provenance or physical liveness",
        ],
    }


def _selection(target, machine_plan, foreign_buffer_exports):
    borrowed_object_profile(target)
    require(machine_plan is None, "machine plans are unsupported")
    # Includes the existing Core composition guard and every native manifest.
    _source_snapshot()
    require(type(foreign_buffer_exports) is tuple and len(foreign_buffer_exports) == 1,
            "one explicit immutable borrowed export is required")
    pair = foreign_buffer_exports[0]
    require(type(pair) is tuple and len(pair) == 2 and type(pair[0]) is str
            and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,191}", pair[0]) is not None
            and pair[0] not in _RESERVED and not pair[0].startswith("__hia_")
            and type(pair[1]) is int and 1 <= pair[1] <= MAX_EXTENT,
            "ordinary export name and finite positive extent are required")


def _checked(program, foreign_buffer_exports):
    require(type(program) is VerifiedProgram and program.structured_bytes is None,
            "immutable primitive VerifiedProgram required")
    checked = verify_program(program)
    require(checked.canonical_bytes == program.canonical_bytes
            and checked.input_sha256 == program.input_sha256, "Core identity changed")
    doc = checked.as_dict()
    require(doc["schema"] == SCHEMA and len(doc["functions"]) == 1
            and "exports" not in doc, "one primitive v8 function and no scalar export contract")
    fn = doc["functions"][0]
    require(fn["name"] == foreign_buffer_exports[0][0]
            and fn["returns"] == ["u32"], "exact borrowed function and one u32 result")
    loans = sum(p["type"] in LOANS for p in fn["params"])
    words = sum(2 if p["type"] in LOANS else 1 for p in fn["params"])
    require(1 <= loans <= MAX_LOANS and words <= MAX_WORDS
            and all(p["type"] in TYPES for p in fn["params"]),
            "bounded register-only scalar and borrowed arguments")
    require(set(fn["effects"]) <= {"read", "write", "trap"},
            "allocation and other resource effects are unsupported")
    require(1 <= len(fn["blocks"]) <= MAX_BLOCKS
            and sum(len(b["ops"]) for b in fn["blocks"]) <= MAX_OPERATIONS,
            "bounded Core blocks and operations")
    graph = {}
    for block in fn["blocks"]:
        require(all(p["type"] in TYPES for p in block["params"]), "bounded block types")
        for op in block["ops"]:
            require(op["op"] in OPCODES and all(p["type"] in TYPES for p in op["out"]),
                    "opcode or result type is outside the borrowed profile")
            if op["op"] == "int.cast":
                require(op["attrs"].get("mode") == "wrap", "only wrapping scalar casts")
        term = block["term"]
        require(term["op"] in {"ret", "jump", "branch"}, "unsupported terminator")
        graph[block["id"]] = ([] if term["op"] == "ret" else
            [term["target"]] if term["op"] == "jump" else
            [term["then"]["target"], term["else"]["target"]])
    seen, active = set(), set()

    def visit(name):
        require(name not in active, "cyclic control flow is unsupported")
        if name in seen:
            return
        active.add(name)
        for other in graph[name]:
            visit(other)
        active.remove(name)
        seen.add(name)

    for name in graph:
        visit(name)
    exports = normalize_exports(foreign_buffer_exports, checked)
    require(exports == foreign_buffer_exports, "exact current borrowed ABI export")
    return checked, fn


def _closed_text(document, fn, exports):
    """Resolve the closed call inventory inside one immutable public extent.

    Entry wrapper is first, followed by its one private Core body and local trap.
    No linker may rewrite a call. Existing Linux and scalar emitters are unchanged.
    """
    emitter = _Emitter(document, (), exports)
    emitter.wrapper(fn)
    _Function(emitter, fn, 0).render()
    require(emitter.frames and all(frame <= MAX_FRAME_BYTES for _, frame in emitter.frames),
            "bounded native frame")
    trap = len(emitter.c.data)
    emitter.c.label("borrowed_local_trap")
    emitter.c.ud2()
    emitter.c.jmp("borrowed_local_trap")
    text, relocations = emitter.c.finalize()
    symbols = {r["name"]: r["offset"] for r in emitter.symbols}
    body = emitter.function_symbol(fn["name"])
    require(set(symbols) == {fn["name"], body} and symbols[fn["name"]] == 0
            and len(relocations) == 2, "closed wrapper, Core body and failure call inventory")
    destinations = {body: symbols[body], "abort": trap}
    result, seen = bytearray(text), set()
    for row in relocations:
        require(type(row) is dict and set(row) == {"offset", "symbol", "type", "addend"}
                and type(row["offset"]) is int and row["offset"] % 4 == 0
                and 0 <= row["offset"] <= len(result) - 4 and row["offset"] not in seen
                and row["symbol"] in destinations and row["type"] == 283
                and type(row["addend"]) is int and row["addend"] == 0
                and result[row["offset"]:row["offset"] + 4] == b"\0\0\0\x94",
                "exact original A64 BL placeholder")
        delta = destinations[row["symbol"]] - row["offset"]
        require(delta % 4 == 0 and -(1 << 27) <= delta < (1 << 27),
                "bounded internal A64 call displacement")
        struct.pack_into("<I", result, row["offset"], 0x94000000 | ((delta >> 2) & 0x3ffffff))
        seen.add(row["offset"])
    require({r["symbol"] for r in relocations} == set(destinations)
            and 0 < len(result) <= MAX_TEXT_BYTES, "complete closed text")
    return bytes(result), tuple(emitter.frames)


@dataclass(frozen=True)
class Arm64BorrowedObject:
    object_bytes: bytes
    text_bytes: bytes
    core_sha256: str
    input_sha256: str
    source_snapshot_sha256: str
    exports: tuple[str, ...]
    foreign_buffer_exports: tuple[tuple[str, int], ...]
    function_frames: tuple[tuple[str, int], ...]
    target: str
    profile: str

    @property
    def sha256(self):
        return sha256(self.object_bytes).hexdigest()


def emit_arm64_borrowed_object(program, *, target, foreign_buffer_exports,
                              machine_plan=None):
    _selection(target, machine_plan, foreign_buffer_exports)
    before = _source_snapshot()
    checked, fn = _checked(program, foreign_buffer_exports)
    text, frames = _closed_text(checked.as_dict(), fn, foreign_buffer_exports)
    symbols = [{"name": fn["name"], "offset": 0, "size": len(text), "global": True}]
    mac = target == TARGETS[0]
    obj = (write_macho_object(text, symbols, [], platform="macos") if mac
           else write_elf_object(text, symbols, []))
    inventory = inspect_object_symbols(obj, "MACHO64" if mac else "ELF64",
                                       CPU_TYPE_ARM64 if mac else 183)
    require(len(obj) <= MAX_OBJECT_BYTES
            and inventory["defined"] == frozenset({fn["name"]})
            and not inventory["undefined"], "bounded object with one export and no imports")
    require(_source_snapshot() == before, "hosted source changed during emission")
    return Arm64BorrowedObject(obj, text, checked.sha256, checked.input_sha256,
        before, (fn["name"],), foreign_buffer_exports, frames, target, PROFILES[target])


def publish_arm64_borrowed_object(image, *, program, output):
    require(type(image) is Arm64BorrowedObject, "exact borrowed object identity")
    expected = emit_arm64_borrowed_object(program, target=image.target,
        foreign_buffer_exports=image.foreign_buffer_exports)
    require(image == expected, "reverified Core, target, source and object identity")
    destination = Path(os.path.abspath(output))
    require(not destination.exists() and not destination.is_symlink()
            and destination.parent.is_dir()
            and destination.parent.resolve() == destination.parent,
            "new output with an ordinary existing parent")
    with tempfile.TemporaryDirectory(prefix=".hia-arm64-borrowed-", dir=destination.parent) as temporary:
        stage = Path(temporary) / "program.o"
        with stage.open("xb") as stream:
            stream.write(image.object_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        require(_source_snapshot() == image.source_snapshot_sha256, "source changed before publication")
        published = False
        try:
            receipt = publish_verified(stage, destination, image.object_bytes)
            published = True
            require(_source_snapshot() == image.source_snapshot_sha256, "source changed during publication")
            verify_published(stage, destination, image.object_bytes)
        except BaseException:
            if published:
                withdraw_own_link(stage, destination)
            raise
    return {
        "schema": "hepta.hia.arm64-borrowed-object-build.v1", "ok": True,
        "status": "hosted_direct_borrowed_object_published", **borrowed_object_profile(image.target),
        "output": str(destination), "artifact_sha256": image.sha256,
        "artifact_bytes": len(image.object_bytes), "text_sha256": sha256(image.text_bytes).hexdigest(),
        "text_bytes": len(image.text_bytes), "core_sha256": image.core_sha256,
        "input_sha256": image.input_sha256, "source_snapshot_sha256": image.source_snapshot_sha256,
        "exports": list(image.exports), "foreign_buffer_exports": [list(x) for x in image.foreign_buffer_exports],
        "function_frames": dict(image.function_frames), "publication_receipt": receipt,
        "source_files_stable": True, "loaded_python_correspondence_proved": False,
    }


def build_arm64_borrowed_object(document, output, *, target, foreign_buffer_exports,
                               machine_plan=None):
    _selection(target, machine_plan, foreign_buffer_exports)
    program = verify_program(document)
    image = emit_arm64_borrowed_object(program, target=target,
        foreign_buffer_exports=foreign_buffer_exports, machine_plan=machine_plan)
    return publish_arm64_borrowed_object(image, program=program, output=output)
