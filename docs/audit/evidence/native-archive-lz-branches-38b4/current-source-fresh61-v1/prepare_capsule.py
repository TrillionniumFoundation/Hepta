"""Preserve the fresh61 attempt and its adapter failure as ordinary data."""
from pathlib import Path
import hashlib
import json
import os
import stat
import zipfile

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'current-fresh61-evidence-001'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_nlink, st.st_mtime_ns, st.st_ctime_ns]

def read(path):
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and not path.is_symlink(), path
    raw = path.read_bytes()
    assert stamp(st) == stamp(path.lstat()) and len(raw) == st.st_size, path
    return raw, stamp(st)

def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def main():
    assert not OUT.exists()
    original_outer = json.loads((HERE / 'attempt001/RESULT.json').read_bytes())
    readback = json.loads((HERE / 'actual-readback/READBACK.json').read_bytes())
    assert original_outer['status'] == 'FAIL'
    assert readback['status'] == 'ORIGINAL_FRESH61_DATA_PASS_WITH_ADAPTER_POLICY_FAILURE'
    paths = []
    for path in sorted(HERE.rglob('*')):
        assert not path.is_symlink(), path
        if path.is_dir():
            continue
        paths.append(path)
    assert paths and all(path.is_file() for path in paths)
    OUT.mkdir(mode=0o700)
    (OUT / 'parts').mkdir(mode=0o700)
    manifest = []
    archive = OUT / 'ORIGINAL_FRESH61.zip'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in paths:
            raw, identity = read(path)
            relative = path.relative_to(HERE).as_posix()
            mode = stat.S_IMODE(identity[2])
            entry = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | mode) << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            manifest.append({'path': relative, **pin(raw), 'mode': mode, 'physical': identity})
    archive.chmod(0o600)
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        assert len(entries) == len(manifest) and len({e.filename for e in entries}) == len(entries)
        assert z.testzip() is None
        for entry, row in zip(entries, manifest):
            assert entry.filename == row['path']
            assert (entry.external_attr >> 16) & 0o7777 == row['mode']
            raw = z.read(entry)
            assert pin(raw) == {k: row[k] for k in pin(b'')}
            current, identity = read(HERE / row['path'])
            assert current == raw and identity == row['physical']
    raw, _ = read(archive)
    parts = []
    for number, offset in enumerate(range(0, len(raw), 3 * 1024 * 1024)):
        payload = raw[offset:offset + 3 * 1024 * 1024]
        target = OUT / 'parts' / ('part-%03d.bin' % number)
        with target.open('xb') as f:
            f.write(payload)
        target.chmod(0o600)
        assert read(target)[0] == payload
        parts.append({'path': str(target.relative_to(OUT)), 'offset': offset, **pin(payload)})
    assert b''.join(read(OUT / row['path'])[0] for row in parts) == raw
    manifest_raw = encode(manifest)
    (OUT / 'MANIFEST.json').write_bytes(manifest_raw)
    result = {
        'schema': 'hepta.current-fresh61.original-capsule.v1',
        'status': 'COMPLETE_DATA_CUSTODY_PASS',
        'archive': {'path': archive.name, **pin(raw)},
        'members': len(manifest), 'expanded_bytes': sum(row['bytes'] for row in manifest),
        'manifest': pin(manifest_raw), 'parts': parts,
        'complete_crc_hash_mode_and_source_bytes_readback': True,
        'original_adapter_status': 'FAIL', 'original_product_status': 'PASS',
        'original_product_calls': 61, 'native_calls_in_custody': 0,
        'original_adapter_failure_rewritten': False,
        'whole_cold_qualified': False, 'installed_entry_executed': False,
    }
    result_raw = encode(result)
    (OUT / 'READBACK.json').write_bytes(result_raw)
    for name, expected in [('MANIFEST.json', manifest_raw), ('READBACK.json', result_raw)]:
        (OUT / name).chmod(0o600)
        assert read(OUT / name)[0] == expected
    print(json.dumps({'result': pin(result_raw), 'archive': result['archive'],
                      'members': len(manifest), 'expanded_bytes': result['expanded_bytes'],
                      'parts': parts}, sort_keys=True))

if __name__ == '__main__':
    main()
