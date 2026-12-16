"""Lossless custody of complete ordinary projector inputs and original returns."""
from pathlib import Path
import base64
import hashlib
import json
import os
import stat
import time
import zipfile

D = Path('/tmp/hia-native-budgeted-projection-001')
H = D / 'ordinary-v1'
OUT = D / 'ordinary-custody-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def capture(path):
    path = Path(path)
    keys = ('st_dev', 'st_ino', 'st_nlink', 'st_mode', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    assert not any(parent.is_symlink() for parent in [path, *path.parents])
    raw = path.read_bytes()
    after = path.lstat()
    assert len(raw) == before.st_size and all(getattr(before, key) == getattr(after, key) for key in keys)
    return raw, {'pin': pin(raw), 'physical': {key: getattr(after, key) for key in keys}}


def main():
    os.umask(0o077)
    started = time.monotonic_ns()
    OUT.mkdir(mode=0o700)
    config = json.loads((H / 'INPUTS.json').read_bytes())
    source_root = Path(config['source_root'])
    selected, by_path, bindings = {}, {}, {}
    for label, item in sorted(config['inputs'].items()):
        path = Path(item['path'])
        if str(path) not in by_path:
            if path.is_relative_to(source_root):
                name = 'inputs/source/' + path.relative_to(source_root).as_posix()
            else:
                name = 'inputs/data/%04d-%s' % (len(by_path), path.name)
            assert name not in selected
            selected[name] = path
            by_path[str(path)] = name
        raw, _ = capture(path)
        assert pin(raw) == {key: item[key] for key in ('bytes', 'sha256', 'git_blob')}
        bindings[label] = {'member': by_path[str(path)], 'input_pin': pin(raw)}
    assert len(bindings) == 426 and len(by_path) == 237
    for path in sorted((H / 'attempt001').rglob('*')):
        if path.is_file():
            selected['actual/' + path.relative_to(H / 'attempt001').as_posix()] = path
    for name in ('observe.py', 'phase.py', 'component_phase.py', 'INPUTS.json', 'HOST_INTERPRETER.json',
                 'process_owner.py', 'observation_io.py', 'phase_entry.py', 'STATIC.json', 'OBSERVER.diff',
                 'SOURCE_PUBLIC_MATCH.json', 'PLAN.md', 'phase.py.unbound', 'component_phase.py.unbound',
                 'phase.py.binding.diff', 'component_phase.py.binding.diff'):
        selected['observer/' + name] = H / name
    for name in ('read_ordinary_originals.py', 'ordinary-readback-v1/READBACK.json',
                 'ordinary-readback-v1/FILES.json', 'ORDINARY_SHELL_PUBLISHED.json',
                 'ORDINARY_BINDINGS.json', 'ORDINARY_SOURCE_FILES.json', 'prepare_ordinary_bindings.py',
                 'archive_ordinary_originals.py'):
        selected['evidence/' + name] = D / name
    peer = Path('/tmp/hia-root-core-workspace-001')
    for name in ('PROJECTOR_ORDINARY_PEER.json', 'PROJECTOR_ORDINARY_FILES.json', 'peer_projector_ordinary.py'):
        if (peer / name).is_file():
            selected['peer/' + name] = peer / name
    rows, before = [], {}
    for name, path in sorted(selected.items()):
        raw, record = capture(path)
        before[name] = record
        rows.append({'path': name, 'original_path': str(path), 'mode': stat.S_IMODE(path.lstat().st_mode), **pin(raw)})
    manifest = {'schema': 'hepta.native-budgeted-projector.ordinary-capsule.v1',
        'source_commit': config['source_commit'], 'producer_source_commit': config['producer_source_commit'],
        'files': rows, 'bindings': bindings, 'members': len(rows),
        'expanded_bytes': sum(row['bytes'] for row in rows), 'original_native_calls': 2, 'new_native_calls': 0,
        'all_426_declared_input_bindings_accounted': True, 'unique_declared_input_files': 237}
    manifest_raw = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    (OUT / 'MANIFEST.json').write_bytes(manifest_raw)
    archive = OUT / 'ORIGINALS.zip'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as stream:
        for row in rows:
            raw, actual = capture(selected[row['path']])
            assert actual == before[row['path']]
            info = zipfile.ZipInfo(row['path'], date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | row['mode']) << 16
            stream.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(archive) as stream:
        assert stream.testzip() is None
        assert len(stream.infolist()) == len(rows) and set(stream.namelist()) == set(selected)
        for row in rows:
            info = stream.getinfo(row['path'])
            actual, record = capture(selected[row['path']])
            raw = stream.read(info)
            assert actual == raw and record == before[row['path']]
            assert pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
            assert stat.S_IMODE(info.external_attr >> 16) == row['mode']
    raw, _ = capture(archive)
    parts = []
    for index, offset in enumerate(range(0, len(raw), 393216)):
        part = raw[offset:offset + 393216]
        encoded = base64.b64encode(part)
        name = 'ORIGINALS.part%02d.b64' % index
        (OUT / name).write_bytes(encoded)
        parts.append({'path': name, 'offset': offset, 'raw': pin(part), 'encoded': pin(encoded)})
    assert b''.join(base64.b64decode((OUT / row['path']).read_bytes(), validate=True) for row in parts) == raw
    result = {'schema': 'hepta.native-budgeted-projector.ordinary-custody-readback.v1', 'passed': True,
        'archive': pin(raw), 'manifest': pin(manifest_raw), 'members': len(rows),
        'expanded_bytes': manifest['expanded_bytes'], 'all_members_crc_full_bytes_and_mode_equal': True,
        'all_custody_input_physical_and_bytes_equal': True, 'all_base64_parts_reassemble_exactly': True,
        'parts': parts, 'original_native_calls': 2, 'additional_native_calls': 0,
        'module_request_output_executed': False, 'hosted_whole_core_admission': True,
        'whole_cold_qualified': False, 'elapsed_ns': time.monotonic_ns() - started}
    (OUT / 'READBACK.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
