"""Copy and verify this completed author's original evidence; execute no artifact."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import stat
import time
import zipfile

ROOT = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-static-core-policy-a0c846c577cc-v1')
EVIDENCE = ROOT / 'source-authoring-v1/evidence'
INDEX_SHA = 'a41f8f1ebe6f9f74e4ac5eb78cac528fc18cdabc1dc4e6a69c6157203794b398'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not path.is_symlink(), str(path)
    raw = path.read_bytes()
    after = path.lstat()
    assert tuple(getattr(before, k) for k in FIELDS) == tuple(getattr(after, k) for k in FIELDS), str(path)
    assert len(raw) == before.st_size
    return raw, before


started = time.monotonic_ns()
index_raw, _ = read(EVIDENCE / 'evidence-index.json')
assert hashlib.sha256(index_raw).hexdigest() == INDEX_SHA
index = json.loads(index_raw)
expected = {}
for row in index['files']:
    name = row['path']
    safe = PurePosixPath(name)
    assert str(safe) == name and not safe.is_absolute() and '..' not in safe.parts
    assert name not in expected and name != 'evidence-index.json'
    expected[name] = row
names = []
for path in EVIDENCE.rglob('*'):
    info = path.lstat()
    assert not path.is_symlink()
    if stat.S_ISREG(info.st_mode):
        names.append(path.relative_to(EVIDENCE).as_posix())
    else:
        assert stat.S_ISDIR(info.st_mode)
names.sort()
assert set(names) == set(expected) | {'evidence-index.json'}
output = ROOT / 'source-authoring-v1/complete-evidence.zip'
with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9, allowZip64=True) as archive:
    for name in names:
        raw, info = read(EVIDENCE / name)
        if name == 'evidence-index.json':
            assert raw == index_raw
        else:
            assert pin(raw) == {k: expected[name][k] for k in ('bytes', 'sha256', 'git_blob')}, name
        entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        entry.compress_type = zipfile.ZIP_DEFLATED
        entry.external_attr = (stat.S_IFREG | stat.S_IMODE(info.st_mode)) << 16
        archive.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
with zipfile.ZipFile(output) as archive:
    assert archive.testzip() is None and archive.namelist() == names
    for name in names:
        raw = archive.read(name)
        if name == 'evidence-index.json':
            assert raw == index_raw
        else:
            assert pin(raw) == {k: expected[name][k] for k in ('bytes', 'sha256', 'git_blob')}, name
raw, _ = read(output)
report = {'schema': 'hepta.f26-authoring-complete-data-custody-zip.v1',
          'path': str(output), **pin(raw), 'members': len(names),
          'decoded_bytes': sum(row['bytes'] for row in expected.values()) + len(index_raw),
          'evidence_index': pin(index_raw), 'all_input_full_bytes_verified': True,
          'all_members_crc_and_sha_and_git_checked': True,
          'elapsed_ns': time.monotonic_ns() - started, 'native_execution': False}
with (ROOT / 'source-authoring-v1/zip-custody.json').open('x') as stream:
    stream.write(json.dumps(report, indent=2, sort_keys=True) + chr(10))
print(json.dumps(report, sort_keys=True), flush=True)
