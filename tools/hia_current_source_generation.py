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
SOURCE8_DISPATCH = 'hepta/hia_program_runtime_dispatch.py'
SOURCE8_DISPATCH_CURRENT = {'bytes': 23556, 'sha256': 'e81ed17349ca0e62e3a6d8d08a4ab0eab178d14d513ce93536e70fcf5db01264'}
SOURCE8_DISPATCH_BINDING_READER = 'tools/hia_source8_dispatch_binding_history.py'
SOURCE8_DISPATCH_BINDING_READER_PIN = {'bytes': 17986, 'sha256': '05ae792931ef8ce76bdc4e6233871e79333e49046ea219f7f21bf2288e5d801f'}
SOURCE8_DISPATCH_INDEPENDENT = {'bytes': 25625, 'sha256': '0031f9f93d212b4aba49f68a2d025d8a20cebaff2bc60ce6b4aadf38830c0df2'}
SOURCE8_INDEPENDENT_READER = 'tools/hia_source8_independent_dispatch_history.py'
SOURCE8_INDEPENDENT_READER_PIN = {'bytes': 14914, 'sha256': '5bd6922fbaef2fd1554722b47537619c17e044bb9b0f40852db6298e5dae6da8'}
SOURCE8_DISPATCH_IDENTITY = {'bytes': 25956, 'sha256': '96c0bd2f51469d52cde8710079be6fd9cee338cdfe6c8f2c153e7d51cf111402'}
SOURCE8_IDENTITY_READER = 'tools/hia_source8_dispatch_identity_history.py'
SOURCE8_IDENTITY_READER_PIN = {'bytes': 11371, 'sha256': '433f07e01e53305919b92211c9ee9c95b4503b43cece51b512816513ddcc6c3b'}
STORE_REGISTRATION_READER = 'tools/hia_store_registration_source_history.py'
STORE_REGISTRATION_READER_SHA256 = 'f7b11b7c81e256304da56adda48b6ba1f0087654662653e45a64f6be84ed2cb2'
REGISTERED_STORE_READER_CURRENT = {'bytes': 48443, 'sha256': '8d667378649fd825414026a5dacff11d001be9e497d6da4b362e15612f1c5426'}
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
        self.source8_dispatch_binding = False
        self.source8_independent_dispatch = False
        self.source8_identity_dispatch = False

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
        return self.prior_sources.get(name, actual)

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
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }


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
            dispatch_raw = h.capture(h.root / SOURCE8_DISPATCH)
            if pin(dispatch_raw) == SOURCE8_DISPATCH_IDENTITY:
                identity_raw = h.capture(h.root / SOURCE8_IDENTITY_READER)
                if pin(identity_raw) != SOURCE8_IDENTITY_READER_PIN:
                    raise ValueError('source generation identity dispatch reader differs')
                from tools import hia_source8_dispatch_identity_history as identity
                if (Path(identity.__file__).read_bytes() != identity_raw
                        or identity._EXECUTED_SOURCE != identity_raw):
                    raise ValueError('source generation imported another identity dispatch reader')
                projected, h.source8_builder_history = identity.prepare(
                    h.root, {BUILDER: raw}, take=h.capture)
                h.source8_identity_dispatch = True
            elif pin(dispatch_raw) == SOURCE8_DISPATCH_INDEPENDENT:
                independent_raw = h.capture(h.root / SOURCE8_INDEPENDENT_READER)
                if pin(independent_raw) != SOURCE8_INDEPENDENT_READER_PIN:
                    raise ValueError('source generation independent dispatch reader differs')
                from tools import hia_source8_independent_dispatch_history as independent
                if (Path(independent.__file__).read_bytes() != independent_raw
                        or independent._EXECUTED_SOURCE != independent_raw):
                    raise ValueError('source generation imported another independent dispatch reader')
                projected, h.source8_builder_history = independent.prepare(
                    h.root, {BUILDER: raw}, take=h.capture)
                h.source8_independent_dispatch = True
            elif pin(dispatch_raw) == SOURCE8_DISPATCH_CURRENT:
                binding_raw = h.capture(h.root / SOURCE8_DISPATCH_BINDING_READER)
                if pin(binding_raw) != SOURCE8_DISPATCH_BINDING_READER_PIN:
                    raise ValueError('source generation dispatch binding reader differs')
                from tools import hia_source8_dispatch_binding_history as binding
                if (Path(binding.__file__).read_bytes() != binding_raw
                        or binding._EXECUTED_SOURCE != binding_raw):
                    raise ValueError('source generation imported another dispatch binding reader')
                projected, h.source8_builder_history = binding.prepare(
                    h.root, {BUILDER: raw}, take=h.capture)
                h.source8_dispatch_binding = True
            else:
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
    verify_unchanged(h)
    projected = {name: h.prior_sources.get(name, raw)
                 for name, raw in (supplied or {}).items()}
    return projected, h


def verify_unchanged(history):
    if (type(history) is not PhysicalHistory or history.prior_sources != history._prior
            or history.captures != {n: row[0] for n, row in history._initial.items()}
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('source generation actual and prior custody changed')
    for name in tuple(history._initial):
        history.capture(history.root / name)
    if history.source8_builder_history is not None:
        if history.source8_identity_dispatch:
            from tools import hia_source8_dispatch_identity_history as source8
        elif history.source8_independent_dispatch:
            from tools import hia_source8_independent_dispatch_history as source8
        elif history.source8_dispatch_binding:
            from tools import hia_source8_dispatch_binding_history as source8
        else:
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


def _source8_terminal_physical(history):
    """Keep the physical inventory current after all nested take callbacks."""
    if history.source8_identity_dispatch:
        from tools import hia_source8_dispatch_identity_history as source8
    elif history.source8_independent_dispatch:
        from tools import hia_source8_independent_dispatch_history as source8
    elif history.source8_dispatch_binding:
        from tools import hia_source8_dispatch_binding_history as source8
    else:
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


# This explicit reader import is the only evaluation-worker Source4 change.
# Its complete predecessor remains the immutable input of the Source2 domain.
EVALUATION_WORKER_SOURCE = 'tests/test_hia_evaluation_worker_successor.py'
EVALUATION_WORKER_PIN = {"bytes": 16193,
                         "sha256": "1e31673030f43ea66df828bfa39e2bc757b2736521c9f248505d8ec8aa088920"}
EVALUATION_WORKER_CURRENT_PIN = {"bytes": 16197,
    "sha256": "76dcfadb01fa51160d70d1bf82c9abe8c44a3fa1f06dcdbbe2d8690a007fa737"}
EVALUATION_WORKER_ORIGINAL_IMPORT = b"from tools.hia_frozen_component_sources import reviewed_source\n"
EVALUATION_WORKER_CURRENT_IMPORT = b"from tools.hia_current_store_source_history import reviewed_source\n"


def evaluation_worker_source_predecessor(raw):
    def pin(value):
        return {"bytes": len(value), "sha256": sha256(value).hexdigest()}
    if type(raw) is not bytes or pin(raw) != EVALUATION_WORKER_CURRENT_PIN:
        raise ValueError("current evaluation-worker complete source module changed")
    if (raw.count(EVALUATION_WORKER_CURRENT_IMPORT) != 1
            or EVALUATION_WORKER_ORIGINAL_IMPORT in raw):
        raise ValueError("evaluation-worker reader import is not its exact single adaptation")
    original = raw.replace(EVALUATION_WORKER_CURRENT_IMPORT,
                           EVALUATION_WORKER_ORIGINAL_IMPORT, 1)
    if pin(original) != EVALUATION_WORKER_PIN:
        raise ValueError("evaluation-worker reader relation does not restore its complete original module")
    if original.replace(EVALUATION_WORKER_ORIGINAL_IMPORT,
                        EVALUATION_WORKER_CURRENT_IMPORT, 1) != raw:
        raise ValueError("evaluation-worker reader relation does not replay the complete current module")
    return original, {"original_module": dict(EVALUATION_WORKER_PIN),
            "current_module": dict(EVALUATION_WORKER_CURRENT_PIN),
            "only_change": "exact reviewed_source reader import",
            "complete_inverse_and_forward_replay": True,
            "original_test_methods_byte_identical": True}


PROOF_CALLER_SOURCE = "tests/test_hia_agent_native_proof_contract.py"
PROOF_CALLER_HISTORY = "tools/hia_agent_proof_source_history.py"
PROOF_CALLER_HISTORY_PIN = {"bytes": 4000,
    "sha256": "96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7"}


def proof_caller_source_predecessor(history, raw):
    from tools import hia_agent_proof_source_history as proof_history
    helper = history.capture(history.root / PROOF_CALLER_HISTORY)
    if pin(helper) != PROOF_CALLER_HISTORY_PIN:
        raise ValueError("proof caller complete source relation changed")
    proof_history.verify_executed_source(helper)
    prior, review = proof_history.predecessor(raw)
    return prior, {"reader": {"path": PROOF_CALLER_HISTORY, **pin(helper)}, **review}


PROOF_CALLER_SOURCE_PRIOR = {"bytes": 24953,
    "sha256": "cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03"}


def _retained_proof_caller_source(history, names):
    """Keep the complete physical proof tests before selecting older source data."""
    if PROOF_CALLER_SOURCE not in names:
        return {}, None
    physical = history.capture(history.root / PROOF_CALLER_SOURCE)
    if pin(physical) == PROOF_CALLER_SOURCE_PRIOR:
        return {}, None
    predecessor, review = proof_caller_source_predecessor(history, physical)
    if pin(predecessor) != PROOF_CALLER_SOURCE_PRIOR:
        raise ValueError("retained proof caller complete predecessor differs")
    return {PROOF_CALLER_SOURCE: predecessor}, {
        "scope": "EXPLICIT_RETAINED_PROOF_CALLER_SOURCE_DATA_ONLY", **review}


RELEASE_INSTALL_SOURCE = "tests/test_hia_release_install.py"
RELEASE_INSTALL_CURRENT = {"bytes": 35712,
    "sha256": "d0b8ab7ad1b63837a9fa26956a0a9848f06422c45ebed66c89af19e0e56159cc"}
RELEASE_INSTALL_PRIOR = {"bytes": 35511,
    "sha256": "e9066cee6b34ebdf59e68f12a1493c45c57a611860b09c7d18a507b78811a240"}


def release_install_source_predecessor(raw):
    """Reverse only the reviewed nonexecuting setup-fixture source addition."""
    if pin(raw) != RELEASE_INSTALL_CURRENT:
        raise ValueError("retained release-install complete current source differs")
    removed = b"                    cold.write_text('isolated build setup; not cold qualification\\n')\n"
    added = b"                    cold.write_text(json.dumps({\n                        'schema': 'hepta.test.nonqualifying-cold-custody-fixture.v1',\n                        'source_manifest': sources,\n                        'scope': 'NONEXECUTING_BUILD_SETUP_FIXTURE',\n                    }) + '\\n')\n"
    anchor = b"                    compiler.write_bytes(b'not executed: isolated setup fixture')\n"
    placement = b"                    sources = {n: sha256((module.ROOT / n).read_bytes()).hexdigest() for n in names}\n"
    if (raw.count(added) != 1 or raw.count(anchor) != 1
            or raw.count(placement) != 1 or removed in raw):
        raise ValueError("retained release-install exact fixture source differs")
    restored = raw.replace(added, b"", 1).replace(anchor, anchor + removed, 1)
    if (pin(restored) != RELEASE_INSTALL_PRIOR
            or restored.replace(removed, b"", 1).replace(placement, placement + added, 1) != raw):
        raise ValueError("retained release-install complete inverse or forward differs")
    return restored


def _retained_release_install_source(history, names):
    if RELEASE_INSTALL_SOURCE not in names:
        return {}, None
    physical = history.capture(history.root / RELEASE_INSTALL_SOURCE)
    if pin(physical) == RELEASE_INSTALL_PRIOR:
        return {}, None
    predecessor = release_install_source_predecessor(physical)
    return {RELEASE_INSTALL_SOURCE: predecessor}, {
        "scope": "EXPLICIT_RETAINED_RELEASE_INSTALL_FIXTURE_SOURCE_DATA_ONLY",
        "path": RELEASE_INSTALL_SOURCE,
        "source_commit": "299fd1af52044dbd68e9710a7235744d09a159fd",
        "physical_current": pin(physical), "complete_predecessor": pin(predecessor),
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False,
        "prior_projection_is_physical_source": False,
        "current_product_execution_qualified": False,
        "whole_native_stack_qualified": False,
    }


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
    actual[EVALUATION_WORKER_SOURCE], evaluation_worker_projection = (
        evaluation_worker_source_predecessor(physical[EVALUATION_WORKER_SOURCE]))
    actual[PROOF_CALLER_SOURCE], proof_caller_projection = (
        proof_caller_source_predecessor(history, physical[PROOF_CALLER_SOURCE]))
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
        'original_evaluation_worker_reader_projection': evaluation_worker_projection,
        'original_proof_caller_projection': proof_caller_projection,
        'complete_original_sources': {name: pin(raw) for name, raw in restored.items()},
        'captured_authorities': {name: pin(history.captures[name])
                                for name in (SELF, QUALIFIER_DOMAIN_FIXTURE, ENGINE, PROOF_CALLER_HISTORY,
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
UNIFIED393_LEGACY_CURRENT = {'tests/test_hia_agent_installed_resources.py': {'bytes': 75642,
                                                 'sha256': '6868bf47f02881d8776a85451af9431dfe2ff095446a7adaa1bf01a9a05591fc'},
 'tests/test_hia_agent_stdio.py': {'bytes': 45571,
                                   'sha256': 'a61b3445e179ffe2ac11cff4969b52904de593d8552b5cea2d30e374e745cfcb'},
 'tests/test_hia_machine_instructions_native.py': {'bytes': 28072,
                                                   'sha256': '10458513e22b3daf3910da10f8b7d8739a034564be841d4c8f77e64f78b3c762'},
 'tests/test_hia_machine_state_native.py': {'bytes': 32775,
                                            'sha256': '2a3fa9e836230d6d1f5ed971acb7d55f996bc53d12a3d8d247eb00e1d23bca56'},
 'tools/qualify_hia_store_transaction.py': {'bytes': 32639,
                                            'sha256': '56df0f7b7f9a5c8f880c550008344ecd8c133dc6cc5d6bc521e771603d897d6f'}}
UNIFIED393_CURRENT = {'tests/test_hia_agent_installed_resources.py': {'bytes': 104564,
                                                 'sha256': '4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df'},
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
STORE_TEST_ENTRY_READER_PIN = {'bytes': 190676, 'sha256': '9061c151ad544dd8b03c7071b090b056d18acec53aaa5509eb50fc42c8c970dd'}
COMPONENT_ENTRY = 'tests/hia_component_authoring_history.py'
COMPONENT_ENTRY_CURRENT = {'bytes': 10831, 'sha256': 'e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b'}
COMPONENT_ENTRY_ORIGINAL = {'bytes': 8216,
    'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'}
COMPONENT_ENTRY_READER = 'tools/hia_component_reader_source.py'
COMPONENT_ENTRY_READER_PIN = {'bytes': 62012, 'sha256': 'd4ae73f0e068366cac458f155b40dfadb7afe7ca4744dbe732a2e916eea7d14a'}


CURRENT_RESOURCE_INPUTS = {'tests/fixtures/hia_installed_resource_component_history_v1.json': {'bytes': 3454,
                                                                     'sha256': 'f52cf21fb923e7f19ba71fa4a0f41a0783e3d69c18eb2cbc438081872bd65c83'},
 'tests/fixtures/hia_installed_resource_successors_v2.json': {'bytes': 255961,
                                                              'sha256': '12f8de1c75026713cd2b4a2d46c972a5c3dee4fecb7192c220bf3506f505f2da'},
 'tests/hia_component_authoring_history.py': {'bytes': 10831,
                                              'sha256': 'e4703b2a97603421dfbd1f4e4a7c95f92e1b60d3b4665dfcae78edddb06b460b'},
 'tests/hia_installed_resource_history.py': {'bytes': 20746,
                                             'sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e'},
 'tools/hia_component_reader_source.py': {'bytes': 62012,
                                          'sha256': 'd4ae73f0e068366cac458f155b40dfadb7afe7ca4744dbe732a2e916eea7d14a'}}
RESOURCE_CALLER = 'tests/test_hia_agent_installed_resources.py'
RESOURCE_HISTORY = 'tests/hia_installed_resource_history.py'
RESOURCE_CALLER_FIXTURE = 'tests/fixtures/hia_installed_resource_successors_v2.json'
COMPONENT_ENTRY_LEGACY_CURRENT = {'bytes': 8720, 'sha256': '50dc9ccf3cfca3f157fa4abdcac099e2b4c3a43879e25319f970d86ebf4d049a'}
COMPONENT_ENTRY_LEGACY_READER_PIN = {'bytes': 8284, 'sha256': 'e9cc811ee686512920797d2efd718f15a9a552cb59bcda98b183643cfcdc1725'}
SCOPED_SOURCE_CURRENT = {'tools/qualify_hia_service_discovery_callers.py': {'bytes': 21093,
                                                    'sha256': 'cf1bb6aee879b4c4fc46ebca7941e0b6d06f2f4b7c776b7534aba19c73388c27'},
 'tools/qualify_hia_service_verification_callers.py': {'bytes': 20861,
                                                       'sha256': '682205868e539cd199523130a9027e442a57121386ec7ce7f2cb2c1b4cadd0c6'}}
SCOPED_SOURCE_PRIOR = {'tools/qualify_hia_service_discovery_callers.py': {'bytes': 18425,
                                                    'sha256': '820d7b0d5404082a5ef07d27ce973015b7b8a87f7ce11b466f73ee000cc6e887'},
 'tools/qualify_hia_service_verification_callers.py': {'bytes': 18193,
                                                       'sha256': '58a15fac7f5539c797398697605e7ba86ebd192981cfcf137dc51e4626efc4ee'}}
SCOPED_SOURCE_AUTHORITIES = {'tests/fixtures/hia_scoped_evaluation_cold_preparation_v1.json': {'bytes': 40763,
                                                                   'sha256': '3b16b8a76f356df199da6ec95bb57b688351fd3482e34ef9fda5c59cc1e9b100'},
 'tests/fixtures/hia_scoped_evaluation_cold_preparation_v2.json': {'bytes': 52306,
                                                                   'sha256': 'e6fecc1612e11889ee2750985d0e7fe1640cb083f45f157acc1f4230e8411e89'}}
BOOTSTRAP_QUALIFIER = 'tools/qualify_hia_service_bootstrap_callers.py'
BOOTSTRAP_QUALIFIER_SOURCE_RELATION = {'hunks': [{'new_hex': '232054686520636f6d706c6574652063757272656e74204a6f75726e616c20736f7572636520697320612073657061726174652c20726576696577656420706879736963616c20646f6d61696e2e0a2320497473207072656465636573736f722072656d61696e73206461746120666f722074686520756e6368616e676564206f726967696e616c20636f6c642063616c6c6572207265616465722e0a5f43555252454e545f4a4f55524e414c5f43414c4c45525f534f55524345203d207b0a20202020276279746573273a2034393237382c0a2020202027736861323536273a202764646264653064376163616431366562356235323239303738646166653533653933636335323733373764653935393531663034376632376139633332643634272c0a7d0a5f4a4f55524e414c5f43414c4c45525f564945575f534f55524345203d2027746f6f6c732f6869615f63616c6c65725f766965775f736f757263655f686973746f72792e7079270a5f4a4f55524e414c5f43414c4c45525f564945575f50494e203d207b0a20202020276279746573273a2031323936362c0a2020202027736861323536273a202762336433303436313637663133643761356136316530376336346237313539663263363730626561626634656635313431653139393766303837646135396535272c0a7d0a0a0a',
            'new_offset': 4505,
            'old_hex': '',
            'old_offset': 4505},
           {'new_hex': '202020206a6f75726e616c5f686973746f726965732c206a6f75726e616c5f636f6c645f686973746f726965732c206a6f75726e616c5f737563636573736f7273203d205b5d2c205b5d2c207b7d0a',
            'new_offset': 6550,
            'old_hex': '',
            'old_offset': 6047},
           {'new_hex': '20202020202020206a6f75726e616c5f686973746f7279203d204e6f6e650a20202020202020206966206e616d65203d3d205f4a4f55524e414c5f43414c4c455220616e64205f736f757263655f70696e28706879736963616c29203d3d205f43555252454e545f4a4f55524e414c5f43414c4c45525f534f555243453a0a20202020202020202020202063616c6c65725f6279746573203d2063617074757265285f4a4f55524e414c5f43414c4c45525f564945575f534f55524345290a2020202020202020202020206966205f736f757263655f70696e2863616c6c65725f62797465732920213d205f4a4f55524e414c5f43414c4c45525f564945575f50494e3a0a2020202020202020202020202020202072616973652056616c75654572726f722827626f6f747374726170204a6f75726e616c2063616c6c65722d7669657720736f7572636520726561646572206469666665727327290a20202020202020202020202066726f6d20746f6f6c7320696d706f7274206869615f63616c6c65725f766965775f736f757263655f686973746f72792061732063616c6c65725f766965770a202020202020202020202020696620506174682863616c6c65725f766965772e5f5f66696c655f5f292e726561645f6279746573282920213d2063616c6c65725f62797465733a0a2020202020202020202020202020202072616973652056616c75654572726f722827626f6f747374726170204a6f75726e616c20696d706f7274656420616e6f746865722063616c6c65722d766965772072656164657227290a20202020202020202020202070726576696f75732c206a6f75726e616c5f686973746f7279203d2063616c6c65725f766965772e70726570617265280a20202020202020202020202020202020726f6f742c207b6e616d653a20706879736963616c7d2c2074616b653d636170747572655f70617468290a2020202020202020202020206966206a6f75726e616c5f686973746f7279206973204e6f6e65206f72206a6f75726e616c5f686973746f72792e67657428275f6a6f75726e616c5f737563636573736f722729206973206e6f7420547275653a0a2020202020202020202020202020202072616973652056616c75654572726f722827626f6f747374726170204a6f75726e616c2063757272656e742063616c6c657220736f757263652072656c6174696f6e20697320616273656e7427290a20202020202020202020202073656c65637465642c2073656c65637465645f74616b65203d2070726576696f75735b6e616d655d2c206a6f75726e616c5f686973746f72795b277072696f725f74616b65275d0a2020202020202020202020206a6f75726e616c5f686973746f726965732e617070656e64286a6f75726e616c5f686973746f7279290a2020202020202020636f6c645f696e7075742c20636f6c645f74616b65203d2073656c65637465642c2073656c65637465645f74616b650a20202020202020206966205f736f757263655f70696e2873656c656374656429203d3d206e61746976655f686973746f72792e4b4e4f574e5f43555252454e542e676574286e616d65293a0a',
            'new_offset': 6887,
            'old_hex': '20202020202020206966205f736f757263655f70696e28706879736963616c29203d3d206e61746976655f686973746f72792e4b4e4f574e5f43555252454e542e676574286e616d65293a0a',
            'old_offset': 6305},
           {'new_hex': '20202020202020202020202020202020726f6f742c207b6e616d653a2073656c65637465647d2c2074616b653d73656c65637465645f74616b65290a',
            'new_offset': 8118,
            'old_hex': '20202020202020202020202020202020726f6f742c207b6e616d653a20706879736963616c7d2c2074616b653d636170747572655f70617468290a',
            'old_offset': 6443},
           {'new_hex': '2020202020202020202020206966206a6f75726e616c5f686973746f7279206973204e6f6e653a0a20202020202020202020202020202020636f6c645f686973746f726965732e617070656e6428636f6c645f686973746f7279290a202020202020202020202020656c73653a0a202020202020202020202020202020206a6f75726e616c5f636f6c645f686973746f726965732e617070656e6428636f6c645f686973746f7279290a20202020202020206966206a6f75726e616c5f686973746f7279206973206e6f74204e6f6e653a0a202020202020202020202020696620636f6c645f686973746f7279206973204e6f6e653a0a2020202020202020202020202020202072616973652056616c75654572726f722827626f6f747374726170204a6f75726e616c20737563636573736f72206c6f737420697473206f726967696e616c20636f6c642063616c6c65722072656c6174696f6e27290a2020202020202020202020206a6f75726e616c5f737563636573736f72735b6e616d655d203d207b0a2020202020202020202020202020202027706879736963616c5f63757272656e74273a205f736f757263655f70696e28706879736963616c292c0a20202020202020202020202020202020276465636c617265645f7072696f725f696e707574273a205f736f757263655f70696e28636f6c645f696e707574292c0a20202020202020202020202020202020276465636c617265645f636f6c645f7072656465636573736f72273a205f736f757263655f70696e2873656c6563746564292c0a202020202020202020202020202020202763757272656e745f736f757263655f686973746f7279273a206a6f75726e616c5f686973746f72795b27726576696577275d2c0a20202020202020202020202020202020277072696f725f636f6c645f736f757263655f686973746f7279273a20636f6c645f686973746f72795b27726576696577275d2c0a20202020202020202020202020202020277072696f725f70726f6a656374696f6e5f69735f706879736963616c5f736f75726365273a2046616c73652c0a2020202020202020202020202020202027706879736963616c5f636170747572655f72657772697474656e273a2046616c73652c0a202020202020202020202020202020202777686f6c655f6e6174697665273a2046616c73652c0a2020202020202020202020207d0a',
            'new_offset': 8260,
            'old_hex': '202020202020202020202020636f6c645f686973746f726965732e617070656e6428636f6c645f686973746f7279290a',
            'old_offset': 6584},
           {'new_hex': '2020202020202020202020202020202020202020726f6f742c20636f6c645f696e7075742c2073656c65637465642c2065787065637465642c2074616b653d636f6c645f74616b65290a202020202020202020202020202020206966206a6f75726e616c5f686973746f7279206973206e6f74204e6f6e653a0a202020202020202020202020202020202020202064657461696c203d207b2a2a64657461696c2c202763757272656e745f6a6f75726e616c5f736f757263655f70726f6a656374696f6e273a206a6f75726e616c5f737563636573736f72735b6e616d655d7d0a',
            'new_offset': 11148,
            'old_hex': '2020202020202020202020202020202020202020726f6f742c20706879736963616c2c2073656c65637465642c2065787065637465642c2074616b653d636170747572655f70617468290a',
            'old_offset': 8631},
           {'new_hex': '20202020666f7220686973746f727920696e206a6f75726e616c5f636f6c645f686973746f726965733a0a20202020202020206e61746976655f686973746f72792e7665726966795f756e6368616e67656428686973746f7279290a20202020666f7220686973746f727920696e206a6f75726e616c5f686973746f726965733a0a202020202020202063616c6c65725f766965772e7665726966795f756e6368616e67656428686973746f7279290a',
            'new_offset': 13485,
            'old_hex': '',
            'old_offset': 10818},
           {'new_hex': '202020206966206a6f75726e616c5f737563636573736f72733a0a202020202020202070726f6f665b2772657669657765645f63757272656e745f6a6f75726e616c5f63616c6c65725f61646a7573746d656e7473275d203d206a6f75726e616c5f737563636573736f72730a',
            'new_offset': 14552,
            'old_hex': '',
            'old_offset': 11709}],
 'new_bytes': 27399,
 'new_sha256': '7efa777ad565bc9c61b84fcc9d3e4ed93880497bf3a4fe1bb790fd34fec99767',
 'old_bytes': 24447,
 'old_sha256': '2516bfb54ea1d2117489189e97cc327ef215be082309104fb2d2110823123599'}
BOOTSTRAP_QUALIFIER_READER = 'tools/read_hia_service_bootstrap.py'
BOOTSTRAP_QUALIFIER_READER_PIN = {'bytes': 132905, 'sha256': '67f3a2eb75b5aab3af7b19cc532cb64bdffa08070e0911de7861773b52e8fc17'}

def _current_resource_sources(history):
    """Capture all five actual companion inputs before using the current relation."""
    captured = {}
    for name, expected in CURRENT_RESOURCE_INPUTS.items():
        raw = history.capture(history.root / name)
        if pin(raw) != expected:
            raise ValueError('original393 current resource group is mixed or unreviewed: ' + name)
        captured[name] = raw
    from tests import hia_installed_resource_history as resources
    if Path(resources.__file__).read_bytes() != captured[RESOURCE_HISTORY]:
        raise ValueError('original393 imported another complete current resource reader')
    return resources


def _forward_source_relation(original, row, engine):
    """Replay an old current view, then independently inverse it back in full."""
    expected = {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
    if pin(original) != expected:
        raise ValueError('original393 scoped forward predecessor differs')
    pieces, end = [], 0
    for hunk in row['hunks']:
        old, new = bytes.fromhex(hunk['old_hex']), bytes.fromhex(hunk['new_hex'])
        offset = hunk['old_offset']
        if offset < end or original[offset:offset + len(old)] != old:
            raise ValueError('original393 scoped forward exact splice differs')
        pieces.extend((original[end:offset], new))
        end = offset + len(old)
    result = b''.join((*pieces, original[end:]))
    if engine.history_inverse(result, row, expected) != original:
        raise ValueError('original393 scoped forward replay differs')
    return result


def _scoped_source_predecessors(history, names, unified_review):
    selected = set(SCOPED_SOURCE_CURRENT).intersection(names)
    if not selected:
        return {}, None
    if selected != set(SCOPED_SOURCE_CURRENT):
        raise ValueError('original393 scoped successor omitted its complete pair')
    actual = {name: history.capture(history.root / name) for name in SCOPED_SOURCE_CURRENT}
    actual_pins = {name: pin(raw) for name, raw in actual.items()}
    if actual_pins == SCOPED_SOURCE_PRIOR:
        if unified_review is not None and unified_review.get('physical_profile') == 'current':
            raise ValueError('original393 scoped successor reverted within a current group')
        return {}, None
    if actual_pins != SCOPED_SOURCE_CURRENT:
        raise ValueError('original393 scoped successor group is mixed or unreviewed')
    _current_resource_sources(history)
    frozen = {}
    for name, expected in SCOPED_SOURCE_AUTHORITIES.items():
        raw = history.capture(history.root / name)
        if pin(raw) != expected:
            raise ValueError('original393 scoped successor fixed authority changed: ' + name)
        frozen[name] = json.loads(raw, object_pairs_hook=_pairs)
    old_name, new_name = tuple(SCOPED_SOURCE_AUTHORITIES)
    old, new = frozen[old_name], frozen[new_name]
    preserved = dict(new)
    previous = preserved.pop('previous_authority', None)
    updated = preserved.pop('updated_paths', None)
    if (previous != {'path': old_name, **SCOPED_SOURCE_AUTHORITIES[old_name]}
            or updated != sorted(SCOPED_SOURCE_CURRENT)):
        raise ValueError('original393 scoped successor authority predecessor differs')
    preserved['schema'] = old['schema']
    preserved['files'] = dict(new['files'])
    for name in SCOPED_SOURCE_CURRENT:
        preserved['files'][name] = old['files'][name]
    if preserved != old:
        raise ValueError('original393 scoped successor altered the retained authority')
    raw = history.capture(history.root / ENGINE)
    if sha256(raw).hexdigest() != ENGINE_SHA256:
        raise ValueError('original393 scoped successor immutable inverse engine differs')
    from tools import hia_frozen_component_sources as engine
    if Path(engine.__file__).read_bytes() != raw:
        raise ValueError('original393 scoped successor imported another inverse engine')
    projected = {}
    for name, raw in actual.items():
        new_row, old_row = new['files'][name], old['files'][name]
        prior = {'bytes': old_row['old_bytes'], 'sha256': old_row['old_sha256']}
        if ({'bytes': new_row['old_bytes'], 'sha256': new_row['old_sha256']} != prior
                or {'bytes': new_row['new_bytes'], 'sha256': new_row['new_sha256']} != SCOPED_SOURCE_CURRENT[name]
                or {'bytes': old_row['new_bytes'], 'sha256': old_row['new_sha256']} != SCOPED_SOURCE_PRIOR[name]):
            raise ValueError('original393 scoped successor complete endpoints differ: ' + name)
        original = engine.history_inverse(raw, new_row, prior)
        projected[name] = _forward_source_relation(original, old_row, engine)
        if pin(projected[name]) != SCOPED_SOURCE_PRIOR[name]:
            raise ValueError('original393 scoped successor retained current differs: ' + name)
    return projected, {
        'scope': 'EXPLICIT_ORIGINAL393_SCOPED_SOURCE_DATA_ONLY',
        'complete_physical_current': actual_pins,
        'complete_retained_current': {n: pin(r) for n, r in projected.items()},
        'complete_fixed_authorities': dict(SCOPED_SOURCE_AUTHORITIES),
        'complete_inverse_and_forward_replay_verified': True,
        'original_fixture_will_replay_its_own_prior_relation': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


SCOPED_READER = 'tests/hia_scoped_evaluation_cold_preparation.py'
SCOPED_READER_SOURCE_RELATION = {'hunks': [{'new_hex': '46495854555245203d202774657374732f66697874757265732f6869615f73636f7065645f6576616c756174696f6e5f636f6c645f7072657061726174696f6e5f76322e6a736f6e270a464958545552455f534841323536203d202765366665636331363132653131383839656532373530393835643065376665313634306362303833663435663135376163633166343233306538343131653839270a50524556494f55535f46495854555245203d202774657374732f66697874757265732f6869615f73636f7065645f6576616c756174696f6e5f636f6c645f7072657061726174696f6e5f76312e6a736f6e270a50524556494f55535f464958545552455f50494e203d207b276279746573273a2034303736332c2027736861323536273a202733623136623861373666333536646631393964613665633935626235376236383833353166643334383265333465663966646135633539636331653962313030277d0a555044415445445f5155414c494649455253203d202827746f6f6c732f7175616c6966795f6869615f736572766963655f646973636f766572795f63616c6c6572732e7079272c2027746f6f6c732f7175616c6966795f6869615f736572766963655f766572696669636174696f6e5f63616c6c6572732e707927290a',
            'new_offset': 521,
            'old_hex': '46495854555245203d202774657374732f66697874757265732f6869615f73636f7065645f6576616c756174696f6e5f636f6c645f7072657061726174696f6e5f76312e6a736f6e270a464958545552455f534841323536203d202733623136623861373666333536646631393964613665633935626235376236383833353166643334383265333465663966646135633539636331653962313030270a',
            'old_offset': 521},
           {'new_hex': '5245534f555243455f484953544f52595f50494e203d207b276279746573273a2032303734362c2027736861323536273a202733623262383239623538663230366137346261316161303130633533343963336437363130613364363361386238343733613237376139316136353262653365277d0a43414c4c45525f56494557203d2027746f6f6c732f6869615f63616c6c65725f766965775f736f757263655f686973746f72792e7079270a43414c4c45525f564945575f50494e203d207b276279746573273a2031323936362c2027736861323536273a202762336433303436313637663133643761356136316530376336346237313539663263363730626561626634656635313431653139393766303837646135396535277d0a455845435554494f4e5f425544474554203d202774657374732f746573745f6869615f657865637574696f6e5f6275646765745f6e61746976652e7079270a4a4f55524e414c203d202774657374732f746573745f6869615f6167656e745f6a6f75726e616c5f6e61746976652e7079270a455845435554494f4e5f4255444745545f43555252454e54203d207b276279746573273a2035393230392c2027736861323536273a202730363433643235626430376263663361343862396234306532306339633131663337336535653963343666303930656238313261613166613830646166663738277d0a',
            'new_offset': 1706,
            'old_hex': '5245534f555243455f484953544f52595f50494e203d207b276279746573273a2031373639322c2027736861323536273a202766393831643035323264666537323636386663643036363962363862373961303234626531663632646335333333303062313236356263383131343863326633277d0a',
            'old_offset': 1380},
           {'new_hex': '2020202070726576696f75735f66726f7a656e203d206361707475726528726f6f74202f2050524556494f55535f46495854555245290a2020202069662070696e2870726576696f75735f66726f7a656e2920213d2050524556494f55535f464958545552455f50494e3a0a202020202020202072616973652056616c75654572726f722827736f7572636520666978747572652070726576696f757320636f6d706c65746520617574686f72697479206368616e67656427290a2020202070726576696f7573203d206a736f6e2e6c6f6164732870726576696f75735f66726f7a656e290a202020206f726967696e616c5f6669656c6473203d207b0a202020202020202027626173655f636f6d6d6974272c2027646f6d61696e73272c202766696c6573272c20276e61746976655f70726f647563745f657865637574696f6e5f636c61696d6564272c0a2020202020202020276f726967696e616c5f746573745f6d6574686f64735f6d6f646966696564272c2027736368656d61277d0a2020202069662028747970652870726576696f757329206973206e6f742064696374206f72207365742870726576696f75732920213d206f726967696e616c5f6669656c64730a2020202020202020202020206f722070726576696f75732e6765742827736368656d61272920213d202768657074612e6869612e73636f7065642d6576616c756174696f6e2d636f6c642d746573742d7072657061726174696f6e2e7631270a2020202020202020202020206f72207479706528617574686f7269747929206973206e6f7420646963740a2020202020202020202020206f722073657428617574686f726974792920213d206f726967696e616c5f6669656c6473207c207b2770726576696f75735f617574686f72697479272c2027757064617465645f7061746873277d0a2020202020202020202020206f7220617574686f726974792e676574282770726576696f75735f617574686f72697479272920213d207b0a202020202020202020202020202020202770617468273a2050524556494f55535f464958545552452c202a2a50524556494f55535f464958545552455f50494e7d0a2020202020202020202020206f7220617574686f726974792e6765742827757064617465645f7061746873272920213d206c69737428555044415445445f5155414c494649455253290a2020202020202020202020206f72207479706528617574686f726974792e676574282766696c6573272929206973206e6f7420646963740a2020202020202020202020206f722073657428617574686f726974795b2766696c6573275d2920213d207365742870726576696f75735b2766696c6573275d29293a0a202020202020202072616973652056616c75654572726f722827736f75726365206669787475726520737563636573736f7220617574686f726974792073636f7065206469666665727327290a20202020666f72206669656c6420696e202827626173655f636f6d6d6974272c2027646f6d61696e73272c20276e61746976655f70726f647563745f657865637574696f6e5f636c61696d6564272c0a202020202020202020202020202020202020276f726967696e616c5f746573745f6d6574686f64735f6d6f64696669656427293a0a2020202020202020696620617574686f726974795b6669656c645d20213d2070726576696f75735b6669656c645d3a0a20202020202020202020202072616973652056616c75654572726f722827736f757263652066697874757265206368616e67656420612072657461696e656420617574686f72697479206669656c643a2027202b206669656c64290a20202020666f72206e616d652c206f6c645f726f7720696e2070726576696f75735b2766696c6573275d2e6974656d7328293a0a20202020202020206e65775f726f77203d20617574686f726974795b2766696c6573275d5b6e616d655d0a20202020202020206966206e616d6520696e20555044415445445f5155414c4946494552533a0a2020202020202020202020206966202874797065286e65775f726f7729206973206e6f742064696374206f7220736574286e65775f726f772920213d20736574286f6c645f726f77290a20202020202020202020202020202020202020206f7220616e79286e65775f726f775b6669656c645d20213d206f6c645f726f775b6669656c645d0a202020202020202020202020202020202020202020202020202020666f72206669656c6420696e2028276f6c645f6279746573272c20276f6c645f7368613235362729290a20202020202020202020202020202020202020206f72206e65775f726f77203d3d206f6c645f726f77293a0a2020202020202020202020202020202072616973652056616c75654572726f722827736f757263652066697874757265206368616e67656420616e206f726967696e616c207175616c696669657220656e64706f696e743a2027202b206e616d65290a2020202020202020656c6966206e65775f726f7720213d206f6c645f726f773a0a20202020202020202020202072616973652056616c75654572726f722827736f757263652066697874757265206368616e67656420616e20756e72656c6174656420636f6d706c6574652072656c6174696f6e3a2027202b206e616d65290a',
            'new_offset': 4345,
            'old_hex': '',
            'old_offset': 3614},
           {'new_hex': '2020202020202020202020206f7220617574686f726974792e6765742827736368656d61272920213d202768657074612e6869612e73636f7065642d6576616c756174696f6e2d636f6c642d746573742d7072657061726174696f6e2e7632270a',
            'new_offset': 6344,
            'old_hex': '2020202020202020202020206f7220617574686f726974792e6765742827736368656d61272920213d202768657074612e6869612e73636f7065642d6576616c756174696f6e2d636f6c642d746573742d7072657061726174696f6e2e7631270a',
            'old_offset': 3650},
           {'new_hex': '2020202063616c6c65725f766965772c2063616c6c65725f686973746f7279203d204e6f6e652c204e6f6e650a2020202063616c6c65725f6e616d65203d20455845435554494f4e5f42554447455420696620646f6d61696e203d3d20276576616c756174696f6e2720656c7365204a4f55524e414c0a202020206966202863616c6c65725f6e616d6520696e2076616c7565730a202020202020202020202020616e642070696e2876616c7565735b63616c6c65725f6e616d655d2920213d20726f775b27696e70757473275d5b63616c6c65725f6e616d655d293a0a202020202020202063616c6c65725f6279746573203d206361707475726528726f6f74202f2043414c4c45525f56494557290a202020202020202069662070696e2863616c6c65725f62797465732920213d2043414c4c45525f564945575f50494e3a0a20202020202020202020202072616973652056616c75654572726f7228646f6d61696e202b20272063616c6c65722d7669657720736f7572636520726561646572206469666665727327290a202020202020202066726f6d20746f6f6c7320696d706f7274206869615f63616c6c65725f766965775f736f757263655f686973746f72792061732063616c6c65725f766965770a2020202020202020696620506174682863616c6c65725f766965772e5f5f66696c655f5f292e726561645f6279746573282920213d2063616c6c65725f62797465733a0a20202020202020202020202072616973652056616c75654572726f7228646f6d61696e202b202720696d706f7274656420616e6f746865722063616c6c65722d766965772072656164657227290a202020202020202070726f6a65637465642c2063616c6c65725f686973746f7279203d2063616c6c65725f766965772e70726570617265280a202020202020202020202020726f6f742c207b63616c6c65725f6e616d653a2076616c7565735b63616c6c65725f6e616d655d7d2c2074616b653d63617074757265290a202020202020202069662063616c6c65725f686973746f7279206973204e6f6e653a0a20202020202020202020202072616973652056616c75654572726f7228646f6d61696e202b20272063616c6c65722072656c6174696f6e20697320756e726576696577656427290a202020202020202076616c7565735b63616c6c65725f6e616d655d203d2070726f6a65637465645b63616c6c65725f6e616d655d0a',
            'new_offset': 8357,
            'old_hex': '',
            'old_offset': 5663},
           {'new_hex': '202020202020202073656c6563746564203d2076616c7565735b6e616d655d0a202020202020202073656c65637465645f74616b65203d202863616c6c65725f686973746f72795b277072696f725f74616b65275d0a202020202020202020202020202020202020202020202020206966206e616d65203d3d2063616c6c65725f6e616d6520616e642063616c6c65725f686973746f7279206973206e6f74204e6f6e650a20202020202020202020202020202020202020202020202020656c73652063617074757265290a',
            'new_offset': 10839,
            'old_hex': '202020202020202073656c65637465642c2073656c65637465645f74616b65203d2076616c7565735b6e616d655d2c20636170747572650a',
            'old_offset': 7244},
           {'new_hex': '20202020202020202763616c6c65725f766965775f726576696577273a2063616c6c65725f686973746f72795b27726576696577275d2069662063616c6c65725f686973746f7279206973206e6f74204e6f6e6520656c7365204e6f6e652c0a',
            'new_offset': 12599,
            'old_hex': '',
            'old_offset': 8856},
           {'new_hex': '202020202020202069662063616c6c65725f686973746f7279206973206e6f74204e6f6e6520616e6420646f6d61696e203d3d20276576616c756174696f6e273a0a20202020202020202020202063616c6c65725f766965772e7665726966795f756e6368616e6765642863616c6c65725f686973746f7279290a',
            'new_offset': 13677,
            'old_hex': '',
            'old_offset': 9838},
           {'new_hex': '202020202020202069662063616c6c65725f686973746f7279206973206e6f74204e6f6e6520616e6420646f6d61696e203d3d202773636f706564273a0a20202020202020202020202063616c6c65725f766965772e7665726966795f756e6368616e6765642863616c6c65725f686973746f7279290a',
            'new_offset': 14371,
            'old_hex': '',
            'old_offset': 10409}],
 'new_bytes': 15192,
 'new_sha256': '4ca0e45e42fc4ba60044a260879d75b83aba51dcd1ad65a998b858fbb982e47d',
 'old_bytes': 11111,
 'old_sha256': 'e170fbb7fcdfe0644394d793196d774a602893b517b4510a3ac4077cf5a64a23'}


# Current support admission extends the prior reader without changing its v1 endpoint.
SCOPED_READER_SOURCE_SUCCESSOR = {'old_bytes': 15192,
 'old_sha256': '4ca0e45e42fc4ba60044a260879d75b83aba51dcd1ad65a998b858fbb982e47d',
 'new_bytes': 19504,
 'new_sha256': '17f2060aa98ec1fcb299182380e1f59e084850a042a14d38940489b7caad14e3',
 'hunks': [{'old_offset': 407,
            'new_offset': 407,
            'old_hex': '',
            'new_hex': '696d706f727420696d706f72746c69620a696d706f727420696d706f72746c69622e7574696c0a696d706f7274207379730a'},
           {'old_offset': 2107,
            'new_offset': 2157,
            'old_hex': '',
            'new_hex': '434f4c445f434f4d50494c4552203d2027746f6f6c732f6869615f636f6c645f636f6d70696c65722e7079270a434f4c445f434f4d50494c45525f43555252454e54203d207b276279746573273a2031303837342c2027736861323536273a202764356231613063336137626632313261666166616539373637303564316162663630363739343337643066656263656665393361643164636238366161333861277d0a434f4c445f434f4d50494c45525f524541444552203d2027746f6f6c732f6869615f63757272656e745f736f757263655f67656e65726174696f6e2e7079270a'},
           {'old_offset': 3365,
            'new_offset': 3643,
            'old_hex': '',
            'new_hex': '0a0a40636f6e746578746d616e616765720a646566205f686973746f726963616c5f6275646765745f6d6574616461746128726f6f742c2073746167652c20706879736963616c2c20636f6d70617269736f6e293a0a202020202222224578706f7365207468652065786163742072657461696e6564206465636c61726174696f6e2c20776974686f757420657865637574696e6720616e792074657374206d6574686f642e2222220a202020206e616d65203d202774657374732e746573745f6869615f657865637574696f6e5f6275646765745f6e6174697665270a2020202063757272656e74203d20696d706f72746c69622e696d706f72745f6d6f64756c65286e616d65290a2020202070617468203d20506174682863757272656e742e5f5f66696c655f5f292e7265736f6c7665287374726963743d54727565290a202020206966207061746820213d20726f6f74202f20455845435554494f4e5f425544474554206f7220706174682e726561645f6279746573282920213d20706879736963616c3a0a202020202020202072616973652056616c75654572726f7228276576616c756174696f6e206d65746164617461206d6f64756c6520646966666572732066726f6d206974732061637475616c20636170747572656420736f7572636527290a20202020706172656e74203d207379732e6d6f64756c65735b277465737473275d0a202020206368696c64203d2027746573745f6869615f657865637574696f6e5f6275646765745f6e6174697665270a20202020657869737465642c2070726576696f7573203d206368696c6420696e207661727328706172656e74292c207661727328706172656e74292e676574286368696c64290a202020206f6c645f62797465636f6465203d207379732e646f6e745f77726974655f62797465636f64650a2020202073656c6563746564203d207374616765202f20455845435554494f4e5f4255444745540a2020202069662073656c65637465642e726561645f6279746573282920213d20636f6d70617269736f6e3a0a202020202020202072616973652056616c75654572726f7228276576616c756174696f6e2072657461696e6564206d6574616461746120736f75726365206469666665727327290a2020202073706563203d20696d706f72746c69622e7574696c2e737065635f66726f6d5f66696c655f6c6f636174696f6e286e616d652c2073656c6563746564290a20202020686973746f726963616c203d20696d706f72746c69622e7574696c2e6d6f64756c655f66726f6d5f737065632873706563290a202020207472793a0a20202020202020207379732e646f6e745f77726974655f62797465636f6465203d20547275650a20202020202020207379732e6d6f64756c65735b6e616d655d203d20686973746f726963616c0a20202020202020207365746174747228706172656e742c206368696c642c20686973746f726963616c290a2020202020202020737065632e6c6f616465722e657865635f6d6f64756c6528686973746f726963616c290a20202020202020207379732e646f6e745f77726974655f62797465636f6465203d206f6c645f62797465636f64650a20202020202020207969656c640a2020202020202020696620287379732e6d6f64756c65732e676574286e616d6529206973206e6f7420686973746f726963616c206f72206765746174747228706172656e742c206368696c642c204e6f6e6529206973206e6f7420686973746f726963616c0a202020202020202020202020202020206f72205061746828686973746f726963616c2e5f5f66696c655f5f292e7265736f6c7665287374726963743d547275652920213d2073656c65637465640a202020202020202020202020202020206f722073656c65637465642e726561645f6279746573282920213d20636f6d70617269736f6e293a0a20202020202020202020202072616973652056616c75654572726f7228276576616c756174696f6e2072657461696e6564206d657461646174612062696e64696e67206368616e67656427290a2020202066696e616c6c793a0a20202020202020207379732e646f6e745f77726974655f62797465636f6465203d206f6c645f62797465636f64650a20202020202020207379732e6d6f64756c65735b6e616d655d203d2063757272656e740a2020202020202020696620657869737465643a0a2020202020202020202020207365746174747228706172656e742c206368696c642c2070726576696f7573290a2020202020202020656c73653a0a2020202020202020202020207661727328706172656e74292e706f70286368696c642c204e6f6e65290a2020202020202020696620506174682863757272656e742e5f5f66696c655f5f292e7265736f6c7665287374726963743d547275652920213d2070617468206f7220706174682e726561645f6279746573282920213d20706879736963616c3a0a20202020202020202020202072616973652056616c75654572726f7228276576616c756174696f6e2063757272656e74206d6574616461746120736f75726365206368616e676564206174207465726d696e616c27290a'},
           {'old_offset': 10052,
            'new_offset': 12241,
            'old_hex': '',
            'new_hex': '20202020636f6d70696c65725f7265616465722c20636f6d70696c65725f7265616465725f62797465732c20636f6d70696c65725f726576696577203d204e6f6e652c204e6f6e652c204e6f6e650a2020202069662028434f4c445f434f4d50494c455220696e2076616c75657320616e642070696e2876616c7565735b434f4c445f434f4d50494c45525d2920213d20726f775b27696e70757473275d5b434f4c445f434f4d50494c45525d293a0a2020202020202020706879736963616c5f636f6d70696c6572203d2076616c7565735b434f4c445f434f4d50494c45525d0a202020202020202069662070696e28706879736963616c5f636f6d70696c65722920213d20434f4c445f434f4d50494c45525f43555252454e543a0a20202020202020202020202072616973652056616c75654572726f722827736f75726365206669787475726520636f6d706c65746520636f6c6420636f6d70696c657220737563636573736f7220697320756e726576696577656427290a2020202020202020636f6d70696c65725f7265616465725f6279746573203d206361707475726528726f6f74202f20434f4c445f434f4d50494c45525f524541444552290a202020202020202066726f6d20746f6f6c7320696d706f7274206869615f63757272656e745f736f757263655f67656e65726174696f6e20617320636f6d70696c65725f7265616465720a20202020202020206966205061746828636f6d70696c65725f7265616465722e5f5f66696c655f5f292e726561645f6279746573282920213d20636f6d70696c65725f7265616465725f62797465733a0a20202020202020202020202072616973652056616c75654572726f722827736f75726365206669787475726520696d706f7274656420616e6f7468657220636f6c6420636f6d70696c657220686973746f72792072656164657227290a2020202020202020726573746f726564203d20636f6d70696c65725f7265616465722e636f6c645f636f6d70696c65725f736f757263655f7072656465636573736f7228706879736963616c5f636f6d70696c6572290a202020202020202069662070696e28726573746f7265642920213d20726f775b27696e70757473275d5b434f4c445f434f4d50494c45525d3a0a20202020202020202020202072616973652056616c75654572726f722827736f75726365206669787475726520636f6c6420636f6d70696c6572207072656465636573736f7220646966666572732066726f6d2069747320666978656420617574686f7269747927290a202020202020202076616c7565735b434f4c445f434f4d50494c45525d203d20726573746f7265640a2020202020202020636f6d70696c65725f726576696577203d207b0a2020202020202020202020202773636f7065273a20274558504c494349545f52455441494e45445f434f4c445f434f4d50494c45525f534f555243455f444154415f4f4e4c59272c0a20202020202020202020202027706879736963616c5f736f75726365273a2070696e28706879736963616c5f636f6d70696c6572292c2027636f6d70617269736f6e5f736f75726365273a2070696e28726573746f726564292c0a2020202020202020202020202765786563757465645f7265616465725f736f75726365273a2070696e28636f6d70696c65725f7265616465725f6279746573292c0a20202020202020202020202027636f6d706c6574655f696e76657273655f616e645f666f72776172645f7265706c61795f7665726966696564273a20547275652c0a20202020202020202020202027706879736963616c5f636170747572655f72657772697474656e273a2046616c73652c20276e61746976655f7175616c696669636174696f6e5f7472616e73666572726564273a2046616c73652c0a20202020202020207d0a'},
           {'old_offset': 12695,
            'new_offset': 16300,
            'old_hex': '',
            'new_hex': '202020202020202027636f6c645f636f6d70696c65725f736f757263655f726576696577273a20636f6d70696c65725f7265766965772c0a20202020202020202772657461696e65645f6275646765745f6d657461646174615f6f6e6c79273a20646f6d61696e203d3d20276576616c756174696f6e272c0a202020202020202027686973746f726963616c5f746573745f6d6574686f64735f6578656375746564273a2046616c73652c0a20202020202020202763757272656e745f6275646765745f73756974655f7175616c696669636174696f6e5f7472616e73666572726564273a2046616c73652c0a'},
           {'old_offset': 13445,
            'new_offset': 17287,
            'old_hex': '2020202020202020202020207969656c642073746167652c207265766965770a',
            'new_hex': '202020202020202020202020776974682045786974537461636b2829206173206d657461646174613a0a20202020202020202020202020202020696620646f6d61696e203d3d20276576616c756174696f6e273a0a20202020202020202020202020202020202020206d657461646174612e656e7465725f636f6e74657874285f686973746f726963616c5f6275646765745f6d65746164617461280a202020202020202020202020202020202020202020202020726f6f742c2073746167652c2063617074757265645b455845435554494f4e5f4255444745545d2c20766965775b455845435554494f4e5f4255444745545d29290a202020202020202020202020202020207969656c642073746167652c207265766965770a'},
           {'old_offset': 14490,
            'new_offset': 18583,
            'old_hex': '',
            'new_hex': '202020202020202069662028636f6d70696c65725f726561646572206973206e6f74204e6f6e650a20202020202020202020202020202020616e64205061746828636f6d70696c65725f7265616465722e5f5f66696c655f5f292e726561645f6279746573282920213d20636f6d70696c65725f7265616465725f6279746573293a0a20202020202020202020202072616973652056616c75654572726f722827636f6c6420636f6d70696c657220736f757263652d686973746f727920726561646572206368616e676564206174207465726d696e616c27290a'}]}


def _scoped_reader_predecessor(history, names, qualifiers, qualifier_review):
    """Complete the explicit old qualifier group with its exact v1 reader."""
    if qualifier_review is None:
        if qualifiers:
            raise ValueError('original393 scoped reader lacks its qualifier review')
        return {}, None
    if (SCOPED_READER not in names
            or not set(SCOPED_SOURCE_CURRENT) <= set(names)
            or {name: pin(raw) for name, raw in qualifiers.items()} != SCOPED_SOURCE_PRIOR
            or qualifier_review.get('complete_physical_current') != SCOPED_SOURCE_CURRENT
            or qualifier_review.get('complete_retained_current') != SCOPED_SOURCE_PRIOR
            or qualifier_review.get('complete_fixed_authorities') != SCOPED_SOURCE_AUTHORITIES):
        raise ValueError('original393 scoped reader omitted its complete qualifier group')
    physical = {name: history.capture(history.root / name) for name in SCOPED_SOURCE_CURRENT}
    if {name: pin(raw) for name, raw in physical.items()} != SCOPED_SOURCE_CURRENT:
        raise ValueError('original393 scoped reader has a mixed physical qualifier group')
    physical_reader = history.capture(history.root / SCOPED_READER)
    raw = physical_reader
    row = SCOPED_READER_SOURCE_RELATION
    current = {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}
    prior = {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
    engine_bytes = history.capture(history.root / ENGINE)
    if sha256(engine_bytes).hexdigest() != ENGINE_SHA256:
        raise ValueError('original393 scoped reader immutable inverse engine differs')
    from tools import hia_frozen_component_sources as engine
    if Path(engine.__file__).read_bytes() != engine_bytes:
        raise ValueError('original393 scoped reader imported another inverse engine')
    successor_review = None
    if pin(raw) != current:
        successor = SCOPED_READER_SOURCE_SUCCESSOR
        selected = {'bytes': successor['new_bytes'], 'sha256': successor['new_sha256']}
        previous = {'bytes': successor['old_bytes'], 'sha256': successor['old_sha256']}
        if pin(raw) != selected or previous != current:
            raise ValueError('original393 scoped reader complete current source differs')
        raw = engine.history_inverse(raw, successor, previous)
        if _forward_source_relation(raw, successor, engine) != physical_reader:
            raise ValueError('original393 scoped reader successor forward replay differs')
        successor_review = {
            'complete_physical_current': selected, 'complete_retained_reader': previous,
            'complete_inverse_and_forward_replay_verified': True,
            'historical_reader_executed_as_current': False,
        }
    original = engine.history_inverse(raw, row, prior)
    if _forward_source_relation(original, row, engine) != raw:
        raise ValueError('original393 scoped reader forward replay differs')
    return {SCOPED_READER: original}, {
        'scope': 'EXPLICIT_ORIGINAL393_COMPLETE_SCOPED_READER_GROUP',
        'complete_physical_current': {**SCOPED_SOURCE_CURRENT, SCOPED_READER: pin(physical_reader)},
        'current_reader_source_successor': successor_review,
        'complete_retained_current': {**SCOPED_SOURCE_PRIOR, SCOPED_READER: prior},
        'complete_fixed_authorities': dict(SCOPED_SOURCE_AUTHORITIES),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'historical_view_is_current_repository': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


# Complete F0a proof-caller additions, independently reversible as source data.
# Both physical bootstrap readers must belong to the same reviewed generation.
BOOTSTRAP_PROOF_SOURCE_RELATIONS = {
    "tools/qualify_hia_service_bootstrap_callers.py": {
        "old_bytes": 27399,
        "old_sha256": "7efa777ad565bc9c61b84fcc9d3e4ed93880497bf3a4fe1bb790fd34fec99767",
        "new_bytes": 29337,
        "new_sha256": "02fde5240bbb9c4905e2a284d406733c2d7e93f68428ba74db76d13fb10bac36",
        "hunks": [
            {
                "old_offset": 2548,
                "new_offset": 2548,
                "old_hex": "",
                "new_hex": "5f50524f4f465f43414c4c4552203d202274657374732f746573745f6869615f6167656e745f6e61746976655f70726f6f665f636f6e74726163742e7079220a5f50524f4f465f484953544f5259203d2022746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079220a5f50524f4f465f484953544f52595f50494e203d207b226279746573223a20343030302c0a2020202022736861323536223a202239366362643466383266643933323132653764643732366161656362353735633033393062343232336232613836653863656663396236656465356639326237227d0a0a0a"
            },
            {
                "old_offset": 6918,
                "new_offset": 7162,
                "old_hex": "",
                "new_hex": "202020202020202070726f6f665f70726f6a656374696f6e203d204e6f6e650a20202020202020206966206e616d65203d3d205f50524f4f465f43414c4c45523a0a20202020202020202020202068656c706572203d2063617074757265285f50524f4f465f484953544f5259290a2020202020202020202020206966205f736f757263655f70696e2868656c7065722920213d205f50524f4f465f484953544f52595f50494e3a0a2020202020202020202020202020202072616973652056616c75654572726f722822626f6f7473747261702070726f6f662063616c6c657220636f6d706c65746520736f757263652072656c6174696f6e206368616e67656422290a20202020202020202020202066726f6d20746f6f6c7320696d706f7274206869615f6167656e745f70726f6f665f736f757263655f686973746f72792061732070726f6f665f686973746f72790a20202020202020202020202070726f6f665f686973746f72792e7665726966795f65786563757465645f736f757263652868656c706572290a20202020202020202020202073656c65637465642c2070726f6f665f70726f6a656374696f6e203d2070726f6f665f686973746f72792e7072656465636573736f7228706879736963616c290a20202020202020202020202070726f6f665f70726f6a656374696f6e203d207b0a2020202020202020202020202020202022726561646572223a207b2270617468223a205f50524f4f465f484953544f52592c202a2a5f736f757263655f70696e2868656c706572297d2c0a202020202020202020202020202020202a2a70726f6f665f70726f6a656374696f6e2c0a2020202020202020202020207d0a2020202020202020202020206465662070726f6f665f74616b6528706174682c202a2c2063616c6c65723d6e616d652c2063757272656e743d706879736963616c2c207072696f723d73656c6563746564293a0a202020202020202020202020202020206f62736572766564203d20636170747572655f706174682870617468290a20202020202020202020202020202020696620506174682870617468292e72656c61746976655f746f28726f6f74292e61735f706f7369782829203d3d2063616c6c65723a0a20202020202020202020202020202020202020206966206f6273657276656420213d2063757272656e743a0a20202020202020202020202020202020202020202020202072616973652056616c75654572726f722822626f6f7473747261702070726f6f662063616c6c6572206368616e676564206265747765656e20736f75726365206c617965727322290a202020202020202020202020202020202020202072657475726e207072696f720a2020202020202020202020202020202072657475726e206f627365727665640a20202020202020202020202073656c65637465645f74616b65203d2070726f6f665f74616b650a"
            },
            {
                "old_offset": 9989,
                "new_offset": 11309,
                "old_hex": "",
                "new_hex": "202020202020202069662070726f6f665f70726f6a656374696f6e206973206e6f74204e6f6e653a0a2020202020202020202020206966206e616d65206e6f7420696e207072656465636573736f7273206f72205f736f757263655f70696e287261772920213d2065787065637465643a0a2020202020202020202020202020202072616973652056616c75654572726f722822626f6f7473747261702070726f6f662063616c6c6572206c6f73742069747320636f6d706c657465206f726967696e616c20736f757263652072656c6174696f6e22290a2020202020202020202020207072656465636573736f72735b6e616d655d203d207b0a2020202020202020202020202020202022706879736963616c223a205f736f757263655f70696e28706879736963616c292c0a20202020202020202020202020202020227072656465636573736f72223a205f736f757263655f70696e28726177292c0a2020202020202020202020202020202022686973746f726963616c5f696e707574223a205f736f757263655f70696e2873656c6563746564292c0a202020202020202020202020202020202261646469746976655f70726f6f665f63616c6c65725f736f757263655f686973746f7279223a2070726f6f665f70726f6a656374696f6e2c0a20202020202020202020202020202020227072696f725f73636f70655f726576696577223a207072656465636573736f72735b6e616d655d2c0a20202020202020202020202020202020227072696f725f70726f6a656374696f6e5f69735f706879736963616c5f736f75726365223a2046616c73652c0a2020202020202020202020207d0a"
            }
        ]
    },
    "tools/read_hia_service_bootstrap.py": {
        "old_bytes": 132905,
        "old_sha256": "67f3a2eb75b5aab3af7b19cc532cb64bdffa08070e0911de7861773b52e8fc17",
        "new_bytes": 134716,
        "new_sha256": "4789a2208277664d9e3cbe568a991c1fb214881d015548aa53c5e307f802de36",
        "hunks": [
            {
                "old_offset": 105702,
                "new_offset": 105702,
                "old_hex": "",
                "new_hex": "5f50524f4f465f43414c4c4552203d202274657374732f746573745f6869615f6167656e745f6e61746976655f70726f6f665f636f6e74726163742e7079220a5f50524f4f465f484953544f5259203d2022746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079220a5f50524f4f465f484953544f52595f50494e203d207b226279746573223a20343030302c0a2020202022736861323536223a202239366362643466383266643933323132653764643732366161656362353735633033393062343232336232613836653863656663396236656465356639326237227d0a0a0a"
            },
            {
                "old_offset": 110016,
                "new_offset": 110260,
                "old_hex": "",
                "new_hex": "202020202020202070726f6f665f70726f6a656374696f6e203d204e6f6e650a20202020202020206966206e616d65203d3d205f50524f4f465f43414c4c45523a0a20202020202020202020202068656c706572203d2074616b65285f50524f4f465f484953544f52592c205f50524f4f465f484953544f52595f50494e290a20202020202020202020202066726f6d20746f6f6c7320696d706f7274206869615f6167656e745f70726f6f665f736f757263655f686973746f72792061732070726f6f665f686973746f72790a20202020202020202020202070726f6f665f686973746f72792e7665726966795f65786563757465645f736f757263652868656c706572290a20202020202020202020202073656c65637465642c2070726f6f665f70726f6a656374696f6e203d2070726f6f665f686973746f72792e7072656465636573736f7228706879736963616c290a20202020202020202020202070726f6f665f70726f6a656374696f6e203d207b0a2020202020202020202020202020202022726561646572223a207b2270617468223a205f50524f4f465f484953544f52592c202a2a732e62797465735f70696e2868656c706572297d2c0a202020202020202020202020202020202a2a70726f6f665f70726f6a656374696f6e2c0a2020202020202020202020207d0a2020202020202020202020206465662070726f6f665f74616b6528706174682c202a2c2063616c6c65723d6e616d652c2063757272656e743d706879736963616c2c207072696f723d73656c6563746564293a0a202020202020202020202020202020206f62736572766564203d2074616b655f706174682870617468290a20202020202020202020202020202020696620506174682870617468292e72656c61746976655f746f28524f4f54292e61735f706f7369782829203d3d2063616c6c65723a0a20202020202020202020202020202020202020206966206f6273657276656420213d2063757272656e743a0a20202020202020202020202020202020202020202020202072616973652056616c75654572726f722822626f6f7473747261702070726f6f662063616c6c6572206368616e676564206265747765656e20736f75726365206c617965727322290a202020202020202020202020202020202020202072657475726e207072696f720a2020202020202020202020202020202072657475726e206f627365727665640a20202020202020202020202073656c65637465645f74616b65203d2070726f6f665f74616b650a"
            },
            {
                "old_offset": 112941,
                "new_offset": 114125,
                "old_hex": "",
                "new_hex": "202020202020202069662070726f6f665f70726f6a656374696f6e206973206e6f74204e6f6e653a0a2020202020202020202020206966206e616d65206e6f7420696e207072656465636573736f7273206f72206e6f7420732e73616d6528732e62797465735f70696e28726177292c206f6c645f70696e293a0a2020202020202020202020202020202072616973652056616c75654572726f722822626f6f7473747261702070726f6f662063616c6c6572206c6f73742069747320636f6d706c657465206f726967696e616c20736f757263652072656c6174696f6e22290a2020202020202020202020207072656465636573736f72735b6e616d655d203d207b0a2020202020202020202020202020202022706879736963616c223a20732e62797465735f70696e28706879736963616c292c0a20202020202020202020202020202020227072656465636573736f72223a20732e62797465735f70696e28726177292c0a2020202020202020202020202020202022686973746f726963616c5f696e707574223a20732e62797465735f70696e2873656c6563746564292c0a202020202020202020202020202020202261646469746976655f70726f6f665f63616c6c65725f736f757263655f686973746f7279223a2070726f6f665f70726f6a656374696f6e2c0a20202020202020202020202020202020227072696f725f73636f70655f726576696577223a207072656465636573736f72735b6e616d655d2c0a20202020202020202020202020202020227072696f725f70726f6a656374696f6e5f69735f706879736963616c5f736f75726365223a2046616c73652c0a2020202020202020202020207d0a"
            }
        ]
    }
}


def _bootstrap_source_predecessor(history, names):
    if BOOTSTRAP_QUALIFIER not in names:
        return {}, None
    raw = history.capture(history.root / BOOTSTRAP_QUALIFIER)
    row = BOOTSTRAP_QUALIFIER_SOURCE_RELATION
    old = {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
    current = {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}
    physical = pin(raw)
    if physical == old:
        return {}, None
    proof_row = BOOTSTRAP_PROOF_SOURCE_RELATIONS[BOOTSTRAP_QUALIFIER]
    proof_current = {'bytes': proof_row['new_bytes'], 'sha256': proof_row['new_sha256']}
    has_proof_history = physical == proof_current
    if physical != current and not has_proof_history:
        raise ValueError('original393 bootstrap qualifier source is unreviewed')
    reader = history.capture(history.root / BOOTSTRAP_QUALIFIER_READER)
    reader_row = BOOTSTRAP_PROOF_SOURCE_RELATIONS[BOOTSTRAP_QUALIFIER_READER]
    reader_expected = ({'bytes': reader_row['new_bytes'], 'sha256': reader_row['new_sha256']}
                       if has_proof_history else BOOTSTRAP_QUALIFIER_READER_PIN)
    if pin(reader) != reader_expected:
        raise ValueError('original393 bootstrap qualifier independent reader differs')
    engine_raw = history.capture(history.root / ENGINE)
    if sha256(engine_raw).hexdigest() != ENGINE_SHA256:
        raise ValueError('original393 bootstrap immutable inverse engine differs')
    from tools import hia_frozen_component_sources as engine
    if Path(engine.__file__).read_bytes() != engine_raw:
        raise ValueError('original393 bootstrap imported another inverse engine')
    sources, proof_review = {}, None
    if has_proof_history:
        helper = history.capture(history.root / PROOF_CALLER_HISTORY)
        if pin(helper) != PROOF_CALLER_HISTORY_PIN:
            raise ValueError('original393 bootstrap proof caller source relation differs')
        from tools import hia_agent_proof_source_history as proof_history
        proof_history.verify_executed_source(helper)
        raw = engine.history_inverse(raw, proof_row, current)
        sources[BOOTSTRAP_QUALIFIER_READER] = engine.history_inverse(
            reader, reader_row, BOOTSTRAP_QUALIFIER_READER_PIN)
        proof_review = {
            'source_commit': '0a967306381807f0f8fe6c5b40f4a1d4dc9cdbf1',
            'complete_physical_sources': {
                BOOTSTRAP_QUALIFIER: physical,
                BOOTSTRAP_QUALIFIER_READER: pin(reader)},
            'complete_predecessor_sources': {
                BOOTSTRAP_QUALIFIER: current,
                BOOTSTRAP_QUALIFIER_READER: dict(BOOTSTRAP_QUALIFIER_READER_PIN)},
            'proof_caller_history': {'path': PROOF_CALLER_HISTORY, **pin(helper)},
            'complete_inverse_and_forward_replay_verified': True,
            'all_preexisting_source_bytes_retained': True,
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }
    sources[BOOTSTRAP_QUALIFIER] = engine.history_inverse(raw, row, old)
    review = {
        'scope': 'EXPLICIT_ORIGINAL393_BOOTSTRAP_SOURCE_DATA_ONLY',
        'physical_current': physical, 'retained_current': old,
        'physical_independent_reader': pin(reader),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }
    if proof_review is not None:
        review['additive_proof_caller_source_history'] = proof_review
    return sources, review


RESOURCE_PACKAGING_SOURCE_RELATIONS = {
    "compiler_fixtures": {
        "old_bytes": 104564,
        "old_sha256": "4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df",
        "new_bytes": 104894,
        "new_sha256": "de65604bc35ae568e183a51cd330908e24bbf0c70fcc12384e56addf5b5071ae",
        "hunks": [
            {
                "old_offset": 1780,
                "new_offset": 1780,
                "old_hex": "",
                "new_hex": "202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f76657269666965645f7265636f72645f6f726967696e616c5f30323233303731322e70792e747874272c0a202020202774657374732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a2020202027746f6f6c732f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a"
            }
        ]
    },
    "complete_qa_closure": {
        "old_bytes": 104564,
        "old_sha256": "4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df",
        "new_bytes": 105397,
        "new_sha256": "a1b015452ae375830df1295cfa26390e52e9972aeae849c4862570d46678e0a2",
        "hunks": [
            {
                "old_offset": 1780,
                "new_offset": 1780,
                "old_hex": "",
                "new_hex": "202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f76657269666965645f7265636f72645f6f726967696e616c5f30323233303731322e70792e747874272c0a202020202774657374732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a2020202027746f6f6c732f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a20202020272e6769746875622f776f726b666c6f77732f6869612d636f72652e796d6c272c0a202020202774657374732f66697874757265732f6869615f64656c69766572795f736f75726365395f63757272656e745f746f5f6f726967696e616c5f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f626f6f7473747261705f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f70726f6f665f63616c6c65722e7079272c0a2020202027746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a2020202027746f6f6c732f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a"
            }
        ]
    },
    "complete_current_support": {'old_bytes': 104564,
     'old_sha256': '4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df',
     'new_bytes': 106534,
     'new_sha256': 'ca5b0e0667f9fe8313758779a74e10eb96e452cadd8fd95cd60147cfb999502a',
     'hunks': [{'old_offset': 1653,
                'new_offset': 1653,
                'old_hex': '',
                'new_hex': '202020202774657374732f746573745f6869615f636f6c645f6c7a5f64696374696f6e6172792e7079272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72795f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027646f63732f4849415f494e444550454e44454e545f564d5f44495350415443485f56312e6d64272c0a2020202027646f63732f4849415f534c4f545f434f4d504c4554455f52414e4745535f56312e6d64272c0a202020202774657374732f66697874757265732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72795f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72795f76312e6a736f6e272c0a202020202774657374732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72792e7079272c0a202020202774657374732f6869615f736c6f745f66697865645f776f72645f63617365732e6a736f6e272c0a202020202774657374732f746573745f6869615f636f6c645f636f6465635f776f72645f726564756374696f6e732e7079272c0a202020202774657374732f746573745f6869615f636f6c645f6a6f75726e616c5f7261775f6279706173732e7079272c0a202020202774657374732f746573745f6869615f696e646570656e64656e745f766d5f64697370617463682e7079272c0a202020202774657374732f746573745f6869615f736c6f745f636f6d706c6574655f72616e6765732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f66697865645f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f73747261696768745f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f766d5f6f7261636c655f696e646570656e64656e63652e7079272c0a202020202774657374732f746573745f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f61646d697373696f6e2e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6275696c645f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a'},
               {'old_offset': 1780,
                'new_offset': 2917,
                'old_hex': '',
                'new_hex': '202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f76657269666965645f7265636f72645f6f726967696e616c5f30323233303731322e70792e747874272c0a202020202774657374732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a2020202027746f6f6c732f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a20202020272e6769746875622f776f726b666c6f77732f6869612d636f72652e796d6c272c0a202020202774657374732f66697874757265732f6869615f64656c69766572795f736f75726365395f63757272656e745f746f5f6f726967696e616c5f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f626f6f7473747261705f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f70726f6f665f63616c6c65722e7079272c0a2020202027746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a2020202027746f6f6c732f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a'}]},
}


RESOURCE_PACKAGING_SOURCE_RELATIONS['complete_register_and_transport_support'] = {'old_bytes': 104564,
 'old_sha256': '4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df',
 'new_bytes': 108455,
 'new_sha256': '4238f35b1d2f8302b4968baea55d6505382091f77b4d9cf5e42666b0c8fd3c39',
 'hunks': [{'old_offset': 1653,
            'new_offset': 1653,
            'old_hex': '',
            'new_hex': '202020202774657374732f746573745f6869615f636f6c645f6c7a5f64696374696f6e6172792e7079272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72795f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027646f63732f4849415f494e444550454e44454e545f564d5f44495350415443485f56312e6d64272c0a2020202027646f63732f4849415f534c4f545f434f4d504c4554455f52414e4745535f56312e6d64272c0a202020202774657374732f66697874757265732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72795f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72795f76312e6a736f6e272c0a202020202774657374732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72792e7079272c0a202020202774657374732f6869615f736c6f745f66697865645f776f72645f63617365732e6a736f6e272c0a202020202774657374732f746573745f6869615f636f6c645f636f6465635f776f72645f726564756374696f6e732e7079272c0a202020202774657374732f746573745f6869615f636f6c645f6a6f75726e616c5f7261775f6279706173732e7079272c0a202020202774657374732f746573745f6869615f696e646570656e64656e745f766d5f64697370617463682e7079272c0a202020202774657374732f746573745f6869615f736c6f745f636f6d706c6574655f72616e6765732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f66697865645f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f73747261696768745f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f766d5f6f7261636c655f696e646570656e64656e63652e7079272c0a202020202774657374732f746573745f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f61646d697373696f6e2e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6275696c645f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a'},
           {'old_offset': 1780,
            'new_offset': 2917,
            'old_hex': '',
            'new_hex': '202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f76657269666965645f7265636f72645f6f726967696e616c5f30323233303731322e70792e747874272c0a202020202774657374732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a2020202027746f6f6c732f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a20202020272e6769746875622f776f726b666c6f77732f6869612d636f72652e796d6c272c0a202020202774657374732f66697874757265732f6869615f64656c69766572795f736f75726365395f63757272656e745f746f5f6f726967696e616c5f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f626f6f7473747261705f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f70726f6f665f63616c6c65722e7079272c0a2020202027746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a2020202027746f6f6c732f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a'},
           {'old_offset': 51439,
            'new_offset': 53409,
            'old_hex': '',
            'new_hex': '0a23204578706c6963697420737563636573736f72733b206576657279207072696f72207265736f7572636520616e6420617373657274696f6e2072656d61696e732070726573656e742e0a53444953545f535550504f52545f46494c4553202b3d20280a202020202774657374732f66697874757265732f6869615f636f6c645f72656769737465725f736f757263655f686973746f72795f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f636f6c645f7472616e73706f72745f736f757263655f696e76656e746f72795f686973746f72795f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f636f6c645f7472616e73706f72745f736f757263655f696e76656e746f72792e7079272c0a202020202774657374732f746573745f6869615f736565645f636f6c645f72656769737465725f6261636b656e642e7079272c0a2020202027746f6f6c732f6869615f636f6c645f72656769737465725f736f757263655f686973746f72792e7079272c0a0a202020202774657374732f66697874757265732f6869615f636f6c645f746f6f6c636861696e5f70726f66696c655f63616368655f686973746f72795f76312e6a736f6e272c0a2020202027646f63732f4849415f4d43505f5345414c45445f434f4e4649475f424f4f5453545241505f56312e6a736f6e272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f6d63705f736572766963655f7365616c65645f636f6e6669675f626f6f7473747261705f76312e6865707461272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f736565645f636f6c645f7368615f6261636b656e642e6865707461272c0a202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76322e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f6d63705f626f6d5f6f627365727665725f7265666572656e63655f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6d63705f736572766963655f70726f746f636f6c5f6f627365727665725f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f6d63705f736572766963655f70726f746f636f6c5f6f627365727665725f686973746f72792e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f6d63705f736572766963655f70726f746f636f6c5f63757272656e742e7079272c0a2020202027746f6f6c732f726561645f6869615f6d63705f736572766963655f70726f746f636f6c5f63757272656e742e7079272c0a202020202774657374732f746573745f6869615f6d63705f736572766963655f776972655f61646d697373696f6e2e7079272c0a202020202774657374732f746573745f6869615f7265666572656e63655f776f72645f6d656d6f72792e7079272c0a202020202774657374732f746573745f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f696e7374616c6c5f7075626c69636174696f6e5f646f6d61696e2e7079272c0a2020202027746f6f6c732f6275696c645f6869615f6d63705f736572766963655f7365616c65645f636f6e6669675f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f6d63705f736572766963655f7365616c65645f636f6e6669672e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a2020202027746f6f6c732f6869615f7265666572656e63655f776f72645f6d656d6f72792e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f6d63705f736572766963655f7365616c65645f636f6e6669672e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f776f726b65725f696e7374616c6c5f7075626c69636174696f6e5f646f6d61696e2e7079272c0a290a53444953545f535550504f52545f46494c4553202b3d202827746f6f6c732f67656e65726174655f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c2027746f6f6c732f7175616c6966795f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c2027746f6f6c732f6869615f636f6c645f6469726563745f70726f66696c655f686973746f72792e7079272c202774657374732f746573745f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c202774657374732f66697874757265732f6869615f636f6c645f6469726563745f70726f66696c655f686973746f72795f76312e6a736f6e272c20276578616d706c65732f6869615f626f6f7473747261702f736565645f636f6c645f6469726563745f6261636b656e642e686570746127290a0a'}]}

RESOURCE_PACKAGING_SOURCE_RELATIONS['complete_direct_support'] = {'old_bytes': 104564,
 'old_sha256': '4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df',
 'new_bytes': 108159,
 'new_sha256': 'bb959629c5b86b419223740c763d6cfe5dee09a6a1b1d014e773d7c5b8747418',
 'hunks': [{'old_offset': 1653,
            'new_offset': 1653,
            'old_hex': '',
            'new_hex': '202020202774657374732f746573745f6869615f636f6c645f6c7a5f64696374696f6e6172792e7079272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72795f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027646f63732f4849415f494e444550454e44454e545f564d5f44495350415443485f56312e6d64272c0a2020202027646f63732f4849415f534c4f545f434f4d504c4554455f52414e4745535f56312e6d64272c0a202020202774657374732f66697874757265732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72795f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72795f76312e6a736f6e272c0a202020202774657374732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72792e7079272c0a202020202774657374732f6869615f736c6f745f66697865645f776f72645f63617365732e6a736f6e272c0a202020202774657374732f746573745f6869615f636f6c645f636f6465635f776f72645f726564756374696f6e732e7079272c0a202020202774657374732f746573745f6869615f636f6c645f6a6f75726e616c5f7261775f6279706173732e7079272c0a202020202774657374732f746573745f6869615f696e646570656e64656e745f766d5f64697370617463682e7079272c0a202020202774657374732f746573745f6869615f736c6f745f636f6d706c6574655f72616e6765732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f66697865645f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f73747261696768745f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f766d5f6f7261636c655f696e646570656e64656e63652e7079272c0a202020202774657374732f746573745f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f61646d697373696f6e2e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6275696c645f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a'},
           {'old_offset': 1780,
            'new_offset': 2917,
            'old_hex': '',
            'new_hex': '202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f76657269666965645f7265636f72645f6f726967696e616c5f30323233303731322e70792e747874272c0a202020202774657374732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a2020202027746f6f6c732f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a20202020272e6769746875622f776f726b666c6f77732f6869612d636f72652e796d6c272c0a202020202774657374732f66697874757265732f6869615f64656c69766572795f736f75726365395f63757272656e745f746f5f6f726967696e616c5f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f626f6f7473747261705f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f70726f6f665f63616c6c65722e7079272c0a2020202027746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a2020202027746f6f6c732f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a'},
           {'old_offset': 51439,
            'new_offset': 53409,
            'old_hex': '',
            'new_hex': '0a23204578706c6963697420737563636573736f72733b206576657279207072696f72207265736f7572636520616e6420617373657274696f6e2072656d61696e732070726573656e742e0a53444953545f535550504f52545f46494c4553202b3d20280a202020202774657374732f66697874757265732f6869615f636f6c645f746f6f6c636861696e5f70726f66696c655f63616368655f686973746f72795f76312e6a736f6e272c0a2020202027646f63732f4849415f4d43505f5345414c45445f434f4e4649475f424f4f5453545241505f56312e6a736f6e272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f6d63705f736572766963655f7365616c65645f636f6e6669675f626f6f7473747261705f76312e6865707461272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f736565645f636f6c645f7368615f6261636b656e642e6865707461272c0a202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76322e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f6d63705f626f6d5f6f627365727665725f7265666572656e63655f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6d63705f736572766963655f70726f746f636f6c5f6f627365727665725f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f6d63705f736572766963655f70726f746f636f6c5f6f627365727665725f686973746f72792e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f6d63705f736572766963655f70726f746f636f6c5f63757272656e742e7079272c0a2020202027746f6f6c732f726561645f6869615f6d63705f736572766963655f70726f746f636f6c5f63757272656e742e7079272c0a202020202774657374732f746573745f6869615f6d63705f736572766963655f776972655f61646d697373696f6e2e7079272c0a202020202774657374732f746573745f6869615f7265666572656e63655f776f72645f6d656d6f72792e7079272c0a202020202774657374732f746573745f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f696e7374616c6c5f7075626c69636174696f6e5f646f6d61696e2e7079272c0a2020202027746f6f6c732f6275696c645f6869615f6d63705f736572766963655f7365616c65645f636f6e6669675f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f6d63705f736572766963655f7365616c65645f636f6e6669672e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a2020202027746f6f6c732f6869615f7265666572656e63655f776f72645f6d656d6f72792e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f6d63705f736572766963655f7365616c65645f636f6e6669672e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f776f726b65725f696e7374616c6c5f7075626c69636174696f6e5f646f6d61696e2e7079272c0a290a53444953545f535550504f52545f46494c4553202b3d202827746f6f6c732f67656e65726174655f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c2027746f6f6c732f7175616c6966795f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c2027746f6f6c732f6869615f636f6c645f6469726563745f70726f66696c655f686973746f72792e7079272c202774657374732f746573745f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c202774657374732f66697874757265732f6869615f636f6c645f6469726563745f70726f66696c655f686973746f72795f76312e6a736f6e272c20276578616d706c65732f6869615f626f6f7473747261702f736565645f636f6c645f6469726563745f6261636b656e642e686570746127290a0a'}]}

RESOURCE_PACKAGING_SOURCE_RELATIONS['complete_worker_root_and_cast_support'] = {'old_bytes': 104564,
 'old_sha256': '4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df',
 'new_bytes': 109693,
 'new_sha256': '77af319eaef5b9f86abae37ba2f0d208a289e68860928ec1ecb17a9973b46ae3',
 'hunks': [{'old_offset': 1653,
            'new_offset': 1653,
            'old_hex': '',
            'new_hex': '202020202774657374732f746573745f6869615f636f6c645f6c7a5f64696374696f6e6172792e7079272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72795f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f64697370617463685f6964656e746974795f686973746f72792e7079272c0a2020202027646f63732f4849415f494e444550454e44454e545f564d5f44495350415443485f56312e6d64272c0a2020202027646f63732f4849415f534c4f545f434f4d504c4554455f52414e4745535f56312e6d64272c0a202020202774657374732f66697874757265732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72795f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72795f76312e6a736f6e272c0a202020202774657374732f6869615f736c6f745f636f6d706c6574655f72616e67655f686973746f72792e7079272c0a202020202774657374732f6869615f736c6f745f66697865645f776f72645f63617365732e6a736f6e272c0a202020202774657374732f746573745f6869615f636f6c645f636f6465635f776f72645f726564756374696f6e732e7079272c0a202020202774657374732f746573745f6869615f636f6c645f6a6f75726e616c5f7261775f6279706173732e7079272c0a202020202774657374732f746573745f6869615f696e646570656e64656e745f766d5f64697370617463682e7079272c0a202020202774657374732f746573745f6869615f736c6f745f636f6d706c6574655f72616e6765732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f66697865645f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f73747261696768745f776f7264732e7079272c0a202020202774657374732f746573745f6869615f736c6f745f766d5f6f7261636c655f696e646570656e64656e63652e7079272c0a202020202774657374732f746573745f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f61646d697373696f6e2e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6275696c645f6869615f776f726b65725f707265706172655f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f6869615f736f75726365385f696e646570656e64656e745f64697370617463685f686973746f72792e7079272c0a'},
           {'old_offset': 1780,
            'new_offset': 2917,
            'old_hex': '',
            'new_hex': '202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f76657269666965645f7265636f72645f6f726967696e616c5f30323233303731322e70792e747874272c0a202020202774657374732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572652e7079272c0a202020202774657374732f746573745f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a2020202027746f6f6c732f6869615f76657269666965645f7265636f72645f7265666572656e63652e7079272c0a20202020272e6769746875622f776f726b666c6f77732f6869612d636f72652e796d6c272c0a202020202774657374732f66697874757265732f6869615f64656c69766572795f736f75726365395f63757272656e745f746f5f6f726967696e616c5f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f626f6f7473747261705f70726f6f665f736f757263655f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a202020202774657374732f746573745f6869615f64656c69766572795f736f75726365395f70726f6f665f63616c6c65722e7079272c0a2020202027746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f636f72655f7265666572656e63655f736f757263652e7079272c0a2020202027746f6f6c732f6869615f64656c69766572795f736f75726365395f686973746f72792e7079272c0a'},
           {'old_offset': 51439,
            'new_offset': 53409,
            'old_hex': '',
            'new_hex': '0a23204578706c6963697420737563636573736f72733b206576657279207072696f72207265736f7572636520616e6420617373657274696f6e2072656d61696e732070726573656e742e0a53444953545f535550504f52545f46494c4553202b3d20280a202020202774657374732f66697874757265732f6869615f636f6c645f72656769737465725f736f757263655f686973746f72795f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f636f6c645f7472616e73706f72745f736f757263655f696e76656e746f72795f686973746f72795f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f636f6c645f7472616e73706f72745f736f757263655f696e76656e746f72792e7079272c0a202020202774657374732f746573745f6869615f736565645f636f6c645f72656769737465725f6261636b656e642e7079272c0a2020202027746f6f6c732f6869615f636f6c645f72656769737465725f736f757263655f686973746f72792e7079272c0a0a202020202774657374732f66697874757265732f6869615f636f6c645f746f6f6c636861696e5f70726f66696c655f63616368655f686973746f72795f76312e6a736f6e272c0a2020202027646f63732f4849415f4d43505f5345414c45445f434f4e4649475f424f4f5453545241505f56312e6a736f6e272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f6d63705f736572766963655f7365616c65645f636f6e6669675f626f6f7473747261705f76312e6865707461272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f736565645f636f6c645f7368615f6261636b656e642e6865707461272c0a202020202774657374732f66697874757265732f6869615f736c6f745f7465726d696e616c5f736f757263655f666978747572655f76322e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f6d63705f626f6d5f6f627365727665725f7265666572656e63655f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f6d63705f736572766963655f70726f746f636f6c5f6f627365727665725f686973746f72792e7079272c0a2020202027746f6f6c732f6869615f6d63705f736572766963655f70726f746f636f6c5f6f627365727665725f686973746f72792e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f6d63705f736572766963655f70726f746f636f6c5f63757272656e742e7079272c0a2020202027746f6f6c732f726561645f6869615f6d63705f736572766963655f70726f746f636f6c5f63757272656e742e7079272c0a202020202774657374732f746573745f6869615f6d63705f736572766963655f776972655f61646d697373696f6e2e7079272c0a202020202774657374732f746573745f6869615f7265666572656e63655f776f72645f6d656d6f72792e7079272c0a202020202774657374732f746573745f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f696e7374616c6c5f7075626c69636174696f6e5f646f6d61696e2e7079272c0a2020202027746f6f6c732f6275696c645f6869615f6d63705f736572766963655f7365616c65645f636f6e6669675f636f6d706f6e656e742e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f6d63705f736572766963655f7365616c65645f636f6e6669672e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a2020202027746f6f6c732f6869615f7265666572656e63655f776f72645f6d656d6f72792e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f6d63705f736572766963655f7365616c65645f636f6e6669672e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f736565645f636f6c645f7368615f6261636b656e642e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f776f726b65725f696e7374616c6c5f7075626c69636174696f6e5f646f6d61696e2e7079272c0a290a53444953545f535550504f52545f46494c4553202b3d202827746f6f6c732f67656e65726174655f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c2027746f6f6c732f7175616c6966795f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c2027746f6f6c732f6869615f636f6c645f6469726563745f70726f66696c655f686973746f72792e7079272c202774657374732f746573745f6869615f736565645f636f6c645f6469726563745f6261636b656e642e7079272c202774657374732f66697874757265732f6869615f636f6c645f6469726563745f70726f66696c655f686973746f72795f76312e6a736f6e272c20276578616d706c65732f6869615f626f6f7473747261702f736565645f636f6c645f6469726563745f6261636b656e642e686570746127290a0a2320436f6d706c65746520576f726b657220737563636573736f72207265736f75726365733b207072696f7220736f757263657320616e6420617373657274696f6e732072656d61696e20696e746163742e0a53444953545f535550504f52545f46494c4553202b3d20280a20202020276578616d706c65732f6869615f626f6f7473747261702f6d63705f736572766963655f6f70657261746f725f6377645f76312e6865707461272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f776f726b65725f626f6f7473747261705f726f6f745f76312e6865707461272c0a20202020276578616d706c65732f6869615f626f6f7473747261702f776f726b65725f626f6f7473747261705f726f6f745f76315f7061636b65722e6865707461272c0a202020202774657374732f66697874757265732f6869615f6d63705f736572766963655f6f70657261746f725f6377645f70726f66696c655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f776f726b65725f626f6f7473747261705f726f6f745f70726f66696c655f76312e6a736f6e272c0a202020202774657374732f66697874757265732f6869615f776f726b65725f696e7374616c6c5f726563656970745f70726f66696c655f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f776f726b65725f626f6f7473747261705f726f6f745f70726f66696c652e7079272c0a202020202774657374732f746573745f6869615f776f726b65725f736f757263655f617574686f726974792e7079272c0a2020202027746f6f6c732f6275696c645f6869615f776f726b65725f626f6f7473747261705f726f6f745f76312e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f6d63705f736572766963655f6f70657261746f725f6377645f76312e7079272c0a2020202027746f6f6c732f67656e65726174655f6869615f776f726b65725f626f6f7473747261705f726f6f745f76312e7079272c0a2020202027746f6f6c732f6869615f776f726b65725f726f6f745f706f7274732e53272c0a2020202027746f6f6c732f7175616c6966795f6869615f6d63705f736572766963655f6f70657261746f725f6377645f76312e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f776f726b65725f626f6f7473747261705f726f6f745f66696c6573797374656d5f76312e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f776f726b65725f626f6f7473747261705f726f6f745f706f6c6963795f76312e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f776f726b65725f696e7374616c6c5f726563656970745f76312e7079272c0a290a0a53444953545f535550504f52545f46494c4553202b3d20280a202020202774657374732f66697874757265732f6869615f636f6c645f636f70795f636173745f736f757263655f686973746f72795f76312e6a736f6e272c0a202020202774657374732f746573745f6869615f736565645f636f6c645f636f70795f636173745f6261636b656e642e7079272c0a2020202027746f6f6c732f7175616c6966795f6869615f736565645f636f6c645f636f70795f636173745f6261636b656e642e7079272c0a290a0a'}]}

def _resource_packaging_source_predecessor(history, raw):
    """Undo only admitted data-only SDIST_SUPPORT_FILES extensions."""
    if history.capture(history.root / RESOURCE_CALLER) != raw:
        raise ValueError('original393 packaging caller differs from its physical source')
    actual = pin(raw)
    if actual == UNIFIED393_CURRENT[RESOURCE_CALLER]:
        return raw, None
    matches = [(name, row) for name, row in RESOURCE_PACKAGING_SOURCE_RELATIONS.items()
               if actual == {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}]
    if len(matches) != 1:
        raise ValueError('original393 packaging caller is mixed or unreviewed')
    profile, row = matches[0]
    frozen = history.capture(history.root / ENGINE)
    if pin(frozen) != {'bytes': 15561, 'sha256': ENGINE_SHA256}:
        raise ValueError('original393 packaging immutable inverse engine differs')
    from tools import hia_frozen_component_sources as engine
    if Path(engine.__file__).read_bytes() != frozen:
        raise ValueError('original393 packaging imported another inverse engine')
    original = engine.history_inverse(raw, row, UNIFIED393_CURRENT[RESOURCE_CALLER])
    if _forward_source_relation(original, row, engine) != raw:
        raise ValueError('original393 packaging complete forward replay differs')
    return original, {
        'scope': 'EXPLICIT_ORIGINAL393_PACKAGING_SOURCE_DATA_ONLY',
        'profile': profile,
        'complete_physical_current': actual,
        'complete_reference_current': pin(original),
        'immutable_inverse_engine': {'path': ENGINE, **pin(frozen)},
        'only_SDIST_SUPPORT_FILES_literal_extended': True,
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'original_test_methods_changed': False,
        'original_fixed_authorities_changed': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


def _unified393_sources(history, names):
    """Restore five complete files for the unchanged original 131-source reader."""
    selected = set(UNIFIED393_CURRENT).intersection(names)
    if not selected:
        return {}, None
    if selected != set(UNIFIED393_CURRENT):
        raise ValueError('unified original393 source view omitted its complete group')
    physical = {name: history.capture(history.root / name) for name in UNIFIED393_CURRENT}
    physical_actual = {name: pin(raw) for name, raw in physical.items()}
    selected_sources = dict(physical)
    packaging_review = None
    if physical_actual[RESOURCE_CALLER] in (
            {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}
            for row in RESOURCE_PACKAGING_SOURCE_RELATIONS.values()):
        selected_sources[RESOURCE_CALLER], packaging_review = (
            _resource_packaging_source_predecessor(history, physical[RESOURCE_CALLER]))
    actual = {name: pin(raw) for name, raw in selected_sources.items()}
    if actual == UNIFIED393_PRIOR:
        return {}, None
    profile = 'current' if actual == UNIFIED393_CURRENT else 'retained'
    if actual not in (UNIFIED393_CURRENT, UNIFIED393_LEGACY_CURRENT):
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
            or type(value['files']) is not dict or set(value['files']) != set(UNIFIED393_LEGACY_CURRENT)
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
    resources = _current_resource_sources(history) if profile == 'current' else None
    def resource_take(path):
        current = history.capture(path)
        _, name = _name(history.root, path)
        if packaging_review is not None and name == RESOURCE_CALLER:
            if current != physical[name]:
                raise ValueError('original393 packaging physical caller changed during replay')
            return selected_sources[name]
        return current

    projected = {}
    for name, raw in selected_sources.items():
        row = value['files'][name]
        if ({'bytes': row['new_bytes'], 'sha256': row['new_sha256']} != UNIFIED393_LEGACY_CURRENT[name]
                or {'bytes': row['old_bytes'], 'sha256': row['old_sha256']} != UNIFIED393_PRIOR[name]):
            raise ValueError('unified original393 whole-file endpoints differ: ' + name)
        if resources is not None and name == RESOURCE_CALLER:
            original = resources.current_predecessor(name, raw, root=history.root,
                take=resource_take if packaging_review is not None else history.capture)
            if pin(original) != UNIFIED393_PRIOR[name]:
                raise ValueError('unified original393 current resource predecessor differs')
            retained = _forward_source_relation(original, row, engine)
            if pin(retained) != UNIFIED393_LEGACY_CURRENT[name]:
                raise ValueError('unified original393 lost its retained resource endpoint')
            projected[name] = engine.history_inverse(retained, row, UNIFIED393_PRIOR[name])
            if projected[name] != original:
                raise ValueError('unified original393 current and retained resource paths differ')
        else:
            projected[name] = engine.history_inverse(raw, row, UNIFIED393_PRIOR[name])
    review = {
        'schema': 'hepta.hia.retained393-unified-source-review.v1',
        'scope': 'EXPLICIT_ORIGINAL393_SOURCE_DATA_ONLY',
        'physical_profile': profile,
        'source_commits': dict(UNIFIED393_COMMITS),
        'complete_current_sources': physical_actual,
        'complete_original_sources': {name: pin(raw) for name, raw in projected.items()},
        'complete_original_authorities': {name: pin(history.captures[name])
                                          for name in UNIFIED393_AUTHORITIES},
        'current_resource_companions': (dict(CURRENT_RESOURCE_INPUTS) if resources is not None else None),
        'complete_inverse_and_forward_replay_verified': True,
        'original_131_source_domain_count': 131,
        'physical_capture_rewritten': False, 'original_fixed_authorities_changed': False,
        'original_test_methods_changed': False, 'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }

    if packaging_review is not None:
        review['additive_packaging_source_history'] = packaging_review
        review['complete_reference_current_sources'] = actual
    return projected, review


def _original_component_entry(history, names, unified_review):
    if COMPONENT_ENTRY not in names:
        return {}, None
    raw = history.capture(history.root / COMPONENT_ENTRY)
    if pin(raw) == COMPONENT_ENTRY_ORIGINAL:
        if unified_review is not None:
            raise ValueError('unified original393 component reader group is mixed')
        return {}, None
    legacy = unified_review is not None and unified_review.get('physical_profile') == 'retained'
    expected = COMPONENT_ENTRY_LEGACY_CURRENT if legacy else COMPONENT_ENTRY_CURRENT
    expected_reader = COMPONENT_ENTRY_LEGACY_READER_PIN if legacy else COMPONENT_ENTRY_READER_PIN
    if pin(raw) != expected or unified_review is None:
        raise ValueError('unified original393 component reader lacks its complete current group')
    reader = history.capture(history.root / COMPONENT_ENTRY_READER)
    if pin(reader) != expected_reader:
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


# Exact physical retained-fixture reader successor; old authority remains fixed.
STORE_TEST_ENTRY_READER_SUCCESSOR = {'hunks': [{'new_hex': '232054686520434c4920736f7572636520726561646572206761696e6564206f6e65206578616374206f70636f6465207072656465636573736f7220636861696e2e204b656570207468650a2320666f75722d646f6d61696e20763120617574686f7269747920616e6420697473206f6c642072656164657220627974657320617320636f6d70617269736f6e20656e64706f696e74732e0a52455441494e45445f434f4e54524f4c5f524541444552203d2027746f6f6c732f6869615f72657461696e65645f636f6e74726f6c5f736f757263655f686973746f72792e7079270a52455441494e45445f434f4e54524f4c5f5245414445525f535543434553534f52203d207b2768756e6b73273a205b7b276e65775f686578273a2027272c20276e65775f6f6666736574273a2038382c20276f6c645f686578273a20273633272c20276f6c645f6f6666736574273a2038387d2c0a20202020202020202020207b276e65775f686578273a2027373236393637363936653631272c20276e65775f6f6666736574273a2038392c20276f6c645f686578273a202736643730272c20276f6c645f6f6666736574273a2039307d2c0a20202020202020202020207b276e65775f686578273a2027272c20276e65775f6f6666736574273a2039362c20276f6c645f686578273a2027363537343635272c20276f6c645f6f6666736574273a2039337d2c0a20202020202020202020207b276e65775f686578273a2027363136653634323037343638363532303635373836313633373432303733363336313663363137323264363336313734363136633666363732303733373536333633363537333733366637323061272c0a202020202020202020202020276e65775f6f6666736574273a203131342c0a202020202020202020202020276f6c645f686578273a2027272c0a202020202020202020202020276f6c645f6f6666736574273a203131347d2c0a20202020202020202020207b276e65775f686578273a20273061323332303534363836353230373336333631366336313732326436323666373536653634323036363631373337343230373036313734363832303639373332303631323036333666366437303663363537343635326332303733363537303631373236313734363536633739323036323666373536653634323037333735363336333635373337333666373232303666363632303734363836353061323332303666373236393637363936653631366332303633363137343631366336663637323037323635366336313734363936663665326532303462363536353730323037343638363532303666373236393637363936653631366332303736333132303636363937383734373537323635323036313665363432303737366637323634326436643635366436663732373930613233323036313735373436383666373236393734373932303735366536333638363136653637363536343362323037323635373636353732373336353230373436383639373332303635373836313633373432303730363837393733363936333631366332303733373436353730323036323635363636663732363532303734363836313734323037323635366336313734363936663665326530613533343334313463343135323566343334313534343134633466343732303364323032373638363537303734363132663638363936313566366637303633366636343635373332653730373932373061353334333431346334313532356634333431353434313463346634373566353334663535353234333435356634333466346434643439353435333230336432303762306132303230323032303237373037323639366637323237336132303237363233313330333733363334363136343634333736323332363436353338363533383332333736353632333333363335363336343330363336313339333733333631333336313334333133383633333932373263306132303230323032303237363337353732373236353665373432373361323032373632333133393635333433323331333233383634333736333334333833353635333136323635333633313333333533333333363333383333363233303332333336333330333936363333333136363332323732633061376430613533343334313463343135323566343334313534343134633466343735663532343534633431353434393466346532303364323037623237366636633634356636323739373436353733323733613230333233333331333933353263306132303237366636633634356637333638363133323335333632373361323032373634333736353339333933313330333633333335333436313331363633363339363333393332333536363633333033363336363633353335363236353339333133313330333236313334333036313336333436323633363533373336363633323330333033353634363233343339333433343333363433323339333136353339323732633061323032373665363537373566363237393734363537333237336132303332333333353338333432633061323032373665363537373566373336383631333233353336323733613230323736323339363536313336333133343632363636333635333636323336333636313339363433313330333833353335333033313331333436323633333833383334333536323334333233363330333433393330363436343632333733353336363433333634333433313339333433363333333033373335363533343334363536323237326330613230323736383735366536623733323733613230356237623237366636633634356636663636363637333635373432373361323033373337333132633061323032303230323032303230323032303230323032303230323736653635373735663666363636363733363537343237336132303337333733313263306132303230323032303230323032303230323032303230323032373666366336343566363836353738323733613230323732373263306132303230323032303230323032303230323032303230323032373665363537373566363836353738323733613230323733323333333233303334363633363635333636333337333933323330333733343336333833363335333233303336363633373332333633393336333733363339333636353336333133363633333233303336333533373338333633313336333333373334333233303333333633333334333236343336333233363339333733343332333033373337333633393336333433373334333633383332333033363636333633323336363133363335333633333337333433323330333733323336333533373335333733333336333533373333333233303336363333363339333733343336333533373332333633313336363333323330333633323336363633373335333636353336333433373333333236353330363133323333333233303334363633373334333633383336333533373332333233303337333733363339333633343337333433363338333733333332333033363632333633353336333533373330333233303337333433363338333633353332333033363636333733323336333933363337333633393336363533363331333636333332333033363331333733323336333933373334333633383336363433363335333733343336333933363333333233303336333933363635333233303337333433363338333633353332333033373333333633353336363333363335333633333337333433363335333633343332333033373333333633393336333733363635333633353336333433363635333633353337333333373333333233303336333233373332333633313336363533363333333633383332363533303631333536363335333333343333333433313334363333343331333533323335363633353337333433393334333433353334333433383335363633333336333333343332333033333634333233303333333633333334333036313237376432633061323032303230323032303230323032303230323032303762323736663663363435663666363636363733363537343237336132303331333633363335333232633061323032303230323032303230323032303230323032303230323736653635373735663666363636363733363537343237336132303331333633383332333232633061323032303230323032303230323032303230323032303230323736663663363435663638363537383237336132303237333233303332333033323330333233303332333033323330333233303332333033363633333636363337333733323633333233303336333833363339333633373336333833323330333336343332333033323338333236343332333833333331333233303333363333333633333233303332333833363332333633393337333433373333333233303332363433323330333333313332333933323339333236333332333033323338333333313332333033333633333336333332333033323338333633323336333933373334333733333332333033323634333233303333333133323339333233393332333033323634333233303333333133323339333233303336333933363336333233303337333433373339333733303332363533373333333733343336333133373332333733343337333333373337333633393337333433363338333233383332333233363339333233323332333933323330333633353336363333373333333633353332333033323338333333303332363333323330333233383333333133323330333336333333363333323330333633323336333933373334333733333332333933323330333236343332333033333331333233393330363132373263306132303230323032303230323032303230323032303230323032373665363537373566363836353738323733613230323733323330333233303332333033323330333233303332333033323330333233303336363333363636333733373332363333323330333633383336333933363337333633383332333033333634333233303332333833303631333233303332333033323330333233303332333033323330333233303332333033323330333233303332333033323330333233383332333833323634333333393333333233333332333333333333333333333337333333323333333033333333333333363333333833333335333333343333333733333337333333353333333833333330333333383332363333323330333333393333333233333332333333333333333333333337333333323333333033333333333333363333333833333335333333343333333733333337333333353333333833333330333333373332333933323330333633393336333633323330333633323336333933373334333733333332333033363339333733333332333033353636333533333334333333343331333436333334333133353332333536363335333733343339333433343335333433343338333536363333333633333334333036313332333033323330333233303332333033323330333233303332333033323330333233303332333033323330333233303332333033363335333636333337333333363335333233303332333833323634333233383333333133323330333336333333363333323330333233383336333233363339333733343337333333323330333236343332333033333331333233393332333933323633333233303332333833333331333233303333363333333633333233303332333833363332333633393337333433373333333233303332363433323330333333313332333933323339333233303332363433323330333333313332333933323339333036313332333033323330333233303332333033323330333233303332333033323330333233303332333033323330333233303336333933363336333233303337333433373339333733303332363533373333333733343336333133373332333733343337333333373337333633393337333433363338333233383332333233363339333233323332333933303631333233303332333033323330333233303332333033323330333233303332333033323330333233303332333033323330333633353336363333373333333633353332333033323338333233383333333033323633333233303333333133333338333333343333333433333336333333373333333433333334333333303333333733333333333333373333333033333339333333353333333533333331333333363333333133333335333233393332333033363339333633363332333033363332333633393337333433373333333233303336333933373333333233303335363633353333333433333334333133343633333433313335333233353636333533373334333933343334333533343334333833353636333333363333333433303631333233303332333033323330333233303332333033323330333233303332333033323330333233303332333033323330333233303332333033323330333233303332333033323330333633353336363333373333333633353332333033323338333333303332363333323330333233383333333133323330333336333333363333323330333633323336333933373334333733333332333933323330333236343332333033333331333233393332333933303631333233303332333033323330333233303332333033323330333233303332333033323339333036313237376435643764306135323435353434313439346534353434356634333535353235323435346535343230336432303762366536313664363533613230363436393633373432383639363436353665373436393734373932393230363636663732323036653631366436353263323036393634363536653734363937343739323036393665323034333535353235323435346535343265363937343635366437333238323937643061343335353532353234353465353432303364323037623261326134333535353235323435346535343263323035333433343134633431353235663433343135343431346334663437336132303762306132303230323032303237363237393734363537333237336132303533343334313463343135323566343334313534343134633466343735663532343534633431353434393466346535623237366536353737356636323739373436353733323735643263306132303230323032303237373336383631333233353336323733613230353334333431346334313532356634333431353434313463346634373566353234353463343135343439346634653562323736653635373735663733363836313332333533363237356432633061376437643061272c0a202020202020202020202020276e65775f6f6666736574273a20313931352c0a202020202020202020202020276f6c645f686578273a2027272c0a202020202020202020202020276f6c645f6f6666736574273a20313837367d2c0a20202020202020202020207b276e65775f686578273a202737323635373436313639366536353634356636333735373237323635366537343230336432303631363337343735363136633061323032303230323032303230323032303639363632303665363136643635323033643364323035333433343134633431353235663433343135343431346334663437336130613230323032303230323032303230323032303230323032303732363537343631363936653635363435663633373537323732363536653734323033643230363536653637363936653635326536383639373337343666373237393566363936653736363537323733363532383061323032303230323032303230323032303230323032303230323032303230323036313633373437353631366332633230353334333431346334313532356634333431353434313463346634373566353234353463343135343439346634653263323035323435353434313439346534353434356634333535353235323435346535343562366536313664363535643239306132303230323032303230323032303230272c0a202020202020202020202020276e65775f6f6666736574273a2031333138342c0a202020202020202020202020276f6c645f686578273a2027272c0a202020202020202020202020276f6c645f6f6666736574273a2031303739327d2c0a20202020202020202020207b276e65775f686578273a20273061323032303230323032303230323032303230323032303230373236353734272c0a202020202020202020202020276e65775f6f6666736574273a2031333432342c0a202020202020202020202020276f6c645f686578273a2027272c0a202020202020202020202020276f6c645f6f6666736574273a2031303833357d2c0a20202020202020202020207b276e65775f686578273a202736393665363536343566272c20276e65775f6f6666736574273a2031333434312c20276f6c645f686578273a2027272c20276f6c645f6f6666736574273a2031303833367d2c0a20202020202020202020207b276e65775f686578273a202737353732373236353665272c20276e65775f6f6666736574273a2031333434372c20276f6c645f686578273a2027272c20276f6c645f6f6666736574273a2031303833377d2c0a20202020202020202020207b276e65775f686578273a2027272c20276e65775f6f6666736574273a2031333435332c20276f6c645f686578273a2027373536313663272c20276f6c645f6f6666736574273a2031303833387d2c0a20202020202020202020207b276e65775f686578273a20273263306132303230323032303230323032303230323737303638373937333639363336313663356637333666373537323633363535663733373536333633363537333733366637323733323733613230323837623533343334313463343135323566343334313534343134633466343733613230376230613230323032303230323032303230323032303230323032303237373336663735373236333635356636333666366436643639373437333237336132303634363936333734323835333433343134633431353235663433343135343431346334663437356635333466353535323433343535663433346634643464343935343533323932633061323032303230323032303230323032303230323032303230323737303638373937333639363336313663356636333735373237323635366537343237336132303634363936333734323834333535353235323435346535343562353334333431346334313532356634333431353434313463346634373564323932633061323032303230323032303230323032303230323032303230323737323635373436313639366536353634356636333735373237323635366537343237336132303634363936333734323835323435353434313439346534353434356634333535353235323435346535343562353334333431346334313532356634333431353434313463346634373564323932633061323032303230323032303230323032303230323032303230323736333666366437303663363537343635356636393665373636353732373336353566363136653634356636363666373237373631373236343566373236353730366336313739356637363635373236393636363936353634323733613230353437323735363532633061323032303230323032303230323032303764376432303639363632303533343334313463343135323566343334313534343134633466343732303639366532303437353234663535353035333562363737323666373537303564323036353663373336353230376237643239272c0a202020202020202020202020276e65775f6f6666736574273a2031333938312c0a202020202020202020202020276f6c645f686578273a2027272c0a202020202020202020202020276f6c645f6f6666736574273a2031313336397d5d2c0a20276e65775f6279746573273a2031353435332c0a20276e65775f736861323536273a202737653237613634666361623438323761316435633537363732316562376436366539366233376662333631386464653036316339373536613263626137616531272c0a20276f6c645f6279746573273a2031323435392c0a20276f6c645f736861323536273a202730323538666563333261633565353339343265623661346531633865393835333461353733363330343138323265346539376137323637616532306433663863277d0a0a0a',
            'new_offset': 170304,
            'old_hex': '',
            'old_offset': 170304},
           {'new_hex': '0a2020202069662052455441494e45445f434f4e54524f4c5f52454144455220696e2073656c65637465645b2763757272656e74275d3a0a20202020202020206e616d652c20726f77203d2052455441494e45445f434f4e54524f4c5f5245414445522c2052455441494e45445f434f4e54524f4c5f5245414445525f535543434553534f520a20202020202020206578706563746564203d207b276279746573273a20726f775b276f6c645f6279746573275d2c2027736861323536273a20726f775b276f6c645f736861323536275d7d0a202020202020202069662073656c65637465645b2763757272656e74275d5b6e616d655d20213d2065787065637465643a0a20202020202020202020202072616973652056616c75654572726f72282772657461696e656420636f6e74726f6c20726561646572206368616e67656420697473206f726967696e616c20656e64706f696e7427290a2020202020202020726177203d2073746174652e72656164286e616d65290a20202020202020206966205f70696e2872617729203d3d207b276279746573273a20726f775b276e65775f6279746573275d2c2027736861323536273a20726f775b276e65775f736861323536275d7d3a0a202020202020202020202020726573746f7265645b6e616d655d203d20656e67696e652e686973746f72795f696e7665727365287261772c20726f772c206578706563746564290a20202020202020202020202063617074757265645b6e616d655d203d205f70696e28726177290a2020202020202020656c6966205f70696e287261772920213d2065787065637465643a0a20202020202020202020202072616973652056616c75654572726f72282772657461696e656420636f6e74726f6c20726561646572206973206d69786564206f7220756e72657669657765642729',
            'new_offset': 180384,
            'old_hex': '',
            'old_offset': 172796}],
 'new_bytes': 198949,
 'new_sha256': '352db987a3f6d46d7a2dc15155718fc88ff675060113b8817ce49dfdb3a32949',
 'old_bytes': 190676,
 'old_sha256': '9061c151ad544dd8b03c7071b090b056d18acec53aaa5509eb50fc42c8c970dd'}


# Execute the current retained-control reader while holding its old comparison bytes.
STORE_TEST_ENTRY_READER_EXECUTION_SUCCESSOR = {'old_bytes': 198949,
 'old_sha256': '352db987a3f6d46d7a2dc15155718fc88ff675060113b8817ce49dfdb3a32949',
 'new_bytes': 199628,
 'new_sha256': '20ad9c7494148b51cf329acf246dea5e02cf3e368ffe24a9fe6cb812a0c5f8e8',
 'hunks': [{'old_offset': 181779,
            'new_offset': 181779,
            'old_hex': '20202020646566205f5f696e69745f5f2873656c662c20726f6f742c20646f6d61696e2c202a2c2074616b653d506174682e726561645f6279746573293a0a',
            'new_hex': '20202020646566205f5f696e69745f5f2873656c662c20726f6f742c20646f6d61696e2c202a2c2074616b653d506174682e726561645f62797465732c20657865637574655f72657461696e65645f7265616465723d46616c7365293a0a'},
           {'old_offset': 181862,
            'new_offset': 181893,
            'old_hex': '',
            'new_hex': '2020202020202020696620287479706528657865637574655f72657461696e65645f72656164657229206973206e6f7420626f6f6c0a202020202020202020202020202020206f7220657865637574655f72657461696e65645f72656164657220616e6420646f6d61696e20213d202761727469666163742d7465726d696e616c27293a0a20202020202020202020202072616973652056616c75654572726f72282763757272656e742072657461696e65642072656164657220726571756972657320697473206578706c6963697420657865637574696f6e20646f6d61696e27290a'},
           {'old_offset': 184430,
            'new_offset': 184689,
            'old_hex': '20202020202020202020202020202020666f72206e616d6520696e20282774657374732f6869615f636f6d706f6e656e745f617574686f72696e675f686973746f72792e7079272c0a',
            'new_hex': '20202020202020202020202020202020657865637574696e67203d20282774657374732f6869615f636f6d706f6e656e745f617574686f72696e675f686973746f72792e7079272c0a'},
           {'old_offset': 184671,
            'new_offset': 184930,
            'old_hex': '202020202020202020202020202020202020202020202020202020202027746f6f6c732f6869615f636f6d706f6e656e745f7265616465725f736f757263652e707927293a0a',
            'new_hex': '202020202020202020202020202020202020202020202020202020202027746f6f6c732f6869615f636f6d706f6e656e745f7265616465725f736f757263652e707927290a20202020202020202020202020202020696620657865637574655f72657461696e65645f7265616465723a0a2020202020202020202020202020202020202020657865637574696e67202b3d202852455441494e45445f434f4e54524f4c5f5245414445522c290a20202020202020202020202020202020666f72206e616d6520696e20657865637574696e673a0a'},
           {'old_offset': 186410,
            'new_offset': 186811,
            'old_hex': '202020202020202020202020202020202020202020202020202020202020202020202020666f72206e616d652c20287261772c206d6f64652920696e2073656c662e73746167655f7365616c65647d2c0a',
            'new_hex': '2020202020202020202020202020202020202020666f72206e616d652c20287261772c206d6f64652920696e20736f727465642872657461696e65645f73746167655f736f75726365732e6974656d732829297d2c0a202020202020202020202020202020202763757272656e745f657865637574696f6e5f7374616765273a207b6e616d653a207b2a2a5f70696e28726177292c20276d6f6465273a206d6f64657d0a20202020202020202020202020202020202020202020202020202020202020202020202020202020202020666f72206e616d652c20287261772c206d6f64652920696e2073656c662e73746167655f7365616c65647d2c0a'},
           {'old_offset': 195830,
            'new_offset': 196402,
            'old_hex': '2020202066697874757265203d204669787475726528726f6f742c20646f6d61696e290a',
            'new_hex': '2020202066697874757265203d20284669787475726528726f6f742c20646f6d61696e2c20657865637574655f72657461696e65645f7265616465723d54727565290a202020202020202020202020202020696620646f6d61696e203d3d202761727469666163742d7465726d696e616c2720656c7365204669787475726528726f6f742c20646f6d61696e29290a'}]}


def _store_test_entry_source(history, names):
    if STORE_TEST_ENTRY not in names:
        return {}, None, None
    raw = history.capture(history.root / STORE_TEST_ENTRY)
    if pin(raw) == STORE_TEST_ENTRY_ORIGINAL:
        return {}, None, None
    if pin(raw) != STORE_TEST_ENTRY_CURRENT:
        raise ValueError('retained Store test entry complete source is unreviewed')
    reader = history.capture(history.root / STORE_TEST_ENTRY_READER)
    reader_review = None
    if pin(reader) != STORE_TEST_ENTRY_READER_PIN:
        from tools import hia_frozen_component_sources as engine
        row = STORE_TEST_ENTRY_READER_SUCCESSOR
        current = {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}
        previous = {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
        physical_reader = reader
        engine_raw = history.capture(history.root / ENGINE)
        if (sha256(engine_raw).hexdigest() != ENGINE_SHA256
                or Path(engine.__file__).read_bytes() != engine_raw):
            raise ValueError('retained Store entry reader inverse engine changed')
        successor_review = None
        if pin(reader) != current:
            successor = STORE_TEST_ENTRY_READER_EXECUTION_SUCCESSOR
            selected = {'bytes': successor['new_bytes'], 'sha256': successor['new_sha256']}
            retained = {'bytes': successor['old_bytes'], 'sha256': successor['old_sha256']}
            if pin(reader) != selected or retained != current:
                raise ValueError('retained Store test entry complete reader changed')
            reader = engine.history_inverse(reader, successor, retained)
            if _forward_source_relation(reader, successor, engine) != physical_reader:
                raise ValueError('retained Store reader successor forward replay differs')
            successor_review = {
                'physical_current': selected, 'retained_reader': retained,
                'complete_inverse_and_forward_replay_verified': True,
                'historical_reader_executed_as_current': False,
            }
        if pin(reader) != current or previous != STORE_TEST_ENTRY_READER_PIN:
            raise ValueError('retained Store test entry complete reader changed')
        prior_reader = engine.history_inverse(reader, row, previous)
        reader_review = {
            'scope': 'EXACT_CURRENT_RETAINED_FIXTURE_READER_SOURCE_SUCCESSOR',
            'path': STORE_TEST_ENTRY_READER,
            'physical_current': pin(physical_reader),
            'current_reader_source_successor': successor_review,
            'complete_prior_comparison': pin(prior_reader),
            'complete_inverse_and_forward_replay_verified': True,
            'original_fixed_authority_changed': False,
            'historical_reader_executed_as_current': False,
        }
    from tests import hia_retained_caller_source_fixture as retained
    original, held = retained.original_test_source(
        history.root, STORE_TEST_ENTRY, raw, take=history.capture)
    if pin(original) != STORE_TEST_ENTRY_ORIGINAL:
        raise ValueError('retained Store test entry differs from its fixed original')
    return {STORE_TEST_ENTRY: original}, held, reader_review


COLD_COMPILER_SOURCE = 'tools/hia_cold_compiler.py'
COLD_COMPILER_ORIGINAL = {'bytes': 10691, 'sha256': '849366a2dba026adac77aa6f5105698982362d84c31d3f434e8cd4bdce802f0c'}
COLD_COMPILER_CURRENT = {'bytes': 10874, 'sha256': 'd5b1a0c3a7bf212afafae976705d1abf60679437d0febcefe93ad1dcb86aa38a'}


def cold_compiler_source_predecessor(raw):
    """Retain the exact old support source; current admission stays physical."""
    if pin(raw) != COLD_COMPILER_CURRENT:
        raise ValueError('retained cold compiler complete current source differs')
    current = b"def compiler_from_cold_report(cold_report, *, generation_index=None):\n    \"\"\"Return physical B3 only after complete admission and input readback.\"\"\"\n    try:\n        return read_cold_build_inputs(cold_report, generation_index=generation_index).compiler\n    except ValueError as error:\n        raise ValueError('a completed matching native cold qualification is required: '\n                         + str(error)) from error\n"
    original = b"def compiler_from_cold_report(cold_report, *, generation_index=None):\n    \"\"\"Return physical B3 only after complete admission and input readback.\"\"\"\n    return read_cold_build_inputs(cold_report, generation_index=generation_index).compiler\n"
    if raw.count(current) != 1:
        raise ValueError('retained cold compiler complete definition differs')
    restored = raw.replace(current, original, 1)
    if (pin(restored) != COLD_COMPILER_ORIGINAL
            or restored.count(original) != 1
            or restored.replace(original, current, 1) != raw):
        raise ValueError('retained cold compiler full inverse or forward replay differs')
    return restored


def _retained_cold_compiler_source(history, names):
    if COLD_COMPILER_SOURCE not in names:
        return {}, None
    actual = history.capture(history.root / COLD_COMPILER_SOURCE)
    if pin(actual) == COLD_COMPILER_ORIGINAL:
        return {}, None
    original = cold_compiler_source_predecessor(actual)
    return {COLD_COMPILER_SOURCE: original}, {
        'scope': 'EXPLICIT_RETAINED_COLD_COMPILER_SOURCE_DATA_ONLY',
        'source_path': COLD_COMPILER_SOURCE,
        'source_commits': {
            'original': 'b19e42128d7c485e1be613533c83b023c09f31f2',
            'current': '791509c6945046bec611ff0574832ffa24949551'},
        'complete_physical_current': pin(actual),
        'complete_retained_original': pin(original),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


# Only the explicitly selected retained original393 view uses this relation.
# Physical current tests and the current transport driver remain unchanged.
NATIVE_COLD_CI_SOURCE = 'tests/test_hia_native_cold_ci.py'
NATIVE_COLD_CI_PREDECESSORS = {'tests/test_hia_native_cold_ci.py': {'current': {'bytes': 16296,
                                                  'sha256': '5861cf4272985e830bad2bf946aedc506eb082860f000b47386d01bfc215071a'},
                                      'original': {'bytes': 16027,
                                                   'sha256': '8e714013a25b171f762af7740566f0d77ace3617c6987aa84f57ca942be6449a'},
                                      'splices': [{'current': 'import sys\n',
                                                   'current_offset': 399,
                                                   'original': '',
                                                   'original_offset': 399},
                                                  {'current': 'from tools import '
                                                              'build_hia_native_distribution as '
                                                              'distribution\n',
                                                   'current_offset': 475,
                                                   'original': '',
                                                   'original_offset': 464},
                                                  {'current': '                '
                                                              'self.assertEqual(kwargs["timeout_seconds"],\n'
                                                              '                                 '
                                                              'distribution.native_distribution_observer_timeout(cold_only=True))\n',
                                                   'current_offset': 11889,
                                                   'original': '                '
                                                               'self.assertEqual(kwargs["timeout_seconds"], '
                                                               '240)\n',
                                                   'original_offset': 11814},
                                                  {'current': '                    '
                                                              'self.assertEqual(kwargs["timeout_seconds"],\n'
                                                              '                                     '
                                                              'distribution.native_distribution_observer_timeout(cold_only=True))\n',
                                                   'current_offset': 15223,
                                                   'original': '                    '
                                                               'self.assertEqual(kwargs["timeout_seconds"], '
                                                               '240)\n',
                                                   'original_offset': 15053}]},
 'tools/qualify_hia_cold_native_transport.py': {'current': {'bytes': 17370,
                                                            'sha256': '80c649c91c05fff7b5d0990c385b47d36ab1d60a2cd97b3a4bd6f39d77effb42'},
                                                'original': {'bytes': 17175,
                                                             'sha256': '11294862bb036a924be011ccce0c64c9a2f2d77f9ad3e087e4003c266776104d'},
                                                'splices': [{'current': '            from '
                                                                        'tools.build_hia_native_distribution '
                                                                        'import '
                                                                        'native_distribution_observer_timeout\n'
                                                                        '            # The current '
                                                                        'replay constructs the native '
                                                                        'bootstrap before cold.\n'
                                                                        '            # Share its '
                                                                        'existing combined observer '
                                                                        'budget; the HIA cold owner\n'
                                                                        '            # still enforces '
                                                                        'all 60 phases and the original '
                                                                        '180+3 deadline.\n',
                                                             'current_offset': 12047,
                                                             'original': '            # Preserve the '
                                                                         'original complete cold-owned '
                                                                         '240-second cap,\n'
                                                                         '            # including '
                                                                         'source construction/export. '
                                                                         'The HIA qualification\n'
                                                                         '            # owner '
                                                                         'independently enforces all 60 '
                                                                         'phases and 180+3.\n',
                                                             'original_offset': 12047},
                                                            {'current': '                               '
                                                                        'timeout_seconds=native_distribution_observer_timeout(cold_only=True),\n'
                                                                        '                               '
                                                                        'environment=environment)\n',
                                                             'current_offset': 12634,
                                                             'original': '                               '
                                                                         'timeout_seconds=240, '
                                                                         'environment=environment)\n',
                                                             'original_offset': 12519}]},
 'tools/hia_cold_compiler.py': {'current': {'bytes': 10874,
             'sha256': 'd5b1a0c3a7bf212afafae976705d1abf60679437d0febcefe93ad1dcb86aa38a'},
 'original': {'bytes': 10691,
              'sha256': '849366a2dba026adac77aa6f5105698982362d84c31d3f434e8cd4bdce802f0c'},
 'splices': [{'current': '    try:\n'
                         '        return read_cold_build_inputs(cold_report, '
                         'generation_index=generation_index).compiler\n'
                         '    except ValueError as error:\n'
                         "        raise ValueError('a completed matching native cold qualification "
                         "is required: '\n"
                         '                         + str(error)) from error\n',
              'current_offset': 10315,
              'original': '    return read_cold_build_inputs(cold_report, '
                          'generation_index=generation_index).compiler\n',
              'original_offset': 10315}]},
 'tests/test_hia_store_file_capture_native.py': {'current': {'bytes': 15495,
                                                             'sha256': 'da0fdcb04d8efd1541f914e18465531e5d0559185c3a6d43ccda26e56126559e'},
                                                 'original': {'bytes': 14394,
                                                              'sha256': '43f3e5655b1a0e4f4e844f5fe28a38b6091263d5b41d86e1819c5f73c6a4685b'},
                                                 'splices': [{'current_offset': 638,
                                                              'original_offset': 638,
                                                              'current': 'from tools import '
                                                                         'qualify_hia_store_file_capture_observations_v3 '
                                                                         'as qualification\n',
                                                              'original': 'from tools import '
                                                                          'qualify_hia_store_file_capture_owned_fd_v2 '
                                                                          'as qualification\n'},
                                                             {'current_offset': 1890,
                                                              'original_offset': 1886,
                                                              'current': '            if name == '
                                                                         "'capture_path':\n"
                                                                         '                # The '
                                                                         'artifact-capture route '
                                                                         'retains the complete '
                                                                         'original\n'
                                                                         '                # under '
                                                                         'one explicit private '
                                                                         'name. Bind its whole '
                                                                         'current\n'
                                                                         '                # '
                                                                         'dispatch body before '
                                                                         'undoing only that '
                                                                         'definition-name edit.\n'
                                                                         '                '
                                                                         'self.assertEqual(sha256(original).hexdigest(),\n'
                                                                         '                    '
                                                                         "'41797a0b2e55a24cbdcb42dd8f8f07b55d4f79ee8900946f8bc0ddbce6d8e458')\n"
                                                                         '                '
                                                                         'retained=[n for n in '
                                                                         'tree.body if '
                                                                         'isinstance(n,ast.FunctionDef)\n'
                                                                         '                          '
                                                                         'and n.name == '
                                                                         "'_reference_capture_path']\n"
                                                                         '                '
                                                                         'self.assertEqual(len(retained),1)\n'
                                                                         '                '
                                                                         "original=b''.join(lines[retained[0].lineno-1:retained[0].end_lineno])\n"
                                                                         '                '
                                                                         "prefix=b'def "
                                                                         "_reference_capture_path('\n"
                                                                         '                '
                                                                         'self.assertTrue(original.startswith(prefix))\n'
                                                                         '                '
                                                                         "original=b'def "
                                                                         "capture_path('+original[len(prefix):]\n",
                                                              'original': ''},
                                                             {'current_offset': 5219,
                                                              'original_offset': 4329,
                                                              'current': '\n'
                                                                         '    def '
                                                                         'test_v3_public_observation_reader_negative_controls(self):\n'
                                                                         '        from '
                                                                         'tests.test_hia_store_file_capture_observations_v3 '
                                                                         'import '
                                                                         'exercise_controls\n'
                                                                         '        '
                                                                         'self.assertEqual(exercise_controls(self), '
                                                                         '38)\n'
                                                                         '\n',
                                                              'original': ''}]},
 'tools/build_hia_store_file_capture.py': {'current': {'bytes': 9425,
                                                       'sha256': '8054bdf0a808edef712b1171120854166975306908ef9030877851fd2e767842'},
                                           'original': {'bytes': 9143,
                                                        'sha256': 'f297be7d25d692944610306b37c4839feb9f0da64e8505071e56c80270a104b7'},
                                           'splices': [{'current_offset': 3526,
                                                        'original_offset': 3526,
                                                        'current': '    '
                                                                   "'tests/hia_store_file_capture_observer_v3.py',\n"
                                                                   '    '
                                                                   "'tools/read_hia_store_file_capture_observations_v3.py',\n"
                                                                   '    '
                                                                   "'tools/qualify_hia_store_file_capture_observations_v3.py',\n"
                                                                   '    '
                                                                   "'tests/test_hia_store_file_capture_observations_v3.py',\n"
                                                                   '    '
                                                                   "'docs/HIA_FILE_CAPTURE_OBSERVATIONS_V3.md',\n",
                                                        'original': ''}]}}


def original_native_cold_ci_source(name, raw):
    """Restore one complete fixed predecessor, checking inverse and replay."""
    if name not in NATIVE_COLD_CI_PREDECESSORS or type(raw) is not bytes:
        raise ValueError('original393 native-CI predecessor has another source domain')
    declaration = NATIVE_COLD_CI_PREDECESSORS[name]
    if pin(raw) != declaration['current']:
        raise ValueError('original393 native-CI complete current source changed: ' + name)
    parts, cursor = [], 0
    for row in declaration['splices']:
        offset = row['current_offset']
        current, original = row['current'].encode(), row['original'].encode()
        if offset < cursor or raw[offset:offset + len(current)] != current:
            raise ValueError('original393 native-CI inverse bytes differ: ' + name)
        parts.extend((raw[cursor:offset], original))
        cursor = offset + len(current)
    restored = b''.join((*parts, raw[cursor:]))
    if pin(restored) != declaration['original']:
        raise ValueError('original393 native-CI complete original source differs: ' + name)
    parts, cursor = [], 0
    for row in declaration['splices']:
        offset = row['original_offset']
        original, current = row['original'].encode(), row['current'].encode()
        if offset < cursor or restored[offset:offset + len(original)] != original:
            raise ValueError('original393 native-CI replay bytes differ: ' + name)
        parts.extend((restored[cursor:offset], current))
        cursor = offset + len(original)
    if b''.join((*parts, restored[cursor:])) != raw:
        raise ValueError('original393 native-CI replay is not the complete current source: ' + name)
    return restored


def _native_cold_ci_predecessor_sources(history, names):
    """Restore the complete original393 cold-driver and FileCapture source inputs."""
    if not set(NATIVE_COLD_CI_PREDECESSORS) <= set(names):
        raise ValueError('original393 native-CI view omitted a complete declared input')
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('original393 native-CI view imported another current reader')
    physical = {name: history.capture(history.root / name)
                for name in NATIVE_COLD_CI_PREDECESSORS}
    restored = {name: original_native_cold_ci_source(name, raw)
                for name, raw in physical.items()}
    return restored, {
        'schema': 'hepta.hia.original393-native-cold-ci-predecessor.v1',
        'scope': 'EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN',
        'reader': {'path': SELF, **pin(_EXECUTED_SOURCE)},
        'complete_physical_sources': {name: pin(raw) for name, raw in physical.items()},
        'complete_original_sources': {name: pin(raw) for name, raw in restored.items()},
        'complete_inverse_and_forward_replay_verified': True,
        'original_test_methods_changed': False,
        'original_mocked_cold_observer_seconds': 240,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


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
                         project_qualifier_caller=False, project_caller_entries=False,
                         project_artifact_inventory=False, project_delivery_source9=False,
                         project_native_cold_ci=False):
    """Materialize an explicitly selected prior domain and retain actual inputs."""
    if type(project_registration) is not bool:
        raise ValueError('Store registration view must be explicitly boolean')
    if type(project_store_sources) is not bool:
        raise ValueError('retained Store source projection must be explicitly boolean')
    if type(project_qualifier_caller) is not bool:
        raise ValueError('qualifier caller projection must be explicitly boolean')
    if type(project_caller_entries) is not bool:
        raise ValueError('original caller entry projection must be explicitly boolean')
    if type(project_artifact_inventory) is not bool:
        raise ValueError('Artifact inventory projection must be explicitly boolean')
    if type(project_delivery_source9) is not bool:
        raise ValueError('Delivery Source9 projection must be explicitly boolean')
    if type(project_native_cold_ci) is not bool:
        raise ValueError('original393 native-CI projection must be explicitly boolean')
    if project_native_cold_ci and (project_artifact_inventory or project_delivery_source9
                                   or project_qualifier_caller):
        raise ValueError('original393 native-CI cannot mix a different retained domain')
    if project_delivery_source9:
        if any((project_registration, project_store_sources, project_qualifier_caller,
                project_caller_entries, project_artifact_inventory)):
            raise ValueError('Delivery Source9 cannot mix another source projection domain')
        from tools import hia_delivery_source9_history as delivery
        with delivery.original_source_view(root, destination, names, take=take) as result:
            yield result
        return
    if project_artifact_inventory:
        if any((project_registration, project_store_sources,
                project_qualifier_caller, project_caller_entries)):
            raise ValueError('Artifact inventory cannot mix another source projection domain')
        from tools import hia_artifact_inventory_source_history as artifact
        with artifact.original_source_view(root, destination, names, take=take) as result:
            yield result
        return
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
    store_test_sources, store_test_history, store_test_reader_review = ({}, None, None)
    unified_sources, unified_review = ({}, None)
    component_sources, component_history = ({}, None)
    scoped_sources, scoped_review = ({}, None)
    scoped_reader_sources, scoped_reader_review = ({}, None)
    bootstrap_sources, bootstrap_review = ({}, None)
    proof_sources, proof_review = ({}, None)
    release_install_sources, release_install_review = ({}, None)
    cold_support_sources, cold_support_review = ({}, None)
    if project_store_sources:
        store_sources, store_review = _retained_store_sources(history, names)
        store_test_sources, store_test_history, store_test_reader_review = _store_test_entry_source(history, names)
        unified_sources, unified_review = _unified393_sources(history, names)
        component_sources, component_history = _original_component_entry(history, names, unified_review)
        scoped_sources, scoped_review = _scoped_source_predecessors(history, names, unified_review)
        scoped_reader_sources, scoped_reader_review = _scoped_reader_predecessor(
            history, names, scoped_sources, scoped_review)
        bootstrap_sources, bootstrap_review = _bootstrap_source_predecessor(history, names)
        proof_sources, proof_review = _retained_proof_caller_source(history, names)
        release_install_sources, release_install_review = _retained_release_install_source(history, names)
        cold_support_sources, cold_support_review = _retained_cold_compiler_source(history, names)
    scoped_review_before = json.dumps(scoped_review, sort_keys=True)
    scoped_reader_review_before = json.dumps(scoped_reader_review, sort_keys=True)
    bootstrap_review_before = json.dumps(bootstrap_review, sort_keys=True)
    proof_review_before = json.dumps(proof_review, sort_keys=True)
    release_install_review_before = json.dumps(release_install_review, sort_keys=True)
    cold_support_review_before = json.dumps(cold_support_review, sort_keys=True)
    unified_review_before = json.dumps(unified_review, sort_keys=True)
    component_review = component_history[2] if component_history is not None else None
    component_review_before = json.dumps(component_review, sort_keys=True)
    store_review_before = json.dumps(store_review, sort_keys=True)
    store_test_review = store_test_history.report if store_test_history is not None else None
    store_test_review_before = json.dumps(store_test_review, sort_keys=True)
    store_test_reader_review_before = json.dumps(store_test_reader_review, sort_keys=True)
    qualifier_sources, qualifier_history = ({}, None)
    if project_qualifier_caller:
        qualifier_sources, qualifier_history = _qualifier_caller_sources(history, names)
    qualifier_review = qualifier_history['review'] if qualifier_history is not None else None
    qualifier_review_before = json.dumps(qualifier_review, sort_keys=True)
    class_sources, class_review = ({}, None)
    if project_caller_entries:
        class_sources, class_review = _caller_class_sources(history, names)
    class_review_before = json.dumps(class_review, sort_keys=True)
    native_ci_sources, native_ci_review = ({}, None)
    if project_native_cold_ci:
        native_ci_sources, native_ci_review = _native_cold_ci_predecessor_sources(history, names)
    native_ci_review_before = json.dumps(native_ci_review, sort_keys=True)
    destination = Path(destination).absolute()
    destination.mkdir(mode=0o700, exist_ok=False)
    expected = {}
    for name in names:
        if type(name) is not str:
            raise ValueError('original source view has a non-string source name')
        actual = history.capture(history.root / name)
        raw = qualifier_sources.get(name, store_sources.get(name,
            history.prior_sources.get(name, proof_sources.get(name,
                release_install_sources.get(name, actual)))))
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
        if name in scoped_sources:
            raw = scoped_sources[name]
        if name in scoped_reader_sources:
            raw = scoped_reader_sources[name]
        if name in bootstrap_sources:
            raw = bootstrap_sources[name]
        if name in cold_support_sources:
            if name in qualifier_sources and raw != cold_support_sources[name]:
                raise ValueError('retained cold support and qualifier source views differ')
            raw = cold_support_sources[name]
        if name in native_ci_sources:
            if raw not in (actual, native_ci_sources[name]):
                raise ValueError('original393 native-CI and another source projection differ')
            raw = native_ci_sources[name]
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
    record = history.review()
    record['caller_source_view_history'] = (caller_history['review'] if caller_history is not None else None)
    record['journal_caller_source_history'] = (journal_history['review'] if journal_history is not None else None)
    record['retained_store_source_history'] = store_review
    record['retained_store_test_entry_source_history'] = store_test_review
    record['retained_store_test_entry_reader_source_history'] = store_test_reader_review
    record['retained_unified393_source_history'] = unified_review
    record['retained_scoped_source_history'] = scoped_review
    record['retained_scoped_reader_source_history'] = scoped_reader_review
    record['retained_bootstrap_source_history'] = bootstrap_review
    record['retained_proof_caller_source_history'] = proof_review
    record['retained_release_install_source_history'] = release_install_review
    record['retained_cold_compiler_source_history'] = cold_support_review
    record['retained_original_component_reader_history'] = component_review
    record['caller_qualifier_source_history'] = qualifier_review
    record['original_caller_class_source_history'] = class_review
    record['original_native_cold_ci_source_history'] = native_ci_review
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
        if (json.dumps(release_install_review, sort_keys=True) != release_install_review_before
                or json.dumps(record.get('retained_release_install_source_history'),
                              sort_keys=True) != release_install_review_before):
            raise ValueError('retained release-install source history review changed')
        if (json.dumps(proof_review, sort_keys=True) != proof_review_before
                or json.dumps(record.get('retained_proof_caller_source_history'),
                              sort_keys=True) != proof_review_before):
            raise ValueError('retained proof caller source history review changed')
        if (json.dumps(store_test_reader_review, sort_keys=True) != store_test_reader_review_before
                or json.dumps(record.get('retained_store_test_entry_reader_source_history'),
                              sort_keys=True) != store_test_reader_review_before):
            raise ValueError('retained Store test entry reader review changed')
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
        if (store_test_history is not None or unified_review is not None or component_history is not None
                or scoped_review is not None or bootstrap_review is not None
                or cold_support_review is not None):
            _terminal_physical(history)
        if json.dumps(record.get('retained_original_component_reader_history'), sort_keys=True) != component_review_before:
            raise ValueError('unified original393 component reader review changed')
        if json.dumps(record.get('retained_scoped_reader_source_history'), sort_keys=True) != scoped_reader_review_before:
            raise ValueError('original393 scoped reader source review changed')
        if json.dumps(record.get('retained_scoped_source_history'), sort_keys=True) != scoped_review_before:
            raise ValueError('original393 scoped source review changed')
        if json.dumps(record.get('retained_bootstrap_source_history'), sort_keys=True) != bootstrap_review_before:
            raise ValueError('original393 bootstrap source review changed')
        if json.dumps(record.get('retained_cold_compiler_source_history'), sort_keys=True) != cold_support_review_before:
            raise ValueError('retained cold compiler source review changed')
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
        if json.dumps(record.get('original_native_cold_ci_source_history'), sort_keys=True) != native_ci_review_before:
            raise ValueError('original393 native-CI source relation changed during its fixed controls')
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
        record['actual_after'] = history.review()['complete_physical_sources']
        if store_review is not None:
            store_review['terminal_reread_identical'] = True
        record['terminal_reread_identical'] = True


# Complete F9 native repair and additive cold entry relations. The immutable
# original readers and fixtures remain unchanged; this data selects source tests only.
COLD_NATIVE_SOURCE_ENTRY_INPUTS = {'tests/test_hia_seed_cold_direct_backend.py': {'bytes': 12044, 'sha256': 'f8e309b5c3738e5fdd69a337f63273d6984af9d59b8675b9b4866dbc1f8825ff'}, 'tests/test_hia_seed_cold_sha_backend.py': {'bytes': 9078, 'sha256': 'f3329082fe757ea13882dfa0fdb58c18809f8feb5539d846e3d7ee1c96454c28'}}
COLD_NATIVE_SOURCE_PRIOR = {'docs/HIA_SELFHOST_CORE_SUPPORT.json': {'bytes': 372420, 'sha256': 'c5bfe7546b87c9ef37f4268b1f364c512d1f72b30b6ecb10113ee6fc93e40b9f'}, 'examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta': {'bytes': 287070, 'sha256': 'c4e8518190c702d11c5958e9d3fb50f2f3c6ed8f050b9949bfc0a08da29303b1'}, 'examples/hia_bootstrap/source_core_edit_link.hepta': {'bytes': 356937, 'sha256': '9c840729b3838aaadd2c3e8c8e4c1b3af8e28163f70a1749029a8b25cd4bf427'}, 'examples/hia_bootstrap/source_filter_member.hepta': {'bytes': 465633, 'sha256': '14bfd83f88f26550fa66f67ef9be961bf7fa7e1d81b73e3a433d1bce69ca42ae'}, 'tools/hia_cold_direct_profile_history.py': {'bytes': 5994, 'sha256': 'abad77f8b590ee8d52e6e5d17936b8fd8433849f4d7a63b1f58bf4671bafc8f4'}, 'tools/hia_cold_register_source_history.py': {'bytes': 6859, 'sha256': '967b5c2f29467111442608355db1fafb42198309d840cac6e44df4c7b29d28e8'}, 'tools/hia_core_edit_build_object.S': {'bytes': 60461, 'sha256': '4162815817acec62157a5632a98604aafb1afcce6aac99aaaae21a01c7c4bb44'}}
COLD_NATIVE_SOURCE_CURRENT = {'docs/HIA_SELFHOST_CORE_SUPPORT.json': {'bytes': 372420, 'sha256': '9a19ce0acbc7e241b3a95f27fa1b7a385a38f6f5d69f1b689d0434c340fed453'}, 'examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta': {'bytes': 287030, 'sha256': '9d14f8414beb607a9f13b697d8661b63ff7abe79213a2b83c78114d67d925f59'}, 'examples/hia_bootstrap/source_core_edit_link.hepta': {'bytes': 356935, 'sha256': '6b39b24e6f9d8015f11d08545945c33409984e40f065b34389e5209343656e98'}, 'examples/hia_bootstrap/source_filter_member.hepta': {'bytes': 467211, 'sha256': '2f3e45be14a68843a4159bfe1c7f58e11558b0a8a44be2764d5302abb629d86c'}, 'tools/hia_cold_direct_profile_history.py': {'bytes': 6381, 'sha256': '0b61838a40da8aea29ae73045efd8c6b75b6892bd03325535c0c5d5ce7dc93ca'}, 'tools/hia_cold_register_source_history.py': {'bytes': 7249, 'sha256': '15ddaf94aad12eed2a6de783c820d41c4023ad6800284d56382bcfe8670e647f'}, 'tools/hia_core_edit_build_object.S': {'bytes': 60549, 'sha256': '45efed807fd4a88bc4efa72ea5663267f52cab2d3c7ef25447d107c63996a48e'}}
_COLD_NATIVE_SOURCE_RELATIONS_SHA256 = 'f425d33c7861335ebf32f0e6060798d3bf16191f93fcae83b171d37db12c9505'
_COLD_NATIVE_SOURCE_RELATIONS_ZLIB = (
    'eNrtPWmPJbeN/2U+O7YO6sq3wPEiBow4sL3ALhaLRp2ZTuzpwUw7m8Dwf1+SYlW/J7K75woWC8SD8XRXSRQl8Sal+uXFfvvj9vbF'
    'b395sd4tb7/4w9e/u/n+q2/+7Q/ffv/DzZfffvfVzff//qc/ffvdD5//5e3dK2r28udXf8X2//XLi1fb/9y83P7+4rcvYssQfYSc'
    'Y439p5BTDjFHF0v2+D7j08hPGj4BbJfxj+cnMeN/1I56xYItArf2MeD7GqlJwX89Q4aYGQK1StgvxfbiM0bmbt/fbvcvfutrdTl9'
    '9uLux1UQRACAoCs29gyoRcdAHQ5BCHv8DQHh34rtaDqEFA6A7TK2ybHjmQj1TNOiNwF7NJxwQ8SpiUOUHb4HQh3f4BOetH/RkblG'
    '8NfPrtaQhosECrsSsgSx8Uo5RDDxCnr83fE0gNHF/+Ow9B89J2Qq9wVG2yHOiaHidPBNwzcJoTtGjZ7R6mWacKzDGoaaW3CXa4jd'
    'I28vbinNjgFX+osbR39oawKhQytNbQkR/Jc2GTeTiCPT8LT+vJi0/pk2tdAa0l4gVNwfXgKcGMIjQsr4NsQyrGFHcFjDvlG8OkxL'
    'RC80WGXEiaJos5NsWOJtL0xDlVvTu8QIOEaE2jMtEwIIh6aYeFsDUytRb5BdQjBqDQu46zXsrJG5Q2R2IWoKvBFMa4wubT0ReWIS'
    'CLxBzCzMJtSmMPIEhVa38KT79Gj9gdvSM+rfnxPCSa0hITisYaJhO6Ez92beBs+ohs5IHYVIPE4rRshGnkRfSxqa0ArMRlEmEphq'
    'gXnXM2R+yVSbGcXKCF6uYAQXAIYVzEJDif9PYgNnysACPy2CVKQ5M0sQKwDTKDFZ/zf29eGnjIRQsefN9szJnTwi71kg5If16+j9'
    '+t8d6fkf9yRJYwlAnEOP3r6cQsqIdpt8WzY3LfNStgB+jlNLeyj75OcyxZrw7573tOa2+znXtjocbsEB9m2FFGXgYQh6dA6xpHnf'
    'SoI817K0bY9lh5Dr7HckiCX5sPq9hDm6OW/L7J33cdvyvrS4gZvb/uLXz15sf59+eo364IuXt9PNfHd3//b+zfT6i+XuzXazrbf3'
    'X7y6++n21fTjzfzzLY49rdPr++3N5y+31/fTo8ohsiA69iyL6HEsijrvj8InutquNp1kVjxojIU4aYnC4ofEA21wGzcHgQykDYwF'
    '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'
    'TbGlcBs0FBjbYz6eMHgO/0IGBrJAQFzoGRobDpn2ah5pvxwVf+sweJ9pXvw2UCuE1XjdKpPtMcoi7LMjRi1OneRZDGR+vjLGLH4J'
    'k0wmlH8OC5wTrQn97k/B4/Bf2j/Eh2cfmZ3gXXB+wKozI4+0vR+MJ+aNPyOxCaywFjIAPU6uEVW+A2QWNR+/M25Sgbzrk78qPtdG'
    'EYKu0ChA3Jw9RYXArSgltim0CWnKQdqQ6Zc8lzTn2sK8otsYEsrpxS1pTctW1qXFZboWIA8onQNM87SWstc5NbdtdUVuy1taPVrl'
    'ea44CMqLCm2HFaVrnD2KrXlHWefnaV/qDob4eLP9GSXG9uZGok//kh//kh//f+QHBQUZGhkd//dSJNf0lClCrwcpUvjTLldSxKd1'
    'nfYG07T6sG1rmPK6lRoXdNxX8As4tMjWXJ0LFU0QlENhXvat5uKQtst+LUUeUHoIYecypyXsgb7p5OkT5iE7tBvTihJj2mcIvqEr'
    'hjYNuGVa8gaw7rCgWdjWULc6SpEjSzj/fEuTnf+C9sjn3z8uPnALkV1hxoVNxRG7nwxHCz717eykSOzOIgYZXUg0XRJ8JtYlm3od'
    'BAr1J3tzy7Rh9BtDKhxBLl2MEBkBixQSIQ5HXgkfjlyw/UsRZ6Uo/HWNntIU+H5UFS6pXSalsK3VlX2FqdZ5gQ1Nv7BNiWonMlqc'
    'YZnmsMYFrcOQAMrqXVlybC1PULdhlx0c52sfRuCDHKn6Mi3bkukb7gg8hqlVbD7hRnvUCmhbTtPS2oT/bcFPDq3dBeYZUFngPr+a'
    '7m//tt28/Rkbvn179wa3+6efbu95H9F4nVEN7Shd2x5WZJnFefRCvFvqtk6+pH1jFnn95vbuVDAngLihspwnpGMUW7tHCqxoZId1'
    'wf1L29LmadlbrlTx8HZ5uf00YR/OhnyOZPc5Ka/fdOx+82a7n25fbetv+hD4+4/44u7V53/z3Pnu9YZ9v/qPP33z9Zdf/3Dz3Vc/'
    '/O7rP371+5svv/3m9zfff/vv33351c0PX33/w/c33/7xm//ELj+/Wl5Or/68rTe4uvc326v7N7e0zL+8oN/ffsFPifjfIn9emeGI'
    '9F+3V6uoT9kdjzSOqvzcmb1uyF7IgxR52dK+rrmhN1d2+gxsxF8qoABY0flApk5zm6HmvM6LR78BBdDODPgYIjiKjUVzpV4igTZI'
    'czXsG3LDNtFNTWHdJ7evc6qLr9W1ve7bjHYKSYK8xbVs6AshSyRYAkqBX3/9X+ihg2c='
)
COLD_NATIVE_SOURCE_DOMAINS = {'cold-sha': {'reader': 'tools/hia_cold_direct_profile_history.py', 'reader_pin': {'bytes': 5994, 'sha256': 'abad77f8b590ee8d52e6e5d17936b8fd8433849f4d7a63b1f58bf4671bafc8f4'}, 'fixture': 'tests/fixtures/hia_cold_direct_profile_history_v1.json', 'fixture_pin': {'bytes': 1727687, 'sha256': '2d6b2fd85f306fad69f9cf9047eb444c808f877750415e81d69a37a4b0d06aae'}, 'test_pin': {'bytes': 8841, 'sha256': 'b3447b9c634660e0bb7d4295a4dba482f5be981716be357b0fb21da015371cdd'}, 'original_test_count': 10, 'method_ids': ['_hia_cold_direct_original_tests.ColdShaBackendSourceTests.test_complete_original_admission_and_unmodified_functions', '_hia_cold_direct_original_tests.ColdShaBackendSourceTests.test_exact_parent_and_generated_source', '_hia_cold_direct_original_tests.ColdShaBackendSourceTests.test_original_native_author_budgets', '_hia_cold_direct_original_tests.ColdShaBackendSourceTests.test_private_scratch_spans_fit_original_one_mib', '_hia_cold_direct_original_tests.ColdShaBackendSourceTests.test_unknown_parent_and_duplicate_function_refuse', '_hia_cold_direct_original_tests.ColdToolchainProfileCacheTests.test_all_unaffected_stage_bytes_and_publications_preserved', '_hia_cold_direct_original_tests.ColdToolchainProfileCacheTests.test_complete_predecessor_and_exact_source_inverse', '_hia_cold_direct_original_tests.ColdToolchainProfileCacheTests.test_original_and_current_sha_emissions_are_both_executed', '_hia_cold_direct_original_tests.ColdToolchainProfileCacheTests.test_post_cold_rebuild_independently_constructs_current_profile', '_hia_cold_direct_original_tests.ColdToolchainProfileCacheTests.test_same_profile_reuses_its_own_live_image']}, 'cold-direct': {'reader': 'tools/hia_cold_register_source_history.py', 'reader_pin': {'bytes': 6859, 'sha256': '967b5c2f29467111442608355db1fafb42198309d840cac6e44df4c7b29d28e8'}, 'fixture': 'tests/fixtures/hia_cold_register_source_history_v1.json', 'fixture_pin': {'bytes': 2726919, 'sha256': '1dc9cc1cb296444aaa3ac660ced9f173fcb6d2724eb19796d9c1916d21c32ee7'}, 'test_pin': {'bytes': 11340, 'sha256': '644434a357de63fabdf9e925289613d357ee0eb1b8abb9a8f87d441e0b8ce36d'}, 'original_test_count': 12, 'method_ids': ['_hia_cold_register_original_tests.DirectBackendSourceTests.test_actual_native_author_stays_inside_original_budgets', '_hia_cold_register_original_tests.DirectBackendSourceTests.test_complete_original_qualifier_is_recovered_without_losing_cases', '_hia_cold_register_original_tests.DirectBackendSourceTests.test_exact_qualified_source_and_entire_parent_inverse', '_hia_cold_register_original_tests.DirectBackendSourceTests.test_original_admission_and_every_unmodified_function', '_hia_cold_register_original_tests.DirectBackendSourceTests.test_unknown_parent_and_successor_are_rejected', '_hia_cold_register_original_tests.DirectConstructionTests.test_all_three_compiler_profiles_execute_and_the_current_image_is_selected', '_hia_cold_register_original_tests.DirectConstructionTests.test_exact_preseed_source_and_both_complete_earlier_domains_remain_admitted', '_hia_cold_register_original_tests.DirectConstructionTests.test_post_cold_build_constructs_the_current_backend_from_original_roots', '_hia_cold_register_original_tests.DirectSourceAuthorityTests.test_complete_current_git_and_descriptor_capture', '_hia_cold_register_original_tests.DirectSourceAuthorityTests.test_complete_original_source_suite_has_an_explicit_historical_domain', '_hia_cold_register_original_tests.DirectSourceAuthorityTests.test_every_predecessor_path_is_required_at_the_same_current_count', '_hia_cold_register_original_tests.DirectSourceAuthorityTests.test_exact_current_domain_extends_the_complete_1900_path_predecessor']}}
_COLD_NATIVE_SOURCE_DOMAINS_SHA256 = 'f389288aa0dbf288e2cda98438106be07c4508a1489eba8235baef42ed829433'


def _cold_native_source_relations():
    """Read the fixed whole-source inverse without executing stored source data."""
    import base64
    import zlib
    raw = zlib.decompress(base64.b64decode(_COLD_NATIVE_SOURCE_RELATIONS_ZLIB, validate=True))
    if sha256(raw).hexdigest() != _COLD_NATIVE_SOURCE_RELATIONS_SHA256:
        raise ValueError('cold native complete source relation changed')
    value = json.loads(raw, object_pairs_hook=_pairs)
    if (set(value) != {'schema', 'scope', 'prior_source_commit', 'native_successor_commit', 'files', 'unchanged_test_entries'}
            or value['schema'] != 'hepta.hia.cold-native-retained-source-relation.v1'
            or value['scope'] != 'EXPLICIT_RETAINED_COLD_SOURCE_TESTS_ONLY'
            or value['prior_source_commit'] != '3e183ba800074f108388e12dc7225ec9bacf9682'
            or value['native_successor_commit'] != '0afa6b0eefc799f2d55fc0173110c8eda175fe0a'
            or set(value['files']) != set(COLD_NATIVE_SOURCE_PRIOR)
            or set(COLD_NATIVE_SOURCE_CURRENT) != set(COLD_NATIVE_SOURCE_PRIOR)
            or value['unchanged_test_entries'] != COLD_NATIVE_SOURCE_ENTRY_INPUTS):
        raise ValueError('cold native complete source relation scope changed')
    for name, row in value['files'].items():
        if (COLD_NATIVE_SOURCE_PRIOR[name] != {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
                or COLD_NATIVE_SOURCE_CURRENT[name] != {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}):
            raise ValueError('cold native fixed source endpoints changed: ' + name)
    return value


def _cold_native_source_predecessors(history):
    """Bind the complete native/reader tuple and every unchanged test entry."""
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('cold native source supervisor differs from its complete source')
    relation = _cold_native_source_relations()
    engine_raw = history.capture(history.root / ENGINE)
    if sha256(engine_raw).hexdigest() != ENGINE_SHA256:
        raise ValueError('cold native immutable inverse engine changed')
    namespace = {'__name__': '_hia_cold_native_source_inverse',
                 '__file__': str(history.root / ENGINE), '__package__': None}
    exec(compile(engine_raw, str(history.root / ENGINE), 'exec', dont_inherit=True), namespace)
    entries = {name: history.capture(history.root / name) for name in COLD_NATIVE_SOURCE_ENTRY_INPUTS}
    if ({name: pin(raw) for name, raw in entries.items()} != COLD_NATIVE_SOURCE_ENTRY_INPUTS
            or any(history._initial[name][1] != 0o644 for name in entries)):
        raise ValueError('cold native complete unchanged test entry differs')
    physical = {name: history.capture(history.root / name) for name in COLD_NATIVE_SOURCE_PRIOR}
    if any(history._initial[name][1] != 0o644 for name in physical):
        raise ValueError('cold native complete source mode changed')
    observed = {name: pin(raw) for name, raw in physical.items()}
    if observed == COLD_NATIVE_SOURCE_CURRENT:
        prior = {name: namespace['history_inverse'](
                    raw, relation['files'][name], COLD_NATIVE_SOURCE_PRIOR[name])
                 for name, raw in physical.items()}
        selected = 'complete-reviewed-successor'
    elif observed == COLD_NATIVE_SOURCE_PRIOR:
        prior = dict(physical)
        selected = 'complete-original-tuple'
    else:
        raise ValueError('cold native source tuple is mixed or unreviewed')
    return prior, {
        'schema': relation['schema'], 'scope': relation['scope'],
        'prior_source_commit': relation['prior_source_commit'],
        'native_successor_commit': relation['native_successor_commit'],
        'selected_source_tuple': selected, 'physical_sources': observed,
        'unchanged_test_entries': {name: pin(raw) for name, raw in entries.items()},
        'complete_prior_sources': {name: pin(raw) for name, raw in prior.items()},
        'fixed_relation_sha256': _COLD_NATIVE_SOURCE_RELATIONS_SHA256,
        'complete_inverse_and_forward_replay': True,
        'physical_capture_rewritten': False,
        'prior_projection_is_physical_source': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


def cold_predecessor_suite(loader, root, domain):
    """Run the original cold suite through its unchanged reader and fixed fixture.

    This outer view binds complete current native, reader and test-entry bytes. The
    original reader subsequently constructs its existing, deeper predecessor.
    No original method, fixture expectation, reader or time budget is changed.
    """
    import tempfile
    import types
    import unittest

    if domain not in COLD_NATIVE_SOURCE_DOMAINS:
        raise ValueError('unknown retained cold source domain')
    specification = COLD_NATIVE_SOURCE_DOMAINS[domain]
    specification_raw = json.dumps(specification, sort_keys=True)
    expected_domains = sha256(json.dumps(COLD_NATIVE_SOURCE_DOMAINS,
        sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if expected_domains != _COLD_NATIVE_SOURCE_DOMAINS_SHA256:
        raise ValueError('retained cold complete domain specification changed')

    class RetainedColdSourceSuite(unittest.TestSuite):
        def __init__(self):
            self.physical = PhysicalHistory(root, Path.read_bytes)
            self.prior, source_review = _cold_native_source_predecessors(self.physical)
            actual_reader = self.physical.capture(self.physical.root / specification['reader'])
            reader = self.prior.get(specification['reader'], actual_reader)
            if pin(reader) != specification['reader_pin']:
                raise ValueError('retained cold original complete reader differs')
            fixture = self.physical.capture(self.physical.root / specification['fixture'])
            if pin(fixture) != specification['fixture_pin']:
                raise ValueError('retained cold original complete fixture differs')
            data = json.loads(fixture, object_pairs_hook=_pairs)
            names = [row['path'] for row in data['files']]
            if names != sorted(set(names)):
                raise ValueError('retained cold original complete source set differs')
            # The selected authority and reader are outer support inputs; the
            # original reader still selects its exact unchanged inner file set.
            names = sorted(set(names) | {specification['reader'], specification['fixture']})
            self.temporary = tempfile.TemporaryDirectory(prefix='hia-current-cold-source-')
            self.view = Path(self.temporary.name)
            self.expected = {}
            self.view_history = PhysicalHistory(self.view, Path.read_bytes)
            self.retained = None
            try:
                for name in names:
                    actual = self.physical.capture(self.physical.root / name)
                    raw = self.prior.get(name, actual)
                    mode = self.physical._initial[name][1]
                    path = self.view / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open('xb') as stream:
                        stream.write(raw)
                    path.chmod(mode)
                    if self.view_history.capture(path) != raw:
                        raise ValueError('retained cold outer source readback differs')
                    self.expected[name] = (raw, mode)
                module = types.ModuleType('_hia_current_cold_original_reader')
                module.__file__ = str(self.physical.root / specification['reader'])
                exec(compile(reader, module.__file__, 'exec', dont_inherit=True), module.__dict__)
                self.retained = module.predecessor_suite(loader, self.view)
                pending, identities = [self.retained], []
                while pending:
                    item = pending.pop()
                    if isinstance(item, unittest.TestSuite):
                        pending.extend(reversed(list(item)))
                    elif isinstance(item, unittest.TestCase):
                        identities.append(item.id())
                    else:
                        raise ValueError('retained cold original suite contains a non-test')
                if (identities != specification['method_ids']
                        or len(identities) != specification['original_test_count']
                        or self.retained.countTestCases() != len(identities)):
                    raise ValueError('retained cold original method identity inventory differs')
                self.source_history = {
                    'scope': 'EXPLICIT_RETAINED_COLD_SOURCE_TESTS_ONLY', 'domain': domain,
                    'physical_root': str(self.physical.root), 'outer_view': str(self.view),
                    'native_source_relation': source_review,
                    'original_reader': {'path': specification['reader'], **pin(reader)},
                    'original_fixture': {'path': specification['fixture'], **pin(fixture)},
                    'original_method_ids': identities, 'original_method_ids_unchanged': True,
                    'physical_sources': {name: {**pin(raw), 'mode': mode}
                                        for name, (raw, mode) in self.physical._initial.items()},
                    'prior_sources': {name: {**pin(raw), 'mode': mode}
                                      for name, (raw, mode) in self.expected.items()},
                    'terminal_reread_identical': False,
                    'current_product_execution_qualified': False,
                    'whole_native_stack_qualified': False,
                }
                self.review_raw = json.dumps(self.source_history, sort_keys=True)
                self.verify_sources()
                super().__init__([self.retained])
            except BaseException:
                if self.retained is not None:
                    self.retained.temporary.cleanup()
                self.temporary.cleanup()
                raise

        def verify_sources(self):
            if (json.dumps(COLD_NATIVE_SOURCE_DOMAINS[domain], sort_keys=True) != specification_raw
                    or json.dumps(self.source_history, sort_keys=True) != self.review_raw):
                raise ValueError('retained cold original source review changed')
            prior, review = _cold_native_source_predecessors(self.physical)
            if (prior != self.prior
                    or review != self.source_history['native_source_relation']):
                raise ValueError('retained cold current source relation changed')
            _terminal_physical(self.physical)
            _terminal_physical(self.view_history)
            if self.view_history.captures != {name: row[0] for name, row in self.expected.items()}:
                raise ValueError('retained cold outer source inventory changed')
            present = {path.relative_to(self.view).as_posix()
                       for path in self.view.rglob('*') if not path.is_dir()}
            if present != set(self.expected):
                raise ValueError('retained cold outer source namespace changed')

        def run(self, result, debug=False):
            try:
                self.verify_sources()
                return super().run(result, debug=debug)
            finally:
                try:
                    self.verify_sources()
                    self.source_history['terminal_reread_identical'] = True
                finally:
                    self.temporary.cleanup()

    return RetainedColdSourceSuite()


# The normal job-control author now consumes the already reviewed operator-cwd
# source. Retained cold suites keep their complete original source domain through
# this additional, fixed whole-byte relation; no product executes this view.
_JOB_CONTROL_COLD_RELATION_SHA256 = "9c37f43f8e5ab8b22a5dce92cb64d8a13a490a71ac4fca1e15b2844a6644686a"
_JOB_CONTROL_COLD_RELATION_ZLIB = (
    'eNrtvW2PJDlyJvhf6vNoxvlOzreFdg4rQFgJGi1wh8Wi4KTT1S31dA26Sm8Q5r8fSffMyjRGuLml0SPzcF2D6arI9KCZ0x4aaWYP'
    'yf/6NK/f8i+ffv9fn5Yv6evv/sff/LfPf/zD3/5f/+Pv/viPn//67/7hD5//+L/+/u//7h/+8bf//PXLz/Wx+J/f8tdPv1dOajn9'
    '5tPXH2Zp7Kfff8o5mGjmNUhr52SMcc5FF1OwKUs7L8L6OboknJ6dDGqJk8pu9bNNfhYmq09/+c2n/B/zn/78U/76ux9+nD/HL1++'
    'ff32y/zn36Uvv+TPefnx2+9+/vKnH3+ef/oc//XHn5bP8zL/uSj/2x/yn7/NL3ST3k3qpW5hEXr1WuiYo53cHFahog1u8daKaNW6'
    'ujlmF6RQs4xeJeeF0It1S5BmNeFAt1/yT3n+mj9//Tb/U/78z1/i5/Tl52+/fPnp87+J35ZHv35bXmgWpHThhWIq2RDSFOU8zfOi'
    'hUghB5WCnyYbYhJSKy1lFMFbHZRdtFJO+WDzKktfhum0Yl+//OsvKX/97bev//ZCHSGFlOaFPlIZE4qKPsawzianopD3SgrvzLQG'
    'HYy2WeqUbIxrFG7NBQbLpLNIq80pHeizafD52Zaff/rx53/pTKeMDeqlRjaqEKXOdg2Ln4RZhVgmb7QJ2iSl9BSC11lP62RNVLp0'
    'TjZyCuVf1tgcPK7R+uNPBUSf/5T/FG9gSVsnhXjZRavK2sQs9Gy912rWwoS4lh5wq/FZCGN8nGY/64I26axejJrkHKOV5Q1s66Jv'
    'X778tGmTvhQcLz/+ktO3z3/+5UvRJX/+4cev37788p+//fN/vtDDKv9Siyla4VURMi1FVJ5lmLNTkzZ5XXyxjjPR+iDjMikljVEm'
    'TcksJmW3pAKw+YYWv+R/KoJLT+z9clONYu6X+BVmWcqQ1wW8Qua8yNku2ZUB5OVU4Jz0JNW82AJn6UtHlJeQMa3ZWzdlq90K1XjC'
    'xja+v8R/Lv3y2z++7IbJvFKgvnAuwHDromfvY9J5Lf4lz8ZaJW0xiUxzlEsZ0mXMGK3dIiaXrArBztrnT38pGsS8FskDfGCYRUh5'
    'mlMs4qQWUc3BrNKts4huVt6U/692NYstHqgaqAwdpVNBcXkJbf5/4wOVfukDxeqMlHUIL7n4HReKCYOIYfKLmvKS9Jx8nLOclNMF'
    'QZNcos+Td/NUJhihBvhAYV/o43J5a+mX4lnqpOVcQVCOKdscq0jh8uyKVmKRQS8Fx7NIUQaXpiXGaOzyqw/81Qf+f88H1l7/SnCB'
    'P/zrz/9Snv/f//Xp5/zvn3/I/1FxqlRpVIXy92RlES3K36L8rzg5JZQoPw/WlCdU/Zfyqnio+g0ry2ehiltQBc2qflOWz/UJWz6X'
    '55VtbdQ/rvzfl59Zu72eVK61Nkkpk5TWOF8kloFpU/m3kqv1NtgyaIqU4nuddsWNuKKbm+Ra/jb1ufKpjBWz1t+Vb7v67/Lz5Kxd'
    '6jedsbr+1GmZt/bak2VtVpxl1cGWtysYb29WFlFFQ6Pqe9d/F4vb+v6+/LYsjm35b9G3vkf9VN/Ct+9N9Z1qP6n6rq5809U+rH1T'
    '/q/Ls6K4hvqu5e/6uQ710pa+8M2L/yg/KwtOa269edG8fGN/D120M+VNTNO39EXrj9I3VjRL2vK56Ft+X96v9kRFSv1W+V7tp9B+'
    'WxGgyjdsQ0r97rShqrRRMGJN6z3f+kVe9+ZuKjaX5XPR8abNTXsjV/Vo6N2sYct7FC9cLVf0rn1TPFTFcHs+WNswLxqOG/LLM7UB'
    '3/42rQ3Tfuuqva1s40e0kVR/XkdJ7YnxNs/lp7qsB2z7jSvtmPr0zXcXzQr1PTbti4e3stmlvHMdwc1qoo3sbdT69m61N0L5iW1W'
    'n1RofkG1MaEKCrZ/b7/ZcF5Hgmlo8la19y+yL3h37erfxtU+T860vijfuYl51yxh6t92ezdX32p7fyua3qLZtD639057k7Ajur7X'
    '1HykaYivtrVbj7bRI1rPyOYBal+L2nZ7rsgd/fYF6e0bRYFbttZVGyuaNlWHKlXvfktUxFc01J9W27V+Ec3+vo2GzYJebbqH5q9r'
    'H7nWG7V13fpg+38dF22GaL1SvcpwnLfflTco36zvUZ4vvzNOtjaVbc/KXFza7t+aD6+jseq7+brNKrbZqFq2zWsbTttPpzZubeuR'
    'DRPbfLjNELp5hul5dJd3rD+3u79ruJ+sbv7BP/Ltn34nlypv+3n1CtUHPPeHau9c5x/Z7Fdx4euM3cZxm+vavBfaTGC3N2rewjVE'
    'mDbL117U26gp/6q/354ufq2tIZrtm1uYVMNL66PN4b9Df7RvtM8vesI2j2ebpat2tVfaDNjmN998vWjv0bBdZ8D2G6f2FcA+cmTD'
    'um0znmjzSZspmvdsPbKtd9qYq32vmtfQ79IT39/ebd66zXrVJxertreTDcmy9Y14mtGefZnZ+ut55hBPs2jzMHV0mLYK0m21N20+'
    'VrUVVQVDm1vb2Br/9sXn5zr/2eXOSsc1b97UbX7QtDdob9/0bysZq9sqxbYVq3jGR303o9T+brLNDNtKyTQP03puQ0ftHbt5TbvP'
    'idXm4+2tmu+5+a4Nd9V7++at9bbCaSN22i1qduu29VnDd13XbOv26hPqe9aZb+u3+u/ac2LHimo9ta33am/Z1ke6raPNBaNcNSTb'
    'upbbP6f6/bbe279x0+am+aZNW99WuK6O1rZGNW2lr9qMrlvf+Lb+ndoz22pY7fNE82gNu3abJNuaVzSs+N3ibptL2rNt7aXce/TD'
    'tuav7blws0+2FXtonrnhpI3vba1u2rq+rV4bBvbPDfEtc622mbJ+1z2ta5XYZ1XZWnZtdbz3VBv1oq2fZVsxmAv6ZHV1plOtndy+'
    'afd3lZul6kxXx3jD6+65m6dX+9zv25vJFuO55qW21UFoo8Vus17DzeYbbbO0a3O+a7+rfaK3yKm9dkWe+vSbFlx/Wdev+dun30sb'
    '9GR+86kmKraAu3WTa5Nx7Z6pQUm3xdQWYoa6TNuWpPvy3LcF+VQB2oJK0ZZ0cpuKWtBWl2YNhG1AN3fVYF1DFLHBezPSrwH3rwH3'
    'rwH3rwH3rwH3rwH3rwH3rwH3rwH3rwH3rwH3rwH3rwH3rwH3GwNu196gxp/bSmBq5WS9r+7aW1ZUt9VLm/22mW6LS5uPM3b7r95H'
    'UJ01N7RM7Xei9U6LB9sqQe++s7alP23B9euA+y//ZwvDAemn/mgc+XETDETUHz2CW3SSv3Or5B/Km0wv/mivgxY6l/8vFWlTml7/'
    'AZ+VfP25zgolJiprADW10WDavCho+CtzinJTP/5uPPtCBtRN5ru6iQt0q//avn+k03JXJ3mBTnMdrTYfaaT8XY3UBRqV6Kmtk/d4'
    'sfxEldi5eNQynMVhz6139dTj9XRTy1PE+tM3YsxcoFX146WFfaa5Z9H7Y9JeoFNdjrS53rU547i/1HRXN3eJbqZOOuUzMgoO7Ogv'
    '0qv015v9V7hCp9pWjWFe6bScHoXiCo+/P1OjqeVIrwPMiyu8/fZEWfeV31Y/5l75oAloYyOAvZgO/9gZ/ECD38NZWRHbw/5AeQtT'
    'niDKy0x5kihvZcpTNHluYsrTRHmCKc8Q5UmmPEuUp5jyHFGeZsrzRHmGKS8Q5VmmvJkozzHlRaI8T5SHtS8QeYEpTxDlzUx5kigv'
    'MuUporzElKeJ8hamPEOUl5nyLFHeypTnaPL8xJTnifIEU14gypNMeTNRnmLKI/obj4wfb197kC6r5JGskrskq/SqYm9bZqT9trEY'
    '6vq+/FS3zGd75jmjey+WTZfkl85o2XJNW73pfK5CiUtyT6/1fZNmcr4iB+VqXmKrw9uDSPJ8hkKzdHnOmu/8qJot1ATr2SsyTUCv'
    'E7Y81DFekXl6raNzrbIc95EQWgxe2yyjo33Wdq9MlhbCGzOKjFwU0K+N39aT7k4+FswVHlsrTIgv1p0vJs0NHostkbW1d0x5xFyB'
    '90x5xFyBD0x5xFyBn5nyiLkCH5nyiLkCn5jyiLkCvzDlEXMFnriW91j/YWvBlSmPGGuGiSmPGGsGwZRHjDWDZMojxppBMeURY82g'
    'mfKIsWYwTHmOhteA6BeWD1kBb2yLuo7Zq36tzlDXOq9qbosVb1zxcyKUufysrgg3xuPS2O6irr7a+roygEJt940r/gF18MYxyW3l'
    'Fdq/0xtr8mqMLvv6dK1rwLI+DBsz8k12G1Drbmvm0mbjMVUGX8Va3pi8z+x9umYD6t1PyCrxkWwr+Y1tLtpuknCMqGur3nc0q6v5'
    '2pJAdBNXRBqIbrbtRVFvRpq/ULMTTJmDODxcptmt+IxSaZ6u0uxulmA57/FH1MEPtHOdRUFPBWzmnpCZG64kiJFfwCIFZCUfAlMe'
    'MbINM1MeMbINkSmPGNmGxJRHjGzDwpRHjGxDZsojRrZhZcojRrbzxJRHrILPgimPWAWfJVMesQo+K6Y8YhV8JkZ+AcMHEvnNhimP'
    'mJmYLVMeMTMxO6Y8YmZi9kx5xMzEHJjyiJmJeWbKI2Ym5siUR6yCz4kpj1gFnxemPGIVfM5MecQq+Lwy5WFVcGy+oq63/Nj2obqd'
    'f+fqb5D1MFd/gcwXXP0tsr7m6i+R+Yerv0PW61z9FTKfcfX3yPqfqz82P3L1D0g8wdXfIPMtV/8ZiU+4+ltk/ubqH5F4h6u/Q9YD'
    'XP0TEh5w9ffI+oKr/4LEY1z9A7Je4eqfkfiOq/+MrH+4+q9IvMjVPyLrKYGEm+D32TArax0LfuTe0nuZzMq0a/t8NMrIOsgEX6bf'
    'vgOwPPvWPYDyMt32HWQOy+xfuuP0jm7P+7VqHr3VuVo19VBPc1dPfb2eN/eVnWegDqvGObXtzX1Zh2v/lq0G/XT+Vf0dzpi9z2G0'
    '1+q7V6br3xqx+n0d3cU6nt6tqsJdHf0FOr6ukZH24B8wucPVmu7ndO29elg1u++RBtb07upZsVlZAerFKSL3NLUHmopHaFq+ZSor'
    '+KjSF7FMLZa4BjN/JGbisUQ4lpmJiimPWOmLmimPmHmKhimPWOmLlimPWOmLjimPWOmLnimPWOmLgSmPWOmLM1MesdIXI1MesdIX'
    'E1MesdIXF6Y8YqUvEjPxEfNfSCY+rkx5xEpfmpjyiJW+JJjyiJW+JJnyiJW+pJjyiJW+pJnyiJW+ZJjyiJW+ZJnyiJW+5JjyiJW+'
    '5JnyiJW+FJjyLq70iYysX5ntQ/Z0HJ3JX5H1MFf/iMwX3PYnZH3NbT8h8w+3fYGs17ntL8h8xm1fIut/bvsZmR+57SsknuC2vyLz'
    'Lbd9LD5htg/VTaPHl0HiHa7+AlkPcPW3SPzE1V8i6wuu/g6Jx7j6K2S9wtXfI/EdV39s/cPVPyDxIld/g6yn4PhA1mdL/viVvu85'
    'TaestnHPZm51C4XUWe7n28Ul+r0+M1W33HDbZVRrLm/UVF6vKdyp+MY6y4hzZ1/Z9qh2dajjfVzqi3WUp6x9Xz9zsX7n9nBdWu87'
    '1M9v9ZRWQw1v7EN3sY5132xlGfj3q/Wd02+vSxtktNyvl4frNXX7uS+H1TN1348POb32SMczewvNgX7iYv0ap6SdtHNY20vEs2wT'
    'cnZpIubeE/Ms27Qw5RFreykz5RFre2llyiPW9paJKY9Y21sEUx6xtrdIpjxibW9RTHnE2t6imfKItb3FMOURa3uLZcoj1vYWx5RH'
    'rO0txNx7Yp5luwSmPGJtb5mZ8oi1vSUy5RFre0tiyiPW9paFKY9Y21syUx6xtresTHnE2l6emPKItb0smPKItb0smfKItb2smPIu'
    'ru1BrmAanFvUmH/n6h+Q9TBXf4PMF1z9Z2R9zdXfIvMPV/+IrNe5+jtkPuPqn5D1P1d/j8yPXP0XJJ7g6h+Q+Zarf0biE67+MzJ/'
    'c/VfkXiHq39E1gPc9ickfuK2n5D1Bbd9gcRj3PYXZL3CbV8i8R23/Yysf7jtKyRe5La/IuspuEsPiR/K+oNX27uf05wuz2juN5gi'
    'VYr7e1SuzrnWm8P1fn+0Rs7yvJ+7lhdr2e5sRHYk3bfyxdW80+fn37fyxbW8571nZ+6UuK+luV7L07Xb+/ul7AO0fD7hH90nd3/M'
    'uMv1bN97o3YXV/ba+cEC6bv7ddGLq3nO1T1n2E2UV5/D2bEwqpdeWlX51g5Nyo7CK24fftl/pLspM/G+iYzcL5CJ+fbMvG8iO6Y8'
    'Yj0ve6Y8Yj0vB6Y8Yj0vz0x5xHpejkx5xHpeTkx5xHpeXpjyiPW8nJnyiPW8vDLlEet568SUR6znrYIpj1jPW4n59sy8L2RVTHnE'
    'et6qmfKI9bzVMOUR63mrZcoj1vNWx5RHrOetnimPWM9bA1MesZ63zkx5xHreGpnyiPW8NTHlEet568KUd3E9z0hk/cptPyP+ndu+'
    'QtbD3PZXZL7gto+tr5ntQ3Oug/P1xiDrda7+ApnPuPpbZP3P1V8i8yNXf4fEE1z9FTLfcvX3SHzC1R+bv7n6ByTe4epvkPUAV/8Z'
    'iZ+4+ltkfcHVPyLxGFd/h6xXuPonJL7j6u+R9Q9X/wWJF7n6B2Q9BeeHfPz7ED/kfXf38pqk0+bgvvDBlTyo26k9UAe3y8kLdLq1'
    'y+Sh5292GrXqodv2s63bncjOtZuvrRJvvJ9Zj9fz9F3l9zFmLtBqP+/1zae92gt0erp9UteTANG663RXN3eJbifP0Dywo79Ir3oy'
    '7lv9V7hCp+283uM628EovKTOtj9jaktvrv9d4O1pVbUVOTsb/ulmbY3kcRWxPexPn3XkySNW1Ur/8eQRq2qlfZ48YlWtfObJI1bV'
    'JsOUR6yqTZYpj1hVmxxTHrGqVlbxPHnEqtoUmPKIVbVpZsojVtWmyJRHrKqVmZYmb0Xax05YXJjyiFW1KTPlEatqJUznySNW1cTE'
    'lEesqgnBlEesqgnJlEesqgnFlEesqgnNlEesqgnDlEesqgnLlEesqgnHlHdxVc0mxGMy23ce8e9c/RdkPczVPyDzBVf/jKyvufrP'
    'yPzD1X9F1utc/SMyn3Hbn5D1P7f9hMyP3PYFEk9w21+Q+ZbbvkTiE277GZm/ue0rJN7htr8i6wFu+1j8xGy/Ww6MHl8Gice4+gtk'
    'vcLV3yLxHVd/iax/uPo7JF7k6q+Q9RS0jz/+vbevJXZVtX698np6u7/vh5NjzS2/u9/RZVtlqP227o1rmft2umTN4odTu5Pu3zcm'
    'Ltay1dqc3j6d3vMl7uorh+n7Js3gCe5janCu1mWEksooe5BJP1+h0Sxd6lly8qmOW1qt1VLKjr37p0eaYXqdsOWhjvGujnaUjs61'
    'e+viPhJCq0HUNsvoaJ+f98OVFsIbK6qMWhzQr43f1pPuTj0azh3h2Ld2gST0xTA2JuYyu/awP1BeZMoj1kpEYsoj1krEwpRHrJWI'
    'zJRHrJWIlSmPWCuRE1MesVYiBVMesVYiibnMbvwTc+1SMeURc+1SM+URc+3SMOURc+3SMuURc+3SMeURc+3SM+URc+0yMOVhuXZu'
    'LGSR+ZPbfkb8A7d9h8zH3PZXxN9w2/fI/M5sH6aa5eBciQ/IeoGrv0D8IVf/GVl/cPWXiH/l6h+R9QxXf4X4a67+CVkfcfXH/D9X'
    '/wVZb3H1N8h8IrrcwuHv4Y6iLVdlZPm/a7kq0flraP9b31+10E4bnU2J8Wvmy2gdTAn4zVr+tZb/lWhVq/ZzoVP5XGPOPT4sMWzl'
    'BZdIc0Rr3QxMjNC6HsT+wB5LiAVWogWAh4U80ec+m0s/yNYva+s5ufWTabe1vO6t8tkYXz7XPlbl++Ubh/YY1nZnHWJ82fUu1Tr5'
    '2DrwBEHMOvCIPnh7WWWS2mSt9XaFNw2R80J3W+p6lRjVdr1C7FU1Hfcq3OeG9apYulXX6zH01E+v7ibqbqxXLuynHSWb6k4N026F'
    'qbnlV71NbgX2tyJG2Wpi9rdE+jsTfczUrVIO+/v4fClar1Pb6vqemAHo+o7a9xrpe0nE+nxsi66/es48rb9PfL/rY2IWousjah9b'
    'JEsD/NtecYt1ltJz6WPVRdXH1YWjekWtRJW+cuHd6g4fYo7p+jAR+vBmzefdKoUAHcrRcvIdOuFoIeaYuvaINQgVmPKINQg1M+UR'
    'axCKuILv7EnMKavElEfMKauFKQ/LKYM1rUJWe0Ki/iWU2UTU9VH5d10r5QEny4tDHfk3N4ijvMmAk/3FUd5kwM0H4ijvOeBkfHGU'
    '9+xm6BXBvP51hn73GVq86wz9prlYT8S5eD2eizU1Mlt5c7GWTHnEuVgrpjziXKyJ9U898eZibZjyiHOxtkx52FzMv2Hn0nkSjpfR'
    '8yTEz+h5Eo4HP/jEI4iPbqsliIo0shbt4LhzR02R1LIFkC/V5e9p/gPWYzv5xFgCvh/UxyN7ffXMXPuqY/1Fn98l9VenH7Qvko+G'
    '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'
    '07l0noTjZfQ8CfEzep6E48EPPt8I4qPbagmiIo2sRTs47txRUyS1bAHkS3X5e5r/gPXYTj4xloDvB/XxyF5fPTPXvupYf9Hnd0n9'
    '1ekH7YvkoyFdwK3a6KRt25MjbuOv3ekjvi/d9X13dei226nj9/yROe3yX3+G778cv7/r+D2AviFyPcFfo7ymN/7px5dXKrUq+OrN'
    'E1tAiXWNeX86xPkJVVrE+akCpkNyaVr3P9ookUL0zw5gnYz2dRW9tmdK6yo/f9OHpOs38lK+1aTp6CvDNsUnfGmdZMjz1o5Xq1+L'
    'MK+z3uV5X4/GWr2PTyv/8lthvqM+mSJHPJ8HpcvvXdifzeFJc518yK79N5fnl1CW4/t76xienfTiF//9N0XQ8+9E9k8+u2mZqx5P'
    'p+KpV9Kf7s7Rory/rW3G9F1a+VwWifXbT0M4PvuO+LxKqZquuf1Xwr5ZIuib/FQra/3hdJBFbnl3tz0Xn2OaHKR/liSffiby88/U'
    '88/088/008+e9mvG58Mjv5/yGP1zXqxoW/4fOwRmGoMQehjowbrPC+KB+TciiSMP2Xlc4goX5sP7zWjMGQroI5Abmo0YO0NB/UVf'
    'PyD1F9Sv6y/FwxvUB36GeBOjTzQE+nf2ADOSwWoPN2uRetYlaK8rrs4ehhiRIis2Q8y+wt0iXXvU7LVG2iOuKOG9NV17RIY/5Dd0'
    '7c1E/QzSHnFFKBzSXiLvaDhubyG2h71vJtojIe1R/Xs8bs8SM0ASa08Q9bNIe0T/LBekPUXULyDtaVp7kGHZtUf0fwJrj+j/YDUC'
    'Pm6B/5PI/AbnB+jfoX+G/hX6R+jfoH+C/gX6Bzi+4fiE4wuOD4hviE+IL4gPaF9oHzifwflI6eP5APrzzh87xB8axB9FxB9YZDwG'
    '2ngQ8ni9aInVXyOQDII7Xu/Y8LYMk1Za3+SjwPFKnG+hvl17xPkW9mc3/hNtfQv7C74f1A++j0V2ZFliNVcjfNPu/aD985vWu6uO'
    'u/35p+WIQ30crX043i2yQ3OrSMll4zeVvxuLr/z9gsUnF2f7lb0lrlysOB5ZjhmZQn2sOPY0bnBk6pDI1BFXPg6JTB0zMoX6OCQy'
    'tYNrMVB/h0Sm7k2RaWMOliBYmc4e1MgU8fSOuDLTyErUUSNTZCXpiJGpRiI1R4xM4V3aXXvUmRKJxB11pkQiP0eMTC0SCbmFvDI4'
    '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'
    'Q05bQmLwhJ3LTuXIgTU8vGXjbv+PZEKearuzLDG2Tg+OrW1G9IWWfadz2rveH8eEuNPyp998+vLT8vnLun7N3z79vo7gv/yf33z6'
    'Of/75/if3/LX8iMpXdh+8vWHWRr76fefVLIhpCnKeZrnRQuRQg4qBV9Dk5iE1EpLGUXwVgdlF63KUs8Hm1cZXen8Xep3CUpvP/ku'
    'QazOSKmndVpyjMGFvM5BxDD5RU15SXpOPs65TPWVju1Ll0afJ+/myUUn1Ke//OZT/o/5T3/+KX/93Q8/zp/jly/fvn77Zf7z737J'
    'P+X5a/789dv8T+W/X/71l5S//vbb13/79Pv/+vTDv/78L0Wl//1f7YV/yP9RdLkzBuYt/9j4BHUngJmCUqr8d6yFHiqz1c7cxnEv'
    '67Lq252zetv/8mlDwRNWhAjG7XbbO+reRHC12u9qIDCEtm4Bg0hIIaUBo0gqY0IZXL7ge51NTmUYea+k8M5Ma9DB6GJ+nZKNcY3C'
    'rdlJvUw6i1TEpvR6FFURwoJh5LJerPTLFMIirC+hdZpzTNnmWEeKcHl2ZTCJRQZduiPPIkUZXJqWGKOxy6e/lHH0488/518+l2Ez'
    'f/vxy8/fG6/XMS1KpdqZpV9zXEtP1nst7VRealFxFVYEsQa1FqlelVcQi3JLFDIFM5mi/59/+fHLL/sY/Jy+/OlPP5Ye/BTi4kvX'
    '+NUXAVnMKeqwRq1zsZYqfRLL2Pelf0oDX9MP+U9z+c4P+c/f5t+Wkf7bf/4S/yp9+fnbL19++qtf8rf5x5/zUn7w0/JXm5y/enqT'
    '3/6baC18+XMuDfzh//77v/2bv/6bf/z8D3/4x//2N//zD//981//3d/+989//Lv/9Q9//YfP//iHP/7jHz//3f/82/+nfOVff04/'
    'zD//U14+l57/9jkXWT9WE/zXp/r56+/aT6vT+ZrLM1X05+XHX3L69rlo/i/55+W3f/7P+vSz5SZdxtH3fvVZTSGaVJ1mNutSYuW5'
    'eNAyGKVT5YPX8xoWE6K3zsQQtbd2KW539aXD1rX6vruKFCm3tQiT8y+VUEoWZysL6ExBiVCl7WWdp3WJxifh/RRWv+ZojAqLL0ZR'
    'i8sFmaF4C52kL8j5y/8Ll6Lpuw=='
)
_JOB_CONTROL_SUPERVISOR_PREFIX = {"bytes": 248209, "sha256": "1303059019370e914a0024b6e91c41bebbb7c1e0ab879b4d3f0862f9e9d61606"}
_JOB_CONTROL_COLD_FILES = {
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "examples/hia_bootstrap/release_stage_job_control_v1.hiastd",
    "examples/hia_bootstrap/release_stage_sources.tsv",
}
_retained_pre_job_control_cold_source_predecessors = _cold_native_source_predecessors


def _job_control_cold_source_relation():
    import base64
    import zlib
    raw = zlib.decompress(base64.b64decode(_JOB_CONTROL_COLD_RELATION_ZLIB, validate=True))
    if sha256(raw).hexdigest() != _JOB_CONTROL_COLD_RELATION_SHA256:
        raise ValueError("job-control complete cold source relation changed")
    relation = json.loads(raw, object_pairs_hook=_pairs)
    if (set(relation) != {"schema", "scope", "prior_source_commit", "files",
                          "before", "after", "unchanged_test_entries", "inner_relation_sha256"}
            or relation["schema"] != "hepta.hia.job-control-retained-cold-source-relation.v1"
            or relation["scope"] != "EXPLICIT_RETAINED_COLD_SOURCE_TESTS_ONLY"
            or relation["prior_source_commit"] != "9bd85598f825de1acb49fb44ec65346ebac88949"
            or set(relation["files"]) != _JOB_CONTROL_COLD_FILES
            or relation["unchanged_test_entries"] != COLD_NATIVE_SOURCE_ENTRY_INPUTS
            or relation["inner_relation_sha256"] != _COLD_NATIVE_SOURCE_RELATIONS_SHA256):
        raise ValueError("job-control cold source relation scope differs")
    names = set(COLD_NATIVE_SOURCE_CURRENT) | _JOB_CONTROL_COLD_FILES
    if (set(relation["before"]) != names or set(relation["after"]) != names
            or {name: relation["before"][name] for name in COLD_NATIVE_SOURCE_CURRENT}
                != COLD_NATIVE_SOURCE_CURRENT):
        raise ValueError("job-control complete cold source endpoint set differs")
    for name in names:
        if name in relation["files"]:
            row = relation["files"][name]
            if (relation["before"][name] != {"bytes": row["old_bytes"], "sha256": row["old_sha256"]}
                    or relation["after"][name] != {"bytes": row["new_bytes"], "sha256": row["new_sha256"]}):
                raise ValueError("job-control fixed cold source endpoint differs: " + name)
        elif relation["before"][name] != relation["after"][name]:
            raise ValueError("job-control undeclared source change: " + name)
    return relation


def _job_control_cold_source_predecessors(history):
    """Keep both earlier tuples and bind every byte of the added generation."""
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
            or pin(_EXECUTED_SOURCE[:_JOB_CONTROL_SUPERVISOR_PREFIX["bytes"]])
                != _JOB_CONTROL_SUPERVISOR_PREFIX):
        raise ValueError("job-control cold source supervisor differs from its complete source")
    relation = _job_control_cold_source_relation()
    inner = _cold_native_source_relations()
    physical = {name: history.capture(history.root / name) for name in relation["before"]}
    if any(history._initial[name][1] != 0o644 for name in physical):
        raise ValueError("job-control complete cold source mode differs")
    observed = {name: pin(raw) for name, raw in physical.items()}
    earlier = {name: COLD_NATIVE_SOURCE_PRIOR.get(name, wanted)
               for name, wanted in relation["before"].items()}
    if observed in (relation["before"], earlier):
        return _retained_pre_job_control_cold_source_predecessors(history)
    if observed != relation["after"]:
        raise ValueError("job-control cold source tuple is mixed or unreviewed")
    entries = {name: history.capture(history.root / name) for name in COLD_NATIVE_SOURCE_ENTRY_INPUTS}
    if ({name: pin(raw) for name, raw in entries.items()} != COLD_NATIVE_SOURCE_ENTRY_INPUTS
            or any(history._initial[name][1] != 0o644 for name in entries)):
        raise ValueError("job-control complete unchanged cold test entry differs")
    engine_raw = history.capture(history.root / ENGINE)
    if sha256(engine_raw).hexdigest() != ENGINE_SHA256:
        raise ValueError("job-control cold immutable inverse engine changed")
    namespace = {"__name__": "_hia_job_control_cold_source_inverse",
                 "__file__": str(history.root / ENGINE), "__package__": None}
    exec(compile(engine_raw, str(history.root / ENGINE), "exec", dont_inherit=True), namespace)
    inverse = namespace["history_inverse"]
    intermediate = dict(physical)
    for name, row in relation["files"].items():
        intermediate[name] = inverse(physical[name], row, relation["before"][name])
    if {name: pin(raw) for name, raw in intermediate.items()} != relation["before"]:
        raise ValueError("job-control inverse did not restore its complete preceding source tuple")
    prior = dict(intermediate)
    for name, row in inner["files"].items():
        prior[name] = inverse(intermediate[name], row, COLD_NATIVE_SOURCE_PRIOR[name])
    if {name: pin(raw) for name, raw in prior.items()} != earlier:
        raise ValueError("job-control composed inverse did not restore the complete retained tuple")
    return prior, {
        "schema": relation["schema"], "scope": relation["scope"],
        "prior_source_commit": inner["prior_source_commit"],
        "intermediate_source_commit": relation["prior_source_commit"],
        "inner_native_successor_commit": inner["native_successor_commit"],
        "selected_source_tuple": "complete-reviewed-job-control-generation",
        "physical_sources": observed,
        "unchanged_test_entries": {name: pin(raw) for name, raw in entries.items()},
        "complete_intermediate_sources": {name: pin(raw) for name, raw in intermediate.items()},
        "complete_prior_sources": {name: pin(raw) for name, raw in prior.items()},
        "fixed_relation_sha256": _JOB_CONTROL_COLD_RELATION_SHA256,
        "inner_relation_sha256": _COLD_NATIVE_SOURCE_RELATIONS_SHA256,
        "complete_inverse_and_forward_replay": True,
        "physical_capture_rewritten": False,
        "prior_projection_is_physical_source": False,
        "current_product_execution_qualified": False,
        "whole_native_stack_qualified": False,
    }


_cold_native_source_predecessors = _job_control_cold_source_predecessors


# Preserve the complete F11 supervisor above. The current capsule-role sources
# enter their exact predecessor only for the unchanged historical source tests.
_WORKER_CAPSULE_ROLE_HISTORY = 'tools/hia_worker_capsule_role_history.py'
_WORKER_CAPSULE_ROLE_HISTORY_PIN = {'bytes': 362144, 'sha256': 'dd1020f18cf3ac3cc0241c2ccd605bf08dbeca0ce74f3cd14588f994a2b3e817'}
_retained_pre_capsule_role_cold_source_predecessors = _cold_native_source_predecessors


def _worker_capsule_role_history_module(history):
    raw = history.capture(history.root / _WORKER_CAPSULE_ROLE_HISTORY)
    if (pin(raw) != _WORKER_CAPSULE_ROLE_HISTORY_PIN
            or history._initial[_WORKER_CAPSULE_ROLE_HISTORY][1] != 0o644):
        raise ValueError('complete capsule-role source history module differs')
    namespace = {'__name__': '_hia_worker_capsule_role_history_bound',
                 '__file__': str(history.root / _WORKER_CAPSULE_ROLE_HISTORY),
                 '__package__': None}
    exec(compile(raw, namespace['__file__'], 'exec', dont_inherit=True), namespace)
    if history.capture(history.root / _WORKER_CAPSULE_ROLE_HISTORY) != raw:
        raise ValueError('capsule-role source history changed after import')
    return namespace


def _capsule_role_cold_source_predecessors(history):
    module = _worker_capsule_role_history_module(history)
    return module['cold_predecessors'](
        history, globals(), _retained_pre_capsule_role_cold_source_predecessors)


def worker_capsule_predecessor_suite(loader, root):
    history = PhysicalHistory(root, Path.read_bytes)
    module = _worker_capsule_role_history_module(history)
    return module['original_worker_suite'](loader, root, globals(), history)


_cold_native_source_predecessors = _capsule_role_cold_source_predecessors


# Keep the full F12 supervisor and helper domain. The additive Store-module
# history has its own complete byte identity and retains the original loader.
_WORKER_STORE_MODULE_HISTORY_PIN = {'bytes': 402384, 'sha256': 'b8dcb828a7387e24ac9dd4b1869936b6cf2e690647b2be3b4c210db4c07a05ef'}
_retained_pre_store_module_history_module = _worker_capsule_role_history_module


def _worker_capsule_role_history_module(history):
    raw = history.capture(history.root / _WORKER_CAPSULE_ROLE_HISTORY)
    if pin(raw) == _WORKER_CAPSULE_ROLE_HISTORY_PIN:
        return _retained_pre_store_module_history_module(history)
    if (pin(raw) != _WORKER_STORE_MODULE_HISTORY_PIN
            or history._initial[_WORKER_CAPSULE_ROLE_HISTORY][1] != 0o644):
        raise ValueError('complete Store-module source history module differs')
    namespace = {'__name__': '_hia_worker_store_module_history_bound',
                 '__file__': str(history.root / _WORKER_CAPSULE_ROLE_HISTORY),
                 '__package__': None}
    exec(compile(raw, namespace['__file__'], 'exec', dont_inherit=True), namespace)
    if history.capture(history.root / _WORKER_CAPSULE_ROLE_HISTORY) != raw:
        raise ValueError('Store-module source history changed after import')
    return namespace
