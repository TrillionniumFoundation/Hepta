"""A named typed-service input relation for the unchanged v7 behavior domain.

The carrier keeps its original physical inventory. This reader separately
captures every additional implementation input and supplies only a comparison
value to the existing discovery inverse. No product code or child is run here.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_behavior_typed_service_successor.py'
PROFILE = 'tests/fixtures/hia_behavior_typed_service_successor_v1.json'
PROFILE_PIN = {'bytes': 6398, 'sha256': 'e44f3e5b44e80b8eed311dfb87b0633502dc3f70d93004bba84be39683614c47'}
TYPED_PROFILE = 'tests/fixtures/hia_typed_borrowed_package_source_successor_v1.json'
TYPED_PROFILE_PIN = {'bytes': 1059803, 'sha256': 'eb24dce655b6c667d6e6d7ee1bee2f912baa2ff3640420c93e4f2645788a1a2e'}
ENGINE = 'tools/hia_audit_package_successor.py'
ENGINE_PIN = {'bytes': 5844, 'sha256': 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'}
CARRIER = 'tools/hia_bootstrap_carrier_predecessor.py'
CARRIER_PRIOR = {'bytes': 47055, 'sha256': 'c60d5acc8f03ccda141335d40c862b9ee5726f150a3762dbca09796711a3682b', 'git_blob': '8bca4293eb311c739ebb83e4439cfb689fc3a47e'}
SERVICE = 'hepta/hia_agent_service.py'
CURRENT = {'bytes': 281820, 'sha256': 'f8d2f4789d348606cabb9eebb5992f59398e146efcb67e17fdc64c17499b0760', 'git_blob': 'a6b01c23dab278e03bab2b52268d906de7f75d0a'}
COMPARISON = {'bytes': 279188, 'sha256': '9ad2c615288e3d40a1cccebb60f814eb37f58c0005ef175760e671a6fded15b8', 'git_blob': 'bec1c14f4380ce3d866f43e0b47b8b3978f74a8f'}
SCHEMA = 'hepta.hia.behavior-typed-service-input-successor.v1'
SCOPE = 'EXPLICIT_TYPED_SERVICE_TO_RETAINED_DISCOVERY_INPUT'
SOURCE_BASE = '66217b4d163341a0f90a2d26f0735dd4a3325a39'
EXTRA_SUPPORT = (SELF, PROFILE, TYPED_PROFILE, ENGINE)
REPORT_KEY = 'typed_service_input_successor'
QUALIFICATION = {'current_graph_qualified': False,
                 'whole_native_stack_qualified': False,
                 'installed_product_qualified': False,
                 'qualification_granted': False}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
_MAX_INPUT_BYTES = 2 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'typed service requires complete immutable source bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def identity(raw):
    return {**pin(raw), 'git_blob': sha1(b'blob ' + str(len(raw)).encode()
                                      + b'\0' + raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def _pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, 'duplicate typed service source field')
        result[name] = value
    return result


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _physical(root, name):
    """Read one declared regular file and bind its descriptor and parents."""
    relative = PurePosixPath(name)
    require(type(name) is str and name == relative.as_posix()
            and not relative.is_absolute()
            and all(part not in ('', '.', '..') for part in relative.parts),
            'typed service support path is not a canonical relative file')
    path = root / name
    parents = []
    for parent in (root, *[root.joinpath(*relative.parts[:i])
                          for i in range(1, len(relative.parts))]):
        info = parent.lstat()
        require(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode),
                'typed service support parent is not a physical directory')
        parents.append((str(parent), info.st_dev, info.st_ino, info.st_mode))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size <= _MAX_INPUT_BYTES,
            'typed service support is not a bounded regular file')
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(descriptor)
        require(_stamp(opened) == _stamp(before),
                'typed service support descriptor differs from its path')
        pieces, size = [], 0
        while True:
            part = os.read(descriptor, 65536)
            if not part:
                break
            pieces.append(part)
            size += len(part)
            require(size <= _MAX_INPUT_BYTES, 'typed service support grew beyond its bound')
        raw = b''.join(pieces)
        after = os.fstat(descriptor)
        require(_stamp(after) == _stamp(opened) == _stamp(path.lstat())
                and len(raw) == opened.st_size,
                'typed service support changed during descriptor capture')
    finally:
        os.close(descriptor)
    return (raw, stat.S_IMODE(opened.st_mode)), (_stamp(opened), tuple(parents))


class _SupportCapture:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        self.rows, self.identities = {}, {}

    def read(self, name):
        row, stamp = _physical(self.root, name)
        require(name not in self.rows or (self.rows[name] == row
                and self.identities[name] == stamp),
                'typed service support changed between physical reads: ' + name)
        self.rows[name], self.identities[name] = row, stamp
        return row[0]

    def verify(self):
        before, identities = dict(self.rows), dict(self.identities)
        for name in before:
            self.read(name)
        require(self.rows == before and self.identities == identities,
                'typed service support inventory changed at terminal readback')


def carrier_predecessor(raw, selected, engine):
    """Recover and replay every byte of the original 47,055-byte carrier."""
    relation = selected['carrier_relation']
    require(relation['path'] == CARRIER, 'typed service selected another carrier relation')
    prior = engine.project(raw, relation, reverse=True)
    require(identity(prior) == CARRIER_PRIOR
            and engine.project(prior, relation, reverse=False) == raw,
            'complete typed service carrier inverse or forward replay differs')
    return prior


class Selection:
    """Actual current inputs and extra support remain separate from old data."""
    def __init__(self, root, take, captures, *, support_root=ROOT):
        from tools import hia_bootstrap_carrier_predecessor as carrier
        from tools import hia_audit_package_successor as engine

        self.root, self.take = Path(root).resolve(strict=True), take
        self._captures = captures
        self.support = _SupportCapture(support_root)
        require(self.support.root / SELF == _EXECUTED_PATH
                and self.support.read(SELF) == _EXECUTED_SOURCE,
                'typed service executing successor differs from its support source')
        profile_raw = self.support.read(PROFILE)
        require(PROFILE_PIN is not None and pin(profile_raw) == PROFILE_PIN,
                'complete typed service successor profile differs')
        selected = json.loads(profile_raw, object_pairs_hook=_pairs)
        require(canonical(selected) == profile_raw and set(selected) == {
            'schema', 'scope', 'source_base', 'carrier_predecessor', 'carrier_relation',
            'service', 'service_current', 'service_comparison', 'typed_profile',
            'engine', 'extra_support', 'retained_scope', 'retained_stage_files',
            'retained_entries', 'qualification'}
            and selected['schema'] == SCHEMA and selected['scope'] == SCOPE
            and selected['source_base'] == SOURCE_BASE
            and selected['carrier_predecessor'] == CARRIER_PRIOR
            and selected['service'] == SERVICE
            and selected['service_current'] == CURRENT
            and selected['service_comparison'] == COMPARISON
            and selected['typed_profile'] == {'path': TYPED_PROFILE, **TYPED_PROFILE_PIN}
            and selected['engine'] == {'path': ENGINE, **ENGINE_PIN}
            and selected['extra_support'] == list(EXTRA_SUPPORT)
            and selected['retained_scope'] == carrier.SCOPE
            and selected['retained_stage_files'] == 472
            and selected['retained_entries'] == 12
            and selected['qualification'] == QUALIFICATION,
            'typed service successor changed its explicit source-only domain')
        typed_raw = self.support.read(TYPED_PROFILE)
        engine_raw = self.support.read(ENGINE)
        require(pin(typed_raw) == TYPED_PROFILE_PIN and pin(engine_raw) == ENGINE_PIN
                and engine_raw == engine.EXECUTED_SOURCE
                and Path(engine.__file__).resolve() == self.support.root / ENGINE
                and Path(engine.__file__).read_bytes() == engine_raw,
                'typed service fixed fixture or inverse engine differs')
        require(type(captures) is dict and SERVICE in captures and CARRIER in captures
                and not set(EXTRA_SUPPORT).intersection(captures),
                'typed service original and extra physical domains overlap or differ')
        fixed = captures[carrier.BEHAVIOR_FIXTURE][0]
        require(identity(fixed) == carrier.BEHAVIOR_FIXTURE_PIN,
                'typed service fixed v7 fixture differs from its original complete pin')
        fixture = json.loads(fixed, object_pairs_hook=_pairs)
        expected = set(fixture['stage_files']) | set(carrier.RELATED_INPUTS) | {
            carrier.SELF, carrier.FIXTURE, carrier.BASE_READER,
            carrier.BEHAVIOR_READER, carrier.BEHAVIOR_FIXTURE}
        require(len(fixture['stage_files']) == len(set(fixture['stage_files'])) == 472
                and len(fixture['entries']) == 12
                and set(captures) == expected and len(captures) == 502,
                'typed service changed the complete original carrier or v7 domain')
        self._initial_capture = dict(captures)
        carrier._verify_current(self.root, take, captures, self._initial_capture)
        self._carrier_source = captures[CARRIER][0]
        require(self._carrier_source == carrier._EXECUTED_SOURCE
                and Path(carrier.__file__).read_bytes() == self._carrier_source,
                'typed service actual carrier differs from its executing source')
        carrier_predecessor(self._carrier_source, selected, engine)
        self.actual = captures[SERVICE][0]
        self._service_row, self._service_identity = _physical(self.root, SERVICE)
        require(self._service_row == captures[SERVICE] and identity(self.actual) == CURRENT
                and carrier._read(self.root, SERVICE, take, captures) == self.actual,
                'typed service current input differs from its complete physical capture')
        typed = json.loads(typed_raw, object_pairs_hook=_pairs)
        relation = typed['source_relations'][SERVICE]
        require(relation['path'] == SERVICE and relation['after'] == pin(self.actual)
                and relation['before'] == {key: COMPARISON[key] for key in ('bytes', 'sha256')},
                'typed service selected another complete package relation')
        self.comparison = engine.project(self.actual, relation, reverse=True)
        require(identity(self.comparison) == COMPARISON
                and engine.project(self.comparison, relation, reverse=False) == self.actual,
                'typed service full inverse or forward replay differs')
        self.extra_sources = MappingProxyType(dict(self.support.rows))
        self._support_root = self.support.root
        self._support_rows = self.support.rows
        self._support_identity_map = self.support.identities
        self._support_identities = dict(self.support.identities)
        self.report = {
            'schema': SCHEMA, 'scope': SCOPE, 'retained_scope': carrier.SCOPE,
            'profile': {'path': PROFILE, **PROFILE_PIN},
            'service': SERVICE, 'physical_current': CURRENT,
            'comparison_source': COMPARISON, 'comparison_is_physical_source': False,
            'carrier_predecessor': CARRIER_PRIOR,
            'carrier_current': identity(self._carrier_source),
            'complete_inverse_verified': True, 'complete_forward_replay_verified': True,
            'retained_stage_files': 472, 'retained_entries': 12,
            'retained_physical_source_count': len(captures),
            'extra_support_root': str(self.support.root),
            'extra_support_source_count': len(self.extra_sources),
            'extra_support_sources': {
                name: {**identity(raw), 'mode': mode}
                for name, (raw, mode) in self.extra_sources.items()},
            'total_observed_source_count': len(captures) + len(self.extra_sources),
            'physical_capture_rewritten': False, 'original_assertions_rewritten': False,
            'historical_qualification_transferred': False, 'qualification': dict(QUALIFICATION),
        }
        self._report = canonical(self.report)
        self._comparison = self.comparison
        self._current = self.actual
        self._bound_history = None
        self.verify()

    def verify(self):
        from tools import hia_bootstrap_carrier_predecessor as carrier

        require(self.actual == self._current and self.comparison == self._comparison
                and canonical(self.report) == self._report
                and dict(self.extra_sources) == self.support.rows
                and set(self.support.rows) == set(EXTRA_SUPPORT)
                and self.support.root == self._support_root
                and self.support.rows is self._support_rows
                and self.support.identities is self._support_identity_map
                and self.support.identities == self._support_identities
                and self._captures == self._initial_capture,
                'typed service comparison or additional physical source report changed')
        require(_physical(self.root, SERVICE) == (self._service_row, self._service_identity)
                and self._captures[SERVICE] == self._service_row
                and self._captures[CARRIER][0] == self._carrier_source
                and Path(carrier.__file__).read_bytes() == self._carrier_source
                and carrier._EXECUTED_SOURCE == self._carrier_source,
                'typed service current source or carrier changed at terminal readback')
        self.support.verify()

    def bind(self, history):
        require(self._bound_history is None, 'typed service selection is already bound')
        self._bound_history = history
        history._typed_service_input = self
        verify_history(history)


def verify_history(history):
    from tools import hia_bootstrap_carrier_predecessor as carrier

    selection = getattr(history, '_typed_service_input', None)
    require(type(history) is carrier._History and type(selection) is Selection
            and selection._bound_history is history
            and selection.root == history._root and selection.take is history._take
            and selection._captures is history['captures']
            and history['preparation'].get(REPORT_KEY) == selection.report,
            'typed service source selection lost its original physical capture')
    selection.verify()
