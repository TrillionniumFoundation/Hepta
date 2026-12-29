"""Build the original mandatory Store cost-sequence companion.

Reuses the v95 parameterized component build and full original subprocess wire.
The unrelated SQLite pager and migration-projection build are not selected.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_native_store_build_support import (
    DRIVER, EMBED_SOURCE, STATIC_LINKER, digest, embed, link, load_static_object,
    verify_executable, write_new,
)
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_native_store_contract import validate_original_sources

START = "tools/hia_sqlite_component_start.S"
INPUT = "tools/hia_sqlite_component_input.S"
COMPONENT_DRIVER = "tools/build_hia_agent_store_cost_sequence.py"
COMPONENT_TEMPLATES = "examples/hia_bootstrap/sqlite_component_adapters.hepta"
ADAPTER_ROLES = {START: 0, INPUT: 1}
UNITS = ("sqlite-agent-cost-sequence",)


def compiled_images(directory, compiler, sources):
    captured = {}
    for role, source in sources.items():
        image, receipt = compile_stage(directory, role, compiler, source)
        raw = image.read_bytes()
        if digest(raw) != receipt['produced_sha256']:
            raise ValueError('SQLite build image changed: ' + role)
        captured[role] = (image, raw)
    return captured


def native_image(raw):
    return NativeHiaJsonImage(raw, digest(raw))


def build_executables(output, compiler, cold_report, units, adapters, drivers):
    compiler_bytes = compiler.read_bytes()
    cold_bytes = cold_report.read_bytes()
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    units = {name: 'examples/hia_bootstrap/' + name.replace('-', '_') + '.hepta'
             for name in units}
    sources = {name: (ROOT / name).read_bytes()
               for name in (STATIC_LINKER, EMBED_SOURCE, COMPONENT_TEMPLATES, DRIVER, COMPONENT_DRIVER,
                            *drivers, *adapters, *units.values())}
    source_hashes = {name: digest(data) for name, data in sources.items()}
    if any(admitted.get(name) != value for name, value in source_hashes.items()):
        raise ValueError('native component source differs from admitted cold source')
    output.mkdir(mode=0o700)
    tools = compiled_images(output, compiler, {role: sources[name] for role, name in (
        ('linker', STATIC_LINKER), ('embedder', EMBED_SOURCE), ('adapter-templates', COMPONENT_TEMPLATES))})
    linker = tools['linker'][1]
    embedder = native_image(tools['embedder'][1])
    templates = native_image(tools['adapter-templates'][1])
    objects = tuple(load_static_object(templates, ADAPTER_ROLES[name], sources[name]) for name in adapters)

    products = {}
    for name, source in units.items():
        directory = output / name
        directory.mkdir(mode=0o700)
        path, receipt = compile_stage(directory, name, compiler, sources[source])
        image = path.read_bytes()
        if digest(image) != receipt['produced_sha256']:
            raise ValueError('native component image identity changed')
        component = embed(directory, 'component_image', name, image, embedder)
        binary, _ = link(directory, linker, image, (*objects, component), wire_magic=b'HIALNK01')
        if path.read_bytes() != image:
            raise ValueError('native component changed during executable link')
        products[name] = binary

    if (current_sources() != admitted or compiler.read_bytes() != compiler_bytes
            or cold_report.read_bytes() != cold_bytes
            or any(path.read_bytes() != raw for path, raw in tools.values())
            or any((ROOT / name).read_bytes() != data for name, data in sources.items())):
        raise ValueError('native component build inputs changed before publication')

    manifest = {}
    for name, binary in products.items():
        executable = output / ('hia-' + name)
        with executable.open('xb') as stream:
            stream.write(binary)
            os.fchmod(stream.fileno(), 0o500)
        manifest[name] = {'name': executable.name, 'sha256': digest(binary), 'bytes': len(binary)}
    return {
        'source_sha256': source_hashes,
        'compiler_sha256': digest(compiler_bytes),
        'cold_report_sha256': digest(cold_bytes),
        'executable_manifest': manifest,
        'runtime_python_or_libc': False,
        'agent_store_replaced': False,
    }, admitted


def build(output, compiler, cold_report, *, source_builder_manifest=None, source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError('cost construction needs the v3 manifest and its SHA256 together')
    validate_original_sources()
    if source_builder_manifest is not None:
        from tools.hia_store_cost_native_build import CostBuild
        native = CostBuild(compiler, cold_report, source_builder_manifest, source_builder_manifest_sha256)
        return native.build(output)
    report, _ = build_executables(output, compiler, cold_report, UNITS, (START, INPUT), ())
    report.update(schema="hepta.hia.agent-store-cost-sequence-build.v1",
                  status="NATIVE_AGENT_STORE_COST_SEQUENCE_BUILT")
    write_new(output / "build.json", (json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
    return output / "hia-sqlite-agent-cost-sequence"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "cold-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument('--source-builder-manifest', type=Path, help='explicit v3 HIA compiler and packet transport')
    parser.add_argument('--source-builder-manifest-sha256')
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == "__main__":
    main()
