"""Observe the unchanged source unittest entry while refusing nested execution."""
import json
from pathlib import Path
import runpy
import sys

root = Path(sys.argv[1]).resolve(strict=True)
audit_path = Path(sys.argv[2]).resolve()
selectors = sys.argv[3:]
blocked = []
source_opens = set()

def audit(event, args):
    if event in {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn',
                 'os.fork', 'os.forkpty', 'ctypes.dlopen', 'ctypes.dlsym',
                 'socket.__new__'}:
        blocked.append(event)
        raise RuntimeError('Source-only test attempted nested execution: ' + event)
    if event == 'open' and isinstance(args[0], (str, bytes)):
        path = Path(args[0]).absolute()
        if path.is_relative_to(root):
            source_opens.add(str(path.relative_to(root)))
            if args[2] & (1 | 2 | 64 | 512 | 1024):
                blocked.append('source-write')
                raise RuntimeError('Source-only test attempted an input write')

sys.addaudithook(audit)
sys.path.insert(0, str(root))
sys.argv = [str(root / 'tools/run_hia_unittest_gate.py'), *selectors]
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    audit_path.write_text(json.dumps({'blocked_events': blocked,
        'opened_source_paths': sorted(source_opens),
        'native_or_subprocess_execution_requested': bool(blocked)},
        indent=2, sort_keys=True) + '\n')
