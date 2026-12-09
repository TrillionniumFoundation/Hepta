"""Explicit development-only native compilation for the raw typed JSON slice.

This builder does not obtain or bootstrap a compiler. The caller supplies exact
existing native compiler bytes; each of the six images uses the unchanged
compile_stage child, 20-second invocation and 1 MiB source/output/workspace.
The complete nominal executable is separately selected and independently held
by the test/operator protocol. No release or fresh-cold status is produced.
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

ROLES = (
    ('framing', 'core_typed_workspace_json', 'hepta.hia.typed-workspace-json-facts-native.v1'),
    ('types', 'core_typed_workspace', 'hepta.hia.typed-workspace-native.v1'),
    ('functions', 'core_module_graph', 'hepta.hia.core-module-graph-native.v1'),
    ('materializer', 'core_typed_workspace_materializer', 'hepta.hia.typed-workspace-json-materializer-native.v1'),
    ('exports', 'core_typed_workspace_projector', 'hepta.hia.typed-workspace-json-projector-native.v1'),
    ('primitive', 'core_admission', 'hepta.hia.core-admission-native.v1'),
)
AUTHORING = (
    'tools/generate_hia_typed_workspace_json.py',
    'tools/generate_hia_typed_workspace_materializer.py',
    'tools/generate_hia_typed_workspace_projector.py',
    'tools/build_hia_typed_workspace_json.py',
    'hepta/hia_typed_workspace_json_native.py',
    'tools/generate_hia_core_json_frontend.py', 'tools/generate_hia_json_decode.py',
    'tools/generate_hia_json_canonical.py', 'tools/generate_hia_selfhost.py',
    'tools/qualify_hia_selfhost.py', 'tools/hia_selfhost_child.py',
)


def build_development(output, compiler, expected_compiler_sha256):
    from hepta.hia_program_selfhost import _read
    from tools.build_hia_typed_workspace import _write_new
    from tools.qualify_hia_selfhost import CAPACITY, compile_stage

    if (type(expected_compiler_sha256) is not str or len(expected_compiler_sha256) != 64
            or any(c not in '0123456789abcdef' for c in expected_compiler_sha256)):
        raise ValueError('exact development compiler SHA256 required')
    output, compiler = Path(output), Path(compiler)
    sources = {role: 'examples/hia_bootstrap/' + basename + '.hepta' for role, basename, schema in ROLES}
    captures = {name: _read(ROOT / name, CAPACITY) for name in (*sources.values(), *AUTHORING)}
    compiler_capture = _read(compiler, CAPACITY)
    if sha256(compiler_capture.raw).hexdigest() != expected_compiler_sha256:
        raise ValueError('development compiler differs from its exact pin')
    output.mkdir(mode=0o700)
    rows = {}
    try:
        for role, basename, schema in ROLES:
            image, receipt = compile_stage(output, role, compiler, captures[sources[role]].raw)
            executable = _read(image, CAPACITY)
            image_sha256 = sha256(executable.raw).hexdigest()
            if (len(executable.raw) != receipt.get('produced_bytes')
                    or image_sha256 != receipt.get('produced_sha256')):
                raise ValueError(role + ' bytes differ from the original native compile receipt')
            manifest = {'schema': schema, 'source_sha256': sha256(captures[sources[role]].raw).hexdigest(),
                        'image_path': image.name, 'image_sha256': image_sha256,
                        'compiler_sha256': expected_compiler_sha256}
            target = output / (role + '-manifest.json')
            _write_new(target, (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode())
            rows[role] = {'manifest_path': str(target), 'manifest': manifest,
                          'source_path': sources[role], 'image_bytes': len(executable.raw),
                          'native_compile_receipt': receipt}
    finally:
        for name, captured in captures.items():
            if _read(ROOT / name, CAPACITY) != captured:
                raise ValueError('development input changed: ' + name)
        if _read(compiler, CAPACITY) != compiler_capture:
            raise ValueError('development compiler changed')
    report = {'schema': 'hepta.hia.typed-json-development-build.v1',
              'scope': 'DEVELOPMENT_ONLY_NOT_MATCHING_SOURCE_COLD', 'roles': rows,
              'compiler_sha256': expected_compiler_sha256,
              'compiler_physical': list(compiler_capture.identity),
              'source_files': {n: {'bytes': len(c.raw), 'sha256': sha256(c.raw).hexdigest(),
                                   'physical': list(c.identity)} for n, c in captures.items()},
              'original_compile_timeout_seconds': 20, 'original_compile_capacity_bytes': CAPACITY,
              'new_source_cold_qualified': False, 'production_activated': False,
              'single_native_executable_pipeline': False}
    _write_new(output / 'build.json', (json.dumps(report, sort_keys=True, indent=2) + '\n').encode())
    return {role: row['manifest_path'] for role, row in rows.items()}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compiler', type=Path, required=True)
    p.add_argument('--compiler-sha256', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(build_development(a.output, a.compiler, a.compiler_sha256), sort_keys=True))
