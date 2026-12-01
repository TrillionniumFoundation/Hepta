"""Two complete Journal caller successors over unchanged historical domains.

Current source files are captured physically before the fixed inverse runs.
The existing v1/v2 caller reader still owns its three independent relations.
This additional source view grants no current-product execution qualification.
"""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
import stat

SELF = 'tools/hia_journal_caller_source_history.py'
FIXTURE = 'tests/fixtures/hia_journal_caller_source_history_v1.json'
FIXTURE_PIN = {'bytes': 6294, 'sha256': '9813c3d8629a7ef5f2f40165d21d051a7350b671f48b6295211f6c6f248513f5'}
PRIOR_SOURCE_COMMIT = 'e79439acff73509b6039a86e9be40eed76bf3138'
CURRENT_SOURCE_COMMIT = '485f42c3600b8efb63eb30cead9710f925341288'
DISPATCHER = 'tools/hia_caller_view_source_history.py'
DISPATCHER_PIN = {'bytes': 12966, 'sha256': 'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
COLD_READER = 'tools/hia_native_cold_caller_history.py'
COLD_READER_PIN = {'bytes': 44659, 'sha256': '0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}
CURRENT = {
    'tests/test_hia_agent_journal_native.py': {'bytes': 49278, 'sha256': 'ddbde0d7acad16eb5b5229078dafe53e93cc527377de95951f047f27a9c32d64'},
    'tools/qualify_hia_agent_journal_callers.py': {'bytes': 9803, 'sha256': '3d2d72f64d6db4e3fcbee718d3062d23aabb6adfaf68e29dca3c0b5baba107b0'},
}
PRIOR = {
    'tests/test_hia_agent_journal_native.py': {'bytes': 48895, 'sha256': 'ca519da2e7dd577e30a9465544376c0bc5637d21b5a9a3eea5882127121d1933'},
    'tools/qualify_hia_agent_journal_callers.py': {'bytes': 9065, 'sha256': 'fc2ad819fd36889164a24069bcd77e60849e1f985406e5bbdccd65dca3cfc6a1'},
}
AUTHORITIES = {
    'tests/fixtures/hia_native_cold_caller_integration_20261127.json': {'bytes': 236242, 'sha256': 'ce9a293352ac12adb153ae91036915826f4a121a5b3668d8ffbd2f64e375e476'},
    'tests/fixtures/hia_native_cold_caller_relations_20261127.json': {'bytes': 234857, 'sha256': '28810aa4aea3e1297a2b09bc7f34a6aa8683f301f9aaab5eef5af1f0705f07b3'},
}
SCHEMA = 'hepta.hia.journal-caller-source-history.v1'
SCOPE = 'EXPLICIT_JOURNAL_CALLER_EVIDENCE_AND_DEVELOPMENT_SOURCE_HISTORY'
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('Journal history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _pairs(rows):
    value = {}
    for name, item in rows:
        if name in value:
            raise ValueError('Journal history contains a duplicate field')
        value[name] = item
    return value


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _relative(root, path):
    path = Path(path)
    try:
        name = path.relative_to(root).as_posix()
    except ValueError as error:
        raise ValueError('Journal source history path escaped its root') from error
    if name in ('', '.') or any(part in ('', '.', '..', '.git') for part in name.split('/')):
        raise ValueError('Journal source history path is not canonical')
    return name


def _review_bytes(review):
    return json.dumps({name: value for name, value in review.items()
                       if name != 'terminal_reread_identical'}, sort_keys=True)


class _History:
    def __init__(self, root, take):
        self.root, self.take = Path(root).resolve(strict=True), take
        self.captures, self._initial, self._modes = {}, {}, {}
        self.views, self._views = {}, {}
        self.legacy, self.review, self._review = None, None, None

    def capture(self, path):
        path = Path(path)
        name = _relative(self.root, path)
        cursor = path
        while cursor != self.root:
            if stat.S_ISLNK(cursor.lstat().st_mode):
                raise ValueError('Journal source history uses a symlink: ' + name)
            cursor = cursor.parent
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError('Journal source history is not an owned regular file: ' + name)
        raw = self.take(path)
        pin(raw)
        if path.read_bytes() != raw or _stamp(before) != _stamp(path.lstat()):
            raise ValueError('Journal source argument differs from its physical source: ' + name)
        if (name in self._initial and (self._initial[name] != raw
                or self._modes[name] != stat.S_IMODE(before.st_mode))):
            raise ValueError('Journal source history input changed: ' + name)
        if name in self.captures and self.captures[name] != raw:
            raise ValueError('Journal source history capture was rewritten: ' + name)
        self._initial[name], self._modes[name] = raw, stat.S_IMODE(before.st_mode)
        self.captures[name] = raw
        if self.review is not None:
            self.review['terminal_reread_identical'] = False
        return raw

    def prior_take(self, path):
        raw = self.capture(path)
        name = _relative(self.root, path)
        if self.views != self._views:
            raise ValueError('Journal source history predecessor was rewritten')
        if name in CURRENT:
            if pin(raw) != CURRENT[name]:
                raise ValueError('Journal source history lost its complete current source')
            return self.views[name]
        if self.legacy is None:
            raise ValueError('Journal source history lost its original caller dependency view')
        return self.legacy['prior_take'](path)

    def verify(self):
        if (self.captures != self._initial or self.views != self._views
                or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
                or type(self.review) is not dict or _review_bytes(self.review) != self._review):
            raise ValueError('Journal source history state, review or executing reader changed')
        from tools import hia_caller_view_source_history as legacy
        legacy.verify_unchanged(self.legacy)
        for name in tuple(self._initial):
            self.capture(self.root / name)
        # A callback for a later input cannot rewrite an earlier physical file
        # after that file's last take. This terminal pass invokes no callback.
        for name, expected in self._initial.items():
            path = self.root / name
            cursor = path
            while cursor != self.root:
                if stat.S_ISLNK(cursor.lstat().st_mode):
                    raise ValueError('Journal terminal source uses a symlink: ' + name)
                cursor = cursor.parent
            before = path.lstat()
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or stat.S_IMODE(before.st_mode) != self._modes[name]
                    or path.read_bytes() != expected or _stamp(before) != _stamp(path.lstat())):
                raise ValueError('Journal source changed after final take: ' + name)
        if (self.captures != self._initial or self.views != self._views
                or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
            raise ValueError('Journal source history changed during terminal readback')
        for name, raw in self.views.items():
            if pin(raw) != PRIOR[name] or pin(self.captures[name]) != CURRENT[name]:
                raise ValueError('Journal source history complete source identities changed')
        self.review['captured_inputs'] = {name: {**pin(raw), 'mode': self._modes[name]}
                                          for name, raw in sorted(self._initial.items())}
        self.review['original_caller_view'] = json.loads(json.dumps(self.legacy['review']))
        self.review['terminal_reread_identical'] = True
        self._review = _review_bytes(self.review)


def prepare(root, supplied, *, take=Path.read_bytes):
    if type(supplied) is not dict:
        raise ValueError('Journal source history inputs are not a mapping')
    if not any(name in CURRENT and pin(raw) == CURRENT[name] for name, raw in supplied.items()):
        return dict(supplied), None
    if FIXTURE_PIN is None or CURRENT_SOURCE_COMMIT is None:
        raise ValueError('Journal source relation has not been frozen')
    history = _History(root, take)
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('Journal source history imported another reader')
    frozen = history.capture(history.root / FIXTURE)
    if pin(frozen) != FIXTURE_PIN:
        raise ValueError('Journal source history fixed authority differs')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    fields = {'schema', 'scope', 'source_commits', 'original_authorities', 'files',
              'historical_test_sources_unchanged', 'original_authorities_unchanged',
              'current_product_execution_qualified', 'whole_native_stack_qualified'}
    if (type(value) is not dict or set(value) != fields or value['schema'] != SCHEMA
            or value['scope'] != SCOPE
            or value['source_commits'] != {'prior': PRIOR_SOURCE_COMMIT, 'current': CURRENT_SOURCE_COMMIT}
            or value['original_authorities'] != AUTHORITIES
            or type(value['files']) is not dict or set(value['files']) != set(CURRENT)
            or value['historical_test_sources_unchanged'] is not True
            or value['original_authorities_unchanged'] is not True
            or value['current_product_execution_qualified'] is not False
            or value['whole_native_stack_qualified'] is not False):
        raise ValueError('Journal source history authority scope differs')
    for name, expected in AUTHORITIES.items():
        raw = history.capture(history.root / name)
        if pin(raw) != expected:
            raise ValueError('Journal source history original authority changed: ' + name)
        original = json.loads(raw, object_pairs_hook=_pairs)
        if any(original['files'][path]['current'] != prior for path, prior in PRIOR.items()):
            raise ValueError('Journal source history lost an original complete cold caller')
    if pin(history.capture(history.root / COLD_READER)) != COLD_READER_PIN:
        raise ValueError('Journal source history original cold reader changed')
    from tools import hia_frozen_component_sources as engine
    raw = history.capture(history.root / ENGINE)
    if pin(raw) != ENGINE_PIN or Path(engine.__file__).read_bytes() != raw:
        raise ValueError('Journal source history immutable inverse engine changed')
    for name, expected in CURRENT.items():
        raw = history.capture(history.root / name)
        if pin(raw) != expected:
            raise ValueError('Journal source history complete group is mixed or unreviewed: ' + name)
        history.views[name] = engine.history_inverse(raw, value['files'][name], PRIOR[name])
    history._views = dict(history.views)
    from tools import hia_caller_view_source_history as legacy
    raw = history.capture(history.root / DISPATCHER)
    if pin(raw) != DISPATCHER_PIN or Path(legacy.__file__).read_bytes() != raw:
        raise ValueError('Journal source history original caller dispatcher changed')
    legacy_inputs = {name: history.capture(history.root / name) for name in legacy.CURRENT}
    if any(pin(raw) != legacy.CURRENT[name] for name, raw in legacy_inputs.items()):
        raise ValueError('Journal source history original caller dependency group differs')
    _, history.legacy = legacy.prepare(history.root, legacy_inputs, take=history.capture)
    if history.legacy is None:
        raise ValueError('Journal source history omitted its original caller dependency domain')
    for name, raw in supplied.items():
        if history.capture(history.root / name) != raw:
            raise ValueError('Journal source history argument is not its physical capture')
    history.review = {
        'schema': SCHEMA, 'scope': SCOPE,
        'relation_authority': {'path': FIXTURE, **FIXTURE_PIN},
        'original_authorities': json.loads(json.dumps(AUTHORITIES)),
        'complete_current': json.loads(json.dumps(CURRENT)),
        'complete_predecessors': json.loads(json.dumps(PRIOR)),
        'complete_inverse_and_forward_replay_verified': True,
        'prior_projection_is_physical_source': False,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
        'terminal_reread_identical': False,
    }
    history._review = _review_bytes(history.review)
    projected = {name: history.prior_take(history.root / name) for name in supplied}
    history.verify()
    return projected, {'_journal_successor': True, '_state': history,
                       'prior_take': history.prior_take, 'captures': history.captures,
                       'review': history.review}


def verify_unchanged(history):
    if history is None:
        return
    if (type(history) is not dict or set(history) != {
            '_journal_successor', '_state', 'prior_take', 'captures', 'review'}
            or history['_journal_successor'] is not True or type(history['_state']) is not _History
            or history['prior_take'] != history['_state'].prior_take
            or history['captures'] is not history['_state'].captures
            or history['review'] is not history['_state'].review):
        raise ValueError('Journal source history state was substituted')
    history['_state'].verify()
