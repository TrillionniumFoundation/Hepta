"""Independently inspect the complete original Source33 artifact; data only."""
from pathlib import Path
import hashlib
import json
import re
import zipfile

BASE = Path(__file__).resolve().parent
source = BASE.parent / 'f23-source33-original-v1/official.zip'
raw = source.read_bytes()
assert len(raw) == 2944013
assert hashlib.sha256(raw).hexdigest() == '09c25e8f8ec41af5e64ba905d8f37c084dccd8a953ccc41ff3f1864957b9cd2c'
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

members = []
values = {}
with zipfile.ZipFile(source) as archive:
    assert len(archive.infolist()) == 14
    for info in archive.infolist():
        assert not info.is_dir() and info.filename not in values
        data = archive.read(info)
        values[info.filename] = data
        members.append({'path': info.filename, 'crc32': info.CRC, **pin(data)})
assert sum(row['bytes'] for row in members) == 13348246
assert values['physical-before.json'] == values['physical-after.json']
assert values['reviewed-before.json'] == values['reviewed-after.json']
report = json.loads(values['report.json'])
assert report['status'] == 'HOLD'
assert report['complete_source_count'] == 8599 and report['complete_source_bytes'] == 563683947
assert not report['reviewed_reference_controls_passed'] and report['current_proof_controls_passed']
assert not report['current_product_execution_qualified'] and not report['whole_native_stack_qualified']
stderr = values['original-reference.stderr'].decode()
assert 'Ran 977 tests in 2632.695s' in stderr and 'FAILED (errors=1)' in stderr
assert len(re.findall(r'^ERROR: ', stderr, flags=re.M)) == 1
assert "builder='tools/build_hia_slot_operations.py', input='tests/test_hia_slot_vm_oracle_independence.py'" in stderr
assert "FileNotFoundError: [Errno 2] No such file or directory:" in stderr
proof_stderr = values['physical-current-proof.stderr'].decode()
assert 'Ran 24 tests in 37.095s' in proof_stderr and proof_stderr.rstrip().endswith('OK')
original = json.loads(values['original-reference.command.json'])
assert original['returncode'] == 1 and not original['timed_out']
assert original['owned_child_reaped'] and original['owned_group_absent']
proof = json.loads(values['physical-current-proof.command.json'])
assert proof['returncode'] == 0 and not proof['timed_out'] and proof['passed']
result = {'schema': 'hepta.source33.root-independent-original-read.v1',
          'artifact_id': 15825434602, 'archive': pin(raw),
          'all_14_original_members_crc_sha_checked': True, 'members': members,
          'physical_before_after_byte_identical': True, 'reviewed_before_after_byte_identical': True,
          'complete_source_count': 8599, 'complete_source_bytes': 563683947,
          'original_reference': {'tests': 977, 'errors': 1, 'suite_seconds': 2632.695,
                                 'outer_seconds': original['elapsed_seconds'], 'timed_out': False,
                                 'returncode': 1, 'child_reaped': True, 'group_absent': True},
          'independent_current_proof': {'tests': 24, 'suite_seconds': 37.095, 'returncode': 0},
          'missing_declared_input': 'tests/test_hia_slot_vm_oracle_independence.py',
          'original_status': 'HOLD', 'native_executed': False, 'full_original_gate_rerun': False}
(BASE / 'root-source33-original-review.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps({key: value for key, value in result.items() if key != 'members'}, sort_keys=True))
