"""Verify complete carriers, every packet member, and every original ZIP byte/member."""
from pathlib import Path
import argparse
import base64
import hashlib
import io
import json
import tarfile
import time
import zipfile
import zlib
import zstandard


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


parser = argparse.ArgumentParser()
parser.add_argument('--index', type=Path, required=True)
parser.add_argument('--carriers', type=Path, required=True)
parser.add_argument('--report', type=Path, required=True)
args = parser.parse_args()
start = time.monotonic_ns()
index = json.loads(args.index.read_bytes())
chunks = []
position = 0
for i, row in enumerate(index['parts']):
    b = (args.carriers / Path(row['path']).name).read_bytes()
    assert pin(b) == row['carrier']
    value = json.loads(b)
    assert value['ordinal'] == row['ordinal'] == i and value['offset'] == row['offset'] == position
    raw = base64.b64decode(value['base64'], validate=True)
    assert pin(raw) == row['raw'] == {k: value[k] for k in ('bytes', 'sha256', 'git_blob')}
    assert len(raw) <= 512 << 10
    chunks.append(raw)
    position += len(raw)
packet = b''.join(chunks)
assert pin(packet) == index['packet']
expected = {r['path']: r for r in index['packet_members']}
assert len(expected) == index['packet_member_count']
retained = {}
seen = set()
with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(packet)) as stream:
    with tarfile.open(fileobj=stream, mode='r|') as archive:
        for member in archive:
            assert member.isfile() and member.name not in seen and member.name in expected
            seen.add(member.name)
            raw = archive.extractfile(member).read()
            assert pin(raw) == {k: expected[member.name][k] for k in ('bytes', 'sha256', 'git_blob')}
            if member.name in ('original.zip', 'all-raw-members.json', 'semantic-readback.json', 'reference/source-after.json'):
                retained[member.name] = raw
    while stream.read(1048576):
        pass
assert seen == set(expected)
assert pin(retained['original.zip']) == index['original_zip']
original_rows = json.loads(retained['all-raw-members.json'])
original_by_path = {r['path']: r for r in original_rows}
assert len(original_rows) == len(original_by_path) == index['original_members'] == 164
raw_bytes = 0
with zipfile.ZipFile(io.BytesIO(retained['original.zip'])) as archive:
    members = archive.infolist()
    assert {r.filename for r in members} == set(original_by_path) and len(members) == len(original_rows)
    for info in members:
        expected_row = original_by_path[info.filename]
        digest = hashlib.sha256()
        gh = hashlib.sha1(b'blob ' + str(info.file_size).encode() + b'\0')
        count = crc = 0
        with archive.open(info) as f:
            while True:
                b = f.read(1048576)
                if not b:
                    break
                count += len(b)
                digest.update(b)
                gh.update(b)
                crc = zlib.crc32(b, crc)
        assert {'bytes': count, 'sha256': digest.hexdigest(), 'git_blob': gh.hexdigest()} == {
            k: expected_row[k] for k in ('bytes', 'sha256', 'git_blob')}
        assert count == info.file_size and crc == info.CRC
        assert '%08x' % crc == expected_row['original_zip_crc32']
        raw_bytes += count
assert raw_bytes == index['original_raw_bytes'] == 518933971
semantic = json.loads(retained['semantic-readback.json'])
assert pin(retained['reference/source-after.json']) == {
    k: semantic['frozen_source_inventory'][k] for k in ('bytes', 'sha256', 'git_blob')}
report = {'schema': 'hepta.f26.source49.custody-complete-byte-readback.v1',
          'passed': True, 'carrier_count': len(index['parts']), 'packet': index['packet'],
          'packet_members': len(seen), 'original_zip': index['original_zip'],
          'all_original_members': len(original_rows), 'all_original_raw_bytes': raw_bytes,
          'all_original_raw_crc_sha_git_verified': True,
          'semantic_report_exact_bytes_preserved': pin(retained['semantic-readback.json']),
          'original_gate_remains_failed': True, 'archive_members_executed': False,
          'elapsed_ns': time.monotonic_ns() - start}
out = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
with args.report.open('xb') as f:
    f.write(out)
print(json.dumps({'passed': True, 'report': pin(out), 'elapsed_ns': report['elapsed_ns']}))
