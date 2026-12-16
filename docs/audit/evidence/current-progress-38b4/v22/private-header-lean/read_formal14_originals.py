"""Read complete original Lean observations without executing a proof or product."""
from pathlib import Path
import hashlib, json, sys, time, zipfile

root = Path(sys.argv[1])
config = json.loads((root / 'ROOT_INPUTS.json').read_bytes())
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
started = time.monotonic_ns()
archive_raw = (root / 'ORIGINAL.zip').read_bytes()
assert pin(archive_raw)['sha256'] == config['zip_sha256']
with zipfile.ZipFile(root / 'ORIGINAL.zip') as archive:
    infos = archive.infolist()
    assert len(infos) == len({r.filename for r in infos})
    content = {r.filename: archive.read(r.filename) for r in infos}
    manifest = [{'path': r.filename, 'mode': oct(r.external_attr >> 16), 'pin': pin(content[r.filename])} for r in infos]
prefix = '_temp/hia-private-header-proof/'
def raw(name): return content[prefix + name]
def doc(name): return json.loads(raw(name))
result = doc('RESULT.json')
assert result['status'] == config['expected_status']
assert result['new_theorems'] == config['theorems'] and result['theorem_count'] == len(config['theorems'])
before, after = doc('SOURCE_BEFORE.json'), doc('SOURCE_AFTER.json')
checker_before, checker_after = doc('CHECKER_BEFORE.json'), doc('CHECKER_AFTER.json')
assert before == after and len(before) == 7
assert checker_before == checker_after and len(checker_before) == 809
assert result['source_head'] == config['source_commit']
assert result['source_unchanged'] and result['checker_unchanged'] and not result['source_postflight_errors']
for row in config['inputs']:
    assert before[row['path']]['git_blob'] == row['git_blob'] and before[row['path']]['bytes'] == row['size']
source_in_archive = []
for row in config['inputs']:
    key = 'Hepta/Hepta/source/' + row['path']
    if key in content:
        assert pin(content[key]) == {k: before[row['path']][k] for k in ('bytes', 'sha256', 'git_blob')}
        source_in_archive.append(row['path'])
assert len(source_in_archive) == 3
for module in ('HiaInitializationPrefix', 'HiaPrivateHeaderWord32'):
    assert raw('work/' + module + '.lean') == content['Hepta/Hepta/source/formal/' + module + '.lean']
installation = json.loads(content['_temp/hia-private-header-checker/installation.json'])
assert installation['archive_sha256'] == '6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe'
assert installation['lean_binary_sha256'] == result['checker_binary']['sha256'] == '92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023'
assert installation['installed_files'] == 809
calls = []
for call in result['calls']:
    module = call['module']
    owner_bytes, request_bytes = raw(module + '/OWNER.json'), raw(module + '/OWNER.json.request.json')
    owner, request = json.loads(owner_bytes), json.loads(request_bytes)
    assert all(call['owner'][key] == value for key, value in owner.items())
    assert call['owner']['receipt_sha256'] == pin(owner_bytes)['sha256']
    assert owner['request_sha256'] == pin(request_bytes)['sha256']
    assert request['implementation_sha256'] == owner['implementation_sha256'] == before['tools/hia_selfhost_process_owner.py']['sha256']
    assert request['qualification_seconds'] == owner['qualification_seconds'] == 180
    assert request['cleanup_seconds'] == owner['cleanup_seconds'] == 3
    assert request['deadline_ns'] - request['started_ns'] == 180000000000
    assert not owner['timed_out'] and owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
    assert not owner['cleanup']['errors'] and not owner['cleanup']['remaining_direct_children']
    assert request['command'] == [installation['executable'], '-o', request['cwd'] + '/' + module + '.olean', request['cwd'] + '/' + module + '.lean']
    for stream in ('stdout', 'stderr'):
        assert call[stream] == pin(raw(module + '/' + stream + '.txt'))
    calls.append({'module': module, 'returncode': owner['returncode'], 'timeout': owner['timed_out'],
                  'cleanup_ns': owner['cleanup']['elapsed_ns'], 'observed_echild': True,
                  'stdout': call['stdout'], 'stderr': call['stderr'], 'owner': pin(owner_bytes), 'request': pin(request_bytes)})
assert len(calls) == 2 and calls[0]['returncode'] == 0
if result['status'] == 'MODEL_THEOREMS_CHECKED':
    assert calls[1]['returncode'] == 0
    text = raw('HiaPrivateHeaderWord32/stdout.txt').decode()
    assert all('HiaPrivateHeaderWord32.' + name in text for name in result['new_theorems'])
    assert not any(name in text for name in ('sorryAx', 'Lean.ofReduceBool', 'Lean.trustCompiler'))
    assert len(raw('work/HiaPrivateHeaderWord32.olean')) > 0
else:
    assert result['status'] == 'FAIL' and calls[1]['returncode'] == 1
    assert config['expected_failure'] == 'unsolved goals'
    assert raw('HiaPrivateHeaderWord32/stdout.txt').decode().count('error: unsolved goals') == 2
report = {'schema': 'hepta.audit.root-private-word32-lean-originals.v2', 'actual_status': result['status'],
          'run': config['run'], 'job': config['job'], 'artifact': config['artifact'],
          'source_commit': config['source_commit'], 'archive': pin(archive_raw),
          'member_count': len(manifest), 'expanded_bytes': sum(r['pin']['bytes'] for r in manifest),
          'whole_archive_crc_and_bytes_read': True, 'source_record_count': len(before),
          'source_records_bound_to_actual_commit': True, 'source_full_files_in_archive': source_in_archive,
          'source_complete_before_after_records_equal': True, 'checker_file_records': len(checker_before),
          'checker_complete_before_after_records_equal': True, 'checker_binaries_in_this_archive': False,
          'calls': calls, 'actual_elapsed_ns': result['elapsed_ns'], 'claimed_new_theorem_count': result['theorem_count'],
          'all_configured_theorems_checked': result['status'] == 'MODEL_THEOREMS_CHECKED',
          'whole_compiler_or_cold_proved': False, 'executed_python_code_attested': False,
          'reader_project_imports': 0, 'reader_native_calls': 0, 'readback_elapsed_ns': time.monotonic_ns() - started}
(root / 'ROOT_READBACK.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
(root / 'MANIFEST.json').write_text(json.dumps({'archive': pin(archive_raw), 'members': manifest}, sort_keys=True, indent=2) + '\n')
print(json.dumps(report, sort_keys=True))
