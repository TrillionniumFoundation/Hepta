"""Prepare only explicit source/data selection imports and complete registration."""
import ast
import difflib
from hashlib import sha1, sha256
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
BARE = Path('/dev/shm/hia-package-source-relation-38b4.git')
HEAD = '307db4c5cc79d931f86914a502f2dde0895095b8'
IMPORTS = {
    'tests/hia_current_caller_input_profile.py':
        ('from tools import hia_native_final_component_package as audit_successor',
         'from tools import hia_build_profile_current_package as audit_successor'),
    'tests/test_hia_agent_installed_resources.py':
        ('from tools.hia_native_final_component_package import current_sdist_support',
         'from tools.hia_build_profile_current_package import current_sdist_support'),
    'tests/hia_native_final_resource_binding_scope.py':
        ('from tools import hia_native_final_component_package as package',
         'from tools import hia_build_profile_current_package as package'),
    'tools/hia_cli_assembly_source_history.py':
        ('from tools.hia_native_final_component_package import original_public_caller_source',
         'from tools.hia_build_profile_current_package import original_public_caller_source'),
}
NEW = ('tools/hia_build_profile_package_relation.py',
       'tools/hia_build_profile_current_package.py',
       'tools/generate_hia_build_profile_current_package.py',
       'tests/test_hia_build_profile_current_package.py')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def git_read(name):
    return subprocess.check_output(['git', '-C', str(BARE), 'show', HEAD + ':' + name])


def write(name, raw, label):
    out = ROOT / label / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    return out


def source_names(raw):
    environment = {}
    def value(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return environment[node.id]
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            result = []
            for item in node.elts:
                result.extend(value(item.value) if isinstance(item, ast.Starred) else [value(item)])
            return tuple(result) if isinstance(node, ast.Tuple) else set(result) if isinstance(node, ast.Set) else result
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return value(node.left) + value(node.right)
        raise ValueError(type(node).__name__)
    for statement in ast.parse(raw).body:
        if isinstance(statement, ast.Assign):
            try:
                item = value(statement.value)
            except (ValueError, KeyError, TypeError):
                continue
            for target in statement.targets:
                if isinstance(target, ast.Name):
                    environment[target.id] = item
    return environment['SOURCE_FILES']


registration = json.loads((ROOT / 'REGISTRATION.json').read_bytes())
additions = tuple(registration['all_additions'])
assert len(additions) == len(set(additions)) == 24
before, after, inverse = {}, {}, {}
for name, (old, new) in IMPORTS.items():
    raw = git_read(name)
    assert raw.count(old.encode()) == 1 and new.encode() not in raw
    changed = raw.replace(old.encode(), new.encode(), 1)
    assert changed.replace(new.encode(), old.encode(), 1) == raw
    ast.parse(changed)
    before[name], after[name], inverse[name] = raw, changed, True
for name in ('MANIFEST.in', 'tools/hia_selfhost_contract.py'):
    raw = git_read(name)
    assert all(path.encode() not in raw for path in additions)
    if name == 'MANIFEST.in':
        anchor = b'include tools/generate_hia_cli_discovery_json.py\n'
        insertion = ''.join('include ' + path + '\n' for path in additions).encode()
    else:
        anchor = b"    'tools/generate_hia_cli_discovery_json.py',\n"
        insertion = ''.join('    ' + repr(path) + ',\n' for path in additions).encode()
    assert raw.count(anchor) == 1
    changed = raw.replace(anchor, anchor + insertion, 1)
    assert changed.replace(anchor + insertion, anchor, 1) == raw
    before[name], after[name], inverse[name] = raw, changed, True
old_names = source_names(before['tools/hia_selfhost_contract.py'])
new_names = source_names(after['tools/hia_selfhost_contract.py'])
assert tuple(name for name in new_names if name not in additions) == old_names
assert all(new_names.count(name) == 1 for name in additions)
old_functions = {n.name: ast.get_source_segment(before['tools/hia_selfhost_contract.py'].decode(), n)
                 for n in ast.parse(before['tools/hia_selfhost_contract.py']).body if isinstance(n, ast.FunctionDef)}
new_functions = {n.name: ast.get_source_segment(after['tools/hia_selfhost_contract.py'].decode(), n)
                 for n in ast.parse(after['tools/hia_selfhost_contract.py']).body if isinstance(n, ast.FunctionDef)}
assert old_functions == new_functions
diff = []
for name in before:
    write(name, before[name], 'merge-before')
    write(name, after[name], 'merge-source')
    diff.extend(difflib.unified_diff(before[name].decode().splitlines(True), after[name].decode().splitlines(True),
                                   fromfile='a/' + name, tofile='b/' + name))
for name in NEW:
    raw = (ROOT / 'candidate' / name).read_bytes()
    ast.parse(raw)
    after[name] = raw
    write(name, raw, 'merge-source')
    diff.extend(difflib.unified_diff([], raw.decode().splitlines(True), fromfile='/dev/null', tofile='b/' + name))
(ROOT / 'MERGE_SOURCE.diff').write_text(''.join(diff))
report = {'schema': 'hepta.current-package.explicit-source-patch.v1',
          'base': HEAD, 'changed_existing': {n: {'before': pin(before[n]), 'after': pin(after[n]),
                                               'complete_inverse': inverse[n]} for n in before},
          'new_source': {n: pin(after[n]) for n in NEW},
          'generated_later': registration['generated_after_source_input_commit'],
          'source_files': {'before': len(old_names), 'after': len(new_names),
                           'all_original_entries_and_order_preserved': True},
          'all_contract_functions_retained': sorted(old_functions),
          'registration_additions': list(additions),
          'old_package_reader_or_fixture_modified': False,
          'data_controls_9_passed_scope': 'Data helper and real old/native307 indices only.',
          'new_selector_author_and_8_controls_executed': False,
          'whole_source_or_native_qualification_claimed': False,
          'native_vm_worker_or_installation_executed': False}
(ROOT / 'MERGE_STATIC.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps({'changed_existing': len(before), 'new_source': len(NEW), 'registration_added': len(additions),
                  'diff': pin((ROOT / 'MERGE_SOURCE.diff').read_bytes()), 'report': pin((ROOT / 'MERGE_STATIC.json').read_bytes())}))
