"""Read existing c2 journals without executing any native image or replaying a job.

This observer preserves the published AZ03 decoder and original receipt readers.
Child elapsed sums may overlap or nest. They are not a critical path measurement,
and neither successful decoding nor complete record prefixes qualify the cold job.
"""
import ast
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import time
import types
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
SOURCE = Path('/workspace/scratch/b1359c98bba6/c2-cold-call-review')
ORIGINAL = Path('/tmp/hia-root-b1359-20261204/c2-formal')
ZIP = ORIGINAL / 'artifact-15824284782.zip'
HEAD = 'c2af0a759bb90d8158cb8516b4cdb2cc0a0a0d65'
TREE = '78bc0456fc38af4fb3fe94a988a849532a6d79f5'
ZIP_SHA = '7611d01347e13a7b44d497f0e309fe3dea0ff39a45ea76e96093aa1cb787ddeb'
READER_SHA = '2c1352da0155689e598f73d7f95003aad5675747619aa1652100a5a2f837a462'
PRIOR_SHA = '31422b671856c51d728acac9db2f6263d5753adad26ffc0cd2e325c9bc283e55'
INVENTORY_SHA = '406564e16c31b36e08c93d183d58d38feac716404c8f795b4e8a60e55bef0e74'
FIRST_SHA = 'c7f6e772baee45f0c9a4f8ed80bd4607111352730ae2c04396740fb67ec221cb'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha(raw)}


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def physical(st):
    return {k: getattr(st, k) for k in ('st_dev', 'st_ino', 'st_mode', 'st_nlink',
                                     'st_size', 'st_mtime_ns', 'st_ctime_ns')}


def source_bytes(name, expected):
    p = SOURCE / name
    raw = p.read_bytes()
    require(sha(raw) == expected, 'source pin differs: ' + name)
    return raw


def put_json(name, value):
    raw = canonical(value)
    target = ROOT / name
    with target.open('xb') as stream:
        stream.write(raw)
    return dict(name=name, **pin(raw))


reader_raw = source_bytes('frozen_journal_reader.py', READER_SHA)
prior_raw = source_bytes('analyze_91.original.py.txt', PRIOR_SHA)
# Compile only the complete, pinned prior reader; its CLI is not invoked.
reader = types.ModuleType('fixed_journal_reader')
reader.__file__ = str(SOURCE / 'frozen_journal_reader.py')
exec(compile(reader_raw, reader.__file__, 'exec'), reader.__dict__)
# Reuse the exact prior inner clock, controls, owner decoder and TimedRecords.
# No top-level prior ZIP/Git/native processing is executed by this extraction.
prior_tree = ast.parse(prior_raw)
names = {'inner_clock', 'clock_controls', 'TimedRecords', 'signed', 'owner'}
selected = [n for n in prior_tree.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
require({n.name for n in selected} == names, 'prior semantic reader members differ')
exec(compile(ast.Module(body=selected, type_ignores=[]),
             '<exact-prior-readonly-semantic-definitions>', 'exec'), globals())
analyze = types.FunctionType(reader.analyze.__code__,
                            dict(reader.analyze.__globals__, Records=TimedRecords),
                            reader.analyze.__name__, reader.analyze.__defaults__,
                            reader.analyze.__closure__)


def merge_groups(rows, key, time_field):
    groups = {}
    for row in rows:
        for digest, group in row.get(key, {}).items():
            entry = groups.setdefault(digest, {
                'calls': 0, time_field: 0, 'outer_elapsed_ns': 0,
                'phase_count': 0, 'phases': [], 'max_elapsed_ns': 0,
                'artifact_members': group.get('artifact_members', []),
            })
            count = group.get('count', group.get('calls', 0))
            entry['calls'] += count
            entry[time_field] += group[time_field]
            entry['outer_elapsed_ns'] += group.get('outer_elapsed_ns', group[time_field])
            entry['phase_count'] += 1
            entry['phases'].append({'phase': row['phase'], 'calls': count,
                                    time_field: group[time_field]})
            entry['max_elapsed_ns'] = max(entry['max_elapsed_ns'], group.get('max_elapsed_ns', 0))
    return dict(sorted(groups.items(), key=lambda pair: pair[1][time_field], reverse=True))


def main():
    require(not (ROOT / 'ANALYSIS.json').exists(), 'original output already present')
    inventory_raw = (ORIGINAL / 'COMPLETE-INVENTORY-v2.json').read_bytes()
    first_raw = (ORIGINAL / 'FIRST-CAUSE.json').read_bytes()
    require(sha(inventory_raw) == INVENTORY_SHA, 'original inventory changed')
    require(sha(first_raw) == FIRST_SHA, 'original first-cause report changed')
    inventory = json.loads(inventory_raw)
    first = json.loads(first_raw)
    require(first['source_head'] == HEAD and first['planned_nodes'] == 479882
            and first['planned_phases'] == 60, 'original source or full domain differs')
    report = {
        'schema': 'hepta.hia.c2-original-child-timing-readback.v1',
        'qualification': False, 'native_images_executed': 0, 'jobs_replayed': 0,
        'budgets_changed': False, 'source_head': HEAD, 'source_tree': TREE,
        'original_cold_result': 'timeout', 'original_failure_preserved': True,
        'elapsed_sums_are_not_wall_time': True,
        'critical_path_or_counterfactual_speedup_established': False,
        'reader': dict(**pin(reader_raw), git_blob='7fde804af5dd7d776181bd812cf13c7eea73b2b2',
                       evidence_commit='053f0ac4f1b9b6801212da2f1e87b4104480821c'),
        'prior_semantic_reader': pin(prior_raw),
        'source_pins': {'original_inventory': pin(inventory_raw), 'original_first_cause': pin(first_raw)},
        'reader_controls': reader.control_tests(), 'clock_controls': clock_controls(),
        'phases': [], 'analysis_complete': False,
    }
    before = ZIP.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size == 326282150, 'ZIP physical kind/size differs')
    fd = os.open(ZIP, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    started = time.monotonic_ns()
    try:
        require(physical(os.fstat(fd)) == physical(before), 'ZIP open identity differs')
        with os.fdopen(os.dup(fd), 'rb') as stream:
            digest = hashlib.sha256()
            while chunk := stream.read(1 << 20):
                digest.update(chunk)
            require(digest.hexdigest() == ZIP_SHA, 'complete original ZIP SHA differs')
        report['artifact'] = {'bytes': before.st_size, 'sha256': ZIP_SHA,
                              'whole_compressed_file_read': True, 'physical': physical(before)}
        with os.fdopen(os.dup(fd), 'rb') as stream, zipfile.ZipFile(stream) as archive:
            entries = archive.infolist()
            require(len(entries) == 2164 and len({i.filename for i in entries}) == len(entries),
                    'original ZIP entry count/uniqueness differs')
            require(set(inventory) == {i.filename for i in entries}, 'original inventory names differ')
            for info in entries:
                prior = inventory[info.filename]
                require(prior['bytes'] == info.file_size and prior['crc32'] == info.CRC
                        and prior['compressed_bytes'] == info.compress_size, 'ZIP central metadata differs')
            seen = {}

            def read_member(name):
                raw = archive.read(name)
                previous = inventory[name]
                require(len(raw) == previous['bytes'] and sha(raw) == previous['sha256'],
                        'original member full bytes differ: ' + name)
                seen[name] = pin(raw)
                return raw

            catalog_name = 'hia-formal-cold.native-cold/cold/source/docs/HIA_COLD_PLAN_CATALOG.json'
            catalog_raw = read_member(catalog_name)
            catalog = json.loads(catalog_raw)
            expected = {r['id']: r for r in catalog}
            require(len(catalog) == len(expected) == 60
                    and sum(r['node_count'] for r in catalog) == 479882, 'catalog full domain differs')
            report['catalog'] = dict(member=catalog_name, **pin(catalog_raw))
            outside_name = 'hia-formal-cold.native-cold.observer/build.json'
            outside = json.loads(read_member(outside_name))
            require(outside['source_head'] == HEAD, 'original outer source differs')
            report['original_outer_observer'] = outside
            report['owners'] = {scope: owner(read_member('hia-formal-cold.native-cold/' + scope + '/process-owner.receipt'))
                                for scope in ('toolchain', 'cold')}
            require(report['owners']['cold']['timed_out'] is True, 'original timeout changed')
            role_members = defaultdict(list)
            for info in entries:
                if '/toolchain/roots/' in info.filename or ('/toolchain/' in info.filename
                    and '/source/' not in info.filename and '/build-evidence/' not in info.filename
                    and info.filename.rsplit('/', 1)[-1].startswith('hia-')):
                    raw = read_member(info.filename)
                    role_members[sha(raw)].append({'member': info.filename, 'bytes': len(raw)})
            report['verified_artifact_role_bytes'] = dict(role_members)
            journals = [i for i in entries if i.filename.endswith('/evidence.hiaqj')]
            require(len(journals) == 44, 'original physical journal count differs')
            phase_order = {r['id']: n for n, r in enumerate(catalog)}
            journals.sort(key=lambda i: (0 if '/cold/qualification/' in i.filename else 1,
                                         phase_order.get(i.filename.split('/')[-2], 99), i.filename))
            print(json.dumps({'started_read_only': True, 'journals': len(journals),
                              'cold_work_ns': report['owners']['cold']['work_ns'],
                              'native_images_executed': 0}), flush=True)
            for info in journals:
                require(time.monotonic_ns() - started < 1800 * 10**9, 'read-only diagnostic observation budget')
                phase = info.filename.split('/')[-2]
                scope = 'cold' if '/cold/qualification/' in info.filename else 'toolchain'
                begin = time.monotonic_ns()
                raw = read_member(info.filename)
                row = {'phase': phase, 'scope': scope, 'member': info.filename,
                       'zip_crc32': info.CRC, 'complete_physical_input_read': True}
                try:
                    row.update(analyze(raw))
                    if scope == 'cold':
                        row['expected_node_count'] = expected[phase]['node_count']
                        row['complete_expected_records'] = (row['diagnostic_complete']
                            and row['complete_records'] == row['expected_node_count'])
                    for image_hash, group in row['image_groups'].items():
                        group['artifact_members'] = role_members.get(image_hash, [])
                except Exception as error:
                    row.update(diagnostic_error=type(error).__name__ + ': ' + str(error),
                               diagnostic_complete=False, physical_bytes=len(raw), physical_sha256=sha(raw))
                runs = row.pop('runs', [])
                row['runs_file'] = put_json(scope + '-' + phase + '-runs.json', runs)
                native = {}
                for run in runs:
                    inner = run.get('native_inner_clock')
                    if inner is None:
                        continue
                    image_hash = inner['image_sha256']
                    group = native.setdefault(image_hash, {
                        'calls': 0, 'native_elapsed_ns': 0, 'outer_elapsed_ns': 0,
                        'image_bytes': inner['image_bytes'], 'max_elapsed_ns': 0,
                        'artifact_members': role_members.get(image_hash, []), 'return_values': {},
                    })
                    require(group['image_bytes'] == inner['image_bytes'], 'inner image hash size differs')
                    group['calls'] += 1
                    group['native_elapsed_ns'] += inner['elapsed_ns']
                    group['outer_elapsed_ns'] += run['elapsed_ns']
                    group['max_elapsed_ns'] = max(group['max_elapsed_ns'], inner['elapsed_ns'])
                    status = str(inner['return_value'])
                    group['return_values'][status] = group['return_values'].get(status, 0) + 1
                row['native_image_groups'] = dict(sorted(native.items(),
                    key=lambda pair: pair[1]['native_elapsed_ns'], reverse=True))
                row['complete_native_inner_elapsed_ns'] = sum(g['native_elapsed_ns'] for g in native.values())
                row['analysis_elapsed_ns'] = time.monotonic_ns() - begin
                row['row_file'] = put_json(scope + '-' + phase + '-summary.json', row)
                report['phases'].append(row)
                print(json.dumps({k: row[k] for k in ('phase', 'scope', 'complete_records',
                    'expected_node_count', 'complete_run_records', 'complete_target_elapsed_ns',
                    'complete_native_inner_elapsed_ns', 'diagnostic_complete', 'complete_expected_records',
                    'partial_record', 'partial_physical_chunk', 'diagnostic_error') if k in row}), flush=True)
                del raw, runs
            report['fully_read_members'] = seen
            report['source_pins']['frozen_reader_rechecked'] = pin(source_bytes('frozen_journal_reader.py', READER_SHA))
            report['source_pins']['prior_semantics_rechecked'] = pin(source_bytes('analyze_91.original.py.txt', PRIOR_SHA))
        require(physical(os.fstat(fd)) == physical(before) == physical(ZIP.lstat()),
                'original ZIP physical identity changed')
        report['original_input_unchanged'] = True
        report['analysis_complete'] = True
        report['analysis_elapsed_ns'] = time.monotonic_ns() - started
        report['scopes'] = {}
        for scope in ('cold', 'toolchain'):
            rows = [r for r in report['phases'] if r['scope'] == scope]
            report['scopes'][scope] = {
                'journal_count': len(rows), 'errors': [r['phase'] for r in rows if 'diagnostic_error' in r],
                'complete_records': sum(r.get('complete_records', 0) for r in rows),
                'complete_run_records': sum(r.get('complete_run_records', 0) for r in rows),
                'complete_target_elapsed_ns': sum(r.get('complete_target_elapsed_ns', 0) for r in rows),
                'complete_native_inner_elapsed_ns': sum(r.get('complete_native_inner_elapsed_ns', 0) for r in rows),
                'partial_phases': [r['phase'] for r in rows if not r['diagnostic_complete']],
                'image_groups': merge_groups(rows, 'image_groups', 'elapsed_ns'),
                'native_image_groups': merge_groups(rows, 'native_image_groups', 'native_elapsed_ns'),
            }
        final = put_json('ANALYSIS.json', report)
        print(json.dumps({'read_only_analysis_complete': True, 'report': final,
                          'analysis_seconds': report['analysis_elapsed_ns'] / 1e9,
                          'scope_counts': {s: {k: v[k] for k in ('journal_count', 'complete_run_records',
                              'complete_target_elapsed_ns', 'complete_native_inner_elapsed_ns', 'partial_phases', 'errors')}
                              for s, v in report['scopes'].items()}, 'qualification': False}), flush=True)
    finally:
        os.close(fd)


if __name__ == '__main__':
    main()
