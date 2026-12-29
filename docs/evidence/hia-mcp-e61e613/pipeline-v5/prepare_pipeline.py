"""Prepare the explicit complete-pipeline selection for a new private controller."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


HEPTA = 'e61e6136b1751c7b596dfb9021fe8b3c0c75f43e'
RUNTIME = '38390c14a411840473924fc1e4f115adc921e4ca'
TREE = 'bbc319055b711f569106284406e083f36961cca1'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def prepare(d,h,r,controller,target,cold,manifest,cp,mp,bp,config_path=None):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    require(target and not target.startswith('-') and controller.is_absolute() and controller != Path('/'),
            'private development paths')
    require(all(p.resolve(strict=True)==p and d != p and d not in p.parents and p not in d.parents
                for p in (cold,manifest,h,r)), 'disjoint private output')
    require(sha(cold) == cp and sha(manifest) == mp and sha(manifest.with_name('hia-workspace-compile')) == bp,
            'selected compiler custody')
    require(sha(h/'tools/hia_candidate_preflight.py') ==
            '9e505ef39697fb3f27e05e01e6f363a567c3f0bf90c363e3aaee771741ce709e','original support')
    sys.path.insert(0,str(h))
    from tools import hia_candidate_preflight as support
    support.configure_runtime(r,RUNTIME)
    support.source_identity(h,HEPTA)
    require(support.git(r,'rev-parse','HEAD^{tree}').strip() == TREE,'Runtime source identity')
    d.mkdir(mode=0o700)
    for sub in ('owner','inputs','state'):
        (d/sub).mkdir(mode=0o700)
    py = Path(sys.executable)
    selected = dict(zip(support.PIPELINE_FIELDS,
                        (support.PIPELINE_PROFILE,str(h),str(manifest),mp,str(cold),cp)))
    dev = dict(execution_mode='operator',ssh_target=target,platform='linux',
               remote_state_dir=str(d/'owner'),allow_execute=True,allow_write=True,
               allow_job_network=True,allow_detached_fallback=False,
               allowed_read_path_prefixes=[str(h),str(d),str(py.parent),'/usr/bin',
                                           str(manifest.parent),str(cold)],
               allowed_write_path_prefixes=[str(d)])
    if config_path:
        dev['ssh_config_file'] = str(config_path)
    profile = dict(host='development',python_executable=str(py),working_directory=str(h),
                   state_root=str(d/'state'),artifact_roots=[str(d/'inputs')],timeout_seconds=120,
                   memory_max_bytes=1073741824,**selected,**{name:'0'*64 for name in support.PINS})
    draft = dict(state_dir=str(controller/'controller'),hosts={'development':dev},
                 controller_workspace_roots=[str(controller)],hia_worker=profile)
    with (d/'draft.json').open('xb') as out:
        out.write(support.json_bytes(draft))
    candidate,configuration = support.prepare(h,HEPTA,RUNTIME,d/'draft.json',py)
    require(candidate['schema'] == support.PIPELINE_SCHEMA and candidate['source_qualified']
            and not candidate['production_deployed'] and support.candidate_selection(candidate) == selected,
            'measured source selection')
    support.publish(d/'prepared',{'candidate.json':support.json_bytes(candidate),
                                  'runtime-config.json':configuration})
    cfg = d/'prepared/runtime-config.json'
    require(sha(cfg) == candidate['configuration_sha256'], 'canonical configuration')
    return cfg


if __name__ == '__main__':
    os.umask(0o077)
    root,h,r,c,target,cold,manifest,cp,mp,bp = sys.argv[1:]
    cfg = prepare(*(Path(x).absolute() for x in (root,h,r,c)),target,Path(cold),Path(manifest),cp,mp,bp)
    print(sha(cfg))
