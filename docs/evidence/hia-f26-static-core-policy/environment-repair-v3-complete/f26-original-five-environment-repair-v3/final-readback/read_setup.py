"""Read complete captured setup data; never execute a wheel or product artifact."""
from pathlib import Path
import ast
import hashlib
import json
import time
from urllib.parse import urlsplit, unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPECTED = {'setuptools': '78.1.1', 'wheel': '0.46.3',
            'z3-solver': '4.15.4.0', 'jsonschema': '4.26.0'}
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

started = time.monotonic_ns()
files = {}
observations = []
for carrier in ('full-files.json', 'package-streams.json'):
    raw = (HERE/carrier).read_bytes()
    observations.append({'carrier': carrier, **pin(raw)})
    for row in json.loads(raw)['files']:
        name = Path(row['path']).name
        assert name not in files, name
        content = row['text'].encode('utf-8')
        actual = pin(content)
        assert row['eof'] is True
        assert (row['size'], row['sha256']) == (actual['bytes'], actual['sha256']), name
        assert row['version'] and row['path'].endswith('/environment-repair-jsonschema-v3/'+name)
        files[name] = (row, content)

def document(name):
    return json.loads(files[name][1])

report = document('report.json')
wheelhouse = document('wheelhouse-report.json')
pip = document('pip-install-report.json')
before, after = document('before-packages.json'), document('after-packages.json')
assert report['passed'] is True and wheelhouse['passed'] is True
assert report['product_head'] == HEAD and report['product_tree'] == TREE
assert report['source_before'] == report['source_after']
assert report['source_before']['head'] == HEAD and report['source_before']['tree'] == TREE
assert report['source_before']['files'] == 8602 and report['source_before']['bytes'] == 563875787
assert report['source_before']['all_bytes_verified'] is True
assert report['old_failure_before'] == report['old_failure_after']
assert report['all_source_bytes_unchanged'] is True
assert report['old_failure_all_recorded_bytes_unchanged'] is True
for key in ('native_commands_executed', 'old_failure_relabelled',
            'original_gate_budgets_changed', 'tmpdir_override_added'):
    assert report[key] is False, key
assert 'TMPDIR' not in report['environment']
assert report['original_packages'] == [f'{name}=={version}' for name, version in EXPECTED.items()]
assert report['actual_before'] == before and report['actual_after'] == after
assert document('before-packages.stdout') == before
assert document('after-packages.stdout') == after
assert {key: value for key, value in before.items() if key != 'distributions'} == {
    key: value for key, value in after.items() if key != 'distributions'}
assert before['distributions'] == [row for row in after['distributions'] if row['name'] == 'pip']
assert before['distributions'][0]['version'] == '25.1.1'
assert files['required-import.stdout'][1] == b'4.26.0\nDraft202012Validator\n'
assert files['required-import.stderr'][1] == b''

dependency_line = b'python -m pip install setuptools==78.1.1 wheel==0.46.3 z3-solver==4.15.4.0 jsonschema==4.26.0'
workflow = (ROOT/'f26-original-five-prepare-v1/reference-hia-core.yml').read_bytes()
assert pin(workflow)['git_blob'] == 'd8c89453f4f81244c5442abefa0b51c0145e7cd8'
assert dependency_line in workflow
assert report['original_dependency_line'].encode() in workflow.splitlines()
assert report['original_dependency_line'].strip() == '- run: '+dependency_line.decode()

calls = report['calls']
assert [c['name'] for c in calls] == ['before-packages', 'wheelhouse', 'pip-install', 'after-packages', 'required-import']
for call in calls:
    assert call['returncode'] == 0
    assert isinstance(call['elapsed_ns'], int) and 0 < call['elapsed_ns'] < call['timeout_seconds']*10**9
    for stream in ('stdout', 'stderr'):
        assert pin(files[call['name']+'.'+stream][1]) == call[stream]

normal = lambda name: name.lower().replace('_', '-')
installed = {normal(row['name']): row['version'] for row in after['distributions']}
pip_rows = {normal(row['metadata']['name']): row for row in pip['install']}
assert len(pip_rows) == len(pip['install']) == 9
assert set(installed) == set(pip_rows) | {'pip'}
assert all(installed[name] == row['metadata']['version'] for name, row in pip_rows.items())
assert {row['name']: row['version'] for row in wheelhouse['wheels']} == EXPECTED
wheel_bindings = []
for row in wheelhouse['wheels']:
    name, version = row['name'], row['version']
    metadata_raw = files[name+'.pypi.json'][1]
    metadata = json.loads(metadata_raw)
    assert {k: pin(metadata_raw)[k] for k in ('bytes', 'sha256')} == row['metadata']
    assert normal(metadata['info']['name']) == name and metadata['info']['version'] == version
    official = [r for r in metadata['urls'] if r['filename'] == row['filename']]
    assert len(official) == 1
    official = official[0]
    assert official['packagetype'] == 'bdist_wheel'
    address = urlsplit(official['url'])
    assert address.scheme == 'https' and address.hostname == 'files.pythonhosted.org'
    assert address.username is None and address.password is None
    assert official['url'] == row['download_url']
    assert row['metadata_url'] == f'https://pypi.org/pypi/{name}/{version}/json'
    identity = {'bytes': official['size'], 'sha256': official['digests']['sha256']}
    assert identity == row['actual'] == {'bytes': row['expected_bytes'], 'sha256': row['expected_sha256']}
    assert row['whole_official_sha256_verified'] is True
    assert 0 <= row['seed_bytes'] <= identity['bytes']
    assert row['seed_bytes'] == row['copied_seed']['bytes']
    pip_row = pip_rows[name]
    assert pip_row['metadata']['version'] == installed[name] == version
    assert pip_row['download_info']['archive_info']['hashes']['sha256'] == identity['sha256']
    address = urlsplit(pip_row['download_info']['url'])
    assert address.scheme == 'file' and unquote(address.path) == row['path']
    assert row['path'].endswith('/wheelhouse/'+row['filename'])
    if 'download' in row:
        call = row['download']
        assert call['returncode'] == 0
        assert '--continue-at' in call['argv']
        for stream in ('stdout', 'stderr'):
            actual = pin(files[name+'.curl.'+stream][1])
            assert {k: actual[k] for k in ('bytes', 'sha256')} == call[stream]
        code, url, count, elapsed = files[name+'.curl.stdout'][1].decode().strip().split()
        assert code in ('200', '206') and url == row['download_url']
        assert int(count) + row['seed_bytes'] == identity['bytes']
    else:
        assert row['copied_seed'] == identity
    wheel_bindings.append({'name': name, 'version': version, 'filename': row['filename'],
                           'official': identity, 'metadata': pin(metadata_raw),
                           'seed_bytes': row['seed_bytes'], 'actual_pip_archive': pip_row['download_info']})

assert wheelhouse['native_product_execution'] is False
assert wheelhouse['old_partial_files_modified'] is False
assert wheelhouse['original_fixed_versions_changed'] is False
assert wheelhouse['qualification_budget_changed'] is False
assert len(files) == 25
output = {'schema': 'hepta.f26-host-dependency-complete-data-readback.v1',
          'passed': True, 'elapsed_ns': time.monotonic_ns()-started,
          'files': [{'name': name, 'original_path': row['path'], 'version': row['version'], **pin(raw)}
                    for name, (row, raw) in sorted(files.items())],
          'carrier_inputs': observations, 'original_workflow': pin(workflow),
          'source_before_and_after': report['source_before'],
          'old_failure_unchanged': report['old_failure_before'], 'wheels': wheel_bindings,
          'before_packages': before, 'after_packages': after,
          'actual_setup_elapsed_ns': report['elapsed_ns'],
          'scope': {'data_only': True, 'native_commands_executed': False,
                    'whole_wheels_rehashed_by_remote_recorded_helper': True,
                    'whole_wheel_bytes_independently_transport_read_here': False,
                    'original_test_failure_preserved': True, 'original_five_v2_result': 'NOT_EVALUATED'}}
(HERE/'independent-readback.json').write_text(json.dumps(output, sort_keys=True, indent=2)+'\n')
print(json.dumps({'passed': True, 'files': len(files), 'wheel_records': len(wheel_bindings),
                  'elapsed_ns': output['elapsed_ns'], 'output': str(HERE/'independent-readback.json')}, sort_keys=True))
