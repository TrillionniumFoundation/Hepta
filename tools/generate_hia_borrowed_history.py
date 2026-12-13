"""Preserve complete original borrowed draft sources with offline Git proofs."""
from __future__ import annotations
import argparse
import base64
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
import zlib

COMMIT = '33bc191ca295e12ed76ba5a9aa47ca5d87f0d752'
FIXTURE = 'tests/fixtures/hia_borrowed_draft_history_v1.json'
SOURCES = (
    'docs/HIA_BORROWED_MODULES_V1.md',
    'examples/hia_bootstrap/selfhost.hepta',
    'hepta/hia_borrowed_module_native.py', 'hepta/hia_borrowed_modules.py',
    'hepta/hia_scalar_helper_module_frontend_native.py', 'hepta/hia_scalar_helper_modules.py',
    'tests/hia_borrowed_owned_adapter.py', 'tests/test_hia_borrowed_modules_native.py',
    'tests/test_hia_scalar_helper_modules_native.py',
    'tools/build_hia_borrowed_module_frontend.py', 'tools/build_hia_borrowed_module_linker.py',
    'tools/build_hia_borrowed_module_object.py', 'tools/build_hia_scalar_helper_module_frontend.py',
    'tools/build_hia_scalar_helper_module_object.py', 'tools/compile_hia_borrowed_modules.py',
    'tools/compile_hia_scalar_helper_modules.py', 'tools/generate_hia_borrowed_module_frontend.py',
    'tools/generate_hia_borrowed_module_linker.py', 'tools/generate_hia_borrowed_module_object.py',
    'tools/generate_hia_scalar_helper_module_frontend.py', 'tools/generate_hia_scalar_helper_module_object.py',
    'tools/generate_hia_scalar_module_object.py', 'tools/generate_hia_selfhost.py',
    'tools/hia_selfhost_effects.py', 'tools/hia_compiler_borrowed_workspace.py',
)
BORROWED_ASSETS = tuple('examples/hia_bootstrap/borrowed_module_' + name + '.hepta'
                        for name in ('frontend', 'object', 'linker'))


def git_id(kind, raw):
    return sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def packed(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'data_zlib_base64': base64.b64encode(zlib.compress(raw, 9)).decode()}


def generate(repo):
    repo = Path(repo).resolve(strict=True)
    env = {**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0',
           'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_SYSTEM': '/dev/null'}
    def read(kind, name):
        raw = subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo),
                                       'cat-file', kind, name], env=env, timeout=30)
        if len(raw) > 8 << 20:
            raise ValueError('retained source object exceeds the archive bound')
        return raw
    commit_raw = read('commit', COMMIT)
    if git_id('commit', commit_raw) != COMMIT:
        raise ValueError('original borrowed commit differs')
    tree = commit_raw.split(b'\n', 1)[0].decode().split(' ')
    if len(tree) != 2 or tree[0] != 'tree':
        raise ValueError('original borrowed commit tree is absent')
    root_tree = tree[1]
    objects = {COMMIT: {'kind': 'commit', **packed(commit_raw)}}
    def entries(identifier):
        raw = read('tree', identifier)
        if git_id('tree', raw) != identifier:
            raise ValueError('retained Git tree differs')
        objects[identifier] = {'kind': 'tree', **packed(raw)}
        result, pos = {}, 0
        while pos < len(raw):
            stop = raw.index(b'\0', pos)
            mode, name = raw[pos:stop].decode().split(' ', 1)
            if name in result or len(raw) - stop < 21:
                raise ValueError('retained Git tree inventory differs')
            result[name] = mode, raw[stop + 1:stop + 21].hex()
            pos = stop + 21
        return result
    def resolve(path):
        identifier = root_tree
        for index, part in enumerate(path.split('/')):
            row = entries(identifier).get(part)
            if row is None:
                return None
            mode, identifier = row
            if index < len(path.split('/')) - 1 and mode != '40000':
                raise ValueError('retained source path crosses a non-tree')
        return mode, identifier
    files = {}
    for name in SOURCES:
        row = resolve(name)
        if row is None or row[0] not in ('100644', '100755'):
            raise ValueError('complete retained source is absent: ' + name)
        raw = read('blob', row[1])
        if git_id('blob', raw) != row[1]:
            raise ValueError('retained source blob differs: ' + name)
        files[name] = {'mode': row[0], 'git_blob': row[1], **packed(raw)}
    absent = [name for name in BORROWED_ASSETS if resolve(name) is None]
    if absent != list(BORROWED_ASSETS):
        raise ValueError('original draft generated-asset boundary differs')
    return {'schema': 'hepta.hia.borrowed-draft-history.v1', 'commit': COMMIT,
            'root_tree': root_tree, 'git_objects': objects, 'sources': files,
            'absent_generated_assets': absent,
            'classification': 'COMPLETE_PROTOTYPE_SOURCE_WITHOUT_GENERATED_BORROWED_HIA_ASSETS',
            'historical_tests_executed': False, 'native_qualification_transferred': False,
            'whole_native_delivery_qualified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = (json.dumps(generate(args.root), sort_keys=True, separators=(',', ':')) + '\n').encode()
    path = args.root / FIXTURE
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit('complete borrowed history archive differs')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    print(json.dumps({'path': FIXTURE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}))
