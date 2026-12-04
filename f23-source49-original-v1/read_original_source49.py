"""Read original evidence bytes only; never import or execute the product."""
from __future__ import annotations
import collections
import hashlib
import itertools
import json
from pathlib import Path
import zipfile

BASE = Path(__file__).resolve().parent
SOURCE = BASE.parent / 'f23-root/source-after.json'
PREFIX = 'hia-slot-operations-source/complete-VM-nkpjrlno/'
MATRIX = PREFIX + 'complete/'
ORACLE = 'tests/fixtures/hia_slot_operations_original_r1/'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha(raw), 'git_blob': git(raw)}


def differences(a, b, path=''):
    if type(a) is not type(b):
        return [path + ':type']
    if isinstance(a, dict):
        out = [path + '/' + k + ':missing' for k in sorted(set(a) ^ set(b))]
        for k in sorted(set(a) & set(b)):
            out.extend(differences(a[k], b[k], path + '/' + k))
        return out
    if isinstance(a, list):
        out = [] if len(a) == len(b) else [path + ':length']
        for i, (x, y) in enumerate(zip(a, b)):
            out.extend(differences(x, y, path + '/' + str(i)))
        return out
    return [] if a == b else [path]


def compare_complete_rows(z, expected, actual):
    """Read both complete streams; compare every field of all actual rows."""
    ne = na = matched = byte_matched = 0
    diffs = []
    first = last = None
    with z.open(expected) as ef, z.open(actual) as af:
        for a, b in itertools.zip_longest(ef, af):
            if a is not None:
                ne += 1
            if b is None:
                continue
            na += 1
            x = None if a is None else json.loads(a)
            y = json.loads(b)
            first = first or y.get('id')
            last = y.get('id')
            if a == b:
                byte_matched += 1
            if x == y:
                matched += 1
            else:
                diffs.append({'row': na, 'id': y.get('id'),
                              'paths': differences(x, y)})
    return {'expected_rows': ne, 'actual_rows': na, 'all_fields_equal_rows': matched,
            'byte_equal_rows': byte_matched, 'first_id': first, 'last_id': last,
            'different_rows': diffs,
            'scope': 'complete actual rows only; missing expected suffix is unexecuted, not PASS'}


def original248_projection(z, source):
    """Recheck the existing v4 literal GC-counter projection as data only."""
    relative = ORACLE + 'cases.json'
    raw = (BASE / 'source' / relative).read_bytes()
    assert pin(raw) == {k: source[relative][k] for k in ('bytes', 'sha256', 'git_blob')}
    cases = json.loads(raw)['cases']
    assert len(cases) == 248
    declared = [case['id'] for case in cases if case['settings'].get('collect', False)]
    reports = []
    streams = []
    for group in ('original248-original-1', 'original248-original-2', 'original248-vm'):
        prefix = MATRIX + group + '/observation/'
        witness_raw = z.read(prefix + 'collector-witness.json')
        witness = json.loads(witness_raw)
        assert witness['ordered_explicit_ids'] == declared
        assert witness['errors'] == []
        for key in ('builtin_unchanged', 'original_method_code_verified',
                    'other_callbacks_unchanged', 'own_callback_removed'):
            assert witness[key] is True
        assert witness['gc_before'] == witness['gc_after']
        assert witness['input']['bytes'] == len(raw) and witness['input']['sha256'] == sha(raw)
        assert witness['oracle_sha256'] == source[ORACLE + 'observe_originals.py']['sha256']
        assert witness['function'] == 'World.observe' and witness['collector_line'] == 753
        assert len(witness['events']) == 2 * len(declared)
        counts = {}
        for i, identity in enumerate(declared):
            start, stop = witness['events'][i * 2:i * 2 + 2]
            for event, phase in ((start, 'start'), (stop, 'stop')):
                assert set(event) == {'id', 'phase', 'generation', 'collected', 'uncollectable'}
                assert event['id'] == identity and event['phase'] == phase and event['generation'] == 2
                assert type(event['collected']) is int and event['collected'] >= 0
                assert type(event['uncollectable']) is int and event['uncollectable'] >= 0
            assert start['collected'] == start['uncollectable'] == 0
            counts[identity] = stop['collected'] + stop['uncollectable']
        public_raw = z.read(prefix + 'public-observations.jsonl')
        public = [json.loads(line) for line in public_raw.splitlines()]
        observed = [json.loads(line) for line in z.read(prefix + 'observations.jsonl').splitlines()]
        assert len(public) == len(observed) == len(cases)
        selectors = {}
        for case, row, projected in zip(cases, observed, public):
            identity = case['id']
            assert row['id'] == projected['id'] == identity
            begins = [i for i, event in enumerate(row['events']) if event.get('event') == 'observer.gc.begin']
            ends = [i for i, event in enumerate(row['events']) if event.get('event') == 'observer.gc.end']
            if not case['settings'].get('collect', False):
                assert begins == ends == [] and identity not in counts and row == projected
                continue
            assert len(begins) == len(ends) == 1 and begins[0] < ends[0]
            begin, end = row['events'][begins[0]], row['events'][ends[0]]
            assert begin['phase'] == end['phase'] == 'explicit-gc'
            assert set(end['values']) == {'collected'}
            assert type(end['values']['collected']) is int and end['values']['collected'] == counts[identity]
            events = list(row['events'])
            events[ends[0]] = {**end, 'values': {}}
            assert projected == {**row, 'events': events}
            selectors[identity] = {'begin': begins[0], 'end': ends[0], 'actual_collected': counts[identity]}
        streams.append(public_raw)
        reports.append({'group': group, 'witness': pin(witness_raw), 'public_stream': pin(public_raw),
                        'all_248_projection_rows_exact': True, 'declared_selectors': selectors})
    assert streams[0] == streams[1] == streams[2]
    return {'existing_contract': 'hepta.slot-operations.public-observations.v4',
            'original248_public_streams_full_bytes_equal': True, 'rows': 248, 'children': reports,
            'raw_differences_retained': True,
            'raw_tracebacks_scope_from_original_reader': 'complete files/IDs retained; implementation frames may differ',
            'source_reader_blob': '86cf85dbc39e9540f60d81d9174367f3cc3b15ef',
            'whole_original_gate_pass': False}


def main():
    source_raw = SOURCE.read_bytes()
    source_rows = json.loads(source_raw)
    source = {row['path']: row for row in source_rows}
    raw = (BASE / 'official.zip').read_bytes()
    result = {'schema': 'hia.original-source49-independent-read.v1',
              'source_head': '9bc700ad066756e89f02071f6796804fd7fb21d9',
              'source_tree': '3bec677c931562458f2351f4bb98c9ef02bd0c32',
              'run_id': 47297357576, 'job_id': 144920088844, 'step': 49,
              'artifact_id': 15828572820, 'zip': pin(raw),
              'source_inventory': pin(source_raw), 'native_execution': False}
    inventory = []
    with zipfile.ZipFile(BASE / 'official.zip') as z:
        # Each member is read to EOF; zipfile checks the original CRC.
        for info in z.infolist():
            digest = hashlib.sha256()
            git_digest = hashlib.sha1(b'blob ' + str(info.file_size).encode() + b'\0')
            count = 0
            with z.open(info) as f:
                while chunk := f.read(1 << 20):
                    digest.update(chunk)
                    git_digest.update(chunk)
                    count += len(chunk)
            assert count == info.file_size
            inventory.append({'path': info.filename, 'bytes': count,
                              'sha256': digest.hexdigest(), 'git_blob': git_digest.hexdigest(),
                              'crc32': format(info.CRC, '08x'), 'full_read_crc_pass': True})
        names = set(z.namelist())
        read = lambda name: json.loads(z.read(name))
        freeze = read(PREFIX + 'qualification-source-freeze.json')
        files = freeze['files']
        pin_comparison = []
        for name, expected in sorted(files.items()):
            actual = source.get(name)
            equal = actual is not None and expected == {k: actual[k] for k in ('bytes', 'sha256')}
            pin_comparison.append({'path': name, 'original': expected,
                                   'source_inventory': actual, 'equal': equal})
        assert all(row['equal'] for row in pin_comparison)
        result['component_source_binding'] = {'count': len(files), 'all_equal': True,
                                               'comparisons': pin_comparison}
        plan = read(MATRIX + 'plan.json')
        supervisor = read(MATRIX + 'supervisor.json')
        result['plan'] = {k: v for k, v in plan.items()
                          if k not in ('product_before', 'source_before', 'original_cases')}
        result['source_stability'] = {'supervisor_source_stable': supervisor['source_stable'],
                                      'custody_failure': supervisor['custody_failure'],
                                      'before_matches_freeze': plan['product_before'] == files,
                                      'after_matches_freeze': supervisor['product_after'] == files}
        assert result['source_stability']['before_matches_freeze']
        assert result['source_stability']['after_matches_freeze']
        oracle_comparison = []
        for name, expected in sorted(plan['source_before'].items()):
            actual = source.get(ORACLE + name)
            equal = actual is not None and expected == {k: actual[k] for k in ('bytes', 'sha256')}
            oracle_comparison.append({'path': ORACLE + name, 'original': expected,
                                      'source_inventory': actual, 'equal': equal})
        assert all(row['equal'] for row in oracle_comparison)
        result['original_oracle_binding'] = {'count': len(oracle_comparison),
                                             'all_equal': True, 'comparisons': oracle_comparison}
        result['matrix_supervisor'] = {k: v for k, v in supervisor.items()
                                       if k not in ('children', 'product_after')}
        result['children'] = []
        for group in ('original248-original-1', 'original248-original-2',
                      'derived7574-original-1', 'derived7574-original-2',
                      'original248-vm', 'derived7574-vm'):
            prefix = MATRIX + group + '/'
            r = read(prefix + 'result.json')
            c = read(prefix + 'command.json')
            assert r['command'] == c
            planned = read(prefix + 'observation/planned.json')
            rows = [json.loads(line) for line in z.read(prefix + 'observation/progress.jsonl').splitlines()]
            started = [row['id'] for row in rows if row['event'] == 'started']
            stopped = [row['id'] for row in rows if row['event'] == 'stopped']
            assert len(rows) == len(started) + len(stopped)
            assert started == planned['ordered_ids'][:len(started)]
            assert stopped == planned['ordered_ids'][:len(stopped)]
            assert len(started) - len(stopped) in (0, 1)
            for i, row in enumerate(rows):
                assert row == {'event': ('started', 'stopped')[i % 2],
                               'id': planned['ordered_ids'][i // 2]}
            present = sorted(n[len(prefix + 'observation/'):] for n in names
                             if n.startswith(prefix + 'observation/'))
            child = {'name': group, 'command': c, 'result': r,
                     'planned': planned['count'], 'input': planned['input'],
                     'progress_rows': len(rows), 'started_count': len(started),
                     'stopped_count': len(stopped),
                     'last_stopped': stopped[-1] if stopped else None,
                     'pending': started[len(stopped):],
                     'unstarted': planned['count'] - len(started),
                     'planned_order_and_start_stop_pairs_checked': True,
                     'observation_files_present': present}
            result['children'].append(child)
        result['comparisons'] = {}
        for group in ('original248', 'derived7574'):
            base = MATRIX + group
            for suffix in ('observations.jsonl', 'raw-exceptions.jsonl'):
                a = base + '-original-1/observation/' + suffix
                b = base + '-original-2/observation/' + suffix
                c = base + '-vm/observation/' + suffix
                result['comparisons'][group + ':' + suffix] = {
                    'original_repetitions_full_bytes_equal': z.read(a) == z.read(b),
                    'actual_vm_full_field_comparison': compare_complete_rows(z, a, c)}
        result['original248_public_projection'] = original248_projection(z, source)
        result['supplements'] = []
        for name in sorted(names):
            if name.endswith('/comparison.json'):
                comparison = read(name)
                result['supplements'].append({'path': name, 'pin': pin(z.read(name)),
                    **{k: v for k, v in comparison.items() if k != 'children'},
                    'children': [{'label': child['label'],
                                  'result': child['result'],
                                  'raw_sha256': child['raw_sha256'],
                                  'planned_count': len(child['report']['planned']),
                                  'started_count': len(child['report']['started']),
                                  'stopped_count': len(child['report']['stopped'])}
                                 for child in comparison['children']]})
        result['original_independent_readback'] = {
            'complete_supervision_present': MATRIX + 'complete-supervision.json' in names,
            'independent_readback_report_present': MATRIX + 'independent-readback/report.json' in names,
            'status': 'NOT EXECUTED after failed child; this data-only partial audit does not replace it'}
        result['log'] = {'path': 'hia-slot-operations-source.log',
                         'pin': pin(z.read('hia-slot-operations-source.log')),
                         'full_text': z.read('hia-slot-operations-source.log').decode()}
    result['archive_read'] = {'members': len(inventory),
                             'decoded_bytes': sum(r['bytes'] for r in inventory),
                             'all_full_crc_pass': True}
    (BASE / 'independent-inventory.json').write_text(json.dumps(inventory, indent=2, sort_keys=True) + '\n')
    (BASE / 'independent-readback.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    summary = {}
    for key, value in result['comparisons'].items():
        comparison = value['actual_vm_full_field_comparison']
        summary[key] = {k: comparison[k] for k in
                        ('expected_rows', 'actual_rows', 'all_fields_equal_rows', 'byte_equal_rows')}
        summary[key]['difference_paths'] = dict(collections.Counter(
            path for row in comparison['different_rows'] for path in row['paths']))
    print(json.dumps({'archive': result['archive_read'], 'component_inputs': len(files),
        'oracle_inputs': len(oracle_comparison),
        'comparisons': summary,
        'readback_pin': pin((BASE / 'independent-readback.json').read_bytes())}, sort_keys=True))


if __name__ == '__main__':
    main()
