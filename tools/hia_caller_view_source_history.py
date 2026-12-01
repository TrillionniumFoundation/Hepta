"""Exact caller-view successors over live, separately retained source captures.

This reader restores complete prior files for their existing source gates.
It changes no original assertion, fixture pin, budget or product behavior.
"""
from hashlib import sha256
import json
from pathlib import Path

SELF = 'tools/hia_caller_view_source_history.py'
FIXTURE = 'tests/fixtures/hia_caller_view_source_history_v2.json'
FIXTURE_PIN = {'bytes': 20138, 'sha256': 'cc8a16e6dbb72712d6031bd4a805674171038ac660f220cfcdaaafce3c81f320'}
PREVIOUS_FIXTURE = 'tests/fixtures/hia_caller_view_source_history_v1.json'
PREVIOUS_FIXTURE_PIN = {'bytes': 10989, 'sha256': '3e0fd199097b928487d2af63a7cb0827f91a6381aff11d3b9c93f9df94892473'}
UPDATED_PATH = 'tests/test_hia_execution_budget_native.py'
JOURNAL_CURRENT = {
    'tests/test_hia_agent_journal_native.py': {'bytes': 49278, 'sha256': 'ddbde0d7acad16eb5b5229078dafe53e93cc527377de95951f047f27a9c32d64'},
    'tools/qualify_hia_agent_journal_callers.py': {'bytes': 9803, 'sha256': '3d2d72f64d6db4e3fcbee718d3062d23aabb6adfaf68e29dca3c0b5baba107b0'},
}
CURRENT = {
    "tests/hia_caller_terminal_admission.py": {
        "bytes": 31387,
        "sha256": "31cfa911b1cca0b57abdbedb931923d93f7f01358cb3062a8c6723b272da13db"
    },
    "tests/hia_native_transport_worker_successor.py": {
        "bytes": 112653,
        "sha256": "c845d587176abb9de4f4b9a74c3a0324bada9e3b491549e332ba91328bb8330f"
    },
    "tests/test_hia_execution_budget_native.py": {
        "bytes": 59209,
        "sha256": "0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78"
    }
}
PRIOR = {
    "tests/hia_caller_terminal_admission.py": {
        "bytes": 29791,
        "sha256": "46111a1e82ba4fbb7153162325ddbdda531d6e0d18de80a6ad58adcb6a3c0b0b"
    },
    "tests/hia_native_transport_worker_successor.py": {
        "bytes": 111529,
        "sha256": "d7d1365bd6544e22a0fbe35d97412bed5c7bccd72b8036183100e39d16872be1"
    },
    "tests/test_hia_execution_budget_native.py": {
        "bytes": 56700,
        "sha256": "0e78c223a6b905a13497db0090405e81b42d99f75ec321f92c491e4e362b6d36"
    }
}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
SCHEMA = 'hepta.hia.caller-view-source-history.v1'


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('caller source history requires immutable complete bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _pairs(rows):
    result = {}
    for key, value in rows:
        if key in result:
            raise ValueError('duplicate caller source history field')
        result[key] = value
    return result


def _relative(root, path):
    path = Path(path)
    try:
        name = path.relative_to(root).as_posix()
    except ValueError as error:
        raise ValueError('caller source history path escaped its root') from error
    if name in ('', '.') or any(x in ('', '.', '..', '.git') for x in name.split('/')):
        raise ValueError('caller source history path is not canonical')
    return name


def _bytes(value):
    if type(value) is not str:
        raise ValueError('caller source history splice is not hexadecimal bytes')
    try:
        raw = bytes.fromhex(value)
    except ValueError as error:
        raise ValueError('caller source history splice is not hexadecimal bytes') from error
    if raw.hex() != value:
        raise ValueError('caller source history splice is not canonical')
    return raw


def _inverse(name, raw, row):
    if (type(row) is not dict or set(row) != {'current', 'prior', 'splices'}
            or row['current'] != CURRENT[name] or row['prior'] != PRIOR[name]
            or pin(raw) != CURRENT[name] or type(row['splices']) is not list
            or not row['splices']):
        raise ValueError('caller source history complete relation differs')
    previous_old = previous_new = -1
    for item in row['splices']:
        if type(item) is not dict or set(item) != {'old_offset', 'new_offset', 'old', 'new'}:
            raise ValueError('caller source history splice scope differs')
        old, new = _bytes(item['old']), _bytes(item['new'])
        a, b = item['old_offset'], item['new_offset']
        if (type(a) is not int or type(b) is not int or a < 0 or b < 0
                or a <= previous_old or b <= previous_new or old == new):
            raise ValueError('caller source history splice position differs')
        previous_old, previous_new = a + len(old) - 1, b + len(new) - 1
    prior = raw
    for item in reversed(row['splices']):
        old, new = _bytes(item['old']), _bytes(item['new'])
        offset = item['new_offset']
        if prior[offset:offset + len(new)] != new:
            raise ValueError('caller source history current splice differs')
        prior = prior[:offset] + old + prior[offset + len(new):]
    if pin(prior) != PRIOR[name]:
        raise ValueError('caller source history whole predecessor differs')
    replayed = prior
    for item in reversed(row['splices']):
        old, new = _bytes(item['old']), _bytes(item['new'])
        offset = item['old_offset']
        if replayed[offset:offset + len(old)] != old:
            raise ValueError('caller source history original splice differs')
        replayed = replayed[:offset] + new + replayed[offset + len(old):]
    if replayed != raw:
        raise ValueError('caller source history whole forward replay differs')
    return prior


class _History:
    def __init__(self, root, take):
        self.root, self.take = Path(root), take
        self.captures, self._initial, self.views, self._views = {}, {}, {}, {}
        self.review = {'schema': SCHEMA, 'prior_projection_is_physical_source': False,
            'physical_capture_rewritten': False, 'whole_native_delivery_qualified': False,
            'terminal_reread_identical': False}

    def capture(self, path):
        name = _relative(self.root, path)
        raw = self.take(Path(path))
        pin(raw)
        if name in self._initial and raw != self._initial[name]:
            raise ValueError('caller source history input changed: ' + name)
        self._initial[name] = raw
        self.captures[name] = raw
        self.review['terminal_reread_identical'] = False
        return raw

    def prior_take(self, path):
        raw = self.capture(path)
        name = _relative(self.root, path)
        if name in CURRENT and pin(raw) == CURRENT[name]:
            if name not in self.views:
                self.views[name] = _inverse(name, raw, self.records[name])
                self._views[name] = self.views[name]
            if self.views != self._views:
                raise ValueError('caller source history predecessor view was rewritten')
            return self.views[name]
        return raw

    def verify(self):
        if (self.captures != self._initial or self.views != self._views
                or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
            raise ValueError('caller source history executed reader or capture changed')
        for name, expected in tuple(self._initial.items()):
            if self.capture(self.root / name) != expected:
                raise ValueError('caller source history terminal input changed: ' + name)
        if (self.review.get('schema') != SCHEMA
                or self.review.get('prior_projection_is_physical_source') is not False
                or self.review.get('physical_capture_rewritten') is not False
                or self.review.get('whole_native_delivery_qualified') is not False):
            raise ValueError('caller source history cannot grant product qualification')
        for name, raw in self.views.items():
            if pin(raw) != PRIOR[name] or pin(self.captures[name]) != CURRENT[name]:
                raise ValueError('caller source history full source identities changed')
        self.review.update(authority={'path': FIXTURE, **FIXTURE_PIN},
            original_authority={'path': PREVIOUS_FIXTURE, **PREVIOUS_FIXTURE_PIN},
            captured_inputs={name: pin(raw) for name, raw in self.captures.items()},
            complete_predecessors={name: pin(raw) for name, raw in self.views.items()},
            complete_current_forward_replay_verified=True, terminal_reread_identical=True)


def prepare(root, supplied, *, take=Path.read_bytes):
    if type(supplied) is not dict:
        raise ValueError('caller source history inputs are not a mapping')
    if any(name in JOURNAL_CURRENT and pin(raw) == JOURNAL_CURRENT[name]
           for name, raw in supplied.items()):
        if any(name in CURRENT and pin(raw) == CURRENT[name] for name, raw in supplied.items()):
            raise ValueError('journal caller sources require their separate explicit history domain')
        from tools import hia_journal_caller_source_history as journal_history
        return journal_history.prepare(root, supplied, take=take)
    if not any(name in CURRENT and pin(raw) == CURRENT[name] for name, raw in supplied.items()):
        return dict(supplied), None
    state = _History(root, take)
    for name, raw in supplied.items():
        if state.capture(state.root / name) != raw:
            raise ValueError('caller source history supplied bytes differ from their input view')
    if state.capture(state.root / SELF) != _EXECUTED_SOURCE:
        raise ValueError('caller source history imported another reader')
    frozen = state.capture(state.root / FIXTURE)
    if pin(frozen) != FIXTURE_PIN:
        raise ValueError('caller source history fixed authority changed')
    previous_raw = state.capture(state.root / PREVIOUS_FIXTURE)
    if pin(previous_raw) != PREVIOUS_FIXTURE_PIN:
        raise ValueError('caller source history original authority changed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    previous = json.loads(previous_raw, object_pairs_hook=_pairs)
    original_fields = {'schema', 'base_commit', 'files', 'original_fixed_authorities_changed',
                       'original_test_methods_and_budgets_changed', 'whole_native_delivery_qualified'}
    successor_fields = {'previous_authority', 'updated_paths', 'updated_source_commit',
                        'updated_source_parent_commit'}
    if (type(value) is not dict or type(previous) is not dict
            or set(value) != original_fields | successor_fields
            or set(previous) != original_fields
            or value['schema'] != 'hepta.hia.caller-view-source-history.v2'
            or previous['schema'] != SCHEMA
            or value['previous_authority'] != {'path': PREVIOUS_FIXTURE, **PREVIOUS_FIXTURE_PIN}
            or value['updated_paths'] != [UPDATED_PATH]
            or value['updated_source_commit'] != 'e6e3c12d6563b66eb22b030c12b4b0dd5febe39c'
            or value['updated_source_parent_commit'] != '3164fc9c2bfa9820b1cc1c7295c68e0397169242'):
        raise ValueError('caller source history fixed successor scope differs')
    for document in (previous, value):
        if (document['base_commit'] != 'e72d3d8c22b42c905b6c97e1f3b10d51442bb5f2'
                or type(document['files']) is not dict or set(document['files']) != set(CURRENT)
                or document['original_fixed_authorities_changed'] is not False
                or document['original_test_methods_and_budgets_changed'] is not False
                or document['whole_native_delivery_qualified'] is not False):
            raise ValueError('caller source history fixed scope differs')
    for name, row in value['files'].items():
        original = previous['files'][name]
        if (type(row) is not dict or set(row) != {'current', 'prior', 'splices'}
                or row['current'] != CURRENT[name] or row['prior'] != PRIOR[name]
                or row['prior'] != original['prior']
                or (name != UPDATED_PATH and row != original)):
            raise ValueError('caller source history changed an unselected original relation')
    state.records = value['files']
    projected = {name: state.prior_take(state.root / name) for name in supplied}
    state.verify()
    return projected, {'_state': state, 'prior_take': state.prior_take,
                       'captures': state.captures, 'review': state.review}


def verify_unchanged(history):
    if history is None:
        return
    if type(history) is dict and history.get('_journal_successor') is True:
        from tools import hia_journal_caller_source_history as journal_history
        journal_history.verify_unchanged(history)
        return
    if (type(history) is not dict or set(history) != {'_state', 'prior_take', 'captures', 'review'}
            or type(history['_state']) is not _History
            or history['prior_take'] != history['_state'].prior_take
            or history['captures'] is not history['_state'].captures
            or history['review'] is not history['_state'].review):
        raise ValueError('caller source history state was substituted')
    history['_state'].verify()
