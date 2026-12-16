from pathlib import Path
import hashlib
import json
import os
import stat
import subprocess

ROOT = Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source')
TASK_ROOT = Path('/tmp/runtime-current-base-prepare-fix-001')
SOURCE = TASK_ROOT / 'checkout'
PARENT = 'd2737841d0439ecd09e35100bcb9aba57dce01cd'


def stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns, value.st_nlink)


expected = {}
raw = subprocess.check_output(['git', '-C', str(ROOT), 'ls-tree', '-r', '-l', '-z', PARENT])
for item in raw.split(b'\0'):
    if not item:
        continue
    meta, path = item.split(b'\t', 1)
    mode, kind, sha, size = meta.decode().split()
    assert kind == 'blob' and mode in ('100644', '100755')
    name = path.decode()
    assert name not in expected
    expected[name] = {'bytes': int(size), 'git_blob': sha, 'mode': int(mode[-3:], 8)}
assert len(expected) == 11353 and sum(row['bytes'] for row in expected.values()) == 722503440
review = json.loads((TASK_ROOT / 'STATIC.json').read_text())
for name, relation in review['changed_paths'].items():
    expected[name].update({key: relation['after'][key] for key in ('bytes', 'git_blob')})
found = {}
errors = []
for directory, dirs, files in os.walk(SOURCE, followlinks=False, onerror=lambda error: errors.append(str(error))):
    for name in dirs:
        assert stat.S_ISDIR((Path(directory) / name).lstat().st_mode)
    for name in files:
        path = Path(directory) / name
        rel = path.relative_to(SOURCE).as_posix()
        first = path.lstat()
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1
        value = path.read_bytes()
        last = path.lstat()
        assert stamp(first) == stamp(last)
        found[rel] = {'bytes': len(value), 'git_blob': hashlib.sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest(),
                      'mode': stat.S_IMODE(last.st_mode)}
assert not errors and found == expected
report = {'schema': 'hepta.current-base-prepare-fix-materialization.v1', 'status': 'COMPLETE_BYTES_MATCH',
          'source_head': 'ae7d172e194509b1a5e2dfe5dc20de14db4c236d',
          'source_tree': '360c2b139b4aee811c7c70a15998734065d72410', 'source_parent': PARENT,
          'source_path': str(SOURCE), 'source_kind': 'complete Git archive plus two pinned source replacements',
          'files': len(found), 'bytes': sum(row['bytes'] for row in found.values()),
          'parent_worktree_modified': False, 'native_executed': False, 'tests_executed': False,
          'earlier_verification': {'status': 'FAILED_BEFORE_TESTS',
              'assertion': 'first == last (complete stat_result)',
              'exact_changed_field_not_recorded': True,
              'repair': 'reconcile existing complete files; compare device/inode/mode/size/mtime/ctime/nlink, not read access time',
              'payload_recopied': False}}
(TASK_ROOT / 'EXPECTED_FILES.json').write_text(json.dumps(expected, sort_keys=True, indent=2) + '\n')
(TASK_ROOT / 'MATERIALIZATION.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps(report, sort_keys=True))
