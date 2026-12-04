"""Read the exact hosted export declarations; preserve the completed 12 controls."""
import ast
import copy
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
NAME = 'tools/hia_selfhost_contract.py'
HELPER = 'tools/hia_core_static_policy.py'
TEST = 'tests/test_hia_core_static_policy.py'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def declarations(raw):
    module = ast.parse(raw)
    table = {node.targets[0].id: node.value for node in module.body
             if isinstance(node, ast.Assign) and len(node.targets) == 1
             and isinstance(node.targets[0], ast.Name)}
    active = set()
    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) is str:
            return node.value
        if isinstance(node, (ast.Tuple, ast.List)):
            result = []
            for item in node.elts:
                if isinstance(item, ast.Starred):
                    found = value(item.value)
                    assert isinstance(found, list)
                    result.extend(found)
                else:
                    found = value(item)
                    assert isinstance(found, str)
                    result.append(found)
            return result
        if isinstance(node, ast.Name):
            assert node.id not in active
            active.add(node.id)
            result = value(table[node.id])
            active.remove(node.id)
            return result
        raise ValueError('nonliteral export declaration: ' + ast.dump(node))
    return module, {name: value(ast.Name(id=name, ctx=ast.Load()))
                    for name in ('CORE_EDIT_SDIST_FILES', 'SOURCE_FILES')}


def main():
    old = (BASE / 'before' / NAME).read_bytes()
    new = (BASE / 'source' / NAME).read_bytes()
    assert pin(old)['git_blob'] == '595bdbb13d10bbdcc4dd0637571683575fde389e'
    assert pin(new)['git_blob'] == 'd4a5426ff6944b4528dcb584411bee31f484901b'
    add1 = ("    '" + HELPER + "',\n").encode()
    add2 = ("    '" + TEST + "',\n").encode()
    assert new.count(add1) == new.count(add2) == 1
    assert new.replace(add1, b'').replace(add2, b'') == old
    old_ast, before = declarations(old)
    new_ast, after = declarations(new)
    assert Counter(after['CORE_EDIT_SDIST_FILES']) - Counter(before['CORE_EDIT_SDIST_FILES']) == Counter([HELPER])
    assert Counter(after['SOURCE_FILES']) - Counter(before['SOURCE_FILES']) == Counter([HELPER, TEST])
    assert all(Counter(before[key]) - Counter(after[key]) == Counter() for key in before)
    assert set(after['CORE_EDIT_SDIST_FILES']) - set(before['CORE_EDIT_SDIST_FILES']) == {HELPER}
    assert set(after['SOURCE_FILES']) - set(before['SOURCE_FILES']) == {HELPER, TEST}
    assert set(before['SOURCE_FILES']) <= set(after['SOURCE_FILES'])
    assert not {HELPER, TEST} & set(before['SOURCE_FILES'])
    old_funcs = {n.name: ast.dump(n, include_attributes=False) for n in old_ast.body if isinstance(n, ast.FunctionDef)}
    new_funcs = {n.name: ast.dump(n, include_attributes=False) for n in new_ast.body if isinstance(n, ast.FunctionDef)}
    assert old_funcs == new_funcs
    generator = ast.parse((BASE / 'source/tools/generate_hia_core_edit_templates.py').read_bytes())
    refresh = next(n for n in generator.body if isinstance(n, ast.FunctionDef) and n.name == 'refresh_static_adapter_pins')
    assert any(isinstance(n, ast.ImportFrom) and n.module == 'tools.hia_core_static_policy'
               for n in ast.walk(refresh))
    assert not any(isinstance(n, ast.ImportFrom) and n.module == 'tools.hia_core_static_policy'
                   for n in generator.body)
    rows = json.loads((BASE.parent / 'f25-cold-policy-history-v1/complete-artifact/files/source-after.json').read_bytes())
    namespace = {'sha1': sha1}
    audit_ast = ast.parse((BASE / 'audit_source_candidate.py').read_bytes())
    tree_node = next(n for n in audit_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'tree')
    exec(compile(ast.Module(body=[tree_node], type_ignores=[]), 'exact-original-data-tree-reader', 'exec'), namespace)
    tree = namespace['tree']
    assert len(rows) == 8600 and tree(rows) == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
    by_name = {row['path']: row for row in rows}
    assert {k: by_name[NAME][k] for k in ('bytes', 'sha256', 'git_blob')} == pin(old)
    previous_raw = (BASE / 'source-review.json').read_bytes()
    review = json.loads(previous_raw)
    for row in review['changes']:
        by_name[row['path']] = {'path': row['path'], 'mode': '100644', **row['after']}
    assert tree(list(by_name.values())) == review['candidate_tree_expected']
    by_name[NAME] = {'path': NAME, 'mode': '100644', **pin(new)}
    new_tree = tree(list(by_name.values()))
    report = {
        'schema': 'hepta.f26.hosted-export-complete-source-review.v1',
        'before': pin(old), 'after': pin(new), 'whole_two_insertions_inverse_equal': True,
        'all_original_functions_ast_equal': True,
        'catalog_before_count': {k: len(v) for k, v in before.items()},
        'catalog_after_count': {k: len(v) for k, v in after.items()},
        'catalog_before_unique_count': {k: len(set(v)) for k, v in before.items()},
        'catalog_after_unique_count': {k: len(set(v)) for k, v in after.items()},
        'original_duplicate_rows_preserved': True,
        'before_missing_actual_refresh_helper': HELPER not in before['SOURCE_FILES'],
        'after_sdist_and_hosted_source_both_include_helper':
            HELPER in after['CORE_EDIT_SDIST_FILES'] and HELPER in after['SOURCE_FILES'],
        'after_hosted_source_includes_all12_source_controls': TEST in after['SOURCE_FILES'],
        'new_helper_import_is_refresh_local_not_import_time': True,
        'claim_existing_Source33_method_fails': False,
        'full_original_file_digests_and_fixture_names_run': False,
        'full_original_file_digests_and_fixture_names_planned_in_author_source60': True,
        'prior_source_review': pin(previous_raw), 'original12_control_body_and_evidence_unchanged': True,
        'new_native_inputs': [], 'native_source_count': 1897,
        'candidate_files': len(by_name), 'candidate_bytes': sum(r['bytes'] for r in by_name.values()),
        'candidate_tree_expected': new_tree, 'native_executed': False,
        'whole_cold_qualified': False, 'installed_package_qualified': False,
    }
    (BASE / 'hosted-export-review.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    updated = copy.deepcopy(review)
    updated['schema'] = 'hia.f26.static-core-policy.source-review.v2'
    updated['prior_source_review'] = pin(previous_raw)
    updated['changes'].append({'path': NAME, 'before': pin(old), 'after': pin(new), 'after_kind': 'source-candidate'})
    updated['candidate_bytes'] = report['candidate_bytes']
    updated['candidate_tree_expected'] = new_tree
    updated['hosted_export_repair'] = pin((BASE / 'hosted-export-review.json').read_bytes())
    updated['additional_native_input_paths'] = []
    (BASE / 'source-review-v2.json').write_text(json.dumps(updated, indent=2, sort_keys=True) + '\n')
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
