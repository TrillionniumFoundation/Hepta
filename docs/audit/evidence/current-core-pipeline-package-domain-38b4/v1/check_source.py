"""Pure standard-library verification of the explicit package domain patch."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BEFORE, AFTER = ROOT / 'before', ROOT / 'source'
NEW = (
    'tools/hia_current_core_pipeline_package_domain.py',
    'tests/test_hia_current_core_pipeline_package_domain.py',
    'docs/HIA_CURRENT_CORE_PIPELINE_PACKAGE_DOMAIN.md',
)
CHANGED = ('tools/hia_build_profile_current_package.py', 'MANIFEST.in',
           'tools/hia_selfhost_contract.py')
RETAINED = ('tools/hia_current_core_package_domain.py',
            'tests/test_hia_current_core_package_domain.py',
            'tests/test_hia_build_profile_current_package.py')


def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())


def methods(raw):
    text = raw.decode()
    pairs = [(node.name, ast.get_source_segment(text, node)) for node in ast.walk(ast.parse(text))
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert len(dict(pairs)) == len(pairs), 'ambiguous function name in compared reader'
    return dict(pairs)


def main():
    records, diff = [], []
    for name in (*CHANGED, *NEW):
        old = (BEFORE / name).read_bytes() if name in CHANGED else b''
        new = (AFTER / name).read_bytes()
        if name.endswith('.py'):
            ast.parse(new, filename=name)
        records.append(dict(path=name, before=pin(old) if old else None, after=pin(new)))
        diff.extend(difflib.unified_diff(old.decode().splitlines(True), new.decode().splitlines(True),
                    fromfile='a/' + name if old else '/dev/null', tofile='b/' + name))
    old = (BEFORE / CHANGED[0]).read_bytes()
    new = (AFTER / CHANGED[0]).read_bytes()
    a = b'            from tools.hia_current_core_package_domain import checked_catalogs\n'
    b = (b"            if source_profile == 'current-core-native-pipeline-v1':\n"
         b'                from tools.hia_current_core_pipeline_package_domain import checked_catalogs\n'
         b'            else:\n'
         b'                from tools.hia_current_core_package_domain import checked_catalogs\n')
    assert old.count(a) == new.count(b) == 1
    old_pin = [line for line in old.splitlines() if line.startswith(b'PROFILE_PIN = ')]
    assert len(old_pin) == 1 and new.count(b'PROFILE_PIN = None\n') == 1
    restored = new.replace(b, a, 1).replace(b'PROFILE_PIN = None\n', old_pin[0] + b'\n', 1)
    assert restored == old, 'reader exact inverse differs'
    old_methods, new_methods = methods(old), methods(new)
    assert set(old_methods) == set(new_methods)
    changed_methods = [name for name in old_methods if old_methods[name] != new_methods[name]]
    assert changed_methods == ['checked_current_sources']
    for name, item in (
            ('MANIFEST.in', ''.join('include ' + path + '\n' for path in NEW).encode()),
            ('tools/hia_selfhost_contract.py', ''.join("    '" + path + "',\n" for path in NEW).encode())):
        old, new = (BEFORE / name).read_bytes(), (AFTER / name).read_bytes()
        assert new.count(item) == 1 and new.replace(item, b'', 1) == old
        for path in NEW:
            assert new.count(('include ' + path + '\n').encode() if name == 'MANIFEST.in'
                             else ("    '" + path + "',\n").encode()) == 1
    retained = []
    for name in RETAINED:
        old, new = (BEFORE / name).read_bytes(), (AFTER / name).read_bytes()
        assert old == new
        retained.append(dict(path=name, **pin(new)))
    tests = ast.parse((AFTER / NEW[1]).read_bytes())
    classes = {node.name: node for node in tests.body if isinstance(node, ast.ClassDef)}
    data = classes['CurrentCorePipelinePackageDomainDataTests']
    full = classes['CurrentCorePipelinePackageSourceTests']
    data_methods = sorted(node.name for node in data.body if isinstance(node, ast.FunctionDef)
                          and node.name.startswith('test_'))
    overrides = [node.name for node in full.body if isinstance(node, ast.FunctionDef)]
    original = ast.parse((BEFORE / RETAINED[2]).read_bytes())
    base = next(node for node in original.body if isinstance(node, ast.ClassDef)
                and node.name == 'CurrentPackageSourceTests')
    base_methods = sorted(node.name for node in base.body if isinstance(node, ast.FunctionDef)
                          and node.name.startswith('test_'))
    assert len(data_methods) == 5 and len(base_methods) == 8
    assert overrides == ['test_native_membership_is_independent_of_python_package_support']
    assert ast.dump(full.bases[0]) == ast.dump(ast.parse('original.CurrentPackageSourceTests', mode='eval').body)
    assert not any(isinstance(node, ast.Attribute) and node.attr in ('skipTest', 'skipIf', 'skipUnless')
                   for node in ast.walk(tests))
    report = dict(schema='hia.current-core-pipeline-package-source-static.v1', status='PASS',
                  source_parent='b8540852a833cd58e93c5fd4db3c728eccc49931',
                  files=records, retained_complete_files=retained,
                  reader_complete_inverse=True, reader_function_count=len(old_methods),
                  changed_reader_methods=changed_methods, explicit_dispatch_only=True,
                  default_and_component_dispatch_retained=True,
                  reader_template_is_unbound=True, new_registered_paths=list(NEW),
                  new_data_methods=data_methods, new_whole_source_method_count=8,
                  inherited_original_methods=sorted(set(base_methods)-set(overrides)),
                  old_test_classes_unchanged=True, data_tests_executed=False,
                  package_author_executed=False, native_or_installed_execution=False)
    (ROOT / 'TEXT_SOURCE.diff').write_text(''.join(diff))
    (ROOT / 'STATIC.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'status': report['status'], 'reader_functions': len(old_methods),
                      'changed_methods': changed_methods, 'data_methods': len(data_methods),
                      'whole_source_methods': 8, 'retained_inherited_methods': 7}))


if __name__ == '__main__':
    main()
