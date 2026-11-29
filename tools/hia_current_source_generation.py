"""Physical current sources and an explicit retained source-control domain.

This is source custody, never current product qualification. The historical
Store and 393-test readers retain all their original fixed authorities. New
sources are captured in full before any separately named predecessor is used.
"""
from __future__ import annotations
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

SELF = 'tools/hia_current_source_generation.py'
FIXTURE = 'tests/fixtures/hia_current_source_generation_v1.json'
FIXTURE_SHA256 = '0f425262209c2408a387c00bae2d6698cbfaa614e90c9ad4401e5857cf743467'
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_SHA256 = '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'
BOOTSTRAP = 'tools/hia_bootstrap_source_history.py'
BOOTSTRAP_SHA256 = '705ef96364a4a6f2f6a93c2983719f59b1c92764c591cb571a66e755367c9775'
SERVICE = 'hepta/hia_agent_service.py'
REGISTRY = 'hepta/hia_native_helpers.py'
BUILDER = 'tools/build_hia_service_bootstrap.py'
VERIFICATION_TEST = 'tests/test_hia_service_verification_native.py'
STORE_READER = 'tools/hia_current_store_source_history.py'
CHANGED_INPUTS = (SERVICE, REGISTRY, BUILDER, VERIFICATION_TEST)
SOURCE8_BUILDER = {'bytes': 31169, 'sha256': 'f2ebc4b904ad8b34ff4dac8cb9268edfcb7cf71279ce217d536fbd894648dbc6'}
SOURCE8_BUILDER_READER = 'tools/hia_source8_builder_history.py'
SOURCE8_BUILDER_READER_SHA256 = '917d3cec041891638f71f48ac931bbf3a7476ff297a062070d1dbc5d3afc185f'
STORE_REGISTRATION_READER = 'tools/hia_store_registration_source_history.py'
STORE_REGISTRATION_READER_SHA256 = 'f7b11b7c81e256304da56adda48b6ba1f0087654662653e45a64f6be84ed2cb2'
REGISTERED_STORE_READER_CURRENT = {'bytes': 48443, 'sha256': '8d667378649fd825414026a5dacff11d001be9e497d6da4b362e15612f1c5426'}
PUBLICATION_STREAM_READER = 'tools/hia_publication_stream_source_history.py'
PUBLICATION_STREAM_READER_SHA256 = 'cb25675a59a2f0ad80f159a31f9942f9d32905477ba6b762db562c03fe39e986'
PUBLICATION_STREAM_CURRENT = {
    'hepta/artifact_publication_native.py': {'bytes': 17330, 'sha256': 'd6584803c0a1fe7acb09b56ac2acc7e8c33d67d2ea47e344dc3bd40d524679a5'},
    'tests/test_hia_artifact_delivery.py': {'bytes': 13304, 'sha256': '2eaa3bbc1836fbb2fc88d5b69e255fa84ab1820375d698440aa814f6859b0944'},
}
CURRENT = {
    SERVICE: {'bytes': 274230, 'sha256': '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525'},
    REGISTRY: {'bytes': 35618, 'sha256': '747c63098d9989971e40d737d7c1ffd96caa60b6095d8dc0d1015dcbe08cfb37'},
    BUILDER: {'bytes': 30952, 'sha256': 'd0e5f770166ed9bfb7834ccc1834404d50b1f2b7ff4e1b6172ca113813ce03f8'},
    VERIFICATION_TEST: {'bytes': 18906, 'sha256': 'ab20469d9dcf60b3e021a32303ddcae5fc1a89fd9f5574fb1a45619c4c4d3571'},
}
PRIOR = {
    SERVICE: {'bytes': 268730, 'sha256': '353bd2673cc4f269c9c2d6cbf226d8956703d434ca960214864f56689d8f82c1'},
    REGISTRY: {'bytes': 30812, 'sha256': 'a692a261bcc86943526f93f2ff5fb76c5351ad6a0ce5683ddf46cbdc132a13a9'},
    BUILDER: {'bytes': 10309, 'sha256': '0ac4ce2869a61fc7c4b9a86aa07bf92ea4b28cbc39651a0fa841adb1cf28469e'},
    VERIFICATION_TEST: {'bytes': 18622, 'sha256': '8b665a4d65ddfc11ff52a50882e6f54d08428d1be3b91e2bebee716da3a0a8e8'},
    STORE_READER: {'bytes': 42266, 'sha256': 'ec3a5c47b4b6c3ae238531ebd6a060f32f690e85b408a0c2970effa15dbfd1d9'},
}
RETAINED_STORE_FIXTURE = 'tests/fixtures/hia_retained393_store_sources_v1.json'
RETAINED_STORE_FIXTURE_PIN = {'bytes': 20193, 'sha256': 'ddd64f96f99862a8c7717cd1ade6f8b82a71aa19761da2ab2d5c5b68d9059145'}
RETAINED_STORE_CURRENT = {'examples/hia_bootstrap/agent_journal.hepta': {'bytes': 420034,
                                                'sha256': '75eff67b2f9cdbd8535df70b1233fdb01a869520e0b9246c68b6c6aa11f26e65'},
 'hepta/hia_agent_store.py': {'bytes': 55246,
                              'sha256': '28f8eeeee9b788c36678523434663783406ae7816823be24aeebcd8b201d9367'},
 'hepta/hia_execution_budget_native.py': {'bytes': 25360,
                                          'sha256': 'f818da57a765bf4ccc48f7059d0cf744825d6e4ed66638493d32c5986575a6c2'},
 'hepta/hia_store_lifecycle_selection.py': {'bytes': 2114,
                                            'sha256': '9fd842f0db5ff5271e28834968df3d5bf478ee1e440a54b1cdebc1ad330d710b'}}
RETAINED_STORE_PRIOR = {'examples/hia_bootstrap/agent_journal.hepta': {'bytes': 420035,
                                                'sha256': '393583b11dd990236ba499ada950b62e5e30daf3806c2dd7d2e042c147cda870'},
 'hepta/hia_agent_store.py': {'bytes': 54363,
                              'sha256': 'b66af50d2b6a7459b849ac6263186c57cad1c0940822219366845b1391cfadfd'},
 'hepta/hia_execution_budget_native.py': {'bytes': 24934,
                                          'sha256': '5e8465ae1c7b293f1a48437683a2ddd4b5b70b67d988cedf5bb2ca6464dcf67f'},
 'hepta/hia_store_lifecycle_selection.py': {'bytes': 1916,
                                            'sha256': '6f56b91061c0be019ea5dceb86613d307793a4bf691228101776a46885887c7b'}}
RETAINED_STORE_AUTHORITIES = {'tests/fixtures/delivery_component_successor.json': {'bytes': 508847,
                                                      'sha256': 'd59c755c5ca07827c869a6988b6cbd29460a505d3d5258d7b8e0e5e6cb11463f'},
 'tests/fixtures/hia_sqlite_connection_source_successor_v1.json': {'bytes': 94712,
                                                                   'sha256': '24c6e255f78bde29de07abca245936e537d6edee064b0e4ffde1e6216e2612a3'},
 'tests/fixtures/store_delivery_successor_provenance.json': {'bytes': 320322,
                                                             'sha256': '29e30b81ef5f38646ed4bbec5df18db5043f989575bec00cab6a200e56874e42'}}
RETAINED_STORE_COMMITS = {'examples/hia_bootstrap/agent_journal.hepta': {'current': 'e98d1ee43fba80a91ef8f4f019994d61002db5d9',
                                                'prior': 'faa0cf123ca3aa0713dbc05eae0ba2b7329f178d'},
 'hepta/hia_agent_store.py': {'current': 'b045f4ca0d4e09ebacc79ca7b48cdfb909ba9ffc',
                              'prior': '8f17f91c032dfccbc1180e33ef81d710b9ed246f'},
 'hepta/hia_execution_budget_native.py': {'current': 'b045f4ca0d4e09ebacc79ca7b48cdfb909ba9ffc',
                                          'prior': '8f17f91c032dfccbc1180e33ef81d710b9ed246f'},
 'hepta/hia_store_lifecycle_selection.py': {'current': 'b045f4ca0d4e09ebacc79ca7b48cdfb909ba9ffc',
                                            'prior': '8f17f91c032dfccbc1180e33ef81d710b9ed246f'}}
_SCHEMA = 'hepta.hia.current-source-generation-relation.v1'
_SCOPE = 'EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN'
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('current generation requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _pairs(rows):
    out = {}
    for key, value in rows:
        if key in out:
            raise ValueError('duplicate source generation field')
        out[key] = value
    return out


def _name(root, path):
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    try:
        name = path.relative_to(root).as_posix()
    except ValueError:
        raise ValueError('source generation path escapes its physical root') from None
    if (name in ('', '.') or any(p in ('', '.', '..', '.git') for p in name.split('/'))
            or (root / name) != path):
        raise ValueError('source generation path is not canonical')
    return path, name


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


class PhysicalHistory:
    def __init__(self, root, take):
        self.root = Path(root).resolve(strict=True)
        self.take = take
        self.captures = {}
        self._initial = {}
        self.prior_sources = {}
        self._prior = {}
        self.bootstrap_saved = None
        self.bootstrap = None
        self.project_reader = False
        self.source8_builder_history = None
        self.publication_stream_history = None

    def capture(self, path):
        path, name = _name(self.root, path)
        current = path
        while current != self.root:
            if stat.S_ISLNK(current.lstat().st_mode):
                raise ValueError('source generation input uses a symlink: ' + name)
            current = current.parent
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError('source generation input is not an owned regular file: ' + name)
        raw = self.take(path)
        pin(raw)
        if path.read_bytes() != raw or _stamp(before) != _stamp(path.lstat()):
            raise ValueError('source generation capture differs from physical input: ' + name)
        row = (raw, stat.S_IMODE(before.st_mode))
        if name in self._initial and self._initial[name] != row:
            raise ValueError('source generation physical input changed: ' + name)
        if name in self.captures and self.captures[name] != raw:
            raise ValueError('source generation capture was rewritten: ' + name)
        self._initial[name] = row
        self.captures[name] = raw
        return raw

    def prior_take(self, path):
        path, name = _name(self.root, path)
        actual = self.capture(path)
        if self.prior_sources != self._prior:
            raise ValueError('source generation prior view was rewritten')
        return _publication_stream_prior(self, name, self.prior_sources.get(name, actual))

    def review(self):
        return {
            'schema': 'hepta.hia.current-source-generation-review.v1',
            'scope': _SCOPE,
            'physical_root': str(self.root),
            'actual_changed_inputs': {n: pin(self.captures[n]) for n in CHANGED_INPUTS},
            'complete_physical_sources': {n: {**pin(raw), 'mode': mode}
                for n, (raw, mode) in sorted(self._initial.items())},
            'explicit_prior_sources': {n: pin(raw) for n, raw in sorted(self._prior.items())},
            'reader_projected_for_original_source_controls': self.project_reader,
            'store_registration_reader_projection': (
                pin(self.captures[STORE_READER]) == REGISTERED_STORE_READER_CURRENT),
            'source8_builder_history': (self.source8_builder_history.review()
                if self.source8_builder_history is not None else None),
            'publication_stream_source_history': (self.publication_stream_history.review()
                if self.publication_stream_history is not None else None),
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }


def _publication_stream_prior(history, name, raw):
    """Select only the two complete, explicitly reviewed new source files."""
    if name not in PUBLICATION_STREAM_CURRENT or pin(raw) != PUBLICATION_STREAM_CURRENT[name]:
        return raw
    reader_raw = history.capture(history.root / PUBLICATION_STREAM_READER)
    if sha256(reader_raw).hexdigest() != PUBLICATION_STREAM_READER_SHA256:
        raise ValueError('publication stream source reader differs')
    from tools import hia_publication_stream_source_history as publication
    if Path(publication.__file__).read_bytes() != reader_raw:
        raise ValueError('publication stream reader belongs to another source')
    if history.publication_stream_history is None:
        history.publication_stream_history = publication.Snapshot(history.root, history.capture)
    return history.publication_stream_history.project(name, raw)


def _publication_stream_terminal(history):
    if history.publication_stream_history is not None:
        history.publication_stream_history.verify_physical()
        _terminal_physical(history)


def prepare(root, supplied=None, *, take=Path.read_bytes, project_reader=False):
    if type(project_reader) is not bool:
        raise ValueError('source generation reader projection must be explicit')
    h = PhysicalHistory(root, take)
    if (h.capture(h.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('source generation executing reader differs')
    frozen = h.capture(h.root / FIXTURE)
    if sha256(frozen).hexdigest() != FIXTURE_SHA256:
        raise ValueError('source generation fixed whole-file relation differs')
    relation = json.loads(frozen, object_pairs_hook=_pairs)
    if (type(relation) is not dict or set(relation) != {
            'schema', 'scope', 'prior_commit', 'current_parent', 'files',
            'original_test_methods_changed', 'original_fixed_authorities_changed',
            'physical_projection_is_current_source', 'current_product_qualified'}
            or relation['schema'] != _SCHEMA or relation['scope'] != _SCOPE
            or relation['prior_commit'] != '077c0b2e82edd7da50d84c11b55756beb61ee043'
            or relation['original_test_methods_changed'] is not False
            or relation['original_fixed_authorities_changed'] is not False
            or relation['physical_projection_is_current_source'] is not False
            or relation['current_product_qualified'] is not False
            or set(relation['files']) != set(PRIOR)):
        raise ValueError('source generation relation domain differs')
    from tools import hia_frozen_component_sources as engine
    raw = h.capture(h.root / ENGINE)
    if sha256(raw).hexdigest() != ENGINE_SHA256 or Path(engine.__file__).read_bytes() != raw:
        raise ValueError('source generation immutable inverse engine differs')
    for name in CHANGED_INPUTS:
        raw = h.capture(h.root / name)
        if name == BUILDER and pin(raw) == SOURCE8_BUILDER:
            reader_raw = h.capture(h.root / SOURCE8_BUILDER_READER)
            if sha256(reader_raw).hexdigest() != SOURCE8_BUILDER_READER_SHA256:
                raise ValueError('source generation Source8 builder reader differs')
            from tools import hia_source8_builder_history as source8
            if Path(source8.__file__).read_bytes() != reader_raw:
                raise ValueError('source generation imported another Source8 builder reader')
            projected, h.source8_builder_history = source8.prepare(
                h.root, {BUILDER: raw}, take=h.capture)
            raw = projected[BUILDER]
        if pin(raw) != CURRENT[name]:
            raise ValueError('source generation is mixed or unreviewed: ' + name)
    raw = h.capture(h.root / BOOTSTRAP)
    if sha256(raw).hexdigest() != BOOTSTRAP_SHA256:
        raise ValueError('source generation complete behavior reader differs')
    from tools import hia_bootstrap_source_history as bootstrap
    if Path(bootstrap.__file__).read_bytes() != raw:
        raise ValueError('source generation imported another behavior reader')
    _, _, saved = bootstrap.capture(h.root, take=h.capture)
    h.bootstrap, h.bootstrap_saved = bootstrap, saved
    service_prior = bootstrap.current_service_predecessor(saved)
    for name, expected in PRIOR.items():
        raw = (h.source8_builder_history.prior_take(h.root / name)
               if name == BUILDER and h.source8_builder_history is not None
               else h.capture(h.root / name))
        if name == STORE_READER and pin(raw) == REGISTERED_STORE_READER_CURRENT:
            registration_raw = h.capture(h.root / STORE_REGISTRATION_READER)
            if sha256(registration_raw).hexdigest() != STORE_REGISTRATION_READER_SHA256:
                raise ValueError('source generation Store registration reader differs')
            from tools import hia_store_registration_source_history as registration
            if Path(registration.__file__).read_bytes() != registration_raw:
                raise ValueError('source generation imported another Store registration reader')
            raw = registration.reader_predecessor(raw)
        restored = engine.history_inverse(raw, relation['files'][name], expected)
        if name != STORE_READER or project_reader:
            h.prior_sources[name] = restored
    if h.prior_sources[SERVICE] != service_prior:
        raise ValueError('source generation differs from the admitted complete behavior group')
    h._prior = dict(h.prior_sources)
    h.project_reader = project_reader
    if supplied is not None:
        if type(supplied) is not dict or not supplied:
            raise ValueError('source generation supplied inputs are empty or invalid')
        for name, raw in supplied.items():
            if type(name) is not str or h.capture(h.root / name) != raw:
                raise ValueError('source generation argument is not its actual capture')
    projected = {name: h.prior_take(h.root / name) for name in (supplied or {})}
    verify_unchanged(h)
    return projected, h


def verify_unchanged(history):
    if (type(history) is not PhysicalHistory or history.prior_sources != history._prior
            or history.captures != {n: row[0] for n, row in history._initial.items()}
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('source generation actual and prior custody changed')
    for name in tuple(history._initial):
        history.capture(history.root / name)
    if history.source8_builder_history is not None:
        from tools import hia_source8_builder_history as source8
        source8.verify_unchanged(history.source8_builder_history)
    elif pin(history.captures[BUILDER]) == SOURCE8_BUILDER:
        raise ValueError('source generation lost its explicit Source8 builder history')
    if history.bootstrap_saved is not None:
        history.bootstrap.unchanged(history.root, history.bootstrap_saved,
                                    take=history.capture)
    if history.captures != {n: row[0] for n, row in history._initial.items()}:
        raise ValueError('source generation physical inventory changed at terminal')
    if history.source8_builder_history is not None:
        _source8_terminal_physical(history)
    if history.publication_stream_history is not None:
        history.publication_stream_history.verify()
        _publication_stream_terminal(history)


def _source8_terminal_physical(history):
    """Keep the physical inventory current after all nested take callbacks."""
    from tools import hia_source8_builder_history as source8
    source8.verify_physical_unchanged(history.source8_builder_history)
    _terminal_physical(history)


def _terminal_physical(history):
    """Reread the complete outer domain without invoking any supplied callback."""
    if (history.prior_sources != history._prior
            or history.captures != {n: row[0] for n, row in history._initial.items()}):
        raise ValueError('source generation terminal actual or prior custody changed')
    for name, (expected, mode) in history._initial.items():
        path, _ = _name(history.root, history.root / name)
        cursor = path
        while cursor != history.root:
            if stat.S_ISLNK(cursor.lstat().st_mode):
                raise ValueError('source generation terminal path uses a symlink: ' + name)
            cursor = cursor.parent
        before = path.lstat()
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != mode
                or path.read_bytes() != expected
                or _stamp(before) != _stamp(path.lstat())):
            raise ValueError('source generation input changed after final take: ' + name)
    if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('source generation executed reader changed after final take')


def maybe_prepare(root, supplied, *, take=Path.read_bytes):
    """Older complete domains continue to use only their original authorities."""
    if type(supplied) is not dict or not supplied:
        return dict(supplied), None
    direct = any((name in CURRENT and pin(raw) == CURRENT[name])
                 or (name == BUILDER and pin(raw) == SOURCE8_BUILDER)
                 or (name in PUBLICATION_STREAM_CURRENT and pin(raw) == PUBLICATION_STREAM_CURRENT[name])
                 for name, raw in supplied.items())
    if SERVICE in supplied and pin(supplied[SERVICE]) not in (
            CURRENT[SERVICE], PRIOR[SERVICE],
            {'bytes': 268278, 'sha256': 'afc92b555bd0dfa23f25c4f9c2661af30853474342f4e32a036d37c1ce663a57'}):
        return dict(supplied), None
    from tools import hia_frozen_component_sources as engine
    eligible = set(engine.CURRENT) | {REGISTRY}
    if not direct and set(supplied).intersection(eligible):
        service = Path(root) / SERVICE
        if service.is_file():
            direct = pin(take(service)) == CURRENT[SERVICE]
            if not direct:
                registry = Path(root) / REGISTRY
                direct = registry.is_file() and pin(take(registry)) == CURRENT[REGISTRY]
    if not direct:
        return dict(supplied), None
    return prepare(root, supplied, take=take)



def _retained_store_sources(history, names):
    """Admit complete reviewed Store and Journal inputs for the retained 393 domain."""
    if not set(RETAINED_STORE_CURRENT).issubset(names):
        raise ValueError('retained Store source view omitted its complete declared sources')
    raw = history.capture(history.root / RETAINED_STORE_FIXTURE)
    if pin(raw) != RETAINED_STORE_FIXTURE_PIN:
        raise ValueError('retained Store source relation authority changed')
    value = json.loads(raw, object_pairs_hook=_pairs)
    fields = {'schema', 'scope', 'source_commits', 'base_authorities', 'files',
              'original_test_methods_changed', 'original_fixed_authorities_changed',
              'physical_projection_is_current_source', 'current_product_execution_qualified',
              'whole_native_stack_qualified'}
    if (type(value) is not dict or set(value) != fields
            or value['schema'] != 'hepta.hia.retained393-store-source-relations.v1'
            or value['scope'] != _SCOPE
            or value['source_commits'] != RETAINED_STORE_COMMITS
            or value['base_authorities'] != RETAINED_STORE_AUTHORITIES
            or type(value['files']) is not dict
            or set(value['files']) != set(RETAINED_STORE_CURRENT)
            or any(value[name] is not False for name in (
                'original_test_methods_changed', 'original_fixed_authorities_changed',
                'physical_projection_is_current_source', 'current_product_execution_qualified',
                'whole_native_stack_qualified'))):
        raise ValueError('retained Store source relation scope differs')
    authorities = {}
    for name, expected in RETAINED_STORE_AUTHORITIES.items():
        frozen = history.capture(history.root / name)
        if pin(frozen) != expected:
            raise ValueError('retained Store original authority changed: ' + name)
        authorities[name] = json.loads(frozen, object_pairs_hook=_pairs)
    sqlite = authorities['tests/fixtures/hia_sqlite_connection_source_successor_v1.json']
    for name in ('hepta/hia_agent_store.py', 'hepta/hia_execution_budget_native.py'):
        prior = sqlite['relations'][name]
        if (prior['prior'] != RETAINED_STORE_PRIOR[name]
                or pin(prior['prior_utf8'].encode('utf-8')) != RETAINED_STORE_PRIOR[name]):
            raise ValueError('retained Store source lost its complete original SQLite predecessor: ' + name)
    journal = 'examples/hia_bootstrap/agent_journal.hepta'
    component = authorities['tests/fixtures/delivery_component_successor.json']
    row = component['files'][journal]['91bf996c9da5477ef72810ca164a0def2ee73910007601ef9c524dd0f0c042bf']
    if {'bytes': row['new_bytes'], 'sha256': row['new_sha256']} != RETAINED_STORE_PRIOR[journal]:
        raise ValueError('retained Journal source lost its original component predecessor')
    selection = 'hepta/hia_store_lifecycle_selection.py'
    original = authorities['tests/fixtures/store_delivery_successor_provenance.json']
    row = original['files'][selection]
    if {'bytes': row['new_bytes'], 'sha256': row['new_sha256']} != RETAINED_STORE_PRIOR[selection]:
        raise ValueError('retained Store selector lost its original composition predecessor')
    from tools import hia_frozen_component_sources as engine
    engine_raw = history.capture(history.root / ENGINE)
    if sha256(engine_raw).hexdigest() != ENGINE_SHA256 or Path(engine.__file__).read_bytes() != engine_raw:
        raise ValueError('retained Store source inverse engine differs')
    projected = {}
    for name, expected in RETAINED_STORE_CURRENT.items():
        current = history.capture(history.root / name)
        if pin(current) != expected:
            raise ValueError('retained Store physical source is mixed or unreviewed: ' + name)
        projected[name] = engine.history_inverse(current, value['files'][name],
                                                 RETAINED_STORE_PRIOR[name])
    review = {
        'schema': 'hepta.hia.retained393-store-source-review.v1',
        'scope': _SCOPE,
        'relation_authority': {'path': RETAINED_STORE_FIXTURE, **RETAINED_STORE_FIXTURE_PIN},
        'original_authorities': {name: pin(history.captures[name]) for name in RETAINED_STORE_AUTHORITIES},
        'complete_current': {name: pin(history.captures[name]) for name in RETAINED_STORE_CURRENT},
        'complete_predecessors': {name: pin(raw) for name, raw in projected.items()},
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'prior_projection_is_physical_source': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
        'terminal_reread_identical': False,
    }
    return projected, review


QUALIFIER_DOMAIN_FIXTURE = 'tests/fixtures/hia_original_qualifier_source_domain_v1.json'
QUALIFIER_DOMAIN_FIXTURE_PIN = {'bytes': 170890,
    'sha256': 'a54550e0b584f59bcfa929fd49fa8d9aff8075dbe3f080ac0f7f81f04647a290'}
QUALIFIER_DOMAIN_INPUTS = (
    "examples/hia_bootstrap/agent_journal.hepta",
    "tests/__init__.py",
    "tests/fixtures/caller_deadline_diagnostics_v1.json",
    "tests/fixtures/caller_qualifier_successor_provenance_v1.json",
    "tests/fixtures/caller_terminal_diagnostics_dependency_v1.json",
    "tests/fixtures/delivery_typed_sql_source.json",
    "tests/fixtures/evaluation_typed_store_successor.json",
    "tests/fixtures/evaluation_worker_terminal_v2_provenance.json",
    "tests/fixtures/hia_emission_original_73f1634/original-freeze.json",
    "tests/fixtures/hia_native_build_admission_callers_aac7550.json",
    "tests/fixtures/hia_store_artifact_profile_callers_73f1634.json",
    "tests/fixtures/native_delivery_original_9c46166.json",
    "tests/fixtures/native_transport_worker_terminal_v2_provenance.json",
    "tests/fixtures/store_native_delivery_original_c019.json",
    "tests/hia_caller_diagnostics_admission.py",
    "tests/hia_caller_terminal_admission.py",
    "tests/hia_historical_diagnostic_controls.py",
    "tests/hia_native_delivery_sql.py",
    "tests/hia_native_transport_worker_successor.py",
    "tests/test_hia_agent_journal_native.py",
    "tests/test_hia_agent_native_machine_validation.py",
    "tests/test_hia_agent_native_proof_contract.py",
    "tests/test_hia_caller_qualifier_successor.py",
    "tests/test_hia_candidate_budget_native.py",
    "tests/test_hia_cost_ledger_native.py",
    "tests/test_hia_emission_native.py",
    "tests/test_hia_evaluation_native.py",
    "tests/test_hia_evaluation_worker_successor.py",
    "tests/test_hia_execution_budget_native.py",
    "tests/test_hia_execution_observation_native.py",
    "tests/test_hia_native_build_admission_native.py",
    "tests/test_hia_native_delivery.py",
    "tests/test_hia_native_transport_failures.py",
    "tests/test_hia_service_context_native.py",
    "tests/test_hia_slot_ledger_native_integration.py",
    "tests/test_hia_store_artifact_profile_native.py",
    "tests/test_hia_store_lifecycle_native.py",
    "tests/test_hia_store_native_delivery.py",
    "tests/test_hia_worker_native_helpers.py",
    "tools/qualify_hia_emission_callers.py",
    "tools/qualify_hia_evaluation_callers.py",
    "tools/qualify_hia_native_build_admission_callers.py",
    "tools/qualify_hia_store_artifact_profile_callers.py",
)
QUALIFIER_ORIGINAL_CONTROL = {'path': 'tests/test_hia_caller_qualifier_successor.py',
    'bytes': 34209, 'sha256': '3d3ef94e841a7b3e29da749993b7d85e2aae7361d0602b0ca470353b529aeb2a'}


QUALIFIER_CALLER_SOURCES = (
    'tests/test_hia_native_build_admission_native.py',
    'tools/qualify_hia_native_build_admission_callers.py',
    'tools/qualify_hia_emission_callers.py',
    'tools/qualify_hia_store_artifact_profile_callers.py',
)


def _qualifier_caller_sources(history, names):
    """Recover the fixed Source2 domain; current physical inputs stay separate."""
    from hashlib import sha1
    from tools import hia_frozen_component_sources as engine
    from tools import hia_native_cold_caller_history as cold
    if not set(QUALIFIER_DOMAIN_INPUTS) <= set(names):
        raise ValueError('qualifier source view omitted a complete declared input')
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('qualifier source view imported another current reader')
    frozen = history.capture(history.root / QUALIFIER_DOMAIN_FIXTURE)
    if pin(frozen) != QUALIFIER_DOMAIN_FIXTURE_PIN:
        raise ValueError('qualifier original complete source authority changed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    fields = {'schema', 'scope', 'current_commit', 'original_commit', 'original_control',
              'files', 'original_test_methods_changed', 'original_fixed_authorities_changed',
              'physical_projection_is_current_source', 'current_product_execution_qualified',
              'whole_native_stack_qualified'}
    if (type(value) is not dict or set(value) != fields
            or value['schema'] != 'hepta.hia.original-caller-qualifier-source-domain.v1'
            or value['scope'] != 'EXPLICIT_ORIGINAL_CALLER_QUALIFIER_SOURCE2_DOMAIN'
            or value['current_commit'] != 'b7248a15c69525e65a9a13c4818c4ee1c8cde9be'
            or value['original_commit'] != 'a2c7718abfd922e704b41814f3f86b7d3a5b34cc'
            or value['original_control'] != QUALIFIER_ORIGINAL_CONTROL
            or type(value['files']) is not dict
            or set(value['files']) != set(QUALIFIER_DOMAIN_INPUTS)
            or any(value[key] is not False for key in (
                'original_test_methods_changed', 'original_fixed_authorities_changed',
                'physical_projection_is_current_source', 'current_product_execution_qualified',
                'whole_native_stack_qualified'))):
        raise ValueError('qualifier original source domain differs')
    engine_raw = history.capture(history.root / ENGINE)
    if sha256(engine_raw).hexdigest() != ENGINE_SHA256 or Path(engine.__file__).read_bytes() != engine_raw:
        raise ValueError('qualifier immutable inverse engine differs')
    physical = {name: history.capture(history.root / name) for name in QUALIFIER_DOMAIN_INPUTS}
    actual = dict(physical)
    entry_projection = None
    control = QUALIFIER_ORIGINAL_CONTROL['path']
    original_control_pin = {key: QUALIFIER_ORIGINAL_CONTROL[key] for key in ('bytes', 'sha256')}
    if pin(physical[control]) != original_control_pin:
        from tests import hia_caller_original_preparation as entry
        reader = history.capture(history.root / entry.SOURCE)
        entry.verify_executed_source(history.root)
        actual[control] = entry.original_control_source(control, physical[control])
        entry_projection = {'reader': {'path': entry.SOURCE, **pin(reader)},
                            'physical_current': pin(physical[control]),
                            'complete_original': pin(actual[control]),
                            'inverse_and_forward_replay_verified': True}
    for name, raw in actual.items():
        row = value['files'][name]
        if (type(row) is not dict or set(row) != {
                'current', 'original', 'current_blob', 'original_blob', 'patch'}
                or pin(raw) != row['current']
                or sha1(b'blob ' + str(len(raw)).encode('ascii') + bytes([0]) + raw).hexdigest()
                    != row['current_blob']):
            raise ValueError('qualifier physical complete source is mixed or unreviewed: ' + name)
        if name.startswith('tests/fixtures/') and row['current'] != row['original']:
            raise ValueError('qualifier original fixed authority was changed: ' + name)
    if (pin(actual[control]) != original_control_pin
            or value['files'][control]['original'] != original_control_pin):
        raise ValueError('qualifier original complete test module changed')
    cold_inputs = {name: actual[name] for name in QUALIFIER_CALLER_SOURCES}
    if any(pin(raw) != cold.KNOWN_CURRENT[name] for name, raw in cold_inputs.items()):
        raise ValueError('qualifier existing cold source identities differ')
    cold_sources, custody = cold.prepare(history.root, cold_inputs, take=history.capture)
    restored = {}
    for name, raw in actual.items():
        row = value['files'][name]
        prior = raw if row['patch'] is None else engine.history_inverse(raw, row['patch'], row['original'])
        if (pin(prior) != row['original']
                or sha1(b'blob ' + str(len(prior)).encode('ascii') + bytes([0]) + prior).hexdigest()
                    != row['original_blob']):
            raise ValueError('qualifier complete Git predecessor differs: ' + name)
        restored[name] = prior
    if any(cold_sources[name] != restored[name] for name in QUALIFIER_CALLER_SOURCES):
        raise ValueError('qualifier original view differs from its unchanged cold authority')
    cold.verify_unchanged(custody)
    custody['review']['original_source_domain'] = {
        'schema': value['schema'], 'scope': value['scope'],
        'authority': {'path': QUALIFIER_DOMAIN_FIXTURE, **QUALIFIER_DOMAIN_FIXTURE_PIN},
        'current_commit': value['current_commit'], 'original_commit': value['original_commit'],
        'source_count': len(QUALIFIER_DOMAIN_INPUTS),
        'complete_physical_sources': {name: pin(raw) for name, raw in physical.items()},
        'original_class_entry_projection': entry_projection,
        'complete_original_sources': {name: pin(raw) for name, raw in restored.items()},
        'captured_authorities': {name: pin(history.captures[name])
                                for name in (SELF, QUALIFIER_DOMAIN_FIXTURE, ENGINE,
                                    *(() if entry_projection is None else (entry.SOURCE,)))},
        'complete_inverse_and_forward_replay_verified': True,
        'original_test_methods_changed': False, 'original_fixed_authorities_changed': False,
        'physical_projection_is_current_source': False,
        'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
    }
    return restored, custody


UNIFIED393_FIXTURE = 'tests/fixtures/hia_retained393_unified_sources_v1.json'
UNIFIED393_FIXTURE_PIN = {'bytes': 48385, 'sha256': '9450b452203461d33567d16c9074e4602fac43bab139e4152a4a6fd5eff885e2'}
UNIFIED393_COMMITS = {'current': 'cde19588403376c0ac39f399d4bb31d20a493da6',
 'original': '0775f1b5eb0f0596b19c1d18196574c1cdd6854f'}
UNIFIED393_CURRENT = {'tests/test_hia_agent_installed_resources.py': {'bytes': 75642,
                                                 'sha256': '6868bf47f02881d8776a85451af9431dfe2ff095446a7adaa1bf01a9a05591fc'},
 'tests/test_hia_agent_stdio.py': {'bytes': 45571,
                                   'sha256': 'a61b3445e179ffe2ac11cff4969b52904de593d8552b5cea2d30e374e745cfcb'},
 'tests/test_hia_machine_instructions_native.py': {'bytes': 28072,
                                                   'sha256': '10458513e22b3daf3910da10f8b7d8739a034564be841d4c8f77e64f78b3c762'},
 'tests/test_hia_machine_state_native.py': {'bytes': 32775,
                                            'sha256': '2a3fa9e836230d6d1f5ed971acb7d55f996bc53d12a3d8d247eb00e1d23bca56'},
 'tools/qualify_hia_store_transaction.py': {'bytes': 32639,
                                            'sha256': '56df0f7b7f9a5c8f880c550008344ecd8c133dc6cc5d6bc521e771603d897d6f'}}
UNIFIED393_PRIOR = {'tests/test_hia_agent_installed_resources.py': {'bytes': 74769,
                                                 'sha256': '03ef282856ab2f587a120a4b7e38e55c78c5f74d29dcd3a37716cdf54f8b09da'},
 'tests/test_hia_agent_stdio.py': {'bytes': 44700,
                                   'sha256': 'fa3c4279373efdb47bfaf71b179014e44f84ef1d4b9e931a5c09a3467a873531'},
 'tests/test_hia_machine_instructions_native.py': {'bytes': 28015,
                                                   'sha256': '7dbf47f0851b1e145e926763961a17c1cf7b2d62a077d0f47e7b349ba320dff1'},
 'tests/test_hia_machine_state_native.py': {'bytes': 32718,
                                            'sha256': '593217dab6ebe1d28b75b6cd4d168e9648c19bfde2896d6e283136f3289e6932'},
 'tools/qualify_hia_store_transaction.py': {'bytes': 21711,
                                            'sha256': '05dd836fd4e1bc8b4d1e556339f3c4caef86e0f8fea1d7404cb5c1e8a5df5802'}}
UNIFIED393_GIT_SOURCES = {'tests/test_hia_agent_installed_resources.py': {'current_blob': '05709cac0e3bf2381205d0ed6a453ae67a133346',
                                                 'current_commit': 'cde19588403376c0ac39f399d4bb31d20a493da6',
                                                 'original_blob': '253639f9b60fd1138625c8648fc1cf252047b7cb',
                                                 'original_commit': '0775f1b5eb0f0596b19c1d18196574c1cdd6854f'},
 'tests/test_hia_agent_stdio.py': {'current_blob': 'da1059db1bd72271c93d9970630ad64599f405c6',
                                   'current_commit': 'cde19588403376c0ac39f399d4bb31d20a493da6',
                                   'original_blob': 'ef9f6c184f026cf6c9d04449d933aa8811703020',
                                   'original_commit': '0775f1b5eb0f0596b19c1d18196574c1cdd6854f'},
 'tests/test_hia_machine_instructions_native.py': {'current_blob': '78e132bde4ecf70eb3a0c14a74cfdbd7f0a606d2',
                                                   'current_commit': 'cde19588403376c0ac39f399d4bb31d20a493da6',
                                                   'original_blob': '12bef03fec37074fe79cd088c462a57fd7d91cad',
                                                   'original_commit': '0775f1b5eb0f0596b19c1d18196574c1cdd6854f'},
 'tests/test_hia_machine_state_native.py': {'current_blob': 'c2fd328c730d0815c49eb9927326207428f3f246',
                                            'current_commit': 'cde19588403376c0ac39f399d4bb31d20a493da6',
                                            'original_blob': 'ef56e9235027c8e2864b7d6b20b998ed43357053',
                                            'original_commit': '0775f1b5eb0f0596b19c1d18196574c1cdd6854f'},
 'tools/qualify_hia_store_transaction.py': {'current_blob': '8ddd7f6e044b66decd6abc27e391fe68520288eb',
                                            'current_commit': 'cde19588403376c0ac39f399d4bb31d20a493da6',
                                            'original_blob': 'c76aa02da8a114159e63ffb94da7acb33d1c8219',
                                            'original_commit': '0775f1b5eb0f0596b19c1d18196574c1cdd6854f'}}
UNIFIED393_AUTHORITIES = {'tests/fixtures/hia_native_cold_original_test_view_v1.json': {'bytes': 134652,
                                                               'sha256': 'e95838fab3eaefa788e3166dd3c5a6f7aa200930574d581172c0a1c2608c85f5'},
 'tests/hia_native_cold_original_fixture.py': {'bytes': 18504,
                                               'sha256': '0aa8339733930df44755de10eaec844ef245bae2c4a0c3673c2e3ffe8386308b'},
 'tools/hia_frozen_component_sources.py': {'bytes': 15561,
                                           'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'},
 'tools/hia_native_cold_caller_history.py': {'bytes': 44659,
                                             'sha256': '0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}}


STORE_TEST_ENTRY = 'tests/test_hia_store_transaction_native.py'
STORE_TEST_ENTRY_CURRENT = {'bytes': 56436,
    'sha256': '0236a24e6f5268fc31ff7febb7bfa4cf5e013db6a3d30e70548378a5168459f9'}
STORE_TEST_ENTRY_ORIGINAL = {'bytes': 56263,
    'sha256': '9358259e492e459acd14a42053a01aa7bafcbff6b95cce125e5da2018cce105d'}
STORE_TEST_ENTRY_READER = 'tests/hia_retained_caller_source_fixture.py'
STORE_TEST_ENTRY_READER_PIN = {'bytes': 28203,
    'sha256': 'e11aad0da0aa987fe68c8e8a1c93a336b6ffa66c2c0580c925ca5cf387d42d03'}
COMPONENT_ENTRY = 'tests/hia_component_authoring_history.py'
COMPONENT_ENTRY_CURRENT = {'bytes': 8720,
    'sha256': '50dc9ccf3cfca3f157fa4abdcac099e2b4c3a43879e25319f970d86ebf4d049a'}
COMPONENT_ENTRY_ORIGINAL = {'bytes': 8216,
    'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'}
COMPONENT_ENTRY_READER = 'tools/hia_component_reader_source.py'
COMPONENT_ENTRY_READER_PIN = {'bytes': 8284,
    'sha256': 'e9cc811ee686512920797d2efd718f15a9a552cb59bcda98b183643cfcdc1725'}


def _unified393_sources(history, names):
    """Restore five complete source files solely for the original 131-source reader."""
    selected = set(UNIFIED393_CURRENT).intersection(names)
    if not selected:
        return {}, None
    if selected != set(UNIFIED393_CURRENT):
        raise ValueError('unified original393 source view omitted its complete group')
    physical = {name: history.capture(history.root / name) for name in UNIFIED393_CURRENT}
    actual = {name: pin(raw) for name, raw in physical.items()}
    if actual == UNIFIED393_PRIOR:
        return {}, None
    if actual != UNIFIED393_CURRENT:
        raise ValueError('unified original393 physical source group is mixed or unreviewed')
    frozen = history.capture(history.root / UNIFIED393_FIXTURE)
    if pin(frozen) != UNIFIED393_FIXTURE_PIN:
        raise ValueError('unified original393 complete source relation changed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    fields = {'schema', 'scope', 'source_commits', 'git_sources', 'base_authorities', 'files',
              'original_131_source_domain_count', 'original_test_methods_changed',
              'original_fixed_authorities_changed', 'physical_capture_rewritten',
              'current_product_execution_qualified', 'whole_native_stack_qualified'}
    if (type(value) is not dict or set(value) != fields
            or value['schema'] != 'hepta.hia.retained393-unified-source-relations.v1'
            or value['scope'] != 'EXPLICIT_ORIGINAL393_SOURCE_DATA_ONLY'
            or value['source_commits'] != UNIFIED393_COMMITS
            or value['git_sources'] != UNIFIED393_GIT_SOURCES
            or value['base_authorities'] != UNIFIED393_AUTHORITIES
            or type(value['original_131_source_domain_count']) is not int
            or value['original_131_source_domain_count'] != 131
            or type(value['files']) is not dict or set(value['files']) != set(UNIFIED393_CURRENT)
            or any(value[name] is not False for name in (
                'original_test_methods_changed', 'original_fixed_authorities_changed',
                'physical_capture_rewritten', 'current_product_execution_qualified',
                'whole_native_stack_qualified'))):
        raise ValueError('unified original393 complete source relation scope differs')
    for name, expected in UNIFIED393_AUTHORITIES.items():
        if pin(history.capture(history.root / name)) != expected:
            raise ValueError('unified original393 original authority changed: ' + name)
    from tools import hia_frozen_component_sources as engine
    from tools import hia_native_cold_caller_history as cold
    for module, name in ((engine, ENGINE), (cold, cold.HISTORY_SOURCE)):
        if Path(module.__file__).read_bytes() != history.captures[name]:
            raise ValueError('unified original393 imported another physical reader')
    if (len(cold.KNOWN_CURRENT) != 131
            or {name: cold.KNOWN_CURRENT[name] for name in UNIFIED393_PRIOR} != UNIFIED393_PRIOR):
        raise ValueError('unified original393 lost the complete original 131-source endpoints')
    projected = {}
    for name, raw in physical.items():
        row = value['files'][name]
        if ({'bytes': row['new_bytes'], 'sha256': row['new_sha256']} != UNIFIED393_CURRENT[name]
                or {'bytes': row['old_bytes'], 'sha256': row['old_sha256']} != UNIFIED393_PRIOR[name]):
            raise ValueError('unified original393 whole-file endpoints differ: ' + name)
        projected[name] = engine.history_inverse(raw, row, UNIFIED393_PRIOR[name])
    return projected, {
        'schema': 'hepta.hia.retained393-unified-source-review.v1',
        'scope': 'EXPLICIT_ORIGINAL393_SOURCE_DATA_ONLY',
        'source_commits': dict(UNIFIED393_COMMITS),
        'complete_current_sources': actual,
        'complete_original_sources': {name: pin(raw) for name, raw in projected.items()},
        'complete_original_authorities': {name: pin(history.captures[name])
                                          for name in UNIFIED393_AUTHORITIES},
        'complete_inverse_and_forward_replay_verified': True,
        'original_131_source_domain_count': 131,
        'physical_capture_rewritten': False, 'original_fixed_authorities_changed': False,
        'original_test_methods_changed': False, 'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


def _original_component_entry(history, names, unified_review):
    if COMPONENT_ENTRY not in names:
        return {}, None
    raw = history.capture(history.root / COMPONENT_ENTRY)
    if pin(raw) == COMPONENT_ENTRY_ORIGINAL:
        if unified_review is not None:
            raise ValueError('unified original393 component reader group is mixed')
        return {}, None
    if pin(raw) != COMPONENT_ENTRY_CURRENT or unified_review is None:
        raise ValueError('unified original393 component reader lacks its complete current group')
    reader = history.capture(history.root / COMPONENT_ENTRY_READER)
    if pin(reader) != COMPONENT_ENTRY_READER_PIN:
        raise ValueError('unified original393 component relation reader changed')
    from tools import hia_component_reader_source as relation
    if Path(relation.__file__).read_bytes() != reader:
        raise ValueError('unified original393 imported another component relation reader')
    original, held = relation.prepare(history.root, raw, take=history.capture)
    if pin(original) != COMPONENT_ENTRY_ORIGINAL:
        raise ValueError('unified original393 component reader predecessor differs')
    guard = (held.root, held.take, held.scope, held.sealed, held.review_raw)
    review = {
        'scope': 'EXPLICIT_ORIGINAL393_COMPONENT_READER_VIEW',
        'comparison_admission': held.review,
        'physical_current_reader': pin(raw), 'historical_view_reader': pin(original),
        'historical_view_contains_original_executing_reader': True,
        'physical_capture_rewritten': False, 'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }
    return {COMPONENT_ENTRY: original}, (held, guard, review)


def _store_test_entry_source(history, names):
    if STORE_TEST_ENTRY not in names:
        return {}, None
    raw = history.capture(history.root / STORE_TEST_ENTRY)
    if pin(raw) == STORE_TEST_ENTRY_ORIGINAL:
        return {}, None
    if pin(raw) != STORE_TEST_ENTRY_CURRENT:
        raise ValueError('retained Store test entry complete source is unreviewed')
    reader = history.capture(history.root / STORE_TEST_ENTRY_READER)
    if pin(reader) != STORE_TEST_ENTRY_READER_PIN:
        raise ValueError('retained Store test entry complete reader changed')
    from tests import hia_retained_caller_source_fixture as retained
    original, held = retained.original_test_source(
        history.root, STORE_TEST_ENTRY, raw, take=history.capture)
    if pin(original) != STORE_TEST_ENTRY_ORIGINAL:
        raise ValueError('retained Store test entry differs from its fixed original')
    return {STORE_TEST_ENTRY: original}, held


def _caller_class_sources(history, names):
    from tests import hia_caller_original_preparation as entry
    entry.verify_executed_source(history.root)
    reader = history.capture(history.root / entry.SOURCE)
    restored, physical = {}, {}
    for name in entry.ENTRIES:
        if name not in names:
            continue
        raw = history.capture(history.root / name)
        physical[name] = pin(raw)
        restored[name] = entry.original_control_source(name, raw)
    return restored, {
        'scope': 'EXPLICIT_ORIGINAL_CALLER_CLASS_SOURCE_DATA_ONLY',
        'reader': {'path': entry.SOURCE, **pin(reader)},
        'physical_current_sources': physical,
        'complete_original_sources': {name: pin(raw) for name, raw in restored.items()},
        'complete_inverse_and_forward_replay_verified': True,
        'original_method_bodies_changed': False,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


@contextmanager
def original_source_view(root, destination, names, *, take=Path.read_bytes,
                         project_registration=False, project_store_sources=False,
                         project_qualifier_caller=False, project_caller_entries=False):
    """Materialize an explicitly selected prior domain and retain actual inputs."""
    if type(project_registration) is not bool:
        raise ValueError('Store registration view must be explicitly boolean')
    if type(project_store_sources) is not bool:
        raise ValueError('retained Store source projection must be explicitly boolean')
    if type(project_qualifier_caller) is not bool:
        raise ValueError('qualifier caller projection must be explicitly boolean')
    if type(project_caller_entries) is not bool:
        raise ValueError('original caller entry projection must be explicitly boolean')
    _, history = prepare(root, take=take, project_reader=True)
    registration_history = None
    if project_registration:
        from tools import hia_store_registration_source_history as registration
        if registration.SOURCE not in names:
            raise ValueError('Store registration view omitted its complete source')
        physical = history.capture(history.root / registration.SOURCE)
        if pin(physical) == registration.CURRENT:
            _, registration_history = registration.prepare(
                history.root, {registration.SOURCE: physical}, take=history.capture)
        elif pin(physical) != registration.PRIOR:
            raise ValueError('Store registration original view is unreviewed')
    from tools import hia_caller_view_source_history as caller_views
    caller_inputs = {name: history.capture(history.root / name)
                     for name in caller_views.CURRENT if name in names}
    _, caller_history = caller_views.prepare(
        history.root, caller_inputs, take=history.capture)
    journal_inputs = {name: history.capture(history.root / name)
                      for name in caller_views.JOURNAL_CURRENT if name in names}
    _, journal_history = caller_views.prepare(
        history.root, journal_inputs, take=history.capture)
    store_sources, store_review = ({}, None)
    store_test_sources, store_test_history = ({}, None)
    unified_sources, unified_review = ({}, None)
    component_sources, component_history = ({}, None)
    if project_store_sources:
        store_sources, store_review = _retained_store_sources(history, names)
        store_test_sources, store_test_history = _store_test_entry_source(history, names)
        unified_sources, unified_review = _unified393_sources(history, names)
        component_sources, component_history = _original_component_entry(history, names, unified_review)
    unified_review_before = json.dumps(unified_review, sort_keys=True)
    component_review = component_history[2] if component_history is not None else None
    component_review_before = json.dumps(component_review, sort_keys=True)
    store_review_before = json.dumps(store_review, sort_keys=True)
    store_test_review = store_test_history.report if store_test_history is not None else None
    store_test_review_before = json.dumps(store_test_review, sort_keys=True)
    qualifier_sources, qualifier_history = ({}, None)
    if project_qualifier_caller:
        qualifier_sources, qualifier_history = _qualifier_caller_sources(history, names)
    qualifier_review = qualifier_history['review'] if qualifier_history is not None else None
    qualifier_review_before = json.dumps(qualifier_review, sort_keys=True)
    class_sources, class_review = ({}, None)
    if project_caller_entries:
        class_sources, class_review = _caller_class_sources(history, names)
    class_review_before = json.dumps(class_review, sort_keys=True)
    destination = Path(destination).absolute()
    destination.mkdir(mode=0o700, exist_ok=False)
    expected = {}
    for name in names:
        if type(name) is not str:
            raise ValueError('original source view has a non-string source name')
        actual = history.capture(history.root / name)
        raw = qualifier_sources.get(name, store_sources.get(name, history.prior_sources.get(name, actual)))
        if registration_history is not None and name == registration.SOURCE:
            raw = registration_history['prior']
        if caller_history is not None and name in caller_views.CURRENT:
            raw = caller_history['prior_take'](history.root / name)
        if journal_history is not None and name in caller_views.JOURNAL_CURRENT:
            raw = journal_history['prior_take'](history.root / name)
        if name in qualifier_sources:
            raw = qualifier_sources[name]
        if name in class_sources:
            if name in qualifier_sources and raw != class_sources[name]:
                raise ValueError('original caller class and qualifier views differ')
            raw = class_sources[name]
        if name in store_test_sources:
            raw = store_test_sources[name]
        if name in unified_sources:
            if name in qualifier_sources and raw != unified_sources[name]:
                raise ValueError('unified original393 and qualifier source views differ')
            raw = unified_sources[name]
        if name in component_sources:
            if name in qualifier_sources and raw != component_sources[name]:
                raise ValueError('unified original393 and qualifier component reader views differ')
            raw = component_sources[name]
        raw = _publication_stream_prior(history, name, raw)
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        mode = history._initial[name][1]
        path.chmod(mode)
        expected[name] = (raw, mode)
    verify_unchanged(history)
    caller_views.verify_unchanged(caller_history)
    caller_views.verify_unchanged(journal_history)
    _publication_stream_terminal(history)
    record = history.review()
    record['caller_source_view_history'] = (caller_history['review'] if caller_history is not None else None)
    record['journal_caller_source_history'] = (journal_history['review'] if journal_history is not None else None)
    record['retained_store_source_history'] = store_review
    record['retained_store_test_entry_source_history'] = store_test_review
    record['retained_unified393_source_history'] = unified_review
    record['retained_original_component_reader_history'] = component_review
    record['caller_qualifier_source_history'] = qualifier_review
    record['original_caller_class_source_history'] = class_review
    record['historical_view'] = str(destination)
    record['store_registration_source_history'] = (
        registration_history['review'] if registration_history is not None else None)
    record['historical_sources'] = {n: {**pin(raw), 'mode': mode}
                                   for n, (raw, mode) in expected.items()}
    record['terminal_reread_identical'] = False
    try:
        yield destination, record, history
    finally:
        caller_views.verify_unchanged(caller_history)
        caller_views.verify_unchanged(journal_history)
        if registration_history is not None:
            registration.verify_unchanged(registration_history)
        if qualifier_history is not None:
            from tools import hia_native_cold_caller_history as cold
            cold.verify_unchanged(qualifier_history)
        verify_unchanged(history)
        if store_test_history is not None:
            from tests import hia_retained_caller_source_fixture as retained
            retained.verify_test_source(store_test_history)
            if (history.prior_sources != history._prior
                    or history.captures != {name: row[0] for name, row in history._initial.items()}):
                raise ValueError('retained Store entry changed the outer physical capture')
            # The narrow reader has now finished its own callbacks. Reread
            # every outer input so its final callback cannot alter an earlier
            # production source outside the reader's four-input relation.
        if component_history is not None:
            from tools import hia_component_reader_source as relation
            held, guard, _ = component_history
            relation.verify_unchanged(held)
            if ((held.root, held.take, held.scope, held.sealed, held.review_raw) != guard
                    or (tuple(sorted(held.captured.items())), tuple(sorted(held.loaded.items()))) != guard[3]):
                raise ValueError('unified original393 component custody changed after callbacks')
        if store_test_history is not None or unified_review is not None or component_history is not None:
            _terminal_physical(history)
        if json.dumps(record.get('retained_original_component_reader_history'), sort_keys=True) != component_review_before:
            raise ValueError('unified original393 component reader review changed')
        if json.dumps(record.get('retained_unified393_source_history'), sort_keys=True) != unified_review_before:
            raise ValueError('unified original393 source review changed')
        if json.dumps(record.get('retained_store_test_entry_source_history'), sort_keys=True) != store_test_review_before:
            raise ValueError('retained Store test entry source review changed')
        if class_review is not None:
            from tests import hia_caller_original_preparation as entry
            entry.verify_executed_source(history.root)
            if json.dumps(record.get('original_caller_class_source_history'), sort_keys=True) != class_review_before:
                raise ValueError('original caller class source review changed')
            # All callbacks have finished; retain complete current physical
            # bytes independently of the separately materialized old files.
            for name, expected_source in history._initial.items():
                if entry._physical(history.root, name) != expected_source:
                    raise ValueError('original caller class physical source changed at terminal: ' + name)
        if json.dumps(record.get('caller_qualifier_source_history'), sort_keys=True) != qualifier_review_before:
            raise ValueError('qualifier caller source review changed during its fixed controls')
        if json.dumps(record.get('retained_store_source_history'), sort_keys=True) != store_review_before:
            raise ValueError('retained Store source review changed during its fixed controls')
        for name, (raw, mode) in expected.items():
            path = destination / name
            if (not stat.S_ISREG(path.lstat().st_mode) or path.is_symlink()
                    or path.stat().st_nlink != 1 or path.read_bytes() != raw
                    or stat.S_IMODE(path.stat().st_mode) != mode):
                raise ValueError('original source view changed during its fixed controls: ' + name)
        _publication_stream_terminal(history)
        record['actual_after'] = history.review()['complete_physical_sources']
        if store_review is not None:
            store_review['terminal_reread_identical'] = True
        record['terminal_reread_identical'] = True
