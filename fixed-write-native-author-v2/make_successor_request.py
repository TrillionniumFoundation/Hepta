"""Make and independently check the exact source-author successor request."""
from pathlib import Path
import ast
import base64
import copy
import gzip
import hashlib
import json
import shutil
import time
import yaml

ROOT = Path(__file__).resolve().parent
OLD = Path('/workspace/scratch/a0c846c577cc/cold-fixed-writes-current-v1/native-authoring-v1')
REMOTE_OLD = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v1'
REMOTE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2'
METHOD = 'tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def save(name, value):
    raw = (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()
    path = ROOT/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    return pin(raw)


def replace_strings(value):
    if isinstance(value, dict): return {key: replace_strings(item) for key, item in value.items()}
    if isinstance(value, list): return [replace_strings(item) for item in value]
    if isinstance(value, str): return value.replace(REMOTE_OLD, REMOTE).replace('source-authoring-v1/evidence', 'source-authoring-v2/evidence')
    return value


def main():
    started = time.monotonic_ns()
    review = json.loads((ROOT/'successor-static-review.json').read_bytes())
    assert review['passed'] and not review['native_executed']
    original = json.loads((OLD/'REQUEST.json').read_bytes())
    assert pin((OLD/'REQUEST.json').read_bytes())['git_blob'] == '41df0afbef61decbb41edcfd4c4fa615b7042995'
    request = replace_strings(original)
    request['schema'] = 'hepta.f26-current-only-fixed-writes.reviewable-native-author-request.v2'
    request['supersedes_unexecuted_author_request'] = {
        'request': pin((OLD/'REQUEST.json').read_bytes()),
        'author': pin((ROOT/'reference/author-v1.py').read_bytes()),
        'reason': 'Original F26 Source33 revealed one missing static-policy sdist declaration; retain that exact fix and explicitly declare the new fixed-write helper.',
        'prior_author_never_launched': True}
    request['directory_process_start']['idempotency_key'] = 'hia-f26-cold-fixed-write-directories-a0c846c577cc-v2'
    request['author_process_start']['idempotency_key'] = 'hia-f26-cold-fixed-write-source-authoring-a0c846c577cc-v2'
    request['directory_request'] = save('directories-process-start.json', request['directory_process_start'])
    request['author_request'] = save('author-process-start.json', request['author_process_start'])
    for row in request['create_only_transfers']:
        row.update(pin((ROOT/row['local_file']).read_bytes()))
    request['cpu_window_precondition']['exact_prior_job'] = '1a241a2b71a-e37d-a291'
    request['cpu_window_precondition']['prior_original_five_v2_request_git_blob'] = '378af5d83562dbe3646b333b57f331d82d97b5a3'
    controls = request['stages'][0]
    assert controls['label'] == 'cold-fixed-write-source-controls' and controls['methods'] == 8
    controls['test_targets'] = controls.pop('modules') + [METHOD]
    controls['methods'] = 9
    controls['original_sdist_method_complete_bytes'] = review['original_sdist_method']
    controls['original_sdist_method_all_assertions_unchanged'] = True
    controls['sdist_support_tuple_adds_only_new_host_helper'] = True
    controls['original_resource_count'] = 346
    controls['complete_sdist_support_count'] = 1899
    controls['complete_explicit_manifest_count'] = 2245
    expected = request['expected_author_output']
    expected.update(source_bytes=review['expected_source_bytes'], source_tree=review['expected_source_tree'],
                    product_paths=8, host_overlay_paths=6)
    request['additional_source_changes_from_v1'] = {
        'MANIFEST.in': 'Retain the exact root-reviewed 40-byte static-policy declaration and add the fixed-write helper once.',
        'tests/test_hia_agent_installed_resources.py': 'Add only the fixed-write helper to SDIST_SUPPORT_FILES; every original function body stays byte-identical.',
        'all_8_product_paths': review['all_product_paths'],
        'whole_test_module_function_bodies_unchanged': review['all_test_module_function_bodies_byte_unchanged'],
        'original_sdist_failure_job': 145094544439, 'original_sdist_failure_artifact': 15855885104,
        'original_failure_result_retained': True}
    protocol = request['later_qualification']
    assert protocol.pop('baseline_original_delivery_not_yet_claimed_fully_read') is True
    protocol['baseline_original_delivery_complete_custody'] = {
        'commit': '76354535bdb109390a128d0aad1169163092396d',
        'tree': '1b45b85c28967c05844d1fec603e0cf7e7aa08ea',
        'custody': 'f8e33bbc98a9226ed1e2a2fafe5ea96606b96ba5',
        'original_delivery_artifact': 15850054283, 'original_evidence_artifact': 15849757904,
        'all_original_members': 1020, 'all_original_raw_bytes': 228250149,
        'complete_delivery_inputs': 13, 'only_manifests_change_from_frozen_source': 2,
        'six_original_reports_bound': True, 'whole_sixty_phase_cold_qualification_claimed': False}
    for name in ('reference-inputs', 'original-derivation-scripts'):
        dest = ROOT/name
        if not dest.exists(): shutil.copytree(OLD/name, dest)
    shutil.copyfile(OLD/'original-cold-step7.sh', ROOT/'original-cold-step7.sh')
    protocol_pin = save('original-derivation-and-paired-cold-protocol.json', protocol)
    request_pin = save('REQUEST.json', request)

    author = (ROOT/'native_source_author.py').read_bytes()
    old_author = (ROOT/'reference/author-v1.py').read_bytes()
    assert pin(author) == review['successor_author'] and pin(old_author) == review['previous_author']
    inverse = author.decode()
    edits = json.loads((ROOT/'author-inverse-edits.json').read_bytes())
    for row in reversed(edits):
        assert inverse.count(row['after']) == row['count']
        inverse = inverse.replace(row['after'], row['before'])
    assert inverse.encode() == old_author
    old_ast = ast.parse(old_author); new_ast = ast.parse(author)
    stable_functions = ('pin', 'save', 'physical', 'unique_object', 'reject_constant', 'data_json',
                        'write_exact', 'leaves', 'complete_tree', 'comparison_bytes')
    for name in stable_functions:
        a = next(n for n in old_ast.body if isinstance(n, ast.FunctionDef) and n.name == name)
        b = next(n for n in new_ast.body if isinstance(n, ast.FunctionDef) and n.name == name)
        assert ast.get_source_segment(old_author.decode(), a) == ast.get_source_segment(author.decode(), b)
    old_owners = [n for n in ast.walk(old_ast) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'run_owned']
    new_owners = [n for n in ast.walk(new_ast) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'run_owned']
    assert len(old_owners) == len(new_owners) == 1
    assert ast.dump(old_owners[0], include_attributes=False) == ast.dump(new_owners[0], include_attributes=False)
    constants = {}
    for node in new_ast.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try: constants[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError): pass
    carrier_raw = (ROOT/'payload-carrier.json').read_bytes()
    assert pin(carrier_raw) == constants['CARRIER_PIN'] == review['carrier']
    carrier = json.loads(carrier_raw); compressed = base64.b64decode(carrier['base64'], validate=True)
    assert pin(compressed) == carrier['compressed'] == constants['COMPRESSED_PIN']
    payload_raw = gzip.decompress(compressed)
    assert payload_raw == (ROOT/'payload.json').read_bytes()
    assert pin(payload_raw) == carrier['payload'] == constants['PAYLOAD_PIN'] == review['payload']
    payload = json.loads(payload_raw)
    assert len(payload['overlays']) == 6 and {r['path'] for r in payload['overlays']} == constants['OVERLAY_PATHS']
    for row in payload['overlays']:
        raw = row['content'].encode()
        assert pin(raw) == row['candidate'] and raw == (ROOT/'candidate'/row['path']).read_bytes()
        if row['path'].endswith('.py'): ast.parse(raw)
    assert payload['base_commit'] == constants['HEAD'] == request['baseline']['head']
    assert payload['base_tree'] == constants['TREE'] == request['baseline']['tree']
    assert payload['after_files'] == 8603 and payload['after_bytes'] == expected['source_bytes']
    assert payload['after_tree'] == expected['source_tree']
    for key in ('expected_policy_comparison_only','expected_contract_comparison_only'):
        assert payload[key]['write_to_source_permitted'] is False and payload[key]['path'] not in constants['OVERLAY_PATHS']
    calls = [n for n in ast.walk(new_ast) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'module']
    assert [(ast.literal_eval(n.args[0]), ast.literal_eval(n.args[3]) if len(n.args) == 4 else 60) for n in calls] == [
        ('cold-fixed-write-source-controls',60), ('native-preseed',180), ('native-source-prepare',180)]
    assert ast.literal_eval(calls[0].args[2]) == controls['test_targets']+['-v']
    for call, before in zip(calls[1:], [n for n in ast.walk(old_ast) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'module'][1:]):
        assert ast.dump(call, include_attributes=False) == ast.dump(before, include_attributes=False)
    launch = request['author_process_start']
    assert launch['timeout_seconds'] == 1200 and launch['host'] == 'rog'
    assert launch['args'] == ['-I','-B',REMOTE+'/request/native_source_author.py','--source',REMOTE+'/source',
                              '--output',REMOTE+'/source-authoring-v2/evidence','--payload-carrier',REMOTE+'/request/payload-carrier.json']
    assert not {'env','cpu_quota_percent','memory_max_bytes','nice'} & set(launch)
    for row in request['create_only_transfers']:
        assert row['expected_version'] == 'absent' and row['remote_path'] == REMOTE+'/request/'+row['local_file']
        assert pin((ROOT/row['local_file']).read_bytes()) == {k: row[k] for k in ('bytes','sha256','git_blob')}
    workflow = (ROOT/'reference-inputs/.github/workflows/hia-native-source-derivation.yml').read_bytes()
    assert pin(workflow) == protocol['original_derivation_workflow']
    job = yaml.safe_load(workflow)['jobs']['derive-components']
    assert job['timeout-minutes'] == protocol['original_job_minutes'] == 20
    for row in protocol['all_original_steps']:
        actual = job['steps'][row['ordinal']]
        raw = (ROOT/row['file']).read_bytes()
        assert raw == actual['run'].encode() and pin(raw) == row['complete_original_script']
        assert row['original_if'] == actual.get('if') and row['original_env'] == actual.get('env', {})
    unchanged_protocol = copy.deepcopy(protocol); del unchanged_protocol['baseline_original_delivery_complete_custody']
    old_protocol = copy.deepcopy(original['later_qualification']); del old_protocol['baseline_original_delivery_not_yet_claimed_fully_read']
    assert unchanged_protocol == old_protocol
    assert request['original_size_predicates'] == original['original_size_predicates']
    result = {'schema': 'hepta.fixed-write.native-request-pure-data-preflight.v2', 'passed': True,
              'elapsed_ns': time.monotonic_ns()-started, 'author': pin(author), 'request': request_pin,
              'carrier': pin(carrier_raw), 'payload': pin(payload_raw), 'protocol': protocol_pin,
              'full_inverse_edits': len(edits), 'all_ten_trust_functions_complete_bytes_unchanged': True,
              'original_process_owner_call_complete_ast_unchanged': True,
              'native_preseed_prepare_call_complete_ast_unchanged': True,
              'all_original_fourteen_derivation_scripts_complete_bytes_unchanged': True,
              'all_original_cold_protocol_and_workload_fields_unchanged': True,
              'all_original_capacity_predicates_unchanged': True,
              'explicit_source_test_targets': controls['test_targets'], 'expected_source_method_count': 9,
              'all_original_resource_method_assertions_complete_bytes_unchanged': True,
              'source_author_native_executed': False, 'actual_source_controls_executed': False,
              'native_delivery_executed': False, 'paired_cold_executed': False,
              'no_remote_tool_called': True, 'old_v1_author_not_launched': True}
    report_pin = save('request-preflight.json', result)
    print(json.dumps({'passed': True, 'request': request_pin, 'report': report_pin,
                      'author': pin(author), 'elapsed_ns': result['elapsed_ns']}, sort_keys=True))


if __name__ == '__main__':
    main()
