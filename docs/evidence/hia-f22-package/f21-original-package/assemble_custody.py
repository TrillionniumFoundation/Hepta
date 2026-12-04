import hashlib
import json
from pathlib import Path

base = Path('/workspace/scratch/a0c846c577cc')
root = base / 'f21-package'
out = root / 'custody'
out.mkdir(exist_ok=True)
def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
items = []
transports = json.loads((root / 'terminal-transport.json').read_text())['results']
all_files = [f for item in transports if item['request']['kind'] == 'small' for f in item['result']['files']]
all_files += json.loads((root / 'remaining-transport.json').read_text())['files']
for row in all_files:
    raw = row['text'].encode()
    assert len(raw) == row['size'] and hashlib.sha256(raw).hexdigest() == row['sha256'] and row['eof']
    path = Path(row['path']).name
    (out / path).write_bytes(raw)
    items.append({'path': path, 'remote_path': row['path'], 'remote_version': row['version'], **identity(raw)})
cold_raw = (root / 'hia-cold.complete.json').read_bytes()
assert len(cold_raw) == 261557 and hashlib.sha256(cold_raw).hexdigest() == '329a21969f0f655bde704973d7a21d918456cf05fd96982eef8d16e14e66befa'
(out / 'hia-cold.json').write_bytes(cold_raw)
items.append({'path': 'hia-cold.json', **identity(cold_raw)})
cold = json.loads(cold_raw)
assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
assert cold['nested_wall_elapsed_ns'] < 180000000000 and cold['cleanup_wall_elapsed_ns'] < 3000000000
assert len(cold['phases']) == 60
assert sum(row['node_count'] for row in cold['phases']) == 479882
assert all(row['node_count'] == row['nodes_retained'] and row['returncode'] == 0 and row['sealed'] and row['cleanup_complete'] for row in cold['phases'])
inventory = json.loads((base / 'f21-root/actual-authoring/selected/source-after.json').read_text())
sources = {row['path']: row for row in inventory}
assert len(cold['source_manifest']) == 1897
assert all(sources[path]['sha256'] == sha for path, sha in cold['source_manifest'].items())
result = json.loads((out / 'result.json').read_text())
for step in result['steps']:
    for name in ('stdout', 'stderr'):
        raw = (out / Path(step[name]['path']).name).read_bytes()
        assert step[name]['bytes'] == len(raw) and step[name]['sha256'] == hashlib.sha256(raw).hexdigest()
assert [(x['ci_step'], x['status']) for x in result['steps']] == [(7, 'SUCCESS'), (8, 'SUCCESS'), (9, 'SUCCESS'), (10, 'SUCCESS'), (11, 'FAILURE')]
stderr = (out / 'step-11.stderr').read_text()
assert 'hia-safe-core-prove' in stderr and 'FileNotFoundError' in stderr
report = {'schema': 'hepta.hia.f21-original-package-independent-readback.v1', 'source_commit': result['source_head'], 'source_tree': result['source_tree'], 'job_id': '1a23f9cefd4-e37d-7ecb', 'whole_original_result': 'FAILURE', 'first_failure': 'Original check_verified_shared_build attempted stat of absent reinstalled hia-safe-core-prove; source-built companion existed under core-edit/supplied-proof but original staging install list omitted it.', 'cold': {'full_report': identity(cold_raw), 'native_source_count': 1897, 'source_hashes_match_exact_f21_inventory': True, 'phase_count': 60, 'node_count': 479882, 'all_decoded_phase_records_passed': True, 'inner_elapsed_seconds': cold['nested_wall_elapsed_ns'] / 1e9, 'inner_budget_seconds': 180, 'cleanup_elapsed_seconds': cold['cleanup_wall_elapsed_ns'] / 1e9, 'cleanup_budget_seconds': 3, 'all_original_phase_journals_downloaded_in_this_readback': False}, 'step_outcomes': [{key: value for key, value in step.items() if key in ('ci_step', 'name', 'status', 'returncode', 'elapsed_ns', 'script_sha256')} for step in result['steps']], 'metadata_correction': 'The retained original wrapper labels yaml_step 6..10; exact YAML zero-based indexes are 5..9 and GitHub CI step numbers remain 7..11. Scripts match the original frozen workflow bytes; raw request/result files are preserved unchanged.', 'failure_retained_after_fix': True, 'next_source': '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9', 'next_change': 'One additional original install input for the already-built proof companion; all original publication checks and budgets remain.', 'files': items, 'whole_worker_qualified': False, 'whole_original_ci_qualified': False, 'all_blockers_closed': False}
(out / 'readback.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'files': len(items), 'bytes': sum(x['bytes'] for x in items), 'cold_seconds': report['cold']['inner_elapsed_seconds'], 'cause': report['first_failure']}))
