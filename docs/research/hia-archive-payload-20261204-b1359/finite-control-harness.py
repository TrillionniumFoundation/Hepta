"""One fixed ordinary-Python source/data control episode; no native dispatch."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
OWNER = Path('/home/hia-cold-window-readback-two-workers-b1359-v2/tools/hia_selfhost_process_owner.py')
assert sha256(OWNER.read_bytes()).hexdigest() == '36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
spec = importlib.util.spec_from_file_location('original_process_owner', OWNER)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
name = sys.argv[1]
assert name in ('original-write-counter', 'finite-new-v1')
output = ROOT / 'evidence' / name
output.mkdir(mode=0o700, exist_ok=False)
paths = sorted(list((ROOT/'tools').glob('*.py')) + list((ROOT/'tests').glob('*.py'))
               + list((ROOT/'tests/fixtures').glob('*')) + [Path(__file__)])
def pins():
    return {str(path.relative_to(ROOT)): {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
            for path in paths for raw in [path.read_bytes()]}
before = pins()
(output/'SOURCE-BEFORE.json').write_text(json.dumps(before, sort_keys=True, indent=2)+'\n')
selector = 'tests.test_hia_cold_archive_payload'
env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'}
if name == 'original-write-counter':
    env['HIA_ARCHIVE_PAYLOAD_CONTROL_USE_ORIGINAL'] = '1'
    selector += '.ColdArchivePayloadTests.test_opaque_chunk_does_not_materialize_unobserved_bytes'
started = time.monotonic_ns()
result = module.run_owned(['/usr/bin/python3', '-B', '-m', 'unittest', '-v', selector],
    cwd=ROOT, env=env, stdout_path=output/'stdout', stderr_path=output/'stderr',
    receipt_path=output/'OWNER.json', qualification_seconds=60, cleanup_seconds=3)
after = pins()
report = {'schema': 'hepta.hia.cold-archive-payload-finite-controls.v1',
          'episode': name, 'started_ns': started, 'ended_ns': time.monotonic_ns(),
          'source_before': before, 'source_after': after, 'sources_unchanged': before == after,
          'owner': result, 'native_executions': 0, 'model_calls': 0,
          'cold_qualification_granted': False}
(output/'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
print(json.dumps({'episode': name, 'status': result['status'], 'returncode': result['returncode'],
                  'cleanup': result['cleanup'], 'sources_unchanged': before == after,
                  'elapsed_ns': report['ended_ns']-started}, sort_keys=True))
