"""Read existing fixed original artifact parts without executing any product."""
import concurrent.futures
import hashlib
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREFIX = 'docs/audit/evidence/native-da664-construct-export-actions-38b4/archive-parts/'
BASE = 'https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def fetch(commit, path):
    with urllib.request.urlopen(BASE + commit + '/' + path, timeout=60) as response:
        return response.read()

def main():
    commit = sys.argv[1]
    assert len(commit) == 40 and all(c in '0123456789abcdef' for c in commit)
    manifest_raw = fetch(commit, PREFIX + 'MANIFEST.json')
    assert manifest_raw == (ROOT / 'MANIFEST.json').read_bytes()
    manifest = json.loads(manifest_raw)
    def read(row):
        raw = fetch(commit, row['path'])
        assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}, row['path']
        return raw
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        parts = list(executor.map(read, manifest['parts']))
    offset = 0
    for row, raw in zip(manifest['parts'], parts, strict=True):
        assert row['offset'] == offset
        offset += len(raw)
    whole = b''.join(parts)
    assert pin(whole) == manifest['original_archive']
    original = ROOT.parent / 'original.zip'
    before = original.stat()
    assert original.read_bytes() == whole
    after = original.stat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    assert [getattr(before, k) for k in fields] == [getattr(after, k) for k in fields]
    record = manifest['original_member_manifest']
    member_raw = fetch(record['commit'], record['path'])
    assert len(member_raw) == record['bytes'] and pin(member_raw)['git_blob'] == record['git_blob']
    document = json.loads(member_raw)
    assert document['member_count'] == 2036 and document['expanded_bytes'] == 465199024
    members = document['members']
    expected = {row['path']: row for row in members}
    assert len(expected) == len(members) == 2036
    total = 0
    with zipfile.ZipFile(io.BytesIO(whole)) as archive:
        infos = archive.infolist()
        assert len(infos) == 2036 and len({i.filename for i in infos}) == 2036
        assert {i.filename for i in infos} == set(expected)
        for info in infos:
            raw = archive.read(info)
            row = expected[info.filename]
            assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}, info.filename
            assert info.CRC == row['crc32'] and info.file_size == row['bytes'], info.filename
            assert info.compress_size == row['compressed_bytes'], info.filename
            assert (info.external_attr >> 16) == row['archive_mode'], info.filename
            total += len(raw)
    assert total == record['uncompressed_bytes'] == 465199024
    result = {'schema': 'hia.complete-original-artifact-parts-readback.v1', 'passed': True,
              'public_commit': commit, 'parts': len(parts), 'archive': pin(whole),
              'members': len(expected), 'expanded_bytes': total,
              'all_part_git_sha256_bytes_equal': True, 'all_member_crc_git_sha256_bytes_equal': True,
              'complete_original_local_zip_equal': True, 'local_original_physical_identity_preserved': True,
              'native_executed': False, 'business_gate_repeated': False}
    raw = (json.dumps(result, indent=2, sort_keys=True) + '\n').encode()
    (ROOT / 'READBACK.json').write_bytes(raw)
    print(json.dumps({'result': result, 'result_pin': pin(raw)}, indent=2))

if __name__ == '__main__':
    main()
