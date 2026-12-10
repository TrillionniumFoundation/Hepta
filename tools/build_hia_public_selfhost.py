"""Build the explicit public selfhost component from real native calls.

This builder deliberately cannot issue a cold or default-distribution claim.
The retained B3 compiles each current HIA source; the current HIA packer emits
the complete three-role executable. The host container oracle only compares.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta.hia_public_program_selfhost import (
    COMPILER, PROFILE, SCHEMA, TARGET, SOURCE_FILES, NativePublicCompiler,
)
from tools.generate_hia_public_selfhost_cli import MAGIC, METADATA, ROLES, CONTAINER_CAPACITY
from tools.qualify_hia_selfhost import compile_stage, invoke
from tools.build_hia_source_build import _check_pack_output

ROLE_SOURCES = {'admission': 'examples/hia_bootstrap/core_admission.hepta',
    'frontend': 'examples/hia_bootstrap/core_public_json_frontend.hepta',
    'packer': 'examples/hia_bootstrap/core_public_json_cli_packer.hepta'}
BUILD_SOURCES = ('tools/build_hia_public_selfhost.py',
    'tools/generate_hia_public_selfhost_cli.py', 'tools/generate_hia_public_selfhost_frontend.py',
    'tools/generate_hia_core_json_frontend.py', 'tools/generate_hia_primitive_selfhost_frontend.py')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def expected_container(images, metadata):
    prefix = bytearray.fromhex(metadata['prefix_hex'])
    result = prefix + b''.join(images[role] for role in ROLES)
    struct.pack_into('<2Q', result, 96, len(result), len(result))
    offsets = {}
    offset = len(prefix)
    for role in ROLES:
        offsets[role] = offset
        offset += len(images[role])
    for row in metadata['calls']:
        hole = row['offset']
        if prefix[hole - 1:hole + 4] != b'\xe8' + bytes(4):
            raise ValueError('fixed transport call hole differs')
        struct.pack_into('<I', result, hole, offsets[row['role']] - hole - 4)
    return bytes(result)


def build(output, compiler):
    output, compiler = Path(output).absolute(), Path(compiler).absolute()
    if output.exists():
        raise ValueError('new component output directory required')
    compiler_raw = compiler.read_bytes()
    if pin(compiler_raw) != COMPILER:
        raise ValueError('retained current compiler bytes differ')
    captured = {name: (ROOT / name).read_bytes() for name in (*SOURCE_FILES, *BUILD_SOURCES)}
    metadata = json.loads(captured[METADATA])
    if metadata['packer_source_sha256'] != sha256(captured[ROLE_SOURCES['packer']]).hexdigest():
        raise ValueError('packer source differs from its transport declaration')
    output.mkdir(mode=0o700)
    report = {'schema': 'hepta.hia.public-selfhost-component-build.v1', 'passed': False,
        'profile': PROFILE, 'compiler': COMPILER, 'source_inputs': {k: pin(v) for k, v in captured.items()},
        'stages': [], 'matching_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'default_profile_changed': False, 'compiler_capacity_increased': False}
    images, paths, products = {'compiler': compiler_raw}, {}, {}

    def unchanged():
        if compiler.read_bytes() != compiler_raw or any((ROOT / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError('actual component source changed')
        if any(path.read_bytes() != raw for path, raw in products.items()):
            raise ValueError('actual component product changed')

    def save():
        (output / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')

    save()
    try:
        for role, source in ROLE_SOURCES.items():
            unchanged()
            path, receipt = compile_stage(output, role, compiler, captured[source], workspace_fill=0xa5)
            raw = path.read_bytes()
            images[role], paths[role], products[path] = raw, path, raw
            report['stages'].append({'role': role, 'source': source, 'image': pin(raw), 'native_receipt': receipt})
            unchanged()
            save()
        windows, receipts = [], []
        for window, members in enumerate((ROLES[:2], ROLES[2:])):
            frame = struct.pack('<8Q', MAGIC, 1, 3, window, *(len(images[role]) for role in ROLES), 0)
            frame += b''.join(images[role] for role in members)
            receipt, output_bytes = invoke(output, 'container-' + str(window), paths['packer'], frame)
            windows.append(_check_pack_output(receipt, output_bytes, artifact=images['packer'], source=frame))
            receipts.append(receipt)
            unchanged()
        executable = b''.join(windows)
        if executable != expected_container(images, metadata):
            raise ValueError('actual HIA container differs from its complete independent byte oracle')
        path = output / 'hia-public-selfhost'
        path.write_bytes(executable)
        path.chmod(0o500)
        products[path] = executable
        manifest = {'schema': SCHEMA, 'profile': PROFILE, 'target': TARGET,
            'executable_path': path.name, 'executable_bytes': len(executable),
            'executable_sha256': sha256(executable).hexdigest(), 'compiler': COMPILER,
            'packer_sha256': sha256(images['packer']).hexdigest(),
            'components': {role: pin(images[role]) for role in ROLES},
            'sources': {name: sha256(captured[name]).hexdigest() for name in SOURCE_FILES},
            'cold_report_sha256': None, 'whole_native_delivery_qualified': False}
        manifest_path = output / 'manifest.json'
        raw = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
        manifest_path.write_bytes(raw)
        products[manifest_path] = raw
        unchanged()
        NativePublicCompiler(manifest_path, sha256(raw).hexdigest()).check()
        report.update(passed=True, manifest=pin(raw), executable=pin(executable),
            container_native_receipts=receipts, source_inputs_unchanged=True,
            complete_native_container_matches_independent_oracle=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        save()
    return manifest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output, args.compiler))


if __name__ == '__main__':
    main()
