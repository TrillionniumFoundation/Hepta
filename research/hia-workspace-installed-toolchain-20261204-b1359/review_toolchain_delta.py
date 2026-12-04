"""Pure complete-byte and AST relation checks; imports no product module."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PRODUCT = Path('/home/hia-explicit-env-source-20261204-b1359-v1/source')
OLD = ROOT / 'reference/qualify_hia_installed_workspace_retained.py'
NEW = ROOT / 'tools/qualify_hia_installed_workspace_toolchain.py'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def apply(source, patch, reverse=False):
    lines = source.splitlines(True)
    records = patch.splitlines(True)
    assert records[0].startswith('--- ') and records[1].startswith('+++ ')
    result, cursor, at, hunks = [], 0, 2, 0
    while at < len(records):
        match = re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n', records[at])
        assert match
        a, ac, b, bc = int(match[1]), int(match[2] or 1), int(match[3]), int(match[4] or 1)
        position = (b if reverse else a) - 1 + int((bc if reverse else ac) == 0)
        assert cursor <= position <= len(lines)
        result.extend(lines[cursor:position])
        cursor, used, emitted = position, 0, 0
        at += 1
        while at < len(records) and not records[at].startswith('@@ '):
            kind, body = records[at][0], records[at][1:]
            if reverse:
                kind = {'+': '-', '-': '+', ' ': ' '}[kind]
            assert kind in (' ', '-', '+')
            if kind in (' ', '-'):
                assert lines[cursor] == body
                cursor += 1
                used += 1
            if kind in (' ', '+'):
                result.append(body)
                emitted += 1
            at += 1
        assert used == (bc if reverse else ac) and emitted == (ac if reverse else bc)
        hunks += 1
    result.extend(lines[cursor:])
    return ''.join(result), hunks


def definition(text, node):
    return ''.join(text.splitlines(True)[node.lineno - 1:node.end_lineno])


def main():
    old, new = OLD.read_bytes(), NEW.read_bytes()
    assert pin(old)['git_blob'] == '76f0534035e787778fd8ed3e269a0c50a5ae1981'
    a, b = old.decode(), new.decode()
    patch = ''.join(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
        fromfile='original/qualify_hia_installed_workspace_retained.py',
        tofile='new/qualify_hia_installed_workspace_toolchain.py'))
    forward, count = apply(a, patch)
    inverse, count2 = apply(b, patch, True)
    assert forward == b and inverse == a and count == count2
    x, y = ast.parse(a), ast.parse(b)
    defs = lambda tree: {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    xd, yd = defs(x), defs(y)
    assert xd.keys() == yd.keys()
    kept = []
    for name in xd:
        if name not in ('bind_pipeline_class', 'scope', 'child'):
            assert ast.dump(xd[name], include_attributes=False) == ast.dump(yd[name], include_attributes=False)
            assert definition(a, xd[name]) == definition(b, yd[name])
            kept.append(name)
    assigned = lambda tree: {n.targets[0].id: n.value for n in tree.body
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    ax, ay = assigned(x), assigned(y)
    assert set(ay) - set(ax) == {'INSTALLED_TOOLS'}
    for name in ax:
        if name not in ('SCHEMA', 'PROFILE'):
            assert ast.dump(ax[name], include_attributes=False) == ast.dump(ay[name], include_attributes=False)
    child = definition(b, yd['child']).replace(
        'require(len(members) == 369 and all(member in members for _, member in INSTALLED_TOOLS),',
        'require(len(members) == 369 and "hia-workspace-compile" in members,', 1).replace(
        'report["installed_toolchain_before_cases"] = bindings',
        'report["installed_compiler_before_cases"] = bindings', 1)
    assert child == definition(a, xd['child'])
    scope = definition(b, yd['scope']).replace(
        '            "requires_installed_compiler_and_shared_linker": True,\n', '', 1)
    assert scope == definition(a, xd['scope'])
    tests = ast.literal_eval(ay['TESTS'])
    test_pins, all_ids = [], []
    for module, expected_count, expected_blob in tests:
        path = PRODUCT / (module.replace('.', '/') + '.py')
        raw = path.read_bytes()
        assert pin(raw)['git_blob'] == expected_blob
        tree = ast.parse(raw)
        ids = sorted(module + '.' + cls.name + '.' + method.name
            for cls in tree.body if isinstance(cls, ast.ClassDef)
            for method in cls.body if isinstance(method, ast.FunctionDef) and method.name.startswith('test_'))
        assert len(ids) == expected_count
        all_ids.extend(ids)
        test_pins.append({'module': module, **pin(raw), 'methods': ids})
    assert len(all_ids) == len(set(all_ids)) == 45
    recipes = (PRODUCT / 'examples/hia_bootstrap/release_member_sources.tsv').read_bytes()
    rows = [line.decode().split('\t') for line in recipes.splitlines()[1:]]
    selected = {row[0]: row[1:] for row in rows if row[0] in ('hia-workspace-compile', 'hia-elf-link-direct-shared')}
    assert selected == {
        'hia-workspace-compile': ['core_workspace_pipeline_packer.hepta',
            'hia-workspace-compile.hepta=core_workspace_json.hepta',
            'core_admission.hepta=core_admission.hepta',
            'core_json_frontend.hepta=core_json_frontend.hepta', 'selfhost.hepta=selfhost.hepta'],
        'hia-elf-link-direct-shared': ['direct_shared_linker_filter_packer.hepta',
            'hia-elf-link-direct-shared.hepta=elf_shared_linker.hepta']}
    assert OLD.read_bytes() == old and NEW.read_bytes() == new
    result = {'schema': 'hepta.workspace-toolchain-source-conservation.v1',
        'original': pin(old), 'candidate': pin(new), 'patch': pin(patch.encode()),
        'whole_forward_inverse_equal': True, 'patch_hunks': count,
        'unchanged_definitions_full_text_and_ast': kept,
        'original_child_entire_bytes_except_two_declared_observation_lines': True,
        'original_scope_entire_bytes_except_new_requirement': True,
        'unchanged_constants_except_schema_profile': sorted(set(ax) - {'SCHEMA', 'PROFILE'}),
        'original_45_tests': test_pins,
        'original_aggregate_seconds': ast.literal_eval(ay['AGGREGATE_SECONDS']),
        'original_cleanup_seconds': ast.literal_eval(ay['CLEANUP_SECONDS']),
        'new_installed_tools': ast.literal_eval(ay['INSTALLED_TOOLS']),
        'normal_release_recipe_source': pin(recipes), 'normal_release_recipe_rows': selected,
        'scope': 'Pure complete-byte and AST projection only. No author, VM, original 45-test suite, compiler, linker or other native execution.'}
    (ROOT / 'evidence/SOURCE.patch').write_bytes(patch.encode())
    (ROOT / 'evidence/SOURCE-CONSERVATION.json').write_bytes((json.dumps(result, sort_keys=True, indent=2) + '\n').encode())
    print(json.dumps({'whole_forward_inverse_equal': True, 'unchanged_definitions': len(kept),
        'original_test_counts': [len(row['methods']) for row in test_pins], 'patch_hunks': count}))


if __name__ == '__main__':
    main()
