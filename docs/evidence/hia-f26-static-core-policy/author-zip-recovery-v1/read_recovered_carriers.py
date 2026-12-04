"""Recover immutable F26 original evidence as data, preserving both read histories."""
from pathlib import Path, PurePosixPath
import base64
import hashlib
import json
import stat
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT/'recovered-original-v2'
SIZE = 8605554
SHA = '4412a2f2919360e69c457f808451d141ee6abf1647c0f797c42decf10bfd30bd'
VERSION = '66306:54828206:8605554:1796391173200919500:1796391173200919500'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

started = time.monotonic_ns()
manifest = json.loads((HERE/'complete-carriers.json').read_bytes())
assert manifest['complete'] is True and len(manifest['carriers']) == 17
parts, carriers, reads, error_responses = [], [], [], []
offset = 0
for number, entry in enumerate(manifest['carriers']):
    name = f'carrier-{number:03d}.json'
    raw = (HERE/name).read_bytes()
    assert pin(raw)['git_blob'] == entry['git_blob']
    capsule = json.loads(raw)
    assert capsule['number'] == number and capsule['native_execution'] is False
    assert capsule['read_only'] is True
    assert capsule['artifact']['size'] == SIZE and capsule['artifact']['sha256'] == SHA
    assert capsule['artifact']['version'] == VERSION
    assert entry['first_offset'] == offset
    for record in capsule['records']:
        request = record['request']
        assert request == {'host': 'rog', 'path': capsule['artifact']['path'],
                           'expected_version': VERSION, 'offset': offset, 'limit': 65536}
        for failed in record['responses'][:-1]:
            assert failed['isError'] is True
            error_responses.append({'offset': offset, 'response': failed})
        response = record['responses'][-1]
        assert not response.get('isError') and len(response['content']) == 1
        item = response['content'][0]
        assert item['type'] == 'text'
        value = json.loads(item['text'])
        chunk = base64.b64decode(value['data_base64'], validate=True)
        assert value['version'] == VERSION and value['size'] == SIZE and value['offset'] == offset
        assert len(chunk) == min(65536, SIZE-offset)
        assert value['next_offset'] == offset+len(chunk)
        assert value['eof'] == (offset+len(chunk) == SIZE)
        assert hashlib.sha256(chunk).hexdigest() == value['chunk_sha256']
        reads.append({'offset': offset, 'chunk': pin(chunk), 'response_text': pin(item['text'].encode())})
        parts.append(chunk)
        offset += len(chunk)
    assert offset == entry['next_offset']
    carriers.append({'name': name, **pin(raw)})
assert offset == SIZE and len(reads) == 132
archive_raw = b''.join(parts)
assert pin(archive_raw) == {'bytes': SIZE, 'sha256': SHA, 'git_blob': '41d893123f9fd6d2f65b5aefc10af854c000e223'}
OUT.mkdir()
archive_path = OUT/'complete-evidence.zip'
with archive_path.open('xb') as stream:
    stream.write(archive_raw)
members = []
with zipfile.ZipFile(archive_path) as archive:
    names = archive.namelist()
    assert len(names) == len(set(names)) == 266
    index_raw = archive.read('evidence-index.json')
    assert index_raw == (ROOT/'evidence-index.json').read_bytes()
    assert pin(index_raw)['git_blob'] == '323e5d2a783595f77157ac04654c6d6c4c0c7120'
    index = json.loads(index_raw)
    expected = {row['path']: row for row in index['files']}
    assert len(expected) == len(index['files']) == index['file_count'] == 265
    assert set(names) == set(expected)|{'evidence-index.json'}
    assert index['whole_cold_qualified'] is False and index['installed_package_qualified'] is False
    for info in archive.infolist():
        name = info.filename
        safe = PurePosixPath(name)
        assert name == str(safe) and not safe.is_absolute() and '..' not in safe.parts
        assert not info.is_dir() and stat.S_ISREG(info.external_attr >> 16)
        raw = archive.read(info)
        entry = {'path': name, 'mode': stat.S_IMODE(info.external_attr >> 16), 'crc32': info.CRC, **pin(raw)}
        if name != 'evidence-index.json':
            assert all(entry[k] == expected[name][k] for k in ('bytes', 'sha256', 'git_blob', 'mode')), name
        target = OUT/'files'/safe
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
        members.append(entry)
assert sum(row['bytes'] for row in members) == 53367890

original_capsule_raw = (ROOT/'complete-artifact/version-bound-read-responses.json').read_bytes()
assert pin(original_capsule_raw)['git_blob'] == 'a42424403041e4f7408657cbfba6433f618384ce'
original = json.loads(original_capsule_raw)
assert original['zip'] == pin(archive_raw) and original['version'] == VERSION
assert len(original['responses']) == 132
original_read_count = 0
for entry in original['responses']:
    chunk = archive_raw[entry['offset']:entry['offset']+entry['length']]
    assert pin(chunk) == entry['chunk']
    raw = (base64.b64decode(entry['prefix_base64'], validate=True)+base64.b64encode(chunk)
           +base64.b64decode(entry['suffix_base64'], validate=True))
    assert pin(raw) == entry['raw_response']
    response = json.loads(raw)
    assert not response.get('isError')
    value = json.loads(response['content'][0]['text'])
    assert base64.b64decode(value['data_base64'], validate=True) == chunk
    original_read_count += 1
report = {'schema': 'hepta.f26-original-author-evidence-full-recovery.v2',
          'passed': True, 'elapsed_ns': time.monotonic_ns()-started,
          'zip_path': str(archive_path), 'files_path': str(OUT/'files'),
          'zip': pin(archive_raw), 'version': VERSION, 'carriers': carriers,
          'recovery_reads': reads, 'recovery_transient_error_responses': error_responses,
          'original_read_capsule': pin(original_capsule_raw),
          'original_raw_responses_reconstructed_exactly': original_read_count,
          'members': members, 'member_count': len(members),
          'decoded_bytes': sum(row['bytes'] for row in members),
          'native_or_artifact_code_executed': False,
          'previous_original_whole_cold_or_installed_qualification_upgraded': False}
(OUT/'full-recovery-readback.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
print(json.dumps({k: report[k] for k in ('passed', 'elapsed_ns', 'zip_path', 'zip', 'member_count',
                                     'decoded_bytes', 'original_raw_responses_reconstructed_exactly')}, sort_keys=True))
