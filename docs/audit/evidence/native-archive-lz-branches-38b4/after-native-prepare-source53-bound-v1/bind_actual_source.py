"""Bind original source53 to actual second normal package outputs; data only."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
NORMAL = BASE.parent / 'normal-after-prepare-original-001'
ORIGINAL = NORMAL / 'original'
M = runpy.run_path(str(BASE / 'bind_source53_actual_normal_data.py'))
require, pin, document = M['require'], M['pin'], M['document']
templates = M['templates'](BASE / 'observe_source53_unbound.py', BASE / 'source53_workflow_unbound.yml')
HEAD = '27cf72205df9af0c740f13c1f54acc078ee2b0df'
TREE = '21d6514982d9a055a45e321b7de81a98d41835b2'
PARENT = 'eef512b1173168e3dac589ffc03b816ce419d3df'
INPUT_TREE = '0591696d1114d0eb275c7137e6e144d52d2f44fc'
OLD_BRANCH = 'audit/hia-final-common-source53-actions-38b4-v1'
BRANCH = 'audit/hia-after-prepare-source53-actions-38b4-v1'
api = document((HERE / 'API_RAW_TEXTS.json').read_bytes())
commit_raw, tree_raw = api['FINAL_COMMIT_API'].encode(), api['FINAL_TREE_API'].encode()
commit = document(commit_raw)
require(commit['sha'] == HEAD and commit['tree']['sha'] == TREE
        and [p['sha'] for p in commit['parents']] == [PARENT], 'actual final commit metadata differs')
normal_source = {'head': PARENT, 'tree': INPUT_TREE, 'files': 11342, 'bytes': 709247002}
reader_raw = (ORIGINAL / 'published-data/READBACK.json').read_bytes()
result_raw = (ORIGINAL / 'normal-author-001/RESULT.json').read_bytes()
before_raw = (ORIGINAL / 'normal-author-001/BEFORE.json').read_bytes()
after_raw = (ORIGINAL / 'normal-author-001/AFTER_CONTROLS.json').read_bytes()
reader, result = document(reader_raw), document(result_raw)
require(reader['status'] == 'ORIGINAL_NORMAL_PASS_DATA_PUBLISHED'
        and reader['source'] == normal_source, 'actual normal package not accepted')
for key in ('original_success_accepted', 'data_integrity_passed', 'publication_complete',
            'complete_success_protocol_verified', 'complete_input_map_verified',
            'input_tree_index_verified', 'input_raw_commit_verified', 'retained_raw_commit_verified',
            'preflight_verified', 'complete_original_byte_and_physical_recheck'):
    require(reader[key] is True, 'normal data protocol incomplete: ' + key)
for key in ('capture_errors', 'validation_errors', 'publication_errors', 'retained_data_errors'):
    require(reader[key] == [], 'normal data errors: ' + key)
env = reader['environment']
require(env['GITHUB_REPOSITORY'] == 'TrillionniumFoundation/Hepta'
        and env['GITHUB_REF'] == 'refs/heads/audit/hia-after-normal53-package-38b4-v1'
        and env['GITHUB_RUN_ID'] == '49653875265' and env['GITHUB_RUN_ATTEMPT'] == '1'
        and env['GITHUB_SHA'] == '0c59dbecc694cd06379a1994feaf98b13fc2e77d', 'normal origin differs')
require(reader['original_result']['pin'] == pin(result_raw)
        and reader['source_maps']['BEFORE.json']['pin'] == pin(before_raw)
        and reader['source_maps']['AFTER_CONTROLS.json']['pin'] == pin(after_raw), 'original normal data pins differ')
require(result['status'] == 'PASS' and result['source_input'] == PARENT
        and result['source_tree'] == INPUT_TREE and result['source_input_files'] == 11342
        and result['native_vm_install_or_worker_executed'] is False, 'actual normal result differs')
require(result['tests'] == {'tests_run': 8, 'failures': 0, 'errors': 0, 'skipped': 0, 'successful': True}
        and result['tests'] == reader['tests'], 'original eight controls differ')
require(set(result['stages']) == {'generate', 'check', 'controls'}, 'normal stage inventory differs')
for name, row in result['stages'].items():
    require(reader['stages'][name]['original_owner'] == row and row['successful'] is True
            and row['returncode'] == 0 and row['timed_out'] is False and row['timeout_seconds'] == 180
            and row['cleanup_grace_seconds'] == [3, 3] and row['root_process_reaped'] is True
            and row['exception'] is None and row['cleanup_errors'] == []
            and row['residual_process_group_after_root_wait'] is False
            and row['process_group_present_after_cleanup'] is False, 'normal original owner differs: ' + name)
before, after = M['source_map'](before_raw), M['source_map'](after_raw)
require(len(before) == 11342 and sum(r['bytes'] for r in before.values()) == 709247002
        and M['merkle'](before)[0] == INPUT_TREE, 'normal complete input identity differs')
generated = M['GENERATED']
changed = sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n))
require(changed == sorted(generated) == result['changed_after_generation']
        and set(after)-set(before) == set(generated[1:]) and not set(before)-set(after)
        and result['check_changes'] == result['control_changes'] == [], 'normal source changes differ')
output_pins = {}
for name in generated:
    raw = (ORIGINAL / 'normal-author-001/outputs' / name).read_bytes()
    output_pins[name] = pin(raw)
    require(output_pins[name] == result['generated_outputs'][name] == reader['generated_outputs'][name]
            == {k: after[name][k] for k in ('bytes', 'sha256', 'git_blob')}, 'actual generated output differs')
directories = M['check_tree'](tree_raw, after, TREE)
require(len(after) == reader['generated_source_files'] == 11344
        and sum(r['bytes'] for r in after.values()) == reader['generated_source_bytes'] == 722051693
        and reader['generated_tree'] == TREE, 'actual final source totals differ')
authority_raw = (BASE / 'native-binding-inputs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes()
contract_raw = (BASE.parent / 'normal61-original-review-001/original/generated/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
for path, raw in ((M['AUTHORITY_PATH'], authority_raw), (M['CONTRACT_PATH'], contract_raw)):
    require(pin(raw) == {k: after[path][k] for k in ('bytes', 'sha256', 'git_blob')}, 'native relation file differs')
require(pin(contract_raw)['git_blob'] == '2fa1194ce6553599acf497cb2a426aa2dbf67139', 'actual produced native contract differs')
authority, contract = document(authority_raw), document(contract_raw)
require(pin(authority_raw)['sha256'] == M['AUTHORITY_SHA256'] and len(authority['paths']) == 1913
        and len(set(authority['paths'])) == 1913 and not set(generated) & set(authority['paths']), 'native authority differs')
native = contract['source_identity']['files']
require(type(native) is dict and len(native) == 1912
        and set(native) == set(authority['paths']) - {M['CONTRACT_PATH']}, 'complete native contract domain differs')
native_changed = sorted(name for name, old in native.items() if after[name]['sha256'] != old)
require(native_changed == [], 'this source is not synchronized with actual native contract')
binding = {'head': HEAD, 'tree': TREE, 'source_count': 11344, 'source_bytes': 722051693,
           'pending_native_contract': {k: pin(contract_raw)[k] for k in ('bytes', 'sha256')},
           'expected_changed_native_inputs': native_changed}
old_source = templates['observer'].decode()
replacements = [('    "'+k+'": None,', '    "'+k+'": '+repr(binding[k])+',')
                for k in ('head', 'tree', 'source_count', 'source_bytes')]
replacements += [('PENDING_NATIVE_CONTRACT_PIN = None', 'PENDING_NATIVE_CONTRACT_PIN = '+repr(binding['pending_native_contract'])),
                 ('EXPECTED_CHANGED_NATIVE_INPUTS = None', 'EXPECTED_CHANGED_NATIVE_INPUTS = []'),
                 (OLD_BRANCH, BRANCH)]
new_source = old_source
for old, new in replacements:
    require(new_source.count(old) == 1, 'nonunique observer binding')
    new_source = new_source.replace(old, new, 1)
restored = new_source
for old, new in reversed(replacements):
    require(restored.count(new) == 1, 'nonunique observer inverse binding')
    restored = restored.replace(new, old, 1)
require(restored == old_source, 'complete observer inverse differs')
functions = lambda text: [(n.name, ast.get_source_segment(text, n)) for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)]
require(functions(old_source) == functions(new_source) and len(functions(old_source)) == 9, 'original nine function bodies differ')
require(new_source.encode()[-1068:] == templates['observer'][-1068:], 'original complete finally tail differs')
owner_start = new_source.index('\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]') + 1
owner_end = new_source.index('    report["passed"] = True\n', owner_start) + len('    report["passed"] = True\n')
owner = new_source[owner_start:owner_end].encode()
require({'bytes': len(owner), 'sha256': hashlib.sha256(owner).hexdigest()} == M['OWNER'], 'original 180+3+3 owner differs')
old_workflow = templates['workflow'].decode()
require(old_workflow.count('UNBOUND_FINAL_SOURCE53_COMMIT') == 1
        and old_workflow.count('hia-final-common-source53-actions-38b4-v1') == 2, 'workflow slots differ')
new_workflow = old_workflow.replace('UNBOUND_FINAL_SOURCE53_COMMIT', HEAD).replace(
    'hia-final-common-source53-actions-38b4-v1', 'hia-after-prepare-source53-actions-38b4-v1')
require(new_workflow.replace(HEAD, 'UNBOUND_FINAL_SOURCE53_COMMIT').replace(
    'hia-after-prepare-source53-actions-38b4-v1', 'hia-final-common-source53-actions-38b4-v1') == old_workflow, 'workflow inverse differs')
review = {'schema': 'hia.after-prepare-actual-final-source53-binding-review.v1', 'status': 'BOUND_NOT_ACTIVATED',
          'bindings': binding, 'runner_branch': BRANCH, 'six_actual_input_bindings_and_runner_branch_only': True,
          'normal_origin': {'run': 49653875265, 'job': 152933761614, 'attempt': 1,
                            'runner_head': '0c59dbecc694cd06379a1994feaf98b13fc2e77d'},
          'actual_final_commit_api_pin': pin(commit_raw), 'actual_final_recursive_tree_pin': pin(tree_raw),
          'actual_final_commit_raw_reread_by_mapper': False, 'final_commit_sole_parent': PARENT,
          'normal_reader_pin': pin(reader_raw), 'normal_result_pin': pin(result_raw),
          'normal_before_pin': pin(before_raw), 'normal_after_pin': pin(after_raw),
          'root_original_complete_readback_pin': pin((NORMAL / 'ROOT_READBACK.json').read_bytes()),
          'generated_outputs': output_pins, 'native_contract_pin': pin(contract_raw),
          'complete_final_git_merkle_and_all_entries_verified': True, 'final_directories': directories,
          'all_1912_native_input_digests_matched': True, 'prior_native_execution_reused': False,
          'complete_observer_and_workflow_inverse': True, 'whole_original_functions_equal': 9,
          'original_owner': M['OWNER'], 'original_finally_bytes': 1068, 'original_finally_sha256': M['TAIL_SHA256'],
          'original_selectors': 9, 'expected_tests': 53, 'source53_passed': False,
          'native_executed': False, 'whole_cold_qualified': False, 'workflow_activated': False,
          'scope': 'Read actual normal data, three complete outputs, complete final Git tree and native contract. The unchanged source observer must read the raw checkout commit and all physical source payloads. No product code was imported or executed by this data binder.'}
out = HERE / 'bound'
require(not out.exists(), 'unique bound output directory already exists')
out.mkdir(mode=0o700)
outputs = {'observe_current1913.py': new_source.encode(), 'hia-current1913-source.yml': new_workflow.encode(),
           'SOURCE.diff': ''.join(difflib.unified_diff(old_source.splitlines(True), new_source.splitlines(True),
                         fromfile='original-unbound/observe_current1913.py', tofile='bound/observe_current1913.py')).encode(),
           'WORKFLOW.diff': ''.join(difflib.unified_diff(old_workflow.splitlines(True), new_workflow.splitlines(True),
                         fromfile='original-unbound/workflow.yml', tofile='bound/workflow.yml')).encode()}
review['runner_files'] = {name: pin(data) for name, data in outputs.items() if not name.endswith('.diff')}
outputs['BINDING_REVIEW.json'] = (json.dumps(review, indent=2, sort_keys=True)+'\n').encode()
for name, raw in outputs.items(): (out / name).write_bytes(raw)
print(json.dumps({'status': review['status'], 'bindings': binding, 'files': {n: pin(b) for n,b in outputs.items()}}, sort_keys=True))
