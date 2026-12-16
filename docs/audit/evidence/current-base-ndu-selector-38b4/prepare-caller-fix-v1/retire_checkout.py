"""Retire only this completed gate's independently recoverable tracked copy."""
import hashlib
import json
import os
import stat
from pathlib import Path

TASK = Path('/tmp/runtime-current-base-prepare-fix-001')
SOURCE = TASK / 'checkout'
DEST = Path('/workspace/scratch/38b49c2e4241/runtime-current-base-prepare-fix-custody-001')
result = json.loads((TASK / 'source-controls-001/RESULT.json').read_bytes())
after = json.loads((TASK / 'source-controls-001/SOURCE_AFTER.json').read_bytes())
assert result['status'] == 'PASS' and result['call']['returncode'] == 0
assert result['call']['root_process_reaped'] and not result['call']['process_group_present_after_cleanup']
assert after['errors'] == {} and not (SOURCE / '.git').exists()
archive = (DEST / 'SOURCE_CONTROL_ORIGINALS.zip').read_bytes()
assert len(archive) == 2625047 and hashlib.sha256(archive).hexdigest() == 'feb8cec31cc8a0c61f8fd39152cc28af9c4e8e0a098ef16024ad5e21cc15cd93'
assert json.loads((DEST / 'PUBLIC.json').read_bytes())['commit'] == '0ea8afcafbacdff46d787a976d7ca02cd1a92a63'

def stamp(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': stat.S_IMODE(info.st_mode),
            'bytes': info.st_size, 'mtime_ns': info.st_mtime_ns, 'ctime_ns': info.st_ctime_ns, 'nlink': info.st_nlink}

def free():
    info = os.statvfs(SOURCE)
    return info.f_bavail * info.f_frsize

def visible_users():
    found = []
    target = str(SOURCE)
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal() or int(entry.name) == os.getpid():
            continue
        try:
            cwd = os.readlink(entry / 'cwd')
            command = (entry / 'cmdline').read_bytes()
            if cwd == target or cwd.startswith(target + '/') or target.encode() in command:
                found.append({'pid': int(entry.name), 'matches': 'cwd or command'})
            for fd in (entry / 'fd').iterdir():
                try:
                    name = os.readlink(fd)
                except (FileNotFoundError, PermissionError):
                    continue
                if name == target or name.startswith(target + '/'):
                    found.append({'pid': int(entry.name), 'matches': 'open descriptor'})
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return found

actual = set()
for parent, dirs, files in os.walk(SOURCE, followlinks=False):
    for name in dirs:
        assert not Path(parent, name).is_symlink()
    for name in files:
        actual.add(Path(parent, name).relative_to(SOURCE).as_posix())
assert actual == set(after['files']) and len(actual) == 11353
for name, row in after['files'].items():
    path = SOURCE / name
    initial = path.lstat()
    assert stat.S_ISREG(initial.st_mode) and initial.st_nlink == 1
    assert stamp(initial) == {key: row[key] for key in stamp(initial)}
    raw = path.read_bytes()
    assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == row['git_blob']
    assert stamp(path.lstat()) == stamp(initial)
assert visible_users() == []
record = {'schema': 'hepta.owned-copy-retirement.v1', 'source_path': str(SOURCE),
          'source_head': result['source_head'], 'source_tree': result['source_tree'],
          'public_evidence': '0ea8afcafbacdff46d787a976d7ca02cd1a92a63',
          'source_maps_preserved': True, 'archive_preserved': True,
          'visible_exact_path_users_before_unlink': [],
          'historical_descendant_inventory_complete': False,
          'free_before': free(), 'unlinked_files': 0, 'unlinked_bytes': 0, 'status': 'STARTED'}
try:
    for name, row in after['files'].items():
        path = SOURCE / name
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and stamp(info) == {key: row[key] for key in stamp(info)}
        path.unlink()
        record['unlinked_files'] += 1
        record['unlinked_bytes'] += row['bytes']
    record['status'] = 'OWNED_TRACKED_PAYLOAD_RETIRED'
    record['free_after'] = free()
    record['remaining_files'] = [p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob('*') if p.is_file()]
    assert record['remaining_files'] == []
    assert record['unlinked_files'] == 11353 and record['unlinked_bytes'] == 722507316
finally:
    raw = (json.dumps(record, indent=2, sort_keys=True) + '\n').encode()
    (TASK / 'RETIREMENT.json').write_bytes(raw)
    (DEST / 'RETIREMENT.json').write_bytes(raw)
print(raw.decode())
