"""Author complete, explicit merged-source predecessors for historical controls.

This development author reads the selected source and the fixed D Git objects.
Its output grants no current product qualification.  The generated relation and
its reader pin must be reviewed and committed before a retained gate uses them.
"""
from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import zlib

ROOT = Path(__file__).resolve().parents[1]
BASE = 'd5e29598a4834e65e283099c20b3cfb6cb69c0e2'
OUTPUT = 'tests/fixtures/hia_merge_source_predecessors_v2.json'
READER = 'tools/hia_merge_source_history_v2.py'
FIXED_READERS = (
    'tools/hia_agent_deadline_source_history.py',
    'tools/hia_behavior_source_history.py',
    'tools/hia_bootstrap_carrier_predecessor.py',
    'tools/hia_bootstrap_source_history.py',
    'tools/hia_frozen_component_sources.py',
    'tools/hia_source8_builder_history.py',
    'tools/hia_source8_dispatch_binding_history.py',
    'tools/qualify_hia_current_source_generation.py',
)


def identity(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()}


def middle(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'zlib_base64': b64encode(zlib.compress(raw, 9)).decode('ascii')}


def difference(previous, current):
    assert previous != current
    prefix = 0
    while prefix < min(len(previous), len(current)) and previous[prefix] == current[prefix]:
        prefix += 1
    suffix = 0
    while (suffix < min(len(previous), len(current)) - prefix
           and previous[len(previous) - suffix - 1] == current[len(current) - suffix - 1]):
        suffix += 1
    return {'prior': identity(previous), 'current': identity(current),
            'prefix_bytes': prefix, 'suffix_bytes': suffix,
            'prior_middle': middle(previous[prefix:len(previous) - suffix]),
            'current_middle': middle(current[prefix:len(current) - suffix])}


def generate(source):
    def git(*args):
        return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', *args],
                                       cwd=source, timeout=60)
    tree = {}
    for row in git('ls-tree', '-r', '-z', BASE).split(b'\0'):
        if row:
            meta, name = row.split(b'\t', 1)
            mode, kind, blob = meta.decode('ascii').split()
            assert kind == 'blob' and mode in ('100644', '100755')
            tree[name.decode('utf-8')] = blob
    changed = git('diff', '--name-only', '-z', BASE).split(b'\0')
    entries = {}
    captured = {}
    for item in changed:
        if not item:
            continue
        name = item.decode('utf-8')
        # New files have no D predecessor.  Delivery receipts and old audit
        # archives stay actual inputs.  The unchanged legacy branch of the
        # current reader remains the executing reader in either data view.
        if (name not in tree or name == 'tools/hia_current_source_generation.py'
                or name.startswith(('native/', 'docs/evidence/'))):
            continue
        path = source / name
        assert path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1, name
        current = path.read_bytes()
        previous = git('cat-file', 'blob', tree[name])
        assert identity(previous)['git_blob'] == tree[name]
        if current != previous:
            entries[name] = difference(previous, current)
            captured[name] = current
    unchanged = {}
    for name in FIXED_READERS:
        raw = (source / name).read_bytes()
        assert identity(raw)['git_blob'] == tree[name], name
        unchanged[name] = identity(raw)
        captured[name] = raw
    assert 1 <= len(entries) <= 128 and 'hepta/hia_agent_service.py' in entries
    assert not set(entries).intersection(unchanged)
    old_path = source / 'tests/fixtures/hia_merge_source_predecessors_v1.json'
    old_raw = old_path.read_bytes()
    assert len(old_raw) == 1085174
    assert sha256(old_raw).hexdigest() == '652b8b08105ba151e1dc603519462a499125e34944f6fca0a33aad089ee032bf'
    old = json.loads(old_raw)
    assert old['schema'] == 'hepta.hia.merged-source-predecessors.v1'
    assert len(old['entries']) == 75 and set(old['entries']) <= set(entries)
    assert old['unchanged_readers'] == unchanged
    assert all(entries[name]['prior'] == row['prior'] for name, row in old['entries'].items())
    captured['tests/fixtures/hia_merge_source_predecessors_v1.json'] = old_raw
    assert all((source / name).read_bytes() == raw for name, raw in captured.items())
    value = {'schema': 'hepta.hia.merged-source-predecessors.v2',
             'scope': 'EXPLICIT_MERGED_SOURCE_TO_RETAINED_D_SOURCE_CONTROLS',
             'predecessor_commit': BASE, 'entries': dict(sorted(entries.items())),
             'unchanged_readers': dict(sorted(unchanged.items())),
             'historical_methods_modified': False, 'current_product_qualified': False}
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    if source != ROOT:
        raise ValueError('run the author from the selected source checkout')
    raw = generate(source)
    target = source / OUTPUT
    if args.check:
        if target.read_bytes() != raw:
            raise ValueError('merged source relation differs from the reviewed current files')
    else:
        target.write_bytes(raw)
    print(json.dumps({'path': OUTPUT, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                      'entries': len(json.loads(raw)['entries']),
                      'whole_current_product_qualified': False}))


if __name__ == '__main__':
    main()
