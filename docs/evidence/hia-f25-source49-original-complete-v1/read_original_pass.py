"""Independent data-only audit of the actual F25 Source49 original v4 gate."""
from pathlib import Path
from itertools import zip_longest
import ast
import hashlib
import json
import zipfile

ROOT = Path('/workspace/scratch/a0c846c577cc/f25-source49-original-root')
FIXTURE = Path('/workspace/scratch/a0c846c577cc/f23-vm-scalar-plan-v1/source-before')
ZIP = Path('/tmp/hia-f25-source49-original-a0c846c577cc.zip')
F25 = '524da27dc40a5f88911699710be27be7696259ab'

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(',', ':'), allow_nan=False).encode()

def pairs(items):
    result = {}
    for key, value in items:
        assert key not in result
        result[key] = value
    return result

def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def data_pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def projected(row, case, counts):
    assert type(row) is dict and row['id'] == case['id']
    events = row['events']
    assert type(events) is list and all(type(e) is dict for e in events)
    starts = [i for i, e in enumerate(events) if e.get('event') == 'observer.gc.begin']
    stops = [i for i, e in enumerate(events) if e.get('event') == 'observer.gc.end']
    declared = case['settings'].get('collect', False)
    assert type(declared) is bool
    if not declared:
        assert not starts and not stops and case['id'] not in counts
        return row, None
    assert len(starts) == len(stops) == 1 and starts[0] < stops[0]
    begin, end = events[starts[0]], events[stops[0]]
    assert begin['phase'] == end['phase'] == 'explicit-gc'
    assert type(end['values']) is dict and set(end['values']) == {'collected'}
    number = end['values']['collected']
    assert type(number) is int and number >= 0 and number == counts[case['id']]
    values = list(events)
    values[stops[0]] = {**end, 'values': {}}
    return {**row, 'events': values}, {'begin': starts[0], 'end': stops[0]}

inventory = {x['path']: x for x in parse((ROOT.parent/'f25-cold-policy-history-v1/complete-artifact/files/source-after.json').read_bytes())}
readback = parse((ROOT/'all-members-readback.json').read_bytes())
members = {x['path']: x for x in readback['members']}
assert len(members) == 178 and readback['decoded_bytes'] == 684654961
assert data_pin(ZIP.read_bytes()) == readback['archive']
source_names = {'original248': 'tests/fixtures/hia_slot_operations_original_r1/cases.json',
                'derived7574': 'tests/fixtures/hia_slot_operations_derived_r1/inputs.json'}
cases, case_pins = {}, {}
for group, name in source_names.items():
    raw = (FIXTURE/name).read_bytes()
    expected = {k: inventory[name][k] for k in ('bytes', 'sha256')}
    assert data_pin(raw) == expected
    value = parse(raw)
    cases[group] = value if type(value) is list else value['cases']
    case_pins[group] = expected
assert len(cases['original248']) == 248 and len(cases['derived7574']) == 7574
oracle_name = 'tests/fixtures/hia_slot_operations_original_r1/observe_originals.py'
oracle_raw = (FIXTURE/oracle_name).read_bytes()
oracle_pin = {k: inventory[oracle_name][k] for k in ('bytes', 'sha256')}
assert data_pin(oracle_raw) == oracle_pin
tree = ast.parse(oracle_raw)
world = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'World')
method = next(n for n in world.body if isinstance(n, ast.FunctionDef) and n.name == 'observe')
calls = [n for n in ast.walk(method) if isinstance(n, ast.Call)
         and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
         and n.func.value.id == 'gc' and n.func.attr == 'collect']
assert len(calls) == 1 and not calls[0].args and not calls[0].keywords
collector_line = calls[0].lineno

with zipfile.ZipFile(ZIP) as z:
    def read(name):
        return parse(z.read(name))
    complete = next(name.removesuffix('plan.json') for name in z.namelist()
                    if name.endswith('/complete/plan.json'))
    plan = read(complete+'plan.json')
    supervisor = read(complete+'supervisor.json')
    final = read(complete+'complete-supervision.json')
    independent = read(complete+'independent-readback/report.json')
    freeze = read(complete.removesuffix('complete/')+'qualification-source-freeze.json')
    assert plan['groups'] == ['original248', 'derived7574'] and plan['backends'] == ['vm']
    assert plan['total_seconds'] == final['total_seconds'] == 1800
    assert plan['cleanup_seconds'] == final['cleanup_seconds'] == 5
    assert final['status'] == 'PASS' and final['wall_seconds_including_independent_readback'] < 1800
    assert final['capture_supervisor'] == data_pin(z.read(complete+'supervisor.json'))
    assert final['independent_readback'] == data_pin(z.read(complete+'independent-readback/report.json'))
    assert supervisor['failure'] is supervisor['custody_failure'] is None
    assert supervisor['source_stable'] is True and supervisor['old_deadlines_inputs_cases_tests_modified'] is False
    assert freeze['files'] == plan['product_before'] == supervisor['product_after']
    assert len(freeze['files']) == 130
    for name, expected in freeze['files'].items():
        assert {k: inventory[name][k] for k in ('bytes', 'sha256')} == expected, name
    assert len(plan['source_before']) == 36
    for name, expected in plan['source_before'].items():
        actual_name = 'tests/fixtures/hia_slot_operations_original_r1/'+name
        assert {k: inventory[actual_name][k] for k in ('bytes', 'sha256')} == expected, name
    physical = independent['physical_inputs']
    physical_domains = {'exact_F25_source': 0, 'original_artifact_member': 0}
    for name, expected in physical.items():
        if name.startswith('/home/runner/work/Hepta/Hepta/'):
            relative = name.removeprefix('/home/runner/work/Hepta/Hepta/')
            actual = {k: inventory[relative][k] for k in ('bytes', 'sha256')}
            physical_domains['exact_F25_source'] += 1
        else:
            assert name.startswith('/home/runner/work/_temp/'), name
            relative = name.removeprefix('/home/runner/work/_temp/')
            actual = {k: members[relative][k] for k in ('bytes', 'sha256')}
            physical_domains['original_artifact_member'] += 1
        assert actual == expected, name
    assert independent['status'] == 'PASS' and independent['derived_count'] == 7574
    assert independent['original_count'] == 248 and independent['total_cases_per_backend'] == 7822
    assert independent['mismatched_complete_groups'] == []
    assert independent['raw_capture_v3_status'] == 'HOLD'
    assert independent['original_v1_qualified'] is False and independent['whole_stack_qualified'] is False
    child_rows, public_streams = {}, {}
    for group in ('original248', 'derived7574'):
        for backend in ('original-1', 'original-2', 'vm'):
            label = group+'-'+backend
            base = complete+label+'/'
            report = read(base+'observation/report.json')
            result = read(base+'result.json')
            command = result['command']
            assert result['exit_code'] == 0 and result['timed_out'] is False and result['interruption'] is None
            assert result['stdout']['bytes'] == result['stderr']['bytes'] == 0
            assert result['owned_cleanup']['after'] == [] and result['owned_cleanup']['reaped'] is True
            assert result['owned_cleanup']['cleanup_elapsed_seconds'] <= 5
            assert command['cleanup_seconds'] == 5 and command['new_session'] is True
            assert result['elapsed_seconds'] < command['effective_timeout_seconds'] <= command['timeout_seconds']
            assert command['pid'] == command['pgid'] == result['pid'] == report['runtime']['pid']
            assert command['parent_pid'] == plan['parent_pid']
            ids = [case['id'] for case in cases[group]]
            assert report['planned'] == len(ids) and report['started'] == report['stopped'] == ids
            assert report['failures'] == [] and report['source_stable'] is report['product_stable'] is True
            assert report['input']['bytes'] == case_pins[group]['bytes']
            assert report['input']['sha256'] == case_pins[group]['sha256']
            witness = read(base+'observation/collector-witness.json')
            declared = [case['id'] for case in cases[group] if case['settings'].get('collect', False)]
            assert witness['ordered_explicit_ids'] == declared
            assert witness['oracle_sha256'] == oracle_pin['sha256'] and witness['collector_line'] == collector_line
            assert witness['function'] == 'World.observe' and witness['errors'] == []
            for field in ('builtin_unchanged', 'other_callbacks_unchanged', 'own_callback_removed',
                          'original_method_code_verified'):
                assert witness[field] is True
            assert witness['gc_before'] == witness['gc_after']
            assert len(witness['events']) == 2*len(declared)
            counts = {}
            for i, case_id in enumerate(declared):
                start, stop = witness['events'][2*i:2*i+2]
                assert start['id'] == stop['id'] == case_id
                assert start['phase'] == 'start' and stop['phase'] == 'stop'
                assert start['generation'] == stop['generation'] == 2
                assert start['collected'] == start['uncollectable'] == 0
                for row in (start, stop):
                    for key in ('generation', 'collected', 'uncollectable'):
                        assert type(row[key]) is int and row[key] >= 0
                counts[case_id] = stop['collected']+stop['uncollectable']
            raw_hash, public_hash = hashlib.sha256(), hashlib.sha256()
            public_bytes, rows, selectors = 0, 0, []
            with z.open(base+'observation/observations.jsonl') as raw_stream, \
                 z.open(base+'observation/public-observations.jsonl') as public_stream:
                for index, (raw, public) in enumerate(zip_longest(raw_stream, public_stream)):
                    assert raw is not None and public is not None and index < len(ids)
                    row, observed = parse(raw), parse(public)
                    assert canonical(row)+b'\n' == raw and canonical(observed)+b'\n' == public
                    expected, selector = projected(row, cases[group][index], counts)
                    assert canonical(expected)+b'\n' == public
                    selectors.append(selector)
                    raw_hash.update(raw); public_hash.update(public); public_bytes += len(public); rows += 1
            assert rows == len(ids) and raw_hash.hexdigest() == report['observations_sha256']
            public_streams[label] = {'bytes': public_bytes, 'sha256': public_hash.hexdigest(),
                                    'selectors': selectors}
            child_rows[label] = {'elapsed_seconds': result['elapsed_seconds'], 'exit_code': 0,
                'timed_out': False, 'timeout_seconds': command['timeout_seconds'],
                'effective_timeout_seconds': command['effective_timeout_seconds'],
                'cleanup': result['owned_cleanup'], 'cases': rows,
                'runtime': report['runtime'], 'collector_counts': counts,
                'observations_sha256': raw_hash.hexdigest(),
                'public_observations': {'bytes': public_bytes, 'sha256': public_hash.hexdigest()}}
        assert public_streams[group+'-original-1'] == public_streams[group+'-original-2'] == public_streams[group+'-vm']
    raw_differences = {name: z.read(name).decode() for name in z.namelist()
                       if 'diff' in name and 0 < z.getinfo(name).file_size < 2000}
    report = {'schema': 'hepta.f25.source49-original-pass-independent-data-read.v1',
        'source_commit': F25, 'run': 47326978365, 'source_job': 145020535745, 'step': 49,
        'artifact_id': 15842029085, 'archive': readback['archive'],
        'member_count': len(members), 'decoded_bytes': readback['decoded_bytes'],
        'all_original_members_crc_sha_read': True, 'product_source_pins': 130,
        'frozen_original_source_pins': 36, 'independent_reader_inputs': len(physical),
        'physical_input_domains': physical_domains,
        'complete_supervision': final, 'capture_wall_seconds': supervisor['wall_seconds'],
        'budget': {k: plan[k] for k in ('total_seconds', 'cleanup_seconds', 'original_seconds', 'candidate_seconds')},
        'children': child_rows, 'all_23466_raw_to_public_projections_validated': True,
        'whole_public_stream_bytes_equal_in_all_three_backends': True,
        'public_comparisons': independent['comparisons'],
        'raw_v3_comparisons': independent['raw_capture_v3_comparisons'],
        'raw_small_differences': raw_differences,
        'raw_v3_status': 'HOLD', 'original_v1_qualified': False, 'whole_stack_qualified': False,
        'original_test_log': z.read('hia-slot-operations-source.log').decode(),
        'status': 'ACTUAL_F25_ORIGINAL_SOURCE49_V4_GATE_PASS',
        'does_not_replace_prior_results_or_transfer_to_F26': True,
        'executed_product_native_or_original_artifact': False}
target = ROOT/'original-pass-read.json'
target.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
print(json.dumps({'path': str(target), **data_pin(target.read_bytes()),
    'status': report['status'], 'reader_input_domains': physical_domains,
    'total_seconds': final['wall_seconds_including_independent_readback'],
    'complete_raw_public_records': sum(row['cases'] for row in child_rows.values())}))
