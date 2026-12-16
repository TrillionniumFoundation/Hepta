"""Observe the new normal catalog writer/check and eight source-data controls.

This observer calls no native component, target, workflow, preseed or installed
entry. Every restored source file is captured before and after. Only the two
catalogs may change bytes; their complete actual outputs are retained.
"""
from pathlib import Path
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'source'
OUT = HERE / 'source-attempt001'
CATALOGS = ('docs/HIA_NATIVE_SOURCE_AUTHORITY.json', 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def identity(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns]

def capture(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or path.is_symlink():
        raise ValueError('source is not a private regular file: ' + str(path))
    with path.open('rb') as stream:
        if identity(os.fstat(stream.fileno())) != identity(before):
            raise ValueError('source descriptor changed: ' + str(path))
        raw = stream.read()
        after = os.fstat(stream.fileno())
    if identity(before) != identity(after) or identity(before) != identity(path.lstat()):
        raise ValueError('source changed during complete read: ' + str(path))
    return {'pin': pin(raw), 'physical': identity(before)}

def files():
    return {p.relative_to(ROOT).as_posix(): capture(p) for p in sorted(ROOT.rglob('*')) if p.is_file()}

def write(name, value):
    (OUT / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')

def child_code(action):
    common = ('import sys,runpy,unittest; from unittest.mock import patch; '
              'sys.path.insert(0,' + repr(str(ROOT)) + '); '
              'from hepta.hia_json_decode_native import NativeHiaJsonImage; '
              'guard=patch.object(NativeHiaJsonImage,"__init__",side_effect=AssertionError("data control attempted native mapping")); '
              'blocked=guard.start(); ')
    if action == 'controls':
        suffix = ('suite=unittest.defaultTestLoader.loadTestsFromName('
                  '"tests.test_hia_native_budgeted_core_pipeline_package_domain.NativeBudgetedCorePipelinePackageDomainDataTests"); '
                  'assert suite.countTestCases()==8; '
                  'result=unittest.TextTestRunner(verbosity=2).run(suite); '
                  'assert result.testsRun==8 and not result.skipped; '
                  'assert blocked.call_count==0; guard.stop(); '
                  'sys.exit(0 if result.wasSuccessful() else 1)')
    else:
        suffix = ('sys.argv=["tools.hia_native_budgeted_core_pipeline_native_profile"]+'
                  + repr(['--check'] if action == 'check' else []) + '; '
                  'runpy.run_module("tools.hia_native_budgeted_core_pipeline_native_profile",run_name="__main__"); '
                  'assert blocked.call_count==0; guard.stop()')
    return common + suffix

def main():
    OUT.mkdir(mode=0o700, exist_ok=False)
    result = {'schema': 'hepta.audit.native-budgeted-normal-catalog-observation.v1',
              'status': 'FAIL', 'calls': [], 'native_calls': 0, 'full_package_controls_run': False,
              'normal_prepare_run': False, 'cold_qualified': False}
    started = time.monotonic_ns()
    before = files()
    write('BEFORE.json', before)
    for name in CATALOGS:
        (OUT / ('before-' + Path(name).name)).write_bytes((ROOT / name).read_bytes())
    try:
        environment = {k: v for k, v in os.environ.items()
                       if k not in ('PYTHONPATH', 'PYTHONHOME') and not k.startswith('HEPTA_HIA_')}
        environment['PYTHONDONTWRITEBYTECODE'] = '1'
        for action in ('generate', 'check', 'controls'):
            command = [sys.executable, '-I', '-S', '-B', '-c', child_code(action)]
            begin = time.monotonic_ns()
            process = subprocess.run(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            (OUT / (action + '.stdout')).write_bytes(process.stdout)
            (OUT / (action + '.stderr')).write_bytes(process.stderr)
            result['calls'].append({'label': action, 'argv': command, 'returncode': process.returncode,
                                    'elapsed_ns': time.monotonic_ns() - begin, 'timeout_seconds': 30,
                                    'stdout': pin(process.stdout), 'stderr': pin(process.stderr)})
            write('RESULT.json', result)
            if process.returncode:
                raise ValueError(action + ' returned ' + str(process.returncode))
        result['status'] = 'PASS'
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        after = files()
        write('AFTER.json', after)
        changed = sorted(n for n in before if n in after and before[n] != after[n])
        result['changed_paths'] = changed
        result['source_file_count'] = len(before)
        if set(before) != set(after) or set(changed) != set(CATALOGS):
            result['status'] = 'FAIL'
            result['postflight_error'] = 'source changes exceed exactly two normal catalogs'
        for name in CATALOGS:
            raw = (ROOT / name).read_bytes()
            (OUT / ('after-' + Path(name).name)).write_bytes(raw)
        result['wall_elapsed_ns'] = time.monotonic_ns() - started
        write('RESULT.json', result)
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'PASS' else 1

if __name__ == '__main__':
    raise SystemExit(main())
