"""Independent exact successor review: original sdist repair plus fixed-write author."""
import ast
import base64
import copy
import gzip
import hashlib
import json
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
WORK = HERE.parent.parent
SOURCE = Path('/tmp/hia-f26-fixed-write-native-author-v2-a0c846c577cc')
PRIOR = HERE.parent / 'native-authoring-v1'
SDIST_METHOD = 'tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource'


def pin(b):
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()}


def tree_hash(rows):
    entries = []
    for row in rows:
        assert '/' not in row['path'] and row['type'] in ('blob', 'tree')
        name = row['path'].encode()
        mode = '40000' if row['type'] == 'tree' else row['mode']
        assert mode in ('40000', '100644', '100755')
        entries.append((name + (b'/' if row['type'] == 'tree' else b''),
                        mode.encode() + b' ' + name + b'\0' + bytes.fromhex(row['sha'])))
    raw = b''.join(row[1] for row in sorted(entries))
    return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def functions(raw):
    return [(n.name, ast.get_source_segment(raw.decode(), n)) for n in ast.walk(ast.parse(raw))
            if isinstance(n, ast.FunctionDef)]


def main():
    started = time.monotonic_ns()
    old_author = (SOURCE / 'reference/author-v1.py').read_bytes()
    author = (SOURCE / 'native_source_author.py').read_bytes()
    request_raw = (SOURCE / 'REQUEST.json').read_bytes()
    request = json.loads(request_raw)
    old_request = json.loads((SOURCE / 'reference/REQUEST-v1.json').read_bytes())
    assert pin(old_author)['git_blob'] == '6188c68d56242fb6968346fa7b68e5ef9afb0fea'
    assert pin(author)['git_blob'] == 'db9663fc4d5e44548d1441d44cca7a3012155462'
    assert pin(request_raw)['git_blob'] == 'ccce6e298f4e8ea84f4f3f0f58605614aed81313'
    prior_review = (HERE.parent / 'root-native-review-v1/root-review.json').read_bytes()
    assert pin(prior_review)['git_blob'] == 'a8a17d4a5744a49846d9d7c39ea30bb1f624de2b'
    assert json.loads(prior_review)['author'] == pin(old_author)
    edits = json.loads((SOURCE / 'author-inverse-edits.json').read_bytes())
    assert len(edits) == 14
    value = old_author.decode()
    for edit in edits:
        assert value.count(edit['before']) == edit['count']
        value = value.replace(edit['before'], edit['after'])
    assert value.encode() == author
    for edit in reversed(edits):
        assert value.count(edit['after']) == edit['count']
        value = value.replace(edit['after'], edit['before'])
    assert value.encode() == old_author
    old_functions = dict(functions(old_author))
    new_functions = dict(functions(author))
    trust = ('pin', 'save', 'physical', 'unique_object', 'reject_constant', 'data_json',
             'write_exact', 'leaves', 'complete_tree', 'comparison_bytes')
    assert all(old_functions[name] == new_functions[name] for name in trust)
    old_tree, new_tree = ast.parse(old_author), ast.parse(author)
    def calls(tree, name):
        return [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name) and n.func.id == name]
    assert [ast.dump(n) for n in calls(old_tree, 'run_owned')] == [ast.dump(n) for n in calls(new_tree, 'run_owned')]
    old_calls = calls(old_tree, 'module')
    new_calls = calls(new_tree, 'module')
    assert len(old_calls) == len(new_calls) == 3
    assert [ast.dump(n) for n in old_calls[1:]] == [ast.dump(n) for n in new_calls[1:]]
    assert ast.literal_eval(new_calls[0].args[2]) == ['tests.test_hia_cold_codec_loops', 'tests.test_hia_cold_driver_frame', SDIST_METHOD, '-v']
    constants = {}
    for node in new_tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                constants[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                pass
    carrier_raw = (SOURCE / 'payload-carrier.json').read_bytes()
    carrier = json.loads(carrier_raw)
    compressed = base64.b64decode(carrier['base64'], validate=True)
    raw = gzip.decompress(compressed)
    payload = json.loads(raw)
    assert pin(carrier_raw) == constants['CARRIER_PIN']
    assert pin(compressed) == constants['COMPRESSED_PIN'] == carrier['compressed']
    assert pin(raw) == constants['PAYLOAD_PIN'] == carrier['payload']
    assert raw == (SOURCE / 'payload.json').read_bytes()
    prior_payload = json.loads((SOURCE / 'reference/payload-v1.json').read_bytes())
    prior_rows = {r['path']: r for r in prior_payload['overlays'] + [prior_payload['expected_policy_comparison_only'], prior_payload['expected_contract_comparison_only']]}
    rows = payload['overlays'] + [payload['expected_policy_comparison_only'], payload['expected_contract_comparison_only']]
    assert len(rows) == 8 and len(payload['overlays']) == 6
    assert {r['path'] for r in rows} == constants['OVERLAY_PATHS'] | {constants['POLICY'], constants['CONTRACT']}
    assert {r['path'] for r in rows} - set(prior_rows) == {'MANIFEST.in', 'tests/test_hia_agent_installed_resources.py'}
    assert payload['preserved_f26_paths'] == prior_payload['preserved_f26_paths']
    for row in rows:
        assert pin(row['content'].encode()) == row['candidate']
        if row['path'] in prior_rows:
            assert row == prior_rows[row['path']]
        if row['path'] in constants['OVERLAY_PATHS']:
            assert (SOURCE / 'candidate' / row['path']).read_bytes() == row['content'].encode()
        else:
            assert row['write_to_source_permitted'] is False
    assert {r['path'] for r in rows if r['before'] is None} == {'tools/hia_cold_fixed_write_groups.py'}
    assert payload['base_commit'] == constants['HEAD'] == request['baseline']['head'] == '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
    assert payload['base_tree'] == constants['TREE'] == request['baseline']['tree'] == 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
    assert payload['before_files'] == 8602 and payload['after_files'] == 8603
    assert payload['after_bytes'] == payload['before_bytes'] + sum(r['candidate']['bytes'] - (r['before']['bytes'] if r['before'] else 0) for r in rows) == 563934058
    trees = json.loads((SOURCE / 'reference/reference-trees.json').read_bytes())
    assert len(trees) == 6
    for record in trees.values():
        assert not record['truncated'] and tree_hash(record['tree']) == record['sha']
    assert trees['root']['sha'] == payload['base_tree']
    changed = copy.deepcopy(trees)
    for row in rows:
        parent, name = row['path'].rsplit('/', 1) if '/' in row['path'] else ('root', row['path'])
        entries = changed[parent]['tree']
        match = [entry for entry in entries if entry['path'] == name]
        assert bool(match) == (row['before'] is not None) and len(match) <= 1
        if match:
            assert match[0]['sha'] == row['before']['git_blob'] and match[0]['size'] == row['before']['bytes']
            assert match[0]['mode'] == '100644' and match[0]['type'] == 'blob'
            match[0].update(sha=row['candidate']['git_blob'], size=row['candidate']['bytes'])
        else:
            entries.append({'path': name, 'mode': '100644', 'type': 'blob', 'sha': row['candidate']['git_blob'], 'size': row['candidate']['bytes']})
    recomputed = {}
    for name in ('docs', 'tools', 'tests', 'examples/hia_bootstrap', 'examples', 'root'):
        if name == 'examples':
            next(r for r in changed[name]['tree'] if r['path'] == 'hia_bootstrap')['sha'] = recomputed['examples/hia_bootstrap']
        if name == 'root':
            for child in ('docs', 'tools', 'tests', 'examples'):
                next(r for r in changed[name]['tree'] if r['path'] == child)['sha'] = recomputed[child]
        recomputed[name] = tree_hash(changed[name]['tree'])
    assert recomputed['root'] == payload['after_tree'] == request['expected_author_output']['source_tree'] == '54b331580154dbe37902e4cba9ac246a026d9b46'
    manifest_before = (SOURCE / 'before/MANIFEST.in').read_bytes()
    manifest_after = (SOURCE / 'candidate/MANIFEST.in').read_bytes()
    root_manifest = (WORK / 'f26-sdist-static-policy-fix-v1/after/MANIFEST.in').read_bytes()
    assert pin(root_manifest)['git_blob'] == '1903d291d7af76eeb57846486b2a2648f625e35b'
    helper_line = b'include tools/hia_cold_fixed_write_groups.py\n'
    assert manifest_after.count(helper_line) == 1 and manifest_after.replace(helper_line, b'') == root_manifest
    assert root_manifest.replace(b'include tools/hia_core_static_policy.py\n', b'') == manifest_before
    test_before = (SOURCE / 'before/tests/test_hia_agent_installed_resources.py').read_bytes()
    test_after = (SOURCE / 'candidate/tests/test_hia_agent_installed_resources.py').read_bytes()
    test_line = b"    'tools/hia_cold_fixed_write_groups.py',\n"
    assert test_after.count(test_line) == 1 and test_after.replace(test_line, b'') == test_before
    original_functions = functions(test_before)
    assert functions(test_after) == original_functions and len(original_functions) == 33
    method_name = SDIST_METHOD.rsplit('.', 1)[1]
    method = next(n for n in ast.walk(ast.parse(test_after)) if isinstance(n, ast.FunctionDef) and n.name == method_name)
    method_raw = b''.join(test_after.splitlines(keepends=True)[method.lineno - 1:method.end_lineno])
    assert pin(method_raw)['git_blob'] == 'a85c2e3d33626424fc98c0074d12adefd2acdad4'
    assert (SOURCE / 'reference/original-sdist-method.py.txt').read_bytes() == method_raw
    protocol = request['later_qualification']
    old_protocol = old_request['later_qualification']
    added_protocol = set(protocol) - set(old_protocol)
    removed_protocol = set(old_protocol) - set(protocol)
    assert added_protocol == {'baseline_original_delivery_complete_custody'}
    assert removed_protocol == {'baseline_original_delivery_not_yet_claimed_fully_read'}
    assert old_protocol['baseline_original_delivery_not_yet_claimed_fully_read'] is True
    assert {k: v for k, v in protocol.items() if k not in added_protocol} == {k: v for k, v in old_protocol.items() if k not in removed_protocol}
    for row in protocol['all_original_steps']:
        assert (SOURCE / row['file']).read_bytes() == (PRIOR / row['file']).read_bytes()
        assert pin((SOURCE / row['file']).read_bytes()) == row['complete_original_script']
    assert len(protocol['all_original_steps']) == 14
    assert (SOURCE / 'original-cold-step7.sh').read_bytes() == (PRIOR / 'original-cold-step7.sh').read_bytes()
    assert request['original_size_predicates'] == old_request['original_size_predicates']
    assert request['acceptance'] == old_request['acceptance']
    assert request['production_or_installed_image_mutation'] is False
    assert request['already_denied_unrelated_experiments_retried'] is False
    remote = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2'
    assert request['owned_task_root'] == remote
    launch = request['author_process_start']
    assert launch == json.loads((SOURCE / 'author-process-start.json').read_bytes())
    assert launch['cwd'] == remote and launch['executable'] == '/usr/bin/python3' and launch['host'] == 'rog' and launch['timeout_seconds'] == 1200
    assert launch['idempotency_key'] == 'hia-f26-cold-fixed-write-source-authoring-a0c846c577cc-v2'
    assert launch['args'] == ['-I', '-B', remote + '/request/native_source_author.py', '--source', remote + '/source', '--output', remote + '/source-authoring-v2/evidence', '--payload-carrier', remote + '/request/payload-carrier.json']
    directory = json.loads((SOURCE / 'directories-process-start.json').read_bytes())
    assert directory == request['directory_process_start']
    old_directory = copy.deepcopy(old_request['directory_process_start'])
    for key in ('cwd', 'idempotency_key'):
        old_directory[key] = old_directory[key].replace('-v1', '-v2')
    old_directory['args'] = [a.replace('-v1', '-v2') for a in old_directory['args']]
    assert directory == old_directory
    assert len(request['create_only_transfers']) == 2
    for transfer in request['create_only_transfers']:
        assert transfer['expected_version'] == 'absent'
        assert transfer['remote_path'] == remote + '/request/' + transfer['local_file']
        assert pin((SOURCE / transfer['local_file']).read_bytes()) == {k: transfer[k] for k in ('bytes', 'sha256', 'git_blob')}
    report = {
        'schema': 'hepta.fixed-write-sdist.exact-author-root-review.v2',
        'status': 'SOURCE_AUTHOR_SUCCESSOR_REVIEW_PASS', 'author': pin(author), 'request': pin(request_raw),
        'prior_root_review': pin(prior_review), 'full_forward_inverse_edit_count': 14,
        'unchanged_trust_functions': list(trust), 'all_original_run_owned_calls_identical': True,
        'original_native_preseed_prepare_calls_identical': True,
        'source_control_addition': SDIST_METHOD, 'unchanged_original_resource_test_function_count': 33,
        'original_sdist_method': pin(method_raw), 'original_static_policy_manifest_repair_retained': True,
        'added_fixed_write_helper_explicit_sdist_declarations': 2,
        'candidate_trees': recomputed, 'source_paths': 8, 'host_overlays': 6,
        'unchanged_v1_candidate_source_rows': 6, 'actual_candidate_source_tests_run_by_reader': False,
        'actual_native_author_executed_by_reader': False,
        'source_author_execution_granted_after_original_five_window_release': True,
        'later_delivery_and_paired_launch_pins_pending_actual_native_outputs': True,
        'unchanged_original_derivation_scripts': 14, 'original_abba_budgets_preserved': True,
        'first_reader_obsolete_delivery_flag_failure_retained': True,
        'whole_native_stack_qualified': False, 'elapsed_ns': time.monotonic_ns() - started,
    }
    (HERE / 'root-review.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
