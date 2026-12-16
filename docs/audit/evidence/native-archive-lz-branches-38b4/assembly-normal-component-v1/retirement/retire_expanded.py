"""Retire only the completed assembly expansion after full archive equality."""
from pathlib import Path
import hashlib
import json
import os
import stat
import zipfile

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent / 'assembly-native-normal-001'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid,
            info.st_gid, info.st_size, info.st_mtime_ns, info.st_ctime_ns]

def main():
    report_path = HERE / 'RETIREMENT.json'
    assert not report_path.exists() and TARGET.is_dir() and not TARGET.is_symlink()
    archive = HERE / 'ASSEMBLY_NORMAL_ORIGINALS.zip'
    metadata = json.loads((HERE / 'MANIFEST.json').read_bytes())
    assert pin(archive.read_bytes()) == metadata['archive']
    assert metadata['archive']['git_blob'] == 'd8dd2e14a0236e35caec33c06e62d46b44bee184'
    rows = {row['path'][len('observation/'):]: row for row in metadata['source_files']
            if row['path'].startswith('observation/')}
    actual = {path.relative_to(TARGET).as_posix(): path for path in TARGET.rglob('*') if path.is_file()}
    assert set(rows) == set(actual) and rows
    snapshots = {}
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name, row in rows.items():
            path = actual[name]
            info = path.lstat()
            assert not path.is_symlink() and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            raw = path.read_bytes()
            assert stamp(info) == stamp(path.lstat())
            assert pin(raw) == {key: row[key] for key in pin(b'')}
            entry = z.getinfo(row['path'])
            assert z.read(entry) == raw and entry.CRC == row['crc32']
            assert stat.S_IMODE(info.st_mode) == row['mode'] == ((entry.external_attr >> 16) & 0o7777)
            snapshots[name] = stamp(info)
    result = {
        'schema': 'hepta.completed-assembly-expansion-retirement.v1',
        'status': 'VERIFIED_BEFORE_RETIREMENT', 'target': str(TARGET),
        'archive': {'path': str(archive), **metadata['archive']},
        'complete_files': len(rows), 'complete_bytes': sum(row['bytes'] for row in rows.values()),
        'public_commit': '4c1cb7e62d9afaaedb1d325471d4471de25f20de',
        'public_prefix': 'docs/audit/evidence/native-archive-lz-branches-38b4/assembly-normal-component-v1/capsule/',
        'public_parts': metadata['parts'], 'all_files_crc_bytes_modes_exact': True,
        'restoration': 'Read the preserved ZIP or concatenate the three fixed public parts; restore only observation/ members under the target, preserving recorded modes. Historical inode/ctime continuity is not claimed after restoration.',
        'native_calls': 0, 'removed_files': [], 'free_before': os.statvfs(HERE).f_bavail * os.statvfs(HERE).f_frsize,
    }
    def save():
        report_path.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
        report_path.chmod(0o600)
    save()
    for name, path in actual.items():
        assert stamp(path.lstat()) == snapshots[name]
        path.unlink()
        result['removed_files'].append(name)
    directories = sorted((path for path in TARGET.rglob('*') if path.is_dir()),
                         key=lambda path: len(path.parts), reverse=True)
    for path in directories:
        assert not path.is_symlink()
        path.rmdir()
    TARGET.rmdir()
    result['status'] = 'COMPLETE_VERIFIED_EXPANSION_RETIRED'
    result['free_after'] = os.statvfs(HERE).f_bavail * os.statvfs(HERE).f_frsize
    result['source_modes_and_bytes_preserved_in_archive'] = True
    save()
    print(json.dumps({k: result[k] for k in ('status', 'complete_files', 'complete_bytes', 'free_before', 'free_after')}, sort_keys=True))

if __name__ == '__main__':
    main()
