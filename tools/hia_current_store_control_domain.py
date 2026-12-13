"""Current physical Store sources and named retained comparison inputs.

This recovered candidate preserves the original readers and fixed authorities.
Complete byte inverses and terminal physical rereads grant source comparison
only, never current product or whole native execution qualification.
"""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path

from tools import hia_current_store_source_history as retained
from tools import hia_frozen_component_sources as frozen
from tools import hia_store_registration_source_history as registration

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_store_control_domain.py'
FIXTURE = 'tests/fixtures/hia_current_store_control_domain_v1.json'
FIXTURE_SHA256 = 'becfdb18a201202cd02fb271dcbde711b2fa2c42a341f21186a1dae4b38bd20a'
SERVICE = 'hepta/hia_agent_service.py'
SCHEMA = 'hepta.hia.current-store-control-domain.v1'
CURRENT_SERVICE = {'bytes': 330634, 'sha256': 'c04126ec136c2b5f7d2f1e9234ba65f2f5065aa0965d652d0d73b00e750ecaf9'}
QUALIFICATION = {'current_product_execution_qualified': False,
                 'whole_native_stack_qualified': False,
                 'prior_projection_is_physical_source': False,
                 'physical_capture_rewritten': False}
_OWN_PATH = Path(__file__).absolute()
_PHYSICAL = registration._physical
_OWN_BYTES, _OWN_IDENTITY = _PHYSICAL(_OWN_PATH)
_INVERSE = frozen.history_inverse
_RETAINED = {name: getattr(retained, name) for name in (
    'restore', 'verify_unchanged', 'reviewed_source', 'restore_reader_evaluation_test')}


def require(condition, message):
    if not condition:
        raise ValueError('current Store control domain: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def definition(raw, name):
    nodes = [node for node in ast.walk(ast.parse(raw))
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name]
    require(len(nodes) == 1, 'one complete definition required: ' + name)
    node = nodes[0]
    first = min([node.lineno] + [item.lineno for item in node.decorator_list]) - 1
    return b''.join(raw.splitlines(keepends=True)[first:node.end_lineno])


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'duplicate fixed authority field')
        value[key] = item
    return value


class Capture:
    """Read physical bytes before a callback and retain inode/mode custody."""
    def __init__(self, root, take=Path.read_bytes):
        self.root = Path(root).absolute()
        self.take = take
        self._root, self._take = self.root, take
        self.captures, self._saved, self._identities = {}, {}, {}

    def name(self, path):
        path = Path(path)
        if not path.is_absolute():
            path = self.root / path
        try:
            name = path.relative_to(self.root).as_posix()
        except ValueError as error:
            raise ValueError('current Store control domain: source escaped its root') from error
        require(name not in ('', '.') and all(part not in ('', '.', '..', '.git')
                for part in name.split('/')), 'noncanonical physical source path')
        return path, name

    def capture(self, path):
        require(self.root == self._root and self.take is self._take,
                'capture root or callback changed')
        path, name = self.name(path)
        raw, identity = _PHYSICAL(path)
        require(self.take(path) == raw and _PHYSICAL(path) == (raw, identity),
                'callback differs from actual physical bytes: ' + name)
        if name in self._saved:
            require(self._saved[name] == raw and self._identities[name] == identity,
                    'physical source identity changed: ' + name)
        self.captures[name] = self._saved[name] = raw
        self._identities[name] = identity
        return raw

    def verify(self):
        require(self.root == self._root and self.take is self._take,
                'capture root or callback changed at terminal')
        require(self.captures == self._saved, 'mutable physical capture differs')
        require(Path(__file__).absolute() == _OWN_PATH
                and _PHYSICAL(_OWN_PATH) == (_OWN_BYTES, _OWN_IDENTITY)
                and registration._physical is _PHYSICAL and frozen.history_inverse is _INVERSE,
                'executing source or immutable reader binding differs')
        for name, raw in tuple(self._saved.items()):
            path = self.root / name
            expected = raw, self._identities[name]
            require(_PHYSICAL(path) == expected and self.take(path) == raw
                    and _PHYSICAL(path) == expected,
                    'physical source changed at terminal: ' + name)
        require(self.captures == self._saved, 'last callback changed a prior capture')
        for name, raw in self._saved.items():
            require(_PHYSICAL(self.root / name) == (raw, self._identities[name]),
                    'last callback changed a previously read source: ' + name)


class StoreControlDomain(Capture):
    def __init__(self, root, captured, take=Path.read_bytes):
        super().__init__(root, take)
        require(type(captured) is dict and captured, 'nonempty physical input mapping required')
        fixed = self.capture(self.root / FIXTURE)
        require(sha256(fixed).hexdigest() == FIXTURE_SHA256, 'fixed complete relation differs')
        self._spec = json.loads(fixed, object_pairs_hook=_pairs)
        self._fixed_spec = deepcopy(self._spec)
        require(set(self._spec) == {'schema', 'source_base', 'cold_source_base', 'restored_v4_commit',
                                   'current', 'context', 'readers', 'authorities', 'service_relation',
                                   'service_pre_v4_relation', 'unchanged_definitions', 'qualification'}
                and self._spec['schema'] == SCHEMA and self._spec['qualification'] == QUALIFICATION,
                'closed source relation schema or qualification differs')
        require(self.capture(self.root / SELF) == _OWN_BYTES, 'executing wrapper bytes differ')
        for name, expected in {**self._spec['current'], **self._spec['context'],
                               **self._spec['readers'], **self._spec['authorities']}.items():
            require(pin(self.capture(self.root / name)) == expected,
                    'unreviewed complete composition: ' + name)
        for name, raw in captured.items():
            require(type(name) is str and self.capture(self.root / name) == raw,
                    'input is not its actual physical capture')
        for name, expected in self._spec['readers'].items():
            module = importlib.import_module(name[:-3].replace('/', '.'))
            require(pin(_PHYSICAL(Path(module.__file__).absolute())[0]) == expected,
                    'imported retained reader source differs: ' + name)
        for name, function in _RETAINED.items():
            require(getattr(retained, name) is function, 'retained reader callable changed')
        service = self.captures[SERVICE]
        relation = self._spec['service_relation']
        previous = {'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']}
        self._prior = {SERVICE: _INVERSE(service, relation, previous)}
        before_v4 = self._spec['service_pre_v4_relation']
        _INVERSE(service, before_v4, {'bytes': before_v4['old_bytes'],
                                    'sha256': before_v4['old_sha256']})
        for name, expected in self._spec['unchanged_definitions'].items():
            body = definition(service, name)
            require(pin(body) == expected and body == definition(self._prior[SERVICE], name),
                    'retained evaluation function changed: ' + name)
        self._prior[registration.SOURCE] = registration._predecessor(
            self.captures[registration.SOURCE])
        require(pin(self._prior[registration.SOURCE]) == registration.PRIOR,
                'registered lifecycle complete predecessor differs')
        self._prior_fixed = dict(self._prior)
        self.verify()

    def verify(self):
        super().verify()
        require(self._spec == self._fixed_spec and self._prior == self._prior_fixed,
                'fixed relation or named comparison inputs changed')
        for name, function in _RETAINED.items():
            require(getattr(retained, name) is function, 'retained reader callable changed')

    def prior_take(self, path):
        raw = self.capture(path)
        _path, name = self.name(path)
        require(self._prior == self._prior_fixed, 'named comparison inputs changed')
        return self._prior.get(name, raw)

    def project(self, captured):
        require(self._prior == self._prior_fixed, 'named comparison inputs changed')
        return {name: self._prior.get(name, raw) for name, raw in captured.items()}

    def review(self):
        self.verify()
        return {'schema': SCHEMA + '.review',
                'actual_physical_current': {name: pin(self.captures[name]) for name in self._spec['current']},
                'context': deepcopy(self._spec['context']),
                'retained_comparison_inputs': {name: pin(raw) for name, raw in self._prior.items()},
                'fixed_relation': {'path': FIXTURE, **pin(self.captures[FIXTURE])},
                'complete_inverse_and_forward_replay_verified': True,
                'unchanged_definitions': deepcopy(self._spec['unchanged_definitions']),
                'terminal_reread_identical': True, **QUALIFICATION}


def prepare(root, captured, *, take=Path.read_bytes):
    selected = ROOT if root is None else Path(root).absolute()
    actual, _identity = _PHYSICAL(selected / SERVICE)
    if pin(actual) != CURRENT_SERVICE:
        return None
    return StoreControlDomain(selected, captured, take)


def _review(state, prior):
    return {**deepcopy(prior['review']), 'schema': SCHEMA + '.store-review',
            'complete_current': {name: pin(state.captures[name]) for name in frozen.CURRENT},
            'retained_source_history_review': deepcopy(prior['review']),
            'current_store_control_domain': state.review(), **QUALIFICATION,
            'terminal_reread_identical': True}


def restore(captured, *, root=None, take=Path.read_bytes):
    state = prepare(root, captured, take=take)
    if state is None:
        return _RETAINED['restore'](captured, root=root, take=take)
    try:
        restored, prior = _RETAINED['restore'](state.project(captured), root=state.root, take=state.prior_take)
        require(prior is not None, 'retained whole-source admission is missing')
        history = {'current_store_control_domain': state, 'retained_history': prior,
                   'captures': state.captures, 'review': _review(state, prior)}
        verify_unchanged(history)
        return restored, history
    finally:
        state.verify()


def verify_unchanged(history):
    if history is None or 'current_store_control_domain' not in history:
        return _RETAINED['verify_unchanged'](history)
    state, prior = history['current_store_control_domain'], history['retained_history']
    _RETAINED['verify_unchanged'](prior)
    state.verify()
    require(set(history) == {'current_store_control_domain', 'retained_history', 'captures', 'review'}
            and history['captures'] is state.captures and history['review'] == _review(state, prior),
            'complete Store review or false qualification changed')


def restore_service(raw, *, root=None, take=Path.read_bytes):
    values, history = restore({SERVICE: raw}, root=root, take=take)
    verify_unchanged(history)
    return values[SERVICE]


def restore_evaluation_test(raw, *, root=None, take=Path.read_bytes):
    values, history = restore({frozen.EVALUATION_TEST: raw}, root=root, take=take)
    verify_unchanged(history)
    return values[frozen.EVALUATION_TEST]


def _read(root, name, raw, take, function):
    state = prepare(root, {name: raw}, take=take)
    if state is None:
        return function(Path(root), name, raw, take)
    try:
        return function(state.root, name, state.project({name: raw})[name], state.prior_take)
    finally:
        state.verify()


def restore_reader_evaluation_test(raw, *, root, take=Path.read_bytes):
    return _read(root, frozen.EVALUATION_TEST, raw, take,
                 lambda selected, _name, value, reader: _RETAINED['restore_reader_evaluation_test'](
                     value, root=selected, take=reader))


def reviewed_source(root, name, raw, *, take=Path.read_bytes):
    return _read(root, name, raw, take,
                 lambda selected, path, value, reader: _RETAINED['reviewed_source'](
                     selected, path, value, take=reader))
