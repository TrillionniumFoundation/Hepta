from pathlib import Path
import hashlib
import importlib.util
import json
import os
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'hepta'
BASE = Path('/home/hia-explicit-env-source-20261204-b1359-v1/source')
OUTPUT = ROOT / 'service-config-controls-v1'
OUTPUT.mkdir(mode=0o700, exist_ok=False)
names = ('tools/generate_hia_mcp_service_config.py',
         'examples/hia_bootstrap/mcp_service_config.hepta',
         'tests/test_hia_mcp_service_environment.py',
         'tests/fixtures/hia_mcp_environment_c379/tools/generate_hia_mcp_service_config.py')
helpers = ('hepta/hia_agent_assembly.py', 'hepta/hia_program_runtime.py',
           'tools/generate_hia_worker_config_json.py', 'tools/generate_hia_json_decode.py',
           'tools/generate_hia_json_preflight.py', 'tools/generate_hia_mcp_request.py',
           'tools/hia_selfhost_process_owner.py')


def identity(path):
    before = path.lstat()
    assert path.is_file() and not path.is_symlink() and before.st_nlink == 1
    raw = path.read_bytes()
    after = path.lstat()
    stamp = lambda x: (x.st_dev, x.st_ino, x.st_mode, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
    assert stamp(before) == stamp(after) and len(raw) == before.st_size
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
            'physical': stamp(before)}


def snapshot():
    return {'candidate': {name: identity(SOURCE / name) for name in names},
            'selected_helpers': {name: identity(BASE / name) for name in helpers}}


before = snapshot()
command = ['/usr/bin/python3', '-I', '-B', str(SOURCE / 'tests/test_hia_mcp_service_environment.py'), '-v']
environment = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1',
               'HEPTA_ENVIRONMENT_CONTROL_SOURCE': str(BASE)}
intent = {'schema': 'hepta.hia.mcp-service-environment-unit-intent.v1', 'argv': command,
          'environment': environment, 'selected_sources': before,
          'qualification_seconds': 120, 'cleanup_seconds': 3,
          'whole_source_custody_claimed': False, 'native_child_or_mcp_effect': False}
(OUTPUT / 'INTENT.json').write_text(json.dumps(intent, indent=2, sort_keys=True) + '\n')
spec = importlib.util.spec_from_file_location('service_config_control_owner', BASE / 'tools/hia_selfhost_process_owner.py')
owner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = owner
spec.loader.exec_module(owner)
result = owner.run_owned(command, cwd=SOURCE, env=environment,
                         stdout_path=OUTPUT / 'stdout', stderr_path=OUTPUT / 'stderr',
                         receipt_path=OUTPUT / 'OWNER.json', qualification_seconds=120, cleanup_seconds=3)
after = snapshot()
report = {'schema': 'hepta.hia.mcp-service-environment-unit-result.v1', 'owner': result,
          'before': before, 'after': after, 'selected_sources_unchanged': before == after,
          'stdout': identity(OUTPUT / 'stdout'), 'stderr': identity(OUTPUT / 'stderr'),
          'whole_source_custody_claimed': False, 'native_child_or_mcp_effect': False}
(OUTPUT / 'RESULT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'source_unchanged': before == after, 'owner': result,
                  'stderr': (OUTPUT / 'stderr').read_text()}))
assert before == after and result['returncode'] == 0
