"""Run only the data authoring controls under the original bounded owner."""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'source'
OWNER = ROOT / 'tools/hia_selfhost_process_owner.py'
assert sha256(OWNER.read_bytes()).hexdigest() == '36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
mode, = sys.argv[1:]
assert mode in ('baseline', 'candidate')
out = BASE / 'source-controls-v1' / mode
out.mkdir(parents=True, exist_ok=False)
selector = 'tests.test_hia_core_static_policy.StaticCorePolicyTests'
if mode == 'baseline':
    selector += '.test_current_complete_rows_match_native_policy'
spec = importlib.util.spec_from_file_location('original_process_owner', OWNER)
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)

def snapshot():
    return {p.relative_to(ROOT).as_posix(): {'bytes': p.stat().st_size,
            'sha256': sha256(p.read_bytes()).hexdigest()}
            for p in sorted(ROOT.rglob('*')) if p.is_file()}

before = snapshot()
result = owner.run_owned([sys.executable, '-B', '-S', '-m', 'unittest', '-v', selector],
    cwd=ROOT, env={'PATH': '/usr/bin:/bin', 'HOME': str(out), 'LANG': 'C.UTF-8',
                   'LC_ALL': 'C.UTF-8', 'TZ': 'UTC', 'PYTHONDONTWRITEBYTECODE': '1'},
    stdout_path=out / 'test.stdout', stderr_path=out / 'test.stderr',
    receipt_path=out / 'owner.json', qualification_seconds=60, cleanup_seconds=3)
after = snapshot()
report = {'schema': 'hia.f26.static-row.source-controls.v1', 'mode': mode,
          'complete_checkout': False, 'native_executed': False,
          'before': before, 'after': after, 'source_unchanged': before == after,
          'owner': result}
(out / 'result.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps({'mode': mode, 'status': result.get('status'),
                  'returncode': result.get('returncode'), 'source_unchanged': before == after}, sort_keys=True))
assert before == after
raise SystemExit(0 if (mode == 'baseline' and result.get('returncode') == 1)
                 or (mode == 'candidate' and result.get('returncode') == 0) else 1)
