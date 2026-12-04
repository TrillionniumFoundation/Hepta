"""Read original fixed CI data only; never import or execute an artifact."""
import argparse
import hashlib
import json
from pathlib import Path


def pin(path):
    data = path.read_bytes()
    return {
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
    }


def progress(path, complete):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    stopped = []
    current = None
    started = []
    for index, row in enumerate(rows):
        assert set(row) == {'event', 'id'}, (index, row)
        assert isinstance(row['id'], str) and row['id'], (index, row)
        if index % 2 == 0:
            assert row['event'] == 'started' and current is None, (index, row)
            current = row['id']
            started.append(current)
        else:
            assert row['event'] == 'stopped' and row['id'] == current, (index, row, current)
            stopped.append(current)
            current = None
    if complete:
        assert current is None
    assert len(set(started)) == len(started), 'duplicate case ID'
    return {'pin': pin(path), 'events': len(rows), 'started': len(started),
            'stopped': len(stopped), 'pending': current,
            'first_started': started[0], 'last_stopped': stopped[-1]}, started, stopped


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--artifact', type=Path, required=True)
    parser.add_argument('--f22-inventory', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    decoded = args.artifact / 'decoded'
    base = decoded / 'hia-slot-operations-source' / 'complete-VM-4m2vj3hg'
    freeze_path = base / 'qualification-source-freeze.json'
    freeze = json.loads(freeze_path.read_text())
    supervisor_path = base / 'complete' / 'supervisor.json'
    supervisor = json.loads(supervisor_path.read_text())
    inventory = json.loads(args.f22_inventory.read_text())
    source = {row['path']: row for row in inventory}
    assert len(source) == len(inventory) == 8597
    assert supervisor['product_after'] == freeze['files']
    frozen_rows = []
    for name, original in sorted(freeze['files'].items()):
        actual = source[name]
        assert original == {key: actual[key] for key in ('bytes', 'sha256')}, name
        frozen_rows.append({'path': name, **original, 'git_blob': actual['git_blob']})
    vm_paths = [
        'tests/hia_independent_vm.py',
        'tests/hia_slot_operations_observer.py',
        'tools/build_hia_slot_operations.py',
        'tests/test_hia_slot_vm_oracle_independence.py',
        'tests/hia_service_bootstrap_observer.py',
        'tests/hia_bootstrap_observer_recovery_history.py',
        'tests/hia_service_bootstrap_support.py',
        'tests/test_hia_bootstrap_observer_exception_retention.py',
    ]
    vm_rows = [dict(source[name], present_in_this_gate_freeze=name in freeze['files'])
               for name in vm_paths]
    assert [row['present_in_this_gate_freeze'] for row in vm_rows] == [True] * 4 + [False] * 4
    owner_rows = []
    progress_rows = {}
    derived_reference = None
    original_reference = None
    for group in ('original248-original-1', 'original248-original-2',
                  'derived7574-original-1', 'derived7574-original-2',
                  'original248-vm', 'derived7574-vm'):
        directory = base / 'complete' / group
        owner_path = directory / 'result.json'
        owner = json.loads(owner_path.read_text())
        command = owner['command']
        cleanup = owner['owned_cleanup']
        owner_rows.append({
            'group': group, 'result_pin': pin(owner_path),
            'elapsed_seconds': owner['elapsed_seconds'],
            'requested_timeout_seconds': command['timeout_seconds'],
            'effective_timeout_seconds': command['effective_timeout_seconds'],
            'exit_code': owner['exit_code'], 'timed_out': owner['timed_out'],
            'cleanup_budget_seconds': command['cleanup_seconds'],
            'cleanup': cleanup, 'stdout': owner['stdout'], 'stderr': owner['stderr'],
            'interpreter': command['argv'][0],
        })
        summary, starts, stops = progress(directory / 'observation' / 'progress.jsonl',
                                         complete=group != 'derived7574-vm')
        progress_rows[group] = summary
        if group.startswith('original248'):
            assert len(starts) == len(stops) == 248
            if original_reference is None:
                original_reference = stops
            else:
                assert stops == original_reference
        elif group != 'derived7574-vm':
            assert len(starts) == len(stops) == 7574
            if derived_reference is None:
                derived_reference = stops
            else:
                assert stops == derived_reference
        else:
            assert stops == derived_reference[:len(stops)]
            assert starts == derived_reference[:len(starts)]
            assert len(starts) == len(stops) + 1
            assert owner['timed_out'] and owner['exit_code'] == -15
            assert cleanup['reaped'] and not cleanup['after'] and not cleanup['middle']
    assert supervisor['status'] == 'HOLD' and supervisor['source_stable']
    readback = json.loads((args.artifact / 'readback.json').read_text())
    assert readback['all_members_crc_checked'] and not readback['artifact_executed']
    assert len(readback['members']) == 164
    report = {
        'schema': 'hia-f22-original-source48-diagnostic-v1',
        'commit': '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9',
        'tree': '59f4552d0794d6c2a206624d8858bc62b90de410',
        'run_id': 47280066275, 'job_id': 144863207578, 'step_number': 48,
        'artifact_id': 15820357474,
        'actual_result': 'FAIL',
        'suite': {'original_methods': 3, 'passed_methods': 2, 'failed_methods': 1,
                  'unittest_elapsed_seconds': 1803.236,
                  'failed_method': 'test_01_complete_original248_and_derived7574_via_independent_VM',
                  'original_assertion': 'complete Slot original248/derived7574 comparison HOLD',
                  'assertion_source': 'tests/test_hia_slot_operations_native.py:71',
                  'call_source': 'tests/test_hia_slot_operations_native.py:185'},
        'archive_pin': pin(args.artifact / 'original.zip'),
        'full_artifact_readback_pin': pin(args.artifact / 'readback.json'),
        'full_crc_checked_members': len(readback['members']),
        'full_original_log_pin': pin(decoded / 'hia-slot-operations-source.log'),
        'original_freeze_pin': pin(freeze_path),
        'original_supervisor_pin': pin(supervisor_path),
        'source_inventory_pin': pin(args.f22_inventory),
        'all_130_original_frozen_source_pins_match_f22_and_late_supervisor': len(frozen_rows) == 130,
        'frozen_source_pins': frozen_rows,
        'eight_integrated_vm_candidate_paths': vm_rows,
        'source_gate_vm_scope': 'Only the four Slot-related paths are admitted by this original gate; the other four bootstrap paths belong to separate gates.',
        'original_shared_matrix_budget_seconds': 1800,
        'original_supervisor_wall_seconds': supervisor['wall_seconds'],
        'original_supervisor_failure': supervisor['failure'],
        'owners': owner_rows,
        'progress': progress_rows,
        'strict_alternating_events_checked': True,
        'derived_vm_completed_and_pending_ids_equal_original_order_prefix': True,
        'original_group_order_equal_across_all_three_observations': True,
        'artifact_executed': False,
        'historical_rog_candidate_pass_does_not_close_this_original_ci_failure': True,
        'causal_claim_from_hardware_or_python_difference': False,
        'performance_blocker': 'OPEN',
    }
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'report': str(args.output), 'report_pin': pin(args.output),
                      'derived_vm': progress_rows['derived7574-vm'],
                      'frozen_sources': len(frozen_rows), 'owners': len(owner_rows)}, indent=2))


if __name__ == '__main__':
    main()
