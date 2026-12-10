"""Explicit pinned native HIA source compilation with borrowed-byte exports.

This adapter only serializes immutable byte requests, seals the admitted
executable, observes its process and returns its output. Function resolution,
Core verification, ABI guards, machine emission and shared linkage run in the
four embedded native HIA roles. No default selector or fallback is installed.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys

from .hia_json_preflight_native import _source_resource_path
from .hia_loaded_source import loaded_source_identity, register_loaded_module
from .hia_program_selfhost import _decode, _digest, _inspect_executable, _read
from .hia_scalar_reference_native import sealed_reference_bytes

SCHEMA = "hepta.hia.selfhost-borrowed-compiler.v1"
PROFILE = "hepta.hia.program.selfhost-borrowed-bytes-linux-x86_64.v1"
MAGIC = int.from_bytes(b"HIABABI1", "little")
DIAGNOSTIC = b"HIABER01"
CAPACITY = 1 << 20
COMPILER = {"bytes": 646696,
            "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
SOURCE_FILES = (
    "examples/hia_bootstrap/selfhost.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_projector.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_adapter.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_packer.hepta",
    "examples/hia_bootstrap/elf_shared_linker.hepta",
    "tools/hia_selfhost_borrowed_coordinator.S",
    "docs/HIA_SELFHOST_BORROWED_CONTAINER.json",
    "hepta/hia_selfhost_borrowed_native.py",
)


class BorrowedCompileRejected(ValueError):
    def __init__(self, message, *, stage=None, status=None):
        self.stage, self.status = stage, status
        super().__init__("E_HIA_SELFHOST_BORROWED: " + message)


def request_bytes(source, exports):
    """Serialize only; the native projector owns names, extents and admission."""
    if type(source) is not bytes or len(source) > CAPACITY or type(exports) is not tuple or len(exports) > 128:
        raise BorrowedCompileRejected("immutable bounded source bytes and export tuple required")
    records = []
    for pair in exports:
        if (type(pair) is not tuple or len(pair) != 2 or type(pair[0]) is not str
                or type(pair[1]) is not int or not 0 <= pair[1] < 1 << 64):
            raise BorrowedCompileRejected("export records require an ASCII name and an unsigned extent word")
        try:
            name = pair[0].encode("ascii")
        except UnicodeEncodeError as exc:
            raise BorrowedCompileRejected("export wire requires ASCII bytes") from exc
        if len(name) > 128:
            raise BorrowedCompileRejected("export name exceeds its fixed wire record")
        records.append(struct.pack("<2Q", pair[1], len(name)) + name.ljust(128, b"\0"))
    result = struct.pack("<4Q", MAGIC, 1, len(records), len(source)) + b"".join(records) + source
    if len(result) > CAPACITY:
        raise BorrowedCompileRejected("complete source and manifest exceed the unchanged byte input bound")
    return result


class NativeBorrowedCompiler:
    def __init__(self, manifest, expected_sha256):
        if sys.platform != "linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
            raise BorrowedCompileRejected("explicit Linux x86-64 compiler required")
        if not _digest(expected_sha256):
            raise BorrowedCompileRejected("exact lowercase manifest SHA256 required")
        captured = _read(manifest, 32768)
        if sha256(captured.raw).hexdigest() != expected_sha256:
            raise BorrowedCompileRejected("manifest differs from the explicit operator pin")
        value = _decode(captured.raw)
        fields = {"schema", "profile", "target", "executable_path", "executable_bytes", "executable_sha256",
                  "compiler", "sources", "components", "cold_report_sha256", "whole_native_delivery_qualified"}
        if (type(value) is not dict or set(value) != fields or value["schema"] != SCHEMA or value["profile"] != PROFILE
                or value["target"] != "x86_64-unknown-linux-gnu" or value["compiler"] != COMPILER
                or value["cold_report_sha256"] is not None or value["whole_native_delivery_qualified"] is not False):
            raise BorrowedCompileRejected("unrecognized separate component scope")
        name = value["executable_path"]
        if type(name) is not str or not name or name in {".", ".."} or Path(name).name != name or "\0" in name:
            raise BorrowedCompileRejected("executable must be one filename beside its selection manifest")
        if (type(value["executable_bytes"]) is not int or not 176 < value["executable_bytes"] <= CAPACITY
                or not _digest(value["executable_sha256"])):
            raise BorrowedCompileRejected("invalid native executable identity")
        executable = _read(captured.path.parent / name, CAPACITY)
        _inspect_executable(executable.raw)
        if (len(executable.raw) != value["executable_bytes"]
                or sha256(executable.raw).hexdigest() != value["executable_sha256"]):
            raise BorrowedCompileRejected("native executable differs from its admitted selection")
        if type(value["sources"]) is not dict or set(value["sources"]) != set(SOURCE_FILES):
            raise BorrowedCompileRejected("complete component source inventory required")
        sources = []
        for relative in SOURCE_FILES:
            observed = _read(_source_resource_path(relative), CAPACITY)
            if not _digest(value["sources"][relative]) or sha256(observed.raw).hexdigest() != value["sources"][relative]:
                raise BorrowedCompileRejected("component source differs: " + relative)
            sources.append(observed)
        roles = ("projector", "compiler", "adapter", "linker")
        components = value["components"]
        if type(components) is not dict or set(components) != set(roles):
            raise BorrowedCompileRejected("all four embedded HIA roles are required")
        total = 0
        for role in roles:
            row = components[role]
            if (type(row) is not dict or set(row) != {"bytes", "sha256"}
                    or type(row["bytes"]) is not int or not 0 < row["bytes"] <= CAPACITY or not _digest(row["sha256"])):
                raise BorrowedCompileRejected("invalid embedded role identity")
            total += row["bytes"]
        if components["compiler"] != COMPILER or not 176 < len(executable.raw) - total < 4096:
            raise BorrowedCompileRejected("retained native compiler or fixed container extent differs")
        offset = len(executable.raw) - total
        for role in roles:
            row = components[role]
            if sha256(executable.raw[offset:offset + row["bytes"]]).hexdigest() != row["sha256"]:
                raise BorrowedCompileRejected("embedded native role differs: " + role)
            offset += row["bytes"]
        metadata = _decode(next(item.raw for item, relative in zip(sources, SOURCE_FILES, strict=True)
                                if relative == "docs/HIA_SELFHOST_BORROWED_CONTAINER.json"))
        if (type(metadata) is not dict or metadata.get("schema") != "hepta.hia.selfhost-borrowed-container-author.v1"
                or metadata.get("roles") != list(roles) or metadata.get("image_and_container_limit") != CAPACITY
                or metadata.get("native_execution_claimed") is not False or metadata.get("whole_cold_qualified") is not False
                or metadata.get("adapter_source_sha256") != value["sources"]["tools/hia_selfhost_borrowed_coordinator.S"]
                or metadata.get("packer_source_sha256") != value["sources"]["examples/hia_bootstrap/selfhost_borrowed_packer.hepta"]):
            raise BorrowedCompileRejected("complete fixed transport source binding required")
        try:
            adapter = bytes.fromhex(metadata["adapter_hex"])
            holes = metadata["holes"]
        except (KeyError, TypeError, ValueError) as exc:
            raise BorrowedCompileRejected("invalid fixed transport declaration") from exc
        if (not 0 < len(adapter) < 4096 or len(adapter) + 176 + total != len(executable.raw)
                or type(holes) is not dict or set(holes) != set(roles)):
            raise BorrowedCompileRejected("fixed transport extent differs")
        expected_adapter = bytearray(adapter)
        preceding = 0
        for role in roles:
            hole = holes[role]
            if type(hole) is not int or not 1 <= hole <= len(adapter) - 4 or adapter[hole - 1:hole + 4] != b"\xe8" + bytes(4):
                raise BorrowedCompileRejected("fixed transport call site differs")
            struct.pack_into("<I", expected_adapter, hole, len(adapter) - hole - 4 + preceding)
            preceding += components[role]["bytes"]
        if executable.raw[176:176 + len(adapter)] != expected_adapter:
            raise BorrowedCompileRejected("fixed transport differs from the complete source-bound template")
        self._snapshots = (captured, executable, *sources)
        self._executable = executable.raw
        self.manifest_sha256 = expected_sha256
        self.executable_sha256 = value["executable_sha256"]
        self._adapter_sha256 = value["sources"]["hepta/hia_selfhost_borrowed_native.py"]
        self._check()

    def _check(self):
        actual = loaded_source_identity(__name__, ("hia_selfhost_borrowed_native.py",))
        if actual["hia_selfhost_borrowed_native.py"] != self._adapter_sha256:
            raise BorrowedCompileRejected("executed adapter source differs from its manifest")
        for previous in self._snapshots:
            observed = _read(previous.path, max(32768, len(previous.raw)))
            if observed.raw != previous.raw or observed.identity != previous.identity:
                raise BorrowedCompileRejected("admitted source, manifest or executable changed")

    def compile(self, source, exports):
        return self.compile_wire(request_bytes(source, exports))

    def compile_wire(self, wire):
        if type(wire) is not bytes or len(wire) > CAPACITY + 1:
            raise BorrowedCompileRejected("bounded immutable request bytes required")
        self._check()
        try:
            with sealed_reference_bytes(self._executable) as fd:
                observed = subprocess.run(["/proc/self/fd/" + str(fd)], input=wire, capture_output=True,
                    pass_fds=(fd,), env={"PATH": ""}, timeout=20)
        finally:
            self._check()
        if observed.returncode == 2 and not observed.stdout and len(observed.stderr) == 24 and observed.stderr[:8] == DIAGNOSTIC:
            stage, status = struct.unpack_from("<2Q", observed.stderr, 8)
            raise BorrowedCompileRejected("native stage refused the request", stage=stage, status=status)
        if (observed.returncode != 0 or observed.stderr or not 176 < len(observed.stdout) <= CAPACITY
                or observed.stdout[:7] != b"\x7fELF\x02\x01\x01"):
            raise BorrowedCompileRejected("native compiler did not return a complete bounded shared image")
        return observed.stdout


register_loaded_module(__name__)
