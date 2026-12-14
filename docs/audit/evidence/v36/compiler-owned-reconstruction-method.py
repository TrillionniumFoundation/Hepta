"""One pure-Source reconstruction observation; no native qualification."""
from __future__ import annotations
import ctypes
import mmap
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

ROOT = Path('/tmp/hia-compiler-owned3-a6095/projection/source')
EXPECTED = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
events = {key: 0 for key in ('subprocess.Popen', 'os.system', 'os.posix_spawn',
    'socket.__new__', 'ctypes.dlopen', 'ctypes.dlsym', 'mmap.__new__')}
def audit(event, args):
    if event in events:
        events[event] += 1
        raise RuntimeError('native/process/network effect forbidden in Source observation')
sys.addaudithook(audit)
raw = (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
assert len(raw) == 466227 and sha256(raw).hexdigest() == EXPECTED
sys.path.insert(0, str(ROOT))
start = time.monotonic()
from tools.hia_compiler_resource_workspace_v2 import compiler_resource_workspace
from hepta.hia_program_tools import bounded_json_wire
imports_done = time.monotonic()
workspace, provenance = compiler_resource_workspace(entry='f0')
workspace_done = time.monotonic()
workspace_raw = bounded_json_wire(workspace, 8 << 20)
provenance_raw = bounded_json_wire(provenance, 2 << 20)
serialized = time.monotonic()
assert provenance['compiler_source_sha256'] == EXPECTED
assert (provenance['functions'], provenance['blocks'], provenance['operations']) == (125, 1470, 8136)
assert sha256(workspace_raw).hexdigest() == provenance['workspace_sha256']
assert (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes() == raw
print(json.dumps({'schema': 'hepta.audit.compiler-owned-reconstruction-source-timing.v1',
    'python': sys.version, 'status': 'SOURCE_RECONSTRUCTION_COMPLETED',
    'native_execution': False, 'adapter_execution': False,
    'target_two_second_qualification': False,
    'source_sha256': EXPECTED, 'source_bytes': len(raw),
    'imports_seconds': imports_done-start,
    'workspace_reconstruction_seconds': workspace_done-imports_done,
    'canonical_serialization_seconds': serialized-workspace_done,
    'total_observed_seconds': serialized-start,
    'workspace': {'bytes': len(workspace_raw), 'sha256': sha256(workspace_raw).hexdigest()},
    'provenance': {'bytes': len(provenance_raw), 'sha256': sha256(provenance_raw).hexdigest()},
    'forbidden_audit_counts': events,
    'scope': 'One required pure-Source adapter subset only, not full preflight, allocation, target or final readback timing'}, sort_keys=True), flush=True)
