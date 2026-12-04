"""Verify complete captured reports and installed-file observations; execute no product."""
from pathlib import Path
import base64
import hashlib
import importlib.util
import json
import time

HERE = Path(__file__).resolve().parent
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
RELEASE = 'fe9dd2cddc38dccf44a80126a1e548df6a3ef22bb1924a85724c9b17ac7c1f38'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def response(raw):
    assert not raw.get('isError') and len(raw['content']) == 1
    assert raw['content'][0]['type'] == 'text'
    return json.loads(raw['content'][0]['text'])

def complete(name):
    dossier = json.loads((HERE/(name+'-raw.json')).read_bytes())
    info, parts = dossier['info'], []
    offset = 0
    for row in dossier['records']:
        assert row['result']['status'] == 'fulfilled'
        value = response(row['result']['value'])
        raw = base64.b64decode(value['data_base64'], validate=True)
        assert row['request'] == {'host': 'rog', 'path': info['path'], 'expected_version': info['version'],
                                  'offset': offset, 'limit': 65536}
        assert value['version'] == info['version'] and value['size'] == info['size']
        assert value['offset'] == offset and value['next_offset'] == offset+len(raw)
        assert len(raw) == min(65536, info['size']-offset)
        assert value['eof'] == (offset+len(raw) == info['size'])
        assert pin(raw)['sha256'] == value['chunk_sha256']
        offset += len(raw)
        parts.append(raw)
    raw = b''.join(parts)
    assert offset == info['size'] == len(raw) and pin(raw)['sha256'] == info['sha256']
    assert raw == (HERE/(name+'.json')).read_bytes()
    return json.loads(raw), pin(raw), info

started = time.monotonic_ns()
cold, cold_pin, cold_info = complete('cold-report')
catalog, catalog_pin, catalog_info = complete('installed-catalog')
contract_raw = (HERE/'frozen-native-contract.json').read_bytes()
assert pin(contract_raw)['git_blob'] == '28a90515d3208c31697be71b426c9fb04d2935e6'
contract = json.loads(contract_raw)
expected_sources = {**contract['source_identity']['files'], 'docs/HIA_SELFHOST_CORE_SUPPORT.json': pin(contract_raw)['sha256']}
assert cold['source_manifest'] == expected_sources and len(expected_sources) == 1897
assert catalog_pin['sha256'] == expected_sources['docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json']
assert cold['schema'] == 'hepta.hia.selfhost-cold-replay.v2'
assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
plans = {row['id']: row for row in contract['native_cold_qualification']['phase_plan_catalog']}
assert len(plans) == len(cold['phases']) == len({r['id'] for r in cold['phases']}) == 60
for row in cold['phases']:
    assert all(row[k] == v for k, v in plans[row['id']].items())
    assert row['returncode'] == 0 and row['sealed'] is True and row['cleanup_complete'] is True
    assert row['node_count'] == row['nodes_retained']
assert sum(r['node_count'] for r in cold['phases']) == 479882
assert set(cold['checks']) == set(contract['native_cold_qualification']['checks'])
assert len(cold['checks']) == 14 and all(x is True for x in cold['checks'].values())
assert (cold['qualification_wall_limit_seconds'], cold['cleanup_wall_limit_seconds']) == (180, 3)
assert cold['scheduler']['phase_workers'] == 2 and cold['scheduler']['archive_workers'] == 1
assert cold['nested_wall_elapsed_ns'] < 180*10**9 and cold['cleanup_wall_elapsed_ns'] < 3*10**9

assert pin((HERE/'official-owner-source.py').read_bytes())['git_blob'] == '37283df71cac4ed842bd8545f56c7ee159452094'
assert pin((HERE/'read_original_owner_versioned.py').read_bytes())['git_blob'] == '04e6997451fff583e4617e9f6e0378fd5d314421'
spec = importlib.util.spec_from_file_location('exact_owner_data_reader', HERE/'read_original_owner_versioned.py')
owner_reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner_reader)
owners = []
for domain in ('toolchain', 'cold'):
    record = response(json.loads((HERE/(domain+'-owner-raw.json')).read_bytes()))
    raw = base64.b64decode(record['data_base64'], validate=True)
    assert record['offset'] == 0 and record['next_offset'] == record['size'] == len(raw) == 464
    assert record['eof'] is True and pin(raw)['sha256'] == record['chunk_sha256']
    destination = HERE/(domain+'.process-owner.receipt')
    with destination.open('xb') as stream:
        stream.write(raw)
    decoded = owner_reader.decode(destination, {**pin(raw), 'complete_version_read_verified': True, 'version': record['version']})
    assert decoded['original_request_success'] is True and decoded['leader_returncode_signed'] == 0
    assert decoded['final_children_empty_and_kernel_ECHILD'] is True
    owners.append({'domain': domain, **decoded})
assert owners[1]['request_wall_ns'] == cold['nested_wall_elapsed_ns']
assert owners[1]['cleanup_wall_ns'] == cold['cleanup_wall_elapsed_ns']

observed = []
for name in ('installed-fileinfos-first.json', 'installed-rebuild-fileinfos.json'):
    for row in json.loads((HERE/name).read_bytes()):
        assert row['response']['status'] == 'fulfilled'
        value = response(row['response']['value'])
        assert value['metadata']['uid'] == 1000 and value['metadata']['link_count'] == 1
        assert value['metadata']['mode'] == value['mode']
        assert value['metadata']['xattr_names'] == []
        assert value['metadata']['acl_sha256'] == hashlib.sha256(b'').hexdigest()
        observed.append(value)
assert len(observed) == len({x['path'] for x in observed}) == 19
by_path = {x['path']: x for x in observed}
by_suffix = lambda suffix: next(x for x in observed if x['path'].endswith(suffix))
physical = lambda row: (row['size'], row['sha256'])
assert physical(by_suffix('/B1.flat')) == physical(by_suffix('/B2.flat')) == physical(by_suffix('/B3.flat')) == physical(by_suffix('/installed-compiler.image.bin'))
assert physical(by_suffix('/hia-source-build')) == physical(by_suffix('/rebuilt-source-build'))
assert physical(by_suffix('/compiler-sourcekit.hiapack')) == physical(by_suffix('/rebuilt-compiler-sourcekit.hiapack'))
for name in ('selfhost.hepta', 'source_build_policy.hepta', 'source_build_packer.hepta'):
    assert by_suffix('/'+name)['sha256'] == expected_sources['examples/hia_bootstrap/'+name]
for row in observed:
    if '/reinstalled/' in row['path']:
        assert '/reinstalled/'+RELEASE+'/' in row['path']
        name = Path(row['path']).name
        assert row['mode'] == (0o400 if name.endswith(('.json', '.hepta')) else 0o500)
assert by_suffix('/HIA_AGENT_NATIVE_TOOL_CATALOG.json') == catalog_info
small = response(json.loads((HERE/'installed-small-receipts.json').read_bytes()))
files = {}
for row in small['files']:
    raw = row['text'].encode()
    assert row['eof'] is True and (len(raw), pin(raw)['sha256']) == (row['size'], row['sha256'])
    files[Path(row['path']).name] = raw
assert files['store.sha256'] == files['repacked.sha256'] == (RELEASE+'\n').encode()
assert files['install.json'] == files['reinstall.json']
installed = json.loads(files['install.json'])
verified = json.loads(files['verify.json'])
assert installed == {**verified, 'published': True}
assert verified['published'] is False and verified['sha256'] == RELEASE
assert verified['files'] == 101 and verified['bytes'] == 83241845
for name, operation in (('activate.json', 'activate'), ('selected.json', 'verify')):
    value = json.loads(files[name])
    assert value['operation'] == operation and value['current'] == RELEASE
    assert value['previous'] is None and value['sequence'] == 1 and value['release_verified'] is True

result = {'schema': 'hepta.f26-cold-and-private-installed-identity-readback.v1',
          'passed': True, 'elapsed_ns': time.monotonic_ns()-started, 'head': HEAD, 'tree': TREE,
          'cold_report': cold_pin, 'source_contract': pin(contract_raw), 'source_entries': 1897,
          'phases': 60, 'nodes': 479882, 'all_original_14_checks_true': True, 'owners': owners,
          'installed_package': installed, 'installed_catalog': catalog_pin,
          'observed_files': observed,
          'compiler_generation_and_installed_rebuild': physical(by_suffix('/B3.flat')),
          'source_build_and_installed_rebuild': physical(by_suffix('/hia-source-build')),
          'sourcekit_and_installed_rebuild': physical(by_suffix('/compiler-sourcekit.hiapack')),
          'limits': {'data_only': True, 'live_controller_loaded_ELF_observed': False,
                     'R8_or_R9_runtime_installation_qualified': False,
                     'all_original_five_terminal_evaluated': False,
                     'cold_archives_full_payloads_independently_read_here': False,
                     'installed_binary_bytes_independently_transported_here': False,
                     'physical_whole_SHA_provided_by_file_info': True}}
(HERE/'independent-identity-readback.json').write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
print(json.dumps({'passed': True, 'elapsed_ns': result['elapsed_ns'], 'cold_nested_ns': cold['nested_wall_elapsed_ns'],
                  'cold_cleanup_ns': cold['cleanup_wall_elapsed_ns'], 'release': RELEASE,
                  'observed_files': len(observed), 'owners': [{k: x[k] for k in ('domain', 'request_wall_ns', 'cleanup_wall_ns')}
                                                           for x in owners]}, sort_keys=True))
