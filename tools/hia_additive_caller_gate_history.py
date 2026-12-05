"""Exact complete caller-gate predecessors for explicitly retained source tests.

Only data is reconstructed. Current physical captures are never replaced, and
this relation does not qualify execution of the current caller gates.
"""
from hashlib import sha1, sha256
import json
from pathlib import Path
import stat

SELF = 'tools/hia_additive_caller_gate_history.py'
FIXTURE = 'tests/fixtures/hia_additive_caller_gate_sources_v1.json'
FIXTURE_PIN = {'bytes': 61611,
    'sha256': 'b1662cf134bc0063b070b1ae1190be03239215efcde08232760c286a814d758d'}
ORIGINAL_COMMIT = '463eb6567d33651535cd13db829c7aed28981a89'
SOURCES = (
    'tools/qualify_hia_emission_callers.py',
    'tools/qualify_hia_native_build_admission_callers.py',
    'tools/qualify_hia_service_artifact_callers.py',
    'tools/qualify_hia_service_discovery_callers.py',
    'tools/qualify_hia_service_inspection_callers.py',
    'tools/qualify_hia_service_lease_callers.py',
    'tools/qualify_hia_service_read_callers.py',
    'tools/qualify_hia_service_slot_callers.py',
    'tools/qualify_hia_service_verification_callers.py',
    'tools/qualify_hia_store_artifact_profile_callers.py',
    'tools/qualify_hia_store_file_capture_callers.py',
    'tools/qualify_hia_store_transaction_callers.py',
    'tools/read_hia_store_file_capture_callers.py',
)
_OWN_PATH = Path(__file__).resolve(strict=True)
_OWN_SOURCE = _OWN_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('caller gate history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def blob(raw):
    return sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def verify_executed_source(raw):
    if raw != _OWN_SOURCE or _OWN_PATH.read_bytes() != _OWN_SOURCE:
        raise ValueError('caller gate history executing reader differs')


def _pairs(rows):
    result = {}
    for name, value in rows:
        if name in result:
            raise ValueError('caller gate history has a duplicate JSON member')
        result[name] = value
    return result


def _splice(raw, rows, *, reverse=False):
    source, target = ('new', 'old') if reverse else ('old', 'new')
    out, offset = bytearray(), 0
    for row in rows:
        if set(row) != {'old_offset', 'new_offset', 'old_hex', 'new_hex'}:
            raise ValueError('caller gate history splice fields differ')
        start = row[source + '_offset']
        previous = bytes.fromhex(row[source + '_hex'])
        replacement = bytes.fromhex(row[target + '_hex'])
        if (type(start) is not int or start < offset or start > len(raw)
                or raw[start:start + len(previous)] != previous):
            raise ValueError('caller gate history exact splice differs')
        out.extend(raw[offset:start])
        out.extend(replacement)
        offset = start + len(previous)
    out.extend(raw[offset:])
    return bytes(out)


class _Capture:
    def __init__(self, root, take):
        self.root = Path(root).resolve(strict=True)
        self.take = take
        self.saved = {}

    def read(self, path):
        path = Path(path)
        name = path.relative_to(self.root).as_posix()
        if any(part in ('', '.', '..', '.git') for part in name.split('/')):
            raise ValueError('caller gate history input escaped its root')
        current = path
        while current != self.root:
            if stat.S_ISLNK(current.lstat().st_mode):
                raise ValueError('caller gate history input uses a symlink')
            current = current.parent
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError('caller gate history input is not a private regular file')
        raw = self.take(path)
        pin(raw)
        stamp = lambda row: (row.st_dev, row.st_ino, row.st_mode, row.st_nlink,
                             row.st_size, row.st_mtime_ns, row.st_ctime_ns)
        if (stamp(before) != stamp(path.lstat()) or len(raw) != before.st_size
                or path.read_bytes() != raw):
            raise ValueError('caller gate history capture differs from physical bytes')
        if name in self.saved and self.saved[name] != raw:
            raise ValueError('caller gate history input changed between captures')
        self.saved[name] = raw
        return raw

    def verify(self):
        for name, raw in tuple(self.saved.items()):
            if self.read(self.root / name) != raw:
                raise ValueError('caller gate history input changed at terminal reread')


def prepare(root, names, *, take=Path.read_bytes):
    """Return selected predecessors and a separate physical-custody state."""
    selected = set(names).intersection(SOURCES)
    if not selected:
        return {}, None
    capture = _Capture(root, take)
    try:
        own = capture.read(capture.root / SELF)
        verify_executed_source(own)
        frozen = capture.read(capture.root / FIXTURE)
        if pin(frozen) != FIXTURE_PIN:
            raise ValueError('caller gate complete source relation authority differs')
        relation = json.loads(frozen, object_pairs_hook=_pairs)
        if (relation['schema'] != 'hepta.hia.additive-caller-gate-source-relations.v1'
                or relation['scope'] != 'EXPLICIT_RETAINED_CALLER_SOURCE_CONTROLS_ONLY'
                or relation['original_commit'] != ORIGINAL_COMMIT
                or set(relation['files']) != set(SOURCES)
                or any(relation[key] is not False for key in (
                    'physical_capture_rewritten', 'historical_view_is_current_source',
                    'current_product_execution_qualified', 'whole_native_stack_qualified'))):
            raise ValueError('caller gate complete source relation scope differs')
        physical = {name: capture.read(capture.root / name) for name in SOURCES}
        observed = {name: pin(raw) for name, raw in physical.items()}
        original = {name: row['original'] for name, row in relation['files'].items()}
        current = {name: row['current'] for name, row in relation['files'].items()}
        if observed == original:
            return {}, None
        if observed != current:
            raise ValueError('caller gate complete source group is mixed or unreviewed')
        prior = {}
        for name, row in relation['files'].items():
            raw = physical[name]
            old = _splice(raw, row['splices'], reverse=True)
            if (pin(old) != original[name] or blob(old) != row['original_git_blob']
                    or blob(raw) != row['current_git_blob']
                    or _splice(old, row['splices']) != raw):
                raise ValueError('caller gate complete inverse or Git source replay differs')
            prior[name] = old
        review = {
            'schema': 'hepta.hia.additive-caller-gate-source-review.v1',
            'scope': relation['scope'], 'original_commit': ORIGINAL_COMMIT,
            'reader': {'path': SELF, **pin(own)},
            'authority': {'path': FIXTURE, **pin(frozen)},
            'complete_physical_sources': observed,
            'complete_predecessor_sources': original,
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }
        sealed = dict(prior)
        def prior_take(path):
            raw = capture.read(path)
            if prior != sealed:
                raise ValueError('caller gate historical data map changed')
            return prior.get(Path(path).relative_to(capture.root).as_posix(), raw)
        state = {'capture': capture, 'prior_take': prior_take, 'review': review,
                 '_review': json.dumps(review, sort_keys=True),
                 '_prior': sealed, 'prior_sources': prior}
        return {name: prior[name] for name in selected}, state
    finally:
        capture.verify()


def verify_unchanged(state):
    state['capture'].verify()
    if (state['prior_sources'] != state['_prior']
            or json.dumps(state['review'], sort_keys=True) != state['_review']):
        raise ValueError('caller gate historical data or source review changed')
