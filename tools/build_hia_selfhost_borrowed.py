"""Build a separate borrowed compiler using only real native component calls."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta.hia_selfhost_borrowed_native import COMPILER, PROFILE, SCHEMA, SOURCE_FILES
from tools.generate_hia_selfhost_borrowed_coordinator import MAGIC, METADATA, ROLES, elf_header
from tools.qualify_hia_selfhost import compile_stage, source_manifest

ROLE_SOURCES = {
    "projector": "examples/hia_bootstrap/selfhost_borrowed_projector.hepta",
    "adapter": "examples/hia_bootstrap/selfhost_borrowed_adapter.hepta",
    "linker": "examples/hia_bootstrap/elf_shared_linker.hepta",
    "packer": "examples/hia_bootstrap/selfhost_borrowed_packer.hepta",
}
EXTRA_INPUTS = (*SOURCE_FILES, "hepta/hia_selfhost_borrowed_native.py", "tools/build_hia_selfhost_borrowed.py",
    "tools/hia_selfhost_borrowed_policy.py", "tools/generate_hia_selfhost_borrowed.py",
    "tools/generate_hia_selfhost_borrowed_coordinator.py", "tools/generate_hia_selfhost_compact.py")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def expected_container(images, metadata):
    """Independent byte oracle only; the published product comes from HIA."""
    if (metadata.get("schema") != "hepta.hia.selfhost-borrowed-container-author.v1"
            or metadata.get("roles") != list(ROLES) or metadata.get("image_and_container_limit") != 1 << 20
            or metadata.get("native_execution_claimed") is not False or metadata.get("whole_cold_qualified") is not False):
        raise ValueError("unrecognized source-bound container authoring profile")
    adapter = bytes.fromhex(metadata["adapter_hex"])
    if not 0 < len(adapter) < 4096 or set(metadata["holes"]) != set(ROLES):
        raise ValueError("invalid exact fixed container")
    result = bytearray(elf_header() + adapter + b"".join(images[role] for role in ROLES))
    struct.pack_into("<2Q", result, 96, len(result), len(result))
    before = 0
    for role in ROLES:
        hole = metadata["holes"][role]
        if type(hole) is not int or not 1 <= hole <= len(adapter) - 4 or adapter[hole - 1:hole + 4] != b"\xe8" + bytes(4):
            raise ValueError("exact fixed call hole differs")
        struct.pack_into("<I", result, 176 + hole, len(adapter) - hole - 4 + before)
        before += len(images[role])
    return bytes(result)


def build(output, compiler):
    if not __debug__:
        raise ValueError("borrowed component build requires enabled assertions")
    output, compiler = Path(output).absolute(), Path(compiler).absolute()
    if output.exists():
        raise ValueError("create-only borrowed build directory required")
    compiler_raw = compiler.read_bytes()
    if pin(compiler_raw) != COMPILER:
        raise ValueError("explicit retained private-workspace compiler identity required")
    source_pins = {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCE_FILES}
    captured = {**source_manifest(), **{name: sha256((ROOT / name).read_bytes()).hexdigest() for name in EXTRA_INPUTS}}
    metadata = json.loads((ROOT / METADATA).read_bytes())
    if (metadata["adapter_source_sha256"] != source_pins["tools/hia_selfhost_borrowed_coordinator.S"]
            or metadata["packer_source_sha256"] != source_pins[ROLE_SOURCES["packer"]]):
        raise ValueError("complete container source binding differs")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.selfhost-borrowed-component-build.v1", "passed": False,
        "profile": PROFILE, "compiler": COMPILER, "source_manifest": captured, "stages": [],
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        "default_profile_changed": False, "compiler_capacity_increased": False}
    images = {"compiler": compiler_raw}
    artifacts = {}

    def unchanged():
        if compiler.read_bytes() != compiler_raw or any(sha256((ROOT / name).read_bytes()).hexdigest() != digest for name, digest in captured.items()):
            raise ValueError("actual borrowed build input changed")
        if any(path.read_bytes() != raw for path, raw in artifacts.items()):
            raise ValueError("actual borrowed build artifact changed")

    def save():
        (output / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    save()
    try:
        paths = {}
        for role, relative in ROLE_SOURCES.items():
            unchanged()
            image, receipt = compile_stage(output, role, compiler, (ROOT / relative).read_bytes(), workspace_fill=0xa5)
            raw = image.read_bytes()
            artifacts[image] = raw
            paths[role] = image
            images[role] = raw
            report["stages"].append({"role": role, "source": relative, "image": pin(raw), "native_compile_receipt": receipt})
            unchanged()
            save()
        wire = struct.pack("<8Q", MAGIC, 1, 4, 0, *[len(images[role]) for role in ROLES]) + b"".join(images[role] for role in ROLES)
        expected = expected_container(images, metadata)
        image, receipt = compile_stage(output, "coordinator", paths["packer"], wire, output_extension=".elf")
        raw = image.read_bytes()
        if raw != expected or len(raw) > 1 << 20:
            raise ValueError("actual HIA-packed coordinator differs from its complete byte oracle")
        image.chmod(0o700)
        artifacts[image] = raw
        manifest = {"schema": SCHEMA, "profile": PROFILE, "target": "x86_64-unknown-linux-gnu",
            "executable_path": image.name, "executable_bytes": len(raw), "executable_sha256": sha256(raw).hexdigest(),
            "compiler": COMPILER, "sources": source_pins,
            "components": {role: pin(images[role]) for role in ROLES},
            "cold_report_sha256": None, "whole_native_delivery_qualified": False}
        manifest_path = output / "manifest.json"
        manifest_raw = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
        with manifest_path.open("xb") as stream:
            stream.write(manifest_raw)
        artifacts[manifest_path] = manifest_raw
        unchanged()
        report.update(passed=True, manifest=manifest, manifest_sha256=sha256(manifest_raw).hexdigest(),
            coordinator=pin(raw), coordinator_native_receipt=receipt, source_inputs_unchanged=True,
            complete_native_container_matches_independent_oracle=True)
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save()
    return manifest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output, args.compiler))


if __name__ == "__main__":
    main()
