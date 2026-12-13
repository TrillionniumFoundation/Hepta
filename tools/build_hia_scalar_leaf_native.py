"""Build the native leaf components only from matching current cold evidence.

This development driver owns file custody and receipts. The admitted HIA
compiler produces the flat and syscall-only executable images. It contains no
leaf instruction encoder, external linker invocation or Agent execution path.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

COMPONENTS = {"producer": ("scalar_leaf_native", "leaf-producer"),
              "shared": ("scalar_leaf_shared", "leaf-linker")}
SOURCE_FILES = (
    "hepta/hia_scalar_leaf_protocol.py",
    "examples/hia_bootstrap/scalar_leaf_native.hepta",
    "examples/hia_bootstrap/scalar_leaf_shared.hepta",
    "tools/generate_hia_scalar_leaf_native.py",
    "tools/hia_scalar_leaf_native_policy.py",
    "tools/generate_hia_scalar_leaf_shared.py",
    "tools/generate_hia_machine_encoding.py",
    "tools/generate_hia_selfhost.py",
    "tools/build_hia_scalar_leaf_native.py",
)


def executable_source(source, module="scalar_leaf_native"):
    header, separator, body = source.partition(b"\n")
    expected = b"hia-asm.v1 hepta.hia.program.v8 " + module.encode("ascii")
    if header != expected or not separator or module not in {row[0] for row in COMPONENTS.values()}:
        raise ValueError("native leaf author source has an unexpected delivery header")
    return b"hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n" + body


def build(output: Path, compiler: Path, cold_report: Path, *, kind="producer") -> Path:
    if kind not in COMPONENTS:
        raise ValueError("one explicit native leaf component is required")
    output, compiler, cold_report = Path(output), Path(compiler), Path(cold_report)
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_raw, cold_raw)
    inputs = {name: (ROOT / name).read_bytes() for name in SOURCE_FILES}
    source_pins = {name: sha256(raw).hexdigest() for name, raw in inputs.items()}
    if any(admitted.get(name) != pin for name, pin in source_pins.items()) or current_sources() != admitted:
        raise ValueError("native leaf sources differ from the admitted current cold source")
    module, label = COMPONENTS[kind]
    source = inputs["examples/hia_bootstrap/" + module + ".hepta"]
    exec_source = executable_source(source, module)
    output.mkdir(mode=0o700)
    image, flat_receipt = compile_stage(output, label + "-flat", compiler, source)
    executable, exec_receipt = compile_stage(output, label + "-exec", compiler, exec_source,
                                             output_extension=".elf")
    image_raw, executable_raw = image.read_bytes(), executable.read_bytes()
    inspection = inspect_executable(executable_raw)

    def recheck():
        if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
                or image.read_bytes() != image_raw or executable.read_bytes() != executable_raw
                or any((ROOT / name).read_bytes() != data for name, data in inputs.items())
                or current_sources() != admitted):
            raise ValueError("native leaf build input or output changed")

    recheck()
    executable.chmod(0o500)
    value = {"schema": "hepta.hia.native-leaf-component-build.v1", "component": kind,
        "status": "BUILT_FROM_MATCHING_COLD_COMPILER",
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "cold_report_sha256": sha256(cold_raw).hexdigest(), "source_sha256": source_pins,
        "image_path": image.name, "image_sha256": sha256(image_raw).hexdigest(),
        "image_bytes": len(image_raw), "executable_path": executable.name,
        "executable_sha256": sha256(executable_raw).hexdigest(), "executable": inspection,
        "flat_compile_receipt": flat_receipt, "exec_compile_receipt": exec_receipt,
        "claims": {"native_component_emitted": True, "python_emitter_used": False,
            "external_linker_used": False, "payloads_require_independent_final_byte_proof": True,
            "agent_leaf_lifecycle_qualified": False, "whole_native_delivery_qualified": False}}
    manifest = output / ("producer-manifest.json" if kind == "producer" else "linker-manifest.json")
    with manifest.open("x") as stream:
        stream.write(json.dumps(value, indent=2, sort_keys=True) + "\n")
    recheck()
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--kind", choices=COMPONENTS, default="producer")
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(), kind=args.kind))


if __name__ == "__main__":
    main()
