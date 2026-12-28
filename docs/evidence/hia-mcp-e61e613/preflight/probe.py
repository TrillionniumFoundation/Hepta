"""Read every issued checked-profile resource over a clean Runtime stdio and SSH session."""
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from checked_prepare import HEPTA, RUNTIME, TREE, MANIFEST, IMAGE, PROFILES, prepare, require, git, sha
from checked_sources import gate
from checked_controller import save
from replay_private import report_for, digest, encode


PUBLISHED = '38390c14a411840473924fc1e4f115adc921e4ca'
CONTRACT = '2879afddda15215f420ad8085ddfcc5d55d4a8152d2398c6c97b5150d12779f1'
CATALOG = '3e97237b1cecfcee2d9cb512fcbb34cc2b386909772f8dbf90dbfcb40af1932a'


def probe(d,h,r,binary,pin,config,contract_path,env):
    from tools import hia_candidate_preflight as reviewed
    from tools.hia_agent_native_transport import MCPStdio
    require(git(r,'rev-parse','HEAD') == PUBLISHED and git(r,'rev-parse','HEAD^') == RUNTIME
            and git(r,'rev-parse','HEAD^{tree}') == TREE and sha(binary) == pin, 'source pair')
    identity = gate(h,r,[d])
    reviewed.configure_runtime(r,PUBLISHED)
    contract = reviewed.ToolContract.load(contract_path,CONTRACT)
    require(contract.catalog_sha256 == CATALOG, 'native reference')
    cfg = json.loads(config.read_bytes())
    profile = cfg['hia_worker']
    signature = digest(encode(profile))
    pins = json.loads((d/'installation.json').read_bytes())
    require(signature == identity['measured'][d.name]['profile_sha256']
            and profile['timeout_seconds'] == 120, 'profile')
    root = Path(cfg['state_dir'])
    require(root == d/'controller' and not any(root.iterdir()), 'fresh controller')
    selection = profile['checked_encoding']
    config_pin = sha(config)

    def start():
        return MCPStdio([str(binary),'mcp','--runtime-config',str(config)],cwd=r,env=env)

    def listing(holder):
        value = {'tools':holder.list_tools()}
        actual = reviewed.complete_tools(value)
        contract.verify(actual)
        require(len(actual) == 126 and len([t for t in actual if t['name'].startswith('hia_')]) == 12,
                'native and HIA catalog')
        return actual

    def jobs():
        return {f.name:sha(f) for f in (root/'jobs').glob('*.json')}

    with start() as server:
        tools = listing(server)
        save(d/'tools.json',tools)
        args = {'section':'manifest'}
        describe = server.call('hia_describe',args)
        require(describe['status'] == 'completed' and
                describe['result']['catalog_sha256'] == pins['catalog_sha256'], 'manifest discovery')
        ref = describe['result']['manifest']
        read_args = dict(artifact=ref,catalog_sha256=pins['catalog_sha256'],max_bytes=65536)
        response = server.call('hia_read',read_args)
        page = response['result']
        require(response['status'] == 'completed' and page['artifact'] == ref and page['encoding'] == 'utf8'
                and page['next_cursor'] is None and digest(page['content'].encode()) == ref['sha256'],
                'complete discovery manifest')
        manifest = reviewed.decode(page['content'].encode())
        require(manifest['installation'] == pins and manifest['profiles']['checked_release']['id'] ==
                'hia-checked-release-v1','installation or release profile')
        save(d/'manifest.json',manifest)
        resources = reviewed.discovery_resources(server,manifest,pins['catalog_sha256'])
        save(d/'resources.json',resources)
        save(d/'protocol.json',server.protocol_records)
    require(server.process.returncode == 0, 'native controller')
    calls = [('hia_describe',args,describe),('hia_read',read_args,response)]
    names = {}
    for entry in resources['resources']:
        body = bytearray()
        for p in entry['pages']:
            calls.append(('hia_read',p['arguments'],p['response']))
            body.extend(p['response']['result']['content'].encode())
        for key in entry['names']:
            names[key] = bytes(body)
    release = reviewed.decode(names['resources/checked_release'])
    backend = reviewed.decode(names['profile_manifests/backend'])
    require(release['available'] and release['execution_profile'] == backend['execution_profile']
            == selection['execution_profile'] and backend['machine_encoding']['manifest_sha256'] == MANIFEST
            and backend['machine_encoding']['image_sha256'] == IMAGE,
            'release selector and measured encoder')
    expected = {}
    for tool,arguments,result in calls:
        request = dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=arguments,
                       catalog_sha256=pins['catalog_sha256'],profile_sha256=signature)
        key = digest(encode(request))
        require(key not in expected, 'duplicated discovery request')
        expected[key] = (tool,result)
    owned = jobs()
    require(len(owned) == len(expected) == resources['total_pages'] + 2,'job coverage')
    found = {}
    with start() as restarted:
        require(listing(restarted) == tools and restarted.call('hia_describe',args) == describe
                and restarted.call('hia_read',read_args) == response and jobs() == owned,
                'restart changed the inventory')
        for filename in sorted(owned):
            owner = json.loads((root/'jobs'/filename).read_bytes())
            require(owner['host'] == profile['host'], 'owner destination')
            raw = report_for(restarted,dict(job_id=owner['id'],host=owner['host']))
            receipt = json.loads(raw)
            key = receipt['request_sha256']
            job = d/'owner/jobs'/owner['id']
            require(job.parent == (d/'owner/jobs') and not job.is_symlink()
                    and (job/'stdout.log').read_bytes() == raw and not (job/'stderr.log').read_bytes(),
                    'terminal streams')
            stdin = json.loads((job/'stdin.bin').read_bytes())
            require(stdin.pop('request_sha256') == digest(encode(stdin)) == key
                    and key in expected and key not in found and receipt['complete'] is True and
                    receipt['profile_sha256'] == signature and (receipt['tool'],receipt['response']) == expected[key]
                    and all(receipt[k] == v for k,v in pins.items()), 'retained discovery response')
            found[key] = digest(raw)
    require(restarted.process.returncode == 0 and set(found) == set(expected) and jobs() == owned,
            'restarted original jobs')
    require(sha(config) == config_pin and sha(binary) == pin and gate(h,r,[d]) == identity,
            'input changed after probe')
    return dict(schema='hepta.audit.checked-discovery.v1',profile=selection['execution_profile'],binary_sha256=pin,
                revision=PUBLISHED,tree=TREE,base=RUNTIME,hepta=HEPTA,reference_file_sha256=CONTRACT,
                reference_catalog_sha256=CATALOG,complete_native_tools=len(tools),hia_tools=12,
                manifest_sha256=ref['sha256'],config_sha256=config_pin,profile_sha256=signature,
                checked_release=manifest['profiles']['checked_release'],pins=pins,
                encoder_manifest_sha256=MANIFEST,encoder_image_sha256=IMAGE,registered_names=len(names),
                **{k:resources[k] for k in ('resource_count','reference_count','total_bytes','total_pages')},
                terminal_jobs=len(owned),restart_replays=2,terminal_set_sha256=digest(encode(sorted(found.values()))),
                pages_sha256=sha(d/'resources.json'),protocol_sha256=sha(d/'protocol.json'),
                tool_listing_sha256=sha(d/'tools.json'),production=False,execution_granted_by_discovery=False)


def run(d,h,r,base,binary,pin,manifest,case,contract):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    require(sha(binary) == pin and sha(contract) == CONTRACT, 'input pins')
    source = base/'tests/hia_native_helper_mcp_integration.py'
    require(sha(source) == 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216',
            'rootless fixture')
    api = runpy.run_path(str(source))
    api['source_identity'](h,HEPTA)
    api['source_identity'](base,RUNTIME)
    api['source_identity'](r,PUBLISHED)
    d.mkdir(mode=0o700)
    for key in ('private','daemon','controller'):
        (d/key).mkdir(mode=0o700)
    api['prepare_source_imports']([h,r],d/'import-cache')
    sys.path.insert(0,str(h))
    ssh = api['private_local_ssh_fixture'](base,RUNTIME,d/'private',d/'daemon',api['clean_environment']())
    try:
        ssh.start()
        config = prepare(d,h,r,d,ssh.target,manifest,case,ssh.ssh_config_file)
        ssh.check_selection()
        summary = probe(d,h,r,binary,pin,config,contract,ssh.env)
        ssh.check_selection()
    finally:
        errors = ssh.close()
        require(not errors,'SSH fixture cleanup')
    path = d/'daemon/private-local-ssh-cleanup.json'
    closed = json.loads(path.read_bytes())
    require(closed['original_daemon_returncode'] == 0 and not closed['errors']
            and not closed['existing_ssh_configuration_restored_or_modified']
            and set(closed['removed_private_credentials']) == {'client_key','host_key','authorized_keys'},
            'private authentication cleanup')
    summary['cleanup_sha256'] = sha(path)
    save(d/'summary.json',summary)
    print(sha(d/'summary.json'),summary['terminal_jobs'])


if __name__ == '__main__':
    os.umask(0o077)
    root,h,r,base,binary,pin,manifest,case,contract = sys.argv[1:]
    run(*(Path(x).resolve() for x in (root,h,r,base,binary)),pin,Path(manifest).absolute(),case,Path(contract))
