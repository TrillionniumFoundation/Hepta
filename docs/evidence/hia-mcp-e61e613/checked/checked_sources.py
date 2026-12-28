"""Validate the frozen source pair and checked profile without changing the original preflight tool."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from checked_prepare import HEPTA, TREE, MANIFEST, IMAGE, BACKENDS, PROFILES, git, require, sha


def gate(h,r,cases):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, 'Python -IB')
    path = h/'tools/hia_candidate_preflight.py'
    require(sha(path) == '9e505ef39697fb3f27e05e01e6f363a567c3f0bf90c363e3aaee771741ce709e','original gate')
    spec = importlib.util.spec_from_file_location('pinned_preflight',path)
    source = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(),str(path),'exec'),source.__dict__)
    require(git(r,'rev-parse','HEAD^{tree}') == TREE and git(h,'rev-parse','HEAD') == HEPTA,
            'source selection')
    revision = git(r,'rev-parse','HEAD')
    source.configure_runtime(r,revision)
    source.source_identity(h,HEPTA)
    inventory = source.worker_inventory(h)
    require(source.worker_matches_commit(h,HEPTA,inventory), 'inventory differs from commit')
    worker = source.sha256(source.canonical(inventory))
    catalog = inventory['docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json']
    require(catalog == sha(r/'src/mcp/hia_tool_catalog.json'), 'compiled tool catalog')
    result = {}
    for case in cases:
        cfg = json.loads((case/'runtime-config.json').read_bytes())
        profile = cfg['hia_worker']
        dev = cfg['hosts'][profile['host']]
        choice = profile['checked_encoding']
        key = (case/'selection').read_text()
        name = PROFILES[key]
        scalar = name == PROFILES['depth4']
        manifest = Path(choice['manifest'])
        require(choice == dict(execution_profile=name,manifest=str(manifest),manifest_sha256=MANIFEST)
                and manifest.is_absolute() and manifest.resolve(strict=True) == manifest
                and dev['execution_mode'] == 'operator' and profile['state_root'] == str(case/'state')
                and profile['working_directory'] == str(h) and profile['python_executable'] == sys.executable
                and dev['allowed_write_path_prefixes'] == [str(case)]
                and sha(manifest) == MANIFEST and sha(manifest.with_name('machine-encoding.image.bin')) == IMAGE,
                'profile or manifest')
        for item in (manifest,manifest.with_name('machine-encoding.image.bin')):
            require(source.inside(str(item),dev['allowed_read_path_prefixes'])
                    and not source.inside(str(item),dev['allowed_write_path_prefixes']+
                        dev.get('protected_path_prefixes',[])+profile['artifact_roots']), 'manifest policy')
        fields = {'host','python_executable','working_directory','state_root','artifact_roots',
                  'timeout_seconds','memory_max_bytes','checked_encoding',*source.PINS}
        if scalar:
            fields.add('scalar_call_execution_profile')
            require(profile['scalar_call_execution_profile'] == name, 'explicit scalar selection')
        require(set(profile) == fields, 'exclusive checked configuration')
        lane = 'scalar-call' if scalar else 'borrowed-word'
        command = [sys.executable,'-B','-E','-s','-m','hepta.hia_agent_worker','--installation-manifest',
                   '--'+lane+'-execution-profile',name,'--'+lane+'-encoding-manifest',str(manifest),
                   '--'+lane+'-encoding-manifest-sha256',MANIFEST]
        fresh = subprocess.run(command,cwd=h,capture_output=True,check=True,timeout=60)
        pins = dict(worker_sha256=worker,backend_sha256=BACKENDS[name],catalog_sha256=catalog)
        require(not fresh.stderr and json.loads(fresh.stdout) == pins ==
                json.loads((case/'installation.json').read_bytes())
                and all(profile[k] == v for k,v in pins.items()), 're-measured installation')
        result[case.name] = dict(config_sha256=sha(case/'runtime-config.json'),
            profile_sha256=source.sha256(source.canonical(profile)),backend_sha256=pins['backend_sha256'])
    require(inventory == source.worker_inventory(h) and source.source_identity(h,HEPTA)['clean']
            and source.source_identity(r,revision)['clean'], 'source drift')
    return dict(schema='hepta.audit.checked-source-pair.v1',hepta=HEPTA,runtime_tree=TREE,worker_sha256=worker,
                worker_files=len(inventory),catalog_sha256=catalog,preflight_support_sha256=sha(path),
                measured=result,production=False,whole_server_contract_verified=False)


if __name__ == '__main__':
    os.umask(0o077)
    h,r,*cases = (Path(x).resolve(strict=True) for x in sys.argv[1:])
    require(cases and len(set(cases)) == len(cases),'distinct trial directories')
    print(json.dumps(gate(h,r,cases),indent=2,sort_keys=True))
