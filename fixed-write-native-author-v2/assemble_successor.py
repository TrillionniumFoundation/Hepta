"""Prepare the exact unlaunched author successor and packaging closure as data."""
from pathlib import Path
import ast
import base64
import copy
import difflib
import gzip
import hashlib
import json
import re
import shutil
import time

ROOT = Path(__file__).resolve().parent
OLD = Path('/workspace/scratch/a0c846c577cc/cold-fixed-writes-current-v1')
OLD_REQUEST = OLD/'native-authoring-v1'
SDIST = Path('/workspace/scratch/a0c846c577cc/f26-sdist-static-policy-fix-v1')
REMOTE_OLD = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v1'
REMOTE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v2'
METHOD = 'tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource'
TEST = 'tests/test_hia_agent_installed_resources.py'
HELPER = 'tools/hia_cold_fixed_write_groups.py'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def dumped(value):
    return (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()


def save(name, raw):
    path = ROOT/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return pin(raw)


def tree_hash(entries):
    items = []
    for row in entries:
        name = row['path'].encode()
        mode = '40000' if row['type'] == 'tree' else row['mode']
        items.append((name+(b'/' if row['type'] == 'tree' else b''),
                      mode.encode()+b' '+name+b'\0'+bytes.fromhex(row['sha'])))
    raw = b''.join(value for key, value in sorted(items))
    return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def definitions(raw):
    result = {}
    for node in ast.walk(ast.parse(raw)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            lines = raw.splitlines(keepends=True)
            result[(node.name, node.lineno)] = b''.join(lines[node.lineno-1:node.end_lineno])
    return result


def literal(node, values):
    if isinstance(node, ast.Constant):
        assert type(node.value) in (str, int, bool, type(None))
        return node.value
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        out = []
        for value in node.elts:
            if isinstance(value, ast.Starred): out.extend(literal(value.value, values))
            else: out.append(literal(value, values))
        return tuple(out) if isinstance(node, ast.Tuple) else out
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return literal(node.left, values)+literal(node.right, values)
    raise AssertionError(ast.dump(node))


def declarations(raw, names):
    nodes = {}
    for n in ast.parse(raw).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            nodes.setdefault(n.targets[0].id, []).append(n.value)
    values, visiting = {}, set()
    def get(name):
        if name in values: return values[name]
        assert name not in visiting and len(nodes[name]) == 1
        visiting.add(name)
        for dep in {n.id for n in ast.walk(nodes[name][0]) if isinstance(n, ast.Name)}: get(dep)
        values[name] = literal(nodes[name][0], values); visiting.remove(name)
        return values[name]
    for name in names: get(name)
    return values


def main():
    start = time.monotonic_ns()
    old_payload = json.loads((OLD_REQUEST/'payload.json').read_bytes())
    old_author = (OLD_REQUEST/'native_source_author.py').read_bytes()
    assert pin(old_author)['git_blob'] == '6188c68d56242fb6968346fa7b68e5ef9afb0fea'
    save('reference/author-v1.py', old_author)
    save('reference/REQUEST-v1.json', (OLD_REQUEST/'REQUEST.json').read_bytes())
    save('reference/payload-v1.json', (OLD_REQUEST/'payload.json').read_bytes())
    trees_raw = (OLD_REQUEST/'reference-trees.json').read_bytes()
    save('reference/reference-trees.json', trees_raw)
    for name in ('MANIFEST.in', TEST):
        save('before/'+name, (SDIST/'before'/name).read_bytes())
    root_manifest = (SDIST/'after/MANIFEST.in').read_bytes()
    assert pin(root_manifest)['git_blob'] == '1903d291d7af76eeb57846486b2a2648f625e35b'
    save('reference/root-static-policy-MANIFEST.in', root_manifest)
    for name in ('readback.json', 'read_and_prepare.py', 'forward.diff', 'inverse.diff'):
        save('reference/root-sdist-'+name, (SDIST/name).read_bytes())
    agent_raw = (SDIST/'before/hepta/hia_agent_contract.py').read_bytes()
    save('reference/hia_agent_contract.py', agent_raw)
    before_manifest = (ROOT/'before/MANIFEST.in').read_bytes()
    assert pin(before_manifest)['git_blob'] == '5bc74cd824f2a5e2da67d82b7f19c2d31c497a35'
    static_line = b'include tools/hia_core_static_policy.py\n'
    assert root_manifest.replace(static_line, b'') == before_manifest
    manifest_anchor = b'include tools/hia_cold_driver_frame.py\n'
    manifest_add = ('include '+HELPER+'\n').encode()
    assert root_manifest.count(manifest_anchor) == 1 and manifest_add not in root_manifest
    final_manifest = root_manifest.replace(manifest_anchor, manifest_anchor+manifest_add)
    save('candidate/MANIFEST.in', final_manifest)
    test_raw = (ROOT/'before'/TEST).read_bytes()
    assert pin(test_raw)['git_blob'] == 'c93d6b4889806194218ad0591ae69e1f895145a1'
    test_anchor = b"    'tools/hia_cold_driver_frame.py',\n"
    test_add = ("    '"+HELPER+"',\n").encode()
    assert test_raw.count(test_anchor) == 1 and test_add not in test_raw
    test_after = test_raw.replace(test_anchor, test_anchor+test_add)
    save('candidate/'+TEST, test_after)
    assert test_after.replace(test_add, b'') == test_raw
    assert final_manifest.replace(manifest_add, b'').replace(static_line, b'') == before_manifest
    before_functions = list(definitions(test_raw).values())
    after_functions = list(definitions(test_after).values())
    assert before_functions == after_functions
    method_bytes, = [b for b in before_functions if b.lstrip().startswith(('def '+METHOD.rsplit('.', 1)[1]+'(').encode())]
    save('reference/original-sdist-method.py.txt', method_bytes)
    save('candidate/original-sdist-method.py.txt', method_bytes)
    tree_before = ast.parse(test_raw); tree_after = ast.parse(test_after)
    added = []
    for node in tree_after.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SDIST_SUPPORT_FILES' for t in node.targets) and isinstance(node.value, ast.Tuple):
            added = [x for x in node.value.elts if isinstance(x, ast.Constant) and x.value == HELPER]
            assert len(added) == 1
            node.value.elts.remove(added[0])
    assert added and ast.dump(tree_before, include_attributes=False) == ast.dump(tree_after, include_attributes=False)
    payload = copy.deepcopy(old_payload)
    payload['schema'] = 'hepta.f26-cold-fixed-write-source-authoring.payload.v2'
    for row in payload['overlays']:
        oldpath = OLD/'before'/row['path']
        if oldpath.exists(): save('before/'+row['path'], oldpath.read_bytes())
        save('candidate/'+row['path'], row['content'].encode())
    for name, old, new in [('MANIFEST.in', before_manifest, final_manifest), (TEST, test_raw, test_after)]:
        payload['overlays'].append({'path': name, 'mode': '100644', 'before': pin(old),
                                    'candidate': pin(new), 'encoding': 'utf-8', 'content': new.decode()})
    expected = payload['overlays']+[payload['expected_policy_comparison_only'], payload['expected_contract_comparison_only']]
    assert len(expected) == 8 and len(payload['overlays']) == 6
    assert payload['expected_contract_comparison_only'] == old_payload['expected_contract_comparison_only']
    assert payload['expected_policy_comparison_only'] == old_payload['expected_policy_comparison_only']
    trees = json.loads(trees_raw)
    for obj in trees.values(): assert tree_hash(obj['tree']) == obj['sha'] and not obj['truncated']
    for row in expected:
        parent, leaf = row['path'].rsplit('/', 1) if '/' in row['path'] else ('root', row['path'])
        entries = trees[parent]['tree']; matches = [r for r in entries if r['path'] == leaf]
        assert len(matches) == (0 if row['before'] is None else 1)
        if matches:
            item = matches[0]
            assert item['sha'] == row['before']['git_blob'] and item['size'] == row['before']['bytes']
            item['sha'] = row['candidate']['git_blob']; item['size'] = row['candidate']['bytes']
        else:
            entries.append({'path': leaf, 'mode': '100644', 'type': 'blob',
                            'sha': row['candidate']['git_blob'], 'size': row['candidate']['bytes']})
    for name in ('examples/hia_bootstrap', 'docs', 'tools', 'tests', 'examples'):
        digest = tree_hash(trees[name]['tree'])
        parent, leaf = name.rsplit('/', 1) if '/' in name else ('root', name)
        next(r for r in trees[parent]['tree'] if r['path'] == leaf)['sha'] = digest
    payload['after_tree'] = tree_hash(trees['root']['tree'])
    payload['after_bytes'] = payload['before_bytes']+sum(r['candidate']['bytes']-(r['before']['bytes'] if r['before'] else 0) for r in expected)
    payload_raw = dumped(payload); save('payload.json', payload_raw)
    compressed = gzip.compress(payload_raw, compresslevel=9, mtime=0); save('payload.json.gz', compressed)
    carrier = dumped({'schema': 'hepta.f26-cold-fixed-write-source-authoring.data-carrier.v2',
                      'compression': 'gzip', 'payload': pin(payload_raw), 'compressed': pin(compressed),
                      'base64': base64.b64encode(compressed).decode()})
    save('payload-carrier.json', carrier)
    text = old_author.decode(); edits = []
    def edit(old, new, count=1):
        nonlocal text
        assert text.count(old) == count, (old, text.count(old), count)
        edits.append({'before': old, 'after': new, 'count': count}); text = text.replace(old, new)
    def constant(name, value):
        old = re.search('^'+name+r' = .+$', text, re.M).group()
        new = '{'+', '.join(repr(v) for v in sorted(value))+'}' if isinstance(value, set) else repr(value)
        edit(old, name+' = '+new)
    edit(REMOTE_OLD, REMOTE, text.count(REMOTE_OLD))
    edit('source-authoring-v1', 'source-authoring-v2', text.count('source-authoring-v1'))
    constant('OVERLAY_PATHS', {r['path'] for r in payload['overlays']})
    constant('PAYLOAD_PIN', pin(payload_raw)); constant('COMPRESSED_PIN', pin(compressed)); constant('CARRIER_PIN', pin(carrier))
    edit('assert len(rows) == 4 and {r["path"] for r in rows} == OVERLAY_PATHS',
         'assert len(rows) == 6 and {r["path"] for r in rows} == OVERLAY_PATHS')
    edit('hepta.f26-cold-fixed-write-source-authoring.data-carrier.v1', 'hepta.f26-cold-fixed-write-source-authoring.data-carrier.v2')
    edit('hepta.f26-cold-fixed-write-source-authoring.payload.v1', 'hepta.f26-cold-fixed-write-source-authoring.payload.v2')
    edit('hepta.cold-fixed-write.actual-native-source-authoring.v1', 'hepta.cold-fixed-write.actual-native-source-authoring.v2')
    edit('hepta.f26-fixed-write-source-authoring.complete-evidence-inventory.v1', 'hepta.f26-fixed-write-source-authoring.complete-evidence-inventory.v2')
    edit('"direct_reference_author_git_blob": "d22b48e90a080203f30fc8c5f4d93c5d8dbbb6e4"',
         '"direct_reference_author_git_blob": "6188c68d56242fb6968346fa7b68e5ef9afb0fea"')
    old_args = '["tests.test_hia_cold_codec_loops", "tests.test_hia_cold_driver_frame", "-v"]'
    new_args = '["tests.test_hia_cold_codec_loops", "tests.test_hia_cold_driver_frame", '+repr(METHOD)+', "-v"]'
    edit(old_args, new_args, 2)
    anchor = '        actual_policy_raw = physical(source / POLICY)[0]\n'
    extra = '''        source_test_raw = physical(source / "tests/test_hia_agent_installed_resources.py")[0]
        source_test_ast = ast.parse(source_test_raw)
        source_method = [node for node in ast.walk(source_test_ast)
                         if isinstance(node, ast.FunctionDef) and node.name == "test_sdist_manifest_explicitly_preserves_every_agent_resource"]
        assert len(source_method) == 1
        method = source_method[0]
        method_raw = b"".join(source_test_raw.splitlines(keepends=True)[method.lineno-1:method.end_lineno])
        assert pin(method_raw) == METHOD_PIN_PLACEHOLDER
        report["source_control_test_metadata"] = {
            "module_arguments": CONTROL_ARGUMENTS_PLACEHOLDER,
            "expected_methods": 9,
            "original_sdist_method": "tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource",
            "original_sdist_method_complete_bytes": pin(method_raw),
            "observer_module_after": pin(source_test_raw),
            "manifest_after": pin(physical(source / "MANIFEST.in")[0]),
            "complete_original_sdist_method_and_assertions_unchanged": True,
            "sdist_support_tuple_explicitly_extended_one_new_helper": True,
        }
'''.replace('METHOD_PIN_PLACEHOLDER', repr(pin(method_bytes))).replace('CONTROL_ARGUMENTS_PLACEHOLDER', new_args)
    edit(anchor, extra+anchor)
    author = text.encode(); ast.parse(author); save('native_source_author.py', author)
    inverse = text
    for row in reversed(edits):
        assert inverse.count(row['after']) == row['count']
        inverse = inverse.replace(row['after'], row['before'])
    assert inverse.encode() == old_author
    save('author-inverse-edits.json', dumped(edits))
    save('author-forward.patch', ''.join(difflib.unified_diff(old_author.decode().splitlines(True), text.splitlines(True), fromfile='6188/native_source_author.py', tofile='v2/native_source_author.py')).encode())
    product_diffs = []
    for name in ['MANIFEST.in', TEST]:
        a = (ROOT/'before'/name).read_bytes(); b = (ROOT/'candidate'/name).read_bytes()
        product_diffs.append(''.join(difflib.unified_diff(a.decode().splitlines(True), b.decode().splitlines(True), fromfile='before/'+name, tofile='after/'+name)))
    save('two-added-product-paths.patch', ''.join(product_diffs).encode())
    contract = (ROOT/'candidate/tools/hia_selfhost_contract.py').read_bytes()
    imported_names = set()
    for n in ast.parse(test_after).body:
        if isinstance(n, ast.ImportFrom) and n.module == 'tools.hia_selfhost_contract': imported_names.update(a.name for a in n.names)
    values = declarations(contract, imported_names)
    names = {'DISCOVERY_FILES','NATIVE_SOURCE_FILES','SOURCE_BUILD_FILES','COMPILER_BUILD_FILES','PUBLICATION_BUILD_FILES',
             'BACKEND_BUILD_FILES','EMITTER_BUILD_FILES','BYTE_WRAPPER_BUILD_FILES','MACHINE_OBJECT_BUILD_FILES',
             'EXECUTION_OBSERVATION_BUILD_FILES','CONTINUATION_BUILD_FILES'}
    agent = declarations(agent_raw, names)
    resources = tuple('docs/'+x for x in agent['DISCOVERY_FILES'])
    for name in names-{'DISCOVERY_FILES'}: resources += agent[name]
    supports = [n.value for n in ast.parse(test_after).body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'SDIST_SUPPORT_FILES' for t in n.targets)]
    assert len(supports) == 2 and ast.unparse(supports[1]) == 'tuple(dict.fromkeys(SDIST_SUPPORT_FILES))'
    support = tuple(dict.fromkeys(literal(supports[0], values)))
    declared = [line.removeprefix('include ') for line in final_manifest.decode().splitlines() if line.startswith('include ')]
    assert len(resources) == 346 and len(support) == 1899 and len(declared) == 2245
    assert set(resources).isdisjoint(support) and set(declared) == set(resources)|set(support)
    assert len(declared) == len(resources)+len(support) == len(set(declared))
    assert HELPER in support and HELPER not in resources
    authority_raw = Path('/tmp/hia-f26-derivation-original-outcomes-a0c846c577cc-v1/frozen-native-authority.json').read_bytes()
    authority = json.loads(authority_raw)
    assert len(authority['paths']) == 1897 and not set(authority['paths']) & {r['path'] for r in payload['overlays']}
    assert pin(authority_raw)['git_blob'] == '00d211523e5998e2f942d48e83772a731d2ce167'
    save('reference/frozen-native-authority.json', authority_raw)
    report = {'schema': 'hepta.fixed-write.sdist-author-successor-static-review.v2',
              'passed': True, 'previous_author': pin(old_author), 'successor_author': pin(author),
              'full_author_inverse_edits': len(edits), 'full_inverse_recovers_6188': True,
              'all_product_paths': [{k: r[k] for k in ('path','before','candidate')} for r in expected],
              'payload': pin(payload_raw), 'compressed_payload': pin(compressed), 'carrier': pin(carrier),
              'expected_source_tree': payload['after_tree'], 'expected_source_files': payload['after_files'],
              'expected_source_bytes': payload['after_bytes'], 'original_sdist_method': pin(method_bytes),
              'all_test_module_function_bodies_byte_unchanged': len(before_functions),
              'test_module_full_ast_inverse_exact': True, 'root_static_policy_manifest_fix': pin(root_manifest),
              'resource_count': len(resources), 'sdist_support_count': len(support), 'manifest_count': len(declared),
              'exact_original_resource_set_and_count_predicates_statically_satisfied': True,
              'actual_original_method_not_yet_run_in_complete_candidate_checkout': True,
              'native_authority_membership': 1897, 'host_overlays_disjoint_native_authority': True,
              'source_control_budget_seconds': 60, 'source_control_cleanup_seconds': 3,
              'original_native_preseed_and_prepare_budgets_unchanged': True,
              'original_native_driver_and_contract_expected_bytes_unchanged_from_v1_candidate': True,
              'native_executed': False, 'elapsed_ns': time.monotonic_ns()-start}
    save('successor-static-review.json', dumped(report))
    print(json.dumps({k: report[k] for k in ('passed','successor_author','payload','carrier','expected_source_tree','expected_source_bytes','full_author_inverse_edits','elapsed_ns')}, sort_keys=True))


if __name__ == '__main__':
    main()
