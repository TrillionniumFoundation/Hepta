"""Exact development-package support successor with separate physical custody.

The original NDU package reader is unchanged. Its two preceding consumer bytes
are comparison data only; every callback first captures the actual current
file. This module changes source-distribution support, not wheel resources,
native source authority, or any native execution qualification.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import ast
import json
import os
from pathlib import Path, PurePosixPath
import stat

from tools import hia_borrowed_u64_ndu as retained
from tools.hia_native_worker_source_authority import _capture_source_bytes

ROOT = Path(__file__).absolute().parents[1]
SELF = 'tools/hia_release_package_support.py'
PROFILE = 'docs/HIA_RELEASE_PACKAGE_SUPPORT_V1.json'
PROFILE_PIN = {'bytes': 1877312, 'sha256': '21f69bc6d353a427c7cc30c2705a9cd3066c7e8ccc6ddb71fb4d1e184f220b45'}
MANIFEST = 'MANIFEST.in'
CALLER = 'tests/test_hia_agent_installed_resources.py'
CALLER_HELPER = 'tests/hia_current_caller_input_profile.py'
GENERATION = 'tools/hia_current_source_generation.py'
DEFAULT_QUALIFIER = 'tools/qualify_hia_native_default_distribution.py'
COMPARISON_NAMES = frozenset((MANIFEST, CALLER))
RETAINED_SOURCE_PIN = {'bytes': 17011, 'sha256':
    'fef5471f804dbade938448d2b94c81d3ce7e4efe2e8212b2c6155c536778464c'}
FALSE_CLAIMS = ('native_execution_claimed', 'wheel_membership_changed',
                'native_authority_membership_changed', 'whole_cold_qualified',
                'whole_installation_qualified', 'historical_test_bodies_changed')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'package support requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _name(name):
    path = PurePosixPath(name) if type(name) is str else None
    require(path is not None and str(path) == name and not path.is_absolute()
            and name not in ('', '.') and '..' not in path.parts
            and '\\' not in name and '\x00' not in name,
            'package support input name is not canonical')
    return name


def _identity(info):
    return tuple(getattr(info, name) for name in (
        'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
        'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def read_input(path):
    path = Path(path).absolute()
    require(path == path.resolve(strict=True), 'package support input is redirected')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 <= before.st_size <= 128 << 20,
            'package support input is not one bounded regular file')
    raw = _capture_source_bytes(path, before=before, follow_symlinks=False)
    require(_identity(path.lstat()) == _identity(before),
            'package support input changed after capture')
    return raw, _identity(before)


class Inputs:
    """Actual current file bytes and identities, never a comparison view."""
    def __init__(self, root, take=None):
        self.root = Path(root).absolute()
        require(self.root == self.root.resolve(strict=True),
                'package support source root is redirected')
        self.take = take
        self.rows = {}
        self._initial = {}
        self._bindings = (self.root, self.take, self.rows, self._initial)
        info = self.root.stat()
        self._root_identity = info.st_dev, info.st_ino

    def read(self, name):
        name = _name(name)
        path = self.root / name
        actual = read_input(path)
        require(name not in self._initial or self._initial[name] == actual,
                'package support physical input changed')
        if self.take is not None:
            require(self.take(path) == actual[0],
                    'package support callback differs from actual current bytes')
        self.rows[name] = actual
        self._initial[name] = actual
        return actual[0]

    def verify(self):
        require(all(now is before for now, before in zip(
            (self.root, self.take, self.rows, self._initial), self._bindings, strict=True)),
            'package support capture owner changed')
        require(self.rows == self._initial, 'package support capture map changed')
        snapshot = dict(self._initial)
        if self.take is not None:
            for name, (raw, _) in snapshot.items():
                require(self.take(self.root / name) == raw,
                        'package support terminal callback differs')
        require(self.rows == self._initial == snapshot,
                'package support capture changed during terminal callbacks')
        info = self.root.stat()
        require((info.st_dev, info.st_ino) == self._root_identity,
                'package support physical root changed')
        for name, actual in snapshot.items():
            require(read_input(self.root / name) == actual,
                    'package support terminal physical input differs')


EXECUTED_SOURCE = read_input(Path(__file__).absolute())[0]


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'duplicate package support profile field')
        value[key] = item
    return value


def profile(read):
    require(read(SELF) == EXECUTED_SOURCE,
            'executing package support adapter differs from captured source')
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete package support profile differs')
    value = json.loads(raw, object_pairs_hook=_pairs)
    require(value['schema'] == 'hepta.hia.release-package-support-successor.v1'
            and value['scope'] == 'CURRENT_SOURCE_DISTRIBUTION_SUPPORT_ONLY'
            and value['previous_commit'] == '457ee5a698558c54891f8e1d9b4ff59f75e41f74'
            and value['previous_tree'] == '476536ed6d15b898df02c4b0e3d72d3d6296bb04'
            and all(value[key] is False for key in FALSE_CLAIMS)
            and value['retained_ndu_source'] == RETAINED_SOURCE_PIN
            and value['retained_ndu_profile'] == retained.PROFILE_PIN
            and value['wheel_baseline_count'] == 408
            and value['wheel_complete_count'] == 495
            and value['native_authority_count'] == 1911
            and value['construction_source_count'] == 476,
            'package support profile scope or retained authority differs')
    added = value['additional_sdist_support']
    require(type(added) is list and added == sorted(set(added))
            and all(_name(name) == name for name in added)
            and SELF in added and PROFILE in added
            and set(value['fixed_added_inputs']) == set(added) - {SELF, PROFILE},
            'package support addition domain differs')
    require(set(value['comparison_names']) == COMPARISON_NAMES
            and len(value['comparison_names']) == len(COMPARISON_NAMES)
            and set(value['current_consumer_names']) == {MANIFEST, CALLER, CALLER_HELPER, GENERATION},
            'package support consumer comparison domain differs')
    require(set(value['source_relations']) == {
        MANIFEST, CALLER, CALLER_HELPER, GENERATION, DEFAULT_QUALIFIER,
        'docs/HIA_SELFHOST_CORE_SUPPORT.json',
        '.github/workflows/hia-core.yml', '.github/workflows/hia-current-caller-sources.yml'},
        'package support complete source relation domain differs')
    return value


def source_predecessor(raw, relation):
    """Complete, strict inverse and forward replay using the unchanged engine."""
    return retained.source_predecessor(raw, relation)


def source_names(raw, symbol):
    """Read the original snapshot catalogs as literal data, without imports."""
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


def _names_digest(names):
    return sha256(json.dumps(list(names), separators=(',', ':')).encode()).hexdigest()


def consumer_predecessor(name, raw, read):
    """Return explicitly labelled prior data; never alter a physical capture."""
    selected = profile(read)
    require(name in selected['current_consumer_names'],
            'package support consumer is outside its fixed domain')
    before = source_predecessor(raw, selected['source_relations'][name])
    return before, {
        'scope': 'EXPLICIT_PRECEDING_PACKAGE_CONSUMER_COMPARISON_ONLY',
        'path': name, 'complete_physical_current': pin(raw),
        'complete_retained_comparison': pin(before),
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


def _current_inputs(read, selected):
    require(pin(read(retained.SELF)) == RETAINED_SOURCE_PIN,
            'complete retained NDU reader differs')
    for name in selected['current_consumer_names']:
        source_predecessor(read(name), selected['source_relations'][name])
    for name, expected in selected['fixed_added_inputs'].items():
        require(pin(read(name)) == expected,
                'complete added package support input differs: ' + name)
    for name, expected in selected['current_trace_sources'].items():
        raw = read(name)
        require(pin(raw) == expected, 'current trace support source differs')
        if name in selected['trace_source_relations']:
            source_predecessor(raw, selected['trace_source_relations'][name])


def _comparison(read, selected):
    def comparison(name):
        raw = read(_name(name))
        if name in COMPARISON_NAMES:
            return source_predecessor(raw, selected['source_relations'][name])
        return raw
    return comparison


def extend_caller_profile(previous, read):
    selected = profile(read)
    _current_inputs(read, selected)
    comparison = _comparison(read, selected)
    result = retained.extend_caller_profile(previous, comparison)
    for name, field in ((MANIFEST, 'current_manifest'), (CALLER, 'current_resource_caller')):
        relation = selected['source_relations'][name]
        require(result[field] == relation['before'],
                'complete preceding package caller endpoint differs')
        result[field] = deepcopy(relation['after'])
    added = selected['additional_sdist_support']
    require(not set(added).intersection(result['additional_sdist_support'])
            and not set(added).intersection(result['original_sdist_support']),
            'package support additions overlap the retained inventory')
    old_manifest = comparison(MANIFEST).decode().splitlines()
    manifest = read(MANIFEST).decode().splitlines()
    require(manifest == old_manifest + ['include ' + name for name in added]
            and all(manifest.count('include ' + name) == 1 for name in added),
            'complete package manifest differs from exact declared additions')
    require(result['current_trace_sources'] == selected['previous_trace_sources'],
            'retained trace source endpoints differ')
    result['current_trace_sources'] = deepcopy(selected['current_trace_sources'])
    result['additional_sdist_support'] += list(added)
    result['release_package_support_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'additional_sdist_support': list(added),
        'complete_inverse_and_forward_replay_verified': True,
        'native_execution_claimed': False,
        'wheel_membership_changed': False,
        'native_authority_membership_changed': False,
    }
    return result


def current_package_inventory(root, current_expected, *, take=None):
    capture = Inputs(root, take)
    try:
        selected = profile(capture.read)
        _current_inputs(capture.read, selected)
        comparison = _comparison(capture.read, selected)

        def comparison_take(path):
            return comparison(Path(path).absolute().relative_to(capture.root).as_posix())

        result = retained.current_package_inventory(root, current_expected, take=comparison_take)
        require(len(current_expected) == 408 and len(result[2]) == 495,
                'package support changed the original wheel resource domain')
        return result
    finally:
        capture.verify()


def historical_sources(capture, selected):
    """Materialize named original test data, separate from current qualification."""
    domain = selected['historical_input_domain']
    original_manifest = source_predecessor(capture.read(MANIFEST),
                                          selected['source_relations'][MANIFEST])
    names = [line.removeprefix('include ') for line in original_manifest.decode().splitlines()
             if line.startswith('include ')]
    package = domain['python_package_members']
    extra = domain['additional_paths']
    catalog_members = set()
    require(set(domain['source_catalogs']) == {
        'tools/hia_selfhost_contract.py', 'tools/hia_native_sdist.py'},
        'original source snapshot catalog group differs')
    for path, row in domain['source_catalogs'].items():
        raw = capture.read(path)
        require(pin(raw) == row['source'], 'complete original snapshot catalog source differs')
        members = source_names(raw, row['symbol'])
        require(len(members) == row['declared_count'] and len(set(members)) == row['unique_count']
                and _names_digest(members) == row['names_sha256'],
                'complete original snapshot catalog declaration differs')
        catalog_members.update(members)
    native = domain['native_source_contract']
    require(native['path'] == 'docs/HIA_SELFHOST_CORE_SUPPORT.json',
            'original native snapshot contract path differs')
    contract = source_predecessor(capture.read(native['path']), selected['source_relations'][native['path']])
    require(pin(contract) == native['source'], 'complete original native snapshot contract differs')
    native_names = sorted(json.loads(contract)['source_identity']['files'])
    require(len(native_names) == native['member_count'] == 1910
            and _names_digest(native_names) == native['names_sha256'],
            'complete original native snapshot membership differs')
    inherited = set(names) | set(package) | catalog_members | set(native_names)
    snapshot_members = inherited | {MANIFEST, native['path']}
    require(domain['manifest_path'] == MANIFEST
            and len(names) == len(set(names)) == domain['manifest_include_count'] == 3735
            and package == sorted(set(package)) and extra == sorted(set(extra))
            and all(_name(name) == name and name.startswith('hepta/') and name.endswith('.py')
                    for name in package)
            and all(_name(name) == name for name in extra)
            and all(_name(name) == name for name in catalog_members | set(native_names))
            and len(snapshot_members) == domain['stage_source_snapshot_member_count'] == 5477
            and _names_digest(sorted(snapshot_members)) == domain['stage_source_snapshot_names_sha256']
            and domain['setuptools_automatic_sdist_domain_claimed'] is False
            and not set(extra).intersection(inherited)
            and set(selected['historical_inputs']) == inherited | set(extra)
            and len(selected['historical_inputs']) == domain['union_count'],
            'complete original source snapshot and explicit fixture union differs')
    result = {}
    relations = {**selected['source_relations'], **selected['trace_source_relations']}
    for name, expected in selected['historical_inputs'].items():
        raw = capture.read(name)
        if name in relations:
            raw = source_predecessor(raw, relations[name])
        require(pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')},
                'complete historical package input differs: ' + name)
        result[name] = (raw, int(expected['mode'], 8))
    return result
