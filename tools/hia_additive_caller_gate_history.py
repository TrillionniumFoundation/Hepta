"""Exact complete caller-gate predecessors for explicitly retained source tests.

Only data is reconstructed. Current physical captures are never replaced, and
this relation does not qualify execution of the current caller gates.
"""
from hashlib import sha1, sha256
import json
from pathlib import Path
import stat

SELF = 'tools/hia_additive_caller_gate_history.py'
FIXTURE = 'tests/fixtures/hia_additive_caller_gate_sources_v2.json'
FIXTURE_PIN = {'bytes': 79594, 'sha256': 'fd91b1567be5204dac4652a6000b7cef532f2ae65fcee3a6825c01c7fde35ecf'}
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



# The v1 authority remains a complete fixed source object. The v2 relation
# carries its one displaced row so that every original byte can be reconstructed
# and independently checked without inventing a different historical endpoint.
LEGACY_FIXTURE = 'tests/fixtures/hia_additive_caller_gate_sources_v1.json'
LEGACY_FIXTURE_PIN = {'bytes': 61611,
    'sha256': 'b1662cf134bc0063b070b1ae1190be03239215efcde08232760c286a814d758d'}
INVENTORY_SOURCE = 'tools/read_hia_store_file_capture_callers.py'
INVENTORY_PRIOR = {'bytes': 60075,
    'sha256': '641caff600d30476d09257c564ef7a548c8bf989ef4ecc34af83a2c1d5a239f1'}
INVENTORY_CURRENT = {'bytes': 60611,
    'sha256': '6d2eed6547e1e9661113f59893a0e595894cc0c1696506d8c7727e8de135682a'}


def previous_relation(relation):
    """Reconstruct and authenticate the complete unchanged v1 JSON object."""
    fields = {'schema', 'scope', 'original_commit', 'files',
              'physical_capture_rewritten', 'historical_view_is_current_source',
              'current_product_execution_qualified', 'whole_native_stack_qualified',
              'physical_inventory_successor'}
    if type(relation) is not dict or set(relation) != fields:
        raise ValueError('caller inventory relation fields differ')
    link = relation['physical_inventory_successor']
    link_fields = {'schema', 'source', 'prior_commit', 'current_commit',
                   'prior', 'current', 'prior_git_blob', 'current_git_blob',
                   'splices', 'previous_row', 'previous_authority'}
    if (type(link) is not dict or set(link) != link_fields
            or link['schema'] != 'hepta.hia.caller-physical-inventory-source-successor.v1'
            or link['source'] != INVENTORY_SOURCE
            or link['prior_commit'] != '0a4fb71c200fa4eac1aa3b08321657854f99efa4'
            or link['current_commit'] != '4cc0a706c1d9663d5bff4163c91cce227fb58920'
            or link['prior'] != INVENTORY_PRIOR or link['current'] != INVENTORY_CURRENT
            or type(link['splices']) is not list or len(link['splices']) != 1
            or type(link['previous_row']) is not dict
            or set(link['previous_row']) != {
                'original', 'original_git_blob', 'current', 'current_git_blob', 'splices'}):
        raise ValueError('caller inventory complete source lineage differs')
    previous = {key: value for key, value in relation.items()
                if key != 'physical_inventory_successor'}
    previous['schema'] = 'hepta.hia.additive-caller-gate-source-relations.v1'
    previous['files'] = dict(previous['files'])
    previous['files'][INVENTORY_SOURCE] = link['previous_row']
    raw = (json.dumps(previous, sort_keys=True, indent=2) + '\n').encode('utf-8')
    if (pin(raw) != LEGACY_FIXTURE_PIN
            or link['previous_authority'] != {
                'path': LEGACY_FIXTURE, **LEGACY_FIXTURE_PIN, 'git_blob': blob(raw)}
            or link['previous_row']['current'] != INVENTORY_PRIOR
            or link['previous_row']['current_git_blob'] != link['prior_git_blob']
            or relation['files'][INVENTORY_SOURCE]['current'] != INVENTORY_CURRENT
            or relation['files'][INVENTORY_SOURCE]['current_git_blob'] != link['current_git_blob']
            or any(relation['files'][INVENTORY_SOURCE][key]
                   != link['previous_row'][key] for key in ('original', 'original_git_blob'))):
        raise ValueError('caller inventory complete v1 authority differs')
    return previous, raw


def inventory_predecessors(physical, relation, previous):
    """Keep actual captures current while restoring exactly the 0a data inputs."""
    checked, _ = previous_relation(relation)
    if previous != checked or set(physical) != set(SOURCES):
        raise ValueError('caller inventory complete intermediate group differs')
    link = relation['physical_inventory_successor']
    raw = physical[INVENTORY_SOURCE]
    if pin(raw) != INVENTORY_CURRENT or blob(raw) != link['current_git_blob']:
        raise ValueError('caller inventory current physical reader differs')
    prior = _splice(raw, link['splices'], reverse=True)
    if (pin(prior) != INVENTORY_PRIOR or blob(prior) != link['prior_git_blob']
            or _splice(prior, link['splices']) != raw):
        raise ValueError('caller inventory complete reader inverse or replay differs')
    result = dict(physical)
    result[INVENTORY_SOURCE] = prior
    for name, source in result.items():
        row = previous['files'][name]
        if pin(source) != row['current'] or blob(source) != row['current_git_blob']:
            raise ValueError('caller inventory complete intermediate group is mixed or unreviewed')
    return result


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
        if (relation['schema'] != 'hepta.hia.additive-caller-gate-source-relations.v2'
                or relation['scope'] != 'EXPLICIT_RETAINED_CALLER_SOURCE_CONTROLS_ONLY'
                or relation['original_commit'] != ORIGINAL_COMMIT
                or set(relation['files']) != set(SOURCES)
                or any(relation[key] is not False for key in (
                    'physical_capture_rewritten', 'historical_view_is_current_source',
                    'current_product_execution_qualified', 'whole_native_stack_qualified'))):
            raise ValueError('caller gate complete source relation scope differs')
        previous, previous_raw = previous_relation(relation)
        physical = {name: capture.read(capture.root / name) for name in SOURCES}
        observed = {name: pin(raw) for name, raw in physical.items()}
        original = {name: row['original'] for name, row in relation['files'].items()}
        current = {name: row['current'] for name, row in relation['files'].items()}
        if observed == original:
            return {}, None
        if observed != current:
            raise ValueError('caller gate complete source group is mixed or unreviewed')
        intermediate = inventory_predecessors(physical, relation, previous)
        prior = {}
        for name, row in relation['files'].items():
            raw = physical[name]
            old = _splice(raw, row['splices'], reverse=True)
            through_v1 = _splice(intermediate[name], previous['files'][name]['splices'], reverse=True)
            if (old != through_v1 or pin(old) != original[name] or blob(old) != row['original_git_blob']
                    or blob(raw) != row['current_git_blob']
                    or _splice(old, row['splices']) != raw):
                raise ValueError('caller gate complete inverse or Git source replay differs')
            prior[name] = old
        review = {
            'schema': 'hepta.hia.additive-caller-gate-source-review.v1',
            'scope': relation['scope'], 'original_commit': ORIGINAL_COMMIT,
            'reader': {'path': SELF, **pin(own)},
            'authority': {'path': FIXTURE, **pin(frozen)},
            'retained_authority': {'path': LEGACY_FIXTURE, **pin(previous_raw),
                                   'git_blob': blob(previous_raw),
                                   'complete_reconstructed_bytes_verified': True},
            'complete_intermediate_sources': {name: pin(raw) for name, raw in intermediate.items()},
            'physical_inventory_successor': relation['physical_inventory_successor'],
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
