"""Compile the experimental typed-workspace HIA owner with a pinned native compiler.

This explicitly named development build reuses existing native compiler bytes.
It grants no matching-source cold or release qualification for the new files.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

SOURCE = 'examples/hia_bootstrap/core_typed_workspace.hepta'
AUTHORING = 'tools/generate_hia_typed_workspace.py'
BRIDGE = 'hepta/hia_typed_workspace_native.py'
SCHEMA = 'hepta.hia.typed-workspace-native.v1'


def _physical(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _read(path, limit):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
            raise ValueError('development input must be bounded regular single-link data')
        chunks, remaining = [], before.st_size + 1
        while remaining:
            raw = os.read(fd, min(65536, remaining))
            if not raw:
                break
            chunks.append(raw);remaining -= len(raw)
        body = b''.join(chunks)
        if len(body) != before.st_size or _physical(os.fstat(fd)) != _physical(before):
            raise ValueError('development input changed while read')
        if _physical(path.lstat()) != _physical(before):
            raise ValueError('development input path changed while read')
        return body, _physical(before)
    finally:
        os.close(fd)


def _write_new(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    captured, _ = _read(path, len(raw))
    if captured != raw:
        raise ValueError('development output readback differs')


def build_development(output, compiler, expected_compiler_sha256):
    from tools.qualify_hia_selfhost import CAPACITY, compile_stage

    if (type(expected_compiler_sha256) is not str or len(expected_compiler_sha256) != 64
            or any(c not in '0123456789abcdef' for c in expected_compiler_sha256)):
        raise ValueError('an exact expected native compiler SHA256 is required')
    output, compiler = Path(output), Path(compiler)
    paths = (ROOT / SOURCE, ROOT / AUTHORING, ROOT / BRIDGE,
             ROOT / 'tools/build_hia_typed_workspace.py',
             ROOT / 'tools/qualify_hia_selfhost.py', ROOT / 'tools/hia_selfhost_child.py')
    captures = {path: _read(path, CAPACITY) for path in paths}
    compiler_before = _read(compiler, CAPACITY)
    if sha256(compiler_before[0]).hexdigest() != expected_compiler_sha256:
        raise ValueError('development compiler differs from its explicit pin')
    source = captures[ROOT / SOURCE][0]
    output.mkdir(mode=0o700)
    # Original disposable native child, original 20-second invocation, 1 MiB
    # source/output/workspace, and original complete receipt admission remain.
    image, receipt = compile_stage(output, 'typed-workspace', compiler, source)
    image_bytes, _ = _read(image, CAPACITY)
    if (len(image_bytes) != receipt.get('produced_bytes')
            or sha256(image_bytes).hexdigest() != receipt.get('produced_sha256')):
        raise ValueError('development image differs from the native compile receipt')
    if any(_read(path, CAPACITY) != capture for path, capture in captures.items()):
        raise ValueError('development build source changed')
    if _read(compiler, CAPACITY) != compiler_before:
        raise ValueError('development compiler changed')
    manifest = {'schema': SCHEMA, 'source_sha256': sha256(source).hexdigest(),
                'image_path': image.name, 'image_sha256': sha256(image_bytes).hexdigest(),
                'compiler_sha256': expected_compiler_sha256}
    report = {
        'schema': 'hepta.hia.typed-workspace-development-build.v1',
        'scope': 'DEVELOPMENT_ONLY_NOT_MATCHING_SOURCE_COLD',
        'manifest': manifest, 'native_compile_receipt': receipt,
        'inputs': {path.relative_to(ROOT).as_posix(): {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
                   for path, (raw, _) in captures.items()},
        'compiler_sha256': expected_compiler_sha256,
        'compiler_physical': list(compiler_before[1]),
        'new_owner_compiled_by_existing_native_image': True,
        'host_type_resolver_used': False,
        'new_source_cold_qualified': False, 'production_activated': False,
    }
    _write_new(output / 'manifest.json', (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode())
    _write_new(output / 'build.json', (json.dumps(report, sort_keys=True, indent=2) + '\n').encode())
    return output / 'manifest.json'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(build_development(args.output, args.compiler, args.compiler_sha256))
