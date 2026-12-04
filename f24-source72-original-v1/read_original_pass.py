"""Independent data-only audit of the complete original F24 Source72 artifact.

Imports no product or observer and executes no artifact member. All comparisons
consume original byte streams; report pins are checked against the full CRC scan.
"""
from pathlib import Path
from contextlib import ExitStack
from collections import Counter
import hashlib
import json
import time
import zipfile

ROOT = Path('/workspace/scratch/a0c846c577cc/f24-source72-original-v1')
ZIP = Path('/tmp/f24-source72-original-a0c846c577cc-v1/official.zip')
P = 'component/source-9486-1796385198860175500/'
SOURCE = '19770161b2589ff80457482f96f8006b3da81693'

def pairs(items):
    result = {}
    for key, value in items:
        assert key not in result, key
        result[key] = value
    return result

def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs)

def file_pin(path):
    sha, size = hashlib.sha256(), 0
    with path.open('rb') as stream:
        for raw in iter(lambda: stream.read(1 << 20), b''):
            sha.update(raw)
            size += len(raw)
    return {'bytes': size, 'sha256': sha.hexdigest()}

def main():
    started = time.monotonic()
    inventory = parse((ROOT / 'all-members-readback.json').read_bytes())
    assert file_pin(ZIP) == inventory['archive']
    assert inventory['source_commit'] == SOURCE
    physical = {row['path']: row for row in inventory['members']}
    assert len(physical) == 153 and inventory['all_crc_verified'] is True
    full_source_path = ROOT.parent / 'f24-root/source-after.json'
    full_source = {row['path']: row for row in parse(full_source_path.read_bytes())}
    f23 = {row['path']: row for row in parse((ROOT.parent / 'f23-root/source-after.json').read_bytes())}
    source_maps = []
    process_results = {}
    pin_checks = 0

    with zipfile.ZipFile(ZIP) as archive:
        assert set(archive.namelist()) == set(physical)

        def pin(name):
            return {key: physical[name][key] for key in ('bytes', 'sha256')}

        def check_pin(name, expected):
            nonlocal pin_checks
            assert type(expected) is dict
            assert pin(name) == {key: expected[key] for key in ('bytes', 'sha256')}, name
            pin_checks += 1

        def read(name):
            raw = archive.read(name)
            assert {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()} == pin(name)
            return parse(raw)

        def rows(name):
            sha, size = hashlib.sha256(), 0
            with archive.open(name) as stream:
                for raw in stream:
                    assert raw.endswith(b'\n')
                    sha.update(raw)
                    size += len(raw)
                    yield parse(raw)
            assert {'bytes': size, 'sha256': sha.hexdigest()} == pin(name)

        def sources(name, value):
            assert type(value) is dict and len(value) == 586, name
            for path, expected in value.items():
                assert expected == {key: full_source[path][key] for key in ('bytes', 'sha256')}, (name, path)
            source_maps.append(name)

        def read_process(base, limit):
            result = read(base + '.result.json')
            start = read(base + '.start.json')
            report = read(base + '/report.json')
            assert result['returncode'] == 0 and result['timeout'] is False
            assert result['reaped'] is True and result['cleanup_error'] is None
            assert result['supervisor_error'] is None
            assert result['cleanup_seconds'] == start['cleanup_seconds'] == 3
            assert result['timeout_seconds'] == start['timeout_seconds'] == limit
            assert 0 < result['elapsed_seconds'] < limit
            assert result['pid'] == result['pgid'] == start['pid'] == start['pgid']
            assert result['pid'] == report['pid'] == report['pgid']
            assert result['started_time_ns'] == start['started_time_ns']
            assert result['ended_time_ns'] > result['started_time_ns']
            assert result['command'] == start['command'] and result['cwd'] == start['cwd']
            assert result['cleanup']['after'] == [] and result['cleanup']['signals'] == []
            assert result['cleanup']['reaped'] is True
            check_pin(base + '/report.json', result['report'])
            check_pin(base + '.stdout.log', result['stdout'])
            check_pin(base + '.stderr.log', result['stderr'])
            for phase in ('before', 'after'):
                sources(base + '/report.json:source_' + phase, report['source_' + phase])
            assert report['source_before'] == report['source_after']
            assert report['whole_native_stack_qualified'] is False
            for name, expected in report.get('files', {}).items():
                check_pin(base + '/' + name, expected)
            process_results[base] = {key: result[key] for key in (
                'pid', 'pgid', 'started_time_ns', 'ended_time_ns', 'elapsed_seconds',
                'timeout_seconds', 'cleanup_seconds', 'returncode', 'timeout', 'cleanup')}
            return start, result, report

        def terminal(base, start, result, report):
            value = read(base + '/process-terminal.json')
            assert value['status'] == 'TERMINAL_COMPLETE'
            assert value['natural_exit'] is True and value['owned_group_gone'] is True
            assert value['pid'] == result['pid'] == value['pgid']
            assert value['sealer_pid'] == suite_report['pid']
            assert value['sealed_time_ns'] >= result['ended_time_ns']
            check_pin(base + '.start.json', value['start'])
            check_pin(base + '.result.json', value['result'])
            check_pin(base + '/report.json', value['checkpoint_report'])
            assert value['checkpoint_files'] == report['files']
            assert value['files'] == report['files']
            for name, expected in value['files'].items():
                check_pin(base + '/' + name, expected)
            assert value['late']['checkpoint_prefix_preserved'] is True
            assert value['late']['append_bytes'] == 0
            check_pin(base + '/late-events.jsonl', value['late']['checkpoint'])
            check_pin(base + '/late-events.jsonl', value['late']['terminal'])
            return value

        def equal_streams(paths, cases, channel):
            count, total, sha = 0, 0, hashlib.sha256()
            gc_state = None
            with ExitStack() as stack:
                streams = [stack.enter_context(archive.open(path)) for path in paths]
                for ordinal, case in enumerate(cases):
                    raw = streams[0].readline()
                    assert raw.endswith(b'\n'), (paths[0], ordinal)
                    for stream in streams[1:]:
                        assert stream.readline() == raw, (channel, ordinal)
                    value = parse(raw)
                    assert value['id'] == case['id']
                    if channel == 'observations.jsonl':
                        assert value['method'] == case['method']
                    if channel == 'case-terminals.jsonl':
                        assert set(value) == {'schema', 'id', 'retained_worlds', 'released_worlds',
                            'collection_calls', 'active_exception_before', 'active_exception_after',
                            'context', 'main_thread', 'gc_before', 'gc_after'}
                        parts = 2 if case['method'] == 'generator_protocol' else 1
                        assert value['schema'] == 'hepta.hia.service-bootstrap-case-terminal.v1'
                        for field, expected in [('retained_worlds', parts), ('released_worlds', parts), ('collection_calls', 1)]:
                            assert type(value[field]) is int and value[field] == expected
                        assert value['active_exception_before'] is None and value['active_exception_after'] is None
                        assert value['context'] == 'main' and value['main_thread'] is True
                        for state in (value['gc_before'], value['gc_after']):
                            assert type(state) is dict and set(state) == {'enabled', 'thresholds'}
                            assert state['enabled'] is True and type(state['thresholds']) is list
                            assert len(state['thresholds']) == 3
                            assert all(type(n) is int and n >= 0 for n in state['thresholds'])
                        if gc_state is None:
                            gc_state = value['gc_before']
                        assert value['gc_before'] == value['gc_after'] == gc_state
                    sha.update(raw)
                    total += len(raw)
                    count += 1
                assert all(stream.read(1) == b'' for stream in streams)
            actual = {'bytes': total, 'sha256': sha.hexdigest()}
            for path in paths:
                assert pin(path) == actual
            return {'channel': channel, 'streams': len(paths), 'rows_per_stream': count,
                    **actual, 'all_complete_original_bytes_equal': True, 'gc_state': gc_state}

        suite_start, suite_result, suite_report = read_process('suite', 1800)
        assert suite_report['status'] == 'PASS_COMPLETE_SUITE'
        assert suite_report['run'] == len(suite_report['planned']) == 8
        assert suite_report['planned'] == suite_report['starts'] == suite_report['stops']
        assert set(suite_report['method_statuses']) == set(suite_report['planned'])
        assert set(suite_report['method_statuses'].values()) == {'success'}
        assert all(suite_report[name] == 0 for name in ('errors', 'failures', 'skips', 'expected_failures', 'unexpected_successes'))
        assert suite_report['new_outer_budget_seconds'] == 1800
        check_pin('suite/events.jsonl', suite_report['events'])
        suite_events = list(rows('suite/events.jsonl'))
        assert len(suite_events) == 16
        tree = read('suite.tree-terminal.json')
        assert tree['all_captured_reaped'] is True and tree['unattributed_children'] == []
        assert tree['restored_subreaper'] == 0
        outer = read('report.json')
        assert outer['status'] == 'PASS_COMPLETE_SUITE' and outer['whole_native_stack_qualified'] is False
        check_pin('suite.result.json', outer['outer_result'])
        check_pin('suite.start.json', outer['outer_start'])
        check_pin('suite/report.json', outer['suite_report'])
        for phase in ('before', 'after'):
            sources('report.json:source_' + phase, outer['source_' + phase])
        custody = read(P + 'source-custody.json')
        assert custody['before'] == custody['after'] == outer['source_before'] == outer['source_after']
        sources(P + 'source-custody.json:before', custody['before'])
        sources(P + 'source-custody.json:after', custody['after'])

        base_cases = read(P + 'originals/base-inputs.json')['cases']
        cases = read(P + 'originals/complete-inputs.json')['cases']
        ids = [case['id'] for case in cases]
        assert len(base_cases) == 232 and len(cases) == len(set(ids)) == 15830
        assert cases[:232] == base_cases
        authority = read(P + 'originals/authority.json')
        assert authority['count'] == 15830 and authority['ordered_ids'] == ids
        assert authority['base_count'] == 232 and authority['native_or_VM_entries'] == 0
        assert authority['originals_equal'] is True and authority['process_terminal_complete'] is True
        assert authority['late_channel_complete_and_equal'] is True
        assert authority['whole_native_stack_qualified'] is False
        check_pin(P + 'originals/base-inputs.json', authority['base_inputs'])
        check_pin(P + 'originals/complete-inputs.json', authority['complete_inputs'])
        check_pin(P + 'originals/derived-input-freeze.json', authority['derived_input_freeze'])
        freeze = read(P + 'originals/derived-input-freeze.json')
        assert freeze['count'] == 15830 and freeze['ordered_ids'] == ids
        assert freeze['expected_observations_precede_any_candidate'] is True
        check_pin(P + 'originals/complete-inputs.json', freeze['complete_inputs'])
        check_pin(P + 'originals/base-inputs.json', freeze['base_inputs'])
        check_pin(P + 'originals/basis-first/observations.jsonl', freeze['basis_observations'])
        for phase in ('before', 'after'):
            sources('originals/authority.json:source_' + phase, authority['source_' + phase])

        lane_checks = {}
        observation_paths, terminal_paths = [], []
        base_observation_paths, base_terminal_paths = [], []
        ordered_processes = []
        for label in ('basis-first', 'basis-second', 'complete-first', 'complete-second'):
            ordered_processes.append((P + 'originals/' + label, 'original', base_cases if label.startswith('basis-') else cases, 600))
        ordered_processes += [(P + 'complete-vm/candidate', 'vm', cases, 1800),
                             (P + 'complete-unselected/candidate', 'unselected', cases, 1800)]
        for directory, lane, lane_cases, limit in ordered_processes:
            start, result, report = read_process(directory, limit)
            assert report['count'] == len(lane_cases)
            assert report['ordered_ids'] == [case['id'] for case in lane_cases]
            assert report['lane'] == lane and report['differences'] == 0 and report['unraisables'] == []
            end = terminal(directory, start, result, report)
            progress = list(rows(directory + '/progress.jsonl'))
            assert len(progress) == 2 * len(lane_cases)
            for ordinal, item in enumerate(progress):
                assert item == {'event': 'start' if ordinal % 2 == 0 else 'stop',
                                'ordinal': ordinal // 2, 'id': lane_cases[ordinal // 2]['id']}
            completion = read(directory + '/execution-progress.json')
            assert completion['completed'] == completion['expected_count'] == len(lane_cases)
            assert completion['ordered_completed_ids'] == [case['id'] for case in lane_cases]
            assert completion['fatal'] is None
            entries, groups = 0, {}
            entry_rows = rows(directory + '/entry-counts.jsonl')
            trace_rows = rows(directory + '/raw-tracebacks.jsonl')
            for case in lane_cases:
                entry, trace = next(entry_rows), next(trace_rows)
                assert entry['id'] == trace['id'] == case['id']
                assert type(entry['entries']) is int and entry['entries'] >= 0
                if lane != 'vm':
                    assert entry['entries'] == 0
                entries += entry['entries']
                group = groups.setdefault(case['method'], {'cases': 0, 'entries': 0})
                group['cases'] += 1
                group['entries'] += entry['entries']
            assert next(entry_rows, None) is None and next(trace_rows, None) is None
            assert entries == report['native_or_VM_entries']
            for name in ('differences.jsonl', 'late-differences.jsonl'):
                assert pin(directory + '/' + name)['bytes'] == 0
            obs = observation_paths if len(lane_cases) == 15830 else base_observation_paths
            terms = terminal_paths if len(lane_cases) == 15830 else base_terminal_paths
            obs.append(directory + '/observations.jsonl')
            terms.append(directory + '/case-terminals.jsonl')
            lane_checks[directory[len(P):]] = {'lane': lane, 'count': len(lane_cases), 'entries': entries,
                'groups': groups, 'runtime': report['runtime'], 'public_code_binding': report.get('public_code_binding'),
                'natural_exit': end['natural_exit'], 'owned_group_gone': end['owned_group_gone'],
                'elapsed_seconds': result['elapsed_seconds'], 'source_domain': report.get('candidate_source_domain')}
        comparisons = [equal_streams(base_observation_paths, base_cases, 'observations.jsonl'),
                       equal_streams(base_terminal_paths, base_cases, 'case-terminals.jsonl'),
                       equal_streams(observation_paths, cases, 'observations.jsonl'),
                       equal_streams(terminal_paths, cases, 'case-terminals.jsonl')]
        late_paths = [directory + '/late-events.jsonl' for directory, _, _, _ in ordered_processes]
        first_late = archive.read(late_paths[0])
        assert all(archive.read(path) == first_late for path in late_paths)
        for lane_item in authority['lanes']:
            directory = P + 'originals/' + lane_item['label']
            for name, expected in lane_item['files'].items():
                check_pin(directory + '/' + name, expected)
            for field, suffix in [('report', '/report.json'), ('result', '.result.json'),
                                  ('start', '.start.json'), ('terminal', '/process-terminal.json')]:
                check_pin(directory + suffix, lane_item[field])
        assert process_results[P + 'originals/complete-second']['ended_time_ns'] < process_results[P + 'complete-vm/candidate']['started_time_ns']
        dispatch = {}
        for mode in ('vm', 'unselected'):
            directory = P + 'complete-' + mode
            comparison = read(directory + '/report.json')
            assert comparison['count'] == 15830 and comparison['ordered_ids'] == ids
            assert comparison['status'] == 'PASS_FINITE_ONLY'
            assert comparison['full_raw_byte_equality'] is True
            assert comparison['complete_case_terminals_equal'] is True
            assert comparison['complete_late_byte_equality'] is True
            assert comparison['terminal_late_difference_count'] == 0
            assert comparison['whole_native_stack_qualified'] is False
            check_pin(directory + '/terminal-late-differences.jsonl', comparison['terminal_late_differences'])
            assert pin(directory + '/terminal-late-differences.jsonl')['bytes'] == 0
            _, _, current = read_process(directory + '/current-dispatch', 60)
            detail = current['current_dispatch']
            assert detail['domain'] == 'CURRENT_PHYSICAL_PUBLIC_DISPATCH'
            assert detail['status'] == 'PASS_CURRENT_INIT_AND_PROGRAM_ONLY'
            assert detail['init_cases'] == 8 and detail['program_cases'] == 12
            assert detail['retained_poison_calls'] == [] and detail['current_source_unchanged'] is True
            assert detail['complete_current_semantics_qualified'] is False
            dispatch[mode] = detail
        _, _, lazy = read_process(P + 'lazy', 180)
        assert lazy['status'] == 'PASS_CONTROL_ONLY' and lazy['action'] == 'lazy'
        independent = read('independent-readback.json')
        assert independent['status'] == 'PASS_READBACK_ONLY'
        assert independent['construction_scope'] == 'SOURCE_AND_VM_ONLY'
        assert independent['method_count'] == 8 and independent['ordered_ids'] == suite_report['planned']
        check_pin('report.json', independent['producer_report'])
        for key, directory in [('VM', 'complete-vm/candidate'), ('unselected', 'complete-unselected/candidate')]:
            value = independent[key]
            assert value['status'] == 'PASS_READBACK_ONLY' and value['count'] == 15830
            assert value['entries'] == lane_checks[directory]['entries']
            assert value['actual_full_raw_equal'] is True and value['complete_late_equal'] is True
        assert independent['whole_native_stack_qualified'] is False
        original_logs = archive.read('suite.stderr.log').decode()
        assert 'Ran 8 tests in 1524.772s\n\nOK\n' in original_logs
        source_changes = [{'path': path, 'f23': {key: f23[path][key] for key in ('bytes', 'sha256')}, 'f24': expected}
                          for path, expected in custody['before'].items()
                          if {key: f23[path][key] for key in ('bytes', 'sha256')} != expected]

    report = {'schema': 'hepta.f24.source72-original-pass-independent-data-read.v1',
              'source_commit': SOURCE, 'run': 47316838631, 'source_job': 144985946369,
              'steps': [72, 73], 'artifact_id': 15840066836, 'archive': inventory['archive'],
              'members': 153, 'decoded_bytes': inventory['decoded_bytes'], 'all_members_crc_sha_read': True,
              'original_owner_seconds': 1800, 'original_cleanup_seconds': 3,
              'suite_result': suite_result, 'suite_tree_terminal': tree,
              'actual_method_count': 8, 'original_test_log': original_logs,
              'source_pin_count': 586, 'source_maps_fully_verified': source_maps,
              'source_inventory': file_pin(full_source_path), 'source_changes_from_f23': source_changes,
              'actual_all_source_pins_equal_f24': True, 'report_physical_pin_checks': pin_checks,
              'original_inputs': {'base_cases': 232, 'complete_cases': 15830,
                  'complete_input_pin': authority['complete_inputs'], 'all_ordered_ids_checked': True},
              'complete_stream_comparisons': comparisons, 'lanes': lane_checks,
              'all_six_complete_late_streams_byte_equal': True,
              'all_six_natural_process_terminals_physically_bound': True,
              'process_results': process_results, 'current_dispatch_controls': dispatch,
              'lazy_control': lazy['observation'], 'original_independent_readback': independent,
              'construction_scope': 'SOURCE_AND_VM_ONLY',
              'whole_native_stack_qualified': False, 'complete_current_semantics_qualified': False,
              'f23_original_failure_preserved': True, 'result_transfer_to_f25': False,
              'status': 'ACTUAL_F24_ORIGINAL_SOURCE72_AND73_PASS',
              'native_or_product_or_artifact_executed_by_reader': False,
              'data_reader_seconds': time.monotonic() - started}
    target = ROOT / 'original-pass-read.json'
    with target.open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps({'report': str(target), **file_pin(target), 'status': report['status'],
                      'methods': 8, 'cases_per_complete_lane': 15830,
                      'vm_entries': lane_checks['complete-vm/candidate']['entries'],
                      'source_changes': len(source_changes), 'pin_checks': pin_checks,
                      'data_reader_seconds': report['data_reader_seconds']}), flush=True)

if __name__ == '__main__':
    main()
