"""Build the explicit HIA bootstrap/discovery composition from one compiler."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import build_hia_service_bootstrap as bootstrap
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_component_input_custody import capture_component_custody, verify_component_custody
from tools.build_hia_source_build import _check_pack_output
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_service_bootstrap_discovery_native import SCHEMA, COMPONENTS

DISCOVERY = "examples/hia_bootstrap/agent_discovery.hepta"
INPUTS = tuple(sorted(set(bootstrap.INPUTS) | {
    DISCOVERY, "tools/generate_hia_agent_discovery.py",
    "tools/build_hia_bootstrap_discovery.py",
    "hepta/hia_service_bootstrap_discovery_native.py",
    "hepta/hia_agent_discovery_native.py",
    "tests/test_hia_bootstrap_discovery_composition.py",
    "tests/test_hia_bootstrap_discovery_composition_sources.py",
    "tests/fixtures/hia_bootstrap_discovery_composition_source_v1.json",
    "docs/HIA_BOOTSTRAP_DISCOVERY_COMPOSITION.md",
}))


def _digest(raw):
    return sha256(raw).hexdigest()


def build(output, compiler, cold_report=None, *, development=False):
    if type(development) is not bool or development == (cold_report is not None):
        raise ValueError("choose exactly one matching cold report or explicit development mode")
    output, compiler = Path(output), Path(compiler)
    compiler_bytes = compiler.read_bytes()
    captured = {name: (ROOT / name).read_bytes() for name in INPUTS}
    cold_bytes = None if development else Path(cold_report).read_bytes()
    sources = None if development else admit_cold_build(compiler_bytes, cold_bytes)
    cold_inputs, custody, development_inputs = None, None, {}
    if sources is not None:
        from tools.hia_native_cold_admission import SCHEMA as COLD_SCHEMA, read_json
        if read_json(cold_bytes).get("schema") == COLD_SCHEMA:
            from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS, read_cold_build_inputs
            cold_inputs = read_cold_build_inputs(cold_report)
            if cold_inputs.compiler_bytes != compiler_bytes or cold_inputs.sources != sources:
                raise ValueError("composition compiler or source differs from admitted cold inputs")
            development_inputs = {name: (ROOT / name).read_bytes() for name in NATIVE_CUSTODY_INPUTS}
            custody = cold_inputs.capture_custody({**captured, **development_inputs}, root=ROOT)
        else:
            custody = capture_component_custody(
                compiler_bytes, cold_bytes, sources, captured, root=ROOT)
    output.mkdir(mode=0o700)
    primary = bootstrap.build(output / "bootstrap", compiler, cold_report,
                              development=development)
    directory = output / "discovery"
    directory.mkdir(mode=0o700)
    image, receipt = compile_stage(directory, "agent_discovery", compiler, captured[DISCOVERY])
    image_bytes = image.read_bytes()
    packed = _check_pack_output(receipt, (directory / "agent_discovery.output.bin").read_bytes(),
                                artifact=compiler_bytes, source=captured[DISCOVERY])
    if packed != image_bytes:
        raise ValueError("native discovery output differs from its actual compile receipt")
    manifest = {
        "schema": "hepta.hia.agent-discovery-native.v1",
        "source_sha256": _digest(captured[DISCOVERY]),
        "image_path": image.name, "image_sha256": _digest(image_bytes),
        "compiler_sha256": _digest(compiler_bytes),
    }
    discovery = directory / "manifest.json"
    discovery.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    members = {"bootstrap": primary, "discovery": discovery}
    binding = {
        "schema": SCHEMA, "compiler_sha256": _digest(compiler_bytes),
        "components": {role: {"path": COMPONENTS[role], "sha256": _digest(path.read_bytes())}
                       for role, path in members.items()},
    }
    def unchanged():
        if (compiler.read_bytes() != compiler_bytes
                or any((ROOT / name).read_bytes() != raw for name, raw in captured.items())
                or (sources is not None and (Path(cold_report).read_bytes() != cold_bytes
                                            or current_sources() != sources))
                or image.read_bytes() != image_bytes):
            raise ValueError("bootstrap discovery construction inputs or image changed")
        for role, path in members.items():
            if _digest(path.read_bytes()) != binding["components"][role]["sha256"]:
                raise ValueError("bootstrap discovery component manifest changed")
        if custody is not None:
            verify_component_custody(custody, compiler_bytes, cold_bytes, sources,
                                     {**captured, **development_inputs}, root=ROOT)
        if cold_inputs is not None:
            cold_inputs.unchanged()
    unchanged()
    result = output / "manifest.json"
    result.write_text(json.dumps(binding, sort_keys=True, indent=2) + "\n")
    report = {
        "schema": "hepta.hia.service-bootstrap-discovery-build.v1",
        "scope": "DEVELOPMENT_COMPONENT" if development else "MATCHING_SOURCE_COLD_COMPONENT",
        "manifest": binding, "component_inputs": {n: _digest(r) for n, r in captured.items()},
        "source_manifest": sources, "native_discovery_compile_receipt": receipt,
        "cold_report_sha256": None if cold_bytes is None else _digest(cold_bytes),
        "original_bootstrap_graph_changed": False,
        "new_semantic_documents_authored_by": "agent_discovery.hepta",
        "original_six_section_providers_replaced": False,
        "whole_native_stack_qualified": False,
    }
    if custody is not None:
        report["component_input_custody"] = custody
        report["development_inputs"] = {n: _digest(r) for n, r in development_inputs.items()}
    (output / "build.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    unchanged()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--compiler", required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cold-report", type=Path)
    group.add_argument("--development", action="store_true")
    args = parser.parse_args()
    print(build(args.output, args.compiler, args.cold_report, development=args.development))


if __name__ == "__main__":
    main()
