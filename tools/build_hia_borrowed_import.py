"""Build the separately selected HIA single-borrow scalar-frame ELF filter."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.build_hia_primitive_import import BOOT, digest
from tools.generate_hia_core_json_cli import MAGIC, LIMIT
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

IMPORT = "hia-import-borrowed-elf"
MODULES = ("borrowed_import", "core_json_cli_packer")


def capture():
    return {m: (BOOT/(m+".hepta")).read_bytes() for m in MODULES}


def compile_importer(work, compiler, sources):
    original = compiler.read_bytes()
    front, _ = compile_stage(work,"borrowed-import",compiler,sources["borrowed_import"])
    payload = front.read_bytes()
    packer, _ = compile_stage(work,"packer",compiler,sources["core_json_cli_packer"])
    pack = packer.read_bytes()
    frame = struct.pack("<4Q", MAGIC, len(payload), len(original), 1) + payload + original
    if len(frame) > LIMIT:
        raise ValueError("import frame exceeds the existing size limit")
    output,_ = compile_stage(work,IMPORT,packer,frame)
    data = output.read_bytes()
    inspect_executable(data)
    if (not data.endswith(payload+original) or front.read_bytes()!=payload
            or compiler.read_bytes()!=original or packer.read_bytes()!=pack):
        raise ValueError("borrowed filter input identity changed")
    return data, {"borrowed_import":digest(payload), "core_json_cli_packer":digest(pack)}


def build(output, compiler, cold_report):
    original, cold = compiler.read_bytes(), cold_report.read_bytes()
    inventory = admit_cold_build(original,cold)
    sources = capture()
    for module, raw in sources.items():
        if inventory.get("examples/hia_bootstrap/"+module+".hepta") != digest(raw):
            raise ValueError("source is outside the qualified inventory")
    output.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        data, images = compile_importer(Path(directory), compiler, sources)
    if (capture()!=sources or current_sources()!=inventory or compiler.read_bytes()!=original
            or cold_report.read_bytes()!=cold):
        raise ValueError("inputs changed during build")
    report = {
        "schema":"hepta.hia.borrowed-import.v1", "compiler":digest(original), "cold":digest(cold),
        "target":"linux-x86_64", "sources":{k:digest(v) for k,v in sources.items()},
        "images":images, "executables":{IMPORT:inspect_executable(data)}, "input_revisions":[8,9],
        "signature":"(readbuf|mutbuf, up to six u8/u32/u64/usize/bool) -> u32",
        "arguments":"exactly one little-endian 64-bit word per trailing parameter",
        "output":"ET_REL with f0 readbuf, mutbuf, mutbuf -> u32", "trap":"UD2",
        "public_scalar_exports_added":False, "runtime_python_required":False,
        "production_activated":False, "safety_of_host_pointers_proved":False,
    }
    entry = output/IMPORT
    entry.write_bytes(data)
    if entry.read_bytes()!=data:
        raise ValueError("filter changed on write")
    entry.chmod(0o500)
    receipt = output/"manifest.json"
    receipt.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    return receipt


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("compiler","cold-report","output"):
        parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output,args.compiler,args.cold_report))
