"""Explicit historical source views for unchanged scoped and Evaluation controls.

Current entry-point qualification is separate. This fixture keeps physical
captures, verifies complete source inverses, and writes only a fresh test-owned
view. Its consumers retain every original test method and budget.
"""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import ast
import json
import importlib
import importlib.util
import sys
from pathlib import Path, PurePosixPath
import tempfile

SELF = 'tests/hia_scoped_evaluation_cold_preparation.py'
FIXTURE = 'tests/fixtures/hia_scoped_evaluation_cold_preparation_v2.json'
FIXTURE_SHA256 = 'e6fecc1612e11889ee2750985d0e7fe1640cb083f45f157acc1f4230e8411e89'
PREVIOUS_FIXTURE = 'tests/fixtures/hia_scoped_evaluation_cold_preparation_v1.json'
PREVIOUS_FIXTURE_PIN = {'bytes': 40763, 'sha256': '3b16b8a76f356df199da6ec95bb57b688351fd3482e34ef9fda5c59cc1e9b100'}
UPDATED_QUALIFIERS = ('tools/qualify_hia_service_discovery_callers.py', 'tools/qualify_hia_service_verification_callers.py')
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
COLD = 'tools/hia_native_cold_caller_history.py'
COLD_PIN = {'bytes': 44659, 'sha256': '0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}
COMPOSITION = 'tools/hia_native_cold_composition_history.py'
COMPOSITION_PIN = {'bytes': 10987, 'sha256': 'c5a53a1adf23dfefb8f24f3a8cc82d7cf64324362746ac5d25be2f2a663d7b28'}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
COMPONENT_AUTHORING = 'tests/hia_component_authoring_history.py'
RESOURCE_HISTORY = 'tests/hia_installed_resource_history.py'
RESOURCE_HISTORY_PIN = {'bytes': 20746, 'sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e'}
CALLER_VIEW = 'tools/hia_caller_view_source_history.py'
CALLER_VIEW_PIN = {'bytes': 12966, 'sha256': 'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'}
EXECUTION_BUDGET = 'tests/test_hia_execution_budget_native.py'
JOURNAL = 'tests/test_hia_agent_journal_native.py'
COLD_COMPILER = 'tools/hia_cold_compiler.py'
COLD_COMPILER_CURRENT = {'bytes': 10874, 'sha256': 'd5b1a0c3a7bf212afafae976705d1abf60679437d0febcefe93ad1dcb86aa38a'}
COLD_COMPILER_READER = 'tools/hia_current_source_generation.py'
EXECUTION_BUDGET_CURRENT = {'bytes': 59209, 'sha256': '0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78'}
TESTS = {
    'scoped': 'tests/test_hia_scoped_caller_source_history.py',
    'evaluation': 'tests/test_hia_evaluation_caller_admission.py',
}
QUALIFIERS = (
    'tools/qualify_hia_service_discovery_callers.py',
    'tools/qualify_hia_service_verification_callers.py',
    'tools/qualify_hia_evaluation_callers.py',
)


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('source fixture requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _name(value):
    if (type(value) is not str or not value or '\\' in value or '\0' in value
            or str(PurePosixPath(value)) != value or PurePosixPath(value).is_absolute()
            or any(part in ('', '.', '..', '.git') for part in value.split('/'))):
        raise ValueError('source fixture path is not canonical')
    return value


def _test_methods(raw):
    tree = ast.parse(raw)
    return {node.name: ast.get_source_segment(raw.decode(), node)
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith('test_')}


@contextmanager
def _historical_budget_metadata(root, stage, physical, comparison):
    """Expose the exact retained declaration, without executing any test method."""
    name = 'tests.test_hia_execution_budget_native'
    current = importlib.import_module(name)
    path = Path(current.__file__).resolve(strict=True)
    if path != root / EXECUTION_BUDGET or path.read_bytes() != physical:
        raise ValueError('evaluation metadata module differs from its actual captured source')
    parent = sys.modules['tests']
    child = 'test_hia_execution_budget_native'
    existed, previous = child in vars(parent), vars(parent).get(child)
    old_bytecode = sys.dont_write_bytecode
    selected = stage / EXECUTION_BUDGET
    if selected.read_bytes() != comparison:
        raise ValueError('evaluation retained metadata source differs')
    spec = importlib.util.spec_from_file_location(name, selected)
    historical = importlib.util.module_from_spec(spec)
    try:
        sys.dont_write_bytecode = True
        sys.modules[name] = historical
        setattr(parent, child, historical)
        spec.loader.exec_module(historical)
        sys.dont_write_bytecode = old_bytecode
        yield
        if (sys.modules.get(name) is not historical or getattr(parent, child, None) is not historical
                or Path(historical.__file__).resolve(strict=True) != selected
                or selected.read_bytes() != comparison):
            raise ValueError('evaluation retained metadata binding changed')
    finally:
        sys.dont_write_bytecode = old_bytecode
        sys.modules[name] = current
        if existed:
            setattr(parent, child, previous)
        else:
            vars(parent).pop(child, None)
        if Path(current.__file__).resolve(strict=True) != path or path.read_bytes() != physical:
            raise ValueError('evaluation current metadata source changed at terminal')


@contextmanager
def historical_view(root, domain, *, take=Path.read_bytes):
    if type(domain) is not str or domain not in TESTS:
        raise ValueError('unknown historical source-test domain')
    root = Path(root).resolve(strict=True)
    captured = {}

    def capture(path):
        path = Path(path)
        name = _name(path.relative_to(root).as_posix())
        raw = take(root / name)
        pin(raw)
        if name in captured and captured[name] != raw:
            raise ValueError('source fixture physical input changed: ' + name)
        captured[name] = raw
        return raw

    if (capture(root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('source fixture executing reader differs')
    frozen = capture(root / FIXTURE)
    if sha256(frozen).hexdigest() != FIXTURE_SHA256:
        raise ValueError('source fixture fixed complete relation changed')
    authority = json.loads(frozen)
    previous_frozen = capture(root / PREVIOUS_FIXTURE)
    if pin(previous_frozen) != PREVIOUS_FIXTURE_PIN:
        raise ValueError('source fixture previous complete authority changed')
    previous = json.loads(previous_frozen)
    original_fields = {
        'base_commit', 'domains', 'files', 'native_product_execution_claimed',
        'original_test_methods_modified', 'schema'}
    if (type(previous) is not dict or set(previous) != original_fields
            or previous.get('schema') != 'hepta.hia.scoped-evaluation-cold-test-preparation.v1'
            or type(authority) is not dict
            or set(authority) != original_fields | {'previous_authority', 'updated_paths'}
            or authority.get('previous_authority') != {
                'path': PREVIOUS_FIXTURE, **PREVIOUS_FIXTURE_PIN}
            or authority.get('updated_paths') != list(UPDATED_QUALIFIERS)
            or type(authority.get('files')) is not dict
            or set(authority['files']) != set(previous['files'])):
        raise ValueError('source fixture successor authority scope differs')
    for field in ('base_commit', 'domains', 'native_product_execution_claimed',
                  'original_test_methods_modified'):
        if authority[field] != previous[field]:
            raise ValueError('source fixture changed a retained authority field: ' + field)
    for name, old_row in previous['files'].items():
        new_row = authority['files'][name]
        if name in UPDATED_QUALIFIERS:
            if (type(new_row) is not dict or set(new_row) != set(old_row)
                    or any(new_row[field] != old_row[field]
                           for field in ('old_bytes', 'old_sha256'))
                    or new_row == old_row):
                raise ValueError('source fixture changed an original qualifier endpoint: ' + name)
        elif new_row != old_row:
            raise ValueError('source fixture changed an unrelated complete relation: ' + name)
    if (type(authority) is not dict
            or authority.get('schema') != 'hepta.hia.scoped-evaluation-cold-test-preparation.v2'
            or authority.get('base_commit') != '322d93c44587986248bac21ad37243fa266517fc'
            or authority.get('original_test_methods_modified') is not False
            or authority.get('native_product_execution_claimed') is not False
            or set(authority.get('files', {})) != {*TESTS.values(), *QUALIFIERS}
            or set(authority.get('domains', {})) != set(TESTS)):
        raise ValueError('source fixture fixed domain differs')
    engine_bytes = capture(root / ENGINE)
    if pin(engine_bytes) != ENGINE_PIN:
        raise ValueError('source fixture immutable inverse engine differs')
    from tools import hia_frozen_component_sources as engine
    if Path(engine.__file__).read_bytes() != engine_bytes:
        raise ValueError('source fixture imported another inverse engine')
    for name, row in authority['files'].items():
        physical = capture(root / name)
        current = {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}
        previous = {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
        if pin(physical) != current:
            raise ValueError('unreviewed source fixture consumer: ' + name)
        restored = engine.history_inverse(physical, row, previous)
        if name in TESTS.values() and _test_methods(restored) != _test_methods(physical):
            raise ValueError('source fixture changed an original test method')
    row = authority['domains'][domain]
    if (set(row) != {'inputs', 'callers', 'reviewed_callers'}
            or type(row['inputs']) is not dict
            or type(row['callers']) is not list or len(set(row['callers'])) != len(row['callers'])
            or not set(row['callers']) <= set(row['inputs'])
            or set(row['reviewed_callers']) != set(row['callers'])):
        raise ValueError('source fixture caller inventory differs')
    values = {name: capture(root / _name(name)) for name in row['inputs']}
    caller_view, caller_history = None, None
    caller_name = EXECUTION_BUDGET if domain == 'evaluation' else JOURNAL
    if (caller_name in values
            and pin(values[caller_name]) != row['inputs'][caller_name]):
        caller_bytes = capture(root / CALLER_VIEW)
        if pin(caller_bytes) != CALLER_VIEW_PIN:
            raise ValueError(domain + ' caller-view source reader differs')
        from tools import hia_caller_view_source_history as caller_view
        if Path(caller_view.__file__).read_bytes() != caller_bytes:
            raise ValueError(domain + ' imported another caller-view reader')
        projected, caller_history = caller_view.prepare(
            root, {caller_name: values[caller_name]}, take=capture)
        if caller_history is None:
            raise ValueError(domain + ' caller relation is unreviewed')
        values[caller_name] = projected[caller_name]
    resource_history = None
    if (domain == 'evaluation' and COMPONENT_AUTHORING in values
            and pin(values[COMPONENT_AUTHORING]) != row['inputs'][COMPONENT_AUTHORING]):
        resource_bytes = capture(root / RESOURCE_HISTORY)
        if pin(resource_bytes) != RESOURCE_HISTORY_PIN:
            raise ValueError('installed resource source-history reader differs')
        from tests import hia_installed_resource_history as resource_history
        if Path(resource_history.__file__).read_bytes() != resource_bytes:
            raise ValueError('installed resource source-history imported another reader')
        values[COMPONENT_AUTHORING] = resource_history.component_authoring_predecessor(
            COMPONENT_AUTHORING, values[COMPONENT_AUTHORING], root=root, take=capture)
    compiler_reader, compiler_reader_bytes, compiler_review = None, None, None
    if (COLD_COMPILER in values and pin(values[COLD_COMPILER]) != row['inputs'][COLD_COMPILER]):
        physical_compiler = values[COLD_COMPILER]
        if pin(physical_compiler) != COLD_COMPILER_CURRENT:
            raise ValueError('source fixture complete cold compiler successor is unreviewed')
        compiler_reader_bytes = capture(root / COLD_COMPILER_READER)
        from tools import hia_current_source_generation as compiler_reader
        if Path(compiler_reader.__file__).read_bytes() != compiler_reader_bytes:
            raise ValueError('source fixture imported another cold compiler history reader')
        restored = compiler_reader.cold_compiler_source_predecessor(physical_compiler)
        if pin(restored) != row['inputs'][COLD_COMPILER]:
            raise ValueError('source fixture cold compiler predecessor differs from its fixed authority')
        values[COLD_COMPILER] = restored
        compiler_review = {
            'scope': 'EXPLICIT_RETAINED_COLD_COMPILER_SOURCE_DATA_ONLY',
            'physical_source': pin(physical_compiler), 'comparison_source': pin(restored),
            'executed_reader_source': pin(compiler_reader_bytes),
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rewritten': False, 'native_qualification_transferred': False,
        }
    if {name: pin(data) for name, data in values.items()} != row['inputs']:
        raise ValueError('source fixture complete support input changed')
    from tools import hia_native_cold_caller_history as cold
    from tools import hia_native_cold_composition_history as composition
    cold_bytes, composition_bytes = capture(root / COLD), capture(root / COMPOSITION)
    if (pin(cold_bytes) != COLD_PIN or pin(composition_bytes) != COMPOSITION_PIN
            or Path(cold.__file__).read_bytes() != cold_bytes
            or Path(composition.__file__).read_bytes() != composition_bytes):
        raise ValueError('source fixture imported another physical history reader')
    projected = dict(values)
    cold_histories, composition_histories = [], []
    for name in row['callers']:
        selected = values[name]
        selected_take = (caller_history['prior_take']
                         if name == caller_name and caller_history is not None
                         else capture)
        if pin(selected) == composition.CURRENT.get(name):
            previous, history = composition.prepare(root, {name: selected}, take=selected_take)
            if history is None:
                raise ValueError('source fixture current composition lost its review')
            selected, selected_take = previous[name], history['prior_take']
            composition_histories.append(history)
        if pin(selected) == cold.KNOWN_CURRENT.get(name):
            previous, history = cold.prepare(root, {name: selected}, take=selected_take)
            selected, selected_take = previous[name], history['prior_take']
            cold_histories.append(history)
        if pin(selected) != row['reviewed_callers'][name]:
            raise ValueError('source fixture did not restore the complete reviewed caller: ' + name)
        projected[name] = selected
    # Every lazily consumed authority remains an actual capture; only callers
    # with a verified full-file relation are replaced in the historical view.
    view = {**captured, **projected}
    review = {
        'schema': 'hepta.hia.scoped-evaluation-cold-test-preparation-review.v1',
        'domain': domain, 'physical_root': str(root),
        'actual_captured_files': {n: pin(b) for n, b in captured.items()},
        'historical_view_files': {n: pin(b) for n, b in view.items()},
        'reviewed_callers': dict(row['reviewed_callers']),
        'native_cold_reviews': [h['review'] for h in cold_histories],
        'composition_reviews': [h['review'] for h in composition_histories],
        'caller_view_review': caller_history['review'] if caller_history is not None else None,
        'cold_compiler_source_review': compiler_review,
        'retained_budget_metadata_only': domain == 'evaluation',
        'historical_test_methods_executed': False,
        'current_budget_suite_qualification_transferred': False,
        'physical_capture_rewritten': False,
        'historical_view_is_current_repository': False,
        'native_product_execution_claimed': False,
        'original_test_methods_modified': False,
        'terminal_reread_identical': False,
    }
    try:
        with tempfile.TemporaryDirectory(prefix='hia-scoped-evaluation-source-view-') as directory:
            stage = Path(directory)
            for name, raw in view.items():
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            for name in ('tools/__init__.py', 'tests/__init__.py'):
                if not (stage / name).exists():
                    (stage / name).write_bytes(b'')
            with ExitStack() as metadata:
                if domain == 'evaluation':
                    metadata.enter_context(_historical_budget_metadata(
                        root, stage, captured[EXECUTION_BUDGET], view[EXECUTION_BUDGET]))
                yield stage, review
            for name, raw in view.items():
                if (stage / name).read_bytes() != raw:
                    raise ValueError('declared historical source view changed: ' + name)
    finally:
        if caller_history is not None and domain == 'evaluation':
            caller_view.verify_unchanged(caller_history)
        for history in cold_histories:
            cold.verify_unchanged(history)
        for history in composition_histories:
            composition.verify_unchanged(history)
        for name, raw in tuple(captured.items()):
            if capture(root / name) != raw:
                raise ValueError('source fixture changed at terminal: ' + name)
        if (resource_history is not None
                and Path(resource_history.__file__).read_bytes() != resource_bytes):
            raise ValueError('installed resource source-history reader changed at terminal')
        if caller_history is not None and domain == 'scoped':
            caller_view.verify_unchanged(caller_history)
        if (compiler_reader is not None
                and Path(compiler_reader.__file__).read_bytes() != compiler_reader_bytes):
            raise ValueError('cold compiler source-history reader changed at terminal')
        if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
            raise ValueError('source fixture executing reader changed at terminal')
        review['terminal_reread_identical'] = True


def install_view(test_class, namespace, *, domain):
    physical_root = Path(namespace['ROOT']).resolve(strict=True)
    stack = ExitStack()
    try:
        stage, review = stack.enter_context(historical_view(physical_root, domain))
        namespace['ROOT'] = stage
        stack.callback(namespace.__setitem__, 'ROOT', physical_root)
        test_class.historical_source_view_review = review
        test_class.addClassCleanup(stack.close)
    except BaseException:
        stack.close()
        raise
