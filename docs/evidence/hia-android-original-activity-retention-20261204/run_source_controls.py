"""Finite local source controls and read-only original stdout reconciliation."""
import ctypes
from hashlib import sha256, sha1
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source'
OUTPUT = ROOT / 'source-controls-v1'
OUTPUT.mkdir(mode=0o700)
PATHS = ['tools/hia_android_aarch64_bridge.py', 'tools/hia_android_lan_client.py',
         'tools/hia_android_aarch64_device_receipts.py', 'tools/qualify_hia_android_aarch64_device.py',
         'tests/test_hia_android_aarch64_device.py', 'examples/hia_android_aarch64/DEVICE_SOURCE_PINS.json',
         'tests/fixtures/hia_android_aarch64/original-builds-a0fc.zip',
         'tests/fixtures/hia_android_aarch64/original-linux-7c8.zip']
FIELDS = ['st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns']


def pin(data):
    return {'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def source_rows():
    result = {}
    for name in PATHS:
        p = SOURCE / name; first = p.stat(); b = p.read_bytes(); last = p.stat()
        assert all(getattr(first, k) == getattr(last, k) for k in FIELDS)
        result[name] = {**pin(b), 'git_blob': sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest(),
                        'physical': {k: getattr(first, k) for k in FIELDS}}
    return result


before = source_rows()
assert ctypes.CDLL(None).prctl(36, 1, 0, 0, 0) == 0
code = "import sys,unittest;sys.path.insert(0,'.');s=unittest.defaultTestLoader.loadTestsFromName('tests.test_hia_android_aarch64_device');r=unittest.TextTestRunner(verbosity=2).run(s);print('TEST_COUNTS',r.testsRun,len(r.failures),len(r.errors),len(r.skipped));raise SystemExit(not r.wasSuccessful())"
argv = [sys.executable, '-I', '-B', '-c', code]
started = time.monotonic_ns(); deadline = started + 60000000000
intent = {'argv': argv, 'qualification_ns': 60000000000, 'cleanup_ns': 3000000000,
          'started_ns': started, 'deadline_ns': deadline, 'native_dispatch': False, 'device_dispatch': False}
(OUTPUT / 'INTENT.json').write_text(json.dumps(intent, sort_keys=True) + '\n')


def limits():
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


timed_out = False
with (OUTPUT / 'stdout').open('xb') as out, (OUTPUT / 'stderr').open('xb') as err:
    proc = subprocess.Popen(argv, cwd=SOURCE, stdout=out, stderr=err, start_new_session=True, preexec_fn=limits)
    try:
        proc.wait(timeout=max(0, (deadline - time.monotonic_ns()) / 1e9))
    except subprocess.TimeoutExpired:
        timed_out = True; cleanup_deadline = time.monotonic_ns() + 3000000000
        try:os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:pass
        proc.wait(timeout=max(0, (cleanup_deadline - time.monotonic_ns()) / 1e9))
ended = time.monotonic_ns()
try:
    os.waitpid(-1, os.WNOHANG); echild = False
except ChildProcessError:
    echild = True
try:
    os.killpg(proc.pid, 0); group_empty = False
except ProcessLookupError:
    group_empty = True
sys.path.insert(0, str(SOURCE))
from tools import hia_android_aarch64_device_receipts as reader
fixtures = SOURCE / 'tests/fixtures/hia_android_aarch64'
built = reader.build_inputs((fixtures / 'original-builds-a0fc.zip').read_bytes(),
                           (fixtures / 'original-linux-7c8.zip').read_bytes())
original = (ROOT / 'private-originals/finite.stdout').read_bytes()
checked = reader.native_records(original, built['image'], byte_value=0, size=0, finite=True)
after = source_rows()
record = {'schema': 'hepta.android.activity-retention-source-controls.v1', 'intent': intent,
          'returncode': proc.returncode, 'timed_out': timed_out, 'echild': echild, 'group_empty': group_empty,
          'ended_ns': ended, 'elapsed_ns': ended - started, 'source_before': before, 'source_after': after,
          'source_unchanged': before == after, 'stdout': pin((OUTPUT / 'stdout').read_bytes()),
          'stderr': pin((OUTPUT / 'stderr').read_bytes()), 'new_device_or_native_dispatch': 0,
          'original_stdout_readback': {'stdout': pin(original), 'loaded': checked['complete_loaded_bytes'],
             'observations': checked['original_finite_observations'], 'original_owner': checked['owner'],
             'original_whole_gate_remains': 'FAILED', 'current_lan_gate_qualified': False}}
record['passed'] = proc.returncode == 0 and not timed_out and echild and group_empty and before == after
(OUTPUT / 'RESULT.json').write_text(json.dumps(record, sort_keys=True, separators=(',', ':')) + '\n')
print(json.dumps({'passed': record['passed'], 'elapsed_ns': ended - started, 'result': pin((OUTPUT / 'RESULT.json').read_bytes()),
                  'stdout': record['stdout'], 'stderr': record['stderr']}))
raise SystemExit(not record['passed'])
