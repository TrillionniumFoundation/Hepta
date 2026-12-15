from pathlib import Path, PurePosixPath
import gzip
import hashlib
import io
import json
import tarfile
import time
import zipfile

ROOT = Path(__file__).resolve().parent
def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
started = time.monotonic()
raw = (ROOT / 'original.zip').read_bytes()
assert pin(raw)['sha256'] == '1e40282fc9e5524026f50db7c93f318fe410abb373f23a39731fa251b46f0967'
assert len(raw) == 1441682
with zipfile.ZipFile(io.BytesIO(raw)) as outer:
    assert outer.namelist() == ['hia-direct-aarch64-native.tar.gz']
    inner = outer.read(outer.namelist()[0])
tar_bytes = gzip.decompress(inner)
assert len(tar_bytes) < 128 * 1024**2
rows = []
report_raw = None
with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode='r:') as archive:
    members = archive.getmembers()
    assert len({row.name for row in members}) == len(members)
    for row in members:
        path = PurePosixPath(row.name)
        assert not path.is_absolute() and '..' not in path.parts
        assert path.parts[0] == 'hia-direct-aarch64-native'
        assert row.isdir() or row.isfile()
        entry = {'path': row.name, 'mode': row.mode, 'uid': row.uid, 'gid': row.gid,
                 'type': 'directory' if row.isdir() else 'file', 'mtime': row.mtime,
                 'pax_headers': row.pax_headers}
        if row.isfile():
            data = archive.extractfile(row).read()
            assert len(data) == row.size
            entry.update(pin(data))
            if row.name == 'hia-direct-aarch64-native/REPORT.json':
                report_raw = data
        rows.append(entry)
assert report_raw is not None
report = json.loads(report_raw)
assert report['passed'] is True and report['status'] == 'finite-native-aarch64-pass'
assert report['scenario_denominator'] == 34 and report['native_linux_execution'] is True
(ROOT / 'ORIGINAL_REPORT.json').write_bytes(report_raw)
manifest = {'archive': pin(raw), 'original_gzip': pin(inner), 'decompressed_tar': pin(tar_bytes), 'members': rows}
(ROOT / 'NESTED_MEMBERS.json').write_bytes(wire(manifest))
result = {'schema': 'hepta.audit.aarch64-original-success-readback.v1', 'status': 'PASS',
          'run': 49476282240, 'job': 152308543963, 'artifact': 16851878836,
          'source': '57f637c243b66b8e6a1b647a4bfb79cc6124adcc',
          'runner': 'a6efdd9f806ac6554c4eff0da66940eb73a1b26b',
          'archive': pin(raw), 'original_gzip': pin(inner),
          'tar_entries': len(rows), 'tar_files': sum(row['type'] == 'file' for row in rows),
          'expanded_file_bytes': sum(row.get('bytes', 0) for row in rows),
          'member_manifest': pin(wire(manifest)), 'original_report': pin(report_raw),
          'all_zip_crc_and_gzip_crc_and_tar_members_read': True,
          'all_file_sha256_and_git_blob_computed': True,
          'original_scenario_denominator': 34, 'original_native_linux_execution': True,
          'original_report_status': report['status'], 'original_report_passed': report['passed'],
          'raw_report_preserved_without_numeric_conversion': True,
          'data_only': True, 'native_execution_replayed': False, 'source_changed': False,
          'whole_product_qualified': False, 'wall_seconds': time.monotonic() - started}
(ROOT / 'READBACK.json').write_bytes(wire(result))
print(json.dumps(result, sort_keys=True))
print('REPORT_KEYS', sorted(report))
for key in ('environment', 'scenarios', 'cases', 'commands', 'checks', 'claims', 'scope'):
    value = report.get(key)
    if value is not None:
        print(key, type(value).__name__, len(value) if hasattr(value, '__len__') else None)
        if isinstance(value, dict):
            print(json.dumps(value, sort_keys=True)[:3500])
        elif isinstance(value, list):
            print(json.dumps(value[:1], sort_keys=True)[:3500])
