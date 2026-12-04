"""Read and archive the fixed completed author's existing evidence as data.

No archived image, source module, or original gate is executed. Only a new
owned custody directory is written; every original indexed file is read back.
"""
from pathlib import Path, PurePosixPath
import hashlib
import io
import json
import lzma
import os
import stat
import tarfile
import time

ROOT = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2')
EVIDENCE = ROOT / 'source-authoring-v2/evidence'
OUTPUT = ROOT / 'data-custody-v2'
INDEX_SHA = '1a0c96a5fa951483faee097da43f6f97558637a21f9b11d729ddb7098a4c66d2'
INDEX_BYTES = 71982
EXPECTED_FILES = 265
EXPECTED_BYTES = 55514770


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(st):
    return tuple(getattr(st, key) for key in ('st_dev', 'st_ino', 'st_mode', 'st_nlink',
        'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def read_file(path, maximum=8 << 20):
    assert path.is_relative_to(ROOT)
    for parent in [path.parent, *path.parent.parents]:
        if not parent.is_relative_to(ROOT):
            break
        assert stat.S_ISDIR(parent.lstat().st_mode) and not parent.is_symlink()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= maximum
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(before.st_size + 1)
        assert len(raw) == before.st_size
        assert stamp(before) == stamp(os.fstat(fd)) == stamp(path.lstat())
        return raw, before
    finally:
        os.close(fd)


def namespace():
    result = set()
    for path in EVIDENCE.rglob('*'):
        assert not path.is_symlink()
        if path.is_file():
            result.add(str(path.relative_to(EVIDENCE)))
        else:
            assert path.is_dir()
    return result


def main():
    start = time.monotonic_ns()
    index_raw, _ = read_file(EVIDENCE / 'evidence-index.json')
    assert len(index_raw) == INDEX_BYTES and hashlib.sha256(index_raw).hexdigest() == INDEX_SHA
    index = json.loads(index_raw)
    assert index['index_excludes_only_itself'] is True and index['source_authoring_report_passed'] is True
    assert index['whole_cold_qualified'] is False and index['installed_package_qualified'] is False
    rows = index['files']
    assert len(rows) == index['file_count'] == EXPECTED_FILES
    assert sum(row['bytes'] for row in rows) == index['bytes'] == EXPECTED_BYTES
    expected = {row['path']: row for row in rows}
    assert len(expected) == EXPECTED_FILES
    for name in expected:
        parts = PurePosixPath(name)
        assert not parts.is_absolute() and all(part not in ('', '.', '..') for part in parts.parts)
        assert '\\' not in name and '\0' not in name
    assert namespace() == set(expected) | {'evidence-index.json'}
    expected['evidence-index.json'] = {'path': 'evidence-index.json', 'mode': 0o644, **pin(index_raw)}
    original_report_raw, _ = read_file(EVIDENCE / 'report.json')
    report = json.loads(original_report_raw)
    assert report['passed'] is True and report['whole_cold_qualified'] is False
    assert report['actual_complete_source_tree'] == '54b331580154dbe37902e4cba9ac246a026d9b46'
    owners = []
    for stage in report['stages']:
        name = stage['label'] + '.owner.json'
        raw, _ = read_file(EVIDENCE / name)
        owner = json.loads(raw)
        assert pin(raw) == {k: expected[name][k] for k in ('bytes', 'sha256', 'git_blob')}
        assert hashlib.sha256(raw).hexdigest() == stage['result']['receipt_sha256']
        assert all(owner[key] == stage['result'][key] for key in owner)
        assert owner['status'] == 'OWNED_PROCESS_COMPLETED'
        assert owner['returncode'] == stage['result']['supervisor_returncode'] == 0 and owner['timed_out'] is False
        assert owner['qualification_seconds'] == (60 if stage['label'] == 'cold-fixed-write-source-controls' else 180)
        cleanup = owner['cleanup']
        assert owner['cleanup_seconds'] == 3 and owner['exit_observed_before_deadline'] is True
        assert cleanup['complete'] and cleanup['leader_reaped'] and cleanup['observed_echild']
        assert not cleanup['deadline_exceeded'] and not cleanup['errors'] and not cleanup['remaining_direct_children']
        for child in owner['direct_and_adopted_children']:
            assert any(event['kind'] == 'owned_child_reaped'
                       and (event['pid'], event['start_ticks']) == (child['pid'], child['start_ticks'])
                       for event in owner['events'])
        owners.append({'label': stage['label'], 'raw': pin(raw),
                       'wrapper_elapsed_ns': stage['wrapper_elapsed_ns'], 'owner': owner})
    assert len(owners) == 3
    controls_raw, _ = read_file(EVIDENCE / 'cold-fixed-write-source-controls.stderr')
    controls_text = controls_raw.decode('utf-8')
    assert 'Ran 9 tests in ' in controls_text and controls_text.endswith('\nOK\n')
    assert len([line for line in controls_text.splitlines() if line.startswith('test_') and line.endswith(' ... ok')]) == 9
    assert not OUTPUT.exists() and not OUTPUT.is_symlink()
    OUTPUT.mkdir(mode=0o700)
    archive_path = OUTPUT / 'complete-actual-author-evidence.tar.xz'
    original_stamps = {}
    with archive_path.open('xb') as target:
        with lzma.LZMAFile(target, 'wb', preset=6) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                for name in sorted(expected):
                    raw, st = read_file(EVIDENCE / name)
                    row = expected[name]
                    assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
                    assert stat.S_IMODE(st.st_mode) == row['mode']
                    original_stamps[name] = stamp(st)
                    info = tarfile.TarInfo(name)
                    info.size, info.mode = len(raw), row['mode']
                    info.uid = info.gid = info.mtime = 0
                    archive.addfile(info, io.BytesIO(raw))
        target.flush()
        os.fsync(target.fileno())
    seen = set()
    with lzma.open(archive_path, 'rb') as decoded:
        with tarfile.open(fileobj=decoded, mode='r|') as archive:
            for member in archive:
                assert member.isfile() and member.name not in seen and member.name in expected
                seen.add(member.name)
                raw = archive.extractfile(member).read()
                row = expected[member.name]
                assert member.mode == row['mode'] and pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
        while decoded.read(1048576):
            pass
    assert seen == set(expected) and namespace() == set(expected)
    for name, old in original_stamps.items():
        assert stamp((EVIDENCE / name).lstat()) == old
    archive_raw, _ = read_file(archive_path, maximum=64 << 20)
    result = {'schema': 'hepta.fixed-write.actual-author-complete-data-custody.v2',
              'passed': True, 'source_author_job': '1a241ca7e9a-e37d-a695',
              'archive': {'path': str(archive_path), **pin(archive_raw)},
              'original_index': pin(index_raw), 'original_report': pin(original_report_raw),
              'original_evidence_files': EXPECTED_FILES, 'archive_files_including_index': len(seen),
              'original_evidence_bytes': EXPECTED_BYTES, 'archive_raw_bytes': EXPECTED_BYTES + INDEX_BYTES,
              'all_original_full_bytes_and_modes_checked_before_archive': True,
              'archive_all_full_bytes_and_modes_independently_read_back': True,
              'original_file_stamps_and_namespace_unchanged': True,
              'source_controls_raw': pin(controls_raw), 'source_control_methods': 9,
              'owners': owners, 'source_author_wrapper_pid_1996237_present_at_readback': Path('/proc/1996237').exists(),
              'source_or_artifact_code_executed': False, 'native_gate_reexecuted': False,
              'whole_cold_qualified': False, 'installed_package_qualified': False,
              'elapsed_ns': time.monotonic_ns() - start}
    report_raw = (json.dumps(result, indent=2, sort_keys=True) + '\n').encode()
    with (OUTPUT / 'report.json').open('xb') as out:
        out.write(report_raw)
        out.flush()
        os.fsync(out.fileno())
    assert read_file(OUTPUT / 'report.json')[0] == report_raw
    print(json.dumps({'passed': True, 'archive': result['archive'], 'report': pin(report_raw),
                      'members': len(seen), 'elapsed_ns': result['elapsed_ns'],
                      'native_gate_reexecuted': False}), flush=True)


if __name__ == '__main__':
    main()
