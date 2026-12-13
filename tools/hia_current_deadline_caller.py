"""Bind current caller sources to explicitly named retained comparison data.

The original caller readers, inventories, assertions and deadlines are unchanged.
Actual files remain the physical capture. Complete reversible source relations
and complete current method inventories provide source admission only.
"""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path

from tools import hia_current_store_control_domain as custody
from tools import hia_additive_caller_source_admission as additive
from tools import hia_additive_caller_source_history as history
from tools import hia_agent_deadline_source_history as deadline
from tools import hia_frozen_component_sources as frozen

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_deadline_caller.py'
FIXTURE = 'tests/fixtures/hia_current_deadline_caller_v1.json'
FIXTURE_SHA256 = '1e848e9f4b09f25eb00fbe8035d9c13c0441fc1934ed89d7d4080a37ed8769a8'
SCHEMA = 'hepta.hia.current-deadline-caller-source.v1'
PATH = 'tests/test_hia_agent_native_tools.py'
COMPANION = 'tests/test_hia_agent_native_machine_choices.py'
CURRENT = {'bytes': 70958, 'sha256': '9d6b09a2a9cc1ae8a48e21b0fd44ea99974f3dc4891652a98e46fe56d6614a50'}
PRIOR = {'bytes': 57234, 'sha256': 'fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769'}
COMPANION_CURRENT = {'bytes': 7005, 'sha256': 'a28f86c64850e6e70d09668d704f1f28607265231432d88701e8d97a905fde79'}
COMPANION_PRIOR = {'bytes': 3840, 'sha256': 'c35b13d6e94da9129456913ade57e362c901619e8b7d87a4a0fdfbb1d06681cc'}
RETAINED = {'bytes': 47052, 'sha256': '9af14ac9dc15cafcd60be2c4e8690fafa778b41bc66c73379e9490ac67376fc2'}
QUALIFICATION = {**custody.QUALIFICATION, 'whole_native_qualified': False}
_OWN_PATH = Path(__file__).absolute()
_OWN_SOURCE, _OWN_IDENTITY = custody._PHYSICAL(_OWN_PATH)
_COMPLETE_INVENTORY = history.complete_current_inventory
_CAPTURE_TERMINAL = additive.capture_caller_terminal_admission
_ADDITIVE_PREDECESSOR = history.additive_predecessor
_DEADLINE_PREDECESSOR = deadline.predecessor
pin = custody.pin


def require(condition, message):
    if not condition:
        raise ValueError('current deadline caller: ' + message)


def methods(raw):
    """Extract every complete direct test definition; inherited IDs stay in inventory."""
    lines, result = raw.splitlines(keepends=True), {}
    for owner in ast.parse(raw).body:
        if not isinstance(owner, ast.ClassDef):
            continue
        for node in owner.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
                name = owner.name + '.' + node.name
                require(name not in result, 'duplicate complete method definition')
                first = min([node.lineno] + [item.lineno for item in node.decorator_list]) - 1
                result[name] = b''.join(lines[first:node.end_lineno])
    return result


class DeadlineDomain(custody.Capture):
    def __init__(self, root, raw, take=Path.read_bytes):
        super().__init__(root, take)
        authority = self.capture(self.root / FIXTURE)
        require(sha256(authority).hexdigest() == FIXTURE_SHA256, 'fixed complete source relation differs')
        self._spec = json.loads(authority, object_pairs_hook=custody._pairs)
        self._fixed_spec = deepcopy(self._spec)
        require(set(self._spec) == {'schema', 'source_base', 'prior_base', 'current',
                'readers', 'authorities', 'relations', 'methods', 'qualification'}
                and self._spec['schema'] == SCHEMA and self._spec['qualification'] == QUALIFICATION,
                'closed source relation or qualification differs')
        require(self.capture(self.root / SELF) == _OWN_SOURCE, 'executing reader differs')
        for name, expected in {**self._spec['current'], **self._spec['readers'],
                               **self._spec['authorities']}.items():
            require(pin(self.capture(self.root / name)) == expected,
                    'unreviewed complete physical source: ' + name)
        require(type(raw) is bytes and raw == self.captures[PATH], 'input is not actual complete caller')
        for name, expected in self._spec['readers'].items():
            module = importlib.import_module(name[:-3].replace('/', '.'))
            require(pin(custody._PHYSICAL(Path(module.__file__).absolute())[0]) == expected,
                    'imported complete reader differs: ' + name)
        self.prior = frozen.history_inverse(self.captures[PATH], self._spec['relations'][PATH], PRIOR)
        self.companion_prior = frozen.history_inverse(
            self.captures[COMPANION], self._spec['relations'][COMPANION], COMPANION_PRIOR)
        self.retained_caller, self._retained_review = _DEADLINE_PREDECESSOR(self.prior)
        require(pin(self.retained_caller) == RETAINED, 'unchanged deadline predecessor differs')
        self._named = {PATH: self.prior, COMPANION: self.companion_prior}
        self._fixed_named = dict(self._named)
        self._fixed_retained = self.retained_caller
        self._fixed_retained_review = deepcopy(self._retained_review)
        for name, previous in self._named.items():
            old, actual = methods(previous), methods(self.captures[name])
            record = self._spec['methods'][name]
            require(record == {'prior': {key: pin(value) for key, value in old.items()},
                    'current': {key: pin(value) for key, value in actual.items()},
                    'additional': sorted(set(actual) - set(old)),
                    'changed': sorted(key for key in old if key in actual and old[key] != actual[key])},
                    'complete test method definitions differ: ' + name)
            require(set(old) <= set(actual), 'an original method was removed')
        require(len(methods(self.prior)) == 39 and len(methods(self.captures[PATH])) == 49
                and self._spec['methods'][PATH]['changed'] == [
                    'CandidateAndVerificationTests.test_equivalence_search_uses_remaining_frozen_context_budget']
                and len(self._spec['methods'][PATH]['additional']) == 10
                and self._spec['methods'][COMPANION]['changed'] == []
                and self._spec['methods'][COMPANION]['additional'] == [
                    'LeafRegisterDiscoveryTests.test_discovered_v4_plan_emits_a_checked_scalar_leaf'],
                'reviewed additive or changed-method scope differs')
        self.verify()

    def prior_take(self, path):
        raw = self.capture(path)
        _path, name = self.name(path)
        self._verify_named()
        return self._named.get(name, raw)

    def retained_take(self, path):
        raw = self.prior_take(path)
        _path, name = self.name(path)
        return self.retained_caller if name == PATH else raw

    def _verify_named(self):
        require(self._spec == self._fixed_spec and self._named == self._fixed_named
                and self.prior == self._named[PATH] and self.companion_prior == self._named[COMPANION]
                and self.retained_caller == self._fixed_retained
                and self._retained_review == self._fixed_retained_review,
                'fixed relation or labelled comparison input changed')

    def verify(self):
        super().verify()
        self._verify_named()
        require(custody._PHYSICAL(_OWN_PATH) == (_OWN_SOURCE, _OWN_IDENTITY)
                and Path(__file__).absolute() == _OWN_PATH
                and deadline.predecessor is _DEADLINE_PREDECESSOR
                and history.additive_predecessor is _ADDITIVE_PREDECESSOR,
                'executing source or retained inverse callable changed')

    def review(self):
        self.verify()
        return {'schema': SCHEMA + '.review',
                'physical_current': deepcopy(self._spec['current']),
                'named_comparison_inputs': {name: pin(value) for name, value in self._named.items()},
                'retained_caller': pin(self.retained_caller),
                'complete_method_definitions': deepcopy(self._spec['methods']),
                'fixed_relation': {'path': FIXTURE, **pin(self.captures[FIXTURE])},
                'fixed_readers': deepcopy(self._spec['readers']),
                'fixed_authorities': deepcopy(self._spec['authorities']),
                'complete_inverse_and_forward_replay_verified': True,
                'original_diagnostics_deadline_seconds': 5,
                'original_diagnostics_native_budget_ms': 1,
                'original_methods_removed': [], 'terminal_reread_identical': True,
                **QUALIFICATION}


def prepare(root, raw, *, take=Path.read_bytes):
    return DeadlineDomain(root, raw, take)


class CurrentAdmission(additive._CurrentAdmission):
    """Use the original terminal checks with two explicitly admitted source inputs."""
    def __init__(self, root, records, authority):
        root = Path(root).absolute()
        self._deadline_domain = prepare(root, custody._PHYSICAL(root / PATH)[0])
        super().__init__(root, records, authority)
        self._capture_domain()

    def _capture_domain(self):
        state = self._deadline_domain
        state.verify()
        for name, raw in tuple(state.captures.items()):
            require(self._capture_path(self._root / name) == raw,
                    'terminal physical capture differs from fixed domain')

    def _capture(self, name):
        if name not in (PATH, COMPANION):
            return super()._capture(name)
        if name not in self._captured:
            from tests.hia_installed_distribution_history import predecessor
            from tools import hia_caller_view_source_history as caller_history
            from tools import hia_native_cold_caller_history as native_history
            from tools import hia_current_caller_source_history as current_history
            physical = self._capture_path(self._root / name)
            state = self._deadline_domain
            require(physical == state.captures[name], 'actual caller differs from its captured source')
            selected = state.prior if name == PATH else state.companion_prior
            selected, selected_take, relation = _ADDITIVE_PREDECESSOR(
                self._root, name, selected, take=state.prior_take)
            if relation is not None:
                self._additive_histories[name] = relation
            projected, caller_view = caller_history.prepare(
                self._root, {name: selected}, take=selected_take)
            if caller_view is not None:
                selected, selected_take = projected[name], caller_view['prior_take']
                self._caller_source_histories[name] = caller_view
            if pin(selected) == native_history.KNOWN_CURRENT.get(name):
                require(self._capture_path(self._root / additive._BASE_SELF)
                        == additive._BASE_EXECUTED_SOURCE, 'original complete source reader differs')
                projected, native_view = native_history.prepare(
                    self._root, {name: selected}, take=selected_take)
                selected, selected_take = projected[name], native_view['prior_take']
                self._native_source_histories[name] = native_view
            selected, result = current_history.result_predecessor(
                self._root, name, selected, take=selected_take)
            if result is not None:
                self._result_source_history[name] = result
            self._captured[name] = predecessor(
                name, selected, root=self._root, take=selected_take)
            if name in self._native_source_histories:
                native_history.verify_unchanged(self._native_source_histories[name])
        return self._captured[name]

    def finish(self):
        self._capture_domain()
        proof = super().finish()
        self._deadline_domain.verify()
        proof['current_deadline_source_admission'] = self._deadline_domain.review()
        return proof


def capture_caller_terminal_admission(root, records, *, authority):
    root = Path(root)
    if (type(records) is not dict or authority not in additive.retained.CALLER_AUTHORITIES
            or PATH not in records or pin(custody._PHYSICAL(root / PATH)[0]) != CURRENT):
        return _CAPTURE_TERMINAL(root, records, authority=authority)
    return CurrentAdmission(root, records, authority)


def _inventory_domain(admission):
    require(type(admission) is dict and type(admission.get('captured_files')) is dict,
            'complete physical admission required')
    state = prepare(ROOT, custody._PHYSICAL(ROOT / PATH)[0])
    require(admission.get('current_deadline_source_admission') == state.review(),
            'complete current source admission review differs')
    for name, raw in state.captures.items():
        require(admission['captured_files'].get(name) == pin(raw),
                'current inventory is not bound to physical capture: ' + name)
    original = json.loads(state.captures['tests/fixtures/hia_emission_original_73f1634/original-freeze.json'])
    state.verify()
    return state, original


def complete_current_inventory(modules, original_ids, admission):
    """Retain every original ID and add every method from the complete actual source."""
    if 'current_deadline_source_admission' not in admission:
        if admission.get('captured_files', {}).get(PATH) == CURRENT:
            raise ValueError('current deadline caller: current physical source lost its complete review')
        return _COMPLETE_INVENTORY(modules, original_ids, admission)
    state, original = _inventory_domain(admission)
    try:
        modules, original_ids = list(modules), list(original_ids)
        require(len(set(modules)) == len(modules) and all(module in original['callers'] for module in modules),
                'duplicate or unknown original module')
        fixed_ids = [item for module in modules for item in original['callers'][module]['recorded_ids']]
        require(original_ids == fixed_ids, 'missing, additional, duplicated or reordered original method')
        comparison = deepcopy(admission)
        comparison['captured_files'][PATH] = dict(PRIOR)
        comparison['captured_files'][COMPANION] = dict(COMPANION_PRIOR)
        retained = _COMPLETE_INVENTORY(modules, original_ids, comparison)
        additions = list(retained['additional_ordered_ids'])
        for name, record in state._spec['methods'].items():
            module = name[:-3].replace('/', '.')
            if module in modules:
                additions.extend(module + '.' + method for method in record['additional'])
        require(len(set(original_ids + additions)) == len(original_ids) + len(additions),
                'complete current inventory contains duplicate or retained additions')
        complete = [item for module in modules for item in sorted(original_ids + additions)
                    if item.rsplit('.', 2)[0] == module]
        require([item for item in complete if item not in additions] == original_ids
                and len(complete) == len(original_ids) + len(additions),
                'complete current inventory lost an original method')
        state.verify()
        return {**retained, 'schema': SCHEMA + '.inventory',
                'additional_ordered_ids': [item for item in complete if item in additions],
                'complete_ordered_ids': complete, 'all_current_methods_unfiltered': True,
                'current_deadline_source_admission': state.review(), **QUALIFICATION}
    finally:
        state.verify()


def observe_current_inventory(modules, original_ids, admission):
    inventory = complete_current_inventory(modules, original_ids, admission)
    from tools.run_hia_unittest_gate import load_declared_suite
    suite, actual = load_declared_suite(modules)
    require(list(actual) == inventory['complete_ordered_ids']
            and suite.countTestCases() == len(inventory['complete_ordered_ids']),
            'unfiltered current TestLoader differs from complete source inventory')
    return inventory
