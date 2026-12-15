"""Run the composed source controls under an external bounded observer."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source-composed'
OUT = ROOT / 'source-controls-002'
OUT.mkdir(exist_ok=False)

def snapshot():
    rows = {}
    for path in sorted(SOURCE.rglob('*')):
        if path.is_file():
            raw = path.read_bytes()
            st = path.stat()
            rows[path.relative_to(SOURCE).as_posix()] = {
                'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                'inode': str(st.st_ino), 'mtime_ns': str(st.st_mtime_ns),
                'ctime_ns': str(st.st_ctime_ns), 'mode': str(st.st_mode)}
    return rows

before = snapshot()
names = [
    'tests.test_hia_build_profiles',
    'tests.test_hia_macro_strong_control',
    'tests.test_hia_agent_assembly.CliSourceInputTests.test_input_selection_preserves_selected_verifier_and_core_api',
    'tests.test_hia_agent_assembly.CliSourceInputTests.test_invalid_explicit_source_never_falls_back_or_publishes',
]
code = ('import sys,unittest;sys.path.insert(0,' + repr(str(SOURCE)) + ');'
        'suite=unittest.defaultTestLoader.loadTestsFromNames(' + repr(names) + ');'
        'result=unittest.TextTestRunner(verbosity=2).run(suite);'
        'raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)')
argv = [sys.executable, '-I', '-S', '-B', '-c', code]
env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}
report = {'schema': 'hepta.composed-source-controls.v1', 'names': names,
          'argv': argv, 'cwd': str(SOURCE), 'environment': env,
          'timeout_seconds': 60, 'before': before, 'native_product_qualification': False,
          'cold_run': False, 'installation_run': False, 'scope': 'all five composed discovery methods, all fifteen strong ordinary controls, two original native intake source methods', 'full_73_method_gate_remains_failed': True, 'native_arithmetic_owner_gate_pending': True}
start = time.monotonic_ns()
try:
    result = subprocess.run(argv, cwd=SOURCE, env=env, capture_output=True, timeout=60)
    report['returncode'] = result.returncode
    (OUT / 'stdout').write_bytes(result.stdout)
    (OUT / 'stderr').write_bytes(result.stderr)
except BaseException as exc:
    report['exception'] = {'type': type(exc).__name__, 'message': str(exc)}
finally:
    report['elapsed_ns'] = str(time.monotonic_ns() - start)
    report['after'] = snapshot()
    report['source_unchanged'] = report['before'] == report['after']
    report['passed'] = report.get('returncode') == 0 and report['source_unchanged']
    (OUT / 'RESULT.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({key: report[key] for key in ('passed', 'source_unchanged', 'elapsed_ns')}))
raise SystemExit(0 if report['passed'] else 1)
