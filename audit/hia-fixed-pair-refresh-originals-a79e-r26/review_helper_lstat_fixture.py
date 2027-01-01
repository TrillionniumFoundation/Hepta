import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path('/tmp/hia-root-recovered-a79e-r23')
candidate = json.loads((ROOT / 'helper-lstat-source-candidate.json').read_bytes())

def fingerprint(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def nodes(source):
    result = {}
    def visit(items, prefix=''):
        for node in items:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = prefix + node.name
                result[name] = node
                if isinstance(node, ast.ClassDef):
                    visit(node.body, name + '.')
    visit(ast.parse(source).body)
    return result

target = 'SourceImportBindingTests.test_one_fresh_type_capture_preserves_root_and_selected_package_sources'
sources = {}
for field, name in [('before', 'helper-before.py'), ('after', 'helper-after.py'), ('helper', 'helper-production.py')]:
    raw = (ROOT / name).read_bytes()
    assert fingerprint(raw) == {key: candidate[field][key] for key in ('bytes', 'sha256', 'git_blob')}
    if 'text' in candidate[field]:
        assert raw == candidate[field]['text'].encode('utf-8')
    compile(raw, name, 'exec')
    sources[field] = raw

assert candidate['base_commit'] == 'a568484798b8236f026b3cb557c928326d7aef75'
assert len(candidate['spans']) == 1
span = candidate['spans'][0]
before, after = span['before'].encode(), span['after'].encode()
assert sources['before'].count(before) == 1
assert sources['before'].index(before) == span['offset']
assert sources['before'].replace(before, after, 1) == sources['after']
assert sources['after'].count(after) == 1
assert sources['after'].replace(after, before, 1) == sources['before']
old, new = nodes(sources['before']), nodes(sources['after'])
assert old.keys() == new.keys()
changed = [name for name in old if ast.dump(old[name], include_attributes=False) != ast.dump(new[name], include_attributes=False)]
assert set(changed) == {'SourceImportBindingTests', target}
assert candidate['changed_methods'] == [target]
assert sum(name.rsplit('.', 1)[-1].startswith('test_') for name in old) == candidate['declared_methods'] == 138
old_asserts = [ast.dump(n, include_attributes=False) for n in ast.walk(old[target]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith('assert')]
new_asserts = [ast.dump(n, include_attributes=False) for n in ast.walk(new[target]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr.startswith('assert')]
assert old_asserts == new_asserts
assert 'original_lstat = Path.lstat' in span['after']
assert 'return original_lstat(path)' in span['after']
assert 'mock.patch.object(Path, "lstat", observed_lstat)' in span['after']
assert 'self.assertEqual(observations, [False, False])' in span['after']
assert 'mock.patch.object(Path, "stat"' not in span['after']
helper_nodes = nodes(sources['helper'])
production = helper_nodes['source_import_inventory']
assert any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'lstat' for n in ast.walk(production))
review = {
    'schema': 'hepta.runtime.python314-lstat-fixture-source-review.v1',
    'status': 'PASS_SOURCE_ONLY',
    'base': candidate['base_commit'],
    'before': fingerprint(sources['before']),
    'after': fingerprint(sources['after']),
    'production_helper_unchanged': fingerprint(sources['helper']),
    'reversible_spans': 1,
    'changed_test_methods': [target],
    'declared_methods': 138,
    'unchanged_assertions_in_changed_method': len(old_asserts),
    'same_test_inventories_and_expected_source_hashes': True,
    'production_uses_public_path_lstat': True,
    'actual_runtime_test_evidence': 'separate original 141-test Python 3.14.10 run required',
}
(ROOT / 'helper-lstat-root-source-review.json').write_text(json.dumps(review, indent=2) + '\n')
print(json.dumps(review, indent=2))
