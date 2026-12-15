"""Independent data-only read of the original 47/10 native comparison evidence."""
from pathlib import Path, PurePosixPath
from hashlib import sha1, sha256
import gzip
import json
import zipfile

ROOT = Path('/workspace/scratch/38b49c2e4241')
CASE = ROOT / 'native-1913-38b4/archive-lz-pair-originals-49588145136-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


raw = (CASE / 'original.zip').read_bytes()
assert pin(raw) == {'bytes': 3810289,
    'sha256': '583c61d7c0ff2fe93a41612f3d13b8f100f5e4ae03b933755b9b954ee3c373b4',
    'git_blob': '178effdb317868735a96c016659a8a40ce3abd41'}
with zipfile.ZipFile(CASE / 'original.zip') as archive:
    names = archive.namelist()
    assert len(names) == len(set(names)) == 189
    assert all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts for n in names)
    members = {n: archive.read(n) for n in names}
assert sum(map(len, members.values())) == 4283492
events = [json.loads(x) for x in members['originals/CAPTURES.jsonl'].splitlines()]
custody = json.loads(members['originals/CUSTODY.json'])
assert pin(members['originals/CAPTURES.jsonl']) == custody['manifest']
assert len(events) == custody['events'] == 356
objects = {}
for name, packed in members.items():
    if name.startswith('originals/objects/'):
        value = gzip.decompress(packed)
        identity = pin(value)
        assert name == 'originals/objects/' + identity['git_blob'] + '.gz'
        objects[identity['git_blob']] = value
assert len(objects) == custody['unique_objects'] == 173
assert sum(map(len, objects.values())) == custody['raw_unique_bytes'] == 27033914
for event in events:
    assert pin(members['originals/objects/' + event['object']]) == event['compressed']
    assert pin(objects[event['raw']['git_blob']]) == event['raw']


def value(record):
    result = objects[record['git_blob']]
    assert pin(result) == record
    return result


component = json.loads(members['originals/COMPONENT-RESULT.json'])
assert component['passed'] is True and component['whole_cold_qualified'] is False
assert len(component['native_compiler_calls']) == 47 and len(component['native_controls']) == 10
pairs, refusals = [], 0
for pair in component['pairs']:
    old, new = pair['lanes']['old'], pair['lanes']['new']
    for lane in (old, new):
        a, d = lane['archive'], lane['driver']
        assert a['returncode'] == d['returncode'] == 0
        assert len(value(a['stdout'])) == 128 and len(value(d['stdout'])) == 64
        assert value(a['stderr']) == value(d['stderr']) == b''
        if 'changed_journal_refusal' in lane:
            assert pair['name'] == 'boundaries'
            changed = lane['changed_journal_refusal']
            assert changed['returncode'] == 74
            assert value(changed['stdout']) == value(changed['stderr']) == value(changed['archive']) == b''
            refusals += 1
    for field in ('archive', 'stdout'):
        assert value(old['archive'][field]) == value(new['archive'][field])
    assert value(old['driver']['stdout']) == value(new['driver']['stdout'])
    assert value(old['physical_journal']) == value(new['physical_journal'])
    assert value(old['logical_journal']) == value(new['logical_journal']) == value(pair['expected_logical_journal'])
    assert old['archive']['members'] == new['archive']['members']
    for record in old['archive']['members'].values():
        value(record)
    pairs.append({'name': pair['name'], 'nodes': pair['nodes'],
        'archive_old_ns': old['archive']['elapsed_ns'], 'archive_new_ns': new['archive']['elapsed_ns'],
        'driver_old_ns': old['driver']['elapsed_ns'], 'driver_new_ns': new['driver']['elapsed_ns'],
        'full_journals_archives_receipts_members_equal': True})
assert refusals == 2
source_maps = {}
for role in ('before.SOURCE.json.gz', 'after.SOURCE.json.gz'):
    found = [event for event in events if event['role'].endswith('/' + role)]
    assert len(found) == 1
    source_maps[role] = gzip.decompress(value(found[0]['raw']))
assert source_maps['before.SOURCE.json.gz'] == source_maps['after.SOURCE.json.gz']
result = {'schema': 'hepta.audit.root-lz-original-readback.v1',
    'scope': 'Original complete ZIP, gzip objects, captures, journals, archives, member values, receipts and source maps',
    'run_id': 49588145136, 'job_id': 152697704814, 'archive': pin(raw),
    'zip_members': 189, 'expanded_zip_bytes': 4283492, 'gzip_objects': 173,
    'raw_object_bytes': 27033914, 'capture_events': 356,
    'source_map': pin(source_maps['before.SOURCE.json.gz']), 'source_maps_equal': True,
    'component_result': pin(members['originals/COMPONENT-RESULT.json']),
    'native_compiler_calls_recorded': 47, 'native_controls_recorded': 10,
    'pairs': pairs, 'changed_journal_refusals': 2, 'original_native_result_passed': True,
    'new_product_execution': False, 'current_composition_qualified': False,
    'whole_cold_qualified': False, 'passed': True,
    'first_reader_attempt': 'KeyError: small-records has no changed-journal field; no report produced'}
data = (json.dumps(result, indent=2, sort_keys=True) + '\n').encode()
out = ROOT / 'discovery-history-v1/observations/LZ_ORIGINAL_READBACK.json'
with out.open('xb') as stream:
    stream.write(data)
assert out.read_bytes() == data
print(json.dumps({'path': str(out), **pin(data), 'passed': True}))
