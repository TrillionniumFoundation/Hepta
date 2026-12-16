from pathlib import Path
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tarfile

ROOT = Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source')
HOME = Path('/tmp/runtime-current-base-prepare-fix-001')
DEST = HOME / 'checkout'
PARENT = 'd2737841d0439ecd09e35100bcb9aba57dce01cd'
CANDIDATE = 'ae7d172e194509b1a5e2dfe5dc20de14db4c236d'
TREE = '360c2b139b4aee811c7c70a15998734065d72410'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


raw = subprocess.check_output(['git', '-C', str(ROOT), 'ls-tree', '-r', '-l', '-z', PARENT])
expected = {}
for item in raw.split(b'\0'):
    if not item:
        continue
    meta, name = item.split(b'\t', 1)
    mode, kind, sha, size = meta.decode().split()
    name = name.decode()
    assert kind == 'blob' and mode in ('100644', '100755')
    assert name not in expected
    expected[name] = {'mode': int(mode[-3:], 8), 'git_blob': sha, 'bytes': int(size)}
assert len(expected) == 11353 and sum(row['bytes'] for row in expected.values()) == 722503440
assert shutil.disk_usage('/tmp').free >= 722507316 + (256 << 20)
DEST.mkdir(mode=0o700, exist_ok=False)
process = subprocess.Popen(['git', '-C', str(ROOT), 'archive', '--format=tar', PARENT], stdout=subprocess.PIPE)
seen = set()
with tarfile.open(fileobj=process.stdout, mode='r|') as archive:
    for member in archive:
        name = member.name.rstrip('/')
        path = Path(name)
        assert not path.is_absolute() and '..' not in path.parts and str(path) == name
        target = DEST / name
        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        assert member.isfile() and name in expected and name not in seen
        seen.add(name)
        value = archive.extractfile(member).read()
        row = expected[name]
        assert member.size == row['bytes'] and pin(value)['git_blob'] == row['git_blob']
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(value)
        target.chmod(row['mode'])
process.stdout.close()
assert process.wait(timeout=30) == 0 and seen == set(expected)
review = json.loads((HOME / 'STATIC.json').read_text())
for name, relation in review['changed_paths'].items():
    value = (HOME / 'source' / name).read_bytes()
    assert pin(value) == relation['after'] and pin((DEST / name).read_bytes()) == relation['before']
    (DEST / name).write_bytes(value)
    expected[name].update({key: relation['after'][key] for key in ('bytes', 'git_blob')})
found = {}
for directory, dirs, files in os.walk(DEST, followlinks=False):
    for name in dirs:
        assert stat.S_ISDIR((Path(directory) / name).lstat().st_mode)
    for name in files:
        path = Path(directory) / name
        rel = path.relative_to(DEST).as_posix()
        first = path.stat()
        assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1
        value = path.read_bytes()
        last = path.stat()
        assert first == last
        found[rel] = {'bytes': len(value), 'git_blob': pin(value)['git_blob'], 'mode': stat.S_IMODE(last.st_mode)}
assert found == expected
report = {'schema': 'hepta.current-base-prepare-fix-materialization.v1', 'status': 'COMPLETE_BYTES_MATCH',
          'source_head': CANDIDATE, 'source_tree': TREE, 'source_parent': PARENT,
          'source_path': str(DEST), 'source_kind': 'complete Git archive plus two pinned source replacements',
          'files': len(found), 'bytes': sum(row['bytes'] for row in found.values()),
          'parent_worktree_modified': False, 'native_executed': False, 'tests_executed': False}
(HOME / 'EXPECTED_FILES.json').write_text(json.dumps(expected, sort_keys=True, indent=2) + '\n')
(HOME / 'MATERIALIZATION.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps(report, sort_keys=True))
