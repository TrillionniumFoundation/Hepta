import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import time

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1')
ROOT = BASE / 'frozen-source'
ORIGINAL = BASE / 'original-five-steps-v1'
TEMP = ORIGINAL / 'runtime'
OUT = BASE / 'store-scope-original-nine-v4'
HEAD = '11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9'
DIGEST = 'c5db702a1e240ec9891842d3d436f0a28e9c25ad43d059f42786fdb9b3ae2ffd'
RELEASE = TEMP / 'agent-store-package/reinstalled' / DIGEST
REMOVED = ('HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST', 'HEPTA_HIA_CNF_MANIFEST')

def pin(path):
    raw = path.read_bytes()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def git(*args):
    return subprocess.check_output(['/usr/bin/git', '-C', str(ROOT), *args], timeout=30).decode().strip()

assert git('rev-parse', 'HEAD') == HEAD and git('status', '--porcelain') == ''
assert (TEMP / 'agent-store-package/store.sha256').read_text().strip() == DIGEST
source_before = {name: pin(ROOT / name) for name in (
    'tests/test_hia_agent_store_runtime.py', 'hepta/hia_agent_worker.py',
    'hepta/hia_native_helpers.py', 'tools/hia_selfhost_process_owner.py')}
assert source_before['tests/test_hia_agent_store_runtime.py']['sha256'] == '2735e0e47d8da777655db5b152bead3e2e4271b181abf1fb7cfc581aa693282c'
assert source_before['hepta/hia_agent_worker.py']['sha256'] == 'd5f9f7ab7057e19c38aa263ae2acfa3494fec950f6f85299110f7522224dd172'
assert source_before['hepta/hia_native_helpers.py']['sha256'] == '747c63098d9989971e40d737d7c1ffd96caa60b6095d8dc0d1015dcbe08cfb37'
package_before = {p.name: pin(p) for p in sorted(RELEASE.iterdir())}
assert len(package_before) == 101 and sum(p['bytes'] for p in package_before.values()) == 83206275
OUT.mkdir(mode=0o700)
test_root = OUT / 'test-root'
test_root.mkdir(mode=0o700)
env = json.loads((ORIGINAL / 'request.json').read_text())['environment']
for line in (ORIGINAL / 'github-env').read_text().splitlines():
    name, value = line.split('=', 1)
    env[name] = value
selectors = {k: v for k, v in env.items() if k.startswith('HEPTA_HIA_') and k.endswith('_MANIFEST')}
assert set(selectors) == set(REMOVED)
for name in REMOVED:
    del env[name]
python = '/usr/bin/python3'
assert sys.version_info[:3] == (3, 14, 4)
assert not Path('/home/qian-qi/HeptaRuntimeTasks/hia-f18-builder-domain-a0c846c577cc-v1/package-venv-v1').exists()
command = [python, '-B', '-m', 'tests.test_hia_agent_store_runtime',
           '--executable', str(RELEASE / 'hia-agent-store'), '--module-root', str(RELEASE),
           '--initializer', str(RELEASE / 'hia-agent-store-init'),
           '--batch', str(RELEASE / 'hia-agent-batch-commit'),
           '--worker-request-manifest', str(TEMP / 'worker-request/worker-request/manifest.json'),
           '--cost-sequence', str(RELEASE / 'hia-sqlite-agent-cost-sequence'),
           '--test-root', str(test_root)]
report = {'schema': 'hepta.hia.f22.original-agent-store-selector-scope.v1',
          'source_head': HEAD, 'source_tree': git('rev-parse', 'HEAD^{tree}'),
          'installed_package_sha256': DIGEST, 'original_failure_job': '1a23fb6d127-e37d-80f6',
          'command': command, 'removed_inherited_selectors': selectors,
          'all_other_original_environment_variables_preserved': True, 'original_interpreter_path_preserved': False, 'diagnostic_python_version': sys.version,
          'original_test_source_and_assertions_unchanged': True,
          'original_worker_bundle_admission_unchanged': True,
          'original_per_call_timeouts_unchanged': True,
          'diagnostic_owner_seconds': 180, 'cleanup_seconds': 3,
          'whole_original_package_qualified': False, 'whole_worker_qualified': False,
          'source_before': source_before, 'package_before': package_before,
          'installed_file_bytes': 83206275, 'python_resolution': 'original F18 venv path no longer exists; diagnostic uses current explicit /usr/bin/python3 3.14.4; unchanged tests and installed payload, not whole original environment qualification', 'encoded_package_bytes_from_original_installer': 83210893,
          'diagnostic_precondition_correction': 'Original v1 failed before any test: installer encoded bytes had been mistaken for sum of extracted file bytes; current physical 101 regular files measured independently.'}
sys.path.insert(0, str(ROOT))
from tools.hia_selfhost_process_owner import run_owned
started = time.monotonic_ns()
result = run_owned(command, cwd=str(ROOT), env=env,
                   stdout_path=OUT / 'stdout', stderr_path=OUT / 'stderr',
                   receipt_path=OUT / 'owner.json', qualification_seconds=180, cleanup_seconds=3)
report.update(owner=result, elapsed_ns=time.monotonic_ns() - started,
              stdout=pin(OUT / 'stdout'), stderr=pin(OUT / 'stderr'),
              source_after={name: pin(ROOT / name) for name in source_before},
              package_after={p.name: pin(p) for p in sorted(RELEASE.iterdir())},
              source_head_unchanged=git('rev-parse', 'HEAD') == HEAD,
              source_git_clean=git('status', '--porcelain') == '')
report['source_and_installed_package_unchanged'] = (report['source_after'] == source_before
                                                  and report['package_after'] == package_before)
report['passed'] = (result['status'] == 'OWNED_PROCESS_COMPLETED' and result['returncode'] == 0
                    and not result['timed_out'] and result['cleanup']['complete']
                    and result['cleanup']['observed_echild']
                    and report['source_and_installed_package_unchanged'])
(OUT / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({k: v for k, v in report.items() if k in ('source_head', 'passed', 'elapsed_ns', 'stdout', 'stderr', 'source_and_installed_package_unchanged', 'whole_original_package_qualified')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['passed'] else 1)
