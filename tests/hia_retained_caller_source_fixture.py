"""Complete physical inputs for retained caller source controls.

Four named source classes keep their original methods and original data
domains. Current files are captured before their complete fixed relations are
replayed into a private fixture. The Store class loads three historical test
modules only to check its original 61-method declaration. Their methods are
never run here; the current 62-method gate remains a separate execution.
"""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import importlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from unittest.mock import patch

SOURCE = 'tests/hia_retained_caller_source_fixture.py'
FIXTURE = 'tests/fixtures/hia_retained_caller_source_fixture_v1.json'
FIXTURE_SHA256 = '207947081d2fea9853b1310c16ee9be8adeda03b95ba0d41f71d44eca17ec975'
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
SCHEMA = 'hepta.hia.retained-caller-source-fixture.v1'
CLASSES = {
    'journal-callers': ('tests.test_hia_journal_caller_preparation', 'JournalCallerPreparationSourceTests'),
    'journal-installed': ('tests.test_hia_journal_installed_preparation', 'JournalInstalledPreparationSourceTests'),
    'artifact-terminal': ('tests.test_hia_service_artifact_worker_terminal', 'ServiceArtifactWorkerTerminalSourceTests'),
    'store-transaction': ('tests.test_hia_store_transaction_native', 'StoreTransactionSourceTests'),
}
METADATA_MODULES = ('tests.test_hia_agent_journal_native',
                    'tests.test_hia_execution_budget_native',
                    'tests.test_hia_slot_ledger_native')
ADDITIONAL_CURRENT_ID = ('tests.test_hia_execution_budget_native.ExecutionBudgetSourceTests.'
                         'test_fixture_cold_refusals_keep_cause_and_precede_all_effects')
CONTROL_SOURCES = {
    'tests/test_hia_journal_caller_preparation.py': {
        'domain': 'journal-callers',
        'current': {'bytes': 14302, 'sha256': '5d02f322424931248e05fc258d57aa98ab3231cab3dcd3fb20fa70def4a36d98'},
        'original': {'bytes': 14123, 'sha256': 'd13615999b14a96b772865b9a02ea22ad55c7703cee8aa8196ee16aaabc6cab4'},
    },
    'tests/test_hia_journal_installed_preparation.py': {
        'domain': 'journal-installed',
        'current': {'bytes': 19126, 'sha256': 'd5a69a0b524346e9b762efe165068740522bbd3437f319717cd8ea4a59d2a6f3'},
        'original': {'bytes': 18942, 'sha256': '11807dc108facefd2785a4d6de707fa3c8563101dd6fa93e0791a38ec4e8d50e'},
    },
    'tests/test_hia_service_artifact_worker_terminal.py': {
        'domain': 'artifact-terminal',
        'current': {'bytes': 23045, 'sha256': 'bbfe98ec1af02b0452d36d0b5d5e5ff5178bebe64d35d3bb2255d53ee0870fef'},
        'original': {'bytes': 22859, 'sha256': 'bedf1e937cfb9d4a3d07295b100e66378d0effd9135fb7cceeb694adc351fe73'},
    },
    'tests/test_hia_store_transaction_native.py': {
        'domain': 'store-transaction',
        'current': {'bytes': 56436, 'sha256': '0236a24e6f5268fc31ff7febb7bfa4cf5e013db6a3d30e70548378a5168459f9'},
        'original': {'bytes': 56263, 'sha256': '9358259e492e459acd14a42053a01aa7bafcbff6b95cce125e5da2018cce105d'},
    },
}


def _pin(raw):
    if type(raw) is not bytes:
        raise ValueError('retained fixture source is not immutable complete bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _name(value):
    if (type(value) is not str or not value or value.startswith('/')
            or any(part in ('', '.', '..', '.git') for part in value.split('/'))
            or '\\' in value):
        raise ValueError('retained fixture source path is not canonical')
    return value


def _physical(path):
    path = Path(path).absolute()
    if '..' in path.parts:
        raise ValueError('retained fixture path is not normalized')
    directory = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    try:
        for part in path.parts[1:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=directory)
            os.close(directory)
            directory = following
        leaf = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                       dir_fd=directory)
        before = os.fstat(leaf)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or not 0 <= before.st_size <= 2 << 20):
            raise ValueError('retained fixture input is not one bounded regular file')
        with os.fdopen(leaf, 'rb') as stream:
            leaf = None
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        if len(raw) != before.st_size or any(
                getattr(before, key) != getattr(after, key) for key in fields):
            raise ValueError('retained fixture input changed during capture')
        return raw, stat.S_IMODE(before.st_mode)
    except OSError as error:
        raise ValueError('retained fixture physical input is unavailable: ' + str(path)) from error
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE = _physical(_EXECUTED_PATH)


def _executed():
    origin = globals().get('__file__')
    if (type(origin) is not str or Path(origin).absolute() != _EXECUTED_PATH
            or _physical(_EXECUTED_PATH) != _EXECUTED_SOURCE):
        raise ValueError('retained fixture reader differs from its import-time source')


def _pairs(rows):
    result = {}
    for key, value in rows:
        if key in result:
            raise ValueError('duplicate retained fixture authority field')
        result[key] = value
    return result


def _authority(raw):
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('retained fixture complete source authority changed')
    value = json.loads(raw, object_pairs_hook=_pairs)
    if (type(value) is not dict or set(value) != {'schema', 'scope', 'domains', 'provenance'}
            or value['schema'] != SCHEMA
            or value['scope'] != 'RETAINED_SOURCE_CONTROL_DATA_ONLY'
            or set(value['domains']) != set(CLASSES)):
        raise ValueError('retained fixture authority has a different scope')
    return value


class ControlSourceRelation:
    """A held four-input relation for an explicit outer historical data view.

    This admits one complete class-entry change. It does not construct a class
    fixture, change a module binding, import the old test, or run any test.
    """
    def __init__(self, root, name, raw, take):
        _executed()
        if type(name) is not str or name not in CONTROL_SOURCES:
            raise ValueError('unknown complete retained test source relation')
        self.root = Path(root).absolute()
        if self.root != self.root.resolve(strict=True):
            raise ValueError('retained test source relation root is redirected')
        self.name, self.take = name, take
        self.captured, self.loaded = {}, {}
        expected = CONTROL_SOURCES[name]
        if _pin(raw) != expected['current']:
            raise ValueError('retained test relation requires the complete current source')
        for selected in (name, FIXTURE, ENGINE, SOURCE):
            actual = _physical(self.root / selected)
            supplied = take(self.root / selected)
            if type(supplied) is not bytes or supplied != actual[0]:
                raise ValueError('retained test relation capture differs from physical bytes')
            self.captured[selected] = actual
        if self.captured[name][0] != raw:
            raise ValueError('retained test relation argument differs from physical input')
        if (self.captured[SOURCE][0] != _EXECUTED_SOURCE[0]
                or _pin(self.captured[ENGINE][0]) != ENGINE_PIN):
            raise ValueError('retained test relation complete reader source changed')
        value = _authority(self.captured[FIXTURE][0])['domains'][expected['domain']]
        if (value['current'].get(name) != expected['current']
                or value['stage'].get(name) != expected['original']):
            raise ValueError('retained test relation has a different complete source pair')
        engine = importlib.import_module('tools.hia_frozen_component_sources')
        for selected, module in ((ENGINE, engine), (SOURCE, sys.modules[__name__])):
            origin = getattr(module, '__file__', None)
            if type(origin) is not str:
                raise ValueError('retained test relation reader has no physical origin')
            path = Path(origin).absolute()
            actual = _physical(path)
            if actual[0] != self.captured[selected][0]:
                raise ValueError('retained test relation executed a different reader')
            self.loaded[selected] = (module, path, actual)
        self.original = engine.history_inverse(raw, value['relations'][name], expected['original'])
        self.sealed = (tuple(sorted(self.captured.items())), tuple(sorted(self.loaded.items())))
        self.report_raw = json.dumps({
            'schema': 'hepta.hia.retained-test-entry-source-relation.v1',
            'scope': 'EXPLICIT_OUTER_HISTORICAL_SOURCE_DATA_ONLY',
            'path': name, 'physical': expected['current'], 'comparison': expected['original'],
            'physical_inputs': {path: {**_pin(data), 'mode': mode}
                                for path, (data, mode) in self.sealed[0]},
            'historical_test_module_imported': False,
            'historical_test_methods_executed': False,
            'current_test_methods_executed': False,
            'qualification_transferred': False,
        }, sort_keys=True, separators=(',', ':'))
        self.scope = (self.root, self.name, self.take, self.original, self.report_raw)
        verify_test_source(self)

    @property
    def report(self):
        return json.loads(self.report_raw)


def original_test_source(root, name, raw, *, take=Path.read_bytes):
    """Return one fixed original file and its still-held physical admission.

    Only an explicit outer source-data view may use the returned bytes. That
    caller must retain the admission and invoke verify_test_source after every
    subsequent callback, comparison and source-data consumer has finished.
    """
    admission = ControlSourceRelation(root, name, raw, take)
    return admission.original, admission


def _test_source_state(admission):
    if type(admission) is not ControlSourceRelation:
        raise ValueError('retained test source relation admission is not authentic')
    if ((tuple(sorted(admission.captured.items())), tuple(sorted(admission.loaded.items())))
            != admission.sealed
            or (admission.root, admission.name, admission.take, admission.original,
                admission.report_raw) != admission.scope):
        raise ValueError('retained test source relation capture or scope changed')


def verify_test_source(admission):
    _executed()
    _test_source_state(admission)
    for name, (raw, _) in admission.sealed[0]:
        if admission.take(admission.root / name) != raw:
            raise ValueError('retained test relation changed at terminal callback')
    _test_source_state(admission)
    for name, expected in admission.sealed[0]:
        if _physical(admission.root / name) != expected:
            raise ValueError('retained test relation changed at terminal physical read')
    for name, (module, path, expected) in admission.sealed[1]:
        origin = getattr(module, '__file__', None)
        if (type(origin) is not str or Path(origin).absolute() != path
                or _physical(path) != expected or expected[0] != admission.captured[name][0]):
            raise ValueError('retained test relation loaded reader changed')
    _executed()


class Fixture:
    def __init__(self, root, domain, *, take=Path.read_bytes):
        _executed()
        if type(domain) is not str or domain not in CLASSES:
            raise ValueError('unknown retained source class domain')
        self.root = Path(root).absolute()
        if self.root != self.root.resolve(strict=True):
            raise ValueError('retained fixture selected root is redirected')
        self.domain, self.take = domain, take
        self.captured = {}
        self.loaded = {}
        self.temporary = None
        self.stage = None
        self.closed = False
        self.sealed = None
        self.scope = None
        self.stage_sealed = None
        self.report_raw = None
        try:
            authority = _authority(self.read(FIXTURE))
            selected = authority['domains'][domain]
            if (set(selected) != {'class', 'current', 'stage', 'relations', 'current62_ids'}
                    or selected['class'] != '.'.join(CLASSES[domain])
                    or not set(selected['stage']) <= set(selected['current'])
                    or not set(selected['relations']) <= set(selected['stage'])):
                raise ValueError('retained fixture selected input domain differs')
            for name, expected in selected['current'].items():
                if _pin(self.read(_name(name))) != expected:
                    raise ValueError('retained fixture complete current source differs: ' + name)
            if self.read(SOURCE) != _EXECUTED_SOURCE[0]:
                raise ValueError('retained fixture selected reader differs from executed source')
            if _pin(self.read(ENGINE)) != ENGINE_PIN:
                raise ValueError('retained fixture complete relation engine changed')
            engine = importlib.import_module('tools.hia_frozen_component_sources')
            self.bind(ENGINE, engine)
            self.bind(SOURCE, sys.modules[__name__])
            stage_sources = {}
            for name, expected in selected['stage'].items():
                raw = self.captured[name][0]
                if name in selected['relations']:
                    raw = engine.history_inverse(raw, selected['relations'][name], expected)
                if _pin(raw) != expected:
                    raise ValueError('retained fixture complete historical source differs: ' + name)
                stage_sources[name] = (raw, self.captured[name][1])
            self.current62_ids = tuple(selected['current62_ids'])
            if domain == 'store-transaction':
                if (len(self.current62_ids) != 62 or len(set(self.current62_ids)) != 62
                        or self.current62_ids.count(ADDITIONAL_CURRENT_ID) != 1):
                    raise ValueError('retained fixture current 62-method declaration differs')
            elif self.current62_ids:
                raise ValueError('non-Store fixture claimed a current Store declaration')
            self.temporary = tempfile.TemporaryDirectory(prefix='hia-retained-source-')
            self.stage = Path(self.temporary.name)
            for name, (raw, mode) in stage_sources.items():
                path = self.stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
                path.chmod(mode)
            self.stage_sealed = tuple(sorted(stage_sources.items()))
            self.sealed = (tuple(sorted(self.captured.items())), tuple(sorted(self.loaded.items())))
            self.report_raw = json.dumps({
                'schema': SCHEMA, 'domain': domain,
                'scope': 'RETAINED_SOURCE_CONTROL_DATA_ONLY',
                'physical_current': {name: {**_pin(raw), 'mode': mode}
                                     for name, (raw, mode) in self.sealed[0]},
                'historical_data': {name: {**_pin(raw), 'mode': mode}
                                    for name, (raw, mode) in self.stage_sealed},
                'executed_relation_readers': {
                    name: {'path': str(path), **_pin(raw), 'mode': mode}
                    for name, (_, path, (raw, mode)) in self.sealed[1]},
                'historical61_methods_executed': False,
                'current62_methods_executed': False,
                'original_native_qualification_transferred': False,
                'whole_native_qualified': False,
            }, sort_keys=True, separators=(',', ':'))
            self.scope = (self.root, self.domain, self.take, self.stage,
                          self.current62_ids, self.stage_sealed, self.report_raw)
            self.verify()
        except BaseException:
            if self.temporary is not None:
                self.temporary.cleanup()
            raise

    def read(self, name):
        name = _name(name)
        actual = _physical(self.root / name)
        raw = self.take(self.root / name)
        if (type(raw) is not bytes or raw != actual[0]
                or name in self.captured and self.captured[name] != actual):
            raise ValueError('retained fixture read differs from its complete physical input')
        self.captured[name] = actual
        return raw

    def bind(self, name, module):
        origin = getattr(module, '__file__', None)
        if type(origin) is not str:
            raise ValueError('retained fixture executed reader has no physical origin')
        path = Path(origin).absolute()
        actual = _physical(path)
        if actual[0] != self.captured[name][0]:
            raise ValueError('retained fixture executed reader differs from captured input')
        self.loaded[name] = (module, path, actual)

    @property
    def report(self):
        return json.loads(self.report_raw)

    def _state(self):
        if self.closed or self.sealed is None:
            raise ValueError('retained fixture is not an open sealed scope')
        if ((tuple(sorted(self.captured.items())), tuple(sorted(self.loaded.items()))) != self.sealed
                or (self.root, self.domain, self.take, self.stage,
                    self.current62_ids, self.stage_sealed, self.report_raw) != self.scope):
            raise ValueError('retained fixture capture aliases or scope changed')

    def verify(self):
        _executed()
        self._state()
        for name, (raw, _) in self.sealed[0]:
            if self.take(self.root / name) != raw:
                raise ValueError('retained fixture source changed at terminal callback')
        self._state()
        # Every callback completes before any final direct physical read.
        for name, expected in self.sealed[0]:
            if _physical(self.root / name) != expected:
                raise ValueError('retained fixture source changed at terminal physical read')
        for name, (module, path, expected) in self.sealed[1]:
            origin = getattr(module, '__file__', None)
            if (type(origin) is not str or Path(origin).absolute() != path
                    or _physical(path) != expected or expected[0] != self.captured[name][0]):
                raise ValueError('retained fixture loaded reader changed')
        found, found_directories = set(), set()
        for base, directories, files in os.walk(self.stage, followlinks=False):
            for directory in directories:
                if (Path(base) / directory).is_symlink():
                    raise ValueError('retained fixture private directory was redirected')
                found_directories.add((Path(base) / directory).relative_to(self.stage).as_posix())
            for leaf in files:
                found.add((Path(base) / leaf).relative_to(self.stage).as_posix())
        if found != {name for name, _ in self.stage_sealed}:
            raise ValueError('retained fixture complete private inventory changed')
        expected_directories = {parent.as_posix() for name, _ in self.stage_sealed
                                for parent in Path(name).parents if parent != Path('.')}
        if found_directories != expected_directories:
            raise ValueError('retained fixture complete private directory inventory changed')
        for name, expected in self.stage_sealed:
            if _physical(self.stage / name) != expected:
                raise ValueError('retained fixture complete private bytes or mode changed')
        _executed()

    def close(self):
        if self.closed:
            return
        try:
            self.verify()
        finally:
            self.closed = True
            if self.temporary is not None:
                self.temporary.cleanup()


@contextmanager
def _roots(changes):
    # Context registration precedes each mutation. Partial entry always unwinds.
    with ExitStack() as scopes:
        for module, stage in changes:
            scopes.enter_context(patch.object(module, 'ROOT', stage))
        yield
        if any(getattr(module, 'ROOT', None) is not stage for module, stage in changes):
            raise ValueError('retained source class changed its active fixture roots')


def _metadata_origin(module, root, name, raw):
    origin = getattr(module, '__file__', None)
    if (type(origin) is not str or Path(origin).absolute() != root / name
            or _physical(Path(origin))[0] != raw):
        raise ValueError('retained Store metadata module has a foreign physical origin')


@contextmanager
def _historical_metadata(fixture):
    fixture.verify()
    if fixture.domain != 'store-transaction':
        raise ValueError('historical Store metadata requires the explicit Store source class')
    from tools.run_hia_unittest_gate import load_declared_suite
    gate = sys.modules['tools.run_hia_unittest_gate']
    gate_name = 'tools/run_hia_unittest_gate.py'
    if gate_name not in fixture.captured:
        raise ValueError('retained Store metadata loader was not captured')
    _metadata_origin(gate, fixture.root, gate_name, fixture.captured[gate_name][0])
    _, current_ids = load_declared_suite(METADATA_MODULES)
    if tuple(current_ids) != fixture.current62_ids:
        raise ValueError('current 62-method declaration changed before historical planning')
    parents, saved = {}, {}
    for name in METADATA_MODULES:
        path = name.replace('.', '/') + '.py'
        module = sys.modules[name]
        _metadata_origin(module, fixture.root, path, fixture.captured[path][0])
        parent_name, child = name.rsplit('.', 1)
        parent = sys.modules[parent_name]
        saved[name] = module
        parents[name] = (parent, child, child in vars(parent), vars(parent).get(child))
    old_bytecode = sys.dont_write_bytecode
    installed = {}
    try:
        sys.dont_write_bytecode = True
        for name in METADATA_MODULES:
            path = fixture.stage / (name.replace('.', '/') + '.py')
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            parent, child, _, _ = parents[name]
            setattr(parent, child, module)
            installed[name] = module
            spec.loader.exec_module(module)
        sys.dont_write_bytecode = old_bytecode
        fixture.verify()
        yield
        if sys.dont_write_bytecode is not old_bytecode:
            raise ValueError('retained Store metadata changed the bytecode setting')
        for name, module in installed.items():
            parent, child, _, _ = parents[name]
            if (sys.modules.get(name.rsplit('.', 1)[0]) is not parent
                    or sys.modules.get(name) is not module or getattr(parent, child, None) is not module):
                raise ValueError('retained Store metadata aliases changed during planning')
            path = name.replace('.', '/') + '.py'
            _metadata_origin(module, fixture.stage, path, dict(fixture.stage_sealed)[path][0])
    finally:
        sys.dont_write_bytecode = old_bytecode
        for name, module in saved.items():
            sys.modules[name] = module
            parent, child, existed, value = parents[name]
            sys.modules[name.rsplit('.', 1)[0]] = parent
            if existed:
                setattr(parent, child, value)
            else:
                vars(parent).pop(child, None)
        _, restored_ids = load_declared_suite(METADATA_MODULES)
        if tuple(restored_ids) != fixture.current62_ids:
            raise ValueError('current 62-method declaration did not restore exactly')
        fixture.verify()


@contextmanager
def _class_scope(module, domain, bound):
    _executed()
    origin = getattr(module, '__file__', None)
    if (type(origin) is not str or Path(origin).absolute() != bound[0]
            or _physical(bound[0]) != bound[1]):
        raise ValueError('retained source test module changed since binding')
    root = Path(module.ROOT).absolute()
    path = CLASSES[domain][0].replace('.', '/') + '.py'
    if bound[0] != root / path:
        raise ValueError('retained source class root differs from its actual module')
    fixture = Fixture(root, domain)
    owners, owner_sources = [], []
    try:
        from tests import hia_installed_distribution_history as installed
        from tests import hia_component_authoring_history as component
        owners = [module, installed, component]
        if domain == 'store-transaction':
            from tools import qualify_hia_store_transaction as transaction
            owners.append(transaction)
        for owner in owners:
            origin = getattr(owner, '__file__', None)
            if type(origin) is not str:
                raise ValueError('retained source class reader has no physical origin')
            try:
                name = Path(origin).absolute().relative_to(root).as_posix()
            except ValueError as error:
                raise ValueError('retained source class reader escaped the physical root') from error
            if name not in fixture.captured:
                raise ValueError('retained source class reader was not captured: ' + name)
            _metadata_origin(owner, root, name, fixture.captured[name][0])
            owner_sources.append((owner, name))
        with ExitStack() as scopes:
            if domain == 'store-transaction':
                scopes.enter_context(_historical_metadata(fixture))
            scopes.enter_context(_roots([(owner, fixture.stage) for owner in owners]))
            yield fixture
    finally:
        fixture.close()
        for owner, name in owner_sources:
            _metadata_origin(owner, root, name, fixture.captured[name][0])
        if _physical(bound[0]) != bound[1]:
            raise ValueError('retained source test module changed at class cleanup')


def bind(cls, domain):
    """Scope only one named Source class; preserve every original method body."""
    _executed()
    if type(domain) is not str or domain not in CLASSES:
        raise ValueError('retained fixture binding is not one original source class')
    module_name, class_name = CLASSES[domain]
    if (cls.__name__ != class_name
            or cls.__module__ not in (module_name, module_name.rsplit('.', 1)[-1], '__main__')
            or '_retained_source_fixture_bound' in cls.__dict__):
        raise ValueError('retained fixture binding is not one original source class')
    module = sys.modules[cls.__module__]
    if getattr(module, class_name, None) is not cls:
        raise ValueError('retained source class is not its actual module binding')
    origin = getattr(module, '__file__', None)
    if type(origin) is not str:
        raise ValueError('retained source class has no physical source')
    path = Path(origin).absolute()
    bound = (path, _physical(path))
    original = cls.setUpClass

    @classmethod
    def setUpClass(selected):
        if selected is not cls:
            raise ValueError('retained fixture cannot transfer to another test class')
        scope = ExitStack()
        selected.addClassCleanup(scope.close)
        scope.enter_context(_class_scope(module, domain, bound))
        original()

    cls.setUpClass = setUpClass
    cls._retained_source_fixture_bound = (domain, bound)
