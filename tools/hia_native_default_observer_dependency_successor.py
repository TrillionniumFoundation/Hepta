"""One retained observer dependency comparison, with separate actual custody.

The original observer's 23-source capture remains its exact domain. Fourteen
complete existing fixture relations reconstruct one comparison value; they do
not replace the executing Capture, _read, physical files, or native authority.
Additional support has its own live capture and terminal readback.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import stat

from tests import hia_current_caller_input_profile as custody
from tools import hia_audit_package_successor as engine

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_default_observer_dependency_successor.py'
PROFILE = 'tests/fixtures/hia_native_default_observer_dependency_successor_v1.json'
PROFILE_PIN = {'bytes': 11139, 'sha256': '3c2a9d8d9d081dccfcf013782ac3198600faa379f4dc28c292bb70f3749fb78d'}
OBSERVER = 'tools/qualify_hia_native_default_retained_controls.py'
ORIGINAL_OBSERVER_PIN = {'bytes': 13582, 'sha256': '1473fa98b9be3fb6ffe6b0f6afa589abacbb8a76a6b2dbf2ba529b83b931b65a'}
ORIGINAL_PROFILE = 'tests/fixtures/hia_native_default_retained_controls_v1.json'
ORIGINAL_PROFILE_PIN = {'bytes': 381178, 'sha256': 'a4f5ce20bc899e777bd098a23839e8ec5f9c027898ce894e7f0fae4ae1d7e4dd'}
ORIGINAL_TEST = 'tests/test_hia_native_default_retained_controls.py'
ORIGINAL_TEST_PIN = {'bytes': 11280, 'sha256': 'a45f609075dd552a38960f53c5698914978ef67a97c6ffc7aa0de3b04a6805c2'}
CAPTURE_SOURCE = 'tests/hia_current_caller_input_profile.py'
CAPTURE_CURRENT = {'bytes': 18509, 'sha256': '79f735987294b5c1fb4a6d13779dbe7480dc76c198c58f70070e183143eb9d24'}
CAPTURE_RETAINED = {'bytes': 18499, 'sha256': 'df79c3482e8a01e8d86342d8e9935073db38307c34222eb2481a64b7c84aaf3a'}
ENGINE = 'tools/hia_audit_package_successor.py'
ENGINE_PIN = {'bytes': 5844, 'sha256': 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'}
SCHEMA = 'hepta.hia.native-default-observer-dependency-successor.v1'
SCOPE = 'ONE_RETAINED_DEPENDENCY_COMPARISON_WITH_CURRENT_CAPTURE'
SOURCE_BASE = '66217b4d163341a0f90a2d26f0735dd4a3325a39'
CHAIN_PATHS = (
    'tests/fixtures/hia_primitive_archive_package_source_successor_v1.json',
    'tests/fixtures/hia_public_typed_produced_package_source_successor_v1.json',
    'tests/fixtures/hia_public_typed_native_package_source_successor_v1.json',
    'tests/fixtures/hia_worker_compat_native_package_source_successor_v1.json',
    'tests/fixtures/hia_worker_compat_capacity_package_source_successor_v1.json',
    'tests/fixtures/hia_common_native_package_source_successor_v1.json',
    'tests/fixtures/hia_common_operator_package_source_successor_v1.json',
    'tests/fixtures/hia_typed_native_package_source_successor_v1.json',
    'tests/fixtures/hia_typed_borrowed_package_source_successor_v1.json',
    'tests/fixtures/hia_integrated_package_source_successor_v1.json',
    'tests/fixtures/hia_cli_custody_package_source_successor_v1.json',
    'tests/fixtures/hia_apple_package_source_successor_v1.json',
    'tests/fixtures/hia_generation_package_source_successor_v1.json',
    'tests/fixtures/hia_decoder_package_source_successor_v1.json',
)
SUPPORT = (SELF, PROFILE, ENGINE, ORIGINAL_TEST, *CHAIN_PATHS)
QUALIFICATION = {'physical_capture_rewritten': False,
                 'original_observer_source_domain_expanded': False,
                 'original_test_assertions_rewritten': False,
                 'native_execution_claimed': False,
                 'installed_product_qualified': False,
                 'current_caller_manifest_gate_qualified': False}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
_STATE = '_hia_native_default_dependency_successor'
require, pin = engine.require, engine.pin


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def _unique(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate observer dependency field')
        result[key] = value
    return result


def _load(support):
    require(type(support) is custody.Capture and support.root == ROOT
            and support.read(SELF) == _EXECUTED_SOURCE,
            'observer dependency executing support source differs')
    raw = support.read(PROFILE)
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
            'complete observer dependency profile differs')
    value = json.loads(raw, object_pairs_hook=_unique)
    require(canonical(value) == raw and set(value) == {
        'schema', 'scope', 'source_base', 'capture_source', 'original_profile',
        'original_test', 'engine', 'relation_chain', 'observer_relation', 'qualification'}
        and value['schema'] == SCHEMA and value['scope'] == SCOPE
        and value['source_base'] == SOURCE_BASE
        and value['capture_source'] == {'path': CAPTURE_SOURCE,
            'current': CAPTURE_CURRENT, 'retained': CAPTURE_RETAINED}
        and value['original_profile'] == {'path': ORIGINAL_PROFILE, **ORIGINAL_PROFILE_PIN}
        and value['original_test'] == {'path': ORIGINAL_TEST, **ORIGINAL_TEST_PIN}
        and value['engine'] == {'path': ENGINE, **ENGINE_PIN}
        and value['qualification'] == QUALIFICATION
        and [row['fixture_path'] for row in value['relation_chain']] == list(CHAIN_PATHS),
        'observer dependency profile changed its explicit comparison scope')
    require(pin(support.read(ENGINE)) == ENGINE_PIN
            and support.rows[ENGINE][0] == engine.EXECUTED_SOURCE
            and Path(engine.__file__).resolve() == ROOT / ENGINE
            and custody._read(ROOT / ENGINE)[0] == engine.EXECUTED_SOURCE,
            'observer dependency inverse engine differs')
    require(pin(support.read(ORIGINAL_TEST)) == ORIGINAL_TEST_PIN,
            'complete original observer controls changed')
    return value


def observer_predecessor(raw, selected):
    relation = selected['observer_relation']
    require(relation['path'] == OBSERVER, 'observer source relation path differs')
    previous = engine.project(raw, relation, reverse=True)
    require(pin(previous) == ORIGINAL_OBSERVER_PIN
            and engine.project(previous, relation, reverse=False) == raw,
            'complete observer source inverse or forward replay differs')
    return previous


def capture_predecessor(raw, selected, support):
    require(pin(raw) == CAPTURE_CURRENT, 'complete actual observer custody source differs')
    current = raw
    for row in selected['relation_chain']:
        frozen = support.read(row['fixture_path'])
        require(pin(frozen) == row['fixture_pin'],
                'complete observer dependency fixture differs: ' + row['fixture_path'])
        relation = json.loads(frozen, object_pairs_hook=_unique)['source_relations'][CAPTURE_SOURCE]
        require(relation['path'] == CAPTURE_SOURCE and relation['after'] == row['current']
                and relation['before'] == row['previous'],
                'observer dependency selected another complete relation endpoint')
        previous = engine.project(current, relation, reverse=True)
        require(engine.project(previous, relation, reverse=False) == current,
                'complete observer dependency forward replay differs')
        current = previous
    require(pin(current) == CAPTURE_RETAINED, 'complete retained observer dependency differs')
    before = b'        from tools import hia_current_package_successor as audit_successor\n'
    after = b'        from tools import hia_primitive_archive_package_successor as audit_successor\n'
    require(current.count(before) == 1 and raw == current.replace(before, after, 1),
            'observer custody source changed beyond the unused package selector')
    def other_definitions(source):
        tree = ast.parse(source)
        tree.body = [node for node in tree.body
                     if not (isinstance(node, ast.FunctionDef) and node.name == 'profile')]
        return ast.dump(tree, include_attributes=False)
    require(other_definitions(raw) == other_definitions(current),
            'executing Capture, _read or another observer dependency definition changed')
    return current


class Comparison:
    def __init__(self, capture, profile, observer_source):
        require(type(capture) is custody.Capture and not hasattr(capture, _STATE),
                'observer dependency requires its unchanged actual Capture')
        self.capture, self.support = capture, custody.Capture(ROOT)
        self.selected = _load(self.support)
        self._profile = canonical(profile)
        require(pin(self._profile) == ORIGINAL_PROFILE_PIN
                and capture.read(ORIGINAL_PROFILE) == self._profile,
                'observer dependency changed the complete original authority')
        self._observer = observer_source
        require(capture.read(OBSERVER) == observer_source,
                'observer dependency did not capture the actual observer')
        observer_predecessor(observer_source, self.selected)
        self._actual = capture.read(CAPTURE_SOURCE)
        require(self._actual == custody._EXECUTED_SOURCE
                and custody._read(custody._EXECUTED_PATH)[0] == self._actual,
                'observer dependency is not the actual executing custody helper')
        self._retained = capture_predecessor(self._actual, self.selected, self.support)
        require(profile['observer_dependencies'][CAPTURE_SOURCE] == CAPTURE_RETAINED
                and len(profile['observer_dependencies']) == 5
                and len(profile['source_relations']) == 16
                and len(profile['selected_test_ids']) == 6
                and len(profile['current_unchanged_test_ids']) == 11
                and set(self.support.rows) == set(SUPPORT),
                'observer dependency changed an original domain or support inventory')
        self._expected_actual = {OBSERVER, ORIGINAL_PROFILE,
            *profile['source_relations'], *profile['observer_dependencies']}
        self._dependencies = frozenset(profile['observer_dependencies'])
        self._selected = canonical(self.selected)
        self.details = {'schema': SCHEMA, 'scope': SCOPE,
            'profile': {'path': PROFILE, **PROFILE_PIN},
            'actual_custody_source': pin(self._actual),
            'retained_dependency_comparison': pin(self._retained),
            'complete_relation_count': 14,
            'only_unused_profile_package_selector_changed': True,
            'executing_capture_and_read_definitions_unchanged': True,
            'other_four_dependency_comparisons_use_actual_bytes': True,
            'original_source_relations': 16,
            'historical_control_methods_preserved': 6,
            'current_control_methods_preserved': 11,
            'original_child_source_and_budget_preserved': True,
            'qualification': dict(QUALIFICATION)}
        self._details = canonical(self.details)
        setattr(capture, _STATE, self)
        self.verify()

    def source(self, name, raw):
        require(name in self._dependencies and self.capture.read(name) == raw,
                'observer dependency comparison differs from actual physical bytes')
        if name == CAPTURE_SOURCE:
            require(raw == self._actual, 'observer actual custody source changed')
            return self._retained
        return raw

    def verify(self):
        require(type(self.capture) is custody.Capture and getattr(self.capture, _STATE, None) is self
                and canonical(self.selected) == self._selected
                and canonical(self.details) == self._details
                and pin(self._retained) == CAPTURE_RETAINED
                and self.capture.read(CAPTURE_SOURCE) == self._actual
                and self.capture.read(OBSERVER) == self._observer
                and self.capture.read(ORIGINAL_PROFILE) == self._profile
                and custody._read(custody._EXECUTED_PATH)[0] == self._actual,
                'observer dependency comparison or actual source changed at terminal')
        self.capture.verify()
        self.support.verify()

    def snapshot(self):
        self.verify()
        require(set(self.capture.rows) == self._expected_actual
                and len(self.capture.rows) == 23,
                'complete original observer capture is not its exact 23-source domain')
        sources = lambda capture: {name: {**pin(raw), 'mode': stat.S_IMODE(witness[2])}
            for name, (raw, witness) in sorted(capture.rows.items())}
        physical = {self.capture.root / name for name in self.capture.rows}
        physical.update(self.support.root / name for name in self.support.rows)
        return {**json.loads(self._details),
            'actual_capture_root': str(self.capture.root),
            'actual_capture_sources': sources(self.capture),
            'actual_capture_source_count': len(self.capture.rows),
            'additional_support_root': str(self.support.root),
            'additional_support_sources': sources(self.support),
            'additional_support_source_count': len(self.support.rows),
            'observed_physical_source_union_count': len(physical),
            'terminal_actual_and_support_reread_identical': True}


def comparison(capture, profile, observer_source):
    selected = getattr(capture, _STATE, None)
    if selected is None:
        return Comparison(capture, profile, observer_source)
    require(type(selected) is Comparison and selected.capture is capture
            and selected._profile == canonical(profile) and selected._observer == observer_source,
            'observer dependency selected another capture or complete authority')
    selected.verify()
    return selected


def verify(capture):
    selected = getattr(capture, _STATE, None)
    require(type(selected) is Comparison and selected.capture is capture,
            'observer dependency support capture is absent')
    selected.verify()


def review(capture):
    verify(capture)
    return getattr(capture, _STATE).snapshot()
