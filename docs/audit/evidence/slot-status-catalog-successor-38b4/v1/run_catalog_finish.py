"""Normal JSON profile writers and existing pure catalog controls only."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
AFTER = ROOT / 'after'
OUT = ROOT / 'catalog-controls-v1'
OUT.mkdir(exist_ok=False)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def snapshot():
    return {p.relative_to(AFTER).as_posix(): pin(p.read_bytes())
            for p in AFTER.rglob('*') if p.is_file()}


helper = AFTER / 'runtime/deploy/mcp_tool_contract.py'
helper.parent.mkdir(parents=True, exist_ok=True)
helper.write_bytes((ROOT / 'before/runtime/deploy/mcp_tool_contract.py').read_bytes())
before = snapshot()
calls = []
results = {}


def call(label, repo, args):
    out = OUT / label
    out.mkdir()
    cwd = AFTER / repo
    argv = [sys.executable, '-B', *args]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(cwd))
    started = time.monotonic_ns()
    proc = subprocess.run(argv, cwd=cwd, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=30, check=False)
    elapsed = time.monotonic_ns() - started
    (out / 'stdout').write_bytes(proc.stdout)
    (out / 'stderr').write_bytes(proc.stderr)
    result = {'label': label, 'argv': argv, 'cwd': str(cwd), 'timeout_seconds': 30,
              'elapsed_ns': elapsed, 'exit_code': proc.returncode,
              'stdout': pin(proc.stdout), 'stderr': pin(proc.stderr)}
    (out / 'RESULT.json').write_text(json.dumps(result, indent=2) + '\n')
    calls.append(result)
    if proc.returncode:
        raise ValueError('pure catalog call failed: ' + label)
    return out


for profile in ('agent-extended-v1', 'native-c703-v1'):
    out = call('normal-' + profile, 'hepta', ['-m', 'tools.generate_hia_agent_native_contract',
        '--contract-profile', profile])
    outputs = {}
    for name in ('HIA_AGENT_NATIVE_TOOL_CATALOG.json', 'HIA_AGENT_NATIVE_CONTRACT_PROFILE.json',
                 'HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json'):
        raw = (AFTER / 'hepta/docs' / name).read_bytes()
        (out / name).write_bytes(raw)
        outputs[name] = pin(raw)
    expected = (ROOT / 'catalog-authors-v1' / profile / 'HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
    if (out / 'HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes() != expected:
        raise ValueError('normal wrapper changed the bound actual catalog')
    report = json.loads((out / 'HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json').read_bytes())
    if not all(item['passed'] is True for item in report['checks']):
        raise ValueError('normal schema controls failed')
    results[profile] = {'outputs': outputs, 'tool_count': report['tool_count'],
                        'schema_count': report['schema_count'], 'check_count': report['check_count'],
                        'claims': report['claims']}

for profile, filename in (('default', 'hepta-hia-agent-native-v1.json'),
                          ('c703-native-v1', 'hepta-hia-c703-native-v1.json')):
    call('runtime-freeze-' + profile, 'runtime', ['deploy/hia_mcp_catalog.py',
        '--build-contract-profile', profile, '--output', 'deploy/contracts/' + filename])

call('runtime-existing-catalog-controls', 'runtime', ['tests/hia_mcp_catalog_tests.py', '-v'])
after = snapshot()
allowed = {
    'hepta/docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json',
    'hepta/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
    'hepta/docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json',
    'runtime/deploy/contracts/hepta-hia-agent-native-v1.json',
    'runtime/deploy/contracts/hepta-hia-c703-native-v1.json',
}
changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
if not set(changed) <= allowed:
    raise ValueError('unexpected authored source/output change: ' + repr(changed))
result = {'schema': 'hia.slot-observation.catalog-controls.v1', 'status': 'PASS',
          'calls': calls, 'normal_profiles': results, 'before': before, 'after': after,
          'changed': changed, 'all_other_source_bytes_exact': True,
          'rust_controls_executed': False, 'native_hia_generation': False,
          'native_execution': False, 'installed_worker_execution': False}
(OUT / 'RESULT.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'status': 'PASS', 'normal_profiles': results,
                  'calls': [{k: c[k] for k in ('label', 'exit_code', 'elapsed_ns')} for c in calls],
                  'changed': changed}, indent=2))
