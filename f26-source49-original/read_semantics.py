"""Read complete existing Source49 records; do not execute a workload or fixture."""
from pathlib import Path
import hashlib
import itertools
import json
import time
import zipfile

ROOT = Path(__file__).parent
SOURCE = Path('/workspace/scratch/a0c846c577cc/f26-core-static-policy-v1/recovered-original-v2/files/source-after.json')
EXPECTED_TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
START = time.monotonic_ns()


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def strict(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            assert key not in result
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError('nonfinite number')))


def tree_sha(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        assert parts and all(x not in ('', '.', '..') for x in parts)
        d = root
        for name in parts[:-1]:
            d = d.setdefault(name, {})
        assert parts[-1] not in d
        assert row['mode'] in ('100644', '100755')
        d[parts[-1]] = (row['mode'], row['git_blob'])
    def digest(node):
        children = [(name, '40000', digest(value), True) if isinstance(value, dict)
                    else (name, value[0], value[1], False) for name, value in node.items()]
        children.sort(key=lambda x: (x[0] + ('/' if x[3] else '')).encode())
        raw = b''.join(mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)
                       for name, mode, sha, _ in children)
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return digest(root)


source_raw = SOURCE.read_bytes()
source_rows = strict(source_raw)
assert len(source_rows) == 8602 and len({r['path'] for r in source_rows}) == len(source_rows)
assert tree_sha(source_rows) == EXPECTED_TREE
source_by_path = {r['path']: r for r in source_rows}
report = {'schema': 'hepta.f26.source49.original-partial-semantic-read.v1',
          'original_gate_status': 'FAIL', 'runtime_or_fixture_executed': False,
          'complete_gate_closed': False, 'f25_pass_inherited': False,
          'frozen_source_inventory': {**pin(source_raw), 'files': len(source_rows),
                                      'recomputed_git_tree': EXPECTED_TREE},
          'original_artifact_readback': pin((ROOT / 'full-readback.json').read_bytes())}

with zipfile.ZipFile(ROOT / 'original.zip') as archive:
    names = archive.namelist()
    base = next(n[:-len('supervisor.json')] for n in names if n.endswith('/complete/supervisor.json'))
    outer = base[:-len('complete/')]
    supervisor_raw = archive.read(base + 'supervisor.json')
    supervisor = strict(supervisor_raw)
    freeze_raw = archive.read(outer + 'qualification-source-freeze.json')
    freeze = strict(freeze_raw)['files']
    assert len(freeze) == 130
    source_binding = []
    for path, value in sorted(freeze.items()):
        row = source_by_path[path]
        assert value == {k: row[k] for k in ('bytes', 'sha256')}
        source_binding.append({'path': path, **row})
    assert supervisor['source_stable'] is True and supervisor['product_after'] == freeze
    assert supervisor['old_deadlines_inputs_cases_tests_modified'] is False
    report['complete_product_binding'] = {'count': len(freeze), 'source_tree': EXPECTED_TREE,
        'freeze': pin(freeze_raw), 'supervisor_after_equals_freeze': True,
        'all_130_full_byte_pins_match_frozen_source_inventory': True, 'files': source_binding}

    children = {}
    for role, original in sorted(supervisor['children'].items()):
        raw = archive.read(base + role + '/result.json')
        value = strict(raw)
        assert value == original
        assert value['owned_cleanup']['reaped'] is True and value['owned_cleanup']['after'] == []
        assert value['command']['cleanup_seconds'] == 5
        for stream in ('stdout', 'stderr'):
            assert {k: pin(archive.read(base + role + '/' + stream + '.log'))[k]
                    for k in ('bytes', 'sha256')} == value[stream]
        children[role] = {'elapsed_seconds': value['elapsed_seconds'], 'exit_code': value['exit_code'],
            'timed_out': value['timed_out'], 'original_timeout_seconds': value['command']['timeout_seconds'],
            'effective_timeout_seconds': value['command']['effective_timeout_seconds'],
            'cleanup': value['owned_cleanup'], 'result': pin(raw), 'pid': value['pid']}
        prefix = base + role + '/observation/'
        before = strict(archive.read(prefix + 'product-before.json'))
        assert before == freeze
        if prefix + 'product-after.json' in names:
            assert strict(archive.read(prefix + 'product-after.json')) == freeze
    assert children['derived7574-vm']['timed_out'] is True
    assert children['derived7574-vm']['exit_code'] == -15
    assert all(value['exit_code'] == 0 and value['timed_out'] is False
               for role, value in children.items() if role != 'derived7574-vm')
    report['children'] = children
    report['supervisor'] = {'raw': pin(supervisor_raw), 'status': supervisor['status'],
        'wall_seconds': supervisor['wall_seconds'], 'custody_failure': supervisor['custody_failure'],
        'failure': supervisor['failure']}

    derived = base + 'derived7574-'
    plans = [strict(archive.read(derived + r + '/observation/planned.json'))
             for r in ('original-1', 'original-2', 'vm')]
    assert plans[0] == plans[1] == plans[2] and plans[0]['count'] == 7574
    ids = plans[0]['ordered_ids']
    assert len(ids) == len(set(ids)) == 7574
    input_path = 'tests/fixtures/hia_slot_operations_derived_r1/inputs.json'
    assert {k: plans[0]['input'][k] for k in ('bytes', 'sha256')} == {
        k: source_by_path[input_path][k] for k in ('bytes', 'sha256')}
    oracle_count = vm_count = 0
    vm_eof = False
    exact_prefix = True
    semantic_prefix = True
    mismatch = []
    with archive.open(derived + 'original-1/observation/observations.jsonl') as a, \
         archive.open(derived + 'original-2/observation/observations.jsonl') as b, \
         archive.open(derived + 'vm/observation/observations.jsonl') as vm:
        for index, pair in enumerate(itertools.zip_longest(a, b)):
            left, right = pair
            assert left is not None and right is not None and left == right and left.endswith(b'\n')
            value = strict(left)
            assert value['id'] == ids[index]
            oracle_count += 1
            actual = b'' if vm_eof else vm.readline()
            if actual:
                assert actual.endswith(b'\n')
                actual_value = strict(actual)
                assert actual_value['id'] == ids[index]
                vm_count += 1
                exact_prefix &= actual == left
                semantic_prefix &= actual_value == value
                if actual_value != value:
                    mismatch.append({'ordinal': index, 'id': ids[index], 'oracle': pin(left), 'vm': pin(actual)})
            else:
                vm_eof = True
        assert vm.readline() == b''
    assert oracle_count == 7574 and vm_count == 3850
    assert exact_prefix and semantic_prefix and not mismatch
    progress = [strict(line) for line in archive.read(derived + 'vm/observation/progress.jsonl').splitlines()]
    expected_progress = [event for case_id in ids[:vm_count] for event in (
        {'event': 'started', 'id': case_id}, {'event': 'stopped', 'id': case_id})]
    expected_progress.append({'event': 'started', 'id': ids[vm_count]})
    assert progress == expected_progress
    report['derived7574'] = {'all_original_records': oracle_count, 'two_oracles_entire_records_byte_equal': True,
        'vm_complete_records': vm_count, 'all_vm_complete_records_full_byte_and_json_equal_to_both_oracles': True,
        'progress_events': len(progress), 'one_started_not_stopped': ids[vm_count],
        'remaining_without_complete_observation': 7574 - vm_count,
        'all_planned_ids_and_input_pin_equal': True, 'partial_result_is_not_full_gate_qualification': True}

    original = base + 'original248-'
    p0 = strict(archive.read(original + 'original-1/observation/planned.json'))
    for role in ('original-2', 'vm'):
        assert strict(archive.read(original + role + '/observation/planned.json')) == p0
    assert p0['count'] == 248
    public = [archive.read(original + role + '/observation/public-observations.jsonl')
              for role in ('original-1', 'original-2', 'vm')]
    assert public[0] == public[1] == public[2]
    public_rows = [strict(row) for row in public[0].splitlines()]
    assert [r['id'] for r in public_rows] == p0['ordered_ids'] and len(public_rows) == 248
    observed_reports = {}
    for role in ('original-1', 'original-2', 'vm'):
        raw = archive.read(original + role + '/observation/report.json')
        value = strict(raw)
        observed_reports[role] = {'raw': pin(raw), 'status': value['status'],
                                 'planned': value['planned'], 'started': value['started'],
                                 'stopped': value['stopped'], 'failures': value['failures']}
        assert value['started'] == value['stopped'] == p0['ordered_ids']
        assert value['failures'] == [] and value['product_stable'] is True
    report['original248'] = {'all_three_complete_public_record_bytes_equal': True,
        'records': 248, 'public_stream': pin(public[0]), 'original_reports': observed_reports,
        'raw_observer_and_public_stream_distinction_preserved': True}
    log_raw = archive.read('hia-slot-operations-source.log')
    assert b'Ran 3 tests in 1803.198s' in log_raw and b'FAILED (failures=1)' in log_raw
    report['original_test_log'] = {'raw': pin(log_raw), 'methods': 3, 'passed': 2,
        'failed': 1, 'elapsed_seconds': 1803.198,
        'failing_method': 'SlotOperationsSourceTests.test_01_complete_original248_and_derived7574_via_independent_VM',
        'original_assertion': 'complete Slot original248/derived7574 comparison HOLD'}

report['elapsed_ns'] = time.monotonic_ns() - START
raw = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
with (ROOT / 'semantic-readback.json').open('xb') as out:
    out.write(raw)
assert (ROOT / 'semantic-readback.json').read_bytes() == raw
print(json.dumps({'report': pin(raw), 'derived_partial': report['derived7574'],
                  'source_pins': len(freeze), 'elapsed_ns': report['elapsed_ns']}))
