"""Author the complete current consumer source successor, never a native contract."""
from __future__ import annotations

import argparse
import base64
from difflib import SequenceMatcher
import gzip
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_final_consumer_successor as consumer


def git(*args):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT), *args],
        env={**os.environ, 'GIT_NO_LAZY_FETCH': '1'}, timeout=30)


def git_index(ref):
    head = git('rev-parse', ref).decode().strip()
    commit = git('cat-file', 'commit', head)
    tree = commit.splitlines()[0].decode().removeprefix('tree ')
    entries = {}
    for row in git('ls-tree', '-r', '-z', head).split(b'\0'):
        if row:
            metadata, name = row.split(b'\t', 1)
            mode, kind, oid = metadata.decode().split()
            entries[name.decode()] = {'mode': mode, 'kind': kind, 'blob': oid}
    result = {'head': head, 'tree': tree, 'commit_base64': base64.b64encode(commit).decode(), 'entries': entries}
    consumer.checked_git_index(result)
    return result


def blob(oid):
    raw = git('cat-file', 'blob', oid)
    consumer.require(consumer.git_hash('blob', raw) == oid, 'complete predecessor Git blob differs')
    return raw


def relation(name, before, after):
    """Compact complete byte splices, never a partial statement comparison."""
    left, right = before.splitlines(keepends=True), after.splitlines(keepends=True)
    def positions(lines):
        result = [0]
        for line in lines:
            result.append(result[-1] + len(line))
        return result
    a, b = positions(left), positions(right)
    edits = [{'old_offset': a[i], 'new_offset': b[k],
              'old_hex': before[a[i]:a[j]].hex(), 'new_hex': after[b[k]:b[l]].hex()}
             for kind, i, j, k, l in SequenceMatcher(None, left, right, autojunk=False).get_opcodes()
             if kind != 'equal']
    row = {'path': name, 'before': consumer.pin(before), 'after': consumer.pin(after), 'edits': edits}
    consumer.require(consumer.splices.project(after, row, reverse=True) == before
        and consumer.splices.project(before, row, reverse=False) == after,
        'complete source replay differs: ' + name)
    return row


def compressed(raw):
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode='wb', filename='', mtime=0, compresslevel=9) as output:
        output.write(raw)
    return stream.getvalue()


def generate(*, write=False, replace_pending=False):
    consumer.current.checked_document((ROOT / consumer.current.DOCUMENT).read_bytes())
    # A normal check must survive committing these authored files. HEAD is a
    # new source selection only for an explicit initial write or pending freeze.
    # The complete reader still checks actual bytes against the recorded base
    # plus the exact consumer and audit-support successor domains.
    source_ref = 'HEAD'
    if not write:
        bound_raw = (ROOT / consumer.PROFILE).read_bytes()
        consumer.require(consumer.PROFILE_PIN is not None and consumer.pin(bound_raw) == consumer.PROFILE_PIN,
                         'default source check requires its complete bound profile')
        bound = json.loads(bound_raw)
        consumer.require(bound['schema'] == consumer.SCHEMA and bound['status'] == consumer.STATUS
                         and bound['qualification'] == consumer.QUALIFICATION,
                         'default source check cannot select another qualification scope')
        source_ref = bound['source_base']['head']
    old_git, source_git = git_index(consumer.HISTORICAL_HEAD), git_index(source_ref)
    consumer.require(old_git['tree'] == consumer.HISTORICAL_TREE, 'sealed complete package tree differs')
    old, base = old_git['entries'], source_git['entries']
    before = {name: git('show', consumer.CONSUMER_BASE + ':' + name) for name in consumer.CONSUMERS}
    expected = consumer.compose_consumers(before)
    consumer.require(not replace_pending or write, 'pending replacement requires explicit write mode')
    for name in consumer.CONSUMERS:
        raw = (ROOT / name).read_bytes()
        consumer.require(raw in (before[name], expected[name]), 'consumer contains an unrelated source edit: ' + name)
        if write:
            (ROOT / name).write_bytes(expected[name])
        else:
            consumer.require(raw == expected[name], 'literal source migration is not authored: ' + name)
    changed = sorted(name for name in set(old) & set(base)
        if old[name] != base[name] and name not in consumer.CONSUMERS and name not in consumer.AUDIT_SUPPORT)
    retired = set(consumer.current.RETIRED)
    consumer.require(set(old) - set(base) == retired, 'source-base Git deletion domain differs')
    source_relations = {}
    for name in changed:
        raw = (ROOT / name).read_bytes()
        consumer.require(consumer.git_hash('blob', raw) == base[name]['blob'],
                         'source-base Git file differs from actual bytes: ' + name)
        source_relations[name] = relation(name, blob(old[name]['blob']), raw)
    retirement = json.loads((ROOT / consumer.current.previous.DOCUMENT).read_bytes())
    declared = {row['path']: row for row in retirement['deleted_native_sources']}
    retired_rows = {}
    for name in sorted(retired):
        consumer.require(not (ROOT / name).exists() and not (ROOT / name).is_symlink(),
                         'retired source remains physical: ' + name)
        raw = blob(old[name]['blob'])
        consumer.require(consumer.pin(raw) == {key: declared[name][key] for key in ('bytes', 'sha256')}
                         and old[name]['blob'] == declared[name]['git_blob'],
                         'retirement predecessor differs from the sealed package')
        retired_rows[name] = {'git_blob': old[name]['blob'], **consumer.pin(raw),
                             'base64': base64.b64encode(raw).decode()}
    added = sorted(set(base) - set(old) - set(consumer.AUDIT_SUPPORT))
    added_sources = {}
    for name in added:
        raw = (ROOT / name).read_bytes()
        consumer.require(consumer.git_hash('blob', raw) == base[name]['blob'],
                         'source-base Git addition differs from actual bytes: ' + name)
        added_sources[name] = consumer.pin(raw)
    history = {'schema': consumer.SCHEMA + '.history', 'historical_git': old_git,
        'source_base_git': source_git, 'source_relations': source_relations,
        'consumers': {name: relation(name, before[name], expected[name]) for name in consumer.CONSUMERS},
        'retired': retired_rows, 'added_sources': added_sources}
    history_raw = consumer.canonical(history)
    consumer.require(len(history_raw) <= consumer.MAX_BYTES, 'source archive exceeds the full-source ceiling')
    history_gzip = compressed(history_raw)
    authority = set(json.loads((ROOT / consumer.current.AUTHORITY).read_bytes())['paths'])
    old_map = json.loads((ROOT / consumer.current.CONTRACT).read_bytes())['source_identity']['files']
    native_changes = sorted(name for name in authority & set(old_map)
                            if consumer.pin((ROOT / name).read_bytes())['sha256'] != old_map[name])
    profile = {'schema': consumer.SCHEMA, 'status': consumer.STATUS,
        'consumer_base': consumer.CONSUMER_BASE,
        'historical_package': {'head': consumer.HISTORICAL_HEAD, 'tree': consumer.HISTORICAL_TREE,
                               'profile': {'path': consumer.previous.PROFILE, **consumer.previous.PROFILE_PIN}},
        'source_base': {key: source_git[key] for key in ('head', 'tree')},
        'source_base_is_native_production': False,
        'reader_template': consumer.pin(consumer.reader_template((ROOT / consumer.SELF).read_bytes())),
        'audit_support': {name: consumer.pin((ROOT / name).read_bytes()) for name in consumer.AUDIT_SUPPORT
                          if name not in (consumer.SELF, consumer.PROFILE, consumer.HISTORY)},
        'history': {'path': consumer.HISTORY, 'raw': consumer.pin(history_raw), 'compressed': consumer.pin(history_gzip)},
        'qualification': consumer.QUALIFICATION, 'native_existing_changed': native_changes,
        'retired_count': len(retired), 'surviving_source_relations': len(changed),
        'consumer_relations': len(consumer.CONSUMERS), 'source_base_additions': len(added),
        'native_source_count': len(authority), 'native_additions': list(consumer.current.ADDITIONS),
        'hosted_retirement_base_sources': 4828,
        'additional_audit_support_count': len(consumer.AUDIT_SUPPORT),
        'hosted_complete_source_count': 4828 + len(consumer.AUDIT_SUPPORT),
        'python_installation_authorized_by_native_contract': False,
        'audit_support_is_construction_input': True, 'audit_support_is_native_product_input': False}
    raw = consumer.canonical(profile)
    path = ROOT / consumer.PROFILE
    if write:
        if path.exists() and path.read_bytes() != raw:
            prior = json.loads(path.read_bytes())
            consumer.require(replace_pending and consumer.pin(path.read_bytes()) == consumer.PROFILE_PIN
                and prior['status'] == consumer.STATUS and prior['qualification'] == consumer.QUALIFICATION
                and consumer.pin((ROOT / consumer.HISTORY).read_bytes()) == prior['history']['compressed'],
                'refuse replacing a different or admitted profile; an explicit pending re-freeze is required')
        (ROOT / consumer.HISTORY).write_bytes(history_gzip)
        path.write_bytes(raw)
        reader = ROOT / consumer.SELF
        updated, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
            ('PROFILE_PIN = ' + repr(consumer.pin(raw))).encode(), reader.read_bytes())
        consumer.require(count == 1, 'one complete current-consumer profile pin required')
        reader.write_bytes(updated)
    else:
        consumer.require(path.read_bytes() == raw and (ROOT / consumer.HISTORY).read_bytes() == history_gzip
                         and consumer.PROFILE_PIN == consumer.pin(raw), 'complete current source relation is stale')
    return {'schema': consumer.SCHEMA, 'status': consumer.STATUS, 'profile': consumer.pin(raw),
            'historical_blobs': len(retired_rows), 'historical_blob_bytes': sum(row['bytes'] for row in retired_rows.values()),
            'surviving_source_relations': len(changed), 'consumer_relations': len(consumer.CONSUMERS),
            'source_base_additions': len(added), 'native_existing_changed': len(native_changes),
            'hosted_retirement_base_sources': 4828, 'additional_audit_support_count': len(consumer.AUDIT_SUPPORT),
            'hosted_complete_source_count': 4828 + len(consumer.AUDIT_SUPPORT),
            'history_raw_bytes': len(history_raw), 'history_compressed_bytes': len(history_gzip),
            'qualification': consumer.QUALIFICATION}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--replace-pending', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate(write=args.write, replace_pending=args.replace_pending), sort_keys=True))


if __name__ == '__main__':
    main()
