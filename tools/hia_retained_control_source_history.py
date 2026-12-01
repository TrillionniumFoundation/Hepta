"""Exact data-only source views for two retained, unchanged control domains.

The three original Git source pairs and the exact scalar-catalog successor
restore comparison inputs. They never
replace physical captures or execute a restored implementation. Each caller
continues to enforce its original fixture, assertions and time budgets.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat

SELF = 'tools/hia_retained_control_source_history.py'
FIXTURE = 'tests/fixtures/hia_retained_control_sources_v1.json'
FIXTURE_PIN = {'bytes': 17008, 'sha256': 'c106f363551676f6a56fb5a6ee010f73511def2ee85e536ecb029d835e665cd1'}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
SCHEMA = 'hepta.hia.retained-control-source-history.v1'
SCOPE = 'COMPLETE_DATA_ONLY_RETAINED_CONTROL_SOURCE_VIEWS'
GROUPS = {
    'artifact-terminal': ['hepta/hia_service_artifact_native.py'],
    'cli-word-catalog': ['hepta/hia_opcodes.py', 'hepta/hia_schema.py'],
}
PRIOR = {
    'hepta/hia_service_artifact_native.py': {'bytes': 18766, 'sha256': '510bc29c20b61c69b44159cb29af8f1b40ae1362ee1e21171cd8dd40c2b11bd6'},
    'hepta/hia_opcodes.py': {'bytes': 21931, 'sha256': '529e955982e6db362cd8d9f73543aed28e5fb8c0dbb107364e3eb919987fd58f'},
    'hepta/hia_schema.py': {'bytes': 5793, 'sha256': '5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d'},
}
CURRENT = {
    'hepta/hia_service_artifact_native.py': {'bytes': 20286, 'sha256': '4480e3275ebba51001917c7bc0f3301ec860049b763c59837936f6a05fcd1fb4'},
    'hepta/hia_opcodes.py': {'bytes': 23195, 'sha256': 'd7e99106354a1f69c925fc066f55be91102a40a64bce76f2005db49443d291e9'},
    'hepta/hia_schema.py': {'bytes': 6731, 'sha256': 'ffdc1cdaf89b9e14c7a4f82450f761e59b61b66cd0506f3d21f605b98a5e5d4f'},
}
# The scalar-bound fast path is a complete, separately bound successor of the
# original catalog relation. Keep the original v1 fixture and word-memory
# authority unchanged; reverse this exact physical step before that relation.
SCALAR_CATALOG = 'hepta/hia_opcodes.py'
SCALAR_CATALOG_SOURCE_COMMITS = {
    'prior': 'b10764add7b2de8e827eb365cd0ca973a3a418c9',
    'current': 'b19e42128d7c485e1be613533c83b023c09f31f2',
}
SCALAR_CATALOG_RELATION = {'old_bytes': 23195,
 'old_sha256': 'd7e99106354a1f69c925fc066f55be91102a40a64bce76f2005db49443d291e9',
 'new_bytes': 23584,
 'new_sha256': 'b9ea614bfce6b66a9d108550114bc8845b4260490ddb756d3d419463075e44eb',
 'hunks': [{'old_offset': 771,
            'new_offset': 771,
            'old_hex': '',
            'new_hex': '23204f6e6c7920746865206f726967696e616c2065786163742036342d626974207769647468206f626a65637420726575736573206c69746572616c20626f756e64732e0a23204f7468657220776964746873206b65657020746865206f726967696e616c2061726974686d6574696320696e207468652073656c6563746564207369676e65646e657373206272616e63682e0a5f5343414c41525f57494454485f3634203d2036340a'},
           {'old_offset': 16652,
            'new_offset': 16822,
            'old_hex': '20202020202020206c6f772c2068696768203d20282d2831203c3c202862697473202d203129292c202831203c3c202862697473202d20312929202d203129206966207479702e73746172747377697468282269222920656c73652028302c202831203c3c206269747329202d2031290a',
            'new_hex': '20202020202020206c6f772c2068696768203d20280a20202020202020202020202028282d393232333337323033363835343737353830382c2039323233333732303336383534373735383037292069662062697473206973205f5343414c41525f57494454485f36340a20202020202020202020202020656c736520282d2831203c3c202862697473202d203129292c202831203c3c202862697473202d20312929202d203129290a2020202020202020202020206966207479702e7374617274737769746828226922290a202020202020202020202020656c7365202828302c203138343436373434303733373039353531363135292069662062697473206973205f5343414c41525f57494454485f36340a202020202020202020202020202020202020656c73652028302c202831203c3c206269747329202d203129290a2020202020202020290a'}]}
RETAINED_CURRENT = {name: dict(identity) for name, identity in CURRENT.items()}
CURRENT = {**CURRENT, SCALAR_CATALOG: {
    'bytes': SCALAR_CATALOG_RELATION['new_bytes'],
    'sha256': SCALAR_CATALOG_RELATION['new_sha256'],
}}

SOURCE_COMMITS = {
    'hepta/hia_service_artifact_native.py': {
        'prior': '725877c1d135256805d8e99105c576f548feaea2',
        'current': '918454d54f021495fce3743e8c841960dd986c10'},
    'hepta/hia_opcodes.py': {
        'prior': 'd99855451c8140899c85cf264b330a81a1c00362',
        'current': 'b10764add7b2de8e827eb365cd0ca973a3a418c9'},
    'hepta/hia_schema.py': {
        'prior': 'd99855451c8140899c85cf264b330a81a1c00362',
        'current': 'b10764add7b2de8e827eb365cd0ca973a3a418c9'},
}
ORIGINAL_AUTHORITIES = {
    'artifact-terminal': {'path': 'tests/fixtures/service_artifact_worker_terminal_v2.json',
        'bytes': 7628, 'sha256': '8b8533e77c8ff8b6f021f18c24f957684dab5ef01bd50b34435cf70af8d95959'},
    'cli-word-catalog': {'path': 'tests/fixtures/hia_cli_discovery_word_memory.json',
        'bytes': 170152, 'sha256': '278d8b2ae36291a849f195fa6a5627a0e5482d23d91135786eb93fd930ebca3e'},
}
_MAX_SOURCE_BYTES = 1 << 20


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('retained control source requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _pairs(items):
    value = {}
    for name, item in items:
        if name in value:
            raise ValueError('retained control source has duplicate data fields')
        value[name] = item
    return value


def _record(path):
    """Descriptor-relative nofollow read, including all parent directories."""
    path = Path(path)
    if not path.is_absolute() or any(part in ('.', '..') for part in path.parts):
        raise ValueError('retained control input path is not canonical')
    directory = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    descriptor = None
    try:
        for part in path.parts[1:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=directory)
            os.close(directory)
            directory = following
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=directory)
        before = os.fstat(descriptor)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or not 0 < before.st_size <= _MAX_SOURCE_BYTES):
            raise ValueError('retained control input is not a bounded sole regular file')
        pieces, left = [], _MAX_SOURCE_BYTES + 1
        while left:
            piece = os.read(descriptor, min(left, 65536))
            if not piece:
                break
            pieces.append(piece)
            left -= len(piece)
        raw = b''.join(pieces)
        after = os.fstat(descriptor)
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        if (len(raw) != before.st_size
                or any(getattr(before, field) != getattr(after, field) for field in fields)):
            raise ValueError('retained control input changed during its descriptor read')
        return raw, stat.S_IMODE(before.st_mode)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(directory)


_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _record(_EXECUTED_PATH)[0]


def _encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


class _History:
    def __init__(self, root, group, take):
        self.root, self.group, self.take = Path(root).resolve(strict=True), group, take
        self.captures, self._initial, self._modes = {}, {}, {}
        self.views, self._views = {}, {}
        self.review = self._review = None
        self.engine_path = self.engine_source = None

    def capture(self, path):
        path = Path(path)
        try:
            name = path.relative_to(self.root).as_posix()
        except ValueError as error:
            raise ValueError('retained control input escaped its caller root') from error
        if name in ('', '.') or any(part in ('', '.', '..', '.git') for part in name.split('/')):
            raise ValueError('retained control input is outside the fixed source domain')
        before = _record(path)
        raw = self.take(path)
        if type(raw) is not bytes or raw != before[0] or _record(path) != before:
            raise ValueError('retained control capture is not its actual physical source')
        if name in self._initial and (raw, before[1]) != (self._initial[name], self._modes[name]):
            raise ValueError('retained control source or mode changed: ' + name)
        self._initial[name], self._modes[name] = raw, before[1]
        self.captures[name] = raw
        return raw

    def verify(self):
        if (self.captures != self._initial or self.views != self._views
                or self.review is None or _encoded(self.review) != self._review
                or _record(_EXECUTED_PATH)[0] != _EXECUTED_SOURCE):
            raise ValueError('retained control history, proof or executing reader changed')
        # Call every caller-owned reader before the final physical pass, so a
        # later callback cannot conceal a change to an earlier captured input.
        for name, raw in tuple(self._initial.items()):
            if self.capture(self.root / name) != raw:
                raise ValueError('retained control source changed at terminal capture')
        for name, raw in self._initial.items():
            if _record(self.root / name) != (raw, self._modes[name]):
                raise ValueError('retained control source changed at final physical read')
        if _record(_EXECUTED_PATH)[0] != _EXECUTED_SOURCE:
            raise ValueError('retained control executing reader changed at completion')
        if self.engine_path is None or _record(self.engine_path)[0] != self.engine_source:
            raise ValueError('retained control executing inverse engine changed at completion')


def prepare(root, group, supplied, *, take=Path.read_bytes):
    """Restore one complete current group, without executing any restored bytes."""
    if (group not in GROUPS or type(supplied) is not dict or not supplied
            or not set(supplied) <= set(GROUPS[group])):
        raise ValueError('retained control source group is unknown or mixed')
    state = _History(root, group, take)
    if state.capture(state.root / SELF) != _EXECUTED_SOURCE:
        raise ValueError('retained control imported a reader outside the captured source')
    raw = state.capture(state.root / FIXTURE)
    if pin(raw) != FIXTURE_PIN:
        raise ValueError('retained control complete source relation changed')
    value = json.loads(raw, object_pairs_hook=_pairs)
    fields = {'schema', 'scope', 'groups', 'source_commits', 'original_authorities', 'files',
              'original_assertions_and_budgets_preserved', 'current_product_execution_qualified',
              'whole_native_delivery_qualified'}
    if (type(value) is not dict or set(value) != fields or value['schema'] != SCHEMA
            or value['scope'] != SCOPE or value['groups'] != GROUPS
            or value['source_commits'] != SOURCE_COMMITS
            or value['original_authorities'] != ORIGINAL_AUTHORITIES
            or type(value['files']) is not dict or set(value['files']) != set(CURRENT)
            or value['original_assertions_and_budgets_preserved'] is not True
            or value['current_product_execution_qualified'] is not False
            or value['whole_native_delivery_qualified'] is not False):
        raise ValueError('retained control fixed data scope differs')
    from tools import hia_frozen_component_sources as engine
    source = state.capture(state.root / ENGINE)
    if pin(source) != ENGINE_PIN or _record(Path(engine.__file__).resolve(strict=True))[0] != source:
        raise ValueError('retained control immutable inverse engine changed')
    state.engine_path, state.engine_source = Path(engine.__file__).resolve(strict=True), source
    authority = ORIGINAL_AUTHORITIES[group]
    original = state.capture(state.root / authority['path'])
    if pin(original) != {key: authority[key] for key in ('bytes', 'sha256')}:
        raise ValueError('retained control original assertion authority changed')
    original = json.loads(original, object_pairs_hook=_pairs)
    for name in GROUPS[group]:
        actual = state.capture(state.root / name)
        if pin(actual) != CURRENT[name] or (name in supplied and supplied[name] != actual):
            raise ValueError('retained control source group is unknown, mixed or not physical: ' + name)
        if (group == 'artifact-terminal' and original['current_dependencies'][name] != PRIOR[name]
                or group == 'cli-word-catalog' and original['current_source_sha256'][name] != PRIOR[name]['sha256']):
            raise ValueError('retained control relation changed an original expected source')
        retained_current = actual
        if name == SCALAR_CATALOG:
            retained_current = engine.history_inverse(
                actual, SCALAR_CATALOG_RELATION, RETAINED_CURRENT[name])
        state.views[name] = engine.history_inverse(
            retained_current, value['files'][name], PRIOR[name])
    state._views = dict(state.views)
    state.review = {
        'schema': SCHEMA, 'scope': SCOPE, 'selected_group': group,
        'relation_authority': {'path': FIXTURE, **FIXTURE_PIN},
        'original_authority': dict(authority),
        'complete_current': {name: dict(CURRENT[name]) for name in GROUPS[group]},
        'complete_predecessors': {name: dict(PRIOR[name]) for name in GROUPS[group]},
        'source_commits': {name: dict(SOURCE_COMMITS[name]) for name in GROUPS[group]},
        'physical_source_successors': ({SCALAR_CATALOG: {
            'source_commits': dict(SCALAR_CATALOG_SOURCE_COMMITS),
            'physical_current': dict(CURRENT[SCALAR_CATALOG]),
            'retained_current': dict(RETAINED_CURRENT[SCALAR_CATALOG]),
            'complete_inverse_and_forward_replay_verified': True,
        }} if SCALAR_CATALOG in GROUPS[group] else {}),
        'captured_files': {name: pin(data) for name, data in state.captures.items()},
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'restored_sources_executed': False,
        'original_assertions_and_budgets_preserved': True,
        'current_product_execution_qualified': False,
        'whole_native_delivery_qualified': False, 'terminal_reread_identical': True,
    }
    state._review = _encoded(state.review)
    state.verify()
    return {name: state.views[name] for name in supplied}, {
        '_state': state, 'captures': state.captures, 'review': state.review}


def verify_unchanged(history):
    if history is None:
        return
    if (type(history) is not dict or set(history) != {'_state', 'captures', 'review'}
            or type(history['_state']) is not _History
            or history['captures'] is not history['_state'].captures
            or history['review'] is not history['_state'].review):
        raise ValueError('retained control history state was substituted')
    history['_state'].verify()
