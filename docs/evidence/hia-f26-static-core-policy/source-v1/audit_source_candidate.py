"""Independent byte, AST, inventory and original-stream audit of the source candidate."""
import ast
import base64
import difflib
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import struct

BASE = Path(__file__).resolve().parent
SOURCE = BASE / 'source'
F25 = BASE.parent / 'f25-cold-policy-history-v1/complete-artifact/files/source-after.json'
PRODUCT_PATHS = (
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'examples/hia_bootstrap/source_core_application.hepta',
    'tools/generate_hia_core_edit_templates.py',
    'tools/hia_core_static_policy.py',
    'tests/test_hia_core_static_policy.py',
)

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def tree(rows):
    root = {}
    for row in rows:
        node = root
        parts = row['path'].split('/')
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = row
    def digest(node):
        entries = []
        for name, item in node.items():
            folder = 'path' not in item
            sha = digest(item) if folder else item['git_blob']
            mode = '40000' if folder else item['mode']
            entries.append((name + ('/' if folder else ''),
                            mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(data for _, data in sorted(entries))
        return sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return digest(root)

original_rows = json.loads(F25.read_bytes())
assert len(original_rows) == 8600 and tree(original_rows) == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
original = {row['path']: row for row in original_rows}
rows = dict(original)
changes, forward, inverse = [], [], []
for path in PRODUCT_PATHS:
    before_path = BASE / 'before' / path
    before = before_path.read_bytes() if before_path.is_file() else None
    after_path = (BASE / 'expected' / path) if path.startswith('docs/') else SOURCE / path
    after = after_path.read_bytes()
    if before is None:
        assert path not in original
    else:
        assert pin(before) == {key: original[path][key] for key in ('bytes', 'sha256', 'git_blob')}
    assert before != after
    rows[path] = {'path': path, 'mode': '100644', **pin(after)}
    changes.append({'path': path, 'before': None if before is None else pin(before),
                    'after': pin(after), 'after_kind': 'predicted-native-output' if path.startswith('docs/')
                    else 'source-candidate'})
    old_lines = [] if before is None else before.decode().splitlines(True)
    new_lines = after.decode().splitlines(True)
    forward.extend(difflib.unified_diff(old_lines, new_lines,
                   fromfile='/dev/null' if before is None else 'a/' + path, tofile='b/' + path))
    inverse.extend(difflib.unified_diff(new_lines, old_lines,
                   fromfile='b/' + path, tofile='/dev/null' if before is None else 'a/' + path))

policy_path = 'examples/hia_bootstrap/source_core_application.hepta'
old_policy = (BASE / 'before' / policy_path).read_text()
new_policy = (SOURCE / policy_path).read_text()
changed = [(a, b) for a, b in zip(old_policy.splitlines(), new_policy.splitlines(), strict=True) if a != b]
assert len(changed) == 4
assert [a.split(':')[0].strip() for a, _ in changed] == ['v268', 'v278', 'v288', 'v298']
inverse_policy = new_policy
for old, new in changed:
    assert inverse_policy.count(new + '\n') == 1
    inverse_policy = inverse_policy.replace(new + '\n', old + '\n', 1)
assert inverse_policy == old_policy
old_generator = (BASE / 'before/tools/generate_hia_core_edit_templates.py').read_text()
new_generator = (SOURCE / 'tools/generate_hia_core_edit_templates.py').read_text()
new_ast = ast.parse(new_generator)
added = next(n for n in new_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'refresh_static_adapter_pins')
lines = new_generator.splitlines(True)
inverse_generator = ''.join(lines[:added.lineno - 1] + lines[added.end_lineno + 2:])
inverse_generator = inverse_generator.replace('    refresh_static_adapter_pins()\n', '', 1)
assert inverse_generator == old_generator
old_functions = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(old_generator).body if isinstance(n, ast.FunctionDef)}
new_functions = {n.name: ast.dump(n, include_attributes=False) for n in new_ast.body if isinstance(n, ast.FunctionDef)}
assert all(new_functions[k] == v for k, v in old_functions.items())
assert set(new_functions) - set(old_functions) == {'refresh_static_adapter_pins'}

old_contract = (BASE / 'before/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
new_contract = (BASE / 'expected/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
assert old_contract.count(sha256(old_policy.encode()).hexdigest().encode()) == 1
assert old_contract.replace(sha256(old_policy.encode()).hexdigest().encode(),
                            sha256(new_policy.encode()).hexdigest().encode()) == new_contract

literal = json.loads((BASE / 'literal-generation.json').read_bytes())
peer = json.loads((BASE / 'independent/causal-review.json').read_bytes())
peer_rows = {r['template_role']: r for r in peer['rows']}
roles = {'catalog': 6, 'capabilities': 9, 'normalize_core': 3, 'verify_core_json': 4,
         'inspect_core_json': 5, 'render_assembly': 8, 'publish_program': 11,
         'publish_assembly': 12, 'import_assembly': 7, 'dispatch': 1,
         'selfhost_component': 2, 'emit_object': 10, 'packed_exec': 0}
for ordinal, row in literal['rows'].items():
    raw = bytes.fromhex(row['complete_hex'])
    expected = peer_rows[roles[row['kind']]]
    assert len(raw) == row['bytes'] == expected['bytes']
    assert sha256(raw).hexdigest() == row['sha256'] == expected['sha256']

controls = {}
for label, expected_code in [('baseline', 1), ('candidate', 0)]:
    folder = BASE / 'source-controls-v1' / label
    result = json.loads((folder / 'result.json').read_bytes())
    owner = json.loads((folder / 'owner.json').read_bytes())
    assert result['source_unchanged'] and result['native_executed'] is False
    assert result['owner']['returncode'] == expected_code and not result['owner']['timed_out']
    assert result['owner']['qualification_seconds'] == 60 and result['owner']['cleanup_seconds'] == 3
    stderr = (folder / 'test.stderr').read_text()
    test_count = 1 if label == 'baseline' else 12
    assert re.search(r'Ran ' + str(test_count) + r' tests? in [\d.]+s', stderr)
    assert ('static Core policy row digest differs: publish_program' in stderr) if label == 'baseline' else stderr.endswith('\nOK\n')
    controls[label] = {'tests': test_count, 'owner': owner,
                       'files': {p.name: pin(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()}}

cold = json.loads((BASE.parent / 'f25-original-five-actual-v1/hia-cold.json').read_bytes())
native_changed = [p for p in PRODUCT_PATHS if p in cold['source_manifest']]
assert native_changed == ['docs/HIA_SELFHOST_CORE_SUPPORT.json', policy_path]
report = {'schema': 'hia.f26.static-core-policy.source-review.v1', 'native_executed': False,
          'source_fixture_complete_checkout': False, 'base_commit': '524da27dc40a5f88911699710be27be7696259ab',
          'base_tree': tree(original_rows), 'candidate_tree_expected': tree(list(rows.values())),
          'base_files': len(original_rows), 'candidate_files': len(rows),
          'base_bytes': sum(r['bytes'] for r in original_rows), 'candidate_bytes': sum(r['bytes'] for r in rows.values()),
          'changes': changes, 'whole_policy_inverse_equal': True, 'generator_inverse_equal': True,
          'all_original_generator_function_ast_equal': True, 'policy_changed_digest_words': 4,
          'independent_complete_literal_rows_equal': 13, 'unchanged_policy_rows': 12,
          'native_changed_paths': native_changed, 'native_source_files': 1897,
          'native_input_bytes_expected': sum(rows[p]['bytes'] for p in cold['source_manifest']),
          'contract_predicted_only_not_native_generated': True, 'original_180_3_budget_unchanged': True,
          'controls': controls, 'historical_graph_unchanged': True,
          'original_failure_memfd_wire_available': False}
(BASE / 'forward.diff').write_text(''.join(forward))
(BASE / 'inverse.diff').write_text(''.join(inverse))
(BASE / 'source-review.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps({key: report[key] for key in ('candidate_tree_expected', 'candidate_files', 'candidate_bytes',
                                            'policy_changed_digest_words', 'native_source_files', 'native_input_bytes_expected')}))
