"""Explicit current source custody and retained compiler-role test data.

Only two assertions have an older, closed input domain. Their unchanged test
bodies receive named private data; every current file remains physically bound
and the current compiler and distribution inventory have separate controls.
"""
from contextlib import contextmanager
from hashlib import sha256
import ast
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import tempfile

SELF = 'tests/hia_current_caller_input_profile.py'
PROFILE = 'tests/fixtures/hia_current_caller_input_profile_v1.json'
PROFILE_PIN = {'bytes': 197351, 'sha256': 'f928133b554edfa79afafa8da40dedf3fa47f109d70cc67c288c29511aa06904'}
CONTRACT = 'hepta/hia_agent_contract.py'
RESOURCE_CALLER = 'tests/test_hia_agent_installed_resources.py'
SOLVER_CONTROL = 'tests/test_hia_retained_solver_contract_data.py'
SOLVER_METHOD = 'test_exact_inverse_forward_preserves_actual_capture_and_modes'
RESOURCE_METHOD = 'test_source_builder_roles_remain_closed_and_compiler_data_remains_packaged'
ROLE_NAMES = ('DISCOVERY_FILES', 'NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES',
              'COMPILER_BUILD_FILES', 'PUBLICATION_BUILD_FILES', 'BACKEND_BUILD_FILES',
              'EMITTER_BUILD_FILES', 'BYTE_WRAPPER_BUILD_FILES', 'MACHINE_OBJECT_BUILD_FILES',
              'EXECUTION_OBSERVATION_BUILD_FILES', 'CONTINUATION_BUILD_FILES')
_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
ROOT = _EXECUTED_PATH.parents[1]


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('current caller history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _read(path):
    path = Path(path).absolute()
    if '..' in path.parts or path != path.resolve(strict=True):
        raise ValueError('current caller history source path is redirected')
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or not 0 <= before.st_size <= 64 << 20):
        raise ValueError('current caller history requires a bounded single-link source')
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_nlink', 'st_size',
              'st_mtime_ns', 'st_ctime_ns')
    witness = lambda info: tuple(getattr(info, name) for name in fields)
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(before.st_size + 1)
        after = os.fstat(stream.fileno())
    if (len(raw) != before.st_size or witness(before) != witness(opened)
            or witness(before) != witness(after) or witness(before) != witness(path.lstat())):
        raise ValueError('current caller history source changed while reading')
    return raw, witness(before)


class Capture:
    def __init__(self, root, take=Path.read_bytes):
        self.root = Path(root).absolute()
        if self.root != self.root.resolve(strict=True):
            raise ValueError('current caller history root is redirected')
        self.take = take
        self.rows = {}
        self._initial = {}
        self._root = self.root
        self._take = take
        self._rows = self.rows
        info = self.root.stat()
        self._root_identity = (info.st_dev, info.st_ino)

    def read(self, name):
        path = PurePosixPath(name)
        if (type(name) is not str or str(path) != name or path.is_absolute()
                or '..' in path.parts or '\\' in name or '\x00' in name):
            raise ValueError('current caller history source name is not canonical')
        actual = _read(self.root / name)
        if name in self.rows and self.rows[name] != actual:
            raise ValueError('current caller history physical capture changed')
        if self.take(self.root / name) != actual[0]:
            raise ValueError('current caller history callback differs from physical bytes')
        self.rows[name] = actual
        self._initial[name] = actual
        return actual[0]

    def verify(self):
        if self.root != self._root or self.take is not self._take or self.rows is not self._rows:
            raise ValueError('current caller history source custody owner changed')
        if self.rows != self._initial:
            raise ValueError('current caller history capture map changed')
        snapshot = dict(self._initial)
        for name, (raw, _) in snapshot.items():
            if self.take(self.root / name) != raw:
                raise ValueError('current caller history terminal callback differs')
        if self.rows != snapshot:
            raise ValueError('current caller history capture map changed')
        info = self.root.stat()
        if (info.st_dev, info.st_ino) != self._root_identity:
            raise ValueError('current caller history physical root changed')
        for name, actual in snapshot.items():
            if _read(self.root / name) != actual:
                raise ValueError('current caller history terminal physical source differs')


def profile(capture=None, *, current_package=False):
    capture = Capture(ROOT) if capture is None else capture
    raw = capture.read(PROFILE)
    if pin(raw) != PROFILE_PIN:
        raise ValueError('current caller history complete profile differs')
    if capture.read(SELF) != _EXECUTED_SOURCE or _read(_EXECUTED_PATH)[0] != _EXECUTED_SOURCE:
        raise ValueError('current caller history executed helper differs')
    value = json.loads(raw)
    if (value['schema'] != 'hepta.hia.current-caller-source-profile.v1'
            or value['current_product_execution_qualified'] is not False
            or value['historical_assertions_changed'] is not False):
        raise ValueError('current caller history profile scope differs')
    if current_package:
        from tools import hia_borrowed_u64_ndu as package_successor
        from tools import hia_worker_compat_capacity_package_successor as audit_successor
        value = audit_successor.extend_caller_profile(
            value, capture.read, package_successor.extend_caller_profile)
    capture.verify()
    return value


def additional_sdist_support():
    value = profile(current_package=True)
    names = value['additional_sdist_support']
    if (type(names) is not list or len(names) != len(set(names))
            or any(type(name) is not str or str(PurePosixPath(name)) != name
                   or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts
                   for name in names)):
        raise ValueError('current caller additional sdist inventory differs')
    return tuple(names)


def roles(raw):
    tree = ast.parse(raw)
    result = {}
    for name in ROLE_NAMES:
        nodes = [node for node in tree.body if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
        if len(nodes) != 1:
            raise ValueError('current caller resource role declaration differs')
        value = ast.literal_eval(nodes[0].value)
        if type(value) is not tuple or any(type(item) is not str for item in value):
            raise ValueError('current caller resource roles require literal tuples')
        result[name] = value
    return result


def resources(declarations):
    return (tuple('docs/' + name for name in declarations['DISCOVERY_FILES'])
            + tuple(name for key in ROLE_NAMES[1:] for name in declarations[key]))


def _retained_review(capture, comparison, scope):
    return {'scope': scope,
            'complete_physical_sources': {name: pin(row[0]) for name, row in capture.rows.items()},
            'complete_retained_comparison': pin(comparison),
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rewritten': False, 'current_product_execution_qualified': False,
            'historical_assertions_changed': False, 'whole_native_stack_qualified': False}


@contextmanager
def original_solver_data(namespace):
    from tests import hia_retained_solver_contract_data as solver
    root = namespace['ROOT']
    capture = Capture(root)
    value = profile(capture)
    capture.read(SOLVER_CONTROL)
    current = {name: capture.read(name) for name in solver.INPUTS}
    comparison = solver.solver_source_predecessor(current[CONTRACT])
    if pin(current[CONTRACT]) != value['current_contract'] or pin(comparison) != value['solver_contract']:
        raise ValueError('current caller solver control complete endpoints differ')
    review = _retained_review(capture, comparison, 'EXPLICIT_ORIGINAL_SOLVER_RELATION_ASSERTION_DATA')
    sealed_review = json.dumps(review, sort_keys=True)
    with tempfile.TemporaryDirectory(prefix='hia-retained-solver-assertion-') as temporary:
        stage = Path(temporary)
        materialized = Capture(stage)
        for name, raw in current.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(comparison if name == CONTRACT else raw)
            path.chmod(stat.S_IMODE(capture.rows[name][1][2]))
            materialized.read(name)
        namespace['ROOT'] = stage
        try:
            yield review
        finally:
            observed = namespace.get('ROOT')
            namespace['ROOT'] = root
            if observed != stage:
                raise ValueError('current caller retained solver data root changed')
            if json.dumps(review, sort_keys=True) != sealed_review:
                raise ValueError('current caller retained solver review changed')
            materialized.verify()
            capture.verify()


def retained_solver_setup(namespace):
    def set_up(test):
        if test._testMethodName == SOLVER_METHOD:
            test.retained_source_review = test.enterContext(original_solver_data(namespace))
    return set_up


@contextmanager
def original_resource_roles(namespace):
    from tests import hia_retained_solver_contract_data as solver
    from hepta import hia_agent_contract as contract
    capture = Capture(namespace['ROOT'])
    value = profile(capture, current_package=True)
    current = capture.read(CONTRACT)
    control = capture.read(RESOURCE_CALLER)
    if pin(current) != value['current_contract'] or pin(control) != value['current_resource_caller']:
        raise ValueError('current caller retained resource source differs')
    physical_roles = roles(current)
    if (any(namespace[name] != data for name, data in physical_roles.items())
            or namespace['RESOURCES'] != resources(physical_roles)
            or Path(contract.__file__).absolute() != capture.root / CONTRACT
            or any(getattr(contract, name) != data for name, data in physical_roles.items())):
        raise ValueError('current caller resource declarations differ from actual source')
    previous = solver.solver_source_predecessor(current)
    old_roles = roles(previous)
    if any(old_roles[name] != physical_roles[name] for name in ROLE_NAMES if name != 'COMPILER_BUILD_FILES'):
        raise ValueError('current caller compiler relation changed another role')
    capture.read(old_roles['BACKEND_BUILD_FILES'][0])
    saved = {name: namespace[name] for name in ('COMPILER_BUILD_FILES', 'RESOURCES')}
    selected = {'COMPILER_BUILD_FILES': old_roles['COMPILER_BUILD_FILES'], 'RESOURCES': resources(old_roles)}
    review = _retained_review(capture, previous, 'EXPLICIT_ORIGINAL_CLOSED_COMPILER_ROLE_DATA')
    sealed_review = json.dumps(review, sort_keys=True)
    namespace.update(selected)
    try:
        yield review
    finally:
        observed = {name: namespace.get(name) for name in selected}
        namespace.update(saved)
        if observed != selected:
            raise ValueError('current caller retained resource role data changed')
        if (json.dumps(review, sort_keys=True) != sealed_review
                or sys.modules.get('hepta.hia_agent_contract') is not contract
                or any(getattr(contract, name) != data for name, data in physical_roles.items())):
            raise ValueError('current caller retained resource review or live contract changed')
        capture.verify()


def retained_resource_role_setup(namespace):
    def set_up(test):
        if test._testMethodName == RESOURCE_METHOD:
            test.retained_source_review = test.enterContext(original_resource_roles(namespace))
    return set_up


CALLER_READER = 'tools/read_hia_store_file_capture_callers.py'


def caller_reader_predecessor(raw, value):
    """Reverse the complete current observation reader to its fixed gate input."""
    from tools import hia_additive_caller_gate_history as gates
    row = value['caller_reader_relation']
    if pin(raw) != row['current']:
        raise ValueError('caller gate complete source group is mixed or unreviewed')
    old = gates._splice(raw, row['splices'], reverse=True)
    if pin(old) != row['original'] or gates._splice(old, row['splices']) != raw:
        raise ValueError('current caller reader complete inverse and replay differ')
    return old


def prepare_gate(root, names, *, take):
    """Compose one exact current reader with the unchanged thirteen-file gate.

    The returned capture stays on the actual root. Only the immutable gate's
    comparison is materialized, and its original rules run there in full.
    Callers retain their independent mode, inode and terminal physical checks.
    """
    from tools import hia_additive_caller_gate_history as gates
    root = Path(root).absolute()
    if not set(names).intersection(gates.SOURCES):
        return {}, None
    actual = gates._Capture(root, take)
    frozen = actual.read(root / gates.FIXTURE)
    if gates.pin(frozen) != gates.FIXTURE_PIN:
        raise ValueError('caller gate complete source relation authority differs')
    fixed = json.loads(frozen)
    reader = actual.read(root / CALLER_READER)
    known = fixed['files'][CALLER_READER]
    if pin(reader) in (known['current'], known['original']):
        return gates.prepare(root, names, take=take)
    held = Capture(root, actual.read)
    try:
        value = profile(held)
    except OSError as error:
        raise ValueError('caller gate complete source group is mixed or unreviewed; current authority unavailable') from error
    own = actual.read(root / gates.SELF)
    gates.verify_executed_source(own)
    physical = {name: actual.read(root / name) for name in gates.SOURCES}
    comparison = dict(physical)
    comparison[CALLER_READER] = caller_reader_predecessor(reader, value)
    expected = {name: row['current'] for name, row in fixed['files'].items()}
    if {name: pin(raw) for name, raw in comparison.items()} != expected:
        raise ValueError('caller gate complete source group is mixed or unreviewed')
    with tempfile.TemporaryDirectory(prefix='hia-current-gate-comparison-') as directory:
        stage = Path(directory)
        for name, raw in {gates.SELF: own, gates.FIXTURE: frozen, **comparison}.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(stat.S_IMODE((root / name).stat().st_mode))
        all_prior, old_state = gates.prepare(stage, gates.SOURCES)
        gates.verify_unchanged(old_state)
        historical = json.loads(json.dumps(old_state['review']))
    actual.verify()
    held.verify()
    observed = {name: pin(raw) for name, raw in physical.items()}
    review = {
        **historical,
        'schema': 'hepta.hia.current-caller-gate-source-review.v1',
        'scope': 'EXPLICIT_CURRENT_READER_AND_FIXED_THIRTEEN_SOURCE_RELATION',
        'complete_physical_sources': observed,
        'complete_fixed_relation_current_sources': expected,
        'current_reader_source_relation': value['caller_reader_relation'],
        'current_reader_relation_authority': {'path': PROFILE, **PROFILE_PIN},
        'current_reader_relation_helper': {'path': SELF, **pin(_EXECUTED_SOURCE)},
        'complete_current_to_fixed_inverse_and_forward_verified': True,
    }
    prior, sealed = dict(all_prior), dict(all_prior)
    def prior_take(path):
        raw = actual.read(path)
        if prior != sealed:
            raise ValueError('caller gate historical data map changed')
        return prior.get(Path(path).relative_to(root).as_posix(), raw)
    state = {'capture': actual, 'prior_take': prior_take, 'review': review,
             '_review': json.dumps(review, sort_keys=True),
             '_prior': sealed, 'prior_sources': prior}
    gates.verify_unchanged(state)
    return {name: prior[name] for name in set(names).intersection(gates.SOURCES)}, state


@contextmanager
def original_gate_data(namespace):
    from tools import hia_additive_caller_gate_history as gates
    from tests import hia_retained_solver_contract_data as solver
    root = namespace['ROOT']
    capture = Capture(root)
    value = profile(capture)
    names = tuple(dict.fromkeys((*solver.INPUTS, gates.SELF, gates.FIXTURE, *gates.SOURCES)))
    physical = {name: capture.read(name) for name in names}
    previous = caller_reader_predecessor(physical[CALLER_READER], value)
    review = _retained_review(capture, previous, 'EXPLICIT_ORIGINAL_THIRTEEN_SOURCE_GATE_ASSERTIONS')
    sealed_review = json.dumps(review, sort_keys=True)
    with tempfile.TemporaryDirectory(prefix='hia-retained-gate-assertion-') as directory:
        stage = Path(directory)
        materialized = Capture(stage)
        for name, raw in physical.items():
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(previous if name == CALLER_READER else raw)
            target.chmod(stat.S_IMODE(capture.rows[name][1][2]))
            materialized.read(name)
        namespace['ROOT'] = stage
        try:
            yield review
        finally:
            observed = namespace.get('ROOT')
            namespace['ROOT'] = root
            if observed != stage:
                raise ValueError('current caller retained gate data root changed')
            if json.dumps(review, sort_keys=True) != sealed_review:
                raise ValueError('current caller retained gate review changed')
            materialized.verify()
            capture.verify()


def retained_gate_setup(namespace, methods=None):
    def set_up(test):
        if methods is None or test._testMethodName in methods:
            test.retained_source_review = test.enterContext(original_gate_data(namespace))
    return set_up
