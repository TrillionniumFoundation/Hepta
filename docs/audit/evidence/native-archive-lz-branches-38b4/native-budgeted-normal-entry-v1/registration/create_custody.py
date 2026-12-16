"""Preserve complete source and data observations; no product re-execution."""
from pathlib import Path
import base64
import hashlib
import json
import os
import shutil
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'custody-v1'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def identity(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]

def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink(), path
    with path.open('rb') as stream:
        assert identity(os.fstat(stream.fileno())) == identity(before)
        raw = stream.read()
        assert identity(os.fstat(stream.fileno())) == identity(before)
    assert identity(path.lstat()) == identity(before)
    return raw, before

def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    peers = ROOT / 'root-peer'
    peers.mkdir(mode=0o700, exist_ok=False)
    copied = []
    for name in ('check_native_entry.py', 'NATIVE_ENTRY_ROOT_REVIEW.json'):
        original = Path('/tmp/hia-root-recovery-38b4-001') / name
        raw, info = read(original)
        target = peers / name
        target.write_bytes(raw)
        target.chmod(0o600)
        assert read(original)[0] == target.read_bytes()
        copied.append({'original_path': str(original), 'name': 'root-peer/' + name,
                       **pin(raw), 'source_physical': identity(info)})
    (peers / 'COPY.json').write_text(json.dumps(copied, indent=2) + '\n')
    files = [p for p in sorted(ROOT.rglob('*')) if p.is_file() and OUT not in p.parents]
    rows = []
    archive = OUT / 'ORIGINALS.zip'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in files:
            raw, info = read(path)
            name = path.relative_to(ROOT).as_posix()
            record = zipfile.ZipInfo(name, date_time=(2026, 12, 13, 0, 0, 0))
            record.create_system = 3
            record.external_attr = (stat.S_IFREG | stat.S_IMODE(info.st_mode)) << 16
            record.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(record, raw, compresslevel=9)
            rows.append({'name': name, **pin(raw), 'mode': stat.S_IMODE(info.st_mode),
                         'original_physical': identity(info)})
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert z.namelist() == [row['name'] for row in rows]
        for row in rows:
            raw = z.read(row['name'])
            assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
            assert (z.getinfo(row['name']).external_attr >> 16) == stat.S_IFREG | row['mode']
            current, info = read(ROOT / row['name'])
            assert raw == current and identity(info) == row['original_physical']
    raw = archive.read_bytes()
    parts = []
    for i, offset in enumerate(range(0, len(raw), 393216)):
        data = raw[offset:offset + 393216]
        name = f'ORIGINALS.part{i:02d}.b64'
        encoded = base64.b64encode(data) + b'\n'
        (OUT / name).write_bytes(encoded)
        assert base64.b64decode(encoded, validate=False) == data
        parts.append({'name': name, 'offset': offset, 'raw': pin(data), 'transport': pin(encoded)})
    assert b''.join(base64.b64decode((OUT / row['name']).read_bytes()) for row in parts) == raw
    result = {'schema': 'hepta.audit.native-budgeted-source-registration-custody.v1',
              'status': 'PASS', 'source': '5cb6a81861295e3a7072ead12993a7e5093e3cf5',
              'entry_source': '4baafe0ca4af8f35816bc4b7953c3f4b3a46d023',
              'scope': 'complete retained local source/data observations; no product rerun',
              'archive': pin(raw), 'member_count': len(rows),
              'expanded_bytes': sum(row['bytes'] for row in rows), 'parts': parts,
              'native_calls': 0, 'new_cold_qualified': False}
    (OUT / 'MANIFEST.json').write_text(json.dumps(rows, indent=2) + '\n')
    (OUT / 'READBACK.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, sort_keys=True))

if __name__ == '__main__':
    main()
