#!/usr/bin/env python3
"""Independent complete current-byte/physical check of the two data preparations."""

import hashlib
import json
from pathlib import Path
import stat


BASE = Path('/tmp/hia-emit64-ndu-bootstrap-001')
FIELDS = ('dev', 'ino', 'size', 'mode', 'nlink', 'uid', 'gid', 'mtime_ns', 'ctime_ns')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(info):
    return {key: getattr(info, 'st_' + key) for key in FIELDS}


def take(path):
    path = Path(path)
    assert path.is_absolute() and all(not part.is_symlink() for part in (path, *path.parents))
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    raw = path.read_bytes()
    after = path.lstat()
    assert stamp(before) == stamp(after) and len(raw) == after.st_size
    return raw, {'path': str(path), **pin(raw), 'physical': stamp(after)}


reports = {}
expected = {}
observed_before = {}
for name in ('local001/PREPARE_READBACK.json', 'public-layout001/PREPARE_READBACK.json'):
    raw, row = take(BASE / name)
    observed_before[row['path']] = row
    value = json.loads(raw)
    assert value['passed'] and value['native_calls'] == value['network_calls'] == value['subprocess_calls'] == 0
    assert value['member_count'] == 333 and value['member_bytes'] == 47911927
    assert value['prepared_root_count'] == 7 and value['prepared_root_bytes'] == 3678177
    assert not value['current_bootstrap_selected'] and not value['root_execution']
    assert value['explicit_file_inputs_before'] == value['explicit_file_inputs_after']
    assert value['prepared_outputs_before'] == value['prepared_outputs_after']
    assert value['ci_receipt_declaration']['physical_ci_roots_observed'] is False
    for graph in ('explicit_file_inputs_before', 'prepared_outputs_before'):
        for path, record in value[graph].items():
            assert path not in expected or expected[path] == record
            expected[path] = record
    reports[name] = value
assert reports['local001/PREPARE_READBACK.json']['all_archive_members_verified'] == reports['public-layout001/PREPARE_READBACK.json']['all_archive_members_verified']
assert reports['local001/PREPARE_READBACK.json']['ci_receipt_declaration'] == reports['public-layout001/PREPARE_READBACK.json']['ci_receipt_declaration']
binding_raw, binding_row = take(BASE / 'ORIGINAL_INPUT_BINDING.json')
observed_before[binding_row['path']] = binding_row
binding = json.loads(binding_raw)
assert binding['passed'] and binding['seven_prepared_contents_match']
assert binding['current_inputs_before'] == binding['current_inputs_after']
assert binding['fixture_is_git_checkout'] is False
for path, record in binding['current_inputs_before'].items():
    converted = {'path': path, **{key: record[key] for key in ('bytes', 'sha256', 'git_blob')},
                 'physical': dict(zip(FIELDS, record['physical'], strict=True))}
    assert path not in expected or expected[path] == converted
    expected[path] = converted
for path, record in expected.items():
    raw, actual = take(path)
    assert actual == record
    observed_before[path] = actual
for name in ('prepare_roots.py', 'check_data_inputs.py', 'final_readback.py',
             'prepare_roots_ci.sh', 'SCOPE.md', 'ARTIFACT_MANIFEST.json'):
    raw, row = take(BASE / name)
    assert row['path'] not in observed_before or row == observed_before[row['path']]
    observed_before[row['path']] = row
observed_after = {path: take(path)[1] for path in observed_before}
assert observed_before == observed_after
ci_path = BASE / 'local001/ci/root-transport-locators.json'
ci_pin = pin(take(ci_path)[0])
assert ci_pin == {'bytes': 1933, 'sha256': '08071317c377e5dfaff2defd9d2532787f8cf238b87db13fcd8afb47868e11c4',
                  'git_blob': '55ab658c9e632429dcb20884a811fc8d71a5008a'}
result = {
    'schema': 'hepta.hia.emit64-ndu-seven-root-delivery.v1', 'passed': True,
    'scope': 'DATA_PREPARATION_AND_INPUT_DECLARATION_ONLY',
    'source': observed_before[str(BASE / 'prepare_roots.py')],
    'ci_shell': observed_before[str(BASE / 'prepare_roots_ci.sh')],
    'actual_local_root_directory': str(BASE / 'local001/roots'),
    'actual_local_receipt': reports['local001/PREPARE_READBACK.json']['actual_local_receipt'],
    'deterministic_ci_receipt': {'path': str(ci_path), **ci_pin},
    'ci_root_directory_declaration': '/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots',
    'ci_physical_observation_claimed': False,
    'local_preparations': 2, 'each_all_members': 333, 'each_expanded_bytes': 47911927,
    'seven_roots_bytes': 3678177, 'public_layout_fixture_is_git_checkout': False,
    'original_ndu_seven_input_contents_match': True, 'old_receipt_pin_reused': False,
    'current_inputs_count': len(observed_before),
    'current_input_bytes': sum(row['bytes'] for row in observed_before.values()),
    'before': observed_before, 'after': observed_after, 'unchanged': True,
    'native_calls': 0, 'network_calls': 0, 'product_calls': 0,
    'historical_qualification_reused': False,
    'product_owned_file_boundary_changed': False,
    'product_budgets_seconds': [180, 120, 20, 30],
}
raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
path = BASE / 'DELIVERY.json'
with path.open('xb') as stream:
    stream.write(raw)
assert take(path)[0] == raw
print(json.dumps({'passed': True, 'delivery': pin(raw), 'source': pin(take(BASE / 'prepare_roots.py')[0]),
                  'ci_receipt': ci_pin, 'inputs': len(observed_before),
                  'bytes': result['current_input_bytes'], 'native_calls': 0}, sort_keys=True))
