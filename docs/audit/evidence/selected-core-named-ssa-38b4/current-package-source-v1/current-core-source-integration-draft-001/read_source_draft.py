"""Read only the frozen source bytes; never import project modules."""
from pathlib import Path
import ast
import difflib
from hashlib import sha1, sha256
import json
import stat

ROOT = Path(__file__).resolve().parent
COMPONENT = Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-compiler-001/source')
NAMES = ('MANIFEST.in', 'tools/hia_selfhost_contract.py', 'setup.py')
RESOURCE_NAMES = tuple('examples/hia_bootstrap/current_budgeted_core_' + name + '.hepta'
                       for name in ('frontend', 'object', 'linker'))


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    raw = path.read_bytes()
    after = path.lstat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
                          s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert identity(before) == identity(after) and len(raw) == before.st_size
    return raw, {'pin': pin(raw), 'physical': list(identity(before))}


def assigned(tree, name):
    return next(n.value for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(x, ast.Name) and x.id == name for x in n.targets))


def expanded(value, tree=None, active=()):
    if isinstance(value, ast.Name):
        if tree is None or value.id in active:
            raise ValueError('unbound or recursive literal declaration')
        return expanded(assigned(tree, value.id), tree, active + (value.id,))
    if isinstance(value, ast.Starred):
        return expanded(value.value, tree, active)
    if isinstance(value, (ast.Tuple, ast.List)):
        return tuple(v for n in value.elts for v in expanded(n, tree, active))
    if isinstance(value, ast.Constant) and type(value.value) is str:
        return (value.value,)
    raise ValueError('not a literal source path declaration')


def main():
    captures = {}
    def get(path):
        raw, observation = read(path)
        captures[str(path)] = observation
        return raw
    gap_raw = get(ROOT / 'INTEGRATION_GAP.json')
    assert pin(gap_raw)['git_blob'] == '9adfa1697fca96ebf57e66d1fcd4bc11f3c18d60'
    gap = json.loads(gap_raw)
    added = tuple(x['path'] for x in gap['component_only_paths'])
    assert len(added) == len(set(added)) == 56
    for row in gap['component_only_paths']:
        raw = get(COMPONENT / row['path'])
        assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
        assert stat.S_IMODE((COMPONENT / row['path']).lstat().st_mode) == row['mode']
        if row['path'].startswith('hepta/'):
            tree = ast.parse(raw)
            assert not any(isinstance(n, ast.ImportFrom) and n.level == 0
                           and (n.module == 'tools' or (n.module or '').startswith('tools.'))
                           or isinstance(n, ast.Import) and any(a.name == 'tools'
                           or a.name.startswith('tools.') for a in n.names)
                           for n in ast.walk(tree))
    declared = json.loads(get(ROOT / 'SOURCE_INTEGRATION_STATIC.json'))
    before = {name: get(ROOT / 'base' / name) for name in NAMES}
    after = {name: get(ROOT / 'draft' / name) for name in NAMES}
    for name in NAMES:
        assert pin(before[name]) == declared['inputs'][name]
        assert pin(after[name]) == declared['outputs'][name]
    old_manifest = before[NAMES[0]].decode()
    new_manifest = after[NAMES[0]].decode()
    assert new_manifest.startswith(old_manifest)
    added_include = tuple(line[8:] for line in new_manifest[len(old_manifest):].splitlines()
                          if line.startswith('include '))
    assert added_include == added
    old_contract = before[NAMES[1]].decode()
    new_contract = after[NAMES[1]].decode()
    insertion = ('    # Explicit current budgeted Core module profile source custody.\n'
                 + ''.join('    ' + repr(name) + ',\n' for name in added))
    assert new_contract.replace(insertion, '', 1) == old_contract
    old_tree, new_tree = ast.parse(old_contract), ast.parse(new_contract)
    old_paths = expanded(assigned(old_tree, 'SOURCE_FILES'), old_tree)
    new_paths = expanded(assigned(new_tree, 'SOURCE_FILES'), new_tree)
    assert new_paths == added + old_paths
    assert len(old_paths) == 5001 and len(new_paths) == 5057
    functions = lambda raw: {n.name: ast.get_source_segment(raw, n)
                            for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}
    assert functions(old_contract) == functions(new_contract)
    old_setup = before[NAMES[2]].decode()
    new_setup = after[NAMES[2]].decode()
    resource_block = ('\n# Explicit raw-source resources for the current budgeted Core component.\n'
                      '# This copies source data only and does not select or execute native code.\n'
                      'CURRENT_BUDGETED_CORE_RESOURCES = ' + repr(RESOURCE_NAMES) + '\n')
    copy_line = '        names = names + tuple(name for name in CURRENT_BUDGETED_CORE_RESOURCES if name not in names)\n'
    assert new_setup.count(resource_block) == new_setup.count(copy_line) == 1
    assert new_setup.replace(resource_block, '', 1).replace(copy_line, '', 1) == old_setup
    assert expanded(assigned(ast.parse(new_setup), 'CURRENT_BUDGETED_CORE_RESOURCES')) == RESOURCE_NAMES
    assert all(name in added for name in RESOURCE_NAMES)
    diff = ''.join(''.join(difflib.unified_diff(before[name].decode().splitlines(True),
                                              after[name].decode().splitlines(True),
                                              fromfile='base/' + name, tofile='draft/' + name))
                   for name in NAMES)
    assert get(ROOT / 'SOURCE_INTEGRATION.diff') == diff.encode()
    after_observations = {path: read(Path(path))[1] for path in captures}
    assert captures == after_observations
    return {'schema': 'hepta.current-core.normal-source-draft-readback.v1',
            'status': 'SOURCE_DATA_RELATION_PASS', 'reference_base': gap['normal_source'],
            'component_source': gap['component_source'], 'source_files': 56,
            'source_bytes': sum(x['bytes'] for x in gap['component_only_paths']),
            'full_inverse_three_files': True, 'all_five_old_contract_functions_equal': True,
            'old_12_tool_catalog_not_overwritten': True, 'fresh_observations': captures,
            'all_observed_inputs_unchanged': True, 'project_imports': 0,
            'native_calls': 0, 'source_tests_run': 0, 'product_commit_created': False,
            'latest_normal_rebase_required': True, 'qualification_transferred': False}


if __name__ == '__main__':
    result = main()
    (ROOT / 'SOURCE_DRAFT_READBACK.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'fresh_observations'}, sort_keys=True))
