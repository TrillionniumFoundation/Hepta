"""Build the explicit HIA-owned v1 scalar leaf producer from fresh cold evidence.

The host binds files and selects the established selfhost_exec delivery header.
The selected HIA compiler emits both image and executable bytes.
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

from hepta.hia_scalar_leaf_native import SOURCE_FILES, producer_manifest_value, _Selection
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

SOURCE = ROOT / "examples/hia_bootstrap/scalar_leaf_native.hepta"


# Native cold reports cover native implementation inputs. The separate host
# authoring receipt binds actual Git blobs; it never extends native authority.
NATIVE_COLD_AUTHORING_FILES = (
    "tools/build_hia_scalar_leaf_native.py",
    "tools/build_hia_json_preflight.py",
    "tools/hia_component_input_custody.py",
    "tools/hia_native_cold_admission.py",
    "tools/hia_release_contract.py",
    "tools/hia_selfhost_contract.py",
    "tools/hia_native_worker_source_authority.py",
)


def _capture_source_inputs(compiler_raw, cold_raw, admitted, names):
    inputs = {name: (ROOT / name).read_bytes() for name in names}
    pins = {name: sha256(raw).hexdigest() for name, raw in inputs.items()}
    from tools.hia_native_cold_admission import SCHEMA as NATIVE_COLD_SCHEMA, read_json
    report = read_json(cold_raw)
    custody = None
    if type(report) is dict and report.get("schema") == NATIVE_COLD_SCHEMA:
        from tools.hia_component_input_custody import capture_component_custody
        for name in NATIVE_COLD_AUTHORING_FILES:
            if name not in inputs:
                inputs[name] = (ROOT / name).read_bytes()
        custody = capture_component_custody(compiler_raw, cold_raw, admitted, inputs, root=ROOT)
    elif any(admitted.get(name) != pin for name, pin in pins.items()):
        raise ValueError("native leaf sources differ from the admitted current cold source")
    if current_sources() != admitted:
        raise ValueError("native leaf source contract changed before compilation")
    return inputs, pins, custody


def _recheck_source_inputs(compiler_raw, cold_raw, admitted, inputs, custody):
    if (any((ROOT / name).read_bytes() != raw for name, raw in inputs.items())
            or current_sources() != admitted):
        raise ValueError("native leaf build source custody changed")
    if custody is not None:
        from tools.hia_component_input_custody import verify_component_custody
        verify_component_custody(custody, compiler_raw, cold_raw, admitted, inputs, root=ROOT)


def executable_source(source):
    marker = b"v8 scalar_leaf_native\n"
    if source.count(marker) != 1 or not source.split(b"\n", 1)[0].endswith(marker[:-1]):
        raise ValueError("native leaf author source has an unexpected delivery header")
    return source.replace(marker, b"v8 selfhost_exec\n", 1)


def build(output: Path, compiler: Path, cold_report: Path, *, kind=None) -> Path:
    # Omitted kind retains the closed operator-manifest API. Component receipts
    # require an explicit choice and are never promoted to operator selectors.
    if kind is not None:
        return build_component(output, compiler, cold_report, kind=kind)
    compiler, cold_report, output = Path(compiler), Path(cold_report), Path(output)
    compiler_raw, cold_raw, source = compiler.read_bytes(), cold_report.read_bytes(), SOURCE.read_bytes()
    admitted = admit_cold_build(compiler_raw, cold_raw)
    if admitted.get(SOURCE.relative_to(ROOT).as_posix()) != sha256(source).hexdigest():
        raise ValueError("native leaf source differs from the admitted current cold source")
    inputs, bindings, custody = _capture_source_inputs(compiler_raw, cold_raw, admitted, SOURCE_FILES)
    exec_source = executable_source(source)
    output.mkdir(mode=0o700)
    image, flat_receipt = compile_stage(output, "leaf-producer-flat", compiler, source)
    executable, exec_receipt = compile_stage(output, "leaf-producer-exec", compiler, exec_source,
                                             output_extension=".elf")
    image_raw, executable_raw = image.read_bytes(), executable.read_bytes()
    inspection = inspect_executable(executable_raw)

    def recheck():
        if (compiler.read_bytes() != compiler_raw or cold_report.read_bytes() != cold_raw
                or SOURCE.read_bytes() != source or image.read_bytes() != image_raw
                or executable.read_bytes() != executable_raw or current_sources() != admitted):
            raise ValueError("native leaf build source, compiler, cold report or output changed")
        _recheck_source_inputs(compiler_raw, cold_raw, admitted, inputs, custody)

    recheck()
    executable.chmod(0o500)
    selection = producer_manifest_value(executable,
        compiler_sha256=sha256(compiler_raw).hexdigest(),
        image_sha256=sha256(image_raw).hexdigest(),
        source_sha256=bindings, cold_report_sha256=sha256(cold_raw).hexdigest())
    manifest_raw = (json.dumps(selection, sort_keys=True, indent=2) + "\n").encode()
    manifest = output / "producer-manifest.json"
    report = {"schema": "hepta.hia.native-scalar-leaf-producer-build.v1",
        "status": "BUILT_FROM_MATCHING_COLD_COMPILER",
        "producer_manifest_sha256": sha256(manifest_raw).hexdigest(),
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "cold_report_sha256": sha256(cold_raw).hexdigest(),
        "source_sha256": bindings, "executable_source_sha256": sha256(exec_source).hexdigest(),
        "image_sha256": sha256(image_raw).hexdigest(), "image_bytes": len(image_raw),
        "executable": inspection,
        "flat_compile_receipt": flat_receipt, "exec_compile_receipt": exec_receipt,
        "claims": {"native_instruction_and_elf_producer": True,
                   "python_emitter_used": False, "external_linker_used": False,
                   "whole_compiler_soundness_proved": False,
                   "payloads_require_independent_final_byte_proof": True,
                   "mcp_profile_added": False}}
    if custody is not None:
        report["component_input_custody"] = custody
    with (output / "build.json").open("x") as stream:
        stream.write(json.dumps(report, sort_keys=True, indent=2) + "\n")
    recheck()
    with manifest.open("xb") as stream:
        stream.write(manifest_raw)
    recheck()
    _Selection(manifest, sha256(manifest_raw).hexdigest()).check()
    return manifest



# Explicit component authoring retains its own source inventory and receipt.
COMPONENTS = {"producer": ("scalar_leaf_native", "leaf-producer"),
              "shared": ("scalar_leaf_shared", "leaf-linker")}
COMPONENT_SOURCE_FILES = (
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


def component_executable_source(source, module="scalar_leaf_native"):
    header, separator, body = source.partition(b"\n")
    expected = b"hia-asm.v1 hepta.hia.program.v8 " + module.encode("ascii")
    if header != expected or not separator or module not in {row[0] for row in COMPONENTS.values()}:
        raise ValueError("native leaf author source has an unexpected delivery header")
    return b"hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n" + body


def build_component(output: Path, compiler: Path, cold_report: Path, *, kind) -> Path:
    if kind not in COMPONENTS:
        raise ValueError("one explicit native leaf component is required")
    output, compiler, cold_report = Path(output), Path(compiler), Path(cold_report)
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_raw, cold_raw)
    inputs, source_pins, custody = _capture_source_inputs(
        compiler_raw, cold_raw, admitted, COMPONENT_SOURCE_FILES)
    module, label = COMPONENTS[kind]
    source = inputs["examples/hia_bootstrap/" + module + ".hepta"]
    exec_source = component_executable_source(source, module)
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
        _recheck_source_inputs(compiler_raw, cold_raw, admitted, inputs, custody)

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
    if custody is not None:
        value["component_input_custody"] = custody
    manifest = output / (kind + "-component-build.json")
    with manifest.open("x") as stream:
        stream.write(json.dumps(value, indent=2, sort_keys=True) + "\n")
    recheck()
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--kind", choices=COMPONENTS, default=None,
                        help="explicit component build; omitted means the operator producer")
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(), kind=args.kind))


if __name__ == "__main__":
    main()
