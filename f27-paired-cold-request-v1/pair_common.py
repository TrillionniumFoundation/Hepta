"""Owned data and Git helpers for the unchanged original cold ABBA gate."""
from pathlib import Path
import hashlib
import json
import os
import stat
import struct
import subprocess

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f27-paired-cold-a0c846c577cc-v1')
REFERENCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1/frozen-source')
VENV = REFERENCE.parent / 'package-venv-v1/bin'
AUTHORED = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2/source')
AUTHOR_EVIDENCE = AUTHORED.parent / 'source-authoring-v2/evidence'
F26 = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
F26_TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
F27 = '1d17ce8134866bf737cbdb595f7779a735153e21'
F27_TREE = '54b331580154dbe37902e4cba9ac246a026d9b46'
SOURCE_BEFORE_SHA = '5a7cd5c6b32d16e7bd9c8114747d155d4f1da852969754dba1631d475f8121cd'
SOURCE_AFTER_SHA = '4d58cbaf417334a4aea4e1ce07329992025f3bc352ae183e827d3a2d58e5fb99'
AUTHOR_REPORT_SHA = '090832b6040d68d0725d71784782eb89857699e8a763615bfb6fe368fc78f764'
ORIGINAL_COLD_SHA = '7088d078d3f7c5e8f59dd16a343b89b2fc46e8135fdef60545d544eb844f7dce'
OWNER_SOURCE_SHA = '15cc60850ab6514f7123c0e3fda7fe762ca46415a0da3f026d0b8f1b00152954'
STAMP_FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
GIT_ENV = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1'}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def object_id(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def write_new(path, raw):
    assert path.is_relative_to(BASE)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert path.read_bytes() == raw


def save_new(path, value):
    write_new(path, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def physical(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, str(path)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(before.st_size + 1)
        after = os.fstat(fd)
        stamp = lambda st: tuple(getattr(st, key) for key in STAMP_FIELDS)
        assert len(raw) == before.st_size and stamp(before) == stamp(after) == stamp(path.lstat()), str(path)
        return raw, stamp(before)
    finally:
        os.close(fd)


def git(root, *args, data=None, timeout=60):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(root), *args],
                                   env=GIT_ENV, input=data, timeout=timeout)


def check_files(root, rows):
    stamps = []
    for row in rows:
        raw, stamp = physical(root / row['path'])
        assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}, row['path']
        assert stat.S_IMODE(stamp[2]) == {'100644': 0o644, '100755': 0o755}[row['mode']], row['path']
        stamps.append({'path': row['path'], 'stamp': stamp})
    return stamps


def clean(root, head, tree):
    assert git(root, 'rev-parse', 'HEAD').decode().strip() == head
    assert git(root, 'rev-parse', 'HEAD^{tree}').decode().strip() == tree
    assert git(root, 'status', '--porcelain', '--untracked-files=all').strip() == b''


def trees(rows):
    top = {}
    for row in rows:
        parts = row['path'].split('/')
        assert parts and all(part not in ('', '.', '..') for part in parts)
        assert row['mode'] in ('100644', '100755')
        node = top
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = row['mode'], row['git_blob']
    objects = {}
    def encode(node):
        entries = []
        for name, value in node.items():
            mode, oid = ('40000', encode(value)) if isinstance(value, dict) else value
            entries.append((name.encode() + (b'/' if mode == '40000' else b''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
        raw = b''.join(value for _, value in sorted(entries))
        oid = object_id('tree', raw)
        assert oid not in objects or objects[oid] == raw
        objects[oid] = raw
        return oid
    return encode(top), objects


def read_author_inputs():
    raw_before, _ = physical(AUTHOR_EVIDENCE / 'source-before.json')
    raw_after, _ = physical(AUTHOR_EVIDENCE / 'source-after.json')
    report, _ = physical(AUTHOR_EVIDENCE / 'report.json')
    assert pin(raw_before)['sha256'] == SOURCE_BEFORE_SHA
    assert pin(raw_after)['sha256'] == SOURCE_AFTER_SHA
    assert pin(report)['sha256'] == AUTHOR_REPORT_SHA
    before, after, author = map(json.loads, (raw_before, raw_after, report))
    assert len(before) == 8602 and len(after) == 8603
    assert sum(row['bytes'] for row in before) == 563875787
    assert sum(row['bytes'] for row in after) == 563934058
    assert trees(before)[0] == F26_TREE and trees(after)[0] == F27_TREE
    assert author['passed'] is True and author['actual_complete_source_tree'] == F27_TREE
    assert author['whole_cold_qualified'] is False
    return before, after


def derived_inventory(source, delivery, expected_tree):
    mapping = {row['path']: dict(row) for row in source}
    assert len(delivery) == 13 and len({row['path'] for row in delivery}) == 13
    for row in delivery:
        name = row['path']
        assert name in mapping and name.startswith(('native/bootstrap/linux-x86_64/', 'native/frontend/linux-x86_64/'))
        mapping[name] = {key: row[key] for key in ('path', 'mode', 'bytes', 'sha256', 'git_blob')}
    result = [mapping[name] for name in sorted(mapping)]
    assert trees(result)[0] == expected_tree
    return result


def owner(raw):
    """Strict data interpretation of original 37283df71cac4ed842bd8545f56c7ee159452094."""
    assert len(raw) >= 256 and raw[:8] == b'HIACOR01'
    w = struct.unpack_from('<32Q', raw)
    assert w[18] <= 4096 and w[16] <= 16384
    assert len(raw) == 256 + w[18] * 48 + w[16] * 40
    assert w[6:8] == (180, 3000000000) and w[25:] == (4096, 16384, 65536, 1, 0, 0, 0)
    assert w[5] == w[4] + 180000000000 and w[20] == w[19] + 3000000000
    assert w[4] <= w[19] <= w[23] <= w[20]
    children = [struct.unpack_from('<6Q', raw, 256 + i * 48) for i in range(w[18])]
    events = [struct.unpack_from('<5Q', raw, 256 + w[18] * 48 + i * 40) for i in range(w[16])]
    identities = {(child[0], child[1]): child for child in children}
    assert len(identities) == len(children)
    assert all(child[4] == w[2] and child[5] & 2 and child[5] <= 3 for child in children)
    assert all(w[4] <= event[1] <= w[23] and 1 <= event[0] <= 5 for event in events)
    assert [event[1] for event in events] == sorted(event[1] for event in events)
    assert sum(event[0] == 1 and event[2] == w[8] and event[3:] == (0, 0) for event in events) == 1
    assert sum(event[0] == 3 and event[2] == w[8] for event in events) == w[11]
    for key, child in identities.items():
        assert sum(event[0] == 2 and (event[2], event[3]) == key and event[4] == child[2] for event in events) == 1
        assert sum(event[0] == 5 and (event[2], event[3]) == key for event in events) == 1
        assert sum(event[0] == 4 and (event[2], event[3]) == key and event[4] == 9 for event in events) == bool(child[5] & 1)
    assert all((event[2], event[3]) in identities for event in events if event[0] in (2, 4, 5))
    reaps = [event for event in events if event[0] == 5 and event[2] == w[8]]
    assert len(reaps) == 1 and reaps[0][4] == w[9]
    derived = 0
    if w[9] != 0 or w[11] != 1 or w[22] != 1:
        derived = 1
    if w[10] != 0:
        derived = 2
    if w[15] != 0:
        derived = 3
    if w[14] != 0:
        derived = 4
    if w[12] != 1 or w[13] != 1 or w[21] != 0 or w[17] != 0:
        derived = 5
    assert w[1] == derived
    assert w[12:16] == (1, 1, 0, 0) and w[17] == 0 and w[21:23] == (0, 1) and w[24] == 0
    if w[10]:
        assert w[19] >= w[5]
    else:
        assert w[19] <= w[5]
    return {**pin(raw), 'header_u64': list(w), 'children_u64': children, 'events_u64': events,
            'status': w[1], 'request_wall_ns': w[19] - w[4], 'cleanup_wall_ns': w[23] - w[19],
            'success': w[1] == 0, 'timed_out': bool(w[10]), 'complete_identity_reaps': True,
            'final_children_empty': True, 'kernel_echild': True}
