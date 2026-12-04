"""Use the unchanged original 60+3 process owner and retain whole-source identity."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'source'
REFERENCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2/source')
OUTPUT = BASE / 'actual-source-controls-v1'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def snapshot(root, rows):
    result = []
    for row in rows:
        path = root / row['path']
        before = path.lstat()
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not path.is_symlink(), str(path)
        raw = path.read_bytes()
        after = path.lstat()
        a = {k: getattr(before, k) for k in FIELDS}
        b = {k: getattr(after, k) for k in FIELDS}
        assert a == b and pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}, str(path)
        assert bool(after.st_mode & stat.S_IXUSR) == (row['mode'] == '100755'), str(path)
        result.append({'path': row['path'], 'pin': pin(raw), 'stamp': b})
    return result


def save(name, obj, compress=False):
    raw = (json.dumps(obj, sort_keys=True, indent=2) + '\n').encode()
    value = gzip.compress(raw, mtime=0) if compress else raw
    path = OUTPUT / (name + ('.gz' if compress else ''))
    with path.open('xb') as stream:
        stream.write(value)
    return {'decoded': pin(raw), 'stored': pin(value), 'path': str(path)}


def main():
    OUTPUT.mkdir(mode=0o700, exist_ok=False)
    started = time.monotonic_ns()
    rows = json.loads((BASE / 'materialization/candidate-source-index.json').read_bytes())
    original_rows = json.loads((BASE / 'materialization/original-source-manifest.json').read_bytes())
    assert len(rows) == len(original_rows) == 8603
    assert pin((SOURCE / 'tools/hia_selfhost_process_owner.py').read_bytes())['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
    before = snapshot(SOURCE, rows)
    reference_before = snapshot(REFERENCE, original_rows)
    report = {'schema': 'hepta.vm.current-comparison.actual-source-controls.v1', 'status': 'INCOMPLETE',
              'python': {'executable': sys.executable, 'version': sys.version, 'base_prefix': sys.base_prefix},
              'source_files': len(rows), 'original_tests': 48, 'new_current_tests': 12,
              'qualification_seconds': 60, 'cleanup_seconds': 3,
              'source_before': save('source-before.json', before, True),
              'reference_before': save('reference-before.json', reference_before, True),
              'whole_source49_qualified': False, 'native_executed': False, 'performance_benefit_claimed': False}
    env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'}
    sys.path.insert(0, str(SOURCE))
    from tools.hia_selfhost_process_owner import run_owned
    command = [sys.executable, '-I', '-B', str(BASE / 'controls/run_tests.py')]
    try:
        stage_started = time.monotonic_ns()
        owner = run_owned(command, cwd=str(SOURCE), env=env,
                          stdout_path=OUTPUT / 'tests.stdout', stderr_path=OUTPUT / 'tests.stderr',
                          receipt_path=OUTPUT / 'tests.owner.json', qualification_seconds=60, cleanup_seconds=3)
        report['stage_elapsed_ns'] = time.monotonic_ns() - stage_started
        report['owner'] = owner
        cleanup = owner['cleanup']
        report['cleanup_confirmed'] = (cleanup.get('complete') and cleanup.get('observed_echild')
            and cleanup.get('leader_reaped') and cleanup.get('remaining_direct_children') == []
            and not cleanup.get('deadline_exceeded') and cleanup.get('errors') == []
            and cleanup.get('elapsed_ns', 3_000_000_001) <= 3_000_000_000)
        report['status'] = 'PASS_SOURCE_CONTROLS' if owner['status'] == 'OWNED_PROCESS_COMPLETED' else 'SOURCE_CONTROLS_FAILED'
        report['stdout'] = pin((OUTPUT / 'tests.stdout').read_bytes())
        report['stderr'] = pin((OUTPUT / 'tests.stderr').read_bytes())
        if (OUTPUT / 'test-summary.json').exists():
            report['test_summary'] = json.loads((OUTPUT / 'test-summary.json').read_bytes())
    finally:
        after = snapshot(SOURCE, rows)
        reference_after = snapshot(REFERENCE, original_rows)
        report['source_after'] = save('source-after.json', after, True)
        report['reference_after'] = save('reference-after.json', reference_after, True)
        report['reference_all_bytes_and_nine_stamps_equal'] = reference_before == reference_after
        changes = []
        for a, b in zip(before, after):
            assert a['path'] == b['path'] and a['pin'] == b['pin']
            changed = [name for name in FIELDS if a['stamp'][name] != b['stamp'][name]]
            if changed:
                changes.append({'path': a['path'], 'fields': changed, 'before': a['stamp'], 'after': b['stamp']})
        report['candidate_stamp_changes'] = changes
        report['candidate_all_content_equal'] = True
        report['only_declared_original_source_mutation'] = all(
            row['path'] == 'hepta/hia_program_runtime.py' and set(row['fields']) <= {'st_mtime_ns', 'st_ctime_ns'}
            for row in changes)
        report['elapsed_ns'] = time.monotonic_ns() - started
        save('report.json', report)
        print(json.dumps(report, sort_keys=True), flush=True)
    assert report['reference_all_bytes_and_nine_stamps_equal'] and report['only_declared_original_source_mutation']
    assert report['cleanup_confirmed']
    assert report['status'] == 'PASS_SOURCE_CONTROLS' and report['test_summary'] == {
        'tests_run': 60, 'failures': [], 'errors': [], 'skipped': [], 'was_successful': True}


if __name__ == '__main__':
    main()
