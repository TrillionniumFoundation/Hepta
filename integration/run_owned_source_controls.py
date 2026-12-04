"""Run source controls with the unchanged original process owner and full custody."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
import zipfile

CONTROLS = Path(__file__).resolve().parent
BASE = CONTROLS.parent
SOURCE = BASE / 'f29-candidate'
REFERENCE = BASE / 'f28-source'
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
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and path.resolve() == path, str(path)
        raw = path.read_bytes()
        after = path.lstat()
        a = {key: str(getattr(before, key)) for key in FIELDS}
        b = {key: str(getattr(after, key)) for key in FIELDS}
        assert a == b and pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}, str(path)
        assert stat.S_IMODE(after.st_mode) == (int(row['mode'], 8) & 0o777), str(path)
        result.append({'path': row['path'], 'pin': pin(raw), 'stamp': b})
    return result


def save(name, value, compress=False):
    raw = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    stored = gzip.compress(raw, mtime=0) if compress else raw
    path = OUTPUT / (name + ('.gz' if compress else ''))
    with path.open('xb') as stream:
        stream.write(stored)
    return {'path': path.name, 'decoded': pin(raw), 'stored': pin(stored)}


def main():
    started = time.monotonic_ns()
    OUTPUT.mkdir(mode=0o700, exist_ok=False)
    rows = json.loads((BASE / 'candidate-source-index.json').read_bytes())
    original_rows = json.loads((BASE / 'f28-full-source-inventory.json').read_bytes())
    assert len(rows) == len(original_rows) == 8603
    assert pin((SOURCE / 'tools/hia_selfhost_process_owner.py').read_bytes())['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a'
    source_before = snapshot(SOURCE, rows)
    reference_before = snapshot(REFERENCE, original_rows)
    control_files = sorted(path for path in CONTROLS.rglob('*') if path.is_file())
    controls_before = {path.relative_to(CONTROLS).as_posix(): {
        'pin': pin(path.read_bytes()), 'stamp': {key: str(getattr(path.lstat(), key)) for key in FIELDS}}
        for path in control_files}
    report = {'schema': 'hepta.f29.source-history.actual-controls.v1', 'status': 'INCOMPLETE',
              'source_parent': '0054e4851ddaffe4cb8caa10de25a886d4f8bcb7',
              'python': {'executable': sys.executable, 'version': sys.version, 'base_prefix': sys.base_prefix},
              'source_files': len(rows), 'original_test_files_modified': False,
              'qualification_seconds_per_group': 60, 'cleanup_seconds_per_group': 3,
              'source_before': save('source-before.json', source_before, True),
              'reference_before': save('reference-before.json', reference_before, True),
              'controls_before': save('controls-before.json', controls_before),
              'whole_derivation_gate_qualified': False, 'native_executed': False,
              'performance_benefit_claimed': False, 'groups': []}
    sys.path.insert(0, str(SOURCE))
    from tools.hia_selfhost_process_owner import run_owned
    env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'}
    try:
        for group in ('original-derivation', 'original-history', 'new-comparison-binding'):
            command = [sys.executable, '-I', '-B', str(CONTROLS / 'run_source_tests.py'), group]
            stage = time.monotonic_ns()
            owner = run_owned(command, cwd=str(SOURCE), env=env,
                stdout_path=OUTPUT / (group + '.stdout'), stderr_path=OUTPUT / (group + '.stderr'),
                receipt_path=OUTPUT / (group + '.owner.json'), qualification_seconds=60, cleanup_seconds=3)
            cleanup = owner['cleanup']
            confirmed = bool(cleanup.get('complete') and cleanup.get('observed_echild')
                and cleanup.get('leader_reaped') and cleanup.get('remaining_direct_children') == []
                and not cleanup.get('deadline_exceeded') and cleanup.get('errors') == []
                and cleanup.get('elapsed_ns', 3_000_000_001) <= 3_000_000_000)
            result = {'group': group, 'elapsed_ns': str(time.monotonic_ns() - stage), 'owner': owner,
                      'cleanup_confirmed': confirmed,
                      'stdout': pin((OUTPUT / (group + '.stdout')).read_bytes()),
                      'stderr': pin((OUTPUT / (group + '.stderr')).read_bytes())}
            summary_path = OUTPUT / (group + '.summary.json')
            if summary_path.exists():
                result['summary'] = json.loads(summary_path.read_bytes())
            result['passed'] = bool(confirmed and owner['status'] == 'OWNED_PROCESS_COMPLETED'
                and result.get('summary', {}).get('was_successful') is True
                and not result['summary']['skipped']
                and result['summary']['tests_run'] == len(result['summary']['planned_test_ids']))
            report['groups'].append(result)
            print(json.dumps({'group': group, 'passed': result['passed'], 'owner_status': owner['status'],
                              'elapsed_ns': result['elapsed_ns'], 'cleanup_confirmed': confirmed,
                              'tests_run': result.get('summary', {}).get('tests_run')}, sort_keys=True), flush=True)
    finally:
        source_after = snapshot(SOURCE, rows)
        reference_after = snapshot(REFERENCE, original_rows)
        controls_after = {path.relative_to(CONTROLS).as_posix(): {
            'pin': pin(path.read_bytes()), 'stamp': {key: str(getattr(path.lstat(), key)) for key in FIELDS}}
            for path in control_files}
        report['source_after'] = save('source-after.json', source_after, True)
        report['reference_after'] = save('reference-after.json', reference_after, True)
        report['controls_after'] = save('controls-after.json', controls_after)
        report['candidate_all_full_bytes_and_nine_stamps_equal'] = source_before == source_after
        report['reference_all_full_bytes_and_nine_stamps_equal'] = reference_before == reference_after
        report['controls_all_full_bytes_and_nine_stamps_equal'] = controls_before == controls_after
        report['elapsed_ns'] = str(time.monotonic_ns() - started)
        stable = all(report[name] for name in ('candidate_all_full_bytes_and_nine_stamps_equal',
            'reference_all_full_bytes_and_nine_stamps_equal', 'controls_all_full_bytes_and_nine_stamps_equal'))
        report['status'] = ('PASS_SOURCE_CONTROLS' if stable and len(report['groups']) == 3
                            and all(row['passed'] for row in report['groups']) else 'SOURCE_CONTROLS_FAILED')
        save('report.json', report)
        packet = BASE / 'actual-source-controls-v1.zip'
        with zipfile.ZipFile(packet, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(OUTPUT.iterdir()):
                archive.write(path, 'actual/' + path.name)
            for path in control_files:
                archive.write(path, 'controls/' + path.relative_to(CONTROLS).as_posix())
            for name in ('candidate-source-index.json', 'candidate-preparation.json',
                         'f28-full-source-inventory.json', 'prepare-result-v2.json'):
                archive.write(BASE / name, 'preparation/' + name)
        print(json.dumps({'status': report['status'], 'report': pin((OUTPUT / 'report.json').read_bytes()),
                          'packet': {'path': str(packet), **pin(packet.read_bytes())},
                          'elapsed_ns': report['elapsed_ns'], 'source_files': len(rows),
                          'candidate_stable': report['candidate_all_full_bytes_and_nine_stamps_equal'],
                          'reference_stable': report['reference_all_full_bytes_and_nine_stamps_equal'],
                          'controls_stable': report['controls_all_full_bytes_and_nine_stamps_equal']}, sort_keys=True), flush=True)
    assert report['status'] == 'PASS_SOURCE_CONTROLS'


if __name__ == '__main__':
    main()
