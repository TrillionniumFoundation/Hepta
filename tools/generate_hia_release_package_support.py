"""Author the explicit development package successor from fixed Git sources.

This hosted source author does not compile HIA or qualify native artifacts.
All old package names and original test bodies are retained. The trace reader's
preceding bytes come from the actual 5f3 commit, independently of the 457 base.
"""
from __future__ import annotations

import argparse
import ast
import difflib
from hashlib import sha1, sha256
import inspect
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

BASE = '457ee5a698558c54891f8e1d9b4ff59f75e41f74'
TREE = '476536ed6d15b898df02c4b0e3d72d3d6296bb04'
TRACE_BASE = '5f3b526cc095e6ca6b31d81b1afeced6d9f06360'
ADAPTER = 'tools/hia_release_package_support.py'
PROFILE = 'docs/HIA_RELEASE_PACKAGE_SUPPORT_V1.json'
CALLER = 'tests/test_hia_agent_installed_resources.py'
HELPER = 'tests/hia_current_caller_input_profile.py'
GENERATION = 'tools/hia_current_source_generation.py'
MANIFEST = 'MANIFEST.in'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
TRACE = 'tools/build_hia_native_distribution.py'
DEFAULT_QUALIFIER = 'tools/qualify_hia_native_default_distribution.py'
HISTORICAL_TESTS = (
    ('tests/test_hia_borrowed_u64_ndu.py', 12),
    ('tests/test_hia_current_caller_input_profile.py', 15),
)
MISSING = (
    'docs/HIA_NATIVE_RELEASE_DEPENDENCY_BINDING_V1.json',
    'docs/evidence/hia-audit-20261209/background-dependency/component-construction.json.gz',
    'docs/evidence/hia-audit-20261209/background-dependency/complete-graph-derivation.json.gz',
    'tests/test_hia_native_release_dependency_binding.py',
    'tools/hia_native_release_dependency_binding.py',
    'tools/qualify_hia_current_u64_release_bindings.py',
)
ADDITIONS = tuple(sorted((*MISSING, ADAPTER, PROFILE,
    'tools/generate_hia_release_package_support.py',
    'tools/qualify_hia_release_package_support.py',
    'tests/test_hia_release_package_support.py',
    'tests/test_hia_program_selfhost_target_contract.py')))
ALLOWED_CHANGED = frozenset((MANIFEST, CALLER, HELPER, GENERATION, CONTRACT, DEFAULT_QUALIFIER,
    '.github/workflows/hia-core.yml', '.github/workflows/hia-current-caller-sources.yml'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def blob(raw):
    return sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def source_names(raw, symbol):
    """Expand only literal tuple/list/name additions; never execute a catalog."""
    definitions = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    definitions.setdefault(target.id, []).append(node.value)
    def value(node, active=()):
        if isinstance(node, ast.Constant) and type(node.value) is str:
            return node.value
        if isinstance(node, (ast.Tuple, ast.List)):
            result = []
            for item in node.elts:
                if isinstance(item, ast.Starred):
                    result.extend(value(item.value, active))
                else:
                    result.append(value(item, active))
            return tuple(result)
        if isinstance(node, ast.Name):
            require(node.id not in active and len(definitions.get(node.id, ())) == 1,
                    'source catalog has a cyclic or ambiguous literal declaration')
            return value(definitions[node.id][0], active + (node.id,))
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return value(node.left, active) + value(node.right, active)
        raise ValueError('source catalog is outside its original literal grammar')
    result = value(ast.Name(id=symbol, ctx=ast.Load()))
    require(type(result) is tuple and all(type(name) is str for name in result),
            'source catalog does not declare a literal path tuple')
    return result


def names_digest(names):
    return sha256(json.dumps(list(names), separators=(',', ':')).encode()).hexdigest()


def relation(before, after):
    require(before != after, 'package successor relation requires an actual change')
    old, new = before.decode().splitlines(keepends=True), after.decode().splitlines(keepends=True)
    offsets = [0]
    for line in old:
        offsets.append(offsets[-1] + len(line.encode()))
    edits = [{'offset': offsets[i], 'before': ''.join(old[i:j]), 'after': ''.join(new[k:l])}
             for operation, i, j, k, l in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
             if operation != 'equal']
    replay = before
    for change in reversed(edits):
        at, left, right = change['offset'], change['before'].encode(), change['after'].encode()
        require(replay[at:at + len(left)] == left, 'package author forward anchor differs')
        replay = replay[:at] + right + replay[at + len(left):]
    require(replay == after, 'package author complete forward replay differs')
    return {'before': pin(before), 'after': pin(after), 'splices': edits}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args(argv)
    root = args.source.absolute()
    require(root == root.resolve(strict=True), 'package author root is redirected')
    sys.path.insert(0, str(root))
    from tools.hia_native_worker_source_authority import _capture_source_bytes
    from tools import hia_borrowed_u64_ndu as retained
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')

    def git(*command):
        return subprocess.run(['/usr/bin/git', *command], cwd=root, env=env,
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30).stdout

    require(git('rev-parse', BASE + '^{tree}').decode().strip() == TREE,
            'package author fixed Git tree differs')
    originals = {}
    for row in git('ls-tree', '-rz', BASE).rstrip(b'\0').split(b'\0'):
        metadata, name = row.split(b'\t')
        mode, kind, object_id = metadata.decode().split()
        require(kind == 'blob' and mode in ('100644', '100755'), 'unsupported original Git entry')
        originals[name.decode()] = {'mode': mode[-3:], 'blob': object_id}
    require(len(originals) == 9587, 'package author original Git inventory differs')
    captures = {}

    def identity(info):
        return tuple(getattr(info, name) for name in (
            'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
            'st_size', 'st_mtime_ns', 'st_ctime_ns'))

    def read(name):
        path = root / name
        require(path == path.resolve(strict=True), 'package author input is redirected')
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= 128 << 20,
                'package author input is not a bounded regular file')
        raw = _capture_source_bytes(path, before=before, follow_symlinks=False)
        record = (pin(raw), identity(before))
        require(name not in captures or captures[name] == record,
                'package author physical input changed')
        captures[name] = record
        return raw

    def original(name, current=None):
        expected = originals[name]
        if current is None:
            current = read(name)
        raw = current if blob(current) == expected['blob'] else git('cat-file', 'blob', expected['blob'])
        require(blob(raw) == expected['blob'], 'package author original complete Git blob differs')
        return raw

    old_manifest = original(MANIFEST)
    require(pin(old_manifest) == {'bytes': 210345, 'sha256':
        'b85bc40fda3d86441c3dccf417be5d4e2ecb9c4743d49ac91cb8969e74762873'},
        'package author preceding complete manifest differs')
    lines = old_manifest.decode().splitlines()
    require(all(not line or line.startswith('#') or line.startswith('include ') for line in lines),
            'package author manifest has an undeclared directive')
    old_names = [line.removeprefix('include ') for line in lines if line.startswith('include ')]
    require(len(old_names) == len(set(old_names)) == 3735
            and not set(ADDITIONS).intersection(old_names), 'package author preceding name domain differs')
    new_manifest = old_manifest + ''.join('include ' + name + '\n' for name in ADDITIONS).encode()
    require(read(MANIFEST) in (old_manifest, new_manifest), 'package author refuses an unregistered manifest edit')
    if args.write and read(MANIFEST) != new_manifest:
        (root / MANIFEST).write_bytes(new_manifest)
        (root / MANIFEST).chmod(0o644)
        captures.pop(MANIFEST)
    require(read(MANIFEST) == new_manifest, 'use --write to create the declared package successor')

    relations = {}
    historical = {}
    extra = {name for name in ('tools/__init__.py', 'tests/__init__.py', 'hepta/__init__.py',
        'hepta/_version.py', 'tools/run_hia_unittest_gate.py') if name in originals}
    # The original stage_source_snapshot includes these Python files along
    # with its declared source catalogs, native contract and MANIFEST.
    # Preserve that fixed producer domain separately from setuptools defaults.
    package_python = sorted(name for name in originals
                            if name.startswith('hepta/') and name.endswith('.py'))
    require(package_python and len(package_python) == len(set(package_python)),
            'original package Python domain differs')
    catalogs, catalog_members = {}, set()
    for path, symbol, count, unique in (
            ('tools/hia_selfhost_contract.py', 'SOURCE_FILES', 4277, 4266),
            ('tools/hia_native_sdist.py', 'REQUIRED', 308, 308)):
        raw = original(path)
        require(read(path) == raw, 'original snapshot catalog source changed')
        members = source_names(raw, symbol)
        require(len(members) == count and len(set(members)) == unique,
                'complete original snapshot catalog domain differs')
        catalogs[path] = {'source': pin(raw), 'symbol': symbol,
                          'declared_count': count, 'unique_count': unique,
                          'names_sha256': names_digest(members)}
        catalog_members.update(members)
    native_contract_raw = original(CONTRACT)
    native_members = sorted(json.loads(native_contract_raw)['source_identity']['files'])
    require(len(native_members) == 1910, 'complete original native source snapshot domain differs')
    inherited = set(old_names) | set(package_python) | catalog_members | set(native_members)
    snapshot_members = inherited | {MANIFEST, CONTRACT}
    require(len(snapshot_members) == 5477, 'complete original source snapshot union differs')
    fixture_extra = ({MANIFEST, CONTRACT} | extra | ALLOWED_CHANGED | set(catalogs)) - inherited
    for name in sorted(inherited | fixture_extra):
        current = read(name)
        prior = original(name, current)
        require(stat.S_IMODE((root / name).lstat().st_mode) == int(originals[name]['mode'], 8),
                'package author current mode differs from Git mode')
        if current != prior:
            require(name in ALLOWED_CHANGED, 'package author found an undeclared current source edit: ' + name)
            relations[name] = relation(prior, current)
        historical[name] = {**pin(prior), **originals[name]}
    require(set(relations) == ALLOWED_CHANGED,
            'package author expected complete changed source group differs')

    original_profile = json.loads(original('tests/fixtures/hia_current_caller_input_profile_v1.json'))
    previous_trace = original_profile['current_trace_sources']
    current_trace, trace_relations = {}, {}
    for name, expected in previous_trace.items():
        current = read(name)
        current_trace[name] = pin(current)
        if pin(current) != expected:
            require(name == TRACE, 'undeclared original trace source successor')
            prior = git('show', TRACE_BASE + ':' + name)
            require(pin(prior) == expected and blob(prior) == 'd98c78c6fbc83473c3fd864b6d739dc13f38ce72',
                    'actual trace predecessor commit/blob differs')
            trace_relations[name] = relation(prior, current)
            historical[name] = {**pin(prior), 'mode': '644', 'blob': blob(prior),
                                'origin_commit': TRACE_BASE}
    require(set(trace_relations) == {TRACE}, 'trace input successor domain differs')

    generated = read(CONTRACT)
    require(pin(generated) == {'bytes': 374467, 'sha256':
        '9b123427af5dc64fb6dcd59839729434da5c64bdd8bc048cbbdfccf6ed2b781a'},
        'normal native prepare contract output differs')
    prior_contract = json.loads(original(CONTRACT))
    current_contract = json.loads(generated)
    before_identity = prior_contract.pop('source_identity')
    after_identity = current_contract.pop('source_identity')
    require(prior_contract == current_contract
            and set(before_identity) == set(after_identity)
            and {k: v for k, v in before_identity.items() if k != 'files'} ==
                {k: v for k, v in after_identity.items() if k != 'files'}
            and set(before_identity['files']) == set(after_identity['files'])
            and len(before_identity['files']) == 1910,
            'normal prepare changed the original contract domain')
    changed_native = {name for name in before_identity['files']
                      if before_identity['files'][name] != after_identity['files'][name]}
    require(changed_native == {'examples/hia_bootstrap/' + name for name in (
        'background_optimizer_bridge_paths.hepta', 'background_optimizer_bridge_paths_packer.hepta',
        'release_stage_background_core.hiastd', 'release_stage_background_rank.hiastd',
        'release_stage_generation_sidecar.hiastd', 'release_stage_generation_root.hiastd')},
        'normal prepare changed an undeclared native source identity')

    dump_options = {'include_attributes': False}
    if 'show_empty' in inspect.signature(ast.dump).parameters:
        dump_options['show_empty'] = True
    tests = {}
    for name, count in HISTORICAL_TESTS:
        raw = read(name)
        require(blob(raw) == originals[name]['blob'], 'original package control source was changed')
        methods = {group.name + '.' + node.name: sha256(ast.dump(node, **dump_options).encode()).hexdigest()
                   for group in ast.parse(raw).body if isinstance(group, ast.ClassDef)
                   for node in group.body if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')}
        require(len(methods) == count, 'original package control method count differs')
        tests[name] = {**pin(raw), 'git_blob': blob(raw), 'count': count, 'methods': methods}
    fixed = {name: pin(read(name)) for name in ADDITIONS if name not in (ADAPTER, PROFILE)}
    value = {
        'schema': 'hepta.hia.release-package-support-successor.v1',
        'scope': 'CURRENT_SOURCE_DISTRIBUTION_SUPPORT_ONLY',
        'previous_commit': BASE, 'previous_tree': TREE,
        'retained_ndu_source': pin(read(retained.SELF)),
        'retained_ndu_profile': retained.PROFILE_PIN,
        'additional_sdist_support': list(ADDITIONS), 'original_missing_support': list(MISSING),
        'fixed_added_inputs': fixed, 'comparison_names': sorted((MANIFEST, CALLER)),
        'current_consumer_names': sorted((MANIFEST, CALLER, HELPER, GENERATION)),
        'source_relations': relations, 'historical_inputs': historical,
        'historical_input_domain': {
            'manifest_path': MANIFEST, 'manifest_include_count': len(old_names),
            'python_package_members': package_python,
            'source_catalogs': catalogs,
            'native_source_contract': {'path': CONTRACT, 'source': pin(native_contract_raw),
                                       'member_count': len(native_members),
                                       'names_sha256': names_digest(native_members)},
            'stage_source_snapshot_member_count': len(snapshot_members),
            'stage_source_snapshot_names_sha256': names_digest(sorted(snapshot_members)),
            'setuptools_automatic_sdist_domain_claimed': False,
            'additional_paths': sorted(fixture_extra),
            'union_count': len(historical),
        },
        'historical_tests': tests,
        'historical_fixture_scope': 'EXPLICIT_ORIGINAL_PACKAGE_AND_TRACE_ASSERTION_DATA',
        'previous_trace_sources': previous_trace, 'current_trace_sources': current_trace,
        'trace_source_relations': trace_relations,
        'trace_predecessor_commit': TRACE_BASE,
        'normal_preparation_report': {'bytes': 60647, 'sha256':
            'd2136915178384343d83bbd113db96c7b8dd63268b2dcd33f6ab73111331211e'},
        'native_contract_changed_identity_paths': sorted(changed_native),
        'wheel_baseline_count': 408, 'wheel_complete_count': 495,
        'native_authority_count': 1911, 'construction_source_count': 476,
        'native_execution_claimed': False, 'wheel_membership_changed': False,
        'native_authority_membership_changed': False, 'whole_cold_qualified': False,
        'whole_installation_qualified': False, 'historical_test_bodies_changed': False,
    }
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    adapter = read(ADAPTER)
    parsed = ast.parse(adapter)
    assignments = [node for node in parsed.body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == 'PROFILE_PIN' for target in node.targets)]
    require(len(assignments) == 1, 'package adapter profile pin declaration differs')
    node = assignments[0]
    source_lines = adapter.splitlines(keepends=True)
    replacement = ('PROFILE_PIN = ' + repr(pin(raw)) + '\n').encode()
    next_adapter = b''.join(source_lines[:node.lineno - 1]) + replacement + b''.join(source_lines[node.end_lineno:])
    if args.write:
        for name, content in ((PROFILE, raw), (ADAPTER, next_adapter)):
            (root / name).write_bytes(content)
            (root / name).chmod(0o644)
        captures.pop(ADAPTER)
    # These are this author's declared writes. Re-admit their new identities,
    # then retain them in the same descriptor-bound final verification as all
    # other inputs. This is a source-author handoff, not a concurrent-writer CAS.
    require(read(PROFILE) == raw and read(ADAPTER) == next_adapter,
            'package authored profile or adapter binding differs')
    for name, expected in captures.items():
        read(name)
        require(captures[name] == expected,
                'package author current input changed during generation')
    print(json.dumps({'profile': pin(raw), 'adapter': pin(next_adapter),
        'additional_sdist_support': list(ADDITIONS), 'historical_inputs': len(historical),
        'source_relations': sorted(relations), 'trace_source_relations': sorted(trace_relations),
        'original_tests': sum(row['count'] for row in tests.values()),
        'native_execution_claimed': False, 'whole_installation_qualified': False}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
