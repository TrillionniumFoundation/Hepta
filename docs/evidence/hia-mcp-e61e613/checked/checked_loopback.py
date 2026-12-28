"""Exercise the checked-release Rust stdio controller using Runtime's own rootless SSH fixture."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys


def run(d, h, r, dev, manifest, case, binary, binary_sha):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from checked_controller import campaign, require, sha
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
        campaign(d, binary, binary_sha, config, sha(config), loopback=True, environment=ssh.env)
        ssh.check_selection()
    finally:
        errors = ssh.close()
        require(not errors, 'private SSH cleanup')
    cleanup = json.loads((d / 'daemon/private-local-ssh-cleanup.json').read_bytes())
    require(not cleanup['errors'] and cleanup['original_daemon_returncode'] == 0
            and not cleanup['existing_ssh_configuration_restored_or_modified']
            and set(cleanup['removed_private_credentials']) == {'client_key', 'host_key', 'authorized_keys'},
            'private SSH fixture cleanup')
    print('PASS_PRIVATE_SSH_CLEANUP')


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
