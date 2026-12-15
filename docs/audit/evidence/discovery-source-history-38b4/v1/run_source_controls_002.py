"""Run actual current-history source/data controls with complete physical reads."""
from pathlib import Path
from hashlib import sha1, sha256
import json
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'source'
OUT = BASE / 'observations/source-controls-002'
OUT.mkdir(exist_ok=False)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def snapshot():
    rows = {}
    for path in sorted(ROOT.rglob('*')):
        if path.is_file():
            st = path.stat()
            rows[path.relative_to(ROOT).as_posix()] = {**pin(path.read_bytes()),
                'inode': str(st.st_ino), 'mtime_ns': str(st.st_mtime_ns),
                'ctime_ns': str(st.st_ctime_ns), 'mode': st.st_mode}
    return rows


child = '''
from pathlib import Path
import json,sys,unittest
root=Path(sys.argv[1]);out=Path(sys.argv[2]);sys.path.insert(0,str(root))
from tests import test_hia_cli_build_profiles_history as module
assert Path(module.__file__).resolve()==root/'tests/test_hia_cli_build_profiles_history.py'
suite=unittest.defaultTestLoader.loadTestsFromModule(module)
ids=[test.id() for group in suite for test in group]
result=unittest.TextTestRunner(verbosity=2).run(suite)
report={'loaded_ids':ids,'tests_run':result.testsRun,'errors':[(t.id(),v) for t,v in result.errors],
 'failures':[(t.id(),v) for t,v in result.failures],'skipped':[(t.id(),v) for t,v in result.skipped],
 'expected_failures':[(t.id(),v) for t,v in result.expectedFailures],
 'unexpected_successes':[t.id() for t in result.unexpectedSuccesses]}
report['passed']=result.wasSuccessful() and result.testsRun==len(ids)==10 and not any(report[k] for k in ('errors','failures','skipped','expected_failures','unexpected_successes'))
(out/'TESTS.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\\n')
raise SystemExit(0 if report['passed'] else 1)
'''
before = snapshot()
started = time.monotonic_ns()
report = {'schema': 'hepta.audit.discovery-build-profiles-history-source-controls.v1',
    'subject': 'Current source/data draft; not frozen or native-qualified',
    'native_product_executed': False, 'timeout_seconds': 60, 'before': before}
try:
    argv = [sys.executable, '-I', '-S', '-B', '-c', child, str(ROOT), str(OUT)]
    report['argv'] = argv
    result = subprocess.run(argv, cwd=ROOT, env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'},
                            capture_output=True, timeout=60)
    (OUT / 'stdout').write_bytes(result.stdout)
    (OUT / 'stderr').write_bytes(result.stderr)
    report['returncode'] = result.returncode
except BaseException as error:
    report['exception'] = {'type': type(error).__name__, 'message': str(error)}
finally:
    report['elapsed_ns'] = time.monotonic_ns() - started
    report['after'] = snapshot()
    report['source_unchanged'] = report['after'] == before
    report['passed'] = report.get('returncode') == 0 and report['source_unchanged']
    data = (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()
    (OUT / 'RESULT.json').write_bytes(data)
print(json.dumps({k: report[k] for k in ('passed', 'elapsed_ns', 'source_unchanged')}) + '\n' + str(OUT))
raise SystemExit(0 if report['passed'] else 1)
