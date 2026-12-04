"""Build and replay the native pending mapper using a hash-bound cold compiler.

This is a component regression with private fixture state. It does not execute
the original job, contact its host, change an owner, or qualify a deployment.
The complete old source bytes, old failing assertion, fresh HIA compilation,
current tests, and all compilation receipts are retained in --output.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time


BASE = '85a66ead02ef996a2988be86e8522a2afe434549'
# Immutable pre-fix evidence is independent of the current compiler's cold manifest.
BASE_SOURCES = {'examples/hia_bootstrap/mcp_job_bridge_status.hepta': {'bytes': 154090, 'git_blob': 'a45d478fda3f771f5c6ef87f76e06b7efb648cd5', 'sha256': '1064b7154d5ba03c5167437ddaaeb0d2f857ed8bc2b3c513b4faeab2e9eff68d'}, 'examples/hia_bootstrap/mcp_job_bridge_process.hepta': {'bytes': 144142, 'git_blob': 'e2b8b8ec344cfd5775060bccd26de20468287813', 'sha256': '52f050bfcc2ec7e87a20cdc5be9b0459205b391b5f8a332abb15985bffdbca04'}}
PARTS = {
    'status': 'mcp_job_bridge_status', 'process': 'mcp_job_bridge_process',
    'result': 'mcp_job_bridge_result', 'json': 'mcp_job_bridge_json',
    'terminal': 'job_terminal_receipt', 'canonical': 'mcp_canonical',
    'report': 'mcp_terminal_admission', 'schema': 'agent_response_schema',
    'worker-prepare': 'worker_prepare', 'filter-packer': 'native_filter_packer',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--cold-receipt', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    sys.path.insert(0, str(source))
    from tools.qualify_hia_selfhost import compile_stage, invoke
    from tools.build_hia_source_build import _check_pack_output
    compiler = args.compiler.resolve(strict=True)
    cold_raw = args.cold_receipt.read_bytes()
    cold = json.loads(cold_raw)
    assert cold['schema'] == 'hepta.hia.selfhost-cold-replay.v2'
    assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
    assert cold['checks'] and all(value is True for value in cold['checks'].values())
    assert (cold['qualification_wall_limit_seconds'], cold['cleanup_wall_limit_seconds']) == (180, 3)
    assert cold['generation_sha256'] == [sha256(compiler.read_bytes()).hexdigest()] * 3
    assert sha256((source / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()).hexdigest() == cold['source_manifest']['examples/hia_bootstrap/selfhost.hepta']
    observer = bytes.fromhex(cold['native_flat_observer_hex'])
    records = {}
    report = {'schema': 'hepta.hia.mcp-pending-native-regression.v1', 'passed': False,
              'whole_cold_qualified': False, 'whole_service_qualified': False,
              'original_job_executed': False, 'original_owner_mutated': False,
              'compiler': pin(compiler.read_bytes()), 'cold_receipt': pin(cold_raw),
              'scope': 'source-bound native component regression; fixture transport acknowledgements only',
              'baseline_commit': BASE, 'parts': records}
    reproduction_paths = (
        'tools/qualify_hia_mcp_job_bridge_status.py', 'tools/run_hia_unittest_gate.py',
        'examples/hia_bootstrap/selfhost.hepta', 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
        'tools/generate_hia_mcp_job_bridge_status.py', 'tools/generate_hia_mcp_job_bridge_process.py',
        'tests/test_hia_mcp_job_bridge_status.py', 'tests/test_hia_worker_prepare.py',
        'tests/fixtures/hia_mcp_missing_owner_observation.json',
    )
    report['reproduction_sources'] = {name: pin((source / name).read_bytes()) for name in reproduction_paths}

    def save():
        (output / 'qualification.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')

    def compile_part(name, relative, body, baseline=False):
        image, receipt = compile_stage(output, name, compiler, body,
            flat_observer=observer, output_extension='.flat')
        records[name] = {'source': relative, 'source_sha256': sha256(body).hexdigest(),
                         'flat_sha256': receipt['produced_sha256'], 'flat_bytes': image.stat().st_size}
        if baseline:
            records[name]['source_git'] = BASE
        save()

    for name, module in PARTS.items():
        relative = 'examples/hia_bootstrap/' + module + '.hepta'
        compile_part(name, relative, (source / relative).read_bytes())
    report['current_sources_match_compiler_cold_manifest'] = {
        row['source']: row['source_sha256'] == cold['source_manifest'].get(row['source'])
        for row in records.values()
    }
    original_commit = subprocess.check_output(
        ['/usr/bin/git', '--no-replace-objects', 'cat-file', 'commit', BASE], cwd=source)
    assert sha1(b'commit ' + str(len(original_commit)).encode() + b'\0' + original_commit).hexdigest() == BASE
    report['baseline_commit_bytes'] = pin(original_commit)
    for name in ('status', 'process'):
        relative = 'examples/hia_bootstrap/mcp_job_bridge_' + name + '.hepta'
        expected = BASE_SOURCES[relative]
        blob = subprocess.check_output(
            ['/usr/bin/git', '--no-replace-objects', 'rev-parse', BASE + ':' + relative], cwd=source).decode().strip()
        assert blob == expected['git_blob']
        body = subprocess.check_output(
            ['/usr/bin/git', '--no-replace-objects', 'cat-file', 'blob', blob], cwd=source)
        assert sha1(b'blob ' + str(len(body)).encode() + b'\0' + body).hexdigest() == blob
        assert pin(body) == {key: expected[key] for key in ('bytes', 'sha256')}
        compile_part('baseline-' + name, relative, body, True)
        records['baseline-' + name]['source_git_blob'] = blob
    (output / 'parts.json').write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')
    body = (output / 'worker-prepare.flat').read_bytes()
    packet = struct.pack('<8sQ', b'HIAFLT01', len(body)) + body
    meta, raw = invoke(output, 'worker-prepare-filter', output / 'filter-packer.flat', packet,
                       capacity=1 << 20, flat_observer=observer)
    image = _check_pack_output(meta, raw, artifact=(output / 'filter-packer.flat').read_bytes(),
                               source=packet, capacity=1 << 20)
    assert image.startswith(b'\x7fELF') and image.endswith(body)
    worker = output / 'hia-worker-prepare'
    worker.write_bytes(image)
    worker.chmod(0o500)
    report['fresh_worker_prepare'] = pin(image)
    environment = dict(os.environ, HIA_TEST_MCP_STATUS_NATIVE=str(output), HIA_TEST_WORKER_PREPARE_EXE=str(worker))
    old = '''import json
from tests.test_hia_mcp_job_bridge_status import StatusNativeTests, Bridge, FIXTURE
StatusNativeTests.setUpClass()
bridge = Bridge(StatusNativeTests.images, StatusNativeTests.worker, baseline=True)
assert bridge.observation(FIXTURE.read_bytes()) == (5, 600)
result = bridge.response()
print(json.dumps(result, sort_keys=True), flush=True)
bridge.close()
assert result['status'] == 'unknown', 'MISSING_OWNER_MUST_NOT_BE_ACCEPTED'
'''
    (output / 'baseline-assertion.py').write_text(old)
    started = time.monotonic_ns()
    baseline = subprocess.run([sys.executable, '-c', old], cwd=source, env=environment,
                              capture_output=True, timeout=30)
    (output / 'baseline-assertion.stdout').write_bytes(baseline.stdout)
    (output / 'baseline-assertion.stderr').write_bytes(baseline.stderr)
    old_response = json.loads(baseline.stdout)
    assert baseline.returncode == 1 and old_response['status'] == 'accepted'
    assert b'AssertionError: MISSING_OWNER_MUST_NOT_BE_ACCEPTED' in baseline.stderr
    report['old_code_expected_assertion_failed'] = True
    report['baseline_response'] = old_response
    command = [sys.executable, '-B', 'tools/run_hia_unittest_gate.py', 'tests.test_hia_mcp_job_bridge_status', 'tests.test_hia_worker_prepare']
    current = subprocess.run(command, cwd=source, env=environment, capture_output=True, timeout=120)
    (output / 'native-regression.stdout').write_bytes(current.stdout)
    (output / 'native-regression.stderr').write_bytes(current.stderr)
    report['tests'] = {'argv': command, 'returncode': current.returncode, 'strict_nonempty_complete_zero_skips': True, 'stdout': pin(current.stdout),
                        'stderr': pin(current.stderr), 'wall_elapsed_ns': time.monotonic_ns() - started}
    save()
    assert current.returncode == 0, current.stderr.decode(errors='replace')[-8000:]
    assert all(sha256((source / row['source']).read_bytes()).hexdigest() == row['source_sha256']
               for name, row in records.items() if not name.startswith('baseline-'))
    assert all(pin((source / name).read_bytes()) == expected
               for name, expected in report['reproduction_sources'].items())
    report['passed'] = True
    save()
    print(json.dumps({'passed': True, 'output': str(output), 'compiler': report['compiler'],
                      'fresh_worker_prepare': report['fresh_worker_prepare'],
                      'old_code_expected_assertion_failed': True, 'whole_service_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
