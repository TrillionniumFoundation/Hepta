"""Build the independent workspace-v7 enum owners with an admitted compiler.

This is an explicit component build. The original native cold gate admits the
compiler's complete input domain; it does not qualify these newly added enum
sources, the whole checkout, a package, or an Agent deployment.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

SCHEMA = 'hepta.hia.enum-workspace-development-build.v1'
ROLES = (
    ('framing', 'core_enum_workspace_json', 'hepta.hia.enum-workspace-json-facts-native.v1'),
    ('types', 'core_enum_workspace', 'hepta.hia.enum-workspace-native.v1'),
    ('functions', 'core_module_graph', 'hepta.hia.core-module-graph-native.v1'),
    ('materializer', 'core_enum_workspace_materializer',
     'hepta.hia.enum-workspace-json-materializer-native.v1'),
    ('exports', 'core_chain_workspace_projector', 'hepta.hia.chain-workspace-json-projector-native.v1'),
    ('primitive', 'core_admission', 'hepta.hia.core-admission-native.v1'),
)
NEW_ROLES = ('framing', 'types', 'materializer')
SHARED_ROLES = ('functions', 'exports', 'primitive')
AUTHORING = (
    'tools/generate_hia_enum_workspace.py',
    'tools/generate_hia_enum_workspace_json.py',
    'tools/generate_hia_enum_workspace_materializer.py',
    'tools/build_hia_enum_workspace.py',
    'hepta/hia_enum_workspace_json_native.py',
)
BUILD_INPUTS = tuple(dict.fromkeys((
    *('examples/hia_bootstrap/' + basename + '.hepta' for _, basename, _ in ROLES),
    *AUTHORING,
    'tools/hia_cold_compiler.py', 'tools/build_hia_json_preflight.py',
    'tools/build_hia_nominal_json.py', 'tools/qualify_hia_selfhost.py',
    'tools/hia_selfhost_child.py', 'hepta/hia_program_selfhost.py',
    'hepta/hia_json_preflight_native.py', 'hepta/hia_loaded_source.py',
    'hepta/hia_native_admission_io.py', 'hepta/hia_core_admission_native.py',
    'hepta/hia_core_module_graph_native.py', 'hepta/hia_typed_workspace_native.py',
    'hepta/hia_chain_workspace_json_native.py', 'hepta/hia_nominal_program_native.py',
    'hepta/hia_nominal_selection.py',
)))


def _write(path, raw):
    with Path(path).open('xb') as stream:
        stream.write(raw)


def _json(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def build(output, cold_report, *, generation_index=None):
    from hepta.hia_program_selfhost import _read
    from tools.hia_cold_compiler import read_cold_build_inputs
    from tools.build_hia_nominal_json import admit_compile_receipt
    from tools.qualify_hia_selfhost import CAPACITY, compile_stage

    cold = read_cold_build_inputs(cold_report, generation_index=generation_index)
    output = Path(output)
    captured = {name: _read(ROOT / name, CAPACITY) for name in BUILD_INPUTS}
    for role, basename, _ in ROLES:
        name = 'examples/hia_bootstrap/' + basename + '.hepta'
        if role in SHARED_ROLES and cold.sources.get(name) != sha256(captured[name].raw).hexdigest():
            raise ValueError('reused owner source differs from admitted compiler domain: ' + role)
    compiler = _read(cold.compiler, CAPACITY)
    if compiler.raw != cold.compiler_bytes:
        raise ValueError('compiler changed after its cold admission')
    output.mkdir(mode=0o700)
    rows, products = {}, {}
    try:
        for role, basename, schema in ROLES:
            name = 'examples/hia_bootstrap/' + basename + '.hepta'
            image, receipt = compile_stage(output, role, cold.compiler, captured[name].raw)
            produced = _read(image, CAPACITY)
            admit_compile_receipt(receipt, compiler_bytes=compiler.raw,
                                  source_bytes=captured[name].raw, image_bytes=produced.raw)
            manifest = {
                'schema': schema, 'source_sha256': sha256(captured[name].raw).hexdigest(),
                'image_path': image.name, 'image_sha256': sha256(produced.raw).hexdigest(),
                'compiler_sha256': sha256(compiler.raw).hexdigest(),
            }
            manifest_path = output / (role + '-manifest.json')
            manifest_raw = _json(manifest)
            _write(manifest_path, manifest_raw)
            products[image] = produced
            products[manifest_path] = _read(manifest_path, CAPACITY)
            rows[role] = {
                'source_path': name, 'source_bytes': len(captured[name].raw),
                'manifest_path': str(manifest_path), 'manifest_sha256': sha256(manifest_raw).hexdigest(),
                'manifest': manifest, 'image_bytes': len(produced.raw),
                'native_compile_receipt': receipt,
                'new_v7_semantics': role in NEW_ROLES,
            }
    finally:
        cold.unchanged()
        if _read(cold.compiler, CAPACITY) != compiler:
            raise ValueError('compiler changed during enum component build')
        for name, before in captured.items():
            if _read(ROOT / name, CAPACITY) != before:
                raise ValueError('enum component construction input changed: ' + name)
        for path, before in products.items():
            if _read(path, CAPACITY) != before:
                raise ValueError('enum component product changed: ' + str(path))
    report = {
        'schema': SCHEMA, 'scope': 'EXPLICIT_V7_COMPONENT_CONSTRUCTION',
        'workspace_schema': 'hepta.hia.core-workspace.v7',
        'roles': rows, 'new_roles': list(NEW_ROLES), 'unchanged_owner_roles': list(SHARED_ROLES),
        'compiler_sha256': sha256(compiler.raw).hexdigest(),
        'compiler_cold_report_sha256': sha256(cold.report_bytes).hexdigest(),
        'compiler_cold_source_head': cold.source_head,
        'compiler_native_input_count': len(cold.sources),
        'source_files': {name: {'bytes': len(value.raw),
                              'sha256': sha256(value.raw).hexdigest(),
                              'physical': list(value.identity)}
                         for name, value in captured.items()},
        'source_binding_scope': 'CLOSED_LIST_OF_COMPONENT_CONSTRUCTION_INPUTS',
        'original_compile_timeout_seconds': 20,
        'original_compile_capacity_bytes': CAPACITY,
        'nominal_admission_in_this_build': False,
        'new_sources_compiled_by_admitted_compiler': True,
        'whole_checkout_fresh_cold_qualified': False,
        'new_language_qualified_by_compiler_cold': False,
        'single_native_executable_pipeline': False,
        'package_installed': False, 'production_activated': False,
    }
    _write(output / 'build.json', _json(report))
    return {role: row['manifest_path'] for role, row in rows.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cold-report', type=Path, required=True)
    parser.add_argument('--generation-index', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.cold_report,
                           generation_index=args.generation_index), sort_keys=True))


if __name__ == '__main__':
    main()
