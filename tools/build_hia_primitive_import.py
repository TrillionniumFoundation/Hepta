"""Build explicit, cold-qualified primitive readers without changing normal stdio.

JSON -> scalar ET_REL, optionally preceded by native v1/v2 assembly -> JSON.
The first filter only parses syntax. Only success of the second gives an ELF.
The build driver is hosted, both deployed filters are HIA with syscall glue.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.generate_hia_core_json_cli import MAGIC as JSON_MAGIC, LIMIT
from tools.generate_hia_native_filter import MAGIC as FILTER_MAGIC
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

MODULES = ("assembly_core_frontend", "native_filter_packer", "primitive_import", "core_json_cli_packer")
BOOT = ROOT / "examples/hia_bootstrap"
PARSE = "hia-assembly-to-json"
IMPORT = "hia-import-primitive-elf"


def digest(data):
    return sha256(data).hexdigest()


def capture():
    return {m: (BOOT / (m + ".hepta")).read_bytes() for m in MODULES}


def compile_pair(directory, compiler, sources):
    """Compile the two HIA packers and their HIA payloads. No object emulation."""
    original = compiler.read_bytes()
    images = {}
    for m in MODULES:
        image, _ = compile_stage(directory, m, compiler, sources[m])
        images[m] = image.read_bytes()
    front, importer = images["assembly_core_frontend"], images["primitive_import"]
    frames = {
        PARSE: ("native_filter_packer", struct.pack("<2Q", FILTER_MAGIC, len(front)) + front),
        IMPORT: ("core_json_cli_packer", struct.pack("<4Q", JSON_MAGIC, len(importer), len(original), 1)
                 + importer + original),
    }
    executables = {}
    for name, (packer, frame) in frames.items():
        if len(frame) > LIMIT:
            raise ValueError("unchanged one-MiB frame budget exceeded")
        image = directory / (packer + ".image.bin")
        if image.read_bytes() != images[packer]:
            raise ValueError("packer changed")
        out, _ = compile_stage(directory, name, image, frame)
        data = out.read_bytes()
        inspect_executable(data)
        suffix = front if name == PARSE else importer + original
        if not data.endswith(suffix):
            raise ValueError("packed HIA image mismatch")
        executables[name] = data
    if compiler.read_bytes() != original or any(
            (directory / (k + ".image.bin")).read_bytes() != v for k,v in images.items()):
        raise ValueError("build input image changed")
    return executables, {name:digest(raw) for name,raw in images.items()}


def build(output: Path, compiler: Path, cold_report: Path):
    original, cold = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(original, cold)
    sources = capture()
    for module, raw in sources.items():
        if admitted.get("examples/hia_bootstrap/" + module + ".hepta") != digest(raw):
            raise ValueError("primitive importer outside cold source inventory")
    output.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=output) as work:
        programs, images = compile_pair(Path(work), compiler, sources)
    if (compiler.read_bytes() != original or cold_report.read_bytes() != cold
            or capture() != sources or current_sources() != admitted):
        raise ValueError("source or cold input changed during primitive importer build")
    meta = {
        "schema": "hepta.hia.primitive-import-pair.v1",
        "target": "linux-x86_64", "compiler": digest(original), "cold": digest(cold),
        "sources": {key:digest(value) for key,value in sources.items()},
        "images": images, "executables": {k:inspect_executable(v) for k,v in programs.items()},
        "input_revisions": [1,3,4,5,6,7,8,9], "assembly_revisions": [6,7,8,9],
        "output": "scalar-elf-relocatable", "default_stdio_modified": False,
        "syntax_filter_verifies_semantics": False, "runtime_python_required": False,
        "whole_program_equivalence_proved": False,
    }
    for name, data in programs.items():
        (output / name).write_bytes(data)
        if (output / name).read_bytes() != data:
            raise ValueError("entry changed on write")
    for name in programs:
        (output / name).chmod(0o500)
    path = output / "manifest.json"
    path.write_text(json.dumps(meta, sort_keys=True, indent=2) + "\n")
    return path


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler","cold-report","output"):
        args.add_argument("--" + name, type=Path, required=True)
    inputs = args.parse_args()
    print(build(inputs.output, inputs.compiler, inputs.cold_report))


if __name__ == "__main__":
    main()
