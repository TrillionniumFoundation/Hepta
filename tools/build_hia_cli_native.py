"""Build the source-bound CLI control/format companion bundle.

Development compilation is explicit. A qualified bundle still requires the
matching full-source cold report; neither mode expands the native profile.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from tools.build_hia_json_preflight import ROOT, admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage

SOURCES = {
    "control": "examples/hia_bootstrap/cli_control.hepta",
    "format": "examples/hia_bootstrap/cli_format.hepta",
}
SCHEMAS = {
    "control": "hepta.hia.cli-control-native.v1",
    "format": "hepta.hia.cli-format-native.v1",
}
OWNER_FILES = (
    "hepta/cli.py", "hepta/hia_cli_native.py", "hepta/hia_core_api.py",
    "tools/build_hia_cli_native.py",
    "tools/generate_hia_cli_control.py", "tools/hia_cli_control_phases.py",
    "tools/generate_hia_cli_format.py", "tools/hia_cli_unicode_tables.json",
    *SOURCES.values(),
)


def owner_sources():
    return {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in OWNER_FILES}


def _build(output, compiler, *, cold_report=None, package_custody=None):
    compiler_raw = compiler.read_bytes()
    cold_raw = cold_report.read_bytes() if cold_report is not None else None
    sources = admit_cold_build(compiler_raw, cold_raw) if cold_raw is not None else None
    before = owner_sources()
    inputs = {name: (ROOT / path).read_bytes() for name, path in SOURCES.items()}
    package_binding = None
    component_inputs = None
    component_binding = None
    component_captured = None
    if package_custody is None:
        if cold_raw is not None:
            from tools.hia_native_cold_admission import SCHEMA as NATIVE_SCHEMA, read_json
            if read_json(cold_raw).get("schema") == NATIVE_SCHEMA:
                from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS, read_cold_build_inputs
                component_inputs = read_cold_build_inputs(cold_report)
                if (component_inputs.report_bytes != cold_raw
                        or component_inputs.compiler_bytes != compiler_raw
                        or component_inputs.sources != sources):
                    raise ValueError("CLI component differs from the actual native cold inputs")
                component_captured = {name: (ROOT / name).read_bytes()
                                      for name in dict.fromkeys((*OWNER_FILES, *NATIVE_CUSTODY_INPUTS))}
                if any(sha256(component_captured[name]).hexdigest() != digest
                       for name, digest in before.items()):
                    raise ValueError("CLI component owner sources changed during capture")
                component_binding = component_inputs.capture_custody(component_captured, root=ROOT)
            elif any(sources.get(name) != digest for name, digest in before.items()):
                raise ValueError("CLI bundle inputs are outside the matching current cold closure")
    else:
        from tools.hia_native_package_custody import verify_package_build_inputs
        captured = {name: (ROOT / name).read_bytes() for name in OWNER_FILES}
        if {name: sha256(raw).hexdigest() for name, raw in captured.items()} != before:
            raise ValueError("CLI package sources changed during capture")
        package_binding = verify_package_build_inputs(
            package_custody, root=ROOT, compiler_bytes=compiler_raw,
            cold_bytes=cold_raw, sources=sources, captured=captured)
    def check_component():
        if component_inputs is not None:
            component_inputs.unchanged()
            if (any((ROOT / name).read_bytes() != raw
                    for name, raw in component_captured.items())
                    or component_inputs.capture_custody(component_captured, root=ROOT)
                        != component_binding):
                raise ValueError("CLI component input custody changed")

    check_component()
    output.mkdir(mode=0o700)
    bundle = {"schema": "hepta.hia.cli-native-bundle.v1"}
    receipts = {}
    for name, raw in inputs.items():
        directory = output / name
        directory.mkdir(mode=0o700)
        image, receipt = compile_stage(directory, "cli-" + name, compiler, raw)
        manifest = {"schema": SCHEMAS[name], "source_sha256": sha256(raw).hexdigest(),
                    "image_path": image.name, "image_sha256": sha256(image.read_bytes()).hexdigest(),
                    "compiler_sha256": sha256(compiler_raw).hexdigest()}
        target = directory / "manifest.json"
        target.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        bundle[name + "_manifest"] = name + "/manifest.json"
        bundle[name + "_manifest_sha256"] = sha256(target.read_bytes()).hexdigest()
        receipts[name] = {"manifest": manifest, "native_compile_receipt": receipt}
    after = owner_sources()
    if (before != after or compiler.read_bytes() != compiler_raw
            or any((ROOT / SOURCES[name]).read_bytes() != raw for name, raw in inputs.items())
            or (cold_report is not None
                and (cold_report.read_bytes() != cold_raw or current_sources() != sources))):
        raise ValueError("CLI bundle build inputs changed")
    if package_custody is not None:
        if verify_package_build_inputs(
                package_custody, root=ROOT, compiler_bytes=compiler_raw,
                cold_bytes=cold_raw, sources=sources,
                captured=captured) != package_binding:
            raise ValueError("CLI package custody changed")
    check_component()
    target = output / "manifest.json"
    target.write_text(json.dumps(bundle, indent=2, sort_keys=True) + "\n")
    (output / "build.json").write_text(json.dumps({
        "schema": "hepta.hia.cli-native-build.v1",
        "scope": "MATCHING_SOURCE_COLD_BUILD" if cold_raw is not None else "DEVELOPMENT_ONLY_NOT_MATCHING_SOURCE_COLD",
        "source_manifest": sources, "owner_sources_before": before, "owner_sources_after": after,
        **({} if package_binding is None else {"package_input_custody": package_binding}),
        **({} if component_binding is None else {"component_input_custody": component_binding}),
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "cold_report_sha256": sha256(cold_raw).hexdigest() if cold_raw is not None else None,
        "children": receipts, "bundle": bundle,
        "native_compiler_profile_expanded": False,
        "retained_foreign_owners": ["semantic action bodies", "read_bounded file policy",
                                    "publication bodies", "ordinary successful pretty-JSON presentation"],
        "production_activated": False, "whole_cli_native": False,
        "whole_native_delivery_qualified": False,
    }, indent=2, sort_keys=True) + "\n")
    if package_custody is not None:
        if verify_package_build_inputs(
                package_custody, root=ROOT, compiler_bytes=compiler_raw,
                cold_bytes=cold_raw, sources=sources,
                captured=captured) != package_binding:
            raise ValueError("CLI package custody changed at publication")
    check_component()
    return target


def build(output, compiler, cold_report, *, package_custody=None):
    return _build(Path(output), Path(compiler), cold_report=Path(cold_report),
                  package_custody=package_custody)


def build_development(output, compiler):
    return _build(Path(output), Path(compiler))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--cold-report", type=Path)
    selection.add_argument("--development", action="store_true")
    args = parser.parse_args()
    print(build_development(args.output, args.compiler) if args.development
          else build(args.output, args.compiler, args.cold_report))
