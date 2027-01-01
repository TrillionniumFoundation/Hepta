import ast
import hashlib
import json
from pathlib import Path

ROOT = Path('/tmp/hia-root-recovered-a79e-r23')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def check(raw, expected):
    assert all(pin(raw)[key] == expected[key] for key in ('bytes', 'sha256', 'git_blob'))

raw = (ROOT / 'android-readonly-retry-candidate.json').read_bytes()
check(raw, {'bytes': 297880, 'sha256': '665c2c74953727231d58532669a44a23b3029c8b9a77c9e45f1efb5fb8a8ae93', 'git_blob': '84607f39c17b9c9c8bd5744fcdeaacc86743ca2b'})
candidate = json.loads(raw)
correction_raw = (ROOT / 'android-readonly-retry-original-byte-correction.json').read_bytes()
check(correction_raw, {'bytes': 581447, 'sha256': '578fb34fe27e1e53b16eb50ac6a190fa0c895207b4f591e60d7eac03ad93074a', 'git_blob': '935701e95ccc612fad94cba77e0a142c7c06217e'})
correction = json.loads(correction_raw)
assert correction['source_and_test_execution_unchanged'] is True
assert correction['new_test_executions'] == correction['new_device_or_SSH_executions'] == 0
first_raw = (ROOT / 'android-readonly-retry-first-controls.json').read_bytes()
check(first_raw, candidate['original_first_metadata_failure'])
first = json.loads(first_raw)
transport_corrections = {}
for attempt, old in [('r1', first['originals']), ('r2', candidate['complete_originals'])]:
    actual = correction['complete_originals'][attempt]
    assert set(actual) == set(old)
    changed_streams = []
    for name, row in actual.items():
        check(row['utf8'].encode(), row)
        check(old[name]['utf8'].encode(), old[name])
        if row['utf8'] != old[name]['utf8']:
            assert name.endswith('.stderr')
            assert row['utf8'].encode() == b'Connection closed by 10.77.0.2 port 22\r\n'
            assert old[name]['utf8'].encode() == b'Connection closed by 10.77.0.2 port 22\n'
            changed_streams.append(name)
    assert len(changed_streams) == 16
    report_pins = json.loads(actual['REPORT.json']['utf8'])['files']
    assert len(report_pins) == (154 if attempt == 'r1' else 155)
    for name, row in report_pins.items():
        check(actual[name]['utf8'].encode(), row)
    transport_corrections[attempt] = changed_streams
originals = correction['complete_originals']['r2']
for name, row in originals.items():
    assert Path(name).is_absolute() is False and '..' not in Path(name).parts
    check(row['utf8'].encode(), row)
before = originals['BEFORE.py']['utf8']
after = originals['CANDIDATE.py']['utf8']
check(before.encode(), candidate['before'])
check(after.encode(), candidate['after'])
carrier_bytes = (ROOT / 'android-r33-carrier.json').read_bytes()
assert pin(carrier_bytes)['git_blob'] == candidate['before_carrier']
carrier = json.loads(carrier_bytes)
assert carrier['after']['utf8'] == before
check(before.encode(), carrier['after'])
assert len(candidate['spans']) == 1
span = candidate['spans'][0]
assert before.count(span['before']) == after.count(span['after']) == 1
assert before.replace(span['before'], span['after'], 1) == after
assert after.replace(span['after'], span['before'], 1) == before
functions = []
for source in (before, after):
    tree = ast.parse(source)
    functions.append({n.name: ast.dump(n, include_attributes=False) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))})
assert set(functions[0]) == set(functions[1])
changed = [k for k in functions[0] if functions[0][k] != functions[1][k]]
assert changed == ['remote'] and len(functions[0]) - 1 == 14
for key in ('command', 'read', 'save'):
    assert functions[0][key] == functions[1][key]

for row in candidate['trigger_originals']:
    check(row['utf8'].encode(), row)
trigger = {Path(row['path']).suffix: row for row in candidate['trigger_originals'] if Path(row['path']).suffix in ('.stdout', '.stderr')}
assert trigger['.stdout']['utf8'] == ''
assert trigger['.stderr']['utf8'].encode() == b'Connection closed by 10.77.0.2 port 22\r\n'
assert trigger['.stderr']['bytes'] == 40
returned = next(json.loads(x['utf8']) for x in candidate['trigger_originals'] if x['path'].endswith('.RETURNED.json'))
assert returned['returncode'] == 255 and not returned['timed_out']
assert returned['group_absent'] and returned['ECHILD'] and returned['cleanup_errors'] == []
assert returned['elapsed'] < returned['timeout_seconds'] == 10

report = json.loads(originals['REPORT.json']['utf8'])
assert report['status'] == 'PASS' and report['tests'] == 12
assert report['errors'] == report['failures'] == report['skips'] == 0
assert report['actual_ADB_commands'] == report['actual_device_effects'] == 0
assert report['original_readonly_absolute_seconds'] == 10 and report['max_additional_attempts'] == 1
assert (report['original_device_seconds'], report['cleanup_reserve'], report['outer_seconds']) == (900, 90, 960)
for name, row in report['files'].items():
    check(originals[name]['utf8'].encode(), row)
test_source = originals['TEST_RETRY.py']['utf8']
test_names = sorted(n.name for n in ast.walk(ast.parse(test_source)) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_'))
assert len(test_names) == len(set(test_names)) == 12
stderr = originals['TEST.stderr']['utf8']
assert all(name in stderr for name in test_names) and 'Ran 12 tests' in stderr and stderr.rstrip().endswith('OK')
first_report = json.loads(correction['complete_originals']['r1']['REPORT.json']['utf8'])
assert first_report['status'] == 'FAIL' and first_report['failures'] == 1

b_raw = (ROOT / 'android-installed-B-readonly-report.json').read_bytes()
assert pin(b_raw)['git_blob'] == '8f5ad7bf48da2737db3ac8f0e77c7598aba8f143'
b = json.loads(b_raw)
assert b['status'] == 'PASS_READONLY_ORIGINAL_INSTALLED_B' and b['observed_private_generation'] == 'B'
assert b['device_mutations'] == b['server_starts'] == b['server_stops'] == 0 and b['closure'] == []
assert not b['observation_grants_retry'] and not b['observation_grants_success'] and not b['whole_android_release_qualified']
assert len(b['commands']) == 69
for command in b['commands']:
    assert command['returncode'] == 0 and not command['timed_out'] and command['status'] == 'COMPLETE'
    assert command['ECHILD'] and command['group_absent'] and command['cleanup_errors'] == []
for key in ('source', 'git', 'tool_domains'):
    left, right = b[key + '_before'], b[key + '_after']
    assert left['bytes'] == right['bytes'] and left['sha256'] == right['sha256']
for key, value in b['held_before'].items():
    assert b['held_after'][key] == value
assert b['remote_before'] == b['remote_after']

out = {
    'schema': 'hepta.audit.android-readonly-retry-root-review.v1',
    'status': 'PASS_SOURCE_AND_COMPLETE_ORIGINAL_METADATA_CONTROLS',
    'candidate': pin(raw), 'before': candidate['before'], 'after': candidate['after'],
    'complete_original_byte_correction': pin(correction_raw),
    'original_lossy_transport_packets_preserved': True,
    'lossy_transport_streams_corrected_from_original_bytes': transport_corrections,
    'original_carrier': candidate['before_carrier'], 'changed_functions': changed,
    'unchanged_functions': 14, 'reversible_spans': 1,
    'complete_original_records_verified': len(originals), 'retained_original_control_files': len(report['files']),
    'metadata_tests': test_names, 'metadata_test_python': report['python'],
    'first_metadata_failure_preserved': candidate['original_first_metadata_failure'],
    'last_B_observation': pin(b_raw), 'B_observation_commands': 69,
    'read_retry_scope': {'only_original_fixed_readonly_remote_owner_argv': True, 'max_additional_attempts': 1, 'same_absolute_seconds': 10, 'exact_stderr_bytes': 40, 'only_returncode': 255, 'complete_original_failure_and_success_receipts_required': True, 'all_sealing_before_strict_deadline': True},
    'effectful_ADB_retries_allowed': False, 'timeout_or_unknown_effect_retries_allowed': False,
    'device_daemon_or_security_policy_mutations': False,
    'full_device_plan_and_owner_budgets_unchanged': {'device': 900, 'cleanup_reserve': 90, 'outer': 960},
    'source_candidate_admitted_for_original_plan': True,
    'whole_android_release_qualified': False,
    'next_execution_conditions': 'Preserve all prior attempts; use the original source/identity checks and new private operation. Current B remains installed. Complete the original acknowledgement-bound recovery before any fresh full A/B plan. A read-only retry cannot repeat any device effect or admit unknown state.'
}
(ROOT / 'android-readonly-retry-root-review.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps({k: out[k] for k in ('status', 'unchanged_functions', 'reversible_spans', 'complete_original_records_verified', 'retained_original_control_files', 'source_candidate_admitted_for_original_plan')}))
