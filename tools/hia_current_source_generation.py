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
SOURCE8_DISPATCH_BINDING_READER_PIN = {'bytes': 15108, 'sha256': '28356140232e96337b8172ad2465210b8c6467a59f61d2b9175f81cc95b5bbf1'}
STORE_REGISTRATION_READER = 'tools/hia_store_registration_source_history.py'
STORE_REGISTRATION_READER_SHA256 = 'f7b11b7c81e256304da56adda48b6ba1f0087654662653e45a64f6be84ed2cb2'
REGISTERED_STORE_READER_CURRENT = {'bytes': 48443, 'sha256': '8d667378649fd825414026a5dacff11d001be9e497d6da4b362e15612f1c5426'}
CURRENT = {
    SERVICE: {'bytes': 274230, 'sha256': '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525'},
    REGISTRY: {'bytes': 35618, 'sha256': '747c63098d9989971e40d737d7c1ffd96caa60b6095d8dc0d1015dcbe08cfb37'},
    BUILDER: {'bytes': 30952, 'sha256': 'd0e5f770166ed9bfb7834ccc1834404d50b1f2b7ff4e1b6172ca113813ce03f8'},
    VERIFICATION_TEST: {'bytes': 18906, 'sha256': 'ab20469d9dcf60b3e021a32303ddcae5fc1a89fd9f5574fb1a45619c4c4d3571'},
}
MERGED_SERVICE = {'bytes': 280037,
    'sha256': 'dab69c23852ed03c337fe44ff9eeb77086a97bc9931d0f9856f850229464c5cf'}
MERGED_SERVICE_V2 = {'bytes': 281159,
    'sha256': '4b985a917be699a0889bb41713707a0b16aa53e9a0d35b3ecb08b1fa6c30f5d1'}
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
        self._identities = {}
        self.prior_sources = {}
        self._prior = {}
        self.bootstrap_saved = None
        self.bootstrap = None
        self.project_reader = False
        self.source8_builder_history = None
        self.source8_dispatch_binding = False
        self.merge_history = None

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
        # A failed probe may restore bytes on the same inode and retry. Keep
        # that original contract while refusing replacement by an equal file;
        # the full stamp still guards each individual physical observation.
        identity = (before.st_dev, before.st_ino)
        if name in self._identities and self._identities[name] != identity:
            raise ValueError('source generation physical file identity changed: ' + name)
        if name in self._initial and self._initial[name] != row:
            raise ValueError('source generation physical input changed: ' + name)
        if name in self.captures and self.captures[name] != raw:
            raise ValueError('source generation capture was rewritten: ' + name)
        self._initial[name] = row
        self._identities[name] = identity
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
            'merged_source_history': (self.merge_history.review
                if self.merge_history is not None else None),
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }


def prepare(root, supplied=None, *, take=Path.read_bytes, project_reader=False):
    if type(project_reader) is not bool:
        raise ValueError('source generation reader projection must be explicit')
    if _merged_source_v2(root):
        from tools import hia_merge_source_history_v2 as merged
        return merged.prepare(root, supplied, take=take, project_reader=project_reader)
    if _merged_source(root):
        from tools import hia_merge_source_history as merged
        return merged.prepare(root, supplied, take=take, project_reader=project_reader)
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
            if pin(dispatch_raw) == SOURCE8_DISPATCH_CURRENT:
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
    if (type(history) is PhysicalHistory
            and pin(history.captures.get(SERVICE, b'')) == MERGED_SERVICE_V2):
        from tools import hia_merge_source_history_v2 as merged
        return merged.verify_unchanged(history)
    if type(history) is PhysicalHistory and (history.merge_history is not None
            or pin(history.captures.get(SERVICE, b'')) == MERGED_SERVICE):
        from tools import hia_merge_source_history as merged
        return merged.verify_unchanged(history)
    if (type(history) is not PhysicalHistory or history.prior_sources != history._prior
            or history.captures != {n: row[0] for n, row in history._initial.items()}
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('source generation actual and prior custody changed')
    for name in tuple(history._initial):
        history.capture(history.root / name)
    if history.source8_builder_history is not None:
        if history.source8_dispatch_binding:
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
    if history.source8_dispatch_binding:
        from tools import hia_source8_dispatch_binding_history as source8
    else:
        from tools import hia_source8_builder_history as source8
    source8.verify_physical_unchanged(history.source8_builder_history)
    _terminal_physical(history)


def _terminal_physical(history):
    """Reread the complete outer domain without invoking any supplied callback."""
    if (history.prior_sources != history._prior
            or history.captures != {n: row[0] for n, row in history._initial.items()}
            or set(history._identities) != set(history._initial)):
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
                or (before.st_dev, before.st_ino) != history._identities[name]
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
                 or (name == SERVICE and pin(raw) in (MERGED_SERVICE, MERGED_SERVICE_V2))
                 for name, raw in supplied.items())
    if SERVICE in supplied and pin(supplied[SERVICE]) not in (
            CURRENT[SERVICE], PRIOR[SERVICE], MERGED_SERVICE, MERGED_SERVICE_V2,
            {'bytes': 268278, 'sha256': 'afc92b555bd0dfa23f25c4f9c2661af30853474342f4e32a036d37c1ce663a57'}):
        return dict(supplied), None
    from tools import hia_frozen_component_sources as engine
    eligible = set(engine.CURRENT) | {REGISTRY}
    if not direct and set(supplied).intersection(eligible):
        service = Path(root) / SERVICE
        if service.is_file():
            direct = pin(take(service)) in (CURRENT[SERVICE], MERGED_SERVICE, MERGED_SERVICE_V2)
            if not direct:
                registry = Path(root) / REGISTRY
                direct = registry.is_file() and pin(take(registry)) == CURRENT[REGISTRY]
    if not direct:
        return dict(supplied), None
    return prepare(root, supplied, take=take)


def _merged_source(root):
    """Select the new scope without lending it to unknown physical sources."""
    source = Path(root).resolve(strict=True) / SERVICE
    info = source.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        return False
    if info.st_size != MERGED_SERVICE['bytes']:
        return False
    raw = source.read_bytes()
    if _stamp(source.lstat()) != _stamp(info):
        raise ValueError('merged source selection changed during its physical read')
    return pin(raw) == MERGED_SERVICE


def _merged_source_v2(root):
    """Select the new scope without lending it to unknown physical sources."""
    source = Path(root).resolve(strict=True) / SERVICE
    info = source.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        return False
    if info.st_size != MERGED_SERVICE_V2['bytes']:
        return False
    raw = source.read_bytes()
    if _stamp(source.lstat()) != _stamp(info):
        raise ValueError('merged source selection changed during its physical read')
    return pin(raw) == MERGED_SERVICE_V2


def merged_source_reader(root):
    """Select one reviewed current history; no unknown source borrows a scope."""
    if _merged_source_v2(root):
        from tools import hia_merge_source_history_v2 as merged
        return merged
    if _merged_source(root):
        from tools import hia_merge_source_history as merged
        return merged
    return None



JOURNAL_TOOLCHAIN_SOURCE = 'examples/hia_bootstrap/agent_journal.hepta'
JOURNAL_TOOLCHAIN_CURRENT = {
    'bytes': 420034,
    'sha256': '96c00613f3c4af8801ff0aa33a722dcba97c6392585524346d9047778a2ef6c2',
}
JOURNAL_TOOLCHAIN_PIN_WORDS = (
    (b'v51', b'2706119918561210300', b'11567650887217684730'),
    (b'v72', b'11073368305366899625', b'6643283608036036020'),
    (b'v94', b'14348978260216806977', b'14311754177619631418'),
    (b'v116', b'2773088441559896415', b'8398713750839528252'),
)


def journal_toolchain_source_predecessor(raw):
    """Recover the reviewed source-data view of D3's four compiler identity words."""
    prior_pin = RETAINED_STORE_CURRENT[JOURNAL_TOOLCHAIN_SOURCE]
    if pin(raw) == prior_pin:
        return raw, None
    if pin(raw) != JOURNAL_TOOLCHAIN_CURRENT:
        raise ValueError('retained Journal toolchain complete physical source differs')
    prior = raw
    substitutions = []
    for variable, old_word, new_word in JOURNAL_TOOLCHAIN_PIN_WORDS:
        prefix = b'  ' + variable + b':u64 = const() {"value":'
        old, new = prefix + old_word + b'}\n', prefix + new_word + b'}\n'
        if prior.count(new) != 1:
            raise ValueError('retained Journal toolchain identity word is not unique')
        prior = prior.replace(new, old, 1)
        substitutions.append((old, new))
    if pin(prior) != prior_pin:
        raise ValueError('retained Journal complete toolchain predecessor differs')
    replay = prior
    for old, new in substitutions:
        if replay.count(old) != 1:
            raise ValueError('retained Journal toolchain predecessor word is not unique')
        replay = replay.replace(old, new, 1)
    if replay != raw:
        raise ValueError('retained Journal complete toolchain forward replay differs')
    return prior, {
        'scope': 'EXPLICIT_RETAINED_JOURNAL_SOURCE_DATA_ONLY',
        'path': JOURNAL_TOOLCHAIN_SOURCE,
        'physical_current': pin(raw), 'complete_relation_predecessor': prior_pin,
        'changed_compiler_identity_words': 4,
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
    }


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
    projected, relation_current, journal_review = {}, {}, None
    for name, expected in RETAINED_STORE_CURRENT.items():
        current = history.capture(history.root / name)
        if name == JOURNAL_TOOLCHAIN_SOURCE:
            current, journal_review = journal_toolchain_source_predecessor(current)
        if pin(current) != expected:
            raise ValueError('retained Store physical source is mixed or unreviewed: ' + name)
        relation_current[name] = pin(current)
        projected[name] = engine.history_inverse(current, value['files'][name],
                                                 RETAINED_STORE_PRIOR[name])
    review = {
        'schema': 'hepta.hia.retained393-store-source-review.v1',
        'scope': _SCOPE,
        'relation_authority': {'path': RETAINED_STORE_FIXTURE, **RETAINED_STORE_FIXTURE_PIN},
        'original_authorities': {name: pin(history.captures[name]) for name in RETAINED_STORE_AUTHORITIES},
        'complete_current': {name: pin(history.captures[name]) for name in RETAINED_STORE_CURRENT},
        'complete_relation_current': relation_current,
        'journal_toolchain_source_successor': journal_review,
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
PROOF_CALLER_RETAINED_PIN = {"bytes": 24953,
    "sha256": "cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03"}


def proof_caller_source_predecessor(history, raw):
    from tools import hia_agent_proof_source_history as proof_history
    helper = history.capture(history.root / PROOF_CALLER_HISTORY)
    if pin(helper) != PROOF_CALLER_HISTORY_PIN:
        raise ValueError("proof caller complete source relation changed")
    proof_history.verify_executed_source(helper)
    prior, review = proof_history.predecessor(raw)
    return prior, {"reader": {"path": PROOF_CALLER_HISTORY, **pin(helper)}, **review}


def _retained_proof_caller_source(history, names):
    """Compose the exact additive caller inside the retained Store domain."""
    if PROOF_CALLER_SOURCE not in names:
        return {}, None
    physical = history.capture(history.root / PROOF_CALLER_SOURCE)
    if pin(physical) == PROOF_CALLER_RETAINED_PIN:
        return {}, None
    prior, review = proof_caller_source_predecessor(history, physical)
    if pin(prior) != PROOF_CALLER_RETAINED_PIN:
        raise ValueError("retained proof caller recovered another complete predecessor")
    return {PROOF_CALLER_SOURCE: prior}, {
        "scope": "EXPLICIT_RETAINED_PROOF_CALLER_SOURCE_DATA_ONLY", **review}


DEADLINE_CALLER_SOURCE = 'tests/test_hia_agent_native_tools.py'
DEADLINE_CALLER_HISTORY = 'tools/hia_agent_deadline_source_history.py'
DEADLINE_CALLER_HISTORY_PIN = {'bytes': 13604,
    'sha256': 'f2ba8868d80e0902842965eb0b1cf376f0253e460e223df80a22ae8f99637cf8'}
DEADLINE_CALLER_RETAINED_PIN = {'bytes': 47052,
    'sha256': '9af14ac9dc15cafcd60be2c4e8690fafa778b41bc66c73379e9490ac67376fc2'}


def _retained_deadline_caller_source(history, names):
    """Keep the seven current methods in physical custody outside the old view."""
    if DEADLINE_CALLER_SOURCE not in names:
        return {}, None
    physical = history.capture(history.root / DEADLINE_CALLER_SOURCE)
    if pin(physical) == DEADLINE_CALLER_RETAINED_PIN:
        return {}, None
    helper = history.capture(history.root / DEADLINE_CALLER_HISTORY)
    if pin(helper) != DEADLINE_CALLER_HISTORY_PIN:
        raise ValueError('retained deadline caller complete source relation changed')
    from tools import hia_agent_deadline_source_history as deadline
    deadline.verify_executed_source(helper)
    selected = physical
    fixture_review = None
    if pin(physical) == {'bytes': 57719,
            'sha256': 'dc45d1f6f0ab0106b1fbcf01bd8d5165cac4be07cfaf157099f0a261105f19eb'}:
        name = 'tools/hia_agent_deadline_fixture_source_history.py'
        fixture_helper = history.capture(history.root / name)
        if pin(fixture_helper) != {'bytes': 4697,
                'sha256': 'dca374a29554acfa0fd3768c43771fc1acfd4716a212bca39e8c699015efb9f5'}:
            raise ValueError('retained deadline fixture successor reader changed')
        from tools import hia_agent_deadline_fixture_source_history as fixture
        fixture.verify_executed_source(fixture_helper)
        selected, fixture_review = fixture.predecessor(physical)
    prior, review = deadline.predecessor(selected)
    if pin(prior) != DEADLINE_CALLER_RETAINED_PIN:
        raise ValueError('retained deadline caller recovered another complete predecessor')
    return {DEADLINE_CALLER_SOURCE: prior}, {
        'scope': 'EXPLICIT_RETAINED_DEADLINE_CALLER_SOURCE_DATA_ONLY',
        'reader': {'path': DEADLINE_CALLER_HISTORY, **pin(helper)}, **review,
        'physical_current_caller': pin(physical),
        'fixture_source_successor': fixture_review}


RELEASE_INSTALL_SOURCE = "tests/test_hia_release_install.py"
RELEASE_INSTALL_SOURCE_RELATION = {
    "old_bytes": 35511,
    "old_sha256": "e9066cee6b34ebdf59e68f12a1493c45c57a611860b09c7d18a507b78811a240",
    "new_bytes": 35712,
    "new_sha256": "d0b8ab7ad1b63837a9fa26956a0a9848f06422c45ebed66c89af19e0e56159cc",
    "hunks": [
        {
            "old_offset": 13204,
            "new_offset": 13204,
            "old_hex": "2020202020202020202020202020202020202020636f6c642e77726974655f74657874282769736f6c61746564206275696c642073657475703b206e6f7420636f6c64207175616c696669636174696f6e5c6e27290a",
            "new_hex": ""
        },
        {
            "old_offset": 14020,
            "new_offset": 13934,
            "old_hex": "",
            "new_hex": "2020202020202020202020202020202020202020636f6c642e77726974655f74657874286a736f6e2e64756d7073287b0a20202020202020202020202020202020202020202020202027736368656d61273a202768657074612e746573742e6e6f6e7175616c696679696e672d636f6c642d637573746f64792d666978747572652e7631272c0a20202020202020202020202020202020202020202020202027736f757263655f6d616e6966657374273a20736f75726365732c0a2020202020202020202020202020202020202020202020202773636f7065273a20274e4f4e455845435554494e475f4255494c445f53455455505f46495854555245272c0a20202020202020202020202020202020202020207d29202b20275c6e27290a"
        }
    ]
}


def _retained_release_install_source(history, names):
    """Retain the exact old setup fixture for the fixed 131-source metadata."""
    if RELEASE_INSTALL_SOURCE not in names:
        return {}, None
    physical = history.capture(history.root / RELEASE_INSTALL_SOURCE)
    relation = RELEASE_INSTALL_SOURCE_RELATION
    prior_pin = {"bytes": relation["old_bytes"], "sha256": relation["old_sha256"]}
    if pin(physical) == prior_pin:
        return {}, None
    if pin(physical) != {"bytes": relation["new_bytes"], "sha256": relation["new_sha256"]}:
        raise ValueError("retained release installer complete current source differs")
    engine_raw = history.capture(history.root / ENGINE)
    from tools import hia_frozen_component_sources as engine
    if (sha256(engine_raw).hexdigest() != ENGINE_SHA256
            or Path(engine.__file__).read_bytes() != engine_raw):
        raise ValueError("retained release installer immutable inverse engine differs")
    prior = engine.history_inverse(physical, relation, prior_pin)
    if _forward_source_relation(prior, relation, engine) != physical:
        raise ValueError("retained release installer forward replay differs")
    return {RELEASE_INSTALL_SOURCE: prior}, {
        "scope": "EXPLICIT_RETAINED_RELEASE_INSTALL_SOURCE_DATA_ONLY",
        "path": RELEASE_INSTALL_SOURCE,
        "source_commits": {"current": "299fd1af52044dbd68e9710a7235744d09a159fd",
                           "previous": "f332fff0f5a11e16d7dc58c9ddeb8d18158c14e1"},
        "physical_current": pin(physical), "complete_predecessor": prior_pin,
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False,
        "current_product_execution_qualified": False,
        "whole_native_stack_qualified": False,
    }


QUALIFIER_CALLER_SOURCES = (
    'tests/test_hia_native_build_admission_native.py',
    'tools/qualify_hia_native_build_admission_callers.py',
    'tools/qualify_hia_emission_callers.py',
    'tools/qualify_hia_store_artifact_profile_callers.py',
)


ADDITIVE_GATE_HISTORY = 'tools/hia_additive_caller_gate_history.py'
ADDITIVE_GATE_HISTORY_PIN = {'bytes': 8338,
    'sha256': '8758ceaa089de80e8d4b04209e76536623faada21a03938bdf6dea1cc0fe6fda'}
ADDITIVE_GATE_PRIOR = {'tools/qualify_hia_emission_callers.py': {'bytes': 10831,
                                           'sha256': 'fd676590a944d191d8d06eff1b421ccb183c3d06c43d96445c6f92461453d90d'},
 'tools/qualify_hia_native_build_admission_callers.py': {'bytes': 11036,
                                                         'sha256': 'eece82a138051c392a409c54850997e4104371b3588e8365b0ae3b6b2227d864'},
 'tools/qualify_hia_service_artifact_callers.py': {'bytes': 8797,
                                                   'sha256': '6c4a8f1d514a2421738f004edc51c66a8f4d6184d48e7bcf5d76776abb5b0eee'},
 'tools/qualify_hia_service_discovery_callers.py': {'bytes': 21093,
                                                    'sha256': 'cf1bb6aee879b4c4fc46ebca7941e0b6d06f2f4b7c776b7534aba19c73388c27'},
 'tools/qualify_hia_service_inspection_callers.py': {'bytes': 11661,
                                                     'sha256': '223fea4a20e721bec4a24fed3c8821f3d756fff2c68e375de76b9da2c43f9ebe'},
 'tools/qualify_hia_service_lease_callers.py': {'bytes': 13895,
                                                'sha256': '0dcfdc29275f41959c1400f860d736a2220e6e1ef68bb0c34a31b5dddf3a389a'},
 'tools/qualify_hia_service_read_callers.py': {'bytes': 11046,
                                               'sha256': '89506a81ee2cbf39bd4dd9f5efdfbd1264fd516d306242cfd430ccbe441bc4fc'},
 'tools/qualify_hia_service_slot_callers.py': {'bytes': 13136,
                                               'sha256': '77b81726ad1777d4e83603c66e5ea678c6362d6505ae206bf29800a5c37aea62'},
 'tools/qualify_hia_service_verification_callers.py': {'bytes': 20861,
                                                       'sha256': '682205868e539cd199523130a9027e442a57121386ec7ce7f2cb2c1b4cadd0c6'},
 'tools/qualify_hia_store_artifact_profile_callers.py': {'bytes': 14867,
                                                         'sha256': '59e7e38e653a47a4c0780c95f2d073cfa2e714f8e8001c13cf640a7d255857f9'},
 'tools/qualify_hia_store_file_capture_callers.py': {'bytes': 9030,
                                                     'sha256': 'e9ca521a41babd335ae165eb39ea011823d8a1206fce366aaf4a44d993b0aeaa'},
 'tools/qualify_hia_store_transaction_callers.py': {'bytes': 8918,
                                                    'sha256': '1ee5ae3cf9d14754009ae6652536730aa7b05204cf9513763221e11298adb754'},
 'tools/read_hia_store_file_capture_callers.py': {'bytes': 54868,
                                                  'sha256': '4a668e26bc920b3f648e6fb0c546673a42f997a00afaf19e70ea0705bd8c0ffe'}}


def additive_caller_gate_predecessors(history, names):
    """Admit all thirteen current gates before exposing any old comparison data."""
    selected = set(names).intersection(ADDITIVE_GATE_PRIOR)
    if not selected:
        return {}, None
    physical = {name: history.capture(history.root / name) for name in sorted(selected)}
    # A previously admitted complete older subdomain uses its unchanged reader.
    # Applying the new relation always checks the whole thirteen-source group.
    if all(pin(raw) == ADDITIVE_GATE_PRIOR[name] for name, raw in physical.items()):
        return {}, None
    reader = history.capture(history.root / ADDITIVE_GATE_HISTORY)
    if pin(reader) != ADDITIVE_GATE_HISTORY_PIN:
        raise ValueError('additive caller gate complete history reader changed')
    from tools import hia_additive_caller_gate_history as relation
    if (Path(relation.__file__).read_bytes() != reader
            or set(relation.SOURCES) != set(ADDITIVE_GATE_PRIOR)):
        raise ValueError('additive caller gate history imported another complete reader')
    restored, state = relation.prepare(history.root, selected, take=history.capture)
    if (state is None or set(restored) != selected
            or {name: pin(raw) for name, raw in restored.items()}
                != {name: ADDITIVE_GATE_PRIOR[name] for name in selected}
            or state['review']['complete_predecessor_sources'] != ADDITIVE_GATE_PRIOR):
        raise ValueError('additive caller gate retained complete endpoints differ')
    verify_additive_caller_gate_sources(history, state)
    return restored, state


def verify_additive_caller_gate_sources(history, state):
    if state is None:
        return
    from tools import hia_additive_caller_gate_history as relation
    relation.verify_executed_source(history.capture(history.root / ADDITIVE_GATE_HISTORY))
    relation.verify_unchanged(state)
    # Finish the nested callbacks before independent reads of every actual input.
    _terminal_physical(history)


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
    actual[JOURNAL_TOOLCHAIN_SOURCE], journal_toolchain_review = (
        journal_toolchain_source_predecessor(physical[JOURNAL_TOOLCHAIN_SOURCE]))
    gate_sources, gate_history = additive_caller_gate_predecessors(history, QUALIFIER_DOMAIN_INPUTS)
    actual.update(gate_sources)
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
    selected_take = history.capture if gate_history is None else gate_history['prior_take']
    cold_sources, custody = cold.prepare(history.root, cold_inputs, take=selected_take)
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
        'complete_relation_current_sources': {name: pin(raw) for name, raw in actual.items()},
        'journal_toolchain_source_successor': journal_toolchain_review,
        'additive_gate_source_history': (gate_history['review'] if gate_history is not None else None),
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
    verify_additive_caller_gate_sources(history, gate_history)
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
COMPONENT_ENTRY_NDU_READER = 'tools/hia_component_ndu_reader_source.py'
COMPONENT_ENTRY_NDU_READER_PIN = {'bytes': 6142, 'sha256': '8b7464205bc7803246e5cca85621af69d88d27a946b54bb17afd2f4267edb128'}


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

# The proof-selection additions form one exact qualifier/reader successor pair.
# They are projected only inside the explicitly retained source-control domain.
BOOTSTRAP_PROOF_SOURCE_SUCCESSORS = {
    "tools/qualify_hia_service_bootstrap_callers.py": {
        "old_bytes": 27399,
        "old_sha256": "7efa777ad565bc9c61b84fcc9d3e4ed93880497bf3a4fe1bb790fd34fec99767",
        "new_bytes": 29337,
        "new_sha256": "02fde5240bbb9c4905e2a284d406733c2d7e93f68428ba74db76d13fb10bac36",
        "hunks": [
            {
                "old_offset": 2546,
                "new_offset": 2546,
                "old_hex": "",
                "new_hex": "0a0a5f50524f4f465f43414c4c4552203d202274657374732f746573745f6869615f6167656e745f6e61746976655f70726f6f665f636f6e74726163742e7079220a5f50524f4f465f484953544f5259203d2022746f6f6c732f6869615f6167656e745f70726f6f665f736f757263655f686973746f72792e7079220a5f50524f4f465f484953544f52595f50494e203d207b226279746573223a20343030302c0a2020202022736861323536223a202239366362643466383266643933323132653764643732366161656362353735633033393062343232336232613836653863656663396236656465356639326237227d0a"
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

def _current_resource_sources(history):
    """Capture all five actual companion inputs before using the current relation."""
    captured = {}
    reader_review = None
    for name, expected in CURRENT_RESOURCE_INPUTS.items():
        raw = history.capture(history.root / name)
        if pin(raw) != expected:
            if name != RESOURCE_HISTORY:
                raise ValueError('original393 current resource group is mixed or unreviewed: ' + name)
            engine_raw = history.capture(history.root / ENGINE)
            from tools import hia_frozen_component_sources as engine
            if (sha256(engine_raw).hexdigest() != ENGINE_SHA256
                    or Path(engine.__file__).read_bytes() != engine_raw):
                raise ValueError('original393 resource reader inverse engine changed')
            relation_reader = history.capture(history.root / STORE_TEST_ENTRY_READER)
            _, relation_review = _store_test_ndu_reader_predecessor(history, relation_reader, engine)
            from tests import hia_retained_caller_source_fixture as retained
            if Path(retained.__file__).read_bytes() != relation_reader:
                raise ValueError('original393 resource relation imported another current reader')
            previous = retained._ndu_inventory_reader_predecessor(name, raw, engine)
            if (retained.NDU_INVENTORY_READER != name or pin(previous) != expected
                    or _forward_source_relation(previous, retained.NDU_INVENTORY_READER_SUCCESSOR,
                                                engine) != raw):
                raise ValueError('original393 resource complete reader replay differs')
            reader_review = {
                'path': name, 'complete_physical_current': pin(raw),
                'complete_retained_comparison': pin(previous),
                'existing_relation_reader': {'path': STORE_TEST_ENTRY_READER, **pin(relation_reader)},
                'existing_relation_reader_comparison': relation_review,
                'complete_inverse_and_forward_replay_verified': True,
                'historical_reader_executed_as_current': False,
                'physical_capture_rewritten': False,
            }
        captured[name] = raw
    from tests import hia_installed_resource_history as resources
    if Path(resources.__file__).read_bytes() != captured[RESOURCE_HISTORY]:
        raise ValueError('original393 imported another complete current resource reader')
    return resources, reader_review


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
    gate_sources, gate_history = additive_caller_gate_predecessors(history, selected)
    comparison = {name: gate_sources.get(name, raw) for name, raw in actual.items()}
    comparison_pins = {name: pin(raw) for name, raw in comparison.items()}
    if comparison_pins != SCOPED_SOURCE_CURRENT:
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
    for name, raw in comparison.items():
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
    verify_additive_caller_gate_sources(history, gate_history)
    return projected, {
        'scope': 'EXPLICIT_ORIGINAL393_SCOPED_SOURCE_DATA_ONLY',
        'complete_physical_current': actual_pins,
        'complete_relation_current': comparison_pins,
        'additive_gate_source_history': (gate_history['review'] if gate_history is not None else None),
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
            or qualifier_review.get('complete_relation_current',
                                    qualifier_review.get('complete_physical_current')) != SCOPED_SOURCE_CURRENT
            or qualifier_review.get('complete_retained_current') != SCOPED_SOURCE_PRIOR
            or qualifier_review.get('complete_fixed_authorities') != SCOPED_SOURCE_AUTHORITIES):
        raise ValueError('original393 scoped reader omitted its complete qualifier group')
    physical = {name: history.capture(history.root / name) for name in SCOPED_SOURCE_CURRENT}
    physical_pins = {name: pin(raw) for name, raw in physical.items()}
    gate_sources, gate_history = additive_caller_gate_predecessors(history, SCOPED_SOURCE_CURRENT)
    comparison_pins = {name: pin(gate_sources.get(name, raw)) for name, raw in physical.items()}
    gate_review = gate_history['review'] if gate_history is not None else None
    if (comparison_pins != SCOPED_SOURCE_CURRENT
            or qualifier_review.get('complete_physical_current') != physical_pins
            or qualifier_review.get('additive_gate_source_history') != gate_review):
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
    verify_additive_caller_gate_sources(history, gate_history)
    return {SCOPED_READER: original}, {
        'scope': 'EXPLICIT_ORIGINAL393_COMPLETE_SCOPED_READER_GROUP',
        'complete_physical_current': {**physical_pins, SCOPED_READER: pin(physical_reader)},
        'complete_relation_current': {**comparison_pins, SCOPED_READER: pin(physical_reader)},
        'additive_gate_source_history': gate_review,
        'current_reader_source_successor': successor_review,
        'complete_retained_current': {**SCOPED_SOURCE_PRIOR, SCOPED_READER: prior},
        'complete_fixed_authorities': dict(SCOPED_SOURCE_AUTHORITIES),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'historical_view_is_current_repository': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


BOOTSTRAP_MATRIX_READER = 'tests/hia_bootstrap_historical_matrix.py'
BOOTSTRAP_MATRIX_READER_PIN = {'bytes': 13988,
    'sha256': 'bb5b60ef2512c4f08bca46a06e9ff7a6b76ddde4d2e202cafcb70bf6fb73a086'}


def _bootstrap_matrix_reader(history):
    raw = history.capture(history.root / BOOTSTRAP_MATRIX_READER)
    if pin(raw) != BOOTSTRAP_MATRIX_READER_PIN:
        from tools import hia_merge_source_history as merged
        merged._loaded(history)
        document = merged.relation(history.capture(history.root / merged.FIXTURE))
        row = document['entries'].get(BOOTSTRAP_MATRIX_READER)
        if row is None or pin(merged.predecessor(raw, row)) != BOOTSTRAP_MATRIX_READER_PIN:
            raise ValueError('Bootstrap complete historical matrix reader changed')
    from tests import hia_bootstrap_historical_matrix as matrix
    if Path(matrix.__file__).read_bytes() != raw:
        raise ValueError('Bootstrap matrix source relation imported another reader')
    return matrix


def bootstrap_matrix_source_predecessors(history, names):
    matrix = _bootstrap_matrix_reader(history)
    return matrix.matrix_source_predecessors(history.root, names, take=history.capture)


def _bootstrap_source_predecessor(history, names):
    if BOOTSTRAP_QUALIFIER not in names:
        return {}, None
    physical = history.capture(history.root / BOOTSTRAP_QUALIFIER)
    raw = physical
    row = BOOTSTRAP_QUALIFIER_SOURCE_RELATION
    old = {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
    current = {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}
    if pin(raw) == old:
        return {}, None
    reader = history.capture(history.root / BOOTSTRAP_QUALIFIER_READER)
    physical_reader = reader
    engine_raw = history.capture(history.root / ENGINE)
    if sha256(engine_raw).hexdigest() != ENGINE_SHA256:
        raise ValueError('original393 bootstrap immutable inverse engine differs')
    from tools import hia_frozen_component_sources as engine
    if Path(engine.__file__).read_bytes() != engine_raw:
        raise ValueError('original393 bootstrap imported another inverse engine')
    successor_review = None
    current_pair_review = None
    restored_reader = {}
    if pin(raw) != current:
        if BOOTSTRAP_QUALIFIER_READER not in names:
            raise ValueError('original393 bootstrap proof pair omitted its independent reader')
        successor = BOOTSTRAP_PROOF_SOURCE_SUCCESSORS[BOOTSTRAP_QUALIFIER]
        if pin(raw) != {'bytes': successor['new_bytes'], 'sha256': successor['new_sha256']}:
            matrix = _bootstrap_matrix_reader(history)
            pair, current_pair_review = matrix.caller_pair_source_predecessors(
                history.root, names, take=history.capture)
            if set(pair) != {BOOTSTRAP_QUALIFIER, BOOTSTRAP_QUALIFIER_READER}:
                raise ValueError('original393 current Bootstrap source pair was not restored')
            raw, reader = pair[BOOTSTRAP_QUALIFIER], pair[BOOTSTRAP_QUALIFIER_READER]
        actual = {BOOTSTRAP_QUALIFIER: raw, BOOTSTRAP_QUALIFIER_READER: reader}
        predecessors = {BOOTSTRAP_QUALIFIER: current,
                        BOOTSTRAP_QUALIFIER_READER: BOOTSTRAP_QUALIFIER_READER_PIN}
        restored = {}
        for name, original_pin in predecessors.items():
            successor = BOOTSTRAP_PROOF_SOURCE_SUCCESSORS[name]
            if (pin(actual[name]) != {'bytes': successor['new_bytes'],
                                     'sha256': successor['new_sha256']}
                    or original_pin != {'bytes': successor['old_bytes'],
                                        'sha256': successor['old_sha256']}):
                raise ValueError('original393 bootstrap proof source pair is mixed or unreviewed')
            restored[name] = engine.history_inverse(actual[name], successor, original_pin)
            if _forward_source_relation(restored[name], successor, engine) != actual[name]:
                raise ValueError('original393 bootstrap proof source forward replay differs')
        raw, reader = restored[BOOTSTRAP_QUALIFIER], restored[BOOTSTRAP_QUALIFIER_READER]
        restored_reader[BOOTSTRAP_QUALIFIER_READER] = reader
        successor_review = {
            'complete_physical_current': {name: pin(value) for name, value in actual.items()},
            'complete_retained_pair': predecessors,
            'complete_inverse_and_forward_replay_verified': True,
            'historical_readers_executed_as_current': False,
        }
    if pin(reader) != BOOTSTRAP_QUALIFIER_READER_PIN:
        raise ValueError('original393 bootstrap qualifier independent reader differs')
    result = engine.history_inverse(raw, row, old)
    if _forward_source_relation(result, row, engine) != raw:
        raise ValueError('original393 bootstrap original source forward replay differs')
    return {BOOTSTRAP_QUALIFIER: result, **restored_reader}, {
        'scope': 'EXPLICIT_ORIGINAL393_BOOTSTRAP_SOURCE_DATA_ONLY',
        'physical_current': pin(physical), 'retained_current': old,
        'physical_independent_reader': pin(physical_reader),
        'current_caller_pair_source_successor': current_pair_review,
        'proof_caller_source_successor': successor_review,
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }


STDIO_SOURCE = 'tests/test_hia_agent_stdio.py'
STDIO_SOURCE_FIXTURE = 'tests/fixtures/hia_retained_stdio_source_v1.json'
STDIO_SOURCE_FIXTURE_PIN = {'bytes': 11439,
    'sha256': '4cda5b65388990c94870f1a7cea210f2dd2e983fd8a1cfb529344bae14de5576'}


def retained_stdio_source_predecessor(history, physical):
    """Retain the original131 complete stdio module as comparison data only."""
    if history.capture(history.root / STDIO_SOURCE) != physical:
        raise ValueError('retained stdio argument differs from its physical source')
    expected = UNIFIED393_CURRENT[STDIO_SOURCE]
    if pin(physical) == expected:
        return physical, None
    frozen = history.capture(history.root / STDIO_SOURCE_FIXTURE)
    if pin(frozen) != STDIO_SOURCE_FIXTURE_PIN:
        raise ValueError('retained stdio complete source relation changed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    if (set(value) != {'schema', 'scope', 'path', 'original_commit', 'current_commit',
                      'original_git_blob', 'current_git_blob', 'relation',
                      'current_test_module_rewritten', 'current_tests_qualified_by_historical_view',
                      'original_fixed_authorities_changed', 'original_budgets_changed'}
            or value['schema'] != 'hepta.hia.retained-stdio-complete-source.v1'
            or value['scope'] != 'EXPLICIT_ORIGINAL131_STDIO_SOURCE_DATA_ONLY'
            or value['path'] != STDIO_SOURCE
            or any(value[key] is not False for key in (
                'current_test_module_rewritten', 'current_tests_qualified_by_historical_view',
                'original_fixed_authorities_changed', 'original_budgets_changed'))):
        raise ValueError('retained stdio source comparison scope differs')
    engine_raw = history.capture(history.root / ENGINE)
    from tools import hia_frozen_component_sources as engine
    if (sha256(engine_raw).hexdigest() != ENGINE_SHA256
            or Path(engine.__file__).read_bytes() != engine_raw):
        raise ValueError('retained stdio immutable inverse engine differs')
    old = engine.history_inverse(physical, value['relation'], expected)
    from hashlib import sha1
    blob = lambda raw: sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
    if (blob(physical) != value['current_git_blob']
            or blob(old) != value['original_git_blob']
            or _forward_source_relation(old, value['relation'], engine) != physical):
        raise ValueError('retained stdio complete Git source replay differs')
    return old, {
        'scope': value['scope'], 'path': STDIO_SOURCE,
        'authority': {'path': STDIO_SOURCE_FIXTURE, **pin(frozen)},
        'complete_physical_current': pin(physical), 'complete_retained_comparison': pin(old),
        'original_git_blob': value['original_git_blob'], 'current_git_blob': value['current_git_blob'],
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'current_test_module_rewritten': False,
        'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
    }


INSTALLED_PROOF_SOURCE_FIXTURE = 'tests/fixtures/hia_retained_installed_proof_source_v1.json'
INSTALLED_PROOF_SOURCE_FIXTURE_PIN = {'bytes': 25488, 'sha256': '15ff14746f228df6be3a612e916abde0f47165adad24b6e785e98a8e9df7edfb'}


def retained_installed_proof_source_predecessor(history, physical):
    """Compare the complete added proof caller with its unchanged old source.

    The physical current module and every old test remain intact. Only data
    passed to the retained source reader uses this explicit predecessor.
    """
    if history.capture(history.root / RESOURCE_CALLER) != physical:
        raise ValueError('installed proof argument differs from its physical source')
    expected = UNIFIED393_CURRENT[RESOURCE_CALLER]
    if pin(physical) in (expected, UNIFIED393_LEGACY_CURRENT[RESOURCE_CALLER]):
        return physical, None
    frozen = history.capture(history.root / INSTALLED_PROOF_SOURCE_FIXTURE)
    if pin(frozen) != INSTALLED_PROOF_SOURCE_FIXTURE_PIN:
        raise ValueError('installed proof complete source relation changed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    flags = ('current_test_module_rewritten', 'current_tests_qualified_by_historical_view',
             'original_fixed_authorities_changed', 'original_budgets_changed')
    if (set(value) != {'schema', 'scope', 'path', 'original_commit', 'imported_proof_commit',
                      'original_git_blob', 'current_git_blob', 'relation', *flags}
            or value['schema'] != 'hepta.hia.retained-installed-proof-complete-source.v1'
            or value['scope'] != 'EXPLICIT_ORIGINAL131_INSTALLED_PROOF_SOURCE_DATA_ONLY'
            or value['path'] != RESOURCE_CALLER
            or value['original_commit'] != 'b4af29ffedf4882cd6f25baae5e2f82738d828de'
            or value['imported_proof_commit'] != 'ed2fa6a1749c7cae6a53412442ada1e6b7abffe5'
            or any(value[key] is not False for key in flags)):
        raise ValueError('installed proof source comparison scope differs')
    engine_raw = history.capture(history.root / ENGINE)
    from tools import hia_frozen_component_sources as engine
    if (sha256(engine_raw).hexdigest() != ENGINE_SHA256
            or Path(engine.__file__).read_bytes() != engine_raw):
        raise ValueError('installed proof immutable inverse engine differs')
    comparison, merged_state = physical, None
    relation_current = {'bytes': value['relation']['new_bytes'],
                        'sha256': value['relation']['new_sha256']}
    if pin(physical) != relation_current:
        from tools import hia_merge_source_history as merged
        # This caller consumes three complete source members.  Keep the old
        # proof authority and engine inside the same current physical custody
        # as the explicitly mapped caller, including all final callbacks.
        outer_bindings = (history.root, history.take, history.captures,
                          history._initial, history._identities,
                          history.prior_sources, history._prior)
        outer_sources = tuple(sorted(history._initial.items()))
        outer_identities = tuple(sorted(history._identities.items()))
        outer_prior = (tuple(sorted(history.prior_sources.items())),
                       tuple(sorted(history._prior.items())))
        supplied = {RESOURCE_CALLER: physical,
                    INSTALLED_PROOF_SOURCE_FIXTURE: frozen, ENGINE: engine_raw}
        authorities = {RESOURCE_CALLER: relation_current,
                       INSTALLED_PROOF_SOURCE_FIXTURE: INSTALLED_PROOF_SOURCE_FIXTURE_PIN,
                       ENGINE: pin(engine_raw)}
        try:
            projected, merged_state = merged.source_predecessors(
                history.root, supplied, authorities, take=history.capture)
        except (OSError, ValueError) as error:
            raise ValueError('installed proof current source has no complete reviewed predecessor') from error
        if (projected[INSTALLED_PROOF_SOURCE_FIXTURE] != frozen
                or projected[ENGINE] != engine_raw):
            raise ValueError('installed proof fixed authorities were projected')
        comparison = projected[RESOURCE_CALLER]
    old = engine.history_inverse(comparison, value['relation'], expected)
    from hashlib import sha1
    blob = lambda raw: sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
    if (blob(comparison) != value['current_git_blob']
            or blob(old) != value['original_git_blob']
            or _forward_source_relation(old, value['relation'], engine) != comparison):
        raise ValueError('installed proof complete Git source replay differs')
    if merged_state is not None:
        merged.verify_source_predecessors(merged_state)
        expected_sources = dict(outer_sources)
        expected_identities = dict(outer_identities)
        for name, row in merged_state.captures:
            if name in expected_sources and expected_sources[name] != row:
                raise ValueError('installed proof earlier physical source was relabelled')
            expected_sources[name] = row
        for name, identity in merged_state.identities:
            if name in expected_identities and expected_identities[name] != identity:
                raise ValueError('installed proof earlier physical identity was relabelled')
            expected_identities[name] = identity
        current_bindings = (history.root, history.take, history.captures,
                            history._initial, history._identities,
                            history.prior_sources, history._prior)
        if (any(now is not before for now, before in zip(
                current_bindings, outer_bindings, strict=True))
                or history._initial != expected_sources
                or history._identities != expected_identities
                or history.captures != {name: row[0] for name, row in expected_sources.items()}
                or (tuple(sorted(history.prior_sources.items())),
                    tuple(sorted(history._prior.items()))) != outer_prior):
            raise ValueError('installed proof physical source custody was relabelled')
        _terminal_physical(history)
    review = {
        'scope': value['scope'], 'path': RESOURCE_CALLER,
        'authority': {'path': INSTALLED_PROOF_SOURCE_FIXTURE, **pin(frozen)},
        'complete_physical_current': pin(physical), 'complete_retained_comparison': pin(old),
        'original_git_blob': value['original_git_blob'], 'current_git_blob': blob(physical),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'current_test_module_rewritten': False,
        'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
    }

    if merged_state is not None:
        review.update({
            'complete_proof_relation_current': pin(comparison),
            'proof_relation_current_git_blob': value['current_git_blob'],
            'current_to_proof_relation_replay_verified': True,
            'current_source_data_relation': merged_state.review,
        })
    return old, review


def _unified393_sources(history, names):
    """Restore five complete files for the unchanged original 131-source reader."""
    selected = set(UNIFIED393_CURRENT).intersection(names)
    if not selected:
        return {}, None
    if selected != set(UNIFIED393_CURRENT):
        raise ValueError('unified original393 source view omitted its complete group')
    physical = {name: history.capture(history.root / name) for name in UNIFIED393_CURRENT}
    actual = {name: pin(raw) for name, raw in physical.items()}
    if actual == UNIFIED393_PRIOR:
        return {}, None
    relation_current = dict(physical)
    relation_current[STDIO_SOURCE], stdio_review = retained_stdio_source_predecessor(
        history, physical[STDIO_SOURCE])
    relation_current[RESOURCE_CALLER], installed_proof_review = retained_installed_proof_source_predecessor(
        history, physical[RESOURCE_CALLER])
    comparison = {name: pin(raw) for name, raw in relation_current.items()}
    profile = 'current' if comparison == UNIFIED393_CURRENT else 'retained'
    if comparison not in (UNIFIED393_CURRENT, UNIFIED393_LEGACY_CURRENT):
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
    resources, resource_review = (_current_resource_sources(history)
                                  if profile == 'current' else (None, None))
    projected = {}
    for name, raw in relation_current.items():
        row = value['files'][name]
        if ({'bytes': row['new_bytes'], 'sha256': row['new_sha256']} != UNIFIED393_LEGACY_CURRENT[name]
                or {'bytes': row['old_bytes'], 'sha256': row['old_sha256']} != UNIFIED393_PRIOR[name]):
            raise ValueError('unified original393 whole-file endpoints differ: ' + name)
        if resources is not None and name == RESOURCE_CALLER:
            def resource_comparison(path):
                actual_raw = history.capture(path)
                if Path(path) == history.root / RESOURCE_CALLER and installed_proof_review is not None:
                    if actual_raw != physical[RESOURCE_CALLER]:
                        raise ValueError('installed proof caller changed between source relations')
                    return relation_current[RESOURCE_CALLER]
                return actual_raw
            original = resources.current_predecessor(name, raw, root=history.root, take=resource_comparison)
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
    return projected, {
        'schema': 'hepta.hia.retained393-unified-source-review.v1',
        'scope': 'EXPLICIT_ORIGINAL393_SOURCE_DATA_ONLY',
        'physical_profile': profile,
        'source_commits': dict(UNIFIED393_COMMITS),
        'complete_current_sources': actual,
        'complete_relation_current_sources': comparison,
        'current_stdio_source_relation': stdio_review,
        'current_installed_proof_source_relation': installed_proof_review,
        'complete_original_sources': {name: pin(raw) for name, raw in projected.items()},
        'complete_original_authorities': {name: pin(history.captures[name])
                                          for name in UNIFIED393_AUTHORITIES},
        'current_resource_companions': ({name: pin(history.captures[name])
            for name in CURRENT_RESOURCE_INPUTS} if resources is not None else None),
        'retained_resource_companions': (dict(CURRENT_RESOURCE_INPUTS) if resources is not None else None),
        'current_resource_reader_relation': resource_review,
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
    ndu_review = None
    if pin(history.capture(history.root / RESOURCE_HISTORY)) == relation.HISTORY_PIN:
        original, held = relation.prepare(history.root, raw, take=history.capture)
    else:
        adapter_raw = history.capture(history.root / COMPONENT_ENTRY_NDU_READER)
        if pin(adapter_raw) != COMPONENT_ENTRY_NDU_READER_PIN:
            raise ValueError('unified original393 complete NDU component adapter changed')
        from tools import hia_component_ndu_reader_source as ndu
        if Path(ndu.__file__).read_bytes() != adapter_raw:
            raise ValueError('unified original393 imported another NDU component adapter')
        original, held, ndu_review = ndu.prepare(history.root, raw, take=history.capture)
    if pin(original) != COMPONENT_ENTRY_ORIGINAL:
        raise ValueError('unified original393 component reader predecessor differs')
    guard = (held.root, held.take, held.scope, held.sealed, held.review_raw)
    review = {
        'scope': 'EXPLICIT_ORIGINAL393_COMPONENT_READER_VIEW',
        'comparison_admission': held.review,
        'current_ndu_comparison': ndu_review,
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


STORE_TEST_ENTRY_READER_NDU_FIXTURE = 'tests/fixtures/hia_retained_fixture_ndu_reader_source_v1.json'
STORE_TEST_ENTRY_READER_NDU_FIXTURE_PIN = {'bytes': 65763,
    'sha256': '1e8090cf882514c8ef99374ebaf1383d651dad325efbe60716717acf96c0892e'}


def _store_test_ndu_reader_predecessor(history, physical, engine):
    """Compare the complete NDU successor while executing its actual reader."""
    if history.capture(history.root / STORE_TEST_ENTRY_READER) != physical:
        raise ValueError('retained Store NDU reader argument differs from its physical source')
    from hashlib import sha1
    frozen = history.capture(history.root / STORE_TEST_ENTRY_READER_NDU_FIXTURE)
    if pin(frozen) != STORE_TEST_ENTRY_READER_NDU_FIXTURE_PIN:
        raise ValueError('retained Store NDU reader complete source authority changed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    if (set(value) != {'schema', 'scope', 'path', 'current_source_commit',
                      'original_git_blob', 'current_git_blob', 'relation',
                      'current_reader_execution_required', 'old_reader_executed_as_current',
                      'original_test_methods_changed', 'original_fixed_authorities_changed',
                      'original_budgets_changed', 'qualification_transferred'}
            or value['schema'] != 'hepta.hia.retained-fixture-ndu-reader-source.v1'
            or value['scope'] != 'COMPLETE_READER_COMPARISON_DATA_ONLY'
            or value['path'] != STORE_TEST_ENTRY_READER
            or value['current_reader_execution_required'] is not True
            or any(value[key] is not False for key in (
                'old_reader_executed_as_current', 'original_test_methods_changed',
                'original_fixed_authorities_changed', 'original_budgets_changed',
                'qualification_transferred'))):
        raise ValueError('retained Store NDU reader source scope differs')
    successor = STORE_TEST_ENTRY_READER_EXECUTION_SUCCESSOR
    previous = {'bytes': successor['new_bytes'], 'sha256': successor['new_sha256']}
    old = engine.history_inverse(physical, value['relation'], previous)
    blob = lambda raw: sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
    if (blob(physical) != value['current_git_blob']
            or blob(old) != value['original_git_blob']
            or _forward_source_relation(old, value['relation'], engine) != physical):
        raise ValueError('retained Store NDU reader complete Git source replay differs')
    return old, {
        'scope': value['scope'], 'path': value['path'],
        'authority': {'path': STORE_TEST_ENTRY_READER_NDU_FIXTURE, **pin(frozen)},
        'complete_physical_current': pin(physical),
        'complete_retained_comparison': pin(old),
        'current_git_blob': value['current_git_blob'],
        'original_git_blob': value['original_git_blob'],
        'complete_inverse_and_forward_replay_verified': True,
        'current_reader_execution_required': True,
        'historical_reader_executed_as_current': False,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
    }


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
        ndu_review = None
        if pin(reader) != current:
            successor = STORE_TEST_ENTRY_READER_EXECUTION_SUCCESSOR
            selected = {'bytes': successor['new_bytes'], 'sha256': successor['new_sha256']}
            retained = {'bytes': successor['old_bytes'], 'sha256': successor['old_sha256']}
            if pin(reader) != selected:
                reader, ndu_review = _store_test_ndu_reader_predecessor(history, reader, engine)
            if pin(reader) != selected or retained != current:
                raise ValueError('retained Store test entry complete reader changed')
            execution_current = reader
            reader = engine.history_inverse(reader, successor, retained)
            if _forward_source_relation(reader, successor, engine) != execution_current:
                raise ValueError('retained Store reader successor forward replay differs')
            successor_review = {
                'physical_current': selected, 'retained_reader': retained,
                'complete_inverse_and_forward_replay_verified': True,
                'historical_reader_executed_as_current': False,
            }
            if ndu_review is not None:
                successor_review['physical_current'] = pin(physical_reader)
                successor_review['retained_relation_current'] = selected
        if pin(reader) != current or previous != STORE_TEST_ENTRY_READER_PIN:
            raise ValueError('retained Store test entry complete reader changed')
        prior_reader = engine.history_inverse(reader, row, previous)
        reader_review = {
            'scope': 'EXACT_CURRENT_RETAINED_FIXTURE_READER_SOURCE_SUCCESSOR',
            'path': STORE_TEST_ENTRY_READER,
            'physical_current': pin(physical_reader),
            'current_reader_source_successor': successor_review,
            'current_ndu_reader_source_successor': ndu_review,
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
    if reader_review is not None:
        reader_review['current_reader_execution_verified'] = True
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
NATIVE_COLD_CI_PREDECESSORS = {
 'tests/test_hia_cold_compiler.py': {
     'current': {'bytes': 9891, 'sha256': '9c76304d2ccaaf68a112a663046098ad0ec1032b5a9e831dc3b82d39abf342ba'},
     'original': {'bytes': 9725, 'sha256': '4534eb389b79e6983a04f5a0ac3f64f8aa062a8fd308ee9f8751e353906d2596'},
     'splices': [{
         'current_offset': 200, 'original_offset': 200, 'original': '',
         'current': '\n# Keep the location adapter in the existing Core and verified-kernel CI gate.\n'
                    'from tests.test_hia_native_cold_generation_index import NativeColdGenerationIndexTests\n',
     }],
 },
 'tests/test_hia_native_cold_ci.py': {'current': {'bytes': 16296,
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


# These two new test modules remain current physical inputs. Only the explicit
# original393 view restores their complete, fixed 4681a60 predecessors.
ORIGINAL393_TEST_FIXTURE = 'tests/fixtures/hia_original393_current_test_predecessors_v1.json'
ORIGINAL393_TEST_FIXTURE_PIN = {'bytes': 52366, 'sha256': 'c93faa86cc3a136ab11ee7f6ec1085b3658646ff067b9ddffeb4ac713635f552'}
ORIGINAL393_TEST_PREDECESSORS = {
    'tests/test_hia_core_workspace_pipeline.py': {
        'current': {'bytes': 55776, 'sha256': '4f8987c4de42ae5d7090a03021a00b11f2f904b1ab2d21e5395caff95e354cc1'},
        'original': {'bytes': 23407, 'sha256': '056cc080e82bc10949e119a4922b92748871313df1ed803f9377a855e51c9ab2'}},
    'tests/test_hia_release_install.py': {
        'current': {'bytes': 35712, 'sha256': 'd0b8ab7ad1b63837a9fa26956a0a9848f06422c45ebed66c89af19e0e56159cc'},
        'original': {'bytes': 35511, 'sha256': 'e9066cee6b34ebdf59e68f12a1493c45c57a611860b09c7d18a507b78811a240'}},
}


WORKSPACE_TEST_SOURCE = 'tests/test_hia_core_workspace_pipeline.py'
WORKSPACE_TEST_RELATION_CURRENT = {
    'bytes': 46933,
    'sha256': '7bfcc0c892e6bba2aea81cc8436c8f7a2591de17f5f28acb9b103c0e2130acb8',
}
WORKSPACE_INPUT_CONTROL_ADDITION = {
    'offset': 11533, 'bytes': 8843,
    'sha256': 'a208bc176770c3f0bcaf87d268a814a3b7186a9001b3529e15c7a7736c4eaf18',
}


def _original393_workspace_test_predecessor(physical):
    """Retain the complete input-custody class while composing the fixed old view.

    D2 adds only CoreWorkspacePipelineInputTests to the already reviewed test
    module. Its current controls stay in the physical source and execute in
    the current workspace gate. This data inverse is used only by the explicit
    original393 historical view; it never qualifies those new controls.
    """
    if pin(physical) != ORIGINAL393_TEST_PREDECESSORS[WORKSPACE_TEST_SOURCE]['current']:
        raise ValueError('original393 workspace complete physical successor differs')
    row = WORKSPACE_INPUT_CONTROL_ADDITION
    start, size = row['offset'], row['bytes']
    addition = physical[start:start + size]
    if pin(addition) != {'bytes': size, 'sha256': row['sha256']}:
        raise ValueError('original393 workspace input-control addition differs')
    prior = physical[:start] + physical[start + size:]
    if pin(prior) != WORKSPACE_TEST_RELATION_CURRENT:
        raise ValueError('original393 workspace complete relation predecessor differs')
    if prior[:start] + addition + prior[start:] != physical:
        raise ValueError('original393 workspace complete successor replay differs')
    return prior, {
        'scope': 'EXPLICIT_RETAINED_WORKSPACE_TEST_SOURCE_DATA_ONLY',
        'path': WORKSPACE_TEST_SOURCE,
        'physical_current': pin(physical),
        'complete_relation_predecessor': pin(prior),
        'retained_physical_addition': dict(row),
        'retained_current_test_class': 'CoreWorkspacePipelineInputTests',
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_test_controls_executed_by_historical_view': False,
        'native_product_execution_claimed': False,
    }


def _original393_current_test_predecessors(history, names):
    """Admit both complete current tests before deriving their fixed old view."""
    required = {SELF, ENGINE, ORIGINAL393_TEST_FIXTURE, *ORIGINAL393_TEST_PREDECESSORS}
    if not required <= set(names):
        raise ValueError('original393 current-test view omitted a complete declared input')
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('original393 current-test view imported another current reader')
    raw = history.capture(history.root / ORIGINAL393_TEST_FIXTURE)
    if pin(raw) != ORIGINAL393_TEST_FIXTURE_PIN:
        raise ValueError('original393 current-test fixed relation changed')
    value = json.loads(raw, object_pairs_hook=_pairs)
    fields = {'schema', 'historical_source_commit', 'current_source_commit',
              'original_fixed_131_authority_modified', 'current_test_controls_removed',
              'native_product_execution_claimed', 'files', 'git_blobs'}
    if (type(value) is not dict or set(value) != fields
            or value['schema'] != 'hepta.hia.original393-current-test-predecessors.v1'
            or value['historical_source_commit'] != '4681a60bba48409749160e49cd7d3a5a6018460d'
            or value['current_source_commit'] != '93f1ad5bf6562147d1731af0567cad47cd9a2484'
            or value['original_fixed_131_authority_modified'] is not False
            or value['current_test_controls_removed'] is not False
            or value['native_product_execution_claimed'] is not False
            or type(value['files']) is not dict
            or set(value['files']) != set(ORIGINAL393_TEST_PREDECESSORS)
            or type(value['git_blobs']) is not dict
            or set(value['git_blobs']) != set(ORIGINAL393_TEST_PREDECESSORS)):
        raise ValueError('original393 current-test fixed relation domain differs')
    from tools import hia_frozen_component_sources as engine
    engine_raw = history.capture(history.root / ENGINE)
    if (sha256(engine_raw).hexdigest() != ENGINE_SHA256
            or Path(engine.__file__).read_bytes() != engine_raw):
        raise ValueError('original393 current-test immutable inverse engine differs')
    physical = {name: history.capture(history.root / name)
                for name in ORIGINAL393_TEST_PREDECESSORS}
    for name, expected in ORIGINAL393_TEST_PREDECESSORS.items():
        if pin(physical[name]) != expected['current']:
            raise ValueError('original393 current-test physical source is unreviewed: ' + name)
    # The common source carries the independently reviewed release-fixture
    # successor. Both complete paths must converge on the same original bytes;
    # the intermediate relation endpoint is never called physical current.
    relation_current = dict(physical)
    relation_current[WORKSPACE_TEST_SOURCE], workspace_review = (
        _original393_workspace_test_predecessor(physical[WORKSPACE_TEST_SOURCE]))
    release_prior, release_review = _retained_release_install_source(history, names)
    if (set(release_prior) != {RELEASE_INSTALL_SOURCE}
            or release_review is None
            or pin(release_prior[RELEASE_INSTALL_SOURCE])
               != ORIGINAL393_TEST_PREDECESSORS[RELEASE_INSTALL_SOURCE]['original']):
        raise ValueError('original393 common release source composition differs')
    relation_current[RELEASE_INSTALL_SOURCE] = _forward_source_relation(
        release_prior[RELEASE_INSTALL_SOURCE], value['files'][RELEASE_INSTALL_SOURCE], engine)
    restored = {}
    from hashlib import sha1
    def blob(source):
        return sha1(b'blob ' + str(len(source)).encode() + b'\0' + source).hexdigest()
    for name, expected in ORIGINAL393_TEST_PREDECESSORS.items():
        restored[name] = engine.history_inverse(relation_current[name], value['files'][name],
                                                expected['original'])
        if value['git_blobs'][name] != {
                'current': blob(relation_current[name]), 'original': blob(restored[name])}:
            raise ValueError('original393 current-test complete Git blob identities differ')
        if _forward_source_relation(restored[name], value['files'][name], engine) != relation_current[name]:
            raise ValueError('original393 current-test complete forward replay differs')
    if restored[RELEASE_INSTALL_SOURCE] != release_prior[RELEASE_INSTALL_SOURCE]:
        raise ValueError('original393 common release predecessor routes disagree')
    return restored, {
        'schema': 'hepta.hia.original393-current-test-predecessors-review.v1',
        'scope': 'EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN',
        'reader': {'path': SELF, **pin(_EXECUTED_SOURCE)},
        'inverse_engine': {'path': ENGINE, **pin(engine_raw)},
        'relation': {'path': ORIGINAL393_TEST_FIXTURE, **pin(raw)},
        'historical_source_commit': value['historical_source_commit'],
        'current_source_commit': value['current_source_commit'],
        'complete_physical_sources': {name: pin(source) for name, source in physical.items()},
        'complete_relation_current_sources': {
            name: pin(source) for name, source in relation_current.items()},
        'common_release_source_composition': release_review,
        'common_workspace_source_composition': workspace_review,
        'physical_current_git_blobs': {name: blob(source) for name, source in physical.items()},
        'complete_original_sources': {name: pin(source) for name, source in restored.items()},
        'git_blobs': value['git_blobs'],
        'complete_inverse_and_forward_replay_verified': True,
        'original_fixed_131_authority_modified': False,
        'current_test_modules_rewritten': False,
        'current_test_controls_executed_by_historical_view': False,
        'native_product_execution_claimed': False,
    }


ORIGINAL393_INSTALL_FIXTURE = 'tests/fixtures/hia_original393_install_test_predecessors_v1.json'
ORIGINAL393_INSTALL_FIXTURE_PIN = {
    'bytes': 54673,
    'sha256': '27d93662fadc930365024111b73091e0bd0a18af31034cb6b9c8d98a51f2f092',
}
ORIGINAL393_INSTALL_TESTS = {
    'tests/test_hia_cli_native.py': {
        'current': {'bytes': 57286, 'sha256': '9f1a5b0db2be30230c20a455e5a35d50169fee2a537f037333068c2ee4c3af91'},
        'original': {'bytes': 62446, 'sha256': '81c45847a2c5f44cbdfee0632dc576954602067587cc8fe0eb35f740206601d6'},
    },
    'tests/test_hia_json_wire_native.py': {
        'current': {'bytes': 35559, 'sha256': 'c56211237225060be60737ad4c5a31dcc3befe87d1c76d31fe0181e372faacbe'},
        'original': {'bytes': 34001, 'sha256': 'ee0d0bc9bf0db4104320b6ad89303d8df399b0a7df0cd717e993aa20c6a1fc65'},
    },
}


def _original393_install_test_predecessors(history, names):
    """Bind current wheel fixtures before restoring the fixed nested 131-source view.

    The original393 gate consumes these modules as source data. Current wheel
    installation and the native-default CLI remain in their own original gates.
    """
    selected = set(ORIGINAL393_INSTALL_TESTS).intersection(names)
    if not selected:
        return {}, None
    required = {SELF, ENGINE, ORIGINAL393_INSTALL_FIXTURE, *ORIGINAL393_INSTALL_TESTS}
    if not required.issubset(names):
        raise ValueError('original393 install-test view omitted its complete declared group')
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('original393 install-test view imported another current reader')
    raw = history.capture(history.root / ORIGINAL393_INSTALL_FIXTURE)
    if pin(raw) != ORIGINAL393_INSTALL_FIXTURE_PIN:
        raise ValueError('original393 install-test fixed relation changed')
    value = json.loads(raw, object_pairs_hook=_pairs)
    fields = {'schema', 'historical_source_commit', 'current_source_commit',
              'original_fixed_131_authority_modified', 'current_test_controls_removed',
              'native_product_execution_claimed', 'files', 'git_blobs'}
    if (type(value) is not dict or set(value) != fields
            or value['schema'] != 'hepta.hia.original393-install-test-predecessors.v1'
            or value['historical_source_commit'] != '4681a60bba48409749160e49cd7d3a5a6018460d'
            or value['current_source_commit'] != 'e108c77b530e675364b7f11319d86b83ade7bfec'
            or any(value[name] is not False for name in (
                'original_fixed_131_authority_modified', 'current_test_controls_removed',
                'native_product_execution_claimed'))
            or type(value['files']) is not dict or set(value['files']) != selected
            or type(value['git_blobs']) is not dict or set(value['git_blobs']) != selected):
        raise ValueError('original393 install-test relation domain differs')
    from hashlib import sha1
    from tools import hia_frozen_component_sources as engine
    engine_raw = history.capture(history.root / ENGINE)
    if (sha256(engine_raw).hexdigest() != ENGINE_SHA256
            or Path(engine.__file__).read_bytes() != engine_raw):
        raise ValueError('original393 install-test immutable inverse engine differs')
    physical, restored = {}, {}
    def blob(source):
        return sha1(b'blob ' + str(len(source)).encode() + b'\0' + source).hexdigest()
    for name, expected in ORIGINAL393_INSTALL_TESTS.items():
        physical[name] = history.capture(history.root / name)
        if pin(physical[name]) != expected['current']:
            raise ValueError('original393 install-test physical source is unreviewed: ' + name)
        row = value['files'][name]
        restored[name] = engine.history_inverse(physical[name], row, expected['original'])
        if (value['git_blobs'][name] != {
                'current': blob(physical[name]), 'original': blob(restored[name])}
                or _forward_source_relation(restored[name], row, engine) != physical[name]):
            raise ValueError('original393 install-test complete forward relation differs')
    return restored, {
        'schema': 'hepta.hia.original393-install-test-predecessors-review.v1',
        'scope': 'EXPLICIT_RETAINED_393_SOURCE_CONTROL_DOMAIN',
        'reader': {'path': SELF, **pin(_EXECUTED_SOURCE)},
        'inverse_engine': {'path': ENGINE, **pin(engine_raw)},
        'relation': {'path': ORIGINAL393_INSTALL_FIXTURE, **pin(raw)},
        'complete_physical_sources': {name: pin(source) for name, source in physical.items()},
        'complete_original_sources': {name: pin(source) for name, source in restored.items()},
        'git_blobs': value['git_blobs'],
        'complete_inverse_and_forward_replay_verified': True,
        'original_fixed_131_authority_modified': False,
        'current_test_modules_rewritten': False,
        'current_test_controls_executed_by_historical_view': False,
        'native_product_execution_claimed': False,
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
                         project_native_cold_ci=False, project_bootstrap_matrix=False):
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
    if type(project_bootstrap_matrix) is not bool:
        raise ValueError('Bootstrap matrix projection must be explicitly boolean')
    if project_native_cold_ci and (project_artifact_inventory or project_delivery_source9
                                   or project_qualifier_caller):
        raise ValueError('original393 native-CI cannot mix a different retained domain')
    if _merged_source_v2(root):
        from tools import hia_merge_source_history_v2 as merged
        with merged.original_source_view(root, destination, names, take=take,
                project_registration=project_registration,
                project_store_sources=project_store_sources,
                project_qualifier_caller=project_qualifier_caller,
                project_caller_entries=project_caller_entries,
                project_artifact_inventory=project_artifact_inventory,
                project_delivery_source9=project_delivery_source9,
                project_native_cold_ci=project_native_cold_ci,
                project_bootstrap_matrix=project_bootstrap_matrix) as result:
            yield result
        return
    if _merged_source(root):
        from tools import hia_merge_source_history as merged
        with merged.original_source_view(root, destination, names, take=take,
                project_registration=project_registration,
                project_store_sources=project_store_sources,
                project_qualifier_caller=project_qualifier_caller,
                project_caller_entries=project_caller_entries,
                project_artifact_inventory=project_artifact_inventory,
                project_delivery_source9=project_delivery_source9,
                project_native_cold_ci=project_native_cold_ci,
                project_bootstrap_matrix=project_bootstrap_matrix) as result:
            yield result
        return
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
    gate_sources, gate_history = ({}, None)
    if project_store_sources or project_qualifier_caller:
        gate_sources, gate_history = additive_caller_gate_predecessors(history, names)
    gate_review = gate_history['review'] if gate_history is not None else None
    gate_review_before = json.dumps(gate_review, sort_keys=True)
    gate_sources_before = dict(gate_sources)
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
    cold_support_sources, cold_support_review = ({}, None)
    proof_sources, proof_review = ({}, None)
    release_sources, release_review = ({}, None)
    matrix_sources, matrix_review = ({}, None)
    deadline_sources, deadline_review = ({}, None)
    if project_store_sources:
        store_sources, store_review = _retained_store_sources(history, names)
        store_test_sources, store_test_history, store_test_reader_review = _store_test_entry_source(history, names)
        unified_sources, unified_review = _unified393_sources(history, names)
        component_sources, component_history = _original_component_entry(history, names, unified_review)
        scoped_sources, scoped_review = _scoped_source_predecessors(history, names, unified_review)
        scoped_reader_sources, scoped_reader_review = _scoped_reader_predecessor(
            history, names, scoped_sources, scoped_review)
        bootstrap_sources, bootstrap_review = _bootstrap_source_predecessor(history, names)
        cold_support_sources, cold_support_review = _retained_cold_compiler_source(history, names)
        release_sources, release_review = _retained_release_install_source(history, names)
        # Source2 has its own complete older endpoint and independently admits
        # this same physical addition before replaying its unchanged fixture.
        if not project_qualifier_caller:
            proof_sources, proof_review = _retained_proof_caller_source(history, names)
    if project_store_sources or project_bootstrap_matrix:
        matrix_sources, matrix_review = bootstrap_matrix_source_predecessors(history, names)
        deadline_sources, deadline_review = _retained_deadline_caller_source(history, names)
    proof_review_before = json.dumps(proof_review, sort_keys=True)
    release_review_before = json.dumps(release_review, sort_keys=True)
    matrix_review_before = json.dumps(matrix_review, sort_keys=True)
    deadline_review_before = json.dumps(deadline_review, sort_keys=True)
    scoped_review_before = json.dumps(scoped_review, sort_keys=True)
    scoped_reader_review_before = json.dumps(scoped_reader_review, sort_keys=True)
    bootstrap_review_before = json.dumps(bootstrap_review, sort_keys=True)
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
    current_test_sources, current_test_review = ({}, None)
    install_test_sources, install_test_review = ({}, None)
    if project_native_cold_ci:
        native_ci_sources, native_ci_review = _native_cold_ci_predecessor_sources(history, names)
        current_test_sources, current_test_review = _original393_current_test_predecessors(history, names)
        install_test_sources, install_test_review = _original393_install_test_predecessors(history, names)
    native_ci_review_before = json.dumps(native_ci_review, sort_keys=True)
    current_test_review_before = json.dumps(current_test_review, sort_keys=True)
    install_test_review_before = json.dumps(install_test_review, sort_keys=True)
    destination = Path(destination).absolute()
    destination.mkdir(mode=0o700, exist_ok=False)
    expected = {}
    for name in names:
        if type(name) is not str:
            raise ValueError('original source view has a non-string source name')
        actual = history.capture(history.root / name)
        raw = qualifier_sources.get(name, store_sources.get(name,
            history.prior_sources.get(name, gate_sources.get(name, actual))))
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
        if name in release_sources:
            if raw not in (actual, release_sources[name]):
                raise ValueError('retained release installer and another source projection differ')
            raw = release_sources[name]
        if name in proof_sources:
            if raw not in (actual, proof_sources[name]):
                raise ValueError("retained proof caller and another source projection differ")
            raw = proof_sources[name]
        if name in matrix_sources:
            if raw not in (actual, matrix_sources[name]):
                raise ValueError('Bootstrap matrix and another source projection differ')
            raw = matrix_sources[name]
        if name in deadline_sources:
            if raw not in (actual, deadline_sources[name]):
                raise ValueError('retained deadline caller and another source projection differ')
            raw = deadline_sources[name]
        if name in native_ci_sources:
            if raw not in (actual, native_ci_sources[name]):
                raise ValueError('original393 native-CI and another source projection differ')
            raw = native_ci_sources[name]
        if name in current_test_sources:
            if raw not in (actual, current_test_sources[name]):
                raise ValueError('original393 current-test and another source projection differ')
            raw = current_test_sources[name]
        if name in install_test_sources:
            if raw not in (actual, install_test_sources[name]):
                raise ValueError('original393 install-test and another source projection differ')
            raw = install_test_sources[name]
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
    record['retained_cold_compiler_source_history'] = cold_support_review
    record['retained_proof_caller_source_history'] = proof_review
    record['retained_release_install_source_history'] = release_review
    record['retained_bootstrap_matrix_source_history'] = matrix_review
    record['retained_deadline_caller_source_history'] = deadline_review
    record['retained_original_component_reader_history'] = component_review
    record['caller_qualifier_source_history'] = qualifier_review
    record['additive_caller_gate_source_history'] = gate_review
    record['original_caller_class_source_history'] = class_review
    record['original_native_cold_ci_source_history'] = native_ci_review
    record['original393_current_test_predecessors'] = current_test_review
    record['original393_install_test_predecessors'] = install_test_review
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
        verify_additive_caller_gate_sources(history, gate_history)
        if (gate_sources != gate_sources_before
                or json.dumps(record.get('additive_caller_gate_source_history'),
                              sort_keys=True) != gate_review_before):
            raise ValueError('additive caller gate original view changed during its fixed controls')
        if (store_test_history is not None or unified_review is not None or component_history is not None
                or scoped_review is not None or bootstrap_review is not None
                or cold_support_review is not None or proof_review is not None
                or release_review is not None or matrix_review is not None
                or deadline_review is not None
                or current_test_review is not None or gate_history is not None):
            _terminal_physical(history)
        if json.dumps(record.get('retained_original_component_reader_history'), sort_keys=True) != component_review_before:
            raise ValueError('unified original393 component reader review changed')
        if json.dumps(record.get('retained_scoped_reader_source_history'), sort_keys=True) != scoped_reader_review_before:
            raise ValueError('original393 scoped reader source review changed')
        if json.dumps(record.get('retained_scoped_source_history'), sort_keys=True) != scoped_review_before:
            raise ValueError('original393 scoped source review changed')
        if json.dumps(record.get('retained_bootstrap_source_history'), sort_keys=True) != bootstrap_review_before:
            raise ValueError('original393 bootstrap source review changed')
        if (json.dumps(release_review, sort_keys=True) != release_review_before
                or json.dumps(record.get('retained_release_install_source_history'),
                              sort_keys=True) != release_review_before):
            raise ValueError('retained release installer source review changed')
        if (json.dumps(proof_review, sort_keys=True) != proof_review_before
                or json.dumps(record.get('retained_proof_caller_source_history'),
                              sort_keys=True) != proof_review_before):
            raise ValueError('retained proof caller source review changed')
        if (json.dumps(matrix_review, sort_keys=True) != matrix_review_before
                or json.dumps(record.get('retained_bootstrap_matrix_source_history'),
                              sort_keys=True) != matrix_review_before):
            raise ValueError('retained Bootstrap matrix source review changed')
        if (json.dumps(deadline_review, sort_keys=True) != deadline_review_before
                or json.dumps(record.get('retained_deadline_caller_source_history'),
                              sort_keys=True) != deadline_review_before):
            raise ValueError('retained deadline caller source review changed')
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
        if json.dumps(record.get('original393_current_test_predecessors'), sort_keys=True) != current_test_review_before:
            raise ValueError('original393 current-test source relation changed during its fixed controls')
        if json.dumps(record.get('original393_install_test_predecessors'), sort_keys=True) != install_test_review_before:
            raise ValueError('original393 install-test source relation changed during its fixed controls')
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
