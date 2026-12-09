#!/usr/bin/env python3
"""Create an explicit v2 D-history fixture from two pinned, read-only sources.

This is a data author. It does not execute tests, import Hepta, invoke Git,
construct a cold product, or change either source tree.
"""
from base64 import b64decode, b64encode
from hashlib import sha1, sha256
from pathlib import Path
import json
import os
import re
import stat
import time
import traceback
import zlib

BASE = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-final-F5-source-controls-v1/source')
SOURCE = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-S6-native1918-recovery-preparation-v3/source')
OUT = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-S6-history-v2-data-author-v1')
AUTHOR_OUTPUT = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-S6-native1918-recovery-author-v5')
PROTOCOL = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-S6-native1918-recovery-protocol-v3')
D_TABLE = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-S6-D-FULL-BLOBS-v1.tsv')
FUTURE = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-S6-history-v2-FUTURE-26.exact.json')
F5 = '18fe607db5f0c0b0b1ff950c7115e5d15e282095'
F5_TREE = 'd7a247203c0a9237d73e170483f6de5a1235ad39'
D = 'd5e29598a4834e65e283099c20b3cfb6cb69c0e2'
D_TREE = 'c676011df0d5e6edf312fffcc1f7d4927582d47e'
CURRENT_TREE = '52c9db2b22909119299e14105f287a097b44b6af'
OLD_FIXTURE = 'tests/fixtures/hia_merge_source_predecessors_v1.json'
NEW_FIXTURE = 'tests/fixtures/hia_merge_source_predecessors_v2.json'
OLD_READER = 'tools/hia_merge_source_history.py'
OLD_GENERATOR = 'tools/generate_hia_merge_source_history.py'
SERVICE = 'hepta/hia_agent_service.py'
MAXIMUM_FILE_BYTES = 67108864
MAXIMUM_ENTRIES = 128
PINS = {
    'base_map': (2755863, '4c23c067b832854d15d17d33677ac0df11ebf64428c26ff6bfbe527534853caf'),
    'current_map': (2766522, 'e5d2efb0c71b254d317ee9d6c018aeffb2f4ecf198eb821d06798a942b175eb7'),
    'D_table': (890442, '7a7a34f9cd86b37e2c3fb8d41817dc29862e49a6efac85dbd5611d0e58837282'),
    'future': (7065, '3ee3d5535428a976d69c89ee70a59cdcadd0882af3e4167a0dce219a5b140d6e'),
    'old_fixture': (1085174, '652b8b08105ba151e1dc603519462a499125e34944f6fca0a33aad089ee032bf'),
    'old_reader': (27892, '08deefec4b07770107aa55bdf585a51976f8913bced96c42576d2797fe693330'),
    'old_generator': (5410, '033a86841342764bc7e99afc14efe40b9551dbbacc19583abb68a04a90754d30'),
}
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
START = time.monotonic()
DEADLINE = START + 300
HELD = {}
DIRECTORIES = {}
OUTPUTS = {}

def require(value, message):
    if not value:
        raise ValueError(message)

def tick():
    require(time.monotonic() < DEADLINE, 'data author exceeded its 300-second budget')

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns, s.st_uid, s.st_gid)

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def parents(path):
    require(path.is_absolute(), 'absolute input required')
    for parent in (path.parent, *path.parent.parents):
        s = parent.lstat()
        require(stat.S_ISDIR(s.st_mode), 'input parent is not a real directory: ' + str(parent))
        old = DIRECTORIES.get(str(parent))
        # Directory times may change when unrelated jobs create sibling files.
        identity = (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid)
        require(old is None or old == identity, 'input directory identity changed')
        DIRECTORIES[str(parent)] = identity

def read(path, expected=None, mode=None):
    tick()
    path = Path(path)
    parents(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
            before.st_uid == os.getuid() and before.st_size <= MAXIMUM_FILE_BYTES,
            'input file domain differs: ' + str(path))
    if mode is not None:
        require(stat.S_IMODE(before.st_mode) == mode, 'input mode differs: ' + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(stamp(os.fstat(fd)) == stamp(before), 'opened descriptor differs')
        chunks = []
        while True:
            tick()
            chunk = os.read(fd, 1048576)
            if not chunk:
                break
            chunks.append(chunk)
        raw = b''.join(chunks)
        require(stamp(os.fstat(fd)) == stamp(before), 'input descriptor changed during read')
    finally:
        os.close(fd)
    require(stamp(path.lstat()) == stamp(before), 'input changed during read')
    if expected is not None:
        require((len(raw), sha256(raw).hexdigest()) == tuple(expected), 'complete input pin differs: ' + str(path))
    previous = HELD.get(str(path))
    held = (raw, stamp(before))
    require(previous is None or previous == held, 'repeat input read differs')
    HELD[str(path)] = held
    return raw

def write(name, raw):
    tick()
    parts = Path(name).parts
    require(parts and not Path(name).is_absolute() and
            all(p not in ('', '.', '..', '.git') for p in parts), 'output name domain')
    path = OUT / name
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(0o600)
    require(path.read_bytes() == raw and path.stat().st_nlink == 1, 'new output readback differs')
    OUTPUTS[name] = pin(raw)
    return raw

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

# These three pure functions are copied from the exact 5410-byte F5 generator.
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

def decode_middle(value):
    require(type(value) is dict and set(value) == {'bytes', 'sha256', 'zlib_base64'} and
            type(value['bytes']) is int and 0 <= value['bytes'] <= MAXIMUM_FILE_BYTES and
            type(value['zlib_base64']) is str and len(value['zlib_base64']) <= 2 * MAXIMUM_FILE_BYTES,
            'compressed middle domain differs')
    compressed = b64decode(value['zlib_base64'], validate=True)
    require(b64encode(compressed).decode('ascii') == value['zlib_base64'], 'noncanonical base64')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, value['bytes'] + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and
            pin(raw) == {k: value[k] for k in ('bytes', 'sha256')}, 'bounded decompression differs')
    return raw

def predecessor(current, row):
    require(type(row) is dict and set(row) == {
        'prior', 'current', 'prefix_bytes', 'suffix_bytes', 'prior_middle', 'current_middle'},
        'relation row domain differs')
    require(identity(current) == row['current'], 'whole current endpoint differs')
    prefix, suffix = row['prefix_bytes'], row['suffix_bytes']
    require(type(prefix) is int and type(suffix) is int and
            0 <= prefix <= len(current) <= MAXIMUM_FILE_BYTES and
            0 <= suffix <= len(current) - prefix, 'splice extent differs')
    old_middle, new_middle = decode_middle(row['prior_middle']), decode_middle(row['current_middle'])
    require(current[prefix:len(current) - suffix] == new_middle, 'complete current middle differs')
    previous = current[:prefix] + old_middle + (current[len(current) - suffix:] if suffix else b'')
    require(identity(previous) == row['prior'], 'whole previous endpoint differs')
    require(previous[:prefix] + new_middle + (previous[len(previous) - suffix:] if suffix else b'') == current,
            'complete forward replay differs')
    require(difference(previous, current) == row, 'original maximal-prefix/suffix author differs')
    return previous

def tree(rows):
    root = {}
    for name, row in rows.items():
        require(type(name) is str and not name.startswith('/') and
                all(p not in ('', '.', '..') for p in name.split('/')), 'Git path domain differs')
        d = root
        parts = name.split('/')
        for part in parts[:-1]:
            d = d.setdefault(part, {})
            require(type(d) is dict, 'Git path overlaps a file')
        require(parts[-1] not in d and row['git_mode'] in ('100644', '100755') and
                re.fullmatch('[0-9a-f]{40}', row['git_blob']), 'duplicate or invalid Git leaf')
        d[parts[-1]] = (row['git_mode'], row['git_blob'])
    def descend(d):
        pieces = []
        for name, item in sorted(d.items(), key=lambda kv: (kv[0] + ('/' if isinstance(kv[1], dict) else '')).encode()):
            mode, blob = ('40000', descend(item)) if isinstance(item, dict) else item
            pieces.append(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(blob))
        raw = b''.join(pieces)
        return sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return descend(root)

def map_read(path, expected, count, total, wanted_tree):
    raw = read(path, expected)
    obj = json.loads(raw)
    rows = {row['path']: row for row in obj['files']}
    require(len(rows) == len(obj['files']) == count and sum(r['bytes'] for r in rows.values()) == total,
            'complete source map cardinality or bytes differ')
    require(tree(rows) == wanted_tree, 'complete logical Git tree differs')
    return rows

def source_bytes(root, name, rows):
    row = rows[name]
    raw = read(root / name, (row['bytes'], row['sha256']), row['mode'])
    require(identity(raw)['git_blob'] == row['git_blob'], 'complete physical Git blob differs')
    return raw

def main():
    base = map_read(PROTOCOL / 'F5-INPUTS.json', PINS['base_map'], 9324, 600353343, F5_TREE)
    current = map_read(AUTHOR_OUTPUT / 'SOURCE-FINAL.json', PINS['current_map'], 9361, 602248356, CURRENT_TREE)
    d_raw = read(D_TABLE, PINS['D_table'])
    d = {}
    for line in d_raw.decode().splitlines():
        mode, blob, name = line.split('\t')
        require(name not in d, 'D map duplicate path')
        d[name] = {'git_mode': mode, 'git_blob': blob}
    require(len(d) == 9007 and tree(d) == D_TREE, 'complete D tree differs')
    old_raw = source_bytes(BASE, OLD_FIXTURE, base)
    require((len(old_raw), sha256(old_raw).hexdigest()) == PINS['old_fixture'], 'old v1 fixture differs')
    require(source_bytes(SOURCE, OLD_FIXTURE, current) == old_raw, 'old v1 fixture changed')
    old = json.loads(old_raw)
    require(old['schema'] == 'hepta.hia.merged-source-predecessors.v1' and
            old['scope'] == 'EXPLICIT_MERGED_SOURCE_TO_RETAINED_D_SOURCE_CONTROLS' and
            old['predecessor_commit'] == D and
            old['historical_methods_modified'] is False and old['current_product_qualified'] is False and
            len(old['entries']) == 75 and len(old['entries']) <= 96 and
            tuple(sorted(old['unchanged_readers'])) == tuple(sorted(FIXED_READERS)),
            'original v1 fixture scope differs')
    require(encoded(old) == old_raw, 'old v1 complete serialization differs')
    old_reader = source_bytes(SOURCE, OLD_READER, current)
    old_generator = source_bytes(SOURCE, OLD_GENERATOR, current)
    require((len(old_reader), sha256(old_reader).hexdigest()) == PINS['old_reader'] and
            (len(old_generator), sha256(old_generator).hexdigest()) == PINS['old_generator'],
            'old v1 reader/generator changed')
    exclude = lambda n: n == 'tools/hia_current_source_generation.py' or n.startswith(('native/', 'docs/evidence/'))
    selected = sorted(n for n in current if n in d and not exclude(n) and current[n]['git_blob'] != d[n]['git_blob'])
    base_selected = sorted(n for n in base if n in d and not exclude(n) and base[n]['git_blob'] != d[n]['git_blob'])
    require(base_selected == sorted(old['entries']) and len(selected) == 112 and
            set(base_selected).issubset(selected) and SERVICE in selected and
            len(selected) <= MAXIMUM_ENTRIES, 'complete D-to-current relation domain differs')
    entries, unchanged, changed_old = {}, {}, []
    for name in selected:
        before = source_bytes(BASE, name, base)
        prior = predecessor(before, old['entries'][name]) if name in old['entries'] else before
        require(identity(prior)['git_blob'] == d[name]['git_blob'], 'D predecessor differs: ' + name)
        actual = source_bytes(SOURCE, name, current)
        entries[name] = difference(prior, actual)
        require(predecessor(actual, entries[name]) == prior, 'v2 complete inverse/forward differs')
        if name in old['entries']:
            require(entries[name]['prior'] == old['entries'][name]['prior'], 'old D endpoint changed')
            if actual == before:
                require(entries[name] == old['entries'][name], 'unchanged v1 relation was rewritten')
            else:
                changed_old.append(name)
        write('D-predecessors/' + name, prior)
    for name in FIXED_READERS:
        before = source_bytes(BASE, name, base)
        actual = source_bytes(SOURCE, name, current)
        require(actual == before and identity(actual) == old['unchanged_readers'][name] and
                identity(actual)['git_blob'] == d[name]['git_blob'], 'fixed original reader changed')
        unchanged[name] = identity(actual)
    require(not set(entries).intersection(unchanged), 'relation overlaps fixed reader')
    value = dict(old, schema='hepta.hia.merged-source-predecessors.v2',
                 entries=dict(sorted(entries.items())), unchanged_readers=dict(sorted(unchanged.items())))
    new_raw = encoded(value)
    write('after/' + NEW_FIXTURE, new_raw)
    write('original/' + OLD_FIXTURE, old_raw)
    write('original/' + OLD_READER, old_reader)
    write('original/' + OLD_GENERATOR, old_generator)
    future_raw = read(FUTURE, PINS['future'], 0o600)
    future = json.loads(future_raw)
    future_paths = set(future['v4']['files']) | set(future['v5']['files'])
    require(len(future['v4']['files']) == 12 and len(future['v5']['files']) == 14 and
            len(future_paths) == 26 and not future_paths.intersection(d),
            'known future additions have a different D-domain effect')
    decoded = sum(r[k]['bytes'] for r in entries.values() for k in ('prior_middle', 'current_middle'))
    endpoint_bytes = sum(r[k]['bytes'] for r in entries.values() for k in ('prior', 'current'))
    report.update(
        old_entries=75, actual_entries=len(entries), added_paths=sorted(set(entries)-set(old['entries'])),
        changed_existing_rows=changed_old, old_prior_endpoints_all_equal=True,
        old_v1_bytes_unchanged=True, original_fixed_readers_equal=True,
        complete_inverse_and_forward_all_verified=True,
        source_base_head=F5, source_logical_tree=CURRENT_TREE,
        historical_methods_modified=False, native_cold_qualified=False,
        original15_qualified=False, whole_current_product_qualified=False,
        new_fixture=pin(new_raw), new_service=pin(source_bytes(SOURCE, SERVICE, current)),
        bound_plan={'old_v1_limit':96,'new_v2_limit':MAXIMUM_ENTRIES,
                    'current_entries':len(entries),'known_future_new_paths':26,
                    'known_future_paths_existing_in_D':[],
                    'capacity_rule':'next power of two covering the exact current relation inventory',
                    'additional_existing_D_edits_require_new_exact_fixture_pin':True,
                    'HIA_compilation_limits_unchanged':True},
        data_extent={'fixture_json_bytes':len(new_raw),'all_endpoint_logical_bytes':endpoint_bytes,
                     'decoded_middle_bytes':decoded,'largest_endpoint_bytes':max(r[k]['bytes'] for r in entries.values() for k in ('prior','current')),
                     'existing_per_endpoint_limit_bytes':MAXIMUM_FILE_BYTES,
                     'complete_source_copy_performed':False},
        outputs=dict(OUTPUTS))

report = {'schema':'hepta.audit.S6.history-v2-data-author.v1','passed':False,
          'data_only':True,'source_writes':False,'product_execution':False,
          'budget_seconds':300,'errors':[]}
os.umask(0o077)
created_output = False
try:
    OUT.mkdir(mode=0o700, exist_ok=False)
    created_output = True
    main()
except BaseException as error:
    report['errors'].append(type(error).__name__ + ': ' + str(error))
    report['traceback'] = traceback.format_exc()
finally:
    try:
        snapshots = {}
        for name, (raw, before) in tuple(HELD.items()):
            actual = read(Path(name), (len(raw), sha256(raw).hexdigest()), stat.S_IMODE(before[2]))
            require(actual == raw and stamp(Path(name).lstat()) == before, 'terminal complete input differs')
            snapshots[name] = {**pin(raw),'physical_before_after_equal':True,'stamp':before}
        for name, expected in DIRECTORIES.items():
            s = Path(name).lstat()
            require((s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid) == expected, 'terminal parent identity differs')
        try:
            os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            report['terminal_echild'] = True
        else:
            raise ValueError('unexpected child in data-only author')
        report['all_captured_input_bytes_and_physical_equal'] = True
        if created_output:
            write('CAPTURED-INPUTS.json', encoded(snapshots))
    except BaseException as error:
        report['errors'].append('terminal: ' + type(error).__name__ + ': ' + str(error))
    report['elapsed_seconds'] = time.monotonic() - START
    report['passed'] = not report['errors'] and report.get('all_captured_input_bytes_and_physical_equal') is True
    if created_output:
        # The result remains publishable even if the data deadline was exceeded.
        with (OUT / 'RESULT.json').open('xb') as stream:
            stream.write(encoded(report))
    print(json.dumps(report, sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
