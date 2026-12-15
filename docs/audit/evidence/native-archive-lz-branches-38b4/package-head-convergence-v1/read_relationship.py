"""Read fixed Git data and Python syntax; do not import or execute the project."""
from pathlib import Path
import ast
import hashlib
import json
import subprocess

BASE = Path('/workspace/scratch/38b49c2e4241')
OUT = BASE / 'native-1913-38b4/package-head-convergence-v1'
OLD = BASE / 'native-1913-38b4/final-normal-runner-draft-v1'
PREPARED = BASE / 'integrated-source-input-v1'
REPOSITORY = PREPARED / 'source'
HEAD = '478453fa9bd2cffbabc4f70bdbeeae7bbb1d4fb7'
TREE = '5d25905ac6ed3e9746467c1825e96c7630eaf987'
PACKAGE = ('tools/hia_build_profile_current_package.py',
           'tests/fixtures/hia_build_profile_current_package_v1.json',
           'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz')


def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())


def git(*args):
    return subprocess.check_output(['git', '-C', str(REPOSITORY), *args])


def definition(raw, name):
    text = raw.decode('utf-8')
    matches = [n for n in ast.parse(text).body
               if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name]
    assert len(matches) == 1, name
    return ast.get_source_segment(text, matches[0])


def inventory(raw, name):
    nodes = ast.parse(raw.decode()).body
    assignments = {target.id: node.value for node in nodes if isinstance(node, ast.Assign)
                   for target in node.targets if isinstance(target, ast.Name)}
    active = set()
    def value(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            assert node.id not in active
            active.add(node.id)
            try:
                return value(assignments[node.id])
            finally:
                active.remove(node.id)
        if isinstance(node, (ast.List, ast.Tuple)):
            result = []
            for part in node.elts:
                if isinstance(part, ast.Starred):
                    result.extend(value(part.value))
                else:
                    result.append(value(part))
            return tuple(result) if isinstance(node, ast.Tuple) else result
        raise ValueError('non-literal inventory expression: ' + ast.dump(node))
    return value(assignments[name])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    declared_raw = (PREPARED / 'INPUT_TREE.json').read_bytes()
    declared = json.loads(declared_raw)
    entries = {row['path']: row for row in declared['entries']}
    commit = git('cat-file', 'commit', HEAD)
    assert hashlib.sha1(b'commit ' + str(len(commit)).encode() + b'\0' + commit).hexdigest() == HEAD
    assert commit.splitlines()[0] == ('tree ' + TREE).encode()
    actual = {}
    for row in git('ls-tree', '-rz', '--full-tree', HEAD).split(b'\0'):
        if not row:
            continue
        header, path = row.split(b'\t', 1)
        mode, kind, digest = header.decode().split()
        actual[path.decode()] = dict(mode=mode, type=kind, sha=digest)
    assert set(actual) == set(entries)
    assert all(actual[name] == {key: row[key] for key in ('mode', 'type', 'sha')}
               for name, row in entries.items())
    assert len(entries) == 11342 and sum(row['size'] for row in entries.values()) == 709245047
    original_pins = json.loads((OLD / 'HEAD_FLOW_INPUT_PINS.json').read_bytes())
    assert len(original_pins) == 39
    captures = {}
    old_relation = []
    for name, expected in original_pins.items():
        raw = (OLD / 'head-flow-inputs' / name).read_bytes()
        assert pin(raw) == expected
        row = entries[name]
        assert row['sha'] == expected['git_blob'] and row['size'] == expected['bytes']
        captures[name] = raw
        old_relation.append(dict(path=name, **expected, unchanged_in_input=True))
    extra = ('tools/hia_selfhost_contract.py', 'tools/generate_hia_worker_manifest.py',
             'hepta/hia_agent_contract_profile.py', 'tools/hia_native_worker_source_authority.py',
             'tools/hia_build_profile_current_package.py',
             'tools/generate_hia_build_profile_current_package.py',
             'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json')
    for name in extra:
        raw = git('cat-file', 'blob', entries[name]['sha'])
        assert pin(raw)['git_blob'] == entries[name]['sha'] and len(raw) == entries[name]['size']
        captures[name] = raw
    authority = json.loads(captures['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'])['paths']
    cold = json.loads(captures['docs/HIA_COLD_NATIVE_SOURCE_FILES.json'])['files']
    assert len(authority) == 1913 and len(cold) == 1912
    assert all(name not in authority and name not in cold for name in PACKAGE)
    support_raw = captures['tools/hia_selfhost_contract.py']
    support = inventory(support_raw, 'SOURCE_FILES')
    assert len(support) == 5001 and len(set(support)) == 4986
    assert all(support.count(name) == 1 for name in PACKAGE)
    original_support = (OUT / 'inputs/tools/hia_selfhost_contract.py').read_bytes()
    functions = [n.name for n in ast.parse(support_raw.decode()).body
                 if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    assert all(definition(support_raw, name) == definition(original_support, name) for name in functions)
    native = captures['tools/hia_native_cold_prepare.py'].decode()
    assert 'paths = load_native_source_authority(authority_path)' in native
    assert 'files = {name: sha256((source / name).read_bytes()).hexdigest() for name in paths}' in native
    assert 'expected["source_identity"]["files"] == {name: digest for name, digest in files.items() if name != CONTRACT_PATH}' in native
    assert not any(isinstance(node, ast.Name) and node.id == 'SOURCE_FILES'
                   for node in ast.walk(ast.parse(native)))
    assert all(name not in captures[path].decode('utf-8') for name in PACKAGE
               for path in original_pins if path.endswith('.py'))
    metadata = json.loads(captures['docs/HIA_NATIVE_SELFHOST_METADATA.json'])
    assert metadata['source_identity']['files'] == {}
    writes = []
    for name, raw in captures.items():
        if not name.endswith('.py'):
            continue
        for node in ast.walk(ast.parse(raw.decode())):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ('write_bytes', 'write_text')):
                writes.append(dict(path=name, line=node.lineno, expression=ast.unparse(node)))
    report = json.loads((OUT / 'CONCLUSIONS.json').read_text())
    report.update(
        input={'commit': HEAD, 'tree': TREE, 'files': len(entries),
               'bytes': sum(row['size'] for row in entries.values()),
               'raw_commit': pin(commit), 'tree_index': pin(declared_raw),
               'complete_git_path_mode_blob_index_equal': True},
        old_39_source_relation=old_relation,
        extra_inputs={name: pin(captures[name]) for name in extra},
        package_registration=[{'path': name, 'support_occurrences': support.count(name),
                               'native_authority': name in authority, 'native_cold_files': name in cold}
                              for name in PACKAGE],
        source_files_literal_entries=len(support), source_files_unique_paths=len(set(support)),
        all_original_support_functions_bytes_equal=functions,
        selected_sources_read=len(captures), selected_source_bytes=sum(len(raw) for raw in captures.values()),
        write_calls=writes)
    (OUT / 'REVIEW.json').write_text(json.dumps(report, indent=2) + '\n')
    (OUT / 'raw-input-commit.txt').write_bytes(commit)
    (OUT / 'CAPTURED_SOURCE_PINS.json').write_text(json.dumps({name: pin(raw) for name, raw in captures.items()}, indent=2) + '\n')
    print(json.dumps({'report': pin((OUT / 'REVIEW.json').read_bytes()), 'sources_read': len(captures),
                      'old39_exact': True, 'native_package_intersection': [], 'product_execution': False}, indent=2))


if __name__ == '__main__':
    main()
