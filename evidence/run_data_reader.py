"""Own one data-only read; preserve original test budgets and failure artifacts."""
from pathlib import Path
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
ARCHIVE = Path('/tmp/hia-current-original-failures-a0c846c577cc/f26-service-bootstrap-runtime-source-original.zip')
READER = ROOT / 'read_original_failure.py'
OUTPUT = ROOT / 'actual-data-read-v1'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def save(path, value):
    with path.open('x') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2) + '\n')


def snapshot():
    output = {}
    for path in sorted([READER, Path(__file__).resolve(), *ROOT.joinpath('source').rglob('*.py')]):
        before = path.lstat()
        assert stat.S_ISREG(before.st_mode)
        raw = path.read_bytes()
        after = path.lstat()
        assert all(getattr(before, key) == getattr(after, key) for key in FIELDS)
        output[str(path.relative_to(ROOT))] = {**pin(raw), 'stamp': {key: str(getattr(after, key)) for key in FIELDS}}
    return output


def main():
    OUTPUT.mkdir(mode=0o700, exist_ok=False)
    before = snapshot()
    save(OUTPUT / 'source-before.json', before)
    assert pin(READER.read_bytes())['git_blob'] == 'db7f9e013af6bd74b23ca3a7b8fc0d79266bf713'
    argv = [sys.executable, '-I', '-B', str(READER), str(ARCHIVE), str(OUTPUT / 'read')]
    start = time.monotonic_ns()
    timed_out = False
    cleanup_start = None
    child = subprocess.Popen(argv, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True)
    start_ticks = (Path('/proc') / str(child.pid) / 'stat').read_text().rsplit(')', 1)[1].split()[19]
    save(OUTPUT / 'start.json', {'argv': argv, 'pid': child.pid, 'pid_starttime_ticks': start_ticks,
        'qualification_seconds': 300, 'cleanup_seconds': 3, 'monotonic_ns': str(start),
        'data_only': True, 'original_source72_budget_unchanged': 1800})
    try:
        out, err = child.communicate(timeout=300)
    except subprocess.TimeoutExpired:
        timed_out, cleanup_start = True, time.monotonic_ns()
        os.killpg(child.pid, signal.SIGTERM)
        try:
            out, err = child.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            out, err = child.communicate(timeout=1)
    elapsed = time.monotonic_ns() - start
    try:
        os.waitpid(child.pid, os.WNOHANG)
        echild = False
    except ChildProcessError:
        echild = True
    try:
        os.killpg(child.pid, 0)
        absent = False
    except ProcessLookupError:
        absent = True
    (OUTPUT / 'reader.stdout').write_bytes(out)
    (OUTPUT / 'reader.stderr').write_bytes(err)
    after = snapshot()
    save(OUTPUT / 'source-after.json', after)
    result = {'schema': 'hepta.data-only.owned-reader.v1', 'argv': argv, 'pid': child.pid,
        'pid_starttime_ticks': start_ticks, 'returncode': child.returncode, 'timed_out': timed_out,
        'elapsed_ns': elapsed, 'qualification_seconds': 300, 'cleanup_seconds': 3,
        'cleanup_elapsed_ns': 0 if cleanup_start is None else time.monotonic_ns() - cleanup_start,
        'leader_reaped': child.poll() is not None, 'observed_echild': echild, 'process_group_absent': absent,
        'stdout': pin(out), 'stderr': pin(err), 'source_before_after_equal': before == after,
        'source_files': len(before), 'data_only': True, 'original_gate_passed': False}
    save(OUTPUT / 'owner.json', result)
    assert child.returncode == 0 and not timed_out and echild and absent and err == b'' and before == after
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
