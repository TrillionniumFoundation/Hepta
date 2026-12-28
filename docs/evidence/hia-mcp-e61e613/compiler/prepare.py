"""Prepare frozen source inputs and private Runtime configuration on Linux."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


HEPTA = 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e'
RUNTIME = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
COMPILER = '30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'


def prepare(d, h, r, controller, ssh_target, ssh_config_file=None):
    if not controller.is_absolute() or controller == Path('/') or not ssh_target or ssh_target.startswith('-'):
        raise ValueError('use an existing development SSH target and a private controller path')
    if d in (h,r) or h in d.parents or r in d.parents or d.stat().st_mode & 0o077:
        raise ValueError('use a new private directory outside the source trees')
    for name in ('state', 'owner', 'inputs', 'temp'):
        (d / name).mkdir(mode=0o700)
    compiler = h / 'examples/hia_bootstrap/selfhost.hepta'
    if sha(compiler) != COMPILER:
        raise ValueError('source identity')
    (d / 'inputs/selfhost.hepta').write_bytes(compiler.read_bytes())
    py = Path(sys.executable)
    dev = dict(execution_mode='operator', ssh_target=ssh_target, platform='linux',
               remote_state_dir=str(d / 'owner'), allow_execute=True, allow_write=True,
               allow_job_network=True, allow_detached_fallback=False,
               allowed_read_path_prefixes=[str(h), str(d), str(py.parent), '/usr/bin'],
               allowed_write_path_prefixes=[str(d)])
    if ssh_config_file:
        dev['ssh_config_file'] = str(ssh_config_file)
    worker = dict(host='development', python_executable=str(py), working_directory=str(h),
                  state_root=str(d / 'state'), artifact_roots=[str(d / 'inputs')],
                  timeout_seconds=120, memory_max_bytes=1073741824,
                  worker_sha256='0' * 64, backend_sha256='0' * 64, catalog_sha256='0' * 64)
    draft = dict(state_dir=str(controller / 'controller'), hosts={'development': dev},
                 controller_workspace_roots=[str(controller)], hia_worker=worker)
    with (d / 'draft.json').open('x') as stream:
        json.dump(draft,stream,sort_keys=True)
    subprocess.run([sys.executable, '-IB', str(h / 'tools/hia_candidate_preflight.py'), 'prepare',
        '--hepta-root', str(h), '--runtime-checkout', str(r), '--hepta-revision', HEPTA,
        '--runtime-revision', RUNTIME, '--config', str(d / 'draft.json'),
        '--worker-python', sys.executable, '--output-directory', str(d / 'prepared')],
        cwd=h, check=True)
    return d / 'prepared/runtime-config.json'


if __name__ == '__main__':
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'hepta', 'runtime', 'controller'):
        p.add_argument(name, type=Path)
    p.add_argument('target')
    a = p.parse_args()
    a.root.mkdir(mode=0o700)
    print(sha(prepare(a.root.resolve(), a.hepta.resolve(), a.runtime.resolve(), a.controller, a.target)))
