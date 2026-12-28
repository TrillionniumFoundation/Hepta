"""Confirm invalid encoder selections have one retained failure and no successful fallback."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys


def negative(d,binary,config,env):
    from checked_controller import require,sha,save
    from hia_agent_native_transport import MCPStdio
    from replay_private import rpc

    cfg = json.loads(config.read_bytes())
    profile = cfg['hia_worker']
    case = (d/'selection').read_text()
    if case == 'word':
        profile['checked_encoding']['execution_profile'] = 'borrowed-ranges-loaded-execution-v1'
        variant = 'different_profile_same_backend'
    elif case == 'depth4':
        profile['backend_sha256'] = '2d7ee6ba97585b3840f092e2d41fa083325d15c158052d9c60d1526bd6bc9f23'
        variant = 'unchecked_backend'
    else:
        profile['checked_encoding']['manifest_sha256'] = '0'*64
        variant = 'manifest_digest'
    altered = d/'negative-config.json'
    save(altered,cfg)

    def server():
        return MCPStdio([str(binary),'mcp','--runtime-config',str(altered)], cwd=d,env=env,timeout=45)

    def observe(client):
        reply = client.call('hia_describe', {'section':'manifest'})
        require(reply['status'] == 'unknown' and reply['error']['retry_action'] == 'observe_original',
                'no completed domain action')
        ref = reply['operation']
        require(ref['host'] == 'development' and ref['job_id'], 'bound failed operation')
        return reply

    def ledger():
        return {f.name:sha(f) for f in (d/'controller/jobs').glob('*.json')}

    with server() as first:
        start = observe(first)
        jobs = ledger()
        second = observe(first)
        require(len(jobs) == 1 and jobs == ledger() and start['operation'] == second['operation'],
                'original failure only')
    require(first.process.returncode == 0, 'first controller')
    with server() as again:
        third = observe(again)
        require(start['operation'] == third['operation'] and jobs == ledger(), 'same failure after restart')
        op = {k:start['operation'][k] for k in ('host','job_id')}
        status = rpc(again,'process_status',op)
        require(status['state'] == 'failed' and status['exit_code'] == 2 and
                status['terminal_publication_confirmed'] and status['output_durable']
                and status['output_complete'] and not status['timed_out'] and not status['cancelled'],
                'terminal failure')
    require(again.process.returncode == 0, 'second controller')
    save(d/'failure-originals.json',dict(first=start,second=second,third=third,status=status))
    directory, = (d/'owner/jobs').iterdir()
    exit_info = json.loads((directory/'exit.json').read_bytes())
    require(directory.name == op['job_id'] and exit_info['exit_code'] == 2
            and (directory/'stdout.log').read_bytes() == b'' and (directory/'stderr.log').stat().st_size > 0
            and not any((d/'state').iterdir()), 'no successful action or fallback')
    return dict(case=case,variant=variant,terminal_jobs=1,exit_code=2,status='unknown',observations=3,
                same_failure_after_restart=True,empty_worker_state=True,production=False,
                terminal_sha256=sha(directory/'exit.json'),stderr_sha256=sha(directory/'stderr.log'),
                config_sha256=sha(altered),originals_sha256=sha(d/'failure-originals.json'),
                binary_sha256=sha(binary))


def run(d, h, r, dev, manifest, case, binary, binary_sha):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from checked_controller import save, require, sha
    from checked_prepare import prepare, HEPTA, RUNTIME
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, 'Python -IB')
    require(d.parent == Path(__file__).resolve().parent, 'new private sibling of the coordinator')
    require(sha(binary) == binary_sha, 'Runtime executable')
    origin = r / 'tests/hia_native_helper_mcp_integration.py'
    require(sha(origin) == 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216',
            'Runtime source')
    api = runpy.run_path(str(origin))
    api['source_identity'](h, HEPTA)
    api['source_identity'](r, RUNTIME)
    d.mkdir(mode=0o700)
    for name in ('daemon', 'private', 'controller'):
        (d / name).mkdir(mode=0o700)
    api['prepare_source_imports']([h, r], d / 'import-cache')
    sys.path.insert(0, str(h))
    ssh = api['private_local_ssh_fixture'](r, RUNTIME, d / 'private', d / 'daemon', api['clean_environment']())
    try:
        ssh.start()
        config = prepare(d,h,dev,d,ssh.target,manifest,case,ssh.ssh_config_file)
        ssh.check_selection()
        summary = negative(d,binary,config,ssh.env)
        ssh.check_selection()
    finally:
        errors = ssh.close()
        require(not errors, 'private SSH cleanup')
    cleanup = json.loads((d / 'daemon/private-local-ssh-cleanup.json').read_bytes())
    require(not cleanup['errors'] and cleanup['original_daemon_returncode'] == 0
            and not cleanup['existing_ssh_configuration_restored_or_modified']
            and set(cleanup['removed_private_credentials']) == {'client_key', 'host_key', 'authorized_keys'},
            'private SSH fixture cleanup')
    summary['cleanup_sha256'] = sha(d/'daemon/private-local-ssh-cleanup.json')
    save(d/'negative-summary.json',summary)
    print(sha(d/'negative-summary.json'))


if __name__ == '__main__':
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('stage', 'hepta', 'runtime', 'development', 'manifest', 'binary'):
        p.add_argument(name, type=Path)
    p.add_argument('case', choices=['depth4','repeated','word','ranges'])
    p.add_argument('binary_sha256')
    a = p.parse_args()
    run(a.stage.resolve(), a.hepta.resolve(), a.runtime.resolve(), a.development.resolve(),
        a.manifest.absolute(), a.case, a.binary.resolve(), a.binary_sha256)
