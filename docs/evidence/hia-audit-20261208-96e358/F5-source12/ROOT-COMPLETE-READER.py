from pathlib import Path
import argparse
import collections
import hashlib
import json
import re
import tarfile

p = argparse.ArgumentParser()
p.add_argument('--base', type=Path, required=True)
p.add_argument('--archive-bytes', type=int, required=True)
p.add_argument('--archive-sha256', required=True)
a = p.parse_args()
assert a.archive_bytes > 0 and re.fullmatch(r'[0-9a-f]{64}', a.archive_sha256)
BASE = a.base
ROOT = BASE / 'original-154'
OUT = BASE / 'independent-review-v1'
OUT.mkdir(exist_ok=False)


def pin(path):
    raw = path.read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def read(path):
    return json.loads(path.read_bytes())


archive = BASE / 'originals.tar.xz'
assert pin(archive) == {'bytes': a.archive_bytes, 'sha256': a.archive_sha256}
with tarfile.open(archive, 'r:xz') as tf:
    members = tf.getmembers()
    assert len(members) == 155 and all(m.isfile() for m in members)
    assert all(not m.name.startswith('/') and '..' not in Path(m.name).parts for m in members)
    assert len({m.name for m in members}) == 155
    manifest = json.loads(tf.extractfile('READBACK-MANIFEST.json').read())
    assert len(manifest) == 154 and len({row['path'] for row in manifest}) == 154
    assert set(row['path'] for row in manifest) | {'READBACK-MANIFEST.json'} == {m.name for m in members}
    original_bytes = sum(row['bytes'] for row in manifest)
    assert original_bytes > 0 and original_bytes <= 128 * 1024 * 1024
    for row in manifest:
        raw = tf.extractfile(row['path']).read()
        assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
        assert (ROOT / row['path']).read_bytes() == raw

old_paths_file = Path('/tmp/hia-backend-F5-source12-originals-96e358/fixed-inputs/OLD-F4-source12-checked-paths.json')
assert pin(old_paths_file) == {'bytes': 13528, 'sha256': '1ba373f6ad8a655b495c9bf2f5e32476c595edf8e6e2e5a2c7ebbbbfa2f126ad'}
old_paths = read(old_paths_file)
assert len(old_paths) == len(set(old_paths)) == 152
dynamic = [
    ('tmp/hia-service-bootstrap-fixed-words', 'bootstrap-word-packets-', 'bootstrap-word-packets-cl9fiyn_'),
    ('tmp/hia-service-bootstrap-runtime-source/component', 'source-', 'source-4112366-1796765863359254296'),
    ('tmp/hia-service-verification-source/fixed/observations', 'VM-base185-', 'VM-base185-b2b8_4mx'),
    ('tmp/hia-service-verification-source/fixed/observations', 'unbound-cell-protocol-', 'unbound-cell-protocol-tdxc1ydi'),
    ('tmp/hia-service-verification-source/fixed/observations', 'unselected-base185-', 'unselected-base185-whvbe_0y'),
]
replacements = {}
for parent, prefix, previous in dynamic:
    matches = sorted(p for p in (ROOT / parent).iterdir() if p.name.startswith(prefix))
    assert len(matches) == 1 and matches[0].is_dir() and not matches[0].is_symlink()
    replacements[previous] = matches[0].name
selected = {'/'.join(replacements.get(part, part) for part in Path(name).parts) for name in old_paths}
assert len(selected) == 152
assert {row['path'] for row in manifest} == selected | {'execution-inputs/REQUEST.json', 'execution-inputs/AUTHORITATIVE-TERMINAL.json'}
assert 'tmp/hia-service-bootstrap-runtime-source/suite/report.json' in selected

authority = read(ROOT / 'execution-inputs/AUTHORITATIVE-TERMINAL.json')
assert pin(ROOT / 'execution-inputs/AUTHORITATIVE-TERMINAL.json') == {'bytes': 732, 'sha256': 'f79d51eea5895d0d7f1a995a5d50c5484e354339595db984021dea00cd3f0219'}
assert authority['job_id'] == '1a25868fffd-e37d-1f061'
launch = read(ROOT / 'execution-inputs/LAUNCH-SOURCE12.raw.json')
request = read(ROOT / 'execution-inputs/REQUEST.json')
assert pin(ROOT / 'execution-inputs/LAUNCH-SOURCE12.raw.json') == {'bytes': 1779, 'sha256': '4b782cd2fe4172c10f65216c386cf1dd03c714185896f4037d3db9f08555f226'}
assert pin(ROOT / 'execution-inputs/REQUEST.json') == {'bytes': 1022, 'sha256': '332f3021c3d2c0179078fb2aa629cbae5e277f9d1c8144fc4d08c7f4374d6c47'}
assert launch['job']['id'] == authority['job_id'] and launch['job']['request_digest'] == 'ff6f37935dbe641a1a7ff66c8dbcca4f3add9f053a196e8f02b905106b327c65'
assert launch['job']['request_fingerprint'] == 18405991308158985242
assert launch['job']['args'] == request['args'] and launch['job']['executable'] == request['executable']
assert launch['job']['idempotency_key'] == request['idempotency_key']
assert authority['state'] == 'succeeded' and authority['exit_code'] == 0 and not authority['timed_out']
assert all(authority[k] for k in ('output_complete', 'output_durable', 'terminal_publication_confirmed'))
result = read(ROOT / 'RESULT.json')
assert pin(ROOT / 'RESULT.json') == {'bytes': 20323, 'sha256': 'ac194ea5c4279943a2b434921eca8acf54179b4c80363d69519fab4781cf85d7'}
assert result['passed'] and result['all_selected_run_blocks_passed'] and not result['step_errors']
assert result['original_job_budget_seconds'] == result['operator_budget_seconds'] == 21600
assert result['elapsed_seconds'] < 21600
assert result['source_head'] == '18fe607db5f0c0b0b1ff950c7115e5d15e282095'
assert result['source_tree'] == 'd7a247203c0a9237d73e170483f6de5a1235ad39'
assert result['source_parent'] == '2586e821a936bb980fb884f3b0cab641f037eb0c'
raw_commit = (ROOT / 'COMMIT.raw').read_bytes()
assert hashlib.sha1(b'commit ' + str(len(raw_commit)).encode() + b'\0' + raw_commit).hexdigest() == result['source_head']
assert (ROOT / 'INPUTS-before.json').read_bytes() == (ROOT / 'INPUTS-after.json').read_bytes()
assert (ROOT / 'INPUTS-before.json').read_bytes() == Path('/tmp/hia-backend-F5-store10-diagnostic-96e358/complete-originals-v1/INPUTS-before.json').read_bytes()
assert result['source_before'] == result['source_after']
assert result['source_before']['files'] == 9324 and result['source_before']['file_bytes'] == 600353343
assert pin(ROOT / 'INPUTS-before.json') == {'bytes': 2755863, 'sha256': '4c23c067b832854d15d17d33677ac0df11ebf64428c26ff6bfbe527534853caf'}
assert pin(ROOT / 'execution-inputs/source12-owner.py') == {'bytes': 25335, 'sha256': '2c5214e6c9191073a824694a550393063c9a40832f08fed4b92f2b446106f078'}
assert result['all_source_bytes_modes_head_index_tree_unchanged']
source_map = read(ROOT / 'INPUTS-before.json')
source_files = {row['path']: row for row in source_map['files']}

plan_path = ROOT / 'execution-inputs/SOURCE12-PLAN.json'
assert pin(plan_path) == result['plan_pin']
plan = read(plan_path)
records = plan['source_prerequisites'] + plan['selected_original_steps']
assert len(records) == len(result['steps']) == 12
owners = []
for i, (record, step) in enumerate(zip(records, result['steps'])):
    assert (ROOT / f'step-{i:02}.sh').read_bytes() == record['run'].encode()
    assert step['status'] == 'PASSED' and step['exit_code'] == 0 and not step['timed_out']
    assert step['original_step_budget_seconds'] == record['explicit_step_budget_seconds']
    assert step['elapsed_seconds'] < step['timeout_seconds']
    if i >= 6:
        assert step['original_step_budget_seconds'] == step['timeout_seconds'] == 1800
    for suffix, key in [('sh', 'script'), ('stdout', 'stdout'), ('stderr', 'stderr')]:
        assert pin(ROOT / f'step-{i:02}.{suffix}') == {k: step[key][k] for k in ('bytes', 'sha256')}
    owners.append(step['process_ownership'])
owners += [result['terminal_process_ownership'], result['terminal_process_ownership_after_source_seal']]
assert len(owners) == 14
for owner in owners:
    assert owner['complete'] and owner['observed_echild'] and not owner['errors']
    assert not owner['live_children_killed'] and not owner['remaining_direct_children']

paths = ['step-06.stdout', 'step-07.stdout', 'step-08.stdout', 'step-09.stdout', 'tmp/hia-service-bootstrap-runtime-source/suite.stderr.log']
groups = []
all_ids = []
for path in paths:
    matches = re.findall(r'^(test_\S+) \(([^)]+)\) \.\.\. (ok|skipped[^\n]*|FAIL|ERROR)', (ROOT / path).read_text(), re.M)
    assert matches and all(status == 'ok' for _, _, status in matches)
    ids = [identifier for _, identifier, _ in matches]
    groups.append({'log': path, 'method_executions': len(ids), 'ids': ids})
    all_ids.extend(ids)
assert [g['method_executions'] for g in groups] == [10, 10, 3, 5, 8]
assert len(all_ids) == 36 and len(set(all_ids)) == 31
assert {k: v for k, v in collections.Counter(all_ids).items() if v > 1} == {identifier: 2 for identifier in groups[3]['ids']}

s8root = ROOT / 'tmp/hia-service-bootstrap-runtime-source'
producer = read(s8root / 'report.json')
suite = read(s8root / 'suite/report.json')
reader = read(s8root / 'independent-readback.json')
assert producer['status'] == suite['status'] == 'PASS_COMPLETE_SUITE'
assert pin(s8root / 'suite/report.json') == producer['suite_report']
assert pin(s8root / 'report.json') == reader['producer_report']
assert pin(s8root / 'suite/events.jsonl') == suite['events']
assert suite['planned'] == suite['starts'] == suite['stops'] == groups[-1]['ids'] == reader['ordered_ids']
assert suite['run'] == len(suite['planned']) == 8
assert all(v == 'success' for v in suite['method_statuses'].values())
assert all(suite[k] == 0 for k in ('errors', 'failures', 'skips', 'expected_failures', 'unexpected_successes'))
events = [json.loads(line) for line in (s8root / 'suite/events.jsonl').read_text().splitlines()]
assert len(events) == 16
for i, identifier in enumerate(suite['planned']):
    assert events[2*i] == {'event': 'start', 'id': identifier}
    assert events[2*i+1] == {'event': 'stop', 'id': identifier, 'status': 'success'}
assert reader['status'] == 'PASS_READBACK_ONLY' and reader['construction_scope'] == 'SOURCE_AND_VM_ONLY'
assert producer['source_before'] == producer['source_after'] and len(producer['source_before']) == 613
for path, row in producer['source_before'].items():
    assert row['sha256'] == source_files[path]['sha256'], path

component_dirs = list((s8root / 'component').iterdir())
assert len(component_dirs) == 1 and component_dirs[0].is_dir()
component = component_dirs[0]
originals = component / 'originals'
original_authority = read(originals / 'authority.json')
inputs = read(originals / 'complete-inputs.json')
cases = inputs['cases']
ids = [case['id'] for case in cases]
assert len(ids) == len(set(ids)) == 15830
assert original_authority['base_count'] == 232 and original_authority['count'] == 15830
assert original_authority['ordered_ids'] == ids
assert pin(originals / 'complete-inputs.json') == original_authority['complete_inputs']
assert original_authority['originals_equal'] and original_authority['process_terminal_complete'] and original_authority['late_channel_complete_and_equal']
assert [lane['label'] for lane in original_authority['lanes']] == ['basis-first', 'basis-second', 'complete-first', 'complete-second']
for lane in original_authority['lanes']:
    label = lane['label']
    for key, path in [('report', originals / label / 'report.json'), ('result', originals / (label + '.result.json')), ('start', originals / (label + '.start.json')), ('terminal', originals / label / 'process-terminal.json')]:
        assert pin(path) == lane[key]
    terminal = read(originals / label / 'process-terminal.json')
    assert terminal['natural_exit'] and terminal['owned_group_gone'] and terminal['status'] == 'TERMINAL_COMPLETE'

lanes = []
for lane, expected_entries, reader_key in [('vm', 1358722, 'VM'), ('unselected', 0, 'unselected')]:
    directory = component / ('complete-' + lane)
    comparison = read(directory / 'report.json')
    candidate = read(directory / 'candidate/report.json')
    terminal = read(directory / 'candidate/process-terminal.json')
    dispatch = read(directory / 'current-dispatch/report.json')
    assert comparison['status'] == 'PASS_FINITE_ONLY'
    assert comparison['count'] == candidate['count'] == reader[reader_key]['count'] == 15830
    assert comparison['ordered_ids'] == candidate['ordered_ids'] == ids
    assert comparison['full_raw_byte_equality'] and comparison['complete_late_byte_equality'] and comparison['complete_case_terminals_equal']
    assert comparison['terminal_late_difference_count'] == 0
    assert candidate['native_or_VM_entries'] == reader[reader_key]['entries'] == expected_entries
    assert candidate['differences'] == 0 and not candidate['unraisables']
    assert candidate['status'] == 'CHECKPOINT_CANDIDATE_COMPLETE' and candidate['late_comparison'] == 'PENDING_PROCESS_TERMINAL'
    assert pin(directory / 'candidate/report.json') == comparison['candidate_report']
    assert pin(directory / 'candidate/process-terminal.json') == comparison['candidate_terminal']
    assert terminal['status'] == 'TERMINAL_COMPLETE' and terminal['natural_exit'] and terminal['owned_group_gone']
    assert pin(directory / 'current-dispatch/report.json') == comparison['current_dispatch']['report']
    assert dispatch['status'] == 'PASS_CURRENT_INIT_AND_PROGRAM_PROCESS_ONLY'
    assert reader[reader_key]['actual_full_raw_equal'] and reader[reader_key]['complete_late_equal']
    lanes.append({'lane': lane, 'cases': 15830, 'actual_entry_count': expected_entries, 'comparison_and_terminal_and_current_dispatch_reports_checked': True, 'current_dispatch_scope': dispatch['status']})

review = {
    'schema': 'hepta.audit.F5.Source12.independent-complete-readback.v1',
    'independent_complete_readback_passed': True,
    'job_id': authority['job_id'],
    'head': result['source_head'], 'tree': result['source_tree'], 'sole_parent': result['source_parent'],
    'archive': pin(archive), 'archive_regular_members': 155, 'original_members': 154, 'original_bytes': original_bytes,
    'original_canonical_paths_preserved': 152, 'additional_operator_originals': 2,
    'data_collection_scope': 'All canonical152 original small-evidence paths plus the original request and authority. Five dynamic directories each admitted exactly once. No product rerun; old F4 151-to152 archive correction is separate history.',
    'result': pin(ROOT / 'RESULT.json'),
    'original_selected_blocks': 12, 'all_block_exit_zero': True,
    'original_total_budget_seconds': 21600, 'actual_total_seconds': result['elapsed_seconds'],
    'original_source8_budget_seconds': 1800, 'actual_source8_seconds': result['steps'][10]['elapsed_seconds'],
    'source8_remaining_seconds': 1800 - result['steps'][10]['elapsed_seconds'],
    'test_executions': 36, 'unique_test_method_ids': 31, 'repeat_executions': 5, 'skipped': 0,
    'complete_log_method_groups': groups,
    'outer_workflow_owner_records': 14, 'all_outer_owners_ECHILD_no_live_kills': True,
    'complete_9324_source_maps_equal_and_match_independent_F5_map': True,
    'source8_current_source_members': 613, 'source8_suite_methods': 8,
    'complete_original_base_cases': 232, 'derived_case_ids_each_lane': 15830,
    'lanes': lanes,
    'large_raw_observation_streams_separately_downloaded_and_recomputed_by_root': False,
    'large_channel_comparison_evidence': 'Original producer and independent original protocol reader receipts; complete reports, terminal receipts and all declared small evidence are read here. In particular the 760288413-byte complete observation channels are not independently transferred in this review.',
    'interpreter': result['python_identity'], 'operator_host': result['operator_host'],
    'old_F2_ROG_timeout_replaced': False, 'source_speedup_causal_claim': False,
    'whole_hia_core_workflow_qualified': False, 'whole_native_stack_qualified': False, 'whole_worker_qualified': False,
    'formal_or_default_gate_launched_by_this_review': False,
}
destination = OUT / 'INDEPENDENT-COMPLETE-READBACK.json'
destination.write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'path': str(destination), **pin(destination), 'gate': 'PASS_SOURCE12_ONLY', 'originals': 154, 'test_executions': 36, 'unique_methods': 31, 'Source8_seconds': result['steps'][10]['elapsed_seconds']}, ensure_ascii=False))
