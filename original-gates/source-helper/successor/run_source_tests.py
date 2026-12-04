"""Bounded before/after observation of the original development-only test entry."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parent
name = sys.argv[1]
assert name in ('before', 'after')
root = BASE / name
out = BASE / (name + '-run')
out.mkdir(exist_ok=False)

def capture():
    rows = {}
    for path in sorted(root.rglob('*')):
        if not path.is_file():
            continue
        assert not path.is_symlink()
        s = path.stat()
        raw = path.read_bytes()
        rows[str(path.relative_to(root))] = {'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
            'identity': [s.st_dev, s.st_ino, s.st_mode, s.st_uid,
                         s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns]}
    return rows

before = capture()
argv = [sys.executable, '-I', '-B', str(BASE / 'source_only_entry.py'),
        str(root), str(out / 'audit.json'),
        'tests.test_hia_cold_construction_front',
        'tests.test_hia_cold_qualification_helpers']
start = time.monotonic_ns()
result = subprocess.run(argv, cwd=root, capture_output=True, timeout=60,
                        env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
elapsed = time.monotonic_ns() - start
(out / 'stdout.bin').write_bytes(result.stdout)
(out / 'stderr.bin').write_bytes(result.stderr)
after = capture()
assert before == after
audit = json.loads((out / 'audit.json').read_text())
assert not audit['blocked_events']
report = {'schema': 'hepta.source-only-original-test-observation.v1',
    'case': name, 'argv': argv, 'elapsed_ns': elapsed,
    'observer_limit_seconds': 60, 'original_workflow_step_timeout_override': None,
    'original_workflow_unchanged': True, 'returncode': result.returncode,
    'source_inputs_before': before, 'source_inputs_after': after,
    'audit': audit, 'full_streams': {label: {'bytes': len(raw),
        'sha256': hashlib.sha256(raw).hexdigest()} for label,raw in
        [('stdout.bin',result.stdout),('stderr.bin',result.stderr)]}}
(out / 'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'case':name,'returncode':result.returncode,
    'elapsed_ns':elapsed,'source_files':len(before),'all_input_bytes_and_identity_unchanged':True}))
sys.stdout.write(result.stderr.decode())
