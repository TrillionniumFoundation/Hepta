"""Exercise unchanged prepare, probe and verify with an ordinary development profile."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from checked_prepare import HEPTA, RUNTIME, TREE, git, require, sha
from checked_controller import save
from probe import PUBLISHED, CONTRACT, CATALOG


def main(d,h,r,base,binary,pin,contract):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, 'Python -IB')
    require(sha(binary) == pin and sha(contract) == CONTRACT, 'original pins')
    source = base/'tests/hia_native_helper_mcp_integration.py'
    require(sha(source) == 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216',
            'rootless fixture')
    api = runpy.run_path(str(source))
    api['source_identity'](h,HEPTA)
    api['source_identity'](base,RUNTIME)
    require(api['source_identity'](r,PUBLISHED)['tree'] == TREE,'Runtime source')
    d.mkdir(mode=0o700)
    for key in ('private','daemon','controller','inputs','state','owner'):
        (d/key).mkdir(mode=0o700)
    api['prepare_source_imports']([h,r],d/'import-cache')
    sys.path.insert(0,str(h))
    ssh = api['private_local_ssh_fixture'](base,RUNTIME,d/'private',d/'daemon',api['clean_environment']())

    def invoke(command,*args):
        output = d/command
        cli = [sys.executable,'-IB',str(h/'tools/hia_candidate_preflight.py'),command,
               '--runtime-checkout',str(r),'--output-directory',str(output),*map(str,args)]
        with (d/(command+'.stdout')).open('xb') as stdout, (d/(command+'.stderr')).open('xb') as stderr:
            result = subprocess.run(cli,stdout=stdout,stderr=stderr,cwd=h,env=ssh.env)
        require(result.returncode == 0,command+' failed')
        return output

    try:
        ssh.start()
        py = Path(sys.executable)
        host = dict(execution_mode='operator',ssh_target=ssh.target,ssh_config_file=str(ssh.ssh_config_file),
                    platform='linux',remote_state_dir=str(d/'owner'),allow_execute=True,allow_write=True,
                    allow_job_network=True,allow_detached_fallback=False,
                    allowed_read_path_prefixes=[str(h),str(d),str(py.parent),'/usr/bin'],
                    allowed_write_path_prefixes=[str(d)])
        profile = dict(host='development',python_executable=str(py),working_directory=str(h),
                       state_root=str(d/'state'),artifact_roots=[str(d/'inputs')],timeout_seconds=120,
                       memory_max_bytes=1073741824,worker_sha256='0'*64,backend_sha256='0'*64,
                       catalog_sha256='0'*64)
        save(d/'draft.json',dict(state_dir=str(d/'controller'),hosts={'development':host},
                                controller_workspace_roots=[str(d)],hia_worker=profile))
        prepared = invoke('prepare','--hepta-root',h,'--hepta-revision',HEPTA,'--runtime-revision',PUBLISHED,
                          '--config',d/'draft.json','--worker-python',sys.executable)
        common = ['--candidate',prepared/'candidate.json','--candidate-sha256',sha(prepared/'candidate.json'),
                  '--config',prepared/'runtime-config.json','--full-contract',contract,
                  '--full-contract-sha256',CONTRACT]
        probed = invoke('probe',*common,'--runtime-binary',binary,'--runtime-binary-sha256',pin,
                        '--read-discovery-resources')
        verified = invoke('verify',*common,'--native-tools',probed/'native-tools.json',
                          '--worker-manifest',probed/'worker-manifest.json')
        one,other = [json.loads((directory/'preflight.json').read_bytes()) for directory in (probed,verified)]
        resources = json.loads((probed/'discovery-resources.json').read_bytes())
        require(one['checks'] == other['checks'] and one['status'] == other['status'] == 'passed' and
                one['entrypoint_observed'] and not other['entrypoint_observed'] and not one['production_deployed']
                and one['checks']['whole_server_catalog_sha256'] == CATALOG
                and one['checks']['hia_tool_count'] == 12 and one['checks']['tool_count'] == 126,
                'original candidate observations')
        require(resources['status'] == 'completed' and resources['reference_count'] >= resources['resource_count']
                and not resources['execution_observed'], 'full discovery')
        ssh.check_selection()
    finally:
        require(not ssh.close(),'SSH cleanup')
    cleanup = d/'daemon/private-local-ssh-cleanup.json'
    require(json.loads(cleanup.read_bytes())['original_daemon_returncode'] == 0, 'fixture exit')
    public = {k:one[k] for k in ('status','schema','checks','source_pair_sha256','candidate_sha256',
              'configuration_sha256','full_contract_file_sha256','entrypoint_observed','production_deployed')}
    public.update(hepta=HEPTA,runtime=PUBLISHED,binary_sha256=pin,probe_sha256=sha(probed/'preflight.json'),
                  verify_sha256=sha(verified/'preflight.json'),cleanup_sha256=sha(cleanup),
                  captures_equal=True,resources_sha256=sha(probed/'discovery-resources.json'),
                  **{k:resources[k] for k in ('resource_count','reference_count','total_pages','total_bytes')})
    save(d/'summary.json',public)
    print(sha(d/'summary.json'))


if __name__ == '__main__':
    os.umask(0o077)
    root,h,r,base,binary,pin,contract = sys.argv[1:]
    main(*(Path(x).resolve() for x in (root,h,r,base,binary)),pin,Path(contract))
