"""Read the exact retained original tail diagnostics, without product execution."""
from pathlib import Path
import hashlib
import json

B = Path('/tmp/hia-backend-F4-store-worker-fix-96e358/exact-originals-v1')
R = Path('/tmp/hia-root-F4-tail05-review-96e358')
M = json.loads((B / 'MANIFEST.json').read_bytes())
F4 = json.loads(Path('/tmp/hia-root-F4-publication-review-96e358/INPUTS.reconstructed.json').read_bytes())
source = {row['path']: row for row in F4['files']}

def digest(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def pin(data, expected):
    assert digest(data) == {key: expected[key] for key in ('bytes', 'sha256')}

for row in M['files']:
    data = (B / row['name']).read_bytes()
    pin(data, row)
    if row['name'].startswith('source/'):
        pin(data, source['tools/' + Path(row['name']).name])

r = json.loads((B / 'tail/RESULT.json').read_bytes())
assert not r['passed'] and r['original_per_call_limits_unchanged'] is True
assert r['original_stage05_budget_seconds'] is None
assert r['original_job_budget_seconds'] == 21600 and r['operator_component_limit_seconds'] == 900
assert r['new_component_budget_is_original_workflow_budget'] is False
assert len(r['steps']) == 5 and [x['exit_code'] for x in r['steps']] == [0, 0, 0, 0, 1]
commands = []
for i, step in enumerate(r['steps']):
    for stream in ('stdout', 'stderr', 'script'):
        path = B / 'tail' / step[stream]['path']
        if not path.exists():
            assert stream == 'script' and i == 4
            path = R / 'step-04.sh'
        data = path.read_bytes()
        pin(data, step[stream])
        if stream == 'script':
            prefix = b'set -euo pipefail\n'
            assert data.startswith(prefix)
            command = data[len(prefix):]
            assert len(command) == step['original_command_bytes']
            assert hashlib.sha256(command).hexdigest() == step['original_command_sha256']
            commands.append(command)
    assert step['timed_out'] is False
suffix = b''.join(commands)
assert suffix == Path('/tmp/hia-backend-F4-store-worker-fix-96e358/STAGE05-ORIGINAL-UNEXECUTED-TAIL.sh').read_bytes()
original = Path('/tmp/hia-root-F4-native18-failure-96e358/original-small/step-05.sh').read_bytes()
assert original.endswith(suffix) and original.count(suffix) == 1
owners = [x['process_ownership'] for x in r['steps']] + [r['terminal_owner'], r['terminal_owner_after_seal']]
for owner in owners:
    assert owner['complete'] and owner['observed_echild']
    assert not owner['external_operator_unit_cleanup_required']
    assert all(owner[k] == [] for k in ('errors', 'interrupted_signals', 'live_children_killed', 'remaining_direct_children'))
assert r['source_before'] == r['source_after'] and r['products_before'] == r['products_after']
archive_base = Path('/tmp/hia-root-Store-worker-originals-96e358/original-36/v2')
assert r['source_before']['manifest_sha256'] == hashlib.sha256((archive_base / 'FIXTURE-BEFORE.json').read_bytes()).hexdigest()
assert r['products_before']['manifest_sha256'] == hashlib.sha256((archive_base / 'PRODUCTS-BEFORE.json').read_bytes()).hexdigest()
assert (B / 'tail/ORACLE-BEFORE.json').read_bytes() == (B / 'tail/ORACLE-AFTER.json').read_bytes()
oracle = json.loads((B / 'tail/ORACLE-BEFORE.json').read_bytes())
assert len(oracle) == 1
assert oracle[0]['path'] == '/home/qian-qi/hia-audit-96e358051fdd-backend-F4-native18-v1/tmp/core-edit/nominal-constructor/hia-nominal-constructor'
error = (B / 'tail/step-04.stderr').read_text()
assert 'FileNotFoundError' in error and 'owner.image.bin' in error
authority = json.loads(json.loads((R / 'AUTHORITATIVE-STATUS.json').read_bytes())['content'][0]['text'])
assert authority['job_id'] == '1a257cde4fd-e37d-1e769' and authority['state'] == 'failed'
assert authority['exit_code'] == 1 and not authority['timed_out']
assert all(authority[k] for k in ('output_complete', 'output_durable', 'terminal_publication_confirmed'))
review = {
    'schema': 'hepta.audit.native05.original-tail.root-readback.v1',
    'data_review_passed': True, 'product_run_passed': False,
    'job_id': authority['job_id'], 'original_complete_tail_commands': 5,
    'actual_command_statuses': ['PASS', 'PASS', 'PASS', 'PASS', 'FAIL'],
    'elapsed_seconds': r['elapsed_seconds'], 'new_diagnostic_budget_seconds': 900,
    'original_step05_individual_budget_seconds': None, 'original_job_budget_seconds': 21600,
    'all_five_scripts_and_ten_output_streams_full_bytes_checked': True,
    'all_five_original_commands_reconstructed_as_exact_original_suffix': True,
    'outer_owner_records': 7, 'all_owners_ECHILD_no_livekill': True,
    'fixture_and_products_full_map_digests_match_previously_completely_read_Store_v2_maps': True,
    'oracle_directory_original_roster': oracle,
    'failure': 'owner.image.bin absent before first constructor reference case',
    'original_result': digest((B / 'tail/RESULT.json').read_bytes()),
    'old_presentation_copies_not_used_as_original_bytes': True,
    'three_builder_sources_match_exact_F4_full_map': True,
    'product_reexecution': False, 'whole_native18_qualified': False,
}
raw = (json.dumps(review, sort_keys=True, indent=2) + '\n').encode()
dest = R / 'ROOT-EXACT-TAIL-REVIEW.json'
assert not dest.exists() or dest.read_bytes() == raw
dest.write_bytes(raw)
print(json.dumps({'passed': True, 'review': str(dest), **digest(raw)}))
