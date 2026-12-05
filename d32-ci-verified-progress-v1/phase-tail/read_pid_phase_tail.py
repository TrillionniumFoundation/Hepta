"""Pure-data join of exact D32 original journal receipts and exec-only trace.

No artifact is executed. Original process times are used only when the actual
request deadline has not been clamped by the global deadline. Trace line order
is reported as observed order, never invented wall-clock timestamps.
"""
from pathlib import Path
import base64
import hashlib
import json
import re
import struct

BASE = Path('/tmp/d32-ci-original-recovery-v2')
DATA = BASE / 'verified-phase-semantics-v1'
OUT = BASE / 'phase-tail-review'
OUT.mkdir(exist_ok=True)


def pin(raw):
    return {'bytes': len(raw), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(), 'sha256': hashlib.sha256(raw).hexdigest()}


def read_json(path):
    raw = path.read_bytes()
    return json.loads(raw), pin(raw)


summary, summary_pin = read_json(DATA / 'SUMMARY.json')
inventory, inventory_pin = read_json(BASE / 'verified-v1/all-raw-members.json')
by_member = {row['path']: row for row in inventory}
assert len(by_member) == len(inventory) == 2071
assert summary['head'] == '495810ff84ad91b2dd5547251274af2658d09f05'
trace_member = 'verified-native-cold.native-cold.observer/native-owner.exec.trace'
trace_path = BASE / 'verified-v1/selected' / trace_member
trace_raw = trace_path.read_bytes()
assert pin(trace_raw) == {k: by_member[trace_member][k] for k in ('bytes', 'git_blob', 'sha256')}
trace_lines = trace_raw.decode('utf-8').splitlines()
events = []
for lineno, line in enumerate(trace_lines, 1):
    match = re.fullmatch(r'(\d+)\s+(.*)', line)
    assert match, (lineno, line)
    pid, body = int(match[1]), match[2]
    event = {'line': lineno, 'pid': pid, 'raw': line}
    if body.startswith(('execve(', 'execveat(')):
        event['kind'] = 'exec'
    elif body.startswith('--- SIGCHLD '):
        child = re.search(r'\bsi_pid=(\d+)', body)
        code = re.search(r'\bsi_code=([A-Z_]+)', body)
        status = re.search(r'\bsi_status=([A-Za-z_0-9-]+)', body)
        assert child and code and status, event
        event.update(kind='child_signal', child=int(child[1]), code=code[1], status=status[1])
        cpu = re.search(r'\bsi_utime=(\d+)(?: /\* ([0-9.]+) s \*/)?.*\bsi_stime=(\d+)(?: /\* ([0-9.]+) s \*/)?', body)
        if cpu:
            event['raw_si_utime'] = int(cpu[1])
            event['raw_si_stime'] = int(cpu[3])
            event['strace_si_utime_seconds_annotation'] = cpu[2]
            event['strace_si_stime_seconds_annotation'] = cpu[4]
    elif body.startswith('--- SIGTERM '):
        sender = re.search(r'\bsi_pid=(\d+)', body)
        event.update(kind='term_signal', sender=int(sender[1]) if sender else None)
    elif body.startswith('+++ killed by '):
        event.update(kind='killed', signal=body.split()[3])
    else:
        continue
    events.append(event)

owner = summary['original_cold_owner']
assert owner['status'] == 2 and owner['work_seconds'] == 180 and owner['cleanup_seconds'] == 3
assert owner['final_children_absent'] and owner['final_echild_observed'] and owner['every_pid_start_identity_has_terminal_reap']
deadline = owner['deadline_ns']
phase_rows = []
phase_pids = {}
selected_events = {}
for path in sorted((DATA / 'phase-reports').glob('*.json')):
    phase, phase_pin = read_json(path)
    name = phase['phase']
    stream = (DATA / 'process-receipts' / (name + '.ndjson')).read_bytes()
    assert pin(stream) == phase['process_report']
    rows = [json.loads(line) for line in stream.splitlines()]
    assert len(rows) == phase['process_calls']
    request_pids = set()
    processes = []
    for row in rows:
        assert row['request_capture_complete'] and row['receipt_capture_complete']
        req = base64.b64decode(row['request_capture_base64'], validate=True)
        rec = base64.b64decode(row['receipt_capture_base64'], validate=True)
        assert pin(req) == row['parts']['request'] and pin(rec) == row['parts']['receipt']
        assert req[:8] == b'HIASUB01' and rec[:8] == b'HIASBR01' and len(rec) == 128
        rq = struct.unpack_from('<4Q', req)
        rw = struct.unpack('<16Q', rec)
        request_pids.add(rq[1])
        assert rw[14] == row['recorded_elapsed_ns']
        assert rq[2] == row['request_deadline_ns']
        if row['global_deadline_clamped']:
            assert rq[2] == deadline and row['request_construction_time_ns'] is None
        elif row['owner_kind'] == 0:
            assert row['request_construction_time_ns'] == rq[2] - row['plan_seconds'] * 1_000_000_000
        processes.append({'sequence': row['sequence'], 'request_pid': rq[1], 'child_pid': rw[4], 'elapsed_ns': rw[14], 'global_deadline_clamped': row['global_deadline_clamped'], 'request_construction_time_ns': row['request_construction_time_ns'], 'request_pin': pin(req), 'receipt_pin': pin(rec)})
    assert len(request_pids) == 1, (name, request_pids)
    pid = next(iter(request_pids))
    assert pid not in phase_pids, (pid, name, phase_pids.get(pid))
    phase_pids[pid] = name
    phase_execs = [e for e in events if e['kind'] == 'exec' and e['pid'] == pid]
    exits = [e for e in events if e['kind'] == 'child_signal' and e['child'] == pid]
    term = [e for e in events if e['kind'] in ('term_signal', 'killed') and e['pid'] == pid]
    assert len(phase_execs) == 1, (name, phase_execs)
    for e in phase_execs + exits + term:
        selected_events[e['line']] = e
    last = processes[-1]
    last_child_execs = [e for e in events if e['kind'] == 'exec' and e['pid'] == last['child_pid']]
    last_child_exits = [e for e in events if e['kind'] == 'child_signal' and e['child'] == last['child_pid']]
    assert len(last_child_execs) == 1 and last_child_exits, (name, last['child_pid'])
    direct = {e['pid'] for e in last_child_exits}
    last_owner_exits = [e for e in events if e['kind'] == 'child_signal' and e['pid'] == pid and e['child'] in direct]
    for e in last_child_execs + last_child_exits + last_owner_exits:
        selected_events[e['line']] = e
    phase_rows.append({'phase': name, 'phase_report': phase_pin, 'journal': phase['journal']['encoded'], 'planned_records': phase['planned_records'], 'complete_records': phase['complete_records'], 'whole_plan_consumed': phase['whole_plan_consumed'], 'first_unjournaled_plan_node': phase['first_unjournaled_plan_node'], 'partial_decoded_record': phase['partial_decoded_record'], 'status_counts': phase['status_counts'], 'original_archive_present': phase['original_archive_present'], 'driver_pid_from_every_original_request': pid, 'process_calls': len(rows), 'clamped_calls': sum(r['global_deadline_clamped'] for r in rows), 'sum_child_recorded_elapsed_ns_not_wall': sum(r['recorded_elapsed_ns'] for r in rows), 'first_unclamped_request_start_ns': phase['earliest_unclamped_ordinary_request_start_ns'], 'last_unclamped_process_end_ns_is_not_last_case_time': phase['latest_unclamped_ordinary_process_end_ns'], 'last_process': last, 'driver_exec_events': phase_execs, 'driver_observed_exit_events': exits, 'driver_observed_term_events': term, 'last_process_trace_exec_and_reap': last_child_execs + last_child_exits + last_owner_exits})

by_phase = {r['phase']: r for r in phase_rows}
a = by_phase['original-scalar-casts']
b = by_phase['modified-scalar-casts']
assert a['driver_pid_from_every_original_request'] == 24453 and b['driver_pid_from_every_original_request'] == 24452
for row in (a, b):
    assert row['complete_records'] == row['planned_records'] == 23768
    assert row['whole_plan_consumed'] and row['status_counts'] == {'0': 23768}
    assert row['first_unjournaled_plan_node'] is None and row['partial_decoded_record'] is None
    assert not row['original_archive_present']
assert any(e['code'] == 'CLD_EXITED' and e['status'] == '0' and e['pid'] == owner['leader_pid'] for e in a['driver_observed_exit_events'])
assert any(e['kind'] == 'term_signal' and e['sender'] == owner['leader_pid'] for e in b['driver_observed_term_events'])
assert any(e['code'] == 'CLD_KILLED' and e['status'] == 'SIGTERM' for e in b['driver_observed_exit_events'])
assert not any(e['code'] == 'CLD_EXITED' and e['status'] == '0' for e in b['driver_observed_exit_events'])
assert a['last_process']['sequence'] == b['last_process']['sequence'] == 23752
assert a['clamped_calls'] == 887 and b['clamped_calls'] == 938
assert len(phase_rows) == 26 and sum(r['complete_records'] for r in phase_rows) == 237466
selected = [selected_events[k] for k in sorted(selected_events)]
lines_raw = ('\n'.join(f"{e['line']}: {e['raw']}" for e in selected) + '\n').encode()
(OUT / 'exact-phase-trace-lines.txt').write_bytes(lines_raw)
report = {'schema': 'hepta.d32.original-verified-exec-only-phase-tail-readback.v1', 'source_head': summary['head'], 'original_run': 47475355294, 'original_job': 145533384133, 'artifact_id': 15913627917, 'native_executed': False, 'qualification_granted': False, 'original_gate_reclassified': False, 'original_full_zip': summary['archive'], 'whole_member_inventory': inventory_pin, 'full_phase_summary': summary_pin, 'full_trace': pin(trace_raw), 'full_trace_lines': len(trace_lines), 'selected_trace_lines': pin(lines_raw), 'phase_count': len(phase_rows), 'completed_records': sum(r['complete_records'] for r in phase_rows), 'sealed_archives': summary['archive_count'], 'sealed_nodes': summary['archived_node_count'], 'original_owner': owner, 'phases': phase_rows, 'observations': ['Both scalar plans have all 23768 complete records, every status zero, no partial record or pending original plan node.', 'Original scalar driver PID24453 exits naturally0; modified scalar PID24452 receives SIGTERM from the cold master after its last child PID29428 has exited0.', 'Neither scalar archive exists in the complete original ZIP inventory; no master.receipt exists.', 'The last887/938 scalar process requests use the global clamped deadline. Their true construction timestamps are not encoded; the last unclamped process end must not be called the final case completion time.', 'The original trace selects exec calls and signals without timestamps and does not record fsync/pread/pwrite or SHA program counters. It supports order/PID relations, not tail wall-time attribution.', 'Original scalar driver exit0 implies its source terminal fsync, stream-SHA finalize, independent full-journal SHA equality and64B success output returned successfully. It does not imply the master had collected or archived it.', 'Modified scalar complete journal proves all nodes/serialized chunks were present; it does not locate the interrupt within dispatch, fsync, whole-journal SHA, comparison or success output.'], 'timing_bounds': {'cold_start_ns': owner['start_ns'], 'global_deadline_ns': deadline, 'cleanup_start_ns': owner['cleanup_start_ns'], 'report_ns': owner['report_ns'], 'original_scalar_first_request_to_global_deadline_ns': deadline - a['first_unclamped_request_start_ns'], 'modified_scalar_first_request_to_global_deadline_ns': deadline - b['first_unclamped_request_start_ns'], 'these_are_upper_bounds_from_first_request_not_phase_wall': True, 'last_case_to_driver_exit_wall_unknown': True, 'driver_exit_to_archive_wall_unknown': True, 'fsync_vs_full_SHA_split_unknown': True}}
raw = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
(OUT / 'report.json').write_bytes(raw)
print(json.dumps({'passed': True, 'report': pin(raw), 'selected_trace_lines': pin(lines_raw), 'phase_count': len(phase_rows), 'scalar_pids': [24453, 24452], 'clamped': [a['clamped_calls'], b['clamped_calls']], 'qualification': False}, sort_keys=True))
