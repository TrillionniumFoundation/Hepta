"""Data-only registration draft; never import project code or run an author."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path('/tmp/hia-main-native-composition-38b4')
OUT = Path(__file__).resolve().parent
ADDITIONS = (
    'tools/hia_build_profiles_source.py',
    'tests/test_hia_build_profile_source_projection.py',
)
EXPECTED = {
    'MANIFEST.in': 'c5dcd5cb9c75ebcf70095073715fda0cc4592676',
    'tools/hia_selfhost_contract.py': '50cb9ad17340b67a3cc357779d5398fd3c30de44',
}


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def source_files(text):
    env = {}
    def value(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return env[node.id]
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            result = []
            for child in node.elts:
                result.extend(value(child.value) if isinstance(child, ast.Starred)
                              else [value(child)])
            return tuple(result) if isinstance(node, ast.Tuple) else set(result) if isinstance(node, ast.Set) else result
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return value(node.left) + value(node.right)
        raise ValueError(type(node).__name__)
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign):
            try:
                actual = value(node.value)
            except (ValueError, KeyError, TypeError):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name):
                    env[target.id] = actual
    return env['SOURCE_FILES']


before = {name: (ROOT / 'resolved' / name).read_bytes() for name in EXPECTED}
assert {name: pin(raw)['git_blob'] for name, raw in before.items()} == EXPECTED
after, inverses, diff = {}, {}, []
for name, raw in before.items():
    text = raw.decode()
    if name == 'MANIFEST.in':
        anchor = 'include tools/generate_hia_cli_discovery_json.py\n'
        insertion = ''.join('include ' + path + '\n' for path in ADDITIONS)
    else:
        anchor = "    'tools/generate_hia_cli_discovery_json.py',\n"
        insertion = ''.join('    ' + repr(path) + ',\n' for path in ADDITIONS)
    assert text.count(anchor) == 1
    assert all(path not in text for path in ADDITIONS)
    new = text.replace(anchor, anchor + insertion, 1)
    assert new.count(anchor + insertion) == 1
    inverse = new.replace(anchor + insertion, anchor, 1)
    assert inverse == text
    after[name] = new.encode()
    inverses[name] = True
    path = OUT / 'draft' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(after[name])
    diff.extend(difflib.unified_diff(text.splitlines(True), new.splitlines(True),
                                   fromfile='a/' + name, tofile='b/' + name))

old_files = source_files(before['tools/hia_selfhost_contract.py'].decode())
new_files = source_files(after['tools/hia_selfhost_contract.py'].decode())
assert tuple(x for x in new_files if x not in ADDITIONS) == old_files
assert all(new_files.count(x) == 1 for x in ADDITIONS)
original_functions = {n.name: ast.get_source_segment(before['tools/hia_selfhost_contract.py'].decode(), n)
                      for n in ast.parse(before['tools/hia_selfhost_contract.py']).body
                      if isinstance(n, ast.FunctionDef)}
draft_functions = {n.name: ast.get_source_segment(after['tools/hia_selfhost_contract.py'].decode(), n)
                   for n in ast.parse(after['tools/hia_selfhost_contract.py']).body
                   if isinstance(n, ast.FunctionDef)}
assert original_functions == draft_functions
manifest = after['MANIFEST.in'].decode().splitlines()
assert all(manifest.count('include ' + x) == 1 for x in ADDITIONS)
assert all((ROOT / 'resolved' / name).read_bytes() == raw for name, raw in before.items())
report = {
    'schema': 'hepta.discovery-registration.static-draft.v1',
    'status': 'SOURCE_REGISTRATION_DRAFT_NOT_INTEGRATION_QUALIFICATION',
    'original_source_untouched': True,
    'input_pins': {name: pin(raw) for name, raw in before.items()},
    'draft_pins': {name: pin(raw) for name, raw in after.items()},
    'additions': list(ADDITIONS),
    'exact_inverse': inverses,
    'all_contract_functions_byte_equal': sorted(original_functions),
    'source_files': {'old_tuple_entries': len(old_files), 'new_tuple_entries': len(new_files),
                     'old_unique': len(set(old_files)), 'new_unique': len(set(new_files)),
                     'old_entries_and_order_preserved': True},
    'actual_new_inputs': {name: pin((ROOT / 'source-discovery' / name).read_bytes()) for name in ADDITIONS},
    'native_authority_count_change': 0,
    'native_authority_python_inputs_added': False,
    'project_imported': False,
    'normal_generation_executed': False,
    'tests_executed': False,
    'native_vm_or_worker_executed': False,
    'source_history_and_sdist_current_profile_successor_required': True,
}
(OUT / 'SOURCE_REGISTRATION.diff').write_text(''.join(diff))
(OUT / 'DRAFT_STATIC.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'report': pin((OUT / 'DRAFT_STATIC.json').read_bytes()),
                  'diff': pin((OUT / 'SOURCE_REGISTRATION.diff').read_bytes()),
                  'tuple_counts': report['source_files'], 'project_imported': False}, sort_keys=True))
