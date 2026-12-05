from __future__ import annotations
import base64, hashlib, json, zlib
from pathlib import Path
import yaml

ROOT = Path('/tmp/hia-d31-zero-sample-source-v6')
OUT = ROOT / 'freeze-proposal'

def pin(data: bytes) -> dict:
    return {'bytes': len(data), 'git_blob': hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest(), 'sha256': hashlib.sha256(data).hexdigest()}

def save(name: str, data: bytes) -> dict:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == data, name
    else:
        path.write_bytes(data)
    assert path.read_bytes() == data
    return {'path': name, 'local_path': str(path), **pin(data)}

def dump(name: str, value) -> dict:
    return save(name, (json.dumps(value, sort_keys=True, indent=2) + '\n').encode())

def tree(rows: list[dict]) -> tuple[str, dict]:
    nodes = {}
    for row in rows:
        bits = row['path'].split('/')
        n = nodes
        for part in bits[:-1]:
            n = n.setdefault(part, {})
        assert bits[-1] not in n
        n[bits[-1]] = (row['mode'], row['git_blob'])
    result = {}
    def walk(n, prefix):
        entries = []
        for name, value in n.items():
            if isinstance(value, dict):
                sha = walk(value, prefix + name + '/')
                mode, order = '40000', name.encode() + b'/'
            else:
                mode, sha = value
                order = name.encode()
            entries.append((order, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        body = b''.join(v for _, v in sorted(entries))
        sha = hashlib.sha1(b'tree ' + str(len(body)).encode() + b'\0' + body).hexdigest()
        result[prefix.rstrip('/')] = sha
        return sha
    return walk(nodes, ''), result

def main():
    author_bytes = (ROOT / 'actual-native-author-report.json').read_bytes()
    author = json.loads(author_bytes)
    assert pin(author_bytes)['git_blob'] == '3ee5635908e9e6c2bc014670668be579f7cbd7b7'
    assert author['passed'] and author['native_contract_generated_and_full_bytes_compared']
    original_bytes = (ROOT / 'original393-next/actual-report.json').read_bytes()
    original = json.loads(original_bytes)
    assert pin(original_bytes)['git_blob'] == '49ba7744c4d49323313238caf798dca21ab430a0'
    assert original['original_gate_passed'] and original['original_outcome']['reported_tests'] == 393
    assert original['original_outcome']['expected_tests'] == 393
    assert len(original['original_selectors']) == 47
    assert original['candidate_nine_attributes_equal'] and original['reference_nine_attributes_equal']
    assert original['workflow_leader_reaped'] and original['workflow_leader_after'] is None
    assert original['original_inner_seconds'] == 900 and original['original_inner_cleanup_seconds'] == 3

    carrier = json.loads((ROOT / 'native-producer-request-v1/inventory-carrier.json').read_bytes())
    baseline_bytes = zlib.decompress(base64.b64decode(carrier['base64'], validate=True), 31)
    assert pin(baseline_bytes)['git_blob'] == 'e7e320c4c22c653f10f9a7e9887407921a2275e8'
    before = json.loads(baseline_bytes)
    assert len(before) == 8603
    old_tree, old_subtrees = tree(before)
    assert old_tree == 'fbca5969443f4f604ac7cb530631b6aa5b6895a4'
    before_by_path = {r['path']: r for r in before}
    changes = {r['path']: r for r in author['changed']}
    assert len(changes) == 5
    packet = json.loads((ROOT / 'actual-five-fixed-version-raw.json').read_bytes())
    assert len(packet['files']) == 5 and set(changes) == {r['path'] for r in packet['files']}
    actual = {}
    reads = []
    leaves = []
    for record in packet['files']:
        chunks = []
        expected_offset = 0
        version = None
        for part in record['parts']:
            response = part['response']
            assert not response.get('isError'), response
            content = response.get('structuredContent')
            if content is None:
                content = json.loads(next(x['text'] for x in response['content'] if x['type'] == 'text'))
            assert content['offset'] == expected_offset
            if version is None:
                version = content['version']
            assert content['version'] == version
            data = base64.b64decode(content['data_base64'], validate=True)
            assert hashlib.sha256(data).hexdigest() == content['chunk_sha256']
            assert content['next_offset'] == content['offset'] + len(data)
            expected_offset = content['next_offset']
            chunks.append(data)
        assert content['eof'] and expected_offset == content['size']
        data = b''.join(chunks)
        expected = changes[record['path']]['after']
        assert all(pin(data)[k] == expected[k] for k in ('bytes', 'git_blob', 'sha256'))
        old = changes[record['path']]['before']
        assert all(before_by_path[record['path']][k] == old[k] for k in ('bytes', 'git_blob', 'mode'))
        local = save('after/' + record['path'], data)
        actual[record['path']] = data
        leaves.append({'path': record['path'], 'mode': expected['mode'], 'before': old, 'after': expected, 'actual_local': local, 'raw_read_version': version, 'raw_source': content['path']})
        reads.append({'path': record['path'], 'version': version, 'raw_path': content['path'], 'chunks': len(chunks), **pin(data)})

    after = [{**r, **({'bytes': changes[r['path']]['after']['bytes'], 'git_blob': changes[r['path']]['after']['git_blob']} if r['path'] in changes else {})} for r in before]
    new_tree, subtrees = tree(after)
    assert new_tree == author['actual_complete_source_tree'] == original['git_after']['physical_candidate_tree'] == '4cf68d695c5e35463d2c28fa2bf124c43805f86c'
    assert sum(r['bytes'] for r in after) == author['after_bytes'] == 563989067
    assert sum(r['bytes'] for r in before) == author['before_bytes'] == 563981380
    authority = json.loads((ROOT / 'native-authority.json').read_bytes())['paths']
    assert len(authority) == 1897 and len(set(authority)) == 1897
    contract = json.loads(actual['docs/HIA_SELFHOST_CORE_SUPPORT.json'])
    files = contract['source_identity']['files']
    assert len(files) == 1896
    assert set(files) | {'docs/HIA_SELFHOST_CORE_SUPPORT.json'} == set(authority)
    old_contract = json.loads((ROOT / 'native-producer-request-v1/expected-contract.comparison-only.json').read_bytes())
    assert old_contract == contract  # Earlier expected bytes are only comparison, actual source came from original native stdout above.
    contract_binding = {'authority_count': 1897, 'contract_input_count': 1896, 'changed_authority_paths': sorted(set(changes) & set(authority)), 'actual_contract': pin(actual['docs/HIA_SELFHOST_CORE_SUPPORT.json']), 'actual_producer': author['actual_native_contract_producer'], 'original_contract_preserved_until_native_prepare': author['original_contract_preserved_until_native_prepare'], 'only_contract_json_leaf_changed': author['contract_changed_leaves']}
    assert contract_binding['changed_authority_paths'] == ['docs/HIA_SELFHOST_CORE_SUPPORT.json', 'examples/hia_bootstrap/cold_qualification_driver.hepta']
    assert author['contract_changed_leaves'] == [['source_identity', 'files', 'examples/hia_bootstrap/cold_qualification_driver.hepta']]
    assert files['examples/hia_bootstrap/cold_qualification_driver.hepta'] == pin(actual['examples/hia_bootstrap/cold_qualification_driver.hepta'])['sha256']

    workflow_path = ROOT / 'matching-delivery-next/hia-native-source-derivation.yml'
    workflow_bytes = workflow_path.read_bytes()
    assert pin(workflow_bytes)['git_blob'] == '386d08fe4c79f195a393dbdda08261e156f87c8d'
    workflow = yaml.safe_load(workflow_bytes)
    job = workflow['jobs']['derive-components']
    runs = []
    for position, step in enumerate(job['steps'], 1):
        if 'run' in step:
            body = step['run'].encode()
            item = save('original-derivation/run-%02d.sh' % (len(runs)+1), body)
            runs.append({'step_position': position, 'step_name': step.get('name'), 'step_id': step.get('id'), 'if': step.get('if'), 'env': step.get('env'), **item})
    assert len(runs) == 14 and job['timeout-minutes'] == 20
    core_bytes = (ROOT / 'matching-delivery-next/hia-core.yml').read_bytes()
    assert pin(core_bytes)['git_blob'] == 'd8c89453f4f81244c5442abefa0b51c0145e7cd8'
    core = yaml.safe_load(core_bytes)
    cold = [s for s in core['jobs']['native']['steps'] if s.get('id') == 'worker_unknown_cold_authority']
    assert len(cold) == 1
    cold_script = save('original-cold.sh', cold[0]['run'].encode())
    assert cold_script['bytes'] == 569
    frozen_workflow = before_by_path['.github/workflows/hia-native-source-derivation.yml']
    assert frozen_workflow['git_blob'] == pin(workflow_bytes)['git_blob']
    delivery = [r for r in before if r['path'].startswith('native/bootstrap/') or r['path'].startswith('native/frontend/')]
    changed_delivery = sorted(set(changes) & {r['path'] for r in delivery})
    assert not changed_delivery
    spec = {
        'schema': 'hepta.zero-sample.actual-source-freeze-and-matching-delivery.v1',
        'proposed_source_sole_parent': '2d0cf5335de666620396eb809aad4d53b8ec7c19', 'parent_tree': old_tree,
        'candidate_tree': new_tree, 'source_files': len(after), 'source_bytes': sum(r['bytes'] for r in after),
        'all_subtrees_recomputed': len(subtrees), 'changes': leaves, 'unchanged_other_files': len(after)-len(leaves),
        'all_original_delivery_paths_unchanged': delivery, 'contract_binding': contract_binding,
        'native_original_author_job': '1a244233866-e37d-cfba', 'native_original_author_report': pin(author_bytes),
        'original393_job': '1a2442c692a-e37d-d092', 'original393_report': pin(original_bytes),
        'original393_outcome': original['original_outcome'], 'source_only_scope_not_whole_native': True,
        'native_capacities': author['actual_native_driver_encoding_projection_codegen_packing'],
        'derivation': {'workflow': pin(workflow_bytes), 'runs_on': job['runs-on'], 'job_timeout_minutes': job['timeout-minutes'], 'run_steps': runs, 'use_unique_natural_push': True, 'no_duplicate_dispatch': True, 'matching_delivery_only_from_actual_new_source_run': True, 'new_source_head_not_assigned_here': True, 'new_delivery_sole_parent_must_be_actual_new_source_head': True, 'delivery_head_or_source_head_must_not_be_hand_edited': True},
        'cold': {'workflow': pin(core_bytes), 'original_script': cold_script, 'phase_count': 60, 'node_count': 479882, 'phase_workers': 2, 'archive_workers': 1, 'inner_seconds': 180, 'cleanup_seconds': 3, 'original_observer_seconds': 756, 'matching_new_thirteen_files_required': True, 'currently_qualified': False},
        'qualification_claims': {'source_controls_9': True, 'preseed_53': True, 'prepare_9': True, 'retained_original393': True, 'whole_cold_60': False, 'installed_package': False, 'measured_cold_speedup': False},
        'publication_authority': 'root coordinates one product freeze; this script only prepares source/data files',
    }
    dump('before-inventory.json', before)
    dump('after-inventory.json', after)
    dump('subtree-merkle.json', {'before': old_subtrees, 'after': subtrees})
    dump('actual-five-readback.json', reads)
    result = dump('SPEC.json', spec)
    print(json.dumps({'passed': True, 'spec': result, 'candidate_tree': new_tree, 'source_files': len(after), 'source_bytes': sum(r['bytes'] for r in after), 'changes': len(leaves), 'derivation_original_scripts': len(runs), 'cold_script': cold_script}, sort_keys=True))

if __name__ == '__main__':
    main()
