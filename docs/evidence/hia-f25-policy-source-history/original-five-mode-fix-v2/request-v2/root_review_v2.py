"""Review the concrete v2 materialization change as data; execute no candidate code."""
import ast
import hashlib
import json
from pathlib import Path
import stat
import time

START = time.monotonic_ns()
HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'f25-original-five-prepare-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


old_request = json.loads((OLD / 'REQUEST.json').read_bytes())
new_request_raw = (HERE / 'REQUEST.json').read_bytes()
new_request = json.loads(new_request_raw)
assert pin(new_request_raw)['git_blob'] == '2ca3df36bc9b9adfbe64f9e3968ee363100af5e4'
changed = {k for k in old_request.keys() | new_request.keys() if old_request.get(k) != new_request.get(k)}
assert changed == {'schema', 'prepare', 'prepare_command', 'prepare_idempotency_key',
                   'prior_prepare_failure', 'posix_profiles'}
prepare = (HERE / 'prepare_f25.py').read_bytes()
assert pin(prepare) == new_request['prepare']
assert pin(prepare)['git_blob'] == 'a9838f22ed7e8f0fa9d9551562931f759a16cf0c'
assert new_request['prepare_command'] == ['/usr/bin/python3', '-I', '-B', '-c', prepare.decode()]
tree = ast.parse(prepare)
umask_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
               and any(k.arg == 'umask' for k in n.keywords)]
assert len(umask_calls) == 1
checkout = umask_calls[0]
assert ast.unparse(checkout.func) == 'subprocess.check_output'
argv = checkout.args[0]
assert isinstance(argv, ast.List)
assert [ast.literal_eval(argv.elts[k]) for k in (0, 1, 3, 4, 5)] == [
    '/usr/bin/git', '-C', 'worktree', 'add', '--detach']
assert ast.literal_eval(next(k.value for k in checkout.keywords if k.arg == 'umask')) == 0o022
assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and n.func.attr in ('umask', 'chmod', 'fchmod') for n in ast.walk(tree))
equal_inputs = []
for name in ('run_original_five.py', 'materialization-input.json',
             'reference-hia-core.yml', 'original-five.spec.json'):
    raw = (HERE / name).read_bytes()
    assert raw == (OLD / name).read_bytes(), name
    equal_inputs.append({'path': name, **pin(raw)})
assert new_request['original_cold_qualification_seconds'] == 180
assert new_request['original_cold_cleanup_seconds'] == 3
assert new_request['original_cold_observer_outer_seconds'] == 756
assert new_request['original_five_timeout_seconds'] == 3600
assert new_request['prepare_timeout_seconds'] == 180
assert new_request['tmpdir_override_added'] is False

mode_audits = []
audit_root = Path('/tmp/hia-f25-mode-readback-a0c846c577cc-v1')
fields = {'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
          'st_size', 'st_mtime_ns', 'st_ctime_ns'}
for role, digest, count, total, profile in (
    ('reference', '5f4adb8255e28d8430c9832ed196c011cc7b957ba340c26b2f1a654da94615dd',
     8599, 563683947, {'100644': 0o600, '100755': 0o700}),
    ('authored', '3b25a4bd4fadd1caa7aa6d166335f7c7a931f056f0e8621cd2b1f41771ae191e',
     8600, 563857282, {'100644': 0o644, '100755': 0o755}),
):
    raw = (audit_root / (role + '-report.json')).read_bytes()
    assert pin(raw)['sha256'] == digest
    report = json.loads(raw)
    assert report['passed'] and not report['native_executed'] and not report['source_modified']
    assert report['before_identity'] == report['after_identity']
    assert report['probe_process_umask'] == '0077'
    assert len(report['snapshots']) == 2 and report['snapshots'][0] == report['snapshots'][1]
    rows = report['snapshots'][0]
    assert len(rows) == count and len({r['path'] for r in rows}) == count
    assert sum(r['bytes'] for r in rows) == total
    for row in rows:
        metadata = row['metadata']
        assert set(metadata) == fields
        assert stat.S_ISREG(metadata['st_mode']) and metadata['st_nlink'] == 1
        assert stat.S_IMODE(metadata['st_mode']) == profile[row['git_mode']]
        assert metadata['st_size'] == row['bytes']
        assert bool(metadata['st_mode'] & stat.S_IXUSR) == (row['git_mode'] == '100755')
    mode_audits.append({'role': role, 'report': pin(raw), 'files': count,
                        'source_bytes': total, 'both_complete_snapshots_equal': True})

result = {'schema': 'hepta.f25-original-five.root-materialization-review.v2',
          'status': 'REVIEWED_EXACT_PREPARE_V2_THEN_UNCHANGED_ORIGINAL_FIVE',
          'request': pin(new_request_raw), 'prepare': pin(prepare),
          'prior_root_review': pin((OLD / 'root-request-review.json').read_bytes()),
          'complete_forward_diff': pin((HERE / 'prepare-forward.diff').read_bytes()),
          'changed_request_keys': sorted(changed), 'unchanged_complete_inputs': equal_inputs,
          'actual_complete_mode_audits': mode_audits,
          'native_owner_seconds': 180, 'cleanup_seconds': 3,
          'cold_observer_seconds': 756, 'original_five_seconds': 3600,
          'parent_umask_and_original_native_environment_unchanged': True,
          'single_new_checkout_child_umask': '0022',
          'v1_failure_preserved': True, 'original_validation_criteria_unchanged': True,
          'candidate_or_native_code_executed_by_review': False,
          'elapsed_ns': time.monotonic_ns() - START}
raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
(HERE / 'root-review-v2.json').write_bytes(raw)
print(json.dumps({'status': result['status'], 'report': pin(raw), 'elapsed_ns': result['elapsed_ns']}))
