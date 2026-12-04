"""Source-only author for one complete policy predecessor row and its controls."""
from pathlib import Path
import ast
import base64
import difflib
import hashlib
import json
import re
import zlib

BASE = Path(__file__).resolve().parent
WORKSPACE = BASE.parent
SOURCE = BASE / 'source'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def keep(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw, str(path)
    else:
        with path.open('xb') as stream:
            stream.write(raw)


inventory = json.loads((WORKSPACE / 'nominal-publication-f24-authoring-v1/complete-artifact/files/source-after.json').read_bytes())
by_path = {row['path']: row for row in inventory}
references = {
    'tools/generate_hia_cold_toolchain_build.py': WORKSPACE / 'f24-root/original-failures/original-source/tools/generate_hia_cold_toolchain_build.py',
    'tools/generate_hia_cold_qualification_plan.py': WORKSPACE / 'f24-root/original-failures/original-source/tools/generate_hia_cold_qualification_plan.py',
}
for name, path in references.items():
    raw = path.read_bytes()
    assert pin(raw) == {key: by_path[name][key] for key in ('bytes', 'sha256', 'git_blob')}
    keep(SOURCE / name, raw)
keep(SOURCE / 'tests/__init__.py', b'')

# Tool framing may append exactly one LF; the complete frozen identity decides.
for name in ('examples/hia_bootstrap/seed_front_bulk/core_admission.hepta',
             'examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta',
             'tools/hia_cold_qualification_plan_parts.py',
             'tools/generate_hia_cold_source_bootstrap.py',
             'tests/test_hia_cold_construction_front.py'):
    path = SOURCE / name
    raw = path.read_bytes()
    expected = {key: by_path[name][key] for key in ('bytes', 'sha256', 'git_blob')}
    if pin(raw) != expected:
        assert raw.endswith(b'\n') and pin(raw[:-1]) == expected, name
        path.write_bytes(raw[:-1])
    assert pin(path.read_bytes()) == expected

changes = json.loads((WORKSPACE / 'nominal-publication-f24-authoring-v1/complete-artifact/files/candidate-source-changes.json').read_bytes())['changed']
policy_name = 'examples/hia_bootstrap/core_edit/publication_policy.hepta'
change = next(row for row in changes if row['path'] == policy_name)
old = base64.b64decode(change['before_base64'], validate=True)
current = base64.b64decode(change['after_base64'], validate=True)
for label, raw in (('before', old), ('after', current)):
    assert pin(raw) == {key: change[label][key] for key in ('bytes', 'sha256', 'git_blob')}
keep(SOURCE / policy_name, current)
keep(BASE / 'before' / policy_name, old)

pattern = rb'^fn f0\('
start = re.search(pattern, current, re.M).start()
assert re.search(pattern, old, re.M).start() == start
end = re.search(rb'^fn f1\(', current, re.M).start()
old_end = re.search(rb'^fn f1\(', old, re.M).start()
current_function = current[start:end]
old_function = old[start:old_end]
assert current[:start] == old[:start] and current[end:] == old[old_end:]
assert current[:start] + old_function + current[end:] == old
assert old[:start] + current_function + old[old_end:] == current
assert start == 71 and len(current_function) == 47410 and len(old_function) == 46320

entry = {
    'current_bytes': len(current), 'current_sha256': pin(current)['sha256'],
    'historical_bytes': len(old), 'historical_sha256': pin(old)['sha256'],
    'function': 'f0', 'offset': start,
    'current_function_bytes': len(current_function),
    'current_function_sha256': pin(current_function)['sha256'],
    'historical_function_bytes': len(old_function),
    'historical_function_sha256': pin(old_function)['sha256'],
    'historical_function_zlib_base64': base64.b64encode(zlib.compress(old_function, 9)).decode('ascii'),
}
assert zlib.decompress(base64.b64decode(entry['historical_function_zlib_base64'], validate=True)) == old_function

name = 'tools/generate_hia_cold_toolchain_build.py'
path = SOURCE / name
before = path.read_bytes()
keep(BASE / 'before' / name, before)
text = before.decode()
tree = ast.parse(text)
history = next(node for node in tree.body if isinstance(node, ast.Assign) and
               any(isinstance(target, ast.Name) and target.id == 'FRONTEND_SOURCE_HISTORY' for target in node.targets))
at = sum(len(line) for line in text.splitlines(True)[:history.lineno])
assert text[at-2:at] == '{\n'
insert = '    "core_edit/publication_policy": ' + json.dumps(entry, indent=4).replace('\n', '\n    ') + ',\n'
after = (text[:at] + insert + text[at:]).encode()
after_ast = ast.parse(after)
new_history = next(node for node in after_ast.body if isinstance(node, ast.Assign) and
                   any(isinstance(target, ast.Name) and target.id == 'FRONTEND_SOURCE_HISTORY' for target in node.targets))
assert ast.literal_eval(new_history.value)['core_edit/publication_policy'] == entry
assert isinstance(new_history.value, ast.Dict)
assert isinstance(new_history.value.keys[0], ast.Constant) and new_history.value.keys[0].value == 'core_edit/publication_policy'
new_history.value.keys.pop(0)
new_history.value.values.pop(0)
assert ast.dump(after_ast, include_attributes=False) == ast.dump(tree, include_attributes=False)
assert after[:at] + after[at+len(insert.encode()):] == before
path.write_bytes(after)
keep(BASE / 'after' / name, after)
keep(BASE / 'generator-forward.diff', ''.join(difflib.unified_diff(before.decode().splitlines(True), after.decode().splitlines(True), fromfile='before/' + name, tofile='after/' + name)).encode())
keep(BASE / 'generator-inverse.diff', ''.join(difflib.unified_diff(after.decode().splitlines(True), before.decode().splitlines(True), fromfile='after/' + name, tofile='before/' + name)).encode())

test_name = 'tests/test_hia_cold_construction_front.py'
test_before = (SOURCE / test_name).read_bytes()
keep(BASE / 'before' / test_name, test_before)
test = test_before.decode()
old_prefix = '# Independent complete source pins for the two admitted predecessor lanes.\n'
new_prefix = '# Independent complete source pins for the admitted predecessor lanes.\n'
assert test.count(old_prefix) == 1
test = test.replace(old_prefix, new_prefix, 1)
test_tree = ast.parse(test)
dictionary = next(node for node in test_tree.body if isinstance(node, ast.Assign) and
                  any(isinstance(target, ast.Name) and target.id == 'HISTORICAL_FRONTENDS' for target in node.targets))
where = sum(len(line) for line in test.splitlines(True)[:dictionary.end_lineno - 1])
test_entry = ('    "core_edit/publication_policy": (\n'
              f'        {len(current)}, "{pin(current)["sha256"]}",\n'
              f'        {len(old)}, "{pin(old)["sha256"]}",\n'
              f'        {start}, {len(current_function)},\n'
              '    ),\n')
test = test[:where] + test_entry + test[where:]
needle = '        old_emit = named(role + ":independent-word-machine-emission")\n'
replacement = ('        profile = "word" if role.startswith("seed_front_bulk/") else "v1"\n'
               '        old_emit = named(role + ":independent-" + profile + "-machine-emission")\n')
assert test.count(needle) == 1
test = test.replace(needle, replacement, 1)
needle = '        old_source, old_core, old_projected = source_of_emission(old_emit, self.stage.seeds["word"])\n'
replacement = '        old_source, old_core, old_projected = source_of_emission(old_emit, self.stage.seeds[profile])\n'
assert test.count(needle) == 1
test = test.replace(needle, replacement, 1)
(SOURCE / test_name).write_text(test)

report = {
    'schema': 'hepta.hia.policy-source-history-source-author.v1',
    'base_commit': '19770161b2589ff80457482f96f8006b3da81693',
    'base_tree': '2de877afbc69f2f5dd81028499aec3d63f68014c',
    'policy': {'path': policy_name, 'current': pin(current), 'historical': pin(old),
               'offset': start, 'current_function': pin(current_function), 'historical_function': pin(old_function),
               'prefix_and_suffix_identical': True, 'whole_source_forward_inverse_equal': True},
    'generator': {'path': name, 'before': pin(before), 'after': pin(after),
                  'sole_AST_delta': 'one FRONTEND_SOURCE_HISTORY data row',
                  'all_existing_functions_and_constants_unchanged': True},
    'native_execution': False, 'whole_cold_qualification': False,
    'original_comparator_or_deadline_modified': False,
    'seven_original_root_bytes_changed': False,
    'qualification_phases': 60, 'qualification_nodes': 479882,
    'note': 'Source-only predecessor reconstruction; actual native authoring and original gates remain required.',
}
keep(BASE / 'source-author-report.json', (json.dumps(report, indent=2, sort_keys=True) + '\n').encode())
print(json.dumps(report, indent=2))
