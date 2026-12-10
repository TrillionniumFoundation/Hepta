"""Build a separate finite workspace v6 using the existing owned-chain rules.

The unchanged returned-workspace builder compiles all thirteen prior images.
Four new v6 images share only its original function-graph and primitive
admission images. The prior 319 methods remain tests of their prior owners.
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

CHAIN_ROLES = (
    ('framing', 'core_chain_workspace_json', 'hepta.hia.chain-workspace-json-facts-native.v1'),
    ('types', 'core_chain_workspace', 'hepta.hia.chain-workspace-native.v1'),
    ('materializer', 'core_chain_workspace_materializer',
     'hepta.hia.chain-workspace-json-materializer-native.v1'),
    ('exports', 'core_chain_workspace_projector',
     'hepta.hia.chain-workspace-json-projector-native.v1'),
)
AUTHORING = (
    'tools/generate_hia_chain_workspace.py',
    'tools/generate_hia_chain_workspace_json.py',
    'tools/generate_hia_chain_workspace_materializer.py',
    'tools/generate_hia_chain_workspace_projector.py',
    'tools/build_hia_chain_workspace.py',
    'hepta/hia_chain_workspace_json_native.py',
)


def build_development(output, compiler, expected_compiler_sha256):
    from hepta.hia_program_selfhost import _read
    from tools import build_hia_returned_workspace as previous
    from tools import build_hia_resource_workspace as resource
    from tools import build_hia_typed_workspace_json as original
    from tools.build_hia_typed_workspace import _write_new
    from tools.qualify_hia_selfhost import CAPACITY, compile_stage

    if (type(expected_compiler_sha256) is not str or len(expected_compiler_sha256) != 64
            or any(c not in '0123456789abcdef' for c in expected_compiler_sha256)):
        raise ValueError('exact development compiler SHA256 required')
    output, compiler = Path(output), Path(compiler)
    roles = (*original.ROLES, *resource.RESOURCE_ROLES, *previous.RETURNED_ROLES, *CHAIN_ROLES)
    source_names = tuple('examples/hia_bootstrap/' + basename + '.hepta'
                         for _, basename, _ in roles)
    names = tuple(dict.fromkeys((*source_names, *original.AUTHORING,
                                *resource.AUTHORING, *previous.AUTHORING, *AUTHORING)))
    captures = {name: _read(ROOT / name, CAPACITY) for name in names}
    compiler_before = _read(compiler, CAPACITY)
    if sha256(compiler_before.raw).hexdigest() != expected_compiler_sha256:
        raise ValueError('development compiler differs from its exact pin')
    output.mkdir(mode=0o700)
    new_rows, shared = {}, {}
    try:
        previous_manifests = previous.build_development(output / 'previous', compiler,
                                                       expected_compiler_sha256)
        chain_manifests = dict(previous_manifests['returned'])
        target = output / 'chain'
        target.mkdir(mode=0o700)
        for role, basename, schema in CHAIN_ROLES:
            name = 'examples/hia_bootstrap/' + basename + '.hepta'
            image, receipt = compile_stage(target, role, compiler, captures[name].raw)
            image_capture = _read(image, CAPACITY)
            digest = sha256(image_capture.raw).hexdigest()
            if (len(image_capture.raw) != receipt.get('produced_bytes')
                    or digest != receipt.get('produced_sha256')):
                raise ValueError(role + ' image differs from its original compile receipt')
            manifest = {'schema': schema, 'source_sha256': sha256(captures[name].raw).hexdigest(),
                        'image_path': image.name, 'image_sha256': digest,
                        'compiler_sha256': expected_compiler_sha256}
            manifest_path = target / (role + '-manifest.json')
            _write_new(manifest_path, (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode())
            chain_manifests[role] = str(manifest_path)
            new_rows[role] = {'manifest_path': str(manifest_path), 'manifest': manifest,
                'source_path': name, 'image_bytes': len(image_capture.raw),
                'native_compile_receipt': receipt}
        for role in ('functions', 'primitive'):
            manifest_path = Path(previous_manifests['returned'][role])
            manifest_capture = _read(manifest_path, CAPACITY)
            manifest = json.loads(manifest_capture.raw)
            image_path = manifest_path.parent / manifest['image_path']
            image_capture = _read(image_path, CAPACITY)
            if sha256(image_capture.raw).hexdigest() != manifest['image_sha256']:
                raise ValueError('shared original image changed: ' + role)
            shared[manifest_path], shared[image_path] = manifest_capture, image_capture
    finally:
        for name, captured in captures.items():
            if _read(ROOT / name, CAPACITY) != captured:
                raise ValueError('development input changed: ' + name)
        if _read(compiler, CAPACITY) != compiler_before:
            raise ValueError('development compiler changed')
        for path, captured in shared.items():
            if _read(path, CAPACITY) != captured:
                raise ValueError('reused original product changed: ' + str(path))
    report = {
        'schema': 'hepta.hia.chain-workspace-development-build.v1',
        'scope': 'FOUR_EXPLICIT_OWNER_VERSIONS_NO_NEW_COLD_QUALIFICATION',
        'legacy_manifests': previous_manifests['legacy'],
        'resource_manifests': previous_manifests['resource'],
        'returned_manifests': previous_manifests['returned'],
        'chain_manifests': chain_manifests, 'chain_roles': new_rows,
        'legacy_compile_count': 6, 'resource_compile_count': 3,
        'returned_compile_count': 4, 'chain_compile_count': 4,
        'shared_original_roles': ['functions', 'primitive'],
        'compiler_sha256': expected_compiler_sha256,
        'compiler_physical': list(compiler_before.identity),
        'source_files': {name: {'bytes': len(c.raw), 'sha256': sha256(c.raw).hexdigest(),
                              'physical': list(c.identity)} for name, c in captures.items()},
        'shared_products': {str(path): {'bytes': len(c.raw), 'sha256': sha256(c.raw).hexdigest(),
                                      'physical': list(c.identity)} for path, c in shared.items()},
        'original_compile_timeout_seconds': 20, 'original_compile_capacity_bytes': CAPACITY,
        'old_319_use_their_unchanged_owners': True,
        'old_319_are_tests_of_chain_owners': False,
        'new_source_cold_qualified': False, 'production_activated': False,
        'single_native_executable_pipeline': False,
    }
    _write_new(output / 'build.json', (json.dumps(report, sort_keys=True, indent=2) + '\n').encode())
    return {**previous_manifests, 'chain': chain_manifests}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_development(args.output, args.compiler, args.compiler_sha256), sort_keys=True))
