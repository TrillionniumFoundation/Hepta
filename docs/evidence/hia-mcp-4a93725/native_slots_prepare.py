"""Construct a source-locked development bundle for an independent SSH Worker."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import runpy
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['hepta', 'runtime', 'cold', 'controller']:
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--ssh-target', required=True)
    args = parser.parse_args()
    os.umask(0o077)
    output = Path.cwd()
    h, r, cold = [p.resolve(strict=True) for p in (args.hepta, args.runtime, args.cold)]
    py = Path(sys.executable)
    target = args.controller
    if not target.is_absolute() or target == Path('/') or not args.ssh_target or args.ssh_target.startswith('-'):
        parser.error('select a private controller root and an existing authorized development destination')
    if output.stat().st_mode & 0o077 or output == Path('/') or output in (h, r) or any(
            root in output.parents for root in (h, r)):
        parser.error('use a private working directory outside the checkouts')
    if any(any((output / name).iterdir()) for name in ('inputs', 'worker', 'owner')):
        parser.error('use empty inputs, owner and worker directories')
    client = r / 'tests/hia_native_helper_mcp_integration.py'
    if sha(client) != 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216':
        parser.error('runtime integration source changed')
    api = runpy.run_path(str(client))
    hepta = '4a937257d1763cead7844c905743bd5203fd2ba9'
    runtime = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
    sources = dict(hepta=api['source_identity'](h, hepta),
                   runtime=api['source_identity'](r, runtime))
    api['prepare_source_imports']([h, r], output / 'imports')
    sys.path.insert(0, str(h))
    compiler, original, binding = api['admit_cold_compiler'](h, cold)
    env = api['clean_environment']()
    from tools.build_hia_agent_identity import build
    manifest = build(output / 'native-helper', compiler, cold)
    folder, evidence = api['prepare_native_slot_status_components'](h, output, compiler, cold, env)
    bundle = folder / 'native-helpers.json'
    components = evidence['identities']
    helpers = [dict(selector='HEPTA_HIA_AGENT_IDENTITY_MANIFEST',
                    manifest_path=str(manifest), manifest_sha256=sha(manifest))]
    for item in api['NATIVE_SLOT_STATUS_COMPONENTS']:
        obj = components[item['role']]
        helpers.append(dict(selector=item['selector'], manifest_path=obj['manifest_path'],
                            manifest_sha256=obj['manifest_sha256']))
    api['write_json'](bundle, dict(schema='hepta.hia.native-helpers.v1',
        target='linux-x86_64-lp64', abi='hia-byte-six-argument-v1', helpers=helpers))
    dev = dict(execution_mode='operator', ssh_target=args.ssh_target, platform='linux',
               remote_state_dir=str(output / 'owner'), allow_execute=True, allow_write=True,
               allow_job_network=True, allow_detached_fallback=False,
               allowed_read_path_prefixes=[str(h), str(output), str(py.parent), '/usr/bin'],
               allowed_write_path_prefixes=[str(output)])
    worker = dict(host='development', python_executable=str(py), working_directory=str(h),
                  state_root=str(output / 'worker'), artifact_roots=[str(output / 'inputs')],
                  timeout_seconds=120, memory_max_bytes=1073741824,
                  native_helpers_manifest=str(bundle), native_helpers_sha256=sha(bundle),
                  worker_sha256='0' * 64, backend_sha256='0' * 64, catalog_sha256='0' * 64)
    draft = dict(state_dir=str(target / 'controller-hosted'), hosts={'development': dev},
                 controller_workspace_roots=[str(target)], hia_worker=worker)
    api['write_json'](output / 'draft.json', draft)
    api['write_json'](output / 'build.json', dict(
        sources=sources, binding=binding, cold_report_sha256=sha(cold),
        native_helpers_sha256=sha(bundle), identities=components))
    if cold.read_bytes() != original:
        raise ValueError('cold report drift')
    subprocess.run([sys.executable, '-IB', str(h / 'tools/hia_candidate_preflight.py'), 'prepare',
        '--hepta-root', str(h), '--runtime-checkout', str(r), '--hepta-revision', hepta,
        '--runtime-revision', runtime, '--config', str(output / 'draft.json'),
        '--worker-python', sys.executable, '--output-directory', str(output / 'prepared')],
        env=env, cwd=h, check=True)
    for path in sorted((output / 'prepared').glob('*.json')):
        print(path.name, sha(path))


if __name__ == '__main__':
    main()
