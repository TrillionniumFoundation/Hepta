"""Admit reviewed merged source before the unchanged historical source gates.

The current files stay in physical custody.  A separately owned data directory
contains only explicitly recorded complete predecessors.  Historical controls
executed over that directory do not qualify the current product behavior.
"""
from __future__ import annotations

from base64 import b64decode, b64encode
from contextlib import contextmanager
from hashlib import sha1, sha256
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import zlib

SELF = 'tools/hia_merge_source_history_v2.py'
FIXTURE = 'tests/fixtures/hia_merge_source_predecessors_v2.json'
FIXTURE_PIN = {'bytes': 2212791,
    'sha256': '9da7a7ed1d9ed34fefedaf59e338b708ad1e7d4af7bc791225e2b748744c9fe4'}
SOURCE_COMMIT = 'd5e29598a4834e65e283099c20b3cfb6cb69c0e2'
SERVICE = 'hepta/hia_agent_service.py'
CURRENT_SERVICE = {'bytes': 281159,
    'sha256': '4b985a917be699a0889bb41713707a0b16aa53e9a0d35b3ecb08b1fa6c30f5d1'}
SCHEMA = 'hepta.hia.merged-source-predecessors.v2'
SCOPE = 'EXPLICIT_MERGED_SOURCE_TO_RETAINED_D_SOURCE_CONTROLS'
MAXIMUM_FILE_BYTES = 67108864
MAXIMUM_ENTRIES = 128
# This current adapter deliberately accepts both the exact D caller and its
# separately reviewed fixture successor.  Its executing code must remain the
# physically captured current bytes; its complete D predecessor is still
# verified as data by the relation below.
EXECUTING_READERS = ('tests/hia_bootstrap_historical_matrix.py',)
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('merged source history needs complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _pairs(rows):
    result = {}
    for name, value in rows:
        if name in result:
            raise ValueError('duplicate merged source history field')
        result[name] = value
    return result


def _path(name):
    return (type(name) is str and name and not name.startswith('/')
            and str(Path(name)) == name
            and all(part not in ('', '.', '..', '.git', '__pycache__')
                    for part in name.split('/')))


def _identity(raw):
    return {**pin(raw), 'git_blob': sha1(
        b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()}


def _middle(value):
    if (type(value) is not dict or set(value) != {'bytes', 'sha256', 'zlib_base64'}
            or type(value['bytes']) is not int
            or not 0 <= value['bytes'] <= MAXIMUM_FILE_BYTES
            or type(value['zlib_base64']) is not str
            or len(value['zlib_base64']) > 2 * MAXIMUM_FILE_BYTES):
        raise ValueError('merged source relation middle domain differs')
    encoded = value['zlib_base64']
    compressed = b64decode(encoded, validate=True)
    if b64encode(compressed).decode('ascii') != encoded:
        raise ValueError('merged source relation base64 is not canonical')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, value['bytes'] + 1)
    if (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or pin(raw) != {key: value[key] for key in ('bytes', 'sha256')}):
        raise ValueError('merged source relation middle is truncated or differs')
    return raw


def relation(raw):
    if FIXTURE_PIN is None or pin(raw) != FIXTURE_PIN:
        raise ValueError('merged source complete relation is unreviewed')
    value = json.loads(raw, object_pairs_hook=_pairs)
    if (type(value) is not dict or set(value) != {
            'schema', 'scope', 'predecessor_commit', 'entries', 'unchanged_readers',
            'historical_methods_modified', 'current_product_qualified'}
            or value['schema'] != SCHEMA or value['scope'] != SCOPE
            or value['predecessor_commit'] != SOURCE_COMMIT
            or value['historical_methods_modified'] is not False
            or value['current_product_qualified'] is not False
            or type(value['entries']) is not dict
            or not 1 <= len(value['entries']) <= MAXIMUM_ENTRIES
            or list(value['entries']) != sorted(value['entries'])
            or SERVICE not in value['entries']
            or type(value['unchanged_readers']) is not dict
            or not value['unchanged_readers']
            or set(value['entries']) & set(value['unchanged_readers'])):
        raise ValueError('merged source relation scope differs')
    for name in (*value['entries'], *value['unchanged_readers']):
        if not _path(name) or name in (SELF, FIXTURE, 'tools/hia_current_source_generation.py'):
            raise ValueError('merged source relation has a forbidden path')
    return value


def predecessor(raw, row):
    if (type(row) is not dict or set(row) != {
            'current', 'prior', 'prefix_bytes', 'suffix_bytes', 'current_middle', 'prior_middle'}
            or _identity(raw) != row['current']
            or type(row['prefix_bytes']) is not int or type(row['suffix_bytes']) is not int):
        raise ValueError('merged source complete current file differs')
    prefix, suffix = row['prefix_bytes'], row['suffix_bytes']
    if not (0 <= prefix <= len(raw) <= MAXIMUM_FILE_BYTES
            and 0 <= suffix <= len(raw) - prefix):
        raise ValueError('merged source relation range differs')
    current, prior = _middle(row['current_middle']), _middle(row['prior_middle'])
    end = len(raw) - suffix
    if raw[prefix:end] != current:
        raise ValueError('merged source exact current splice differs')
    restored = raw[:prefix] + prior + raw[end:]
    if (_identity(restored) != row['prior']
            or restored[:prefix] + current + restored[len(restored) - suffix:] != raw
            or restored == raw):
        raise ValueError('merged source whole-file inverse or forward replay differs')
    return restored


class _DataState:
    def __init__(self, custody, projected, review):
        self.custody = custody
        self.projected = projected
        self.review = review
        self.captures = tuple(sorted(custody._initial.items()))
        self.identities = tuple(sorted(custody._identities.items()))
        self.prior = tuple(sorted(projected.items()))
        self.review_seal = json.dumps(review, sort_keys=True)
        self.bindings = _data_bindings(self)


def _data_bindings(state):
    held = state.custody
    return (held, held.root, held.take, held.captures, held._initial,
            held._identities, state.projected, state.review)


def source_predecessors(root, supplied, expected, *, take=Path.read_bytes):
    """Validate a caller's complete old data group without executing product code.

    Changed members require this reader's pinned current-to-D relation.  Every
    other member must match the caller's unchanged fixed whole-file authority.
    Call verify_source_predecessors after the old reader consumes the result.
    """
    from tools import hia_current_source_generation as retained
    if (type(supplied) is not dict or type(expected) is not dict or not supplied
            or set(supplied) != set(expected)):
        raise ValueError('merged source data projection omitted its complete caller group')
    held = retained.PhysicalHistory(root, take)
    _loaded(held)
    reader = held.capture(held.root / retained.SELF)
    if (reader != retained._EXECUTED_SOURCE
            or retained._EXECUTED_PATH.read_bytes() != reader):
        raise ValueError('merged source data projection loaded another physical reader')
    frozen = held.capture(held.root / FIXTURE)
    document = relation(frozen)
    projected, mapped, unchanged = {}, {}, []
    for name in sorted(supplied):
        authority = expected[name]
        if (not _path(name) or type(supplied[name]) is not bytes or type(authority) is not dict
                or set(authority) != {'bytes', 'sha256'}
                or type(authority['bytes']) is not int
                or not 0 <= authority['bytes'] <= MAXIMUM_FILE_BYTES
                or type(authority['sha256']) is not str
                or len(authority['sha256']) != 64
                or any(c not in '0123456789abcdef' for c in authority['sha256'])):
            raise ValueError('merged source caller fixed authority is malformed')
        physical = held.capture(held.root / name)
        if physical != supplied[name]:
            raise ValueError('merged source caller argument is not its actual complete file')
        row = document['entries'].get(name)
        if row is not None and pin(physical) != authority:
            prior = predecessor(physical, row)
            mapped[name] = {'current': row['current'], 'prior': row['prior']}
        else:
            prior = physical
            unchanged.append(name)
        if pin(prior) != authority:
            raise ValueError('merged source caller data lost its fixed complete predecessor: ' + name)
        projected[name] = prior
    record = {
        'schema': 'hepta.hia.merged-source-file-data-review.v1',
        'scope': 'EXPLICIT_MERGED_SOURCE_FILE_DATA_ONLY',
        'relation': {'path': FIXTURE, **pin(frozen)},
        'complete_file_relations': mapped,
        'unchanged_caller_authority_members': unchanged,
        'caller_expected_sources': {name: dict(expected[name]) for name in sorted(expected)},
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }
    state = _DataState(held, projected, record)
    verify_source_predecessors(state)
    return projected, state


def verify_source_predecessors(state):
    from tools import hia_current_source_generation as retained
    if type(state) is not _DataState or type(state.custody) is not retained.PhysicalHistory:
        raise ValueError('merged source data projection lost its physical owner')
    held = state.custody
    captures, identities = state.captures, state.identities
    prior, review, bindings = state.prior, state.review_seal, state.bindings
    def unchanged():
        return (state.custody is held
            and all(actual is original for actual, original in zip(
                _data_bindings(state), bindings, strict=True))
            and state.bindings is bindings
            and state.captures == captures and state.identities == identities
            and tuple(sorted(held._initial.items())) == captures
            and tuple(sorted(held._identities.items())) == identities
            and held.captures == {name: row[0] for name, row in captures}
            and state.prior == prior and tuple(sorted(state.projected.items())) == prior
            and state.review_seal == review and json.dumps(state.review, sort_keys=True) == review)
    if not unchanged():
        raise ValueError('merged source data projection was relabelled')
    document = relation(held.captures[FIXTURE])
    for name, raw in prior:
        current = held.captures[name]
        if raw != current:
            row = document['entries'].get(name)
            if row is None or predecessor(current, row) != raw:
                raise ValueError('merged source data projection no longer replays')
        if pin(raw) != state.review['caller_expected_sources'][name]:
            raise ValueError('merged source caller authority was replaced')
    for name, _ in captures:
        held.capture(held.root / name)
    retained._terminal_physical(held)
    if (not unchanged() or held.captures[SELF] != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
            or retained._EXECUTED_PATH.read_bytes() != held.captures[retained.SELF]):
        raise ValueError('merged source data projection changed after its final callbacks')


class _State:
    def __init__(self, root, directory, stage, projected, relation_raw, review):
        self.root = root
        self.directory = directory
        self.stage = stage
        self.projected = dict(projected)
        self.projected_seal = tuple(sorted(projected.items()))
        self.relation_raw = relation_raw
        self.review = review
        self.review_seal = json.dumps(review, sort_keys=True)
        self.retained = None
        self.capture_seal = ()
        self.identity_seal = ()
        self.prior_seal = ()
        self.bindings = None


def _bindings(history, state):
    return (history.merge_history, history.root, history.take,
            history.bootstrap, history.bootstrap_saved,
            history.captures, history._initial, history._identities,
            history.prior_sources, history._prior,
            state.directory, state.stage, state.root, state.retained,
            state.projected, state.review)


def _loaded(history):
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('merged source reader differs from its executing bytes')


def _discovery_inputs(outer, discovery):
    """Capture the old reader's complete input domain without relabelling it.

    Its semantic admission is performed by retained.prepare only after every
    reviewed current-to-D relation has been replayed in the private data root.
    """
    from tools import hia_bootstrap_carrier_predecessor as carrier
    names = {
        discovery.SELF, discovery.RELATION, discovery.GENERATOR,
        discovery.HELPER, discovery.FIXTURE, discovery.SUCCESSOR_FIXTURE,
        discovery.BEHAVIOR_READER, discovery.BEHAVIOR_FIXTURE,
        carrier.SELF, carrier.FIXTURE, discovery.ADAPTER, discovery.PREPARATION,
        *carrier.RELATED_INPUTS, *discovery.APPROVED_INPUTS,
    }
    for name in sorted(names):
        if not _path(name):
            raise ValueError('merged v2 Bootstrap input is noncanonical')
        outer.capture(outer.root / name)
    discovery._loaded(outer._initial)
    frozen = outer.captures[discovery.BEHAVIOR_FIXTURE]
    if discovery.identity(frozen) != discovery.fixed.BEHAVIOR_FIXTURE_PIN:
        raise ValueError('merged v2 fixed complete Bootstrap behavior fixture differs')
    behavior = json.loads(frozen, object_pairs_hook=_pairs)
    for name in behavior['stage_files']:
        if not _path(name):
            raise ValueError('merged v2 Bootstrap stage input is noncanonical')
        outer.capture(outer.root / name)
        names.add(name)
    return tuple(sorted(names))


def _prepare(root, supplied, *, take, names=(), project_reader=False):
    from tools import hia_current_source_generation as retained
    from tools import hia_bootstrap_discovery_source_history as discovery
    outer = retained.PhysicalHistory(root, take)
    # Keep one immutable byte object after repeated *physical* observations.
    # This avoids another full-repository copy when the retained data reader
    # subsequently reads the independently materialized source view.
    def stable_take(path):
        raw = take(path)
        name = path.relative_to(outer.root).as_posix()
        previous = outer._initial.get(name)
        return previous[0] if previous is not None and raw == previous[0] else raw
    outer.take = stable_take
    _loaded(outer)
    if pin(outer.capture(outer.root / SERVICE)) != CURRENT_SERVICE:
        raise ValueError('merged source scope accepts only its exact current service')
    frozen = outer.capture(outer.root / FIXTURE)
    document = relation(frozen)
    discovery_inputs = _discovery_inputs(outer, discovery)
    for name, expected in document['unchanged_readers'].items():
        if _identity(outer.capture(outer.root / name)) != expected:
            raise ValueError('merged source fixed reader changed: ' + name)
    replacements = {}
    for name, row in document['entries'].items():
        replacements[name] = predecessor(outer.capture(outer.root / name), row)
    # These are data-reader inputs, not a new product source authority.
    from tools import hia_source8_builder_history as source8
    from tools import hia_source8_dispatch_binding_history as binding
    from tools import hia_frozen_component_sources as frozen_components
    from tools import hia_additive_caller_gate_history as additive_gates
    from tools import hia_caller_view_source_history as caller_views
    from tools import hia_journal_caller_source_history as journal
    from tools import hia_native_cold_caller_history as cold_callers
    dependencies = {
        retained.SELF, retained.FIXTURE, retained.ENGINE, retained.BOOTSTRAP,
        *discovery_inputs,
        'tools/hia_merge_source_history.py',
        'tests/fixtures/hia_merge_source_predecessors_v1.json',
        retained.STORE_REGISTRATION_READER,
        *retained.CURRENT, *retained.PRIOR,
        *frozen_components.CURRENT, frozen_components.FIXTURE,
        additive_gates.SELF, additive_gates.FIXTURE, *additive_gates.SOURCES,
        caller_views.SELF, caller_views.FIXTURE, caller_views.PREVIOUS_FIXTURE,
        *caller_views.CURRENT,
        journal.SELF, journal.FIXTURE, *journal.CURRENT,
        journal.DISPATCHER, journal.ENGINE, journal.COLD_READER, *journal.AUTHORITIES,
        *cold_callers.DEPENDENCIES,
        retained.QUALIFIER_DOMAIN_FIXTURE, retained.PROOF_CALLER_HISTORY,
        retained.RETAINED_STORE_FIXTURE, *retained.RETAINED_STORE_AUTHORITIES,
        retained.STDIO_SOURCE_FIXTURE, retained.STORE_TEST_ENTRY_READER_NDU_FIXTURE,
        retained.INSTALLED_PROOF_SOURCE_FIXTURE,
        retained.UNIFIED393_FIXTURE, *retained.UNIFIED393_AUTHORITIES,
        *retained.CURRENT_RESOURCE_INPUTS, *retained.SCOPED_SOURCE_AUTHORITIES,
        retained.COMPONENT_ENTRY_READER, retained.COMPONENT_ENTRY_NDU_READER,
        retained.STORE_TEST_ENTRY_READER,
        'tests/fixtures/hia_retained_caller_source_fixture_v1.json',
        'tests/hia_caller_original_preparation.py',
        source8.SELF, source8.FIXTURE, source8.ENGINE, *source8.INTRODUCED_INPUTS,
        binding.SELF, binding.FIXTURE, binding.RUNTIME,
        'tests/fixtures/hia_evaluation_native_cold_history_v1.json',
        'tests/fixtures/hia_evaluation_window_history_v1.json',
        'tests/fixtures/store_source_history_v2.json',
        'tests/hia_evaluation_capture_successor.py',
        'tools/hia_evaluation_cold_source_history.py',
        'tools/hia_evaluation_window_history.py',
        'tests/fixtures/hia_bootstrap_historical_matrix_sources_v1.json',
        'tests/fixtures/hia_bootstrap_current_caller_reader_sources_v1.json',
    }
    selected_names = set(names) | set(outer.captures) | dependencies | set(replacements)
    for name in sorted(selected_names):
        if not _path(name):
            raise ValueError('merged source data view contains a noncanonical input')
        outer.capture(outer.root / name)
    if supplied is not None:
        if type(supplied) is not dict or not supplied:
            raise ValueError('merged source supplied group is empty or invalid')
        for name, raw in supplied.items():
            if not _path(name) or outer.capture(outer.root / name) != raw:
                raise ValueError('merged source argument is not its physical capture')
    projected = {name: (raw if name in EXECUTING_READERS else replacements.get(name, raw),
                        outer._initial[name][1])
                 for name, raw in outer.captures.items()}
    temporary = TemporaryDirectory(prefix='hia-merged-source-prior-')
    stage = Path(temporary.name).resolve(strict=True)
    record = {
        'schema': 'hepta.hia.merged-source-history-review.v1', 'scope': SCOPE,
        'predecessor_commit': SOURCE_COMMIT,
        'relation': {'path': FIXTURE, **pin(frozen)},
        'complete_file_relations': {name: {'current': row['current'], 'prior': row['prior']}
                                   for name, row in document['entries'].items()},
        'fixed_readers_unchanged': document['unchanged_readers'],
        'current_executing_readers': {name: pin(outer.captures[name])
                                      for name in EXECUTING_READERS},
        'discovery_source_relation': {
            'scope': 'CURRENT_V2_RELATION_TO_RETAINED_D_DATA',
            'physical_current_discovery_accepted_by_old_reader': False,
            'old_discovery_reader_executed_only_on_retained_data': True,
            'current_product_execution_qualified': False,
        },
        'complete_inverse_and_forward_replay_verified': True,
        'historical_methods_modified': False,
        'physical_capture_rewritten': False,
        'historical_view_is_current_repository': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }
    state = _State(outer.root, temporary, stage, projected, frozen, record)
    try:
        for name, (raw, mode) in projected.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(mode)
        _, inner = retained.prepare(stage, project_reader=project_reader)
        state.retained = inner
        outer.prior_sources = dict(inner.prior_sources)
        outer._prior = dict(outer.prior_sources)
        state.prior_seal = tuple(sorted(outer._prior.items()))
        state.capture_seal = tuple(sorted(outer._initial.items()))
        state.identity_seal = tuple(sorted(outer._identities.items()))
        outer.merge_history = state
        state.bindings = _bindings(outer, state)
        verify_unchanged(outer)
        return outer
    except BaseException:
        temporary.cleanup()
        raise


def prepare(root, supplied=None, *, take=Path.read_bytes, project_reader=False):
    if type(project_reader) is not bool:
        raise ValueError('merged source reader projection must be explicit')
    history = _prepare(root, supplied, take=take, project_reader=project_reader)
    history.project_reader = project_reader
    result = {name: history.prior_sources.get(name, raw)
              for name, raw in (supplied or {}).items()}
    return result, history


def verify_unchanged(history):
    from tools import hia_current_source_generation as retained
    state = history.merge_history
    if (type(history) is not retained.PhysicalHistory or type(state) is not _State
            or state.bindings is None
            or any(actual is not held for actual, held in zip(
                _bindings(history, state), state.bindings, strict=True))
            or history.root != state.root
            or state.stage != Path(state.directory.name)
            or tuple(sorted(state.projected.items())) != state.projected_seal
            or tuple(sorted(history._initial.items())) != state.capture_seal
            or tuple(sorted(history._identities.items())) != state.identity_seal
            or history.captures != {name: row[0] for name, row in state.capture_seal}
            or tuple(sorted(history._prior.items())) != state.prior_seal
            or history.prior_sources != history._prior
            or json.dumps(state.review, sort_keys=True) != state.review_seal
            or history.captures.get(FIXTURE) != state.relation_raw):
        raise ValueError('merged source current/prior custody was relabeled')
    expected = state.capture_seal
    identities = state.identity_seal
    projected = state.projected_seal
    prior = state.prior_seal
    review = state.review_seal
    source_root, stage = history.root, state.stage
    bindings = state.bindings
    document = relation(state.relation_raw)
    for name, row in document['entries'].items():
        restored = predecessor(history.captures[name], row)
        selected = history.captures[name] if name in EXECUTING_READERS else restored
        if state.projected[name][0] != selected:
            raise ValueError('merged source predecessor bytes changed')
    for name, reader_identity in document['unchanged_readers'].items():
        if _identity(history.captures[name]) != reader_identity:
            raise ValueError('merged source retained authority changed')
    retained.verify_unchanged(state.retained)
    # The unchanged inner reader owns the D Bootstrap capture.  The current
    # service/catalog are authenticated by this complete v2 relation, never
    # offered to the fixed F5 discovery reader as though they were its input.
    if history.bootstrap is not None or history.bootstrap_saved is not None:
        raise ValueError('merged v2 current custody borrowed a historical Bootstrap owner')
    for name in tuple(history._initial):
        history.capture(history.root / name)
    for name, (raw, mode) in projected:
        path = stage / name
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) != mode or path.read_bytes() != raw):
            raise ValueError('merged source separate data view changed: ' + name)
    retained._terminal_physical(history)
    if (tuple(sorted(history._initial.items())) != expected
            or state.capture_seal != expected
            or state.identity_seal != identities
            or tuple(sorted(history._identities.items())) != identities
            or state.projected_seal != projected
            or tuple(sorted(state.projected.items())) != projected
            or state.prior_seal != prior
            or tuple(sorted(history._prior.items())) != prior
            or history.prior_sources != history._prior
            or state.review_seal != review
            or json.dumps(state.review, sort_keys=True) != review
            or history.root != source_root or state.root != source_root
            or state.stage != stage
            or history.captures != {name: row[0] for name, row in expected}
            or state.bindings is not bindings
            or any(actual is not held for actual, held in zip(
                _bindings(history, state), bindings, strict=True))
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('merged source changed after its final callbacks')


@contextmanager
def retained_source_root(root, *, take=Path.read_bytes, names=()):
    """Expose only the admitted D data scope while retaining current custody."""
    outer = _prepare(root, None, take=take, names=names, project_reader=True)
    state = outer.merge_history
    trusted_directory = state.directory
    record = outer.review()
    record['retained_data_root'] = str(state.stage)
    sealed_record = json.dumps(record, sort_keys=True)
    try:
        yield state.stage, record, outer
    finally:
        try:
            verify_unchanged(outer)
            if json.dumps(record, sort_keys=True) != sealed_record:
                raise ValueError('merged source data-scope review was relabelled')
        finally:
            trusted_directory.cleanup()


@contextmanager
def original_source_view(root, destination, names, *, take=Path.read_bytes, **options):
    from tools import hia_current_source_generation as retained
    if (options.get('project_bootstrap_matrix', False) is True
            and (options.get('project_artifact_inventory', False) is True
                 or options.get('project_delivery_source9', False) is True)):
        raise ValueError(
            'Bootstrap matrix cannot mix Artifact or Delivery source projection domains')
    requested_names = tuple(names)
    outer = _prepare(root, None, take=take, names=requested_names, project_reader=True)
    outer.project_reader = True
    state = outer.merge_history
    trusted_directory = state.directory
    try:
        # A captured dependency is not an additional requested projection.
        # The unchanged inner reader validates the exact caller domain.
        def stage_take(path):
            name = Path(path).relative_to(state.stage).as_posix()
            held = state.projected[name][0]
            if Path(path).read_bytes() != held:
                raise ValueError('merged source data input changed before retained reader: ' + name)
            return held
        with retained.original_source_view(state.stage, destination, requested_names,
                                           take=stage_take, **options) as (view, previous, _):
            # Preserve the existing public retained-control review fields as
            # references to the same guarded inner data.  Actual-source fields
            # come from the independent current physical custody above.
            record = dict(previous)
            record.update(outer.review())
            record['merged_source_preparation'] = state.review
            record['retained_source_preparation'] = previous
            record['historical_view'] = str(view)
            record['terminal_reread_identical'] = False
            current_keys = set(outer.review())
            sealed_current = json.dumps({key: record[key] for key in current_keys}, sort_keys=True)
            record_keys = set(record)
            retained_keys = set(previous) - current_keys - {'historical_view', 'terminal_reread_identical'}
            yield view, record, outer
        verify_unchanged(outer)
        if (set(record) != record_keys
                or json.dumps({key: record[key] for key in current_keys}, sort_keys=True)
                != sealed_current
                or record['merged_source_preparation'] is not state.review
                or record['retained_source_preparation'] is not previous
                or any(record[key] is not previous[key] for key in retained_keys)
                or record['historical_view'] != str(view)
                or record['terminal_reread_identical'] is not False):
            raise ValueError('merged original-control review was relabelled')
        record['actual_after'] = outer.review()['complete_physical_sources']
        record['terminal_reread_identical'] = True
    finally:
        trusted_directory.cleanup()
