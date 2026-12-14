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
from tools.hia_component_input_custody import capture_component_custody, verify_component_custody
from hepta.hia_scalar_leaf_native import (
    SOURCE_FILES as SELECTION_SOURCE_FILES, producer_manifest_value, _Selection)

COMPONENTS = {"producer": ("scalar_leaf_native", "leaf-producer"),
              "shared": ("scalar_leaf_shared", "leaf-linker")}
NATIVE_SOURCE_FILES = (
    "examples/hia_bootstrap/scalar_leaf_native.hepta",
    "examples/hia_bootstrap/scalar_leaf_shared.hepta",
    "examples/hia_bootstrap/selfhost.hepta",
)
AUTHORING_SOURCE_FILES = (
    "hepta/hia_scalar_leaf_protocol.py",
    "tools/generate_hia_scalar_leaf_native.py",
    "tools/hia_scalar_leaf_native_policy.py",
    "tools/generate_hia_scalar_leaf_shared.py",
    "tools/generate_hia_machine_encoding.py",
    "tools/generate_hia_selfhost.py",
    "tools/build_hia_scalar_leaf_native.py",
    "tools/hia_component_input_custody.py",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "hepta/hia_scalar_leaf_native.py",
    "hepta/hia_program_selfhost.py",
    "hepta/hia_json_preflight_native.py",
    "hepta/hia_scalar_leaf.py",
    "hepta/hia_program.py",
    "hepta/clang_capture.py",
    "hepta/object_symbols.py",
)
SOURCE_FILES = (*NATIVE_SOURCE_FILES, *AUTHORING_SOURCE_FILES)


def capture_sources(root, admitted):
    """Keep native cold subjects separate from captured development authors.

    A native source contract deliberately excludes Python. The component
    compiler consumes the HIA sources; these must match the admitted cold
    generation. The authoring inputs are captured and reread for this build,
    without promoting them into native runtime or cold dependencies.
    """
    inputs = {name: (Path(root) / name).read_bytes() for name in SOURCE_FILES}
    pins = {name: sha256(raw).hexdigest() for name, raw in inputs.items()}
    if any(admitted.get(name) != pins[name] for name in NATIVE_SOURCE_FILES):
        raise ValueError("native leaf sources differ from the admitted current cold source")
    return inputs, pins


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
    inputs, source_pins = capture_sources(ROOT, admitted)
    if current_sources() != admitted:
        raise ValueError("native leaf sources differ from the admitted current cold source")
    custody = capture_component_custody(compiler_raw, cold_raw, admitted, inputs, root=ROOT)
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
        verify_component_custody(custody, compiler_raw, cold_raw, admitted, inputs, root=ROOT)

    recheck()
    executable.chmod(0o500)
    value = {"schema": "hepta.hia.native-leaf-component-build.v1", "component": kind,
        "status": "BUILT_FROM_MATCHING_COLD_COMPILER",
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "cold_report_sha256": sha256(cold_raw).hexdigest(), "source_sha256": source_pins,
        "native_source_sha256": {name: source_pins[name] for name in NATIVE_SOURCE_FILES},
        "authoring_source_sha256": {name: source_pins[name] for name in AUTHORING_SOURCE_FILES},
        "component_input_custody": custody,
        "image_path": image.name, "image_sha256": sha256(image_raw).hexdigest(),
        "image_bytes": len(image_raw), "executable_path": executable.name,
        "executable_sha256": sha256(executable_raw).hexdigest(), "executable": inspection,
        "flat_compile_receipt": flat_receipt, "exec_compile_receipt": exec_receipt,
        "claims": {"native_component_emitted": True, "python_emitter_used": False,
            "external_linker_used": False, "payloads_require_independent_final_byte_proof": True,
            "agent_leaf_lifecycle_qualified": False, "whole_native_delivery_qualified": False}}
    # Keep the complete native component custody receipt separate from the
    # strictly shaped installed Agent selection. The latter binds its actual
    # Python reference consumer too; those captures do not become native cold
    # or runtime implementation dependencies.
    if kind == "producer":
        with (output / "component-build.json").open("x") as stream:
            stream.write(json.dumps(value, indent=2, sort_keys=True) + "\n")
        bindings = {name: source_pins[name] for name in SELECTION_SOURCE_FILES}
        selection = producer_manifest_value(executable,
            compiler_sha256=sha256(compiler_raw).hexdigest(),
            image_sha256=sha256(image_raw).hexdigest(),
            source_sha256=bindings, cold_report_sha256=sha256(cold_raw).hexdigest())
        manifest_raw = (json.dumps(selection, sort_keys=True, indent=2) + "\n").encode()
        report = {"schema": "hepta.hia.native-scalar-leaf-producer-build.v1",
            "status": "BUILT_FROM_MATCHING_COLD_COMPILER",
            "producer_manifest_sha256": sha256(manifest_raw).hexdigest(),
            "compiler_sha256": sha256(compiler_raw).hexdigest(),
            "cold_report_sha256": sha256(cold_raw).hexdigest(),
            "source_sha256": bindings,
            "executable_source_sha256": sha256(exec_source).hexdigest(),
            "image_sha256": sha256(image_raw).hexdigest(), "image_bytes": len(image_raw),
            "executable": inspection,
            "flat_compile_receipt": flat_receipt, "exec_compile_receipt": exec_receipt,
            "component_input_custody": custody,
            "claims": {"native_instruction_and_elf_producer": True,
                "python_emitter_used": False, "external_linker_used": False,
                "whole_compiler_soundness_proved": False,
                "payloads_require_independent_final_byte_proof": True,
                "mcp_profile_added": False}}
        with (output / "build.json").open("x") as stream:
            stream.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
        recheck()
        manifest = output / "producer-manifest.json"
        with manifest.open("xb") as stream:
            stream.write(manifest_raw)
        recheck()
        _Selection(manifest, sha256(manifest_raw).hexdigest()).check()
        recheck()
        return manifest
    manifest = output / "linker-manifest.json"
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
