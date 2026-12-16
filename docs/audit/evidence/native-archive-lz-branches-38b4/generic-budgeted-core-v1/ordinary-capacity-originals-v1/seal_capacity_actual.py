"""Seal complete existing ordinary capacity originals; no target execution."""
from pathlib import Path
import base64
import hashlib
import json
import stat
import zipfile
import zlib

G = Path('/tmp/hia-generic-budgeted-core-001')
P = G / 'ordinary-semantic-v1'
ORIGINALS = P / 'observation/attempt001'
OUT = P / 'custody-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def main():
    OUT.mkdir(mode=0o700)
    config = json.loads((P / 'observation/INPUTS.json').read_bytes())
    result = json.loads((ORIGINALS / 'RESULT.json').read_bytes())
    readback = json.loads((P / 'readback-v1/READBACK.json').read_bytes())
    assert result['success'] and readback['status'] == 'COMPLETE_ORIGINAL_CAPACITY_CALL_READBACK_PASS'
    assert readback['original_result'] == pin((ORIGINALS / 'RESULT.json').read_bytes())
    paths = {}
    for path in ORIGINALS.rglob('*'):
        if path.is_file():
            paths['originals/' + path.relative_to(ORIGINALS).as_posix()] = path
    source_root = Path(config['source_root'])
    for relative in config['source_files']:
        paths['source/' + relative] = source_root / relative
    source = json.loads((ORIGINALS / 'SOURCE_INITIAL.json').read_bytes())
    frozen = json.loads((ORIGINALS / 'FROZEN_INITIAL.json').read_bytes())
    assert source == json.loads((ORIGINALS / 'SOURCE_FINAL.json').read_bytes())
    assert frozen == json.loads((ORIGINALS / 'FROZEN_FINAL.json').read_bytes())
    frozen_map, exclusions = {}, {}
    for i, (name, expected) in enumerate(sorted(frozen['files'].items())):
        path = Path(name)
        before = path.stat()
        raw = path.read_bytes()
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256', 'git_blob')}
        assert stamp(before) == stamp(path.stat()) == expected['physical']
        if name == config['host_interpreter_path']:
            exclusions[name] = {'reason': 'configured runtime tool, not source or product input',
                                'full_bytes_read': True, 'exact_original_observation': expected}
        else:
            member = 'frozen/' + format(i, '03d') + '/' + path.name
            paths[member] = path
            frozen_map[name] = member
    assert len(exclusions) == 1 and len(frozen_map) == 27
    support = {
        'read_capacity_actual.py': G / 'read_capacity_actual.py',
        'READBACK.json': P / 'readback-v1/READBACK.json',
        'MANIFEST.json': P / 'readback-v1/MANIFEST.json',
        'seal_capacity_actual.py': Path(__file__),
        'SOURCE_COMMIT.json': P / 'SOURCE_COMMIT.json',
        'SOURCE_FILES.json': P / 'SOURCE_FILES.json',
        'SOURCE_ADDITIONS.json': P / 'SOURCE_ADDITIONS.json',
        'BINARY_READBACK_LIMITATION.json': P / 'BINARY_READBACK_LIMITATION.json',
        'seed.u64le.base64': P / 'fixed-input/seed.u64le.base64',
        'STATIC_REVIEW.json': P / 'observation/STATIC_REVIEW.json',
        'OBSERVER.diff': P / 'observation/OBSERVER.diff',
        'PHASE.diff': P / 'observation/PHASE.diff',
        'OBSERVER_REPLACEMENTS.json': P / 'observation/OBSERVER_REPLACEMENTS.json',
        'PHASE_REPLACEMENTS.json': P / 'observation/PHASE_REPLACEMENTS.json',
    }
    for name, path in support.items():
        paths['support/' + name] = path
    synthetic = {'FROZEN_PATH_MAP.json': wire(frozen_map), 'CONFIGURED_RUNTIME_EXCLUSION.json': wire(exclusions)}
    manifest, raw_members, physical = {}, {}, {}
    for name, path in sorted(paths.items()):
        before = path.lstat()
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
        raw = path.read_bytes()
        assert stamp(before) == stamp(path.lstat())
        if name.startswith('source/'):
            expected = source['files'][name[len('source/'):]]
            assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256', 'git_blob')}
            assert stamp(before) == expected['physical']
        physical[str(path)] = stamp(before)
        raw_members[name] = raw
        manifest[name] = {**pin(raw), 'mode': stat.S_IMODE(before.st_mode), 'crc32': zlib.crc32(raw)}
    for name, raw in synthetic.items():
        raw_members[name] = raw
        manifest[name] = {**pin(raw), 'mode': 0o600, 'crc32': zlib.crc32(raw)}
    archive = OUT / 'ORIGINALS.zip'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(raw_members):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | manifest[name]['mode']) << 16
            z.writestr(info, raw_members[name])
    with zipfile.ZipFile(archive) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == len(manifest)
        assert set(z.namelist()) == set(manifest)
        for info in z.infolist():
            raw = z.read(info)
            expected = manifest[info.filename]
            assert raw == raw_members[info.filename]
            assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256', 'git_blob')}
            assert info.CRC == expected['crc32']
            assert stat.S_IMODE(info.external_attr >> 16) == expected['mode']
    for name, path in paths.items():
        assert path.read_bytes() == raw_members[name] and stamp(path.lstat()) == physical[str(path)]
    (OUT / 'MANIFEST.json').write_bytes(wire(manifest))
    (OUT / 'FROZEN_PATH_MAP.json').write_bytes(wire(frozen_map))
    (OUT / 'CONFIGURED_RUNTIME_EXCLUSION.json').write_bytes(wire(exclusions))
    raw = archive.read_bytes()
    parts = []
    chunk = 393216
    for offset in range(0, len(raw), chunk):
        piece = raw[offset:offset + chunk]
        encoded = base64.b64encode(piece) + b'\n'
        name = 'ORIGINALS.zip.part' + format(len(parts), '03d') + '.base64'
        (OUT / name).write_bytes(encoded)
        parts.append({'path': name, 'offset': offset, 'raw': pin(piece), 'encoded': pin(encoded)})
    assert b''.join(base64.b64decode((OUT / part['path']).read_bytes(), validate=False) for part in parts) == raw
    record = {'schema': 'hepta.audit.capacity-call-original-custody.v1', 'status': 'COMPLETE_ORIGINAL_CUSTODY_PASS',
              'archive': pin(raw), 'members': len(manifest), 'expanded_bytes': sum(row['bytes'] for row in manifest.values()),
              'original_members': 53, 'source_files': 167, 'owned_frozen_files': 27, 'runtime_exclusions': 1,
              'original_result': pin((ORIGINALS / 'RESULT.json').read_bytes()),
              'independent_readback': pin((P / 'readback-v1/READBACK.json').read_bytes()),
              'manifest': pin((OUT / 'MANIFEST.json').read_bytes()),
              'all_original_bytes_modes_and_crc_read': True, 'all_inputs_unchanged': True,
              'transport_encoding': 'ordered independent base64 ASCII parts of complete ZIP; raw chunk size 393216',
              'parts': parts, 'parts_reconstructed_full_archive_equal': True,
              'new_native_calls': 0, 'project_imports': 0, 'whole_cold_qualified': False}
    (OUT / 'READBACK.json').write_bytes(wire(record))
    print(json.dumps(record, sort_keys=True))


if __name__ == '__main__':
    main()
