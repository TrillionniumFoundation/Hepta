"""Run the two existing JSON-only contract authors in this isolated draft.

No Agent service, native compiler, installed Worker, or remote process is run.
Each original command/stream and its three design-time outputs are retained.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'after/hepta'
OUT = ROOT / 'catalog-authors-v1'
OUT.mkdir(exist_ok=False)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def copy_original(path):
    target = SRC / path
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError('refusing to replace an authored source')
    target.write_bytes((ROOT / 'before/hepta' / path).read_bytes())


copy_original('tools/hia_retained_proof_method.py')
copy_original('docs/HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md')
original_sources = {p.relative_to(SRC).as_posix(): pin(p.read_bytes())
                    for p in SRC.rglob('*') if p.is_file()}
calls = []
catalogs = {}
for profile, module in (
    ('native-c703-v1', 'tools.generate_hia_agent_native_contract_c703'),
    ('agent-extended-v1', 'tools.generate_hia_agent_native_contract_extended'),
):
    out = OUT / profile
    out.mkdir()
    argv = [sys.executable, '-B', '-m', module]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(SRC))
    started = time.monotonic_ns()
    proc = subprocess.run(argv, cwd=SRC, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=30, check=False)
    elapsed = time.monotonic_ns() - started
    (out / 'stdout').write_bytes(proc.stdout)
    (out / 'stderr').write_bytes(proc.stderr)
    call = {'profile': profile, 'argv': argv, 'cwd': str(SRC),
            'timeout_seconds': 30, 'exit_code': proc.returncode,
            'elapsed_ns': elapsed, 'stdout': pin(proc.stdout), 'stderr': pin(proc.stderr)}
    (out / 'RESULT.json').write_text(json.dumps(call, indent=2) + '\n')
    calls.append(call)
    if proc.returncode != 0:
        raise ValueError('normal JSON contract author failed; retained original streams')
    outputs = {}
    for name in ('HIA_AGENT_NATIVE_TOOL_CATALOG.json', 'HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json'):
        raw = (SRC / 'docs' / name).read_bytes()
        (out / name).write_bytes(raw)
        outputs[name] = pin(raw)
    catalog = json.loads((out / 'HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
    report = json.loads((out / 'HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json').read_bytes())
    if (report['tool_count'] != 12 or report['schema_count'] != 24
            or any(item.get('passed') is not True for item in report['checks'])):
        raise ValueError('normal design-time schema author did not report the exact twelve tools')
    old_name = ('hia_tool_catalog_c703_native_v1.json' if profile == 'native-c703-v1'
                else 'hia_tool_catalog.json')
    old = json.loads((ROOT / 'before/runtime/src/mcp' / old_name).read_bytes())
    if catalog['tools'][:-1] != old['tools'] or catalog['tools'][-1]['name'] != 'hia_slot_status':
        raise ValueError('old eleven tool definitions changed')
    without = dict(catalog, tools=catalog['tools'][:-1])
    if without != old:
        raise ValueError('non-tool catalogue metadata changed')
    catalogs[profile] = outputs

# Preserve the C703 authored output as this draft's installed profile input.
for name in ('HIA_AGENT_NATIVE_TOOL_CATALOG.json', 'HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json'):
    (SRC / 'docs' / name).write_bytes((OUT / 'native-c703-v1' / name).read_bytes())
for name, expected in original_sources.items():
    if pin((SRC / name).read_bytes()) != expected:
        raise ValueError('author changed its original input: ' + name)
result = {'schema': 'hia.slot-observation.json-contract-authors.v1',
          'status': 'PASS', 'calls': calls, 'catalogs': catalogs,
          'original_sources': original_sources,
          'old_eleven_tools_exact': True, 'non_tool_metadata_exact': True,
          'source_inputs_after_exact': True,
          'native_hia_generation': False, 'worker_execution': False,
          'installed_qualification': False}
(OUT / 'RESULT.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'status': result['status'], 'catalogs': catalogs,
                  'elapsed_ns': [call['elapsed_ns'] for call in calls]}, indent=2))
