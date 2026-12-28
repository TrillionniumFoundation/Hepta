"""Pin a checked-release Linux Worker through its explicit installation command."""
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


HEPTA = 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e'
RUNTIME = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
TREE = 'bbc319055b711f569106284406e083f36961cca1'
MANIFEST = 'ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e'
IMAGE = 'b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445'
PROFILES = {'word':'borrowed-word-loaded-execution-v1', 'ranges':'borrowed-ranges-loaded-execution-v1',
            'depth4':'scalar-call-loaded-execution-v1', 'repeated':'scalar-call-loaded-execution-v1'}
BACKENDS = {
    PROFILES['depth4']: '682204c7d59971401c5cdc040db6b1322c0f37d57789bdc0f9b5016244805c94',
    PROFILES['word']: '903784f98b6929a2f36f928b360b07ee45c0f7ae4e9482ba33a282f40808a8e0',
    PROFILES['ranges']: '0e309994711f2073b98de256641b41e1bcd4cdc218fda5608286a354d816c1fa'}


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(root, *args):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args], text=True).strip()


def prepare(d, h, r, controller, target, manifest, case, ssh_config_file=None):
    require(controller.is_absolute() and controller != Path('/') and target and not target.startswith('-'),
            'development target')
    require(d.stat().st_uid == os.getuid() and not d.stat().st_mode & 0o077 and d not in (h, r)
            and all(p not in d.parents for p in (h,r)), 'private Worker root')
    require(git(h,'rev-parse','HEAD') == HEPTA and not git(h,'status','--porcelain')
            and git(r,'write-tree') == TREE and not git(r,'diff','--name-only'), 'source identity')
    require(manifest.is_absolute() and manifest.resolve(strict=True) == manifest and d not in manifest.parents
            and sha(manifest) == MANIFEST and sha(manifest.with_name('machine-encoding.image.bin')) == IMAGE,
            'encoder identity')
    for name in ('state','owner','inputs','temp'):
        (d / name).mkdir(mode=0o700)
    py = Path(sys.executable)
    selected = PROFILES[case]
    scalar = selected == PROFILES['depth4']
    lane = 'scalar-call' if scalar else 'borrowed-word'
    flags = ['--'+lane+'-execution-profile', selected,
             '--'+lane+'-encoding-manifest', str(manifest),
             '--'+lane+'-encoding-manifest-sha256', MANIFEST]
    raw = subprocess.run([str(py), '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker',
                          '--installation-manifest', *flags], cwd=h, check=True,
                         stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    pins = json.loads(raw.stdout)
    require(not raw.stderr and pins == dict(
        worker_sha256='b1c73a93644d074c186c790aa8d18690ed2b343f741a434e42d1ad84779e6a02',
        catalog_sha256='e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9',
        backend_sha256=BACKENDS[selected]), 'independent installation')
    (d/'installation.json').write_bytes(raw.stdout)
    dev = dict(execution_mode='operator', ssh_target=target, platform='linux',
               remote_state_dir=str(d/'owner'), allow_execute=True, allow_write=True,
               allow_job_network=True, allow_detached_fallback=False,
               allowed_read_path_prefixes=[str(h),str(d),str(manifest.parent),str(py.parent),'/usr/bin'],
               allowed_write_path_prefixes=[str(d)])
    if ssh_config_file:
        dev['ssh_config_file'] = str(ssh_config_file)
    worker = dict(host='development', python_executable=str(py), working_directory=str(h),
                  state_root=str(d/'state'), artifact_roots=[str(d/'inputs')], timeout_seconds=120,
                  memory_max_bytes=1073741824, **pins,
                  checked_encoding=dict(execution_profile=selected,manifest=str(manifest),manifest_sha256=MANIFEST))
    if scalar:
        worker['scalar_call_execution_profile'] = selected
    config = dict(state_dir=str(controller / 'controller'), hosts={'development':dev},
                  controller_workspace_roots=[str(controller)], hia_worker=worker)
    (d / 'selection').write_text(case)
    with (d / 'runtime-config.json').open('x') as stream:
        json.dump(config,stream,sort_keys=True)
    return d / 'runtime-config.json'


if __name__ == '__main__':
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('root','hepta','runtime','controller','manifest'):
        p.add_argument(name,type=Path)
    p.add_argument('target')
    p.add_argument('case',choices=PROFILES)
    a = p.parse_args()
    a.root.mkdir(mode=0o700)
    print(sha(prepare(a.root.resolve(),a.hepta.resolve(),a.runtime.resolve(),a.controller,
                      a.target,a.manifest,a.case)))
