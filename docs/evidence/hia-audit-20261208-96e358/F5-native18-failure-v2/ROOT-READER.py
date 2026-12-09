from pathlib import Path
import collections
import hashlib
import json
import re
import tarfile

ROOT = Path('/tmp/hia-backend-F5-native18-replay-v2-96e358')
ARCHIVE = ROOT / 'complete-originals-v1.tar.xz'
EXTRACTED = ROOT / 'complete-originals-v1'
JOB = '1a2588bfc89-e37d-1f402'
DIGEST = '60bc0d27b9063d9030556d94ce3f57a73fdeecf62ad9b7b230783a82e5daa7d4'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def strict(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            assert key not in result, key
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)

def gid(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def tree(rows):
    root = {}
    for row in rows:
        node = root
        parts = row['path'].split('/')
        assert all(part not in ('', '.', '..') for part in parts)
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row['git_mode'], row['git_blob'])
    def walk(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                mode, sha, sort = '40000', walk(value), name.encode() + b'/'
            else:
                mode, sha = value
                sort = name.encode()
            entries.append((sort, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        return gid('tree', b''.join(raw for _, raw in sorted(entries)))
    return walk(root)

def owner(row):
    assert row['complete'] is True and row['observed_echild'] is True
    assert row['external_operator_unit_cleanup_required'] is False
    assert all(row[key] == [] for key in ('errors', 'live_children_killed', 'remaining_direct_children', 'interrupted_signals'))
    assert row['elapsed_seconds'] <= 3

raw = ARCHIVE.read_bytes()
assert pin(raw) == {'bytes': 846988, 'sha256': 'a508395b133658f091b5cda263bca2bf69a30eabafb5b88c4d00a314d42bc658'}
with tarfile.open(ARCHIVE) as archive:
    members = archive.getmembers()
    assert len(members) == len({member.name for member in members}) == 158
    assert all(member.isfile() and not member.name.startswith('/') and '..' not in Path(member.name).parts for member in members)
    bodies = {member.name: archive.extractfile(member).read() for member in members}
    manifest = strict(bodies['MANIFEST.json'])
    assert pin(bodies['MANIFEST.json']) == {'bytes': 56477, 'sha256': 'd66f5c2dbbfed8ed81615925dead5a4aa7bfce1633eb23c0b796f13642a2ce6f'}
    assert manifest['original_count'] == len(manifest['originals']) == 157
    assert manifest['original_bytes'] == sum(row['bytes'] for row in manifest['originals']) == 7570342
    assert set(bodies) == {'MANIFEST.json'} | {'originals/' + row['name'] for row in manifest['originals']}
    for row in manifest['originals']:
        name = 'originals/' + row['name']
        body = bodies[name]
        assert pin(body) == {key: row[key] for key in ('bytes', 'sha256')}
        assert gid('blob', body) == row['git_blob']
        assert archive.getmember(name).mode == 0o600
        assert (EXTRACTED / name).read_bytes() == body
original = {name.removeprefix('originals/'): body for name, body in bodies.items() if name.startswith('originals/')}
result = strict(original['RESULT.json'])
assert pin(original['RESULT.json']) == {'bytes': 37178, 'sha256': '242af8aa100edb2602c8d14f34a8bae6c8cba21cae28ce3b84c25375792a0cd9'}
assert result['passed'] is False and result['whole_native_stack_qualified'] is False
assert result['source_head'] == '18fe607db5f0c0b0b1ff950c7115e5d15e282095'
assert result['operator_budget_seconds'] == result['original_job_budget_seconds'] == 21600
assert result['elapsed_seconds'] == 2604.1707774010138 < 21600
assert result['source_before'] == result['source_after']
assert result['all_source_bytes_modes_head_index_tree_unchanged'] and result['raw_commit_before_after_equal']
assert original['INPUTS-before.json'] == original['INPUTS-after.json']
source = strict(original['INPUTS-before.json'])
assert len(source['files']) == 9324 and sum(row['bytes'] for row in source['files']) == 600353343
assert tree(source['files']) == source['tree'] == result['source_tree'] == 'd7a247203c0a9237d73e170483f6de5a1235ad39'
assert gid('commit', original['COMMIT.raw']) == result['source_head']
assert [line.decode()[7:] for line in original['COMMIT.raw'].split(b'\n\n', 1)[0].splitlines() if line.startswith(b'parent ')] == [result['source_parent']]
assert result['source_parent'] == '2586e821a936bb980fb884f3b0cab641f037eb0c'
counts = collections.Counter(row['status'] for row in result['steps'])
assert counts == {'PASSED': 5, 'FAILED': 6, 'NOT_EXECUTED_ORIGINAL_CONDITION_FALSE': 7}
owners = []
streams = 0
for index, step in enumerate(result['steps']):
    if step['status'].startswith('NOT_EXECUTED'):
        continue
    assert not step['timed_out']
    owners.append(step['process_ownership'])
    owner(owners[-1])
    for suffix, field in [('sh', 'script'), ('stdout', 'stdout'), ('stderr', 'stderr')]:
        assert pin(original[f'step-{index:02}.{suffix}']) == {key: step[field][key] for key in ('bytes', 'sha256')}
    assert f'step-{index:02}.env' in original
    streams += 4
for key in ('terminal_process_ownership', 'terminal_process_ownership_after_source_seal'):
    owners.append(result[key])
    owner(owners[-1])
assert len(owners) == 13 and streams == 44
assert result['steps'][5]['exit_code'] == 1 and result['steps'][5]['original_step_budget_seconds'] is None
stderr = original['step-05.stderr'].decode()
assert 'Ran 10 tests in 186.420s' in stderr and 'FAILED (errors=4)' in stderr
assert stderr.count('\nERROR: ') == 4 and stderr.count('timed out after 90 seconds') == 1
assert stderr.count('timed out after 3 seconds') == 3
store_methods = re.findall(r'^test_[^\n ]+ \((__main__\.(?:NativeStoreArgv|InstalledAgentStore)\.[^)]+)\) \.\.\. (ok|ERROR)$', stderr, flags=re.M)
assert len(store_methods) == len({name for name, _ in store_methods}) == 10
assert collections.Counter(status for _, status in store_methods) == {'ok': 6, 'ERROR': 4}
request = strict(original['REQUEST.json'])
launch = strict(original['LAUNCH-MCP.original.json'])
authority = strict(original['AUTHORITATIVE-TERMINAL.json'])
assert request['timeout_seconds'] == 21840 and request['idempotency_key'] == 'hia-96e358-backend-exact-F5-native18-original-protocol-002'
assert launch['job']['id'] == authority['job_id'] == JOB
assert launch['job']['request_digest'] == DIGEST and launch['reused'] is False
assert launch['job']['args'] == request['args'] and launch['job']['idempotency_key'] == request['idempotency_key']
assert authority['state'] == 'failed' and authority['exit_code'] == 1 and authority['timed_out'] is False
assert authority['output_complete'] and authority['output_durable'] and authority['terminal_publication_confirmed']
assert authority['automatic_retry'] is False and not any(authority['log_truncated'].values())
scope = strict(original['REPLAY-SCOPE.json'])
assert scope['original_native_shared_seconds'] == 21600 and scope['outer_h_seconds'] == 21840
assert scope['original_stage05_explicit_seconds'] is None and scope['ten_followon_original_step_caps'] == 1800
assert scope['all_eighteen_selection_conditions_unchanged'] and scope['original_Store_and_nominal_per_call_limits_unchanged']
for name, key in [('OWNER.py', 'unchanged_owner'), ('PLAN.json', 'unchanged_plan')]:
    assert pin(original[name]) == scope[key]
data_raw = (EXTRACTED / 'DATA-RESULT.json').read_bytes()
assert pin(data_raw) == {'bytes': 34722, 'sha256': '37f35d8d0b3b5a32dc66eb4bb28b6d159bfbc5e9e88e28dfc47875a3b7789ae8'}
data = strict(data_raw)
assert data['passed_data_capture'] and not data['product_execution'] and not data['source_qualification_added']
assert data['original_job'] == JOB and data['original_request_digest'] == DIGEST
assert data['captured_originals_and_selected_products_reread_equal'] and data['archive']['sha256'] == pin(raw)['sha256']
owner(data['terminal_process_ownership'])
assert len(data['release']['files']) == 101 and sum(row['bytes'] for row in data['release']['files'].values()) == 83983447
comparisons = data['original_to_installed_complete_comparisons']
assert len(comparisons) == 8 and all(row['equal_bytes'] and row['original_pin'] == row['installed_pin'] for row in comparisons)
assert data['package_stream']['pin']['bytes'] == 83988065
assert data['package_stream']['pin']['sha256'] == '55cb5a572d7bbe2c1c7e9802e49145a445c4daba8408aaeb3d409d3b28dfe6b6'
psi = strict(original['psi/RESULT.json'])
samples = [strict(line) for line in original['psi/samples.jsonl'].splitlines()]
assert len(samples) == psi['samples'] == 76
assert psi['native_job_id'] == JOB and psi['native_request_digest'] == DIGEST
assert psi['product_executed'] is False and psi['product_source_or_output_modified'] is False and psi['root_cause_proven'] is False
assert psi['sampling_interval_seconds'] == 30 and psi['metadata_errors'] == 0 and psi['final_report_observed']
assert all(samples[index]['observed_at_unix_ns'] < samples[index + 1]['observed_at_unix_ns'] for index in range(75))
assert samples[0]['native_final_report_observed'] is False and samples[-1]['native_final_report_observed'] is True
io_full = [float(re.search(r'^full avg10=([0-9.]+)', sample['io_pressure'], re.M).group(1)) for sample in samples]
assert min(io_full) == 4.44 and max(io_full) == 79.39
prior = strict(Path('/tmp/hia-backend-F5-store10-diagnostic-96e358/complete-originals-v1/PRODUCTS-before.json').read_bytes())
assert set(prior) == set(data['release']['files'])
changed = [name for name in prior if prior[name] != data['release']['files'][name]]
assert changed == ['compiler-manifest.json']
compiler_bodies = [(ROOT / 'terminal-readback-v1' / f'{version}-compiler-manifest.json').read_bytes() for version in ('v1', 'v2')]
for body, expected in zip(compiler_bodies, (prior['compiler-manifest.json'], data['release']['files']['compiler-manifest.json'])):
    assert pin(body) == {key: expected[key] for key in ('bytes', 'sha256')}
    assert gid('blob', body) == expected['git_blob'] and expected['mode'] == 0o400
compiler = [strict(body) for body in compiler_bodies]
assert set(compiler[0]) == set(compiler[1])
assert [key for key in compiler[0] if compiler[0][key] != compiler[1][key]] == ['cold_report_sha256']
review = {
    'schema': 'hepta.audit.root-F5-native18-v2-complete-review.v1',
    'passed_data_review': True, 'product_reexecuted': False, 'original_product_passed': False,
    'original_job_id': JOB, 'original_request_digest': DIGEST,
    'archive': pin(raw), 'manifest': pin(bodies['MANIFEST.json']), 'data_result': pin(data_raw),
    'original_files_full_bytes_verified': 157, 'original_bytes': 7570342, 'archive_members': 158,
    'archive_originals_mode': 0o600, 'actual_original_modes_preserved_in_manifest': True,
    'full_source_maps_and_git_tree_reconstructed': True, 'full_source_map_files': 9324,
    'full_source_bytes_identified': 600353343, 'root_all_source_bodies_read': False,
    'process_owners_strict': 13, 'complete_step_script_stdout_stderr_env_files': streams,
    'step_status_counts': dict(counts), 'original_store_tests': 10, 'original_store_passes': 6,
    'original_store_errors': 4, 'timeout_counts_seconds': {'3': 3, '90': 1},
    'gate_elapsed_seconds': result['elapsed_seconds'], 'gate_budget_seconds': 21600,
    'stage05_explicit_budget_seconds': None, 'supervisor_seconds': 21840,
    'v1_v2_installed_products_compared': 101, 'identical_complete_file_pins': 100,
    'only_changed_file': 'compiler-manifest.json', 'only_changed_manifest_field': 'cold_report_sha256',
    'producer_complete_body_comparisons_consistent': 8, 'root_all_installed_product_bodies_read': False,
    'passive_pressure_samples': 76, 'io_full_avg10_percent_range': [min(io_full), max(io_full)],
    'pressure_is_concurrent_system_observation_not_call_causal_proof': True,
    'root_cause_proven': False, 'whole_native_stack_qualified': False,
}
target = ROOT / 'ROOT-COMPLETE-ORIGINAL-REVIEW-v1.json'
target.write_text(json.dumps(review, sort_keys=True, indent=2) + '\n')
print(json.dumps({'path': str(target), **pin(target.read_bytes())}))
