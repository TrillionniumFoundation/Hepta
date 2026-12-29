"""Run same-machine discovery and object emission under an isolated Linux SSH fixture."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare_pipeline import prepare, require, sha, HEPTA, RUNTIME
from lifecycle import main as lifecycle, TOOL, PROGRAM, save


BASE = 'ea03612e3814a02c0121e68dab66cd26e2eca0d1'
TREE = 'e328d8229e0cfeb39a149c1518c5c253786b29f2'
CONTRACT = '2879afddda15215f420ad8085ddfcc5d55d4a8152d2398c6c97b5150d12779f1'


def run(root,h,r,parent,binary,contract,cold,manifest,pin,cp,mp,bp):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    src = parent/'tests/hia_native_helper_mcp_integration.py'
    require(sha(src)=='b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216'
            and sha(HERE/'hia_candidate_cross_host_v5.py')==TOOL and sha(binary)==pin
            and sha(contract)==CONTRACT and sha(HERE/'program.json')==PROGRAM,'fixture pins')
    api = runpy.run_path(str(src))
    api['source_identity'](parent,BASE)
    api['source_identity'](r,RUNTIME)
    api['source_identity'](h,HEPTA)
    root.mkdir(mode=0o700)
    for key in ('private','daemon'):
        (root/key).mkdir(mode=0o700)
    api['prepare_source_imports']([h,r],root/'import-cache')
    sys.path.insert(0,str(h))
    ssh = api['private_local_ssh_fixture'](parent,BASE,root/'private',root/'daemon',api['clean_environment']())
    d = root/'trial'
    try:
        ssh.start()
        path = prepare(d,h,r,d,ssh.target,cold,manifest,cp,mp,bp,ssh.ssh_config_file)
        config = d/'runtime-config.json'
        with config.open('xb') as out:
            out.write(path.read_bytes())
        (d/'controller').mkdir(mode=0o700)
        ssh.check_selection()
        args = [sys.executable,'-IB',str(HERE/'hia_candidate_cross_host_v5.py'),
                '--runtime-checkout',str(r),'--runtime-revision',RUNTIME,
                '--hepta-revision',HEPTA,'--hepta-tree',TREE,
                '--runtime-binary',str(binary),'--runtime-binary-sha256',pin,'--config',str(config),
                '--transport-path',str(HERE/'hia_agent_native_transport.py'),'--full-contract',str(contract),
                '--full-contract-sha256',CONTRACT,'--operation-id','private-'+root.name,
                '--output-directory',str(d/'preflight'),'--timeout-seconds','180']
        with (d/'stdout').open('xb') as stdout,(d/'stderr').open('xb') as stderr:
            proc = subprocess.run(args,cwd=d,env=ssh.env,stdout=stdout,stderr=stderr)
        require(proc.returncode==0,'v5 preflight')
        ssh.check_selection()
        print(sha(d/'preflight/preflight.json'),flush=True)
        lifecycle(d,binary,sha(config),pin,sha(d/'preflight/preflight.json'),env=ssh.env)
        ssh.check_selection()
    finally:
        require(not ssh.close(),'fixture closure')
    cleanup = root/'daemon/private-local-ssh-cleanup.json'
    closed = json.loads(cleanup.read_bytes())
    require(closed['original_daemon_returncode']==0 and not closed['errors'] and
            not closed['existing_ssh_configuration_restored_or_modified'] and
            set(closed['removed_private_credentials'])=={'client_key','host_key','authorized_keys'},
            'private credential cleanup')
    print(sha(cleanup))


if __name__ == '__main__':
    os.umask(0o077)
    run(*(Path(x).absolute() for x in sys.argv[1:9]),*sys.argv[9:])
