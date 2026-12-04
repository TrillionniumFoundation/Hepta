"""Read original Source72 data only; no imports from the product or artifact."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import zipfile

ROOT = Path('/workspace/scratch/a0c846c577cc/f23-source72-original-v1')
ZIP = Path('/tmp/f23-source72-original-a0c846c577cc-v1/official.zip')
P = 'component/source-10866-1796380891463341341/'

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

assert ZIP.stat().st_size == 131519965
assert digest(ZIP) == 'd4dd89b5837f56698a565673d969d5b1832998f34bc5202b0384f6314e76500b'
with zipfile.ZipFile(ZIP) as z:
    def read(name):
        return json.loads(z.read(name))
    def rows(name):
        with z.open(name) as f:
            for raw in f:
                assert raw.endswith(b'\n')
                yield raw, json.loads(raw)
    cases = read(P+'originals/complete-inputs.json')['cases']
    assert len(cases) == 15830
    ids = [case['id'] for case in cases]
    cp = [value for raw, value in rows(P+'complete-vm/candidate/progress.jsonl')]
    assert len(cp) == 23883
    for i, row in enumerate(cp):
        assert row == {'event': 'start' if i % 2 == 0 else 'stop',
                       'ordinal': i//2, 'id': ids[i//2]}
    completed, started = 11941, 11942
    per_channel = {}
    for channel in ('observations.jsonl', 'case-terminals.jsonl'):
        count = equal = byte_count = 0
        h, original_h = hashlib.sha256(), hashlib.sha256()
        last = None
        with z.open(P+'complete-vm/candidate/'+channel) as actual, \
             z.open(P+'originals/complete-first/'+channel) as expected:
            for raw in actual:
                original = expected.readline()
                assert raw.endswith(b'\n')
                assert json.loads(raw)['id'] == ids[count]
                h.update(raw)
                original_h.update(original)
                byte_count += len(raw)
                equal += raw == original
                last = json.loads(raw)
                count += 1
        assert count == equal == completed
        per_channel[channel] = {'rows': count, 'bytes': byte_count,
            'sha256': h.hexdigest(), 'original_prefix_sha256': original_h.hexdigest(),
            'all_original_prefix_bytes_equal': True, 'last_id': last['id']}
    entries = [value for raw, value in rows(P+'complete-vm/candidate/entry-counts.jsonl')]
    assert [row['id'] for row in entries] == ids[:completed]
    traces = [value['id'] for raw, value in rows(P+'complete-vm/candidate/raw-tracebacks.jsonl')]
    assert traces == ids[:completed]
    groups = {}
    for case, row in zip(cases, entries):
        group = groups.setdefault(case['method'], {'cases': 0, 'entries': 0})
        group['cases'] += 1
        group['entries'] += row['entries']
    source_before = read(P+'complete-vm/candidate/source-before.json')
    inv = {x['path']: x for x in json.loads((ROOT.parent/'f23-root/source-after.json').read_bytes())}
    assert len(source_before) == 586
    for name, expected in source_before.items():
        assert {key: inv[name][key] for key in ('bytes', 'sha256')} == expected, name
    suite = read('suite.result.json')
    candidate = read(P+'complete-vm/candidate.start.json')
    times = {}
    for label in ('basis-first', 'basis-second', 'complete-first', 'complete-second'):
        value = read(P+'originals/'+label+'.result.json')
        assert value['returncode'] == 0 and value['timeout'] is False and value['reaped'] is True
        times[label] = {key: value[key] for key in ('elapsed_seconds', 'returncode', 'timeout')}
    neighbors = []
    for i, (raw, value) in enumerate(rows(P+'originals/complete-first/observations.jsonl')):
        if 11938 <= i < 11946:
            neighbors.append({'ordinal': i, 'input': cases[i], 'original_bytes': len(raw),
                'original_sha256': hashlib.sha256(raw).hexdigest(),
                'parts': [{'kind': part['kind'], 'event_count': len(part['events']),
                    'outcome': part['outcome']} for part in value['parts']],
                'candidate_entries': entries[i]['entries'] if i < completed else None})
    candidate_late = z.read(P+'complete-vm/candidate/late-events.jsonl')
    original_late = z.read(P+'originals/complete-first/late-events.jsonl')
    report = {'schema': 'hepta.f23.source72-original-failure-read.v1',
        'commit': '9bc700ad066756e89f02071f6796804fd7fb21d9',
        'run': 47297357576, 'source_job': 144920088844, 'step': 72,
        'artifact_id': 15835071174,
        'zip': {'bytes': 131519965, 'sha256': digest(ZIP)},
        'original_owner_timeout_seconds': 1800, 'original_cleanup_seconds': 3,
        'suite_elapsed_seconds': suite['elapsed_seconds'], 'suite_returncode': suite['returncode'],
        'suite_timeout': suite['timeout'], 'suite_cleanup': suite['cleanup'],
        'candidate_start_delay_from_suite_seconds': (candidate['started_time_ns']-suite['started_time_ns'])/1e9,
        'candidate_available_to_suite_terminal_seconds': (suite['ended_time_ns']-candidate['started_time_ns'])/1e9,
        'original_children': times, 'expected_cases': len(cases), 'started': started,
        'completed': completed, 'not_completed': len(cases)-completed,
        'pending': {'ordinal': completed, 'input': cases[completed]},
        'progress_full_order_verified': True, 'progress_contains_no_timestamps': True,
        'channels': per_channel, 'raw_traceback_rows': len(traces),
        'independent_vm_entries_completed': sum(row['entries'] for row in entries),
        'completed_by_method': groups, 'original_neighbor_inputs_and_outcomes': neighbors,
        'all_586_source_pins_equal_f23': True,
        'late_prefix': {'bytes': len(candidate_late), 'sha256': hashlib.sha256(candidate_late).hexdigest(),
            'same_bytes_as_complete_original_now': candidate_late == original_late,
            'candidate_natural_exit_missing': True, 'terminal_equality_qualified': False},
        'suite_events': [value for raw, value in rows('suite/events.jsonl')],
        'failure_stage': 'pending case START, before first observation write; observe or sealing region',
        'not_proven_by_original_data': ['pending case duration', 'continuous CPU utilization',
            'specific executing opcode or stack at SIGKILL', 'complete candidate semantic equivalence'],
        'source_reader_dependency': {'step': 73, 'missing': 'report.json',
            'classification': 'dependent on incomplete step72, not an independent implementation failure'},
        'status': 'OPEN_ORIGINAL_TIMEOUT', 'native_or_new_test_executed_by_reader': False}
path = ROOT/'original-failure-read.json'
path.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
print(json.dumps({'path': str(path), 'bytes': path.stat().st_size,
                  'sha256': digest(path), 'completed': completed,
                  'entries': report['independent_vm_entries_completed'],
                  'by_method': groups, 'candidate_span': report['candidate_available_to_suite_terminal_seconds']}))
