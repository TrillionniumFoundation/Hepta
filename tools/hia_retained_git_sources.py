"""Complete bounded historical source data with offline Git-object proofs."""
from __future__ import annotations
import base64
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
import zlib

SCHEMA = 'hepta.hia.retained-git-source-data.v1'


def require(value, message):
    if not value:
        raise ValueError('retained Git source: ' + message)


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def identifier(kind, raw):
    return sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def packed(raw):
    require(type(raw) is bytes and len(raw) <= 8 << 20, 'complete bounded bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'data': base64.b64encode(zlib.compress(raw, 9)).decode()}


def unpack(row):
    require(type(row) is dict and type(row.get('data')) is str and len(row['data']) <= 12 << 20,
            'bounded source encoding required')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(base64.b64decode(row['data'], validate=True), (8 << 20) + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and type(row['bytes']) is int and len(raw) == row['bytes'] <= 8 << 20
            and sha256(raw).hexdigest() == row['sha256'], 'complete source bytes differ')
    return raw


def entries(raw):
    rows, pos = {}, 0
    while pos < len(raw):
        stop = raw.index(b'\0', pos)
        mode, name = raw[pos:stop].decode().split(' ', 1)
        require(name not in rows and name not in ('', '.', '..') and '/' not in name
                and len(raw) - stop >= 21, 'Git tree membership differs')
        rows[name] = mode, raw[stop + 1:stop + 21].hex()
        pos = stop + 21
    return rows


def resolve(root, path, tree):
    parts = path.split('/')
    require(all(part not in ('', '.', '..') for part in parts), 'ordinary relative path required')
    current = root
    for index, part in enumerate(parts):
        mode, current = entries(tree(current))[part]
        require(index == len(parts) - 1 or mode == '40000', 'source parent is not a tree')
    return mode, current


def capture(repo, commit, paths):
    repo = Path(repo).resolve(strict=True)
    require(len(set(paths)) == len(paths) and paths, 'complete distinct source inventory required')
    environment = {**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0',
                   'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_SYSTEM': '/dev/null'}
    def object_bytes(kind, value):
        raw = subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo),
                                       'cat-file', kind, value], env=environment, timeout=30)
        require(identifier(kind, raw) == value, 'actual Git object differs')
        return raw
    raw = object_bytes('commit', commit)
    root_line = raw.split(b'\n', 1)[0].decode().split(' ')
    require(len(root_line) == 2 and root_line[0] == 'tree', 'commit root is absent')
    root = root_line[1]
    objects = {commit: {'kind': 'commit', **packed(raw)}}
    def tree(value):
        body = object_bytes('tree', value)
        objects[value] = {'kind': 'tree', **packed(body)}
        return body
    sources = {}
    for path in paths:
        mode, blob = resolve(root, path, tree)
        require(mode in ('100644', '100755'), 'retained source must be an ordinary Git file')
        sources[path] = {'mode': mode, 'git_blob': blob, **packed(object_bytes('blob', blob))}
    return {'schema': SCHEMA, 'commit': commit, 'root_tree': root, 'objects': objects,
            'sources': sources, 'historical_tests_executed': False,
            'native_qualification_transferred': False, 'whole_native_delivery_qualified': False}


def read(raw, *, commit, paths):
    require(type(raw) is bytes and len(raw) <= 16 << 20, 'bounded complete archive required')
    value = json.loads(raw)
    require(wire(value) == raw and type(value) is dict and set(value) == {'schema', 'commit',
            'root_tree', 'objects', 'sources', 'historical_tests_executed',
            'native_qualification_transferred', 'whole_native_delivery_qualified'}
            and value['schema'] == SCHEMA and value['commit'] == commit
            and set(value['sources']) == set(paths) and len(set(paths)) == len(paths)
            and all(value[name] is False for name in ('historical_tests_executed',
                'native_qualification_transferred', 'whole_native_delivery_qualified')),
            'archive scope or qualification differs')
    decoded = {}
    for key, row in value['objects'].items():
        require(set(row) == {'kind', 'bytes', 'sha256', 'data'} and row['kind'] in ('commit', 'tree'),
                'Git object fields differ')
        body = unpack(row)
        require(identifier(row['kind'], body) == key, 'offline Git object identity differs')
        decoded[key] = body
    require(value['objects'][commit]['kind'] == 'commit'
            and decoded[commit].split(b'\n', 1)[0] == ('tree ' + value['root_tree']).encode(),
            'complete commit/tree relation differs')
    def tree(key):
        require(value['objects'][key]['kind'] == 'tree', 'source parent kind differs')
        return decoded[key]
    result = {}
    for path, row in value['sources'].items():
        require(set(row) == {'mode', 'git_blob', 'bytes', 'sha256', 'data'}
                and row['mode'] in ('100644', '100755'), 'source fields or mode differ')
        body = unpack(row)
        require(resolve(value['root_tree'], path, tree) == (row['mode'], row['git_blob'])
                and identifier('blob', body) == row['git_blob'], 'complete Git source binding differs')
        result[path] = body
    return result
