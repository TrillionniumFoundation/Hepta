"""Read the complete original Source33 artifact as data; execute no members."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import zipfile

BASE = Path(__file__).resolve().parent
ZIP_BYTES = 2944013
ZIP_SHA = '09c25e8f8ec41af5e64ba905d8f37c084dccd8a953ccc41ff3f1864957b9cd2c'
HEAD = '9bc700ad066756e89f02071f6796804fd7fb21d9'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

raw = (BASE / 'official.zip').read_bytes()
assert len(raw) == ZIP_BYTES and hashlib.sha256(raw).hexdigest() == ZIP_SHA
members = {}
rows = []
with zipfile.ZipFile(BASE / 'official.zip') as archive:
    names = archive.namelist()
    assert len(names) == 14 and len(names) == len(set(names))
    for info in archive.infolist():
        name = PurePosixPath(info.filename)
        assert not name.is_absolute() and '..' not in name.parts and not info.is_dir()
        data = archive.read(info)  # Decompress and check each entire member's CRC.
        assert len(data) == info.file_size
        members[info.filename] = data
        rows.append({'path': info.filename, 'crc32': info.CRC, **pin(data)})
assert sum(row['bytes'] for row in rows) == 13348246
assert members['physical-before.json'] == members['physical-after.json']
assert members['reviewed-before.json'] == members['reviewed-after.json']
physical = json.loads(members['physical-before.json'])
reviewed = json.loads(members['reviewed-before.json'])
frozen = {row['path']: row for row in json.loads(
    (BASE.parent / 'f23-root/source-after.json').read_bytes())}
assert set(physical) == set(reviewed) == set(frozen) and len(frozen) == 8599
for name, row in physical.items():
    assert all(row[key] == frozen[name][key]
               for key in ('bytes', 'sha256', 'git_blob', 'mode'))
report = json.loads(members['report.json'])
assert report['physical_git']['head'] == HEAD
assert report['physical_git']['tree'] == '3bec677c931562458f2351f4bb98c9ef02bd0c32'
changed = sorted(name for name in physical if any(
    physical[name][key] != reviewed[name][key] for key in ('bytes', 'sha256', 'mode')))
assert changed == sorted(report['projected_paths'])
summaries = []
for prefix, count, passed in [('original-reference', 977, False),
                              ('physical-current-proof', 24, True)]:
    command = json.loads(members[prefix+'.command.json'])
    suite = json.loads(members[prefix+'.suite.json'])
    observations = suite['observations']
    actual = [item for row in observations for item in row['actual_test_ids']]
    planned = [item for row in observations for item in row['planned_test_ids']]
    assert sorted(actual) == sorted(planned) and len(actual) == count
    assert sum(row['tests_run'] for row in observations) == count
    assert suite['passed'] is passed and command['passed'] is passed
    assert not command['timed_out'] and command['owned_child_reaped'] and command['owned_group_absent']
    for stream in ('stdout', 'stderr'):
        raw_stream = members[prefix+'.'+stream]
        assert {key: pin(raw_stream)[key] for key in ('bytes','sha256')} == command[stream]
    summaries.append({'label': prefix, 'actual_methods': count,
        'planned_and_actual_ids_equal': True, 'passed': passed,
        'elapsed_seconds': command['elapsed_seconds'], 'returncode': command['returncode'],
        'errors': sum(row['errors'] for row in observations),
        'failures': sum(row['failures'] for row in observations),
        'skipped': sum(row['skipped'] for row in observations),
        'owned_child_reaped': True, 'owned_group_absent': True, 'timed_out': False})
stderr = members['original-reference.stderr'].decode()
assert "builder='tools/build_hia_slot_operations.py'" in stderr
assert "input='tests/test_hia_slot_vm_oracle_independence.py'" in stderr
assert 'FileNotFoundError' in stderr and 'line 161' in stderr
result = {'schema':'hia.f23.source33-original-complete-read.v1',
          'head':HEAD, 'run_id':47297357576, 'job_id':144920088844, 'step':33,
          'artifact_id':15825434602, 'archive':pin(raw), 'members':rows,
          'physical_source_count':len(physical), 'physical_source_bytes':sum(x['bytes'] for x in physical.values()),
          'physical_frozen_files_all_match':True, 'physical_before_after_exact':True,
          'reviewed_before_after_exact':True, 'reviewed_changed_paths':changed,
          'scope_budget_seconds':report['scope_budget_seconds'],
          'status':report['status'], 'elapsed_seconds':report['elapsed_seconds'],
          'commands':summaries,
          'failure':{'test':'tests.test_hia_selfhost_contract.SelfhostContractTests.test_matching_cold_builder_inputs_are_in_actual_source_identity',
                     'source_line':161, 'builder':'tools/build_hia_slot_operations.py',
                     'missing_input':'tests/test_hia_slot_vm_oracle_independence.py',
                     'exception':'FileNotFoundError'},
          'executed_artifact_members':False, 'original_failure_reclassified':False,
          'whole_original_ci_qualified':False, 'whole_native_stack_qualified':False}
(BASE/'readback.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({key:result[key] for key in ('artifact_id','physical_source_count','physical_source_bytes','commands','status')},sort_keys=True))
