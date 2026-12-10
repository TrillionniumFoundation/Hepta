"""Build separate legacy and resource owners for finite development controls.

The unchanged legacy builder compiles its six original owners. This builder
then compiles only the three separately named resource owners, reusing the
exact just-built function graph, export projector and primitive admission
images. Each compile keeps the existing 20-second child and 1 MiB capacities.
This is neither a fresh bootstrap nor an installed/public package builder.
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

RESOURCE_ROLES = (
    ('framing', 'core_resource_workspace_json', 'hepta.hia.resource-workspace-json-facts-native.v1'),
    ('types', 'core_resource_workspace', 'hepta.hia.resource-workspace-native.v1'),
    ('materializer', 'core_resource_workspace_materializer',
     'hepta.hia.resource-workspace-json-materializer-native.v1'),
)
AUTHORING = (
    'tools/generate_hia_resource_workspace.py',
    'tools/generate_hia_resource_workspace_json.py',
    'tools/generate_hia_resource_workspace_materializer.py',
    'tools/build_hia_resource_workspace.py',
    'hepta/hia_resource_workspace_json_native.py',
    'hepta/hia_typed_workspace_native.py',
    'tools/generate_hia_typed_workspace.py',
)


def build_development(output, compiler, expected_compiler_sha256):
    from hepta.hia_program_selfhost import _read
    from tools import build_hia_typed_workspace_json as legacy
    from tools.build_hia_typed_workspace import _write_new
    from tools.qualify_hia_selfhost import CAPACITY, compile_stage

    if (type(expected_compiler_sha256) is not str or len(expected_compiler_sha256) != 64
            or any(c not in '0123456789abcdef' for c in expected_compiler_sha256)):
        raise ValueError('exact development compiler SHA256 required')
    output, compiler = Path(output), Path(compiler)
    source_names = tuple('examples/hia_bootstrap/' + basename + '.hepta'
                         for _, basename, _ in (*legacy.ROLES, *RESOURCE_ROLES))
    names = tuple(dict.fromkeys((*source_names, *legacy.AUTHORING, *AUTHORING)))
    captures = {name: _read(ROOT / name, CAPACITY) for name in names}
    compiler_before = _read(compiler, CAPACITY)
    if sha256(compiler_before.raw).hexdigest() != expected_compiler_sha256:
        raise ValueError('development compiler differs from its exact pin')
    output.mkdir(mode=0o700)
    new_rows = {}
    shared = {}
    try:
        legacy_manifests = legacy.build_development(output / 'legacy', compiler,
                                                    expected_compiler_sha256)
        resource_manifests = dict(legacy_manifests)
        target = output / 'resource'
        target.mkdir(mode=0o700)
        for role, basename, schema in RESOURCE_ROLES:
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
            resource_manifests[role] = str(manifest_path)
            new_rows[role] = {'manifest_path': str(manifest_path), 'manifest': manifest,
                             'source_path': name, 'image_bytes': len(image_capture.raw),
                             'native_compile_receipt': receipt}
        # The reused images are the outputs of this invocation's unchanged
        # six-role build, never a caller-selected alternative implementation.
        for role in ('functions', 'exports', 'primitive'):
            manifest_path = Path(legacy_manifests[role])
            manifest_capture = _read(manifest_path, CAPACITY)
            manifest = json.loads(manifest_capture.raw)
            image_path = manifest_path.parent / manifest['image_path']
            image_capture = _read(image_path, CAPACITY)
            if sha256(image_capture.raw).hexdigest() != manifest['image_sha256']:
                raise ValueError('shared original image changed: ' + role)
            shared[manifest_path] = manifest_capture
            shared[image_path] = image_capture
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
        'schema': 'hepta.hia.resource-workspace-development-build.v1',
        'scope': 'TWO_EXPLICIT_OWNER_VERSIONS_NO_NEW_COLD_QUALIFICATION',
        'legacy_manifests': legacy_manifests, 'resource_manifests': resource_manifests,
        'resource_roles': new_rows, 'legacy_compile_count': 6, 'resource_compile_count': 3,
        'shared_original_roles': ['functions', 'exports', 'primitive'],
        'compiler_sha256': expected_compiler_sha256,
        'compiler_physical': list(compiler_before.identity),
        'source_files': {name: {'bytes': len(c.raw), 'sha256': sha256(c.raw).hexdigest(),
                                'physical': list(c.identity)} for name, c in captures.items()},
        'shared_products': {str(path): {'bytes': len(c.raw), 'sha256': sha256(c.raw).hexdigest(),
                                        'physical': list(c.identity)} for path, c in shared.items()},
        'original_compile_timeout_seconds': 20,
        'original_compile_capacity_bytes': CAPACITY,
        'old_209_use_unchanged_legacy_owners': True,
        'old_209_are_tests_of_resource_owners': False,
        'new_source_cold_qualified': False, 'production_activated': False,
        'single_native_executable_pipeline': False,
    }
    _write_new(output / 'build.json', (json.dumps(report, sort_keys=True, indent=2) + '\n').encode())
    return {'legacy': legacy_manifests, 'resource': resource_manifests}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_development(args.output, args.compiler, args.compiler_sha256), sort_keys=True))
