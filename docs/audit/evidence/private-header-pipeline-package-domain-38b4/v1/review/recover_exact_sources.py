"""Pure-data local recovery against the complete public candidate Git index."""
import hashlib
import json
import os
from pathlib import Path
import stat

ROOT = Path('/tmp/hia-private-header-pipeline-package-domain-001')
DEST = ROOT / 'source'
ORIGINS = (
    DEST,
    Path('/tmp/runtime-private-header-pipeline1919-001/source'),
    Path('/tmp/hia-current-core-pipeline-package-normal-001/source'),
    Path('/tmp/hia-current-core-pipeline-package-domain-002/source'),
)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def identity(s):
    return {'device': s.st_dev, 'inode': s.st_ino, 'mode': stat.S_IMODE(s.st_mode),
            'uid': s.st_uid, 'gid': s.st_gid, 'nlink': s.st_nlink, 'bytes': s.st_size,
            'mtime_ns': s.st_mtime_ns, 'ctime_ns': s.st_ctime_ns}

def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, str(path)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(67108865)
        after = os.fstat(stream.fileno())
    assert identity(before) == identity(opened) == identity(after) == identity(path.lstat()), str(path)
    assert len(raw) == before.st_size <= 67108864, str(path)
    return raw, identity(before)

rows = json.loads((ROOT / 'review/EXPECTED_SUBSET.json').read_bytes())
expected, recovered, missing = {}, {}, []
for row in rows:
    name = row['path']
    destination = DEST / name
    found = None
    for origin in ORIGINS:
        path = origin / name
        if not path.exists():
            continue
        raw, physical = read(path)
        actual = pin(raw)
        if actual['git_blob'] != row['sha'] or actual['bytes'] != row['size']:
            continue
        if physical['mode'] != int(row['mode'][-3:], 8):
            continue
        found = (path, raw, actual, physical)
        break
    if found is None:
        missing.append(row)
        continue
    path, raw, actual, physical = found
    if path != destination:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as stream:
            stream.write(raw)
        destination.chmod(int(row['mode'][-3:], 8))
    actual_raw, target_physical = read(destination)
    assert actual_raw == raw and target_physical['uid'] == os.geteuid()
    expected[name] = {**actual, 'mode': target_physical['mode']}
    recovered[name] = {'read_origin': str(path), 'origin_physical': physical,
                       'target_physical': target_physical, **actual,
                       'fresh_copy': path != destination}
report = {'schema': 'hepta.private-header-pipeline-package.recovery.v1',
          'status': 'PASS' if not missing else 'MISSING',
          'source_commit': '188b63b545d58d63db9e32061e982fd922ded3ed',
          'source_tree': '74bf6f836d1ea6b94f4cef349d5264c8f8bd14ac',
          'scope': 'Exact candidate import/data subset; not a full physical checkout',
          'full_repository_physical_capture': False,
          'project_imported': False, 'tests_or_native_executed': False,
          'files': recovered, 'missing': missing}
(ROOT / 'review/RECOVERY.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
(ROOT / 'review/EXPECTED_SOURCES.json').write_text(json.dumps(expected, indent=2, sort_keys=True) + '\n')
print(json.dumps({'status': report['status'], 'files': len(recovered),
                  'bytes': sum(v['bytes'] for v in expected.values()), 'missing': missing}, sort_keys=True))
raise SystemExit(0 if not missing else 1)
