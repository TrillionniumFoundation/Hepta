"""Observe one bounded standard-library source/data control process."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data-controls-001'
FILES = [ROOT / 'candidate/tools/hia_build_profile_package_relation.py',
         ROOT / 'candidate/tests/test_hia_build_profile_package_relation.py',
         ROOT / 'old-history.json.gz', ROOT / 'DATA_INPUTS.json', Path(__file__)]
FILES += sorted(path for path in (ROOT / 'inputs').rglob('*') if path.is_file())


def observe(path):
    first = path.stat()
    raw = path.read_bytes()
    last = path.stat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
              'st_size', 'st_mtime_ns', 'st_ctime_ns')
    a = {k: getattr(first, k) for k in fields}
    b = {k: getattr(last, k) for k in fields}
    if a != b:
        raise ValueError('source changed during full read: ' + str(path))
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
            'physical': a}


def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    names = {str(p.relative_to(ROOT)): p for p in FILES}
    before = {name: observe(path) for name, path in names.items()}
    (OUT / 'SOURCE_BEFORE.json').write_text(json.dumps(before, indent=2, sort_keys=True) + '\n')
    payload = (
        'import sys,unittest\n'
        'sys.path.insert(0,' + repr(str(ROOT / 'candidate')) + ')\n'
        'suite=unittest.defaultTestLoader.discover(' + repr(str(ROOT / 'candidate/tests'))
        + ',pattern="test_hia_build_profile_package_relation.py")\n'
        'result=unittest.TextTestRunner(verbosity=2).run(suite)\n'
        'raise SystemExit(0 if result.wasSuccessful() and result.testsRun==9 and not result.skipped else 1)\n'
    )
    (OUT / 'INPUT.py').write_text(payload)
    argv = [sys.executable, '-I', '-S', '-B', '-c', payload]
    record = {'schema': 'hepta.package-relation.data-controls-attempt.v1',
              'status': 'FAIL', 'budget_seconds': 60, 'argv': argv,
              'expected_methods': 9, 'native_vm_or_worker_executed': False,
              'python': {'version': platform.python_version(), 'executable': str(Path(sys.executable).resolve()),
                         'binary': observe(Path(sys.executable).resolve())},
              'source_capture_scope': 'Data-only inputs and two candidate Python files; no loaded-code attestation.'}
    started = time.monotonic()
    error = None
    stdout, stderr = b'', b''
    try:
        completed = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=60, cwd=ROOT, env={'HIA_PACKAGE_RELATION_DATA': str(ROOT), 'LC_ALL': 'C'})
        stdout, stderr = completed.stdout, completed.stderr
        record['returncode'] = completed.returncode
        if completed.returncode != 0:
            raise ValueError('source/data controls did not all pass')
    except subprocess.TimeoutExpired as exc:
        stdout, stderr = exc.stdout or b'', exc.stderr or b''
        record['timeout'] = True
        error = traceback.format_exc()
    except BaseException:
        error = traceback.format_exc()
    finally:
        (OUT / 'stdout').write_bytes(stdout)
        (OUT / 'stderr').write_bytes(stderr)
        record['elapsed_seconds'] = time.monotonic() - started
        record['original_error'] = error
        after, failures = {}, {}
        for name, path in names.items():
            try:
                after[name] = observe(path)
                if after[name] != before[name]:
                    failures[name] = 'complete bytes or physical identity changed'
            except BaseException:
                failures[name] = traceback.format_exc()
        (OUT / 'SOURCE_AFTER.json').write_text(json.dumps(after, indent=2, sort_keys=True) + '\n')
        record['source_before_after_equal'] = not failures
        record['source_observation_failures'] = failures
        record['source_count'] = len(names)
        record['status'] = 'DATA_CONTROLS_PASS' if error is None and not failures else 'FAIL'
        (OUT / 'RESULT.json').write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': record['status'], 'returncode': record.get('returncode'),
                      'elapsed_seconds': record['elapsed_seconds'], 'source_count': len(names),
                      'source_before_after_equal': record['source_before_after_equal']}))
    return 0 if record['status'] == 'DATA_CONTROLS_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
