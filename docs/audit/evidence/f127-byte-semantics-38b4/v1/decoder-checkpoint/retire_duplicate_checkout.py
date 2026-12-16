"""Retire one fully preserved duplicate checkout; never modify evidence siblings."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import stat
import time

ROOT = Path('/tmp/hia-private-header-pipeline-package-normal-001')
SOURCE = ROOT / 'source'
OUT = Path('/workspace/scratch/38b49c2e4241/platform-f127-formal-001/CHECKOUT_RETIREMENT.json')
EXPECTED = '33ef0d377ebc55139013836de906d718ae2c94f9'


def main():
    assert not OUT.exists(), 'This one-time cleanup already has a record.'
    assert SOURCE.is_dir() and not SOURCE.is_symlink()
    assert SOURCE.resolve() == SOURCE and ROOT.resolve() == ROOT
    original_map = ROOT / 'normal-author-001/AFTER_CONTROLS.json'
    raw = original_map.read_bytes()
    original = json.loads(raw)
    assert original['errors'] == {}
    rows = original['files']
    assert len(rows) == 11465
    git = SOURCE / '.git'
    assert git.is_dir() and not git.is_symlink()
    head_raw = (git / 'HEAD').read_text().strip()
    if head_raw.startswith('ref: '):
        ref = git / head_raw[5:]
        head = ref.read_text().strip()
    else:
        head = head_raw
    assert head == EXPECTED, head
    names = set()
    total = 0
    for directory, dirs, files in os.walk(SOURCE, followlinks=False):
        if Path(directory) == SOURCE:
            dirs.remove('.git')
        for name in dirs:
            assert not (Path(directory) / name).is_symlink()
        for name in files:
            path = Path(directory) / name
            rel = path.relative_to(SOURCE).as_posix()
            names.add(rel)
            expected = rows[rel]
            before = path.lstat()
            assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            data = path.read_bytes()
            after = path.lstat()
            observed = {
                'bytes': len(data), 'mode': stat.S_IMODE(after.st_mode),
                'sha256': hashlib.sha256(data).hexdigest(),
                'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(),
                'device': after.st_dev, 'inode': after.st_ino,
                'mtime_ns': after.st_mtime_ns, 'ctime_ns': after.st_ctime_ns,
                'nlink': after.st_nlink,
            }
            assert observed == expected, rel
            assert before == after, rel
            total += len(data)
    assert names == set(rows) and total == 727659582
    preserved = {}
    for path in sorted((ROOT / 'normal-author-001').rglob('*')):
        if path.is_file():
            data = path.read_bytes()
            preserved[path.relative_to(ROOT).as_posix()] = {
                'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()
            }
    assert len(preserved) == 20
    record = {
        'schema': 'hepta.audit.duplicate-checkout-retirement.v1',
        'scope': 'workspace cleanup only; no change to historical physical observations or qualification',
        'path': str(SOURCE), 'head': head, 'actual_generated_source': '352d4edc034859c31fc18eb33c47b36e7d79ee65',
        'public_custody': 'a2e73ffff6b498803a2bc26fd85aaad33d8ec915',
        'verified_files': len(rows), 'verified_bytes': total,
        'all_content_and_physical_rows_equal_preserved_map': True,
        'original_map_sha256': hashlib.sha256(raw).hexdigest(),
        'peer_no_dependency_confirmed': ['/root', '/root/runtime_agent', '/root/native_continuation'],
        'preserved_originals': preserved,
        'free_before': shutil.disk_usage('/tmp').free,
        'started_ns': time.time_ns(), 'removed': False,
    }
    OUT.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    shutil.rmtree(SOURCE)
    assert not SOURCE.exists()
    for rel, pin in preserved.items():
        data = (ROOT / rel).read_bytes()
        assert len(data) == pin['bytes'] and hashlib.sha256(data).hexdigest() == pin['sha256'], rel
    record.update(removed=True, finished_ns=time.time_ns(), free_after=shutil.disk_usage('/tmp').free)
    OUT.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: record[key] for key in ['path', 'verified_files', 'verified_bytes', 'removed', 'free_before', 'free_after']}))


if __name__ == '__main__':
    main()
