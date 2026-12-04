"""Build a reviewable source-author request; never execute its native stages."""
import ast
import base64
import copy
import difflib
import gzip
import hashlib
import json
from pathlib import Path

B = Path('/tmp/hia-d30-cold-private-dictionary-source-v2-a0c846c577cc')
OUT = B / 'native-producer-request-v2'
OUT.mkdir(mode=0o700, exist_ok=False)
REMOTE = '/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1'
HEAD = 'cebadcf62caa95c50ba989751963c5edc82b42de'
TREE = 'a9d166a94f1398bee7841a74c4b65b53fece69af'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
POLICY = 'examples/hia_bootstrap/cold_qualification_driver.hepta'
OVERLAYS = ['tests/test_hia_cold_codec_loops.py',
            'tools/generate_hia_cold_qualification_driver.py',
            'tools/hia_cold_codec_loops.py']

def pin(raw):
    if isinstance(raw, str):
        raw = raw.encode()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def save(name, raw):
    if not isinstance(raw, bytes):
        raw = raw.encode() if isinstance(raw, str) else (json.dumps(raw, indent=2, sort_keys=True) + '\n').encode()
    p = OUT / name
    assert not p.exists(), name
    p.write_bytes(raw)
    assert p.read_bytes() == raw
    return {'path': name, **pin(raw)}

original = (B / 'native_source_author_f27_v2.py').read_text()
assert pin(original)['git_blob'] == 'db9663fc4d5e44548d1441d44cca7a3012155462'
original_ast = ast.parse(original)
pure = {'hashlib': hashlib}
for name in ('complete_tree', 'leaves'):
    node = next(x for x in original_ast.body if isinstance(x, ast.FunctionDef) and x.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<pinned-pure-data-helper>', 'exec'), pure)
complete_tree, leaves = pure['complete_tree'], pure['leaves']
constants = {n.targets[0].id: ast.literal_eval(n.value) for n in original_ast.body
             if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id in ('REFERENCE_BLOBS', 'PAYLOAD_PIN', 'COMPRESSED_PIN', 'CARRIER_PIN', 'EXPECTED_CONTRACT_PIN')}
old_carrier_raw = (B / 'original-native-carrier-v2.json').read_bytes()
assert pin(old_carrier_raw) == constants['CARRIER_PIN']
old_carrier = json.loads(old_carrier_raw)
old_compressed = base64.b64decode(old_carrier['base64'], validate=True)
assert pin(old_compressed) == constants['COMPRESSED_PIN']
old_payload_raw = gzip.decompress(old_compressed)
assert pin(old_payload_raw) == constants['PAYLOAD_PIN']
old_payload = json.loads(old_payload_raw)

before = json.loads((B / 'original393-plan/baseline-inventory.json').read_bytes())
assert len(before) == 8603 and sum(x['bytes'] for x in before) == 563979288
assert complete_tree(before) == TREE
before_map = {x['path']: x for x in before}
for name, digest in constants['REFERENCE_BLOBS'].items():
    assert before_map[name]['git_blob'] == digest, name

old_contract = (B / 'reference' / CONTRACT).read_bytes()
old_policy = (B / 'reference' / POLICY).read_bytes()
policy = (B / 'candidate' / POLICY).read_bytes()
assert pin(old_contract)['git_blob'] == 'ca8a76d4edfb7a5d49dfcdb8a67cfe43e4145de1'
assert pin(old_policy)['git_blob'] == 'eaca98dec1ceb08eec65d49a5ea26d3d14c35572'
assert pin(policy)['git_blob'] == 'd14a6eb11ab9fefd7db348af5f43e2ff1d694f94'
old_digest = pin(old_policy)['sha256'].encode()
new_digest = pin(policy)['sha256'].encode()
assert old_contract.count(old_digest) == 1
comparison_contract = old_contract.replace(old_digest, new_digest, 1)
assert comparison_contract.replace(new_digest, old_digest, 1) == old_contract
assert leaves(json.loads(old_contract), json.loads(comparison_contract)) == [['source_identity', 'files', POLICY]]
contract_pin = pin(comparison_contract)
contract_comparison_record = save('expected-contract.comparison-only.json', comparison_contract)

overlays = []
for path in OVERLAYS:
    old = (B / 'reference' / path).read_bytes()
    new = (B / 'candidate' / path).read_bytes()
    assert pin(old)['git_blob'] == before_map[path]['git_blob']
    ast.parse(new)
    overlays.append({'path': path, 'mode': '100644', 'encoding': 'utf-8',
                     'before': pin(old), 'candidate': pin(new), 'content': new.decode()})
native_paths = json.loads((B / 'qa-reference/docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
assert len(native_paths) == 1897 and len(set(native_paths)) == 1897
assert not set(OVERLAYS) & set(native_paths)
assert {CONTRACT, POLICY} <= set(native_paths)
after_map = copy.deepcopy(before_map)
for row in overlays:
    after_map[row['path']] = {'path': row['path'], 'mode': row['mode'], **row['candidate']}
for path, raw in ((CONTRACT, comparison_contract), (POLICY, policy)):
    after_map[path] = {'path': path, 'mode': '100644', **pin(raw)}
after = [after_map[path] for path in sorted(after_map)]
after_tree = complete_tree(after)
assert len(after) == 8603
assert sum(x['bytes'] for x in after) == 563981613

preserved = sorted(set(old_payload['preserved_f26_paths']) | {
    'MANIFEST.in', 'tests/test_hia_agent_installed_resources.py', 'tools/hia_selfhost_contract.py',
    'tools/hia_current_source_generation.py', 'tools/hia_native_cold_caller_history.py',
    'tools/hia_frozen_component_sources.py', 'tests/hia_native_cold_original_fixture.py',
    'tools/hia_cold_fixed_write_groups.py'})
assert all(path in before_map for path in preserved)
assert set(preserved).isdisjoint(set(OVERLAYS) | {POLICY, CONTRACT})
payload = {'schema': 'hepta.d30-cold-private-dictionary-source-authoring.payload.v1',
           'base_commit': HEAD, 'base_tree': TREE, 'before_files': len(before),
           'before_bytes': sum(x['bytes'] for x in before), 'after_files': len(after),
           'after_bytes': sum(x['bytes'] for x in after), 'after_tree': after_tree,
           'overlays': overlays, 'preserved_d30_paths': preserved,
           'contract_changed_leaves': [POLICY],
           'expected_contract_comparison_only': {'path': CONTRACT, 'mode': '100644',
               'encoding': 'utf-8', 'content': comparison_contract.decode(),
               'before': pin(old_contract), 'candidate': contract_pin, 'write_to_source_permitted': False},
           'expected_policy_comparison_only': {'path': POLICY, 'mode': '100644',
               'encoding': 'utf-8', 'content': policy.decode(), 'before': pin(old_policy),
               'candidate': pin(policy), 'write_to_source_permitted': False}}
payload_raw = (json.dumps(payload, indent=2, sort_keys=True) + '\n').encode()
compressed = gzip.compress(payload_raw, compresslevel=9, mtime=0)
carrier = {'schema': 'hepta.d30-cold-private-dictionary-source-authoring.data-carrier.v1',
           'compression': 'gzip', 'payload': pin(payload_raw), 'compressed': pin(compressed),
           'base64': base64.b64encode(compressed).decode()}
carrier_raw = (json.dumps(carrier, indent=2, sort_keys=True) + '\n').encode()
save('payload.json', payload_raw)
save('payload.json.gz', compressed)
carrier_record = save('payload-carrier.json', carrier_raw)
save('expected-full-source-inventory.comparison-only.json', after)

author = original
edits = []
def replace(before_text, after_text, expected=1, reason='source binding'):
    global author
    count = author.count(before_text)
    assert count == expected, (before_text, count, expected)
    offsets = []
    start = 0
    while True:
        where = author.find(before_text, start)
        if where < 0:
            break
        offsets.append(where)
        start = where + len(before_text)
    after_offsets = [offset + i * (len(after_text) - len(before_text)) for i, offset in enumerate(offsets)]
    author = author.replace(before_text, after_text)
    edits.append({'before': before_text, 'after': after_text, 'occurrences': count,
                  'after_offsets': after_offsets, 'reason': reason})

replace('Author current-only fixed writes from exact F26; no cold qualification is inherited.',
        'Author private dictionary access from exact D30; no cold qualification is inherited.')
replace("HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'", 'HEAD = ' + repr(HEAD))
replace("TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'", 'TREE = ' + repr(TREE))
replace("Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1/frozen-source')", 'Path(' + repr(REMOTE + '/reference') + ')')
old_remote = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2'
replace(old_remote, REMOTE, expected=3)
replace("NEW_PATHS = {'tools/hia_cold_fixed_write_groups.py'}", 'NEW_PATHS = set()')
old_overlay_line = next(line for line in original.splitlines() if line.startswith('OVERLAY_PATHS = '))
replace(old_overlay_line, 'OVERLAY_PATHS = {' + ', '.join(repr(x) for x in OVERLAYS) + '}')
for name, value in [('PAYLOAD_PIN', pin(payload_raw)), ('COMPRESSED_PIN', pin(compressed)),
                    ('CARRIER_PIN', pin(carrier_raw)), ('EXPECTED_CONTRACT_PIN', contract_pin)]:
    old_line = next(line for line in original.splitlines() if line.startswith(name + ' = '))
    replace(old_line, name + ' = ' + repr(value), reason='exact complete payload or comparison-only pin')
replace('hepta.f26-cold-fixed-write-source-authoring.data-carrier.v2', carrier['schema'])
replace('hepta.f26-cold-fixed-write-source-authoring.payload.v2', payload['schema'])
replace('== 8602', '== 8603', expected=3)
replace('== 563875787', '== 563979288', expected=3)
replace('len(rows) == 6 and', 'len(rows) == 3 and')
replace('hepta.cold-fixed-write.actual-native-source-authoring.v2', 'hepta.cold-private-dictionary.actual-native-source-authoring.v1')
replace('"direct_reference_author_git_blob": "6188c68d56242fb6968346fa7b68e5ef9afb0fea"',
        '"direct_reference_author_git_blob": "db9663fc4d5e44548d1441d44cca7a3012155462"')
replace('c73bd2c42d194b5c2f90da10678c98e9a6d83ade', '50e74dd2ead0eda0012ae8cb3dc1de8fc7822c83')
replace('hepta.f26.fixed-write.actual-hosted-source-export.v1', 'hepta.d30.private-dictionary.actual-hosted-source-export.v1', expected=2)
replace('"sdist_support_tuple_explicitly_extended_one_new_helper": True',
        '"original_sdist_support_and_manifest_unchanged": True', reason='all packaging paths are preserved in this successor')
replace('"new_helper_and_all_original_hosted_sources_bound"', '"all_original_hosted_sources_bound"')
replace('preserved_f26_paths', 'preserved_d30_paths', expected=2)
replace('f26_nominal_and_history_source_pins_preserved', 'd30_nominal_history_and_packaging_source_pins_preserved')
replace('hepta.cold-fixed-write.complete-authoring-before-after.v1', 'hepta.cold-private-dictionary.complete-authoring-before-after.v1')
replace('hepta.f26-fixed-write-source-authoring.complete-evidence-inventory.v2', 'hepta.d30-private-dictionary-source-authoring.complete-evidence-inventory.v1')
ast.parse(author)
inverse = author
for edit in reversed(edits):
    assert len(edit['after_offsets']) == edit['occurrences']
    for offset in reversed(edit['after_offsets']):
        assert inverse[offset:offset + len(edit['after'])] == edit['after'], edit
        inverse = inverse[:offset] + edit['before'] + inverse[offset + len(edit['after']):]
assert inverse == original

def funcs(text):
    raw_lines = text.splitlines(keepends=True)
    return {node.name: ''.join(raw_lines[node.lineno-1:node.end_lineno])
            for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}
old_funcs, new_funcs = funcs(original), funcs(author)
trusted = ['pin', 'save', 'physical', 'unique_object', 'reject_constant', 'data_json',
           'write_exact', 'leaves', 'complete_tree', 'comparison_bytes']
assert all(old_funcs[name] == new_funcs[name] for name in trusted)
def calls(text, name):
    return [ast.dump(n, include_attributes=False) for n in ast.walk(ast.parse(text))
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]
assert calls(original, 'run_owned') == calls(author, 'run_owned')
assert calls(original, 'module') == calls(author, 'module')
assert calls(original, 'complete_tree') == calls(author, 'complete_tree')
author_record = save('native_source_author.py', author)
save('author-forward.patch', ''.join(difflib.unified_diff(original.splitlines(True), author.splitlines(True),
       fromfile='reference/native_source_author_f27_v2.py', tofile='candidate/native_source_author_d30.py')))
save('author-inverse-edits.json', {'reference': pin(original), 'candidate': pin(author),
                                'edits': edits, 'whole_inverse_equals_original': True})

request = {'host': 'pocket4', 'executable': '/usr/bin/python3',
           'args': ['-I', '-B', REMOTE + '/request/native_source_author.py',
                    '--source', REMOTE + '/source', '--output', REMOTE + '/source-authoring-v2/evidence',
                    '--payload-carrier', REMOTE + '/request/payload-carrier.json'],
           'cwd': REMOTE, 'timeout_seconds': 1200,
           'idempotency_key': 'hia-d30-private-dictionary-native-source-author-a0c846c577cc-v1'}
request_record = save('author-process-start.json', request)
baseline_source = json.loads((B / 'source-base-proof.json').read_text())
model_source = json.loads((B / 'source-and-packaging-review.json').read_text())
source_review = {'schema': 'hepta.d30-private-dictionary-native-author-source-review.v1',
    'native_executed': False, 'reference_author': pin(original), 'candidate_author': pin(author),
    'all_edits_full_inverse': True, 'edit_count': len(edits),
    'ten_trusted_functions_complete_bytes_unchanged': {name: pin(old_funcs[name]) for name in trusted},
    'run_owned_calls_complete_ast_unchanged': True, 'all_original_module_calls_complete_ast_unchanged': True,
    'all_complete_tree_calls_complete_ast_unchanged': True,
    'before_files': len(before), 'before_bytes': sum(x['bytes'] for x in before), 'before_tree': TREE,
    'after_files_comparison_only': len(after), 'after_bytes_comparison_only': sum(x['bytes'] for x in after),
    'after_tree_comparison_only': after_tree,
    'three_overlay_paths': OVERLAYS, 'five_expected_product_paths': sorted(OVERLAYS + [CONTRACT, POLICY]),
    'zero_new_source_paths': True, 'native_authority_membership_unchanged': len(native_paths),
    'only_changed_native_source_leaf': POLICY, 'expected_contract_leaf_changes': [['source_identity', 'files', POLICY]],
    'expected_contract_is_read_only_comparison_not_product': contract_comparison_record,
    'original_preseed_prepare_owner_authority_and_archive_blob_guards': constants['REFERENCE_BLOBS'],
    'original_three_stage_budgets': [[60, 3], [180, 3], [180, 3]],
    'original_source_control_targets': ['tests.test_hia_cold_codec_loops', 'tests.test_hia_cold_driver_frame',
        'tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource'],
    'original_source_control_methods': 9, 'local_full_inverse_controls_already_passed': 6,
    'original_three_codec_method_bodies_unchanged': True,
    'source_control_write_set': [POLICY], 'original_mechanical_packer_generation_must_compare_complete_old_bytes': True,
    'contract_stays_original_until_actual_native_prepare': True,
    'prepare_development_metadata_only': ['examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'],
    'hosted_export_contract_not_generated': True,
    'source_reconstruction_reader_and_131_authority_unchanged': True,
    'packaging_and_fixed_write_helper_bytes_unchanged': True,
    'whole_393_tests_not_yet_run': True,
    'whole_native_cold_qualification_not_granted': True,
    'specialized_worker43_or_dynamic_write_alias_address_experiments': False}
source_review_record = save('source-review.json', source_review)
original_request = json.loads((B / 'native_source_request_f27_v2.json').read_text())
stages = copy.deepcopy(original_request['stages'])
stages[0]['sdist_support_tuple_adds_only_new_host_helper'] = False
stages[0]['original_sdist_support_and_manifest_unchanged'] = True
stages[0]['cold_private_dictionary_helper_existing_module'] = True
later = {'original393_after_actual_contract': {'selectors': 47, 'tests': 393, 'seconds': 900,
    'cleanup_seconds': 3, 'workflow_minutes': 30, 'outer_seconds': 1800,
    'exact_controller_requires_actual_fifth_contract_and_full_candidate_inventory': True},
    'native_delivery_and_whole_cold_require_followup_actual_product_pins': True,
    'whole_cold_phases': 60, 'whole_cold_nodes': 479882, 'phase_workers': 2, 'archive_workers': 1,
    'each_cold_seconds': 180, 'each_cleanup_seconds': 3, 'original_observer_seconds': 756,
    'no_case_results_reused': True, 'no_drop_os_caches': True, 'performance_gain_claimed': False}
spec = {'schema': 'hepta.d30-private-dictionary.reviewable-native-source-author-request.v1',
    'status': 'PREPARED_NOT_LAUNCHED', 'repository': 'TrillionniumFoundation/Hepta',
    'owned_task_root': REMOTE, 'baseline': {'head': HEAD, 'tree': TREE, 'files': len(before),
        'bytes': sum(x['bytes'] for x in before), 'read_only_reference': REMOTE + '/reference',
        'physical_modes': {'100644': '0644', '100755': '0755'}},
    'materialization_required': {'original_failed_before_clone': '1a2435906ea-e37d-bf82',
        'successor_clone_seconds': 180, 'cleanup_seconds': 3, 'outer_seconds': 600,
        'must_verify_all_8603_leaves_and_nine_stamps': True},
    'direct_reference_author': pin(original), 'original_author_request': pin((B / 'native_source_request_f27_v2.json').read_bytes()),
    'create_only_transfers': [{**record, 'local_file': record['path'], 'remote_path': REMOTE + '/request/' + record['path'],
                              'expected_version': 'absent'} for record in [author_record, carrier_record]],
    'author_process_start': request, 'author_request': request_record,
    'source_review': source_review_record, 'stages': stages,
    'expected_author_output': {'product_paths': 5, 'host_overlay_paths': 3, 'source_files': len(after),
        'source_bytes': sum(x['bytes'] for x in after), 'source_tree_comparison_only': after_tree,
        'contract_comparison_only': contract_pin, 'native_authority_paths': 1897,
        'native_source_bytes': sum(after_map[path]['bytes'] for path in native_paths),
        'native_source_leaf_changed': [POLICY], 'native_authority_membership_unchanged': True},
    'acceptance': copy.deepcopy(original_request['acceptance']),
    'original_size_predicates': {'expected_development_core_document_bytes': 1045181,
        'tracked_original_core_document_boundary_bytes': 1048576, 'remaining_bytes': 3395,
        'capacity_changes': False, 'native_machine_encoding_projection_flat_and_packer_actual_bytes_required': True,
        'pure_development_document_success_is_not_native_image_admission': True},
    'scope': {'private_codec_dictionary_only': True, 'original_buffer_bytes': 4194304, 'dictionary_slots': 8192,
        'all_failed_attempts_overlap_backrefs_original_semantics_retained': True,
        'original_checker_admission_and_memory_bounds_unchanged': True,
        'previous_rejected_specialized_worker43_or_dynamic_alias_address_experiments_retried': False,
        'previous_auto_review_rejection_verbatim_not_recovered': True,
        'native_execution_needs_this_concrete_request_review': True},
    'source_model_clarification': {'122880_operations': 'Each comparison checks eight affected bytes including six neighbors; full 4 MiB comparison occurs once after the loop.',
        '333_pack_lz_cases': 'Every completed model invocation compares all 4 MiB.',
        'native_performance_claimed': False},
    'cpu_window_precondition': 'Source49 short source profile terminal and cleanup; no concurrent native qualification.',
    'transfer_readback': copy.deepcopy(original_request['transfer_readback']),
    'later_qualification': later, 'native_executed_by_this_request_yet': False,
    'frozen_source_head_or_root_branch_moved': False, 'production_or_installed_image_mutation': False}
spec_record = save('REQUEST.json', spec)
print(json.dumps({'author': author_record, 'request': spec_record, 'source_review': source_review_record,
                  'carrier': carrier_record, 'candidate_tree_comparison_only': after_tree,
                  'expected_contract_comparison_only': contract_pin, 'native_executed': False,
                  'trusted_functions': len(trusted), 'edits': len(edits)}, sort_keys=True))
