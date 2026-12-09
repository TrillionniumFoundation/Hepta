"""Pure-data mapping of the finished trace; no product or repository imports."""
from pathlib import Path
from hashlib import sha256, sha1
from decimal import Decimal
import collections
import datetime
import json
import re

BASE = Path(__file__).resolve().parent
ORIGINALS = BASE / 'complete-originals-v1'
PARSED = BASE / 'trace-analysis-v1'
OUT = BASE / 'failure-matrix-v2'
TRACE_SHA = 'be6263924b59d0e45d47294db19b56a890bd1fb1c223c2aab1da36065be635fa'
trace_raw = (ORIGINALS / 'store10.strace').read_bytes()
assert len(trace_raw) == 18979864 and sha256(trace_raw).hexdigest() == TRACE_SHA
trace_lines = trace_raw.decode().splitlines()
result = json.loads((ORIGINALS / 'RESULT.json').read_bytes())
assert result['passed'] is False and result['observation_complete'] is True
assert result['all_source_bytes_modes_head_index_tree_unchanged'] is True
assert result['all_101_product_bytes_modes_unchanged'] is True
assert result['all_three_process_owners_complete_without_live_kill'] is True
parsed = json.loads((PARSED / 'REPORT.json').read_bytes())
assert parsed['unmatched_line_count'] == 0 and not parsed['pending_at_trace_end']
calls = [json.loads(line) for line in (PARSED / 'ALL-CALLS.jsonl').open()]
events = json.loads((PARSED / 'EVENTS.json').read_bytes())
by_pid = collections.defaultdict(list)
by_line = {}
for row in calls:
    by_pid[row['pid']].append(row)
    assert row['line_start'] not in by_line
    by_line[row['line_start']] = row
exits = {row['pid']: row for row in events if row['text'].startswith('+++ ')}
unknown = [row for row in calls if row['return_text'] == '?' or (row['return_text'] or '').endswith('= ?')]

def line(number):
    return {'line': number, 'text': trace_lines[number - 1]}

def call(number, pid, name):
    row = dict(by_line[number])
    assert row['pid'] == pid and row['name'] == name
    row['original_entry'] = line(row['line_start'])
    if row['line_end'] != row['line_start']:
        row['original_terminal'] = line(row['line_end'])
    if row['elapsed_seconds'] is not None:
        row['entry_plus_reported_duration_unix_ns'] = row['entry_unix_ns'] + int(Decimal(str(row['elapsed_seconds'])) * 1000000000)
    return row

def process(pid, state_suffix):
    rows = by_pid[pid]
    matching = [row for row in rows if state_suffix in row['text']]
    assert matching
    execs = [row for row in rows if row['name'] in ('execve', 'execveat')]
    assert len(execs) == 1
    return {
        'trace_id': pid,
        'exec': call(execs[0]['line_start'], pid, execs[0]['name']),
        'state_path_observation': call(matching[0]['line_start'], pid, matching[0]['name']),
        'state_suffix': state_suffix,
        'syscall_records': len(rows),
        'fsync_records': [call(row['line_start'], pid, row['name']) for row in rows if row['name'] == 'fsync'],
        'nonblocking_lock_records': [call(row['line_start'], pid, row['name']) for row in rows if row['name'] == 'flock' and 'LOCK_NB' in row['text']],
        'observed_exit': exits[pid],
    }

direct = process(1952479, '/tmp168jawqi')
assert not direct['fsync_records']
direct.update({
    'test_id': '__main__.NativeStoreArgv.test_direct_native_cli',
    'actual_method_status': 'ERROR', 'original_call_limit_seconds': 3,
    'test_source_call_line': 151,
    'kill': call(4707, 1951306, 'kill'),
    'last_selected_syscall': call(4702, 1952479, 'write'),
    'last_parent_poll': call(4705, 1951306, 'poll'),
    'last_selected_syscall_entry_to_kill_seconds': (by_line[4707]['entry_unix_ns'] - by_line[4702]['entry_unix_ns']) / 1e9,
    'finding': 'No fsync occurred in this bounded child. Its final selected syscall was a successful 480-byte stdout write. The following interval until SIGKILL contains no selected child syscall; this filter cannot classify that interval as CPU, scheduling, an unselected syscall, or tracer delay.',
})

guard = process(1955495, '/hia-agent-test-7u64ju8e/state')
guard.update({
    'test_id': '__main__.InstalledAgentStore.test_public_tools_with_no_sqlite_connection',
    'actual_method_status': 'FAIL',
    'outer_original_call_limit_seconds': 90, 'inner_original_call_limit_seconds': 3,
    'outer_guard_trace_id': 1954114,
    'test_source_inner_call_line': 338,
    'poll': call(14901, 1954114, 'poll'),
    'kill': call(14916, 1954114, 'kill'),
    'interrupted_sync': call(14913, 1955495, 'fsync'),
    'sync_entry_to_kill_request_seconds': (by_line[14916]['entry_unix_ns'] - by_line[14913]['entry_unix_ns']) / 1e9,
    'sync_entry_to_observed_death_seconds_not_returned_duration': (exits[1955495]['observed_unix_ns'] - by_line[14913]['entry_unix_ns']) / 1e9,
    'finding': 'The guard created its first native service state and its initializer was killed after the inner three-second poll timed out while the anchor fsync was outstanding. The guard then wrote traceback data and exited 1; the outer 90-second timeout did not fire. The original unittest output truncates the actual stderr tuple, so this report does not invent its missing text.',
    'guard_terminal_records': [call(n, 1954114, name) for n, name in [(14930, 'write'), (14976, 'exit_group')]],
})

replay = process(1955815, '/tmpvx7d7tos')
replay.update({
    'test_id': '__main__.InstalledAgentStore.test_public_worker_reopens_native_state_with_exact_replay',
    'actual_method_status': 'ERROR', 'original_call_limit_seconds': 3,
    'test_source_call_line': 370,
    'poll': call(15049, 1951306, 'poll'),
    'kill': call(15064, 1951306, 'kill'),
    'last_selected_syscall': call(15061, 1955815, 'openat2'),
    'finding': 'Initialization had not completed. The sole returned fsync in this child took 2.166550 seconds, followed by an interval not explained by the selected filter before opening the anchor. Parent poll reported 4.645196 seconds for the original 3000 ms request. This is not proof of a single fsync longer than the three-second cap.',
})

fresh = process(1957405, '/tmp3xkruqgb/new')
blocking = [call(n, pid, 'flock') for n, pid in [(66053, 1957401), (66142, 1957403), (66161, 1957404)]]
fresh.update({
    'test_id': '__main__.InstalledAgentStore.test_fresh_initialization_is_serialized_and_never_replaces_prior_data',
    'actual_method_status': 'ERROR',
    'production_initialize_store_limit_seconds': 10.0,
    'test_source_call_line': 589,
    'initializer_parent_thread_id': 1957400,
    'poll': call(66169, 1957400, 'poll'),
    'kill': call(66185, 1957400, 'kill'),
    'parent_reap_wait': call(66186, 1957400, 'wait4'),
    'interrupted_sync': call(66183, 1957405, 'fsync'),
    'other_thread_directory_locks': blocking,
    'lock_directory_open_records': [call(n, pid, 'openat') for n, pid in ((65642, 1957400), (66027, 1957401), (66121, 1957403), (66132, 1957404))],
    'finding': 'This child returned namespace and anchor fsyncs of 2.288211 and 4.833415 seconds, then entered another fsync at the ten-second timeout boundary. Three sibling Python threads waited about 12.99 seconds on the same state directory initialization claim. Their lock spans overlap the child timeout plus the parent wait for the killed child; they are not three serial native Store lock waits.',
})

worker = process(1959732, '/tmpo7jf6vb1/state')
store = process(1959801, '/tmpo7jf6vb1/state')
worker.update({
    'test_id': '__main__.InstalledAgentStore.test_public_worker_accepts_store_via_existing_helper_profile',
    'actual_method_status': 'ERROR', 'original_call_limit_seconds': 15,
    'test_source_call_line': 498,
    'parent_poll': call(83835, 1951306, 'poll'),
    'kill': call(141542, 1951306, 'kill'),
    'last_worker_readiness_poll': call(141314, 1959732, 'poll'),
    'earlier_store_response_wait': call(100233, 1959732, 'poll'),
    'store_child': store,
    'finding': 'The worker was still awaiting a Store response when its enclosing original 15-second subprocess call timed out. The persistent Store child had previously returned fsyncs of 1.234655, 1.219931 and 2.263454 seconds, and continued to process already-delivered work after the Python worker was killed. It then observed stdin EOF and exited 0; the observer reaped that already-exited descendant. This does not identify one common cause for every earlier uninstrumented failure.',
})

source_map = json.loads((ORIGINALS / 'INPUTS-before.json').read_bytes())
fixed = {row['path']: row for row in source_map['files']}
source_paths = {
    'tests/test_hia_agent_store_runtime.py': Path('/tmp/hia-backend-F5-native18-failure-96e358/test_hia_agent_store_runtime.py'),
    'hepta/hia_agent_store.py': Path('/tmp/hia-runtime-F5-store-static-96e358/source/hepta/hia_agent_store.py'),
    'hepta/hia_agent_store_native.py': Path('/tmp/hia-runtime-F5-store-static-96e358/source/hepta/hia_agent_store_native.py'),
    'tools/hia_agent_store_init_syscalls.S': Path('/tmp/hia-runtime-F5-store-static-96e358/source/tools/hia_agent_store_init_syscalls.S'),
    'tools/hia_agent_store_syscalls.S': Path('/tmp/hia-runtime-F5-store-static-96e358/source/tools/hia_agent_store_syscalls.S'),
}
sources = []
for name, path in source_paths.items():
    raw = path.read_bytes(); row = fixed[name]
    assert len(raw) == row['bytes'] and sha256(raw).hexdigest() == row['sha256']
    assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == row['git_blob']
    sources.append(dict(row, read_from=str(path)))

nonblocking = [row for row in calls if row['name'] == 'flock' and 'LOCK_NB' in row['text']]
returned_above_three = [row for row in calls if row['name'] == 'fsync' and (row['elapsed_seconds'] or 0) > 3]
assert {row['pid'] for row in returned_above_three} == {1952939, 1957405}
assert all((row['elapsed_seconds'] or 0) <= 3 for case in (direct, guard, replay) for row in case['fsync_records'])

profile_opens = []
for row in by_pid[1959732]:
    if row['name'].startswith('open'):
        names = re.findall(r'"([^"\n]+)"', row['text'])
        if names and '/source/' in names[0]:
            profile_opens.append((names[0], row))
counts = collections.Counter(name for name, _ in profile_opens)

report = {
    'schema': 'hepta.audit.Store10-trace-failure-matrix.v2',
    'reader_development': 'v1 included a contextual futex line in a list labelled directory-open lines. v2 retains v1 and replaces that list with four PID/name-asserted full openat records. Product data and execution are unchanged.',
    'source_commit': result['source_head'], 'source_tree': result['source_tree'],
    'diagnostic_product_passed': False, 'diagnostic_observation_complete': True,
    'product_executed_by_this_reader': False, 'prior_native18_failures_replaced': False,
    'original_caps_changed': False, 'original_source_modified': False,
    'input_trace': {'bytes': len(trace_raw), 'sha256': TRACE_SHA, 'lines': len(trace_lines)},
    'parse_scope_correction': 'The first parser field complete_syscalls means joined records, not successful or normally completed calls. Exit syscalls and killed outstanding calls have unknown return values and are classified here explicitly.',
    'parsed_records': len(calls),
    'records_with_observed_return_value': len(calls) - len(unknown),
    'no_return_exit_records': sum(row['name'] in ('exit', 'exit_group') for row in unknown),
    'killed_outstanding_call_records': [row for row in unknown if row['name'] not in ('exit', 'exit_group')],
    'unmatched_trace_lines': 0, 'pending_without_terminal_trace_record': 0,
    'cases': [direct, guard, replay, fresh, worker],
    'returned_fsyncs_above_three_seconds': returned_above_three,
    'answer_single_returned_fsync_above_three_in_failed_three_second_child': False,
    'nonblocking_flock': {'records': len(nonblocking),
        'maximum_returned_seconds': max(row['elapsed_seconds'] or 0 for row in nonblocking),
        'eagain_records': [row for row in nonblocking if 'EAGAIN' in row['text']]},
    'worker_profile_source_open_observations': {
        'trace_id': 1959732, 'total_open_records': len(profile_opens),
        'distinct_textual_paths': len(counts),
        'most_frequent': [{'path': name, 'opens': count} for name, count in counts.most_common(12)],
        'scope': 'Path-open counts only. They do not prove that reads are redundant or that any validation can safely be cached.'},
    'static_sources_checked_against_actual_F5_map': sources,
    'limits_of_attribution': [
        'All timings belong to this instrumented run and include its scheduling and tracing effects; they do not establish the cause of either earlier uninstrumented native18 failure.',
        'Do not add overlapping process or thread intervals into a common total.',
        'Unknown-return fsync records do not have a returned syscall duration. Their entry-to-kill or entry-to-death intervals are separate observations.',
        'The selected filter omitted descriptor-only metadata and other syscalls such as fchmod, fstat, close, memory operations and scheduling. Gaps are not automatically CPU work or storage waits.',
        'No argv or read/write payload was decoded, and the truncated guard traceback is not reconstructed.',
        'No safe removal of a durability barrier or source verification follows from these observations.',
    ],
    'minimal_change_assessment': [
        {'candidate': 'Remove or combine initializer fsyncs', 'decision': 'Not justified by this trace. The slow completed syncs apply to distinct namespace/anchor objects. A durability-preserving ordering proof and crash/recovery controls would be required before any change.'},
        {'candidate': 'Release the fresh initialization claim before native publication completes', 'decision': 'Not acceptable as an unproven timing fix. Current directory claim deliberately serializes the existing four-constructor invariant; the three waits are downstream of one slow initializer and its cleanup.'},
        {'candidate': 'Cache repeated installation/source validation across independent calls', 'decision': 'Not justified. Current trace proves repeated opens, not permission to remove current physical or late validation. No helper binding or validation shortcut has been implemented.'},
        {'candidate': 'Correct a proven deterministic source defect now', 'decision': 'No such minimal patch established by this trace alone. The direct three-second failure still has an unclassified final interval, and the other methods show different boundaries.'},
    ],
}
OUT.mkdir(mode=0o700, exist_ok=False)
(OUT / 'FAILURE-MATRIX.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
(OUT / 'SELECTED-ORIGINAL-LINES.txt').write_text('\n'.join(
    f'{number}: {trace_lines[number-1]}' for a,z in [(4339,4348),(4682,4711),(14893,14921),(15044,15068),(66158,66203),(83830,83836),(100233,100279),(141531,141696)] for number in range(a,z+1)) + '\n')
summary = {
    'output': str(OUT), 'bytes': (OUT/'FAILURE-MATRIX.json').stat().st_size,
    'sha256': sha256((OUT/'FAILURE-MATRIX.json').read_bytes()).hexdigest(),
    'parse_records': len(calls), 'unknown_return_classes': dict(collections.Counter(row['name'] for row in unknown)),
    'single_returned_fsync_above_three_in_failed_three_second_child': False,
    'new_product_execution': False, 'source_patch_proven': False,
}
print(json.dumps(summary, indent=2, sort_keys=True))
