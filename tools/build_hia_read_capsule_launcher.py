"""Cold-build the retained-read capsule authority and its native launcher.

This component binds the original fixed Linux transport to a freshly compiled
HIA authentication body. It does not manufacture the nineteen Worker roles,
an installed Worker, an install-v1 receipt or a selected release subject.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.generate_hia_read_capsule import SOURCE as AUTHORITY
from tools.hia_native_adapter_binding import elf_header
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

PACKER = "examples/hia_bootstrap/agent_read_launcher_packer.hepta"
MAGIC = b"HIARLK01"
PLATFORM_SIZE = 6192
PLATFORM_SHA256 = "3f0463c32d607c007e3367662f0f813df604bf95ae5dd3aadf1dfa90edf3f8b2"
HEADER_SIZE = 176
IMAGE_LIMIT = 1 << 20
SOURCE_FILES = (
    AUTHORITY, PACKER, "tools/generate_hia_read_capsule.py",
    "tools/build_hia_read_capsule_launcher.py", "tools/hia_native_adapter_binding.py",
    "tools/qualify_hia_selfhost_cli.py",
)


def digest(raw):
    return sha256(raw).hexdigest()


def verify_native_launcher(executable, authority):
    """Require the exact ELF, fixed transport bytes and native authority body."""
    if not isinstance(executable, bytes) or not isinstance(authority, bytes):
        raise ValueError("native launcher inputs must be captured bytes")
    size = HEADER_SIZE + PLATFORM_SIZE + len(authority)
    header = bytearray(elf_header())
    struct.pack_into("<2Q", header, 96, size, size)
    if (not authority or size > IMAGE_LIMIT or len(executable) != size
            or executable[:HEADER_SIZE] != header
            or digest(executable[HEADER_SIZE:HEADER_SIZE + PLATFORM_SIZE]) != PLATFORM_SHA256
            or executable[HEADER_SIZE + PLATFORM_SIZE:] != authority):
        raise ValueError("native launcher differs from its fixed transport or compiled authority")
    return inspect_executable(executable)


def write_new(path, raw, mode=0o400):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())


def build(output, compiler, cold_report):
    """Admit the current cold source contract before creating any output."""
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_raw, cold_raw)
    sources = {name: (ROOT / name).read_bytes() for name in SOURCE_FILES}
    if any(admitted.get(name) != digest(raw) for name, raw in sources.items()):
        raise ValueError("read capsule component differs from the actual cold source contract")
    if (not output.is_absolute() or output.resolve(strict=False) != output
            or not output.parent.is_dir() or output.exists()):
        raise ValueError("read capsule build requires a fresh canonical output directory")
    output.mkdir(mode=0o700)
    authority, authority_receipt = compile_stage(output, "read-capsule-authority", compiler, sources[AUTHORITY])
    packer, packer_receipt = compile_stage(output, "read-launcher-packer", compiler, sources[PACKER])
    image, packer_raw = authority.read_bytes(), packer.read_bytes()
    if (digest(image) != authority_receipt["produced_sha256"]
            or digest(packer_raw) != packer_receipt["produced_sha256"]
            or not 0 < len(image) <= IMAGE_LIMIT - HEADER_SIZE - PLATFORM_SIZE):
        raise ValueError("read capsule native compilation differs from its bounded receipt")
    packed, packing_receipt = compile_stage(
        output, "read-launcher-pack", packer, MAGIC + image, output_extension=".elf")
    executable = packed.read_bytes()
    if digest(executable) != packing_receipt["produced_sha256"]:
        raise ValueError("native read launcher differs from its native packing receipt")
    elf = verify_native_launcher(executable, image)
    if (current_sources() != admitted or compiler.read_bytes() != compiler_raw
            or cold_report.read_bytes() != cold_raw
            or any((ROOT / name).read_bytes() != raw for name, raw in sources.items())
            or authority.read_bytes() != image or packer.read_bytes() != packer_raw
            or packed.read_bytes() != executable):
        raise ValueError("read capsule build authority changed before publication")
    target = output / "hia-agent-read-launcher"
    write_new(target, executable, 0o500)
    report = {
        "schema": "hepta.hia.read-capsule-launcher-build.v1",
        "status": "NATIVE_READ_CAPSULE_LAUNCHER_BUILT",
        "compiler_sha256": digest(compiler_raw), "cold_report_sha256": digest(cold_raw),
        "source_sha256": {name: digest(raw) for name, raw in sources.items()},
        "platform_sha256": PLATFORM_SHA256, "authority_sha256": digest(image),
        "launcher_sha256": digest(executable), "launcher": str(target), "elf": elf,
        "compile_receipts": {"authority": authority_receipt, "packer": packer_receipt,
                             "packing": packing_receipt},
        "worker_role_payloads_built": False, "full_worker_installed": False,
        "native_worker_install_receipt_produced": False,
        "selected_release_lifecycle_qualified": False, "production_activated": False,
    }
    write_new(output / "build.json", (json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
    directory = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("output", "compiler", "cold-report"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.cold_report))


if __name__ == "__main__":
    main()
