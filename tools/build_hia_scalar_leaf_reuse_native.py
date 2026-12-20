"""Build the HIA-owned v3 ABI/reuse producer from matching current cold evidence.

The flat producer and syscall executable are emitted by that HIA compiler.
No predecessor cold report, Python application emitter or linker is used.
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

from hepta.hia_scalar_leaf_reuse_native import SOURCE_FILES, producer_manifest_value, _Selection
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

SOURCE = ROOT / "examples/hia_bootstrap/scalar_leaf_reuse_native.hepta"


def executable_source(source):
    marker = b"v8 scalar_leaf_reuse_native\n"
    if source.count(marker) != 1 or not source.split(b"\n", 1)[0].endswith(marker[:-1]):
        raise ValueError("native v3 leaf author source has an unexpected delivery header")
    return source.replace(marker, b"v8 selfhost_exec\n", 1)


def build(output: Path, compiler: Path, cold_report: Path) -> Path:
    compiler, cold_report, output = Path(compiler), Path(cold_report), Path(output)
    compiler_raw, cold_raw, source = compiler.read_bytes(), cold_report.read_bytes(), SOURCE.read_bytes()
    admitted = admit_cold_build(compiler_raw, cold_raw)
    if admitted.get(SOURCE.relative_to(ROOT).as_posix()) != sha256(source).hexdigest():
        raise ValueError("native v3 leaf source differs from the admitted current cold source")
    bindings = {name: admitted[name] for name in SOURCE_FILES}
    exec_source = executable_source(source)
    output.mkdir(mode=0o700)
    image, flat_receipt = compile_stage(output, "leaf-v3-producer-flat", compiler, source)
    executable, exec_receipt = compile_stage(output, "leaf-v3-producer-exec", compiler,
        exec_source, output_extension=".elf")
    image_raw, executable_raw = image.read_bytes(), executable.read_bytes()
    inspection = inspect_executable(executable_raw)

    def recheck():
        if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
                or SOURCE.read_bytes() != source or image.read_bytes() != image_raw
                or executable.read_bytes() != executable_raw or current_sources() != admitted):
            raise ValueError("native v3 leaf build source, compiler, cold report or output changed")

    recheck()
    executable.chmod(0o500)
    selection = producer_manifest_value(executable,
        compiler_sha256=sha256(compiler_raw).hexdigest(),
        image_sha256=sha256(image_raw).hexdigest(), source_sha256=bindings,
        cold_report_sha256=sha256(cold_raw).hexdigest())
    manifest_raw = (json.dumps(selection, sort_keys=True, indent=2) + "\n").encode()
    manifest = output / "producer-manifest.json"
    report = {"schema": "hepta.hia.native-scalar-leaf-producer-build.v3",
        "status": "BUILT_FROM_MATCHING_COLD_COMPILER",
        "producer_manifest_sha256": sha256(manifest_raw).hexdigest(),
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "cold_report_sha256": sha256(cold_raw).hexdigest(),
        "source_sha256": bindings, "executable_source_sha256": sha256(exec_source).hexdigest(),
        "image_sha256": sha256(image_raw).hexdigest(), "image_bytes": len(image_raw),
        "executable": inspection, "flat_compile_receipt": flat_receipt,
        "exec_compile_receipt": exec_receipt,
        "claims": {"native_instruction_and_elf_producer": True,
            "native_abi_and_operand_reuse_admission": True,
            "native_immediate_form_admission": True, "python_emitter_used": False,
            "python_register_allocator_used": False,
            "external_linker_used": False, "whole_compiler_soundness_proved": False,
            "payloads_require_independent_final_byte_proof": True, "mcp_profile_added": False}}
    with (output / "build.json").open("x") as stream:
        stream.write(json.dumps(report, sort_keys=True, indent=2) + "\n")
    recheck()
    with manifest.open("xb") as stream:
        stream.write(manifest_raw)
    recheck()
    _Selection(manifest, sha256(manifest_raw).hexdigest()).check()
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve()))


if __name__ == "__main__":
    main()
