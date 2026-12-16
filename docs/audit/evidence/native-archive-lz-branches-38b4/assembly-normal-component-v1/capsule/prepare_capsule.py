"""Preserve already completed ordinary assembly data; no product execution."""
from pathlib import Path
import hashlib
import json
import os
import stat
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OBS = BASE / 'assembly-native-normal-001'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]

def read(p):
    before = p.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    assert not before.st_mode & 0o022
    raw = p.read_bytes()
    assert stamp(before) == stamp(p.lstat())
    return raw, {'source_path': str(p), **pin(raw), 'physical': stamp(before),
                 'mode': stat.S_IMODE(before.st_mode), 'crc32': zlib.crc32(raw)}

def save(name, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    with (HERE / name).open('xb') as f:
        f.write(raw)
    (HERE / name).chmod(0o600)
    assert (HERE / name).read_bytes() == raw
    return {'path': name, **pin(raw)}

def main():
    os.umask(0o077)
    cfg_raw, _ = read(OBS / 'INPUTS.json')
    assert pin(cfg_raw)['git_blob'] == 'b37353341d865bb181edbca14dc2d7b9ecd3070e'
    cfg = json.loads(cfg_raw)
    actual_raw, _ = read(OBS / 'actual-readback/READBACK.json')
    assert pin(actual_raw)['git_blob'] == '1d71bb0ffe03cc99e4fcc51f7fa312554164b020'
    actual = json.loads(actual_raw)
    assert actual['status'] == 'ACTUAL_44_CALLS_AND_16_PAIRS_FULL_BYTES_PASS'
    paths = {p for p in OBS.rglob('*') if p.is_file()}
    paths.update(Path(r['path']) for group in ('inputs', 'source_proofs', 'code') for r in cfg[group].values())
    paths.add(Path(__file__).resolve())
    rows = []
    archive = HERE / 'ASSEMBLY_NORMAL_ORIGINALS.zip'
    with zipfile.ZipFile(archive, mode='x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(paths):
            if p == Path(__file__).resolve():
                rel = 'custody/prepare_capsule.py'
            elif p.is_relative_to(OBS):
                rel = 'observation/' + p.relative_to(OBS).as_posix()
            else:
                assert p.is_relative_to(BASE)
                rel = 'selected-source/' + p.relative_to(BASE).as_posix()
            raw, row = read(p)
            row['path'] = rel
            info = zipfile.ZipInfo(rel, date_time=(2026, 12, 13, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | row['mode']) << 16
            info.create_system = 3
            z.writestr(info, raw, compresslevel=9)
            rows.append(row)
    archive.chmod(0o600)
    assert len({r['path'] for r in rows}) == len(rows)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert z.namelist() == [r['path'] for r in rows]
        for info, row in zip(z.infolist(), rows):
            raw = z.read(info.filename)
            current, current_row = read(Path(row['source_path']))
            assert raw == current
            assert current_row == {k: row[k] for k in current_row}
            assert pin(raw) == {k: row[k] for k in pin(b'')}
            assert info.CRC == row['crc32'] and info.file_size == row['bytes']
            assert stat.S_IMODE(info.external_attr >> 16) == row['mode']
    archive_raw, archive_row = read(archive)
    parts_dir = HERE / 'parts'
    parts_dir.mkdir(mode=0o700)
    parts = []
    for index, start in enumerate(range(0, len(archive_raw), 3 << 20)):
        raw = archive_raw[start:start + (3 << 20)]
        p = parts_dir / ('part-%03d.bin' % index)
        with p.open('xb') as f:
            f.write(raw)
        p.chmod(0o600)
        assert p.read_bytes() == raw
        parts.append({'index': index, 'path': p.relative_to(HERE).as_posix(), 'offset': start, **pin(raw)})
    assert b''.join((HERE / r['path']).read_bytes() for r in parts) == archive_raw
    manifest = save('MANIFEST.json', {'schema': 'hepta.normal-assembly-complete-capsule.v1',
        'source_head': cfg['source_head'], 'source_files': rows, 'member_count': len(rows),
        'expanded_bytes': sum(r['bytes'] for r in rows), 'archive': pin(archive_raw), 'parts': parts,
        'full_zip_crc_hash_mode_and_source_bytes_readback': True,
        'actual_completed_observation_readback': pin(actual_raw),
        'actual_native_calls': 44, 'new_native_calls': 0, 'scalar_fast_path': 'HOLD',
        'scope': 'All files of the ordinary assembly observation, fixed external source inputs, both custody attempts, complete 44 raw call streams/receipts, original extracted inputs/goldens, and independent complete data readback. Original large upstream ZIPs are identified by prior readbacks and are not duplicated here.',
        'whole_cold_qualified': False, 'installed_entry_executed': False})
    result = save('READBACK.json', {'schema': 'hepta.normal-assembly-complete-capsule.readback.v1',
        'status': 'COMPLETE_CAPSULE_FULL_BYTES_PASS', 'manifest': manifest,
        'archive': pin(archive_raw), 'parts': parts, 'member_count': len(rows),
        'expanded_bytes': sum(r['bytes'] for r in rows), 'new_native_calls': 0})
    print(json.dumps({'result': result, 'manifest': manifest, 'archive': pin(archive_raw),
                      'members': len(rows), 'parts': parts}, sort_keys=True))

if __name__ == '__main__':
    main()
