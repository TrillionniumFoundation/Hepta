"""Reconstruct the original ZIP from complete version-bound returned tool records."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import time
import zipfile

ROOT = Path(__file__).resolve().parent
CHUNKS = Path('/tmp/hia-f26-authoring-readback-a0c846c577cc-v1')
OUTPUT = Path('/tmp/hia-f26-authoring-complete-a0c846c577cc-v1')
SIZE = 8605554
SHA = '4412a2f2919360e69c457f808451d141ee6abf1647c0f797c42decf10bfd30bd'
VERSION = '66306:54828206:8605554:1796391173200919500:1796391173200919500'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


started = time.monotonic_ns()
parts = []
responses = []
for offset in range(0, SIZE, 65536):
    response_raw = (CHUNKS / (str(offset) + '.json')).read_bytes()
    response = json.loads(response_raw)
    assert not response.get('isError') and len(response['content']) == 1
    item = response['content'][0]
    assert item['type'] == 'text'
    value = json.loads(item['text'])
    raw = base64.b64decode(value['data_base64'], validate=True)
    assert value['version'] == VERSION and value['size'] == SIZE and value['offset'] == offset
    assert len(raw) == min(65536, SIZE - offset) and value['next_offset'] == offset + len(raw)
    assert value['eof'] == (offset + len(raw) == SIZE)
    assert hashlib.sha256(raw).hexdigest() == value['chunk_sha256']
    encoded = value['data_base64'].encode('ascii')
    assert response_raw.count(encoded) == 1
    prefix, suffix = response_raw.split(encoded)
    assert prefix + base64.b64encode(raw) + suffix == response_raw
    responses.append({'offset': offset, 'length': len(raw), 'raw_response': pin(response_raw),
                      'prefix_base64': base64.b64encode(prefix).decode(),
                      'suffix_base64': base64.b64encode(suffix).decode(), 'chunk': pin(raw)})
    parts.append(raw)
archive_raw = b''.join(parts)
assert len(archive_raw) == SIZE and hashlib.sha256(archive_raw).hexdigest() == SHA
assert pin(archive_raw)['git_blob'] == '41d893123f9fd6d2f65b5aefc10af854c000e223'
OUTPUT.mkdir()
archive_path = OUTPUT / 'complete-evidence.zip'
archive_path.write_bytes(archive_raw)
files = OUTPUT / 'files'
files.mkdir()
members = []
with zipfile.ZipFile(archive_path) as archive:
    assert len(archive.namelist()) == len(set(archive.namelist())) == 266
    index_raw = archive.read('evidence-index.json')
    assert index_raw == (ROOT / 'evidence-index.json').read_bytes()
    index = json.loads(index_raw)
    expected = {row['path']: row for row in index['files']}
    assert len(expected) == len(index['files']) == 265
    assert set(archive.namelist()) == set(expected) | {'evidence-index.json'}
    for info in archive.infolist():
        name = info.filename
        safe = PurePosixPath(name)
        assert name == str(safe) and not safe.is_absolute() and '..' not in safe.parts and not info.is_dir()
        original_mode = info.external_attr >> 16
        assert stat.S_ISREG(original_mode)
        raw = archive.read(info)
        record = {'path': name, 'mode': stat.S_IMODE(original_mode), 'crc32': info.CRC, **pin(raw)}
        if name != 'evidence-index.json':
            assert all(record[k] == expected[name][k] for k in ('mode', 'bytes', 'sha256', 'git_blob')), name
        target = files / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
        members.append(record)
assert sum(row['bytes'] for row in members) == 53367890
packet_dir = ROOT / 'complete-artifact'
packet_dir.mkdir()
(packet_dir / 'files').symlink_to(files, target_is_directory=True)
(packet_dir / 'complete-evidence.zip').symlink_to(archive_path)
(packet_dir / 'version-bound-read-responses.json').write_bytes(json_bytes({
    'schema': 'hepta.f26-complete-binary-read-custody.v1', 'version': VERSION, 'zip': pin(archive_raw),
    'reconstruction': 'prefix + base64(ZIP[offset:offset+length]) + suffix reconstructs each complete original returned tool result byte for byte; whole raw_response Git and SHA are mandatory.',
    'responses': responses}))
report = {'schema': 'hepta.f26-complete-artifact-transport-review.v1', 'status': 'PASS_DATA_READBACK_SCOPE',
          'zip_path': str(archive_path), 'files_path': str(files), 'zip': pin(archive_raw),
          'version': VERSION, 'complete_binary_reads': len(responses), 'members': len(members),
          'decoded_bytes': sum(row['bytes'] for row in members), 'all_members': members,
          'all_indexed_full_bytes_crc_sha_git_checked': True, 'all_modes_match_original_index': True,
          'all_raw_tool_responses_reconstructed_and_full_hash_checked': True,
          'elapsed_ns': time.monotonic_ns() - started, 'native_artifact_executed': False,
          'qualification_scope': 'Complete transport and data custody only; original source authoring, full cold and installed gates remain distinct.'}
(packet_dir / 'transport-review.json').write_bytes(json_bytes(report))
print(json.dumps({k: report[k] for k in ('status', 'zip_path', 'files_path', 'zip', 'members', 'decoded_bytes', 'complete_binary_reads', 'elapsed_ns')}, sort_keys=True))
