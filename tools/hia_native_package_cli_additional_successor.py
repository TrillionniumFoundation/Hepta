"""Four support comparisons and one continuation of the original two-path domain.

Actual owners and preflight remain current. The old eleven test methods use a
named physical fixture containing their complete original input domain. New
source controls cover six current paths, including both complete CLI layers.
No native qualification is granted.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import MappingProxyType

from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_package_cli_additional_successor.py'
PROFILE = 'tests/fixtures/hia_native_package_cli_additional_successor_v1.json'
PROFILE_PIN = {'bytes': 7174, 'sha256': 'c0ce78a2ab25af01ed8e7662d1552dafe0d47e62df255d9b4429551b3862e3d3'}
PUBLIC_TYPED = 'tests/fixtures/hia_public_typed_native_package_source_successor_v1.json'
PUBLIC_TYPED_PIN = {'bytes': 9796027, 'sha256': 'afa068ebcd25264061b34a49af5c1535f87df7ee6e20b0892eafcaea61365de4'}
ENGINE = 'tools/hia_audit_package_successor.py'
ENGINE_PIN = {'bytes': 5844, 'sha256': 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'}
ORIGINAL = 'tools/hia_native_package_cli_input_successor.py'
ORIGINAL_PIN = {'bytes': 9880, 'sha256': 'd136a7ec4137b88c62e44e9c3ecbdf348602cebb4c2e6b707a531e9ae5853994'}
ORIGINAL_TEST = 'tests/test_hia_native_package_cli_input_successor.py'
ORIGINAL_TEST_PIN = {'bytes': 10665, 'sha256': '16f33b4080bca22820ab984d527e6f151373096260ad6c4f1de04f06ece18c88'}
ORIGINAL_PROFILE = 'tests/fixtures/hia_native_package_cli_input_successor_v1.json'
ORIGINAL_PROFILE_PIN = {'bytes': 5624, 'sha256': '3ebdb92801d249c185a0daa7e6618af0e6826d4dc32cf8e3d313c0c199a1ff25'}
PATHS = ('examples/hia_bootstrap/cli_control.hepta', 'tools/build_hia_json_preflight.py',
         'tools/generate_hia_cli_control.py', 'tools/hia_cli_control_phases.py')
CONTINUED_ORIGINAL_PATHS = ('hepta/cli.py',)
EXTRA_SUPPORT = (SELF, PROFILE, PUBLIC_TYPED, ENGINE)
SCHEMA = 'hepta.hia.native-package-cli-additional-input-successor.v1'
SCOPE = 'EXPLICIT_FOUR_SUPPORT_COMPARISONS_AND_ONE_ORIGINAL_PATH_CONTINUATION'
CURRENT_DOMAIN = 'ACTUAL_PUBLIC_TYPED_CLI_INPUTS'
RETAINED_DOMAIN = 'EXPLICIT_ORIGINAL_TWO_PATH_CLI_TEST_INPUT_DOMAIN'
SOURCE_BASE = '66217b4d163341a0f90a2d26f0735dd4a3325a39'
QUALIFICATION = {'physical_capture_rewritten': False, 'original_assertions_rewritten': False,
                 'native_authority_changed': False, 'native_execution_claimed': False,
                 'whole_native_delivery_qualified': False}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
require = history.require


def pin(raw):
    return {key: value for key, value in history.pin(raw).items() if key != 'git_blob'}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def _pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate additional CLI source field')
        result[key] = value
    return result


def _load(capture):
    from tools import hia_audit_package_successor as engine
    require(type(capture) is reader._Capture
            and capture.root / SELF == _EXECUTED_PATH
            and capture.take(SELF) == _EXECUTED_SOURCE,
            'additional CLI executing support source differs')
    raw = capture.take(PROFILE)
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
            'complete additional CLI comparison profile differs')
    selected = json.loads(raw, object_pairs_hook=_pairs)
    require(canonical(selected) == raw and set(selected) == {
        'schema', 'scope', 'source_base', 'paths', 'continued_original_paths', 'extra_support', 'public_typed',
        'engine', 'original_profile', 'source_relations', 'original_method_names',
        'qualification'}
        and selected['schema'] == SCHEMA and selected['scope'] == SCOPE
        and selected['source_base'] == SOURCE_BASE and selected['paths'] == list(PATHS)
        and selected['continued_original_paths'] == list(CONTINUED_ORIGINAL_PATHS)
        and selected['extra_support'] == list(EXTRA_SUPPORT)
        and selected['public_typed'] == {'path': PUBLIC_TYPED, **PUBLIC_TYPED_PIN}
        and selected['engine'] == {'path': ENGINE, **ENGINE_PIN}
        and selected['original_profile'] == {'path': ORIGINAL_PROFILE, **ORIGINAL_PROFILE_PIN}
        and set(selected['source_relations']) == {ORIGINAL, ORIGINAL_TEST}
        and selected['qualification'] == QUALIFICATION,
        'additional CLI comparison changed its explicit source-only scope')
    typed_raw, engine_raw = capture.take(PUBLIC_TYPED), capture.take(ENGINE)
    require(pin(typed_raw) == PUBLIC_TYPED_PIN and pin(engine_raw) == ENGINE_PIN
            and engine_raw == engine.EXECUTED_SOURCE
            and Path(engine.__file__).resolve() == capture.root / ENGINE
            and Path(engine.__file__).read_bytes() == engine_raw,
            'additional CLI complete package relation or inverse engine differs')
    typed = json.loads(typed_raw, object_pairs_hook=_pairs)
    rows = {name: typed['source_relations'][name] for name in PATHS + CONTINUED_ORIGINAL_PATHS}
    require(all(row['path'] == name for name, row in rows.items()),
            'additional CLI package relation path differs')
    return selected, rows, engine


def original_source(name, raw, selected, engine):
    require(name in (ORIGINAL, ORIGINAL_TEST), 'unlisted complete CLI reader predecessor')
    relation = selected['source_relations'][name]
    require(relation['path'] == name, 'additional CLI reader relation path differs')
    old = engine.project(raw, relation, reverse=True)
    require(pin(old) == (ORIGINAL_PIN if name == ORIGINAL else ORIGINAL_TEST_PIN)
            and engine.project(old, relation, reverse=False) == raw,
            'additional CLI complete source inverse or replay differs')
    if name == ORIGINAL_TEST:
        def classes(value):
            return {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.parse(value).body if isinstance(node, ast.ClassDef)}
        require(classes(old) == classes(raw),
                'additional CLI changed an original test class or method body')
        methods = sorted(node.name for group in ast.parse(old).body
                         if isinstance(group, ast.ClassDef) for node in group.body
                         if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))
        require(methods == selected['original_method_names'] and len(methods) == 11,
                'additional CLI original test method inventory differs')
    return old


class AdditionalComparison:
    def __init__(self, current, inputs, retained_profile, *, original_support, support_root=ROOT):
        from tools import hia_native_package_cli_input_successor as original
        require(type(current) is reader._Capture and type(original_support) is reader._Capture
                and type(inputs) is dict
                and set(inputs) == set(retained_profile['current_input_sources']),
                'additional CLI comparison requires complete actual captures')
        self.current, self.original_support = current, original_support
        self.support = reader._Capture(support_root)
        selected, rows, engine = _load(self.support)
        original_profile_raw = original_support.take(ORIGINAL_PROFILE)
        require(pin(original_profile_raw) == ORIGINAL_PROFILE_PIN,
                'additional CLI original two-path profile changed')
        original_relations = json.loads(original_profile_raw)['source_relations']
        self._original_sources = {name: original_support.take(name)
                                  for name in (ORIGINAL, ORIGINAL_TEST)}
        require(self._original_sources[ORIGINAL] == original._EXECUTED_SOURCE
                and history._read(original._EXECUTED_PATH)[0] == self._original_sources[ORIGINAL]
                and original.PATHS == ('hepta/cli.py', 'hepta/hia_cli_native.py'),
                'additional CLI changed the original executing two-path reader or domain')
        self._source_predecessors = {
            name: original_source(name, raw, selected, engine)
            for name, raw in self._original_sources.items()}
        self._inputs = dict(inputs)
        layer_paths = PATHS + CONTINUED_ORIGINAL_PATHS
        physical = {name: pin(inputs[name]) for name in layer_paths}
        if all(physical[name] == rows[name]['after'] for name in layer_paths):
            self.domain = CURRENT_DOMAIN
        else:
            require(all(physical[name] == rows[name]['before'] for name in layer_paths),
                    'additional CLI inputs do not form one complete declared domain')
            self.domain = RETAINED_DOMAIN
        self._domain = self.domain
        compared = {}
        for name in layer_paths:
            actual = inputs[name]
            require(current.take(name) == actual
                    and current.files.get(current.root / name) == history._read(current.root / name),
                    'additional CLI input differs from actual physical capture: ' + name)
            if self.domain == CURRENT_DOMAIN:
                before = engine.project(actual, rows[name], reverse=True)
                require(engine.project(before, rows[name], reverse=False) == actual,
                        'additional CLI complete current forward replay differs: ' + name)
            else:
                before = actual
                logical_current = engine.project(before, rows[name], reverse=False)
                require(engine.project(logical_current, rows[name], reverse=True) == before,
                        'additional CLI retained comparison roundtrip differs: ' + name)
            expected = (retained_profile['current_input_sources'][name] if name in PATHS
                        else original_relations[name]['current_source'])
            require(history.pin(before) == expected,
                    'additional CLI selected another complete retained support input: ' + name)
            compared[name] = before
        self.paths = PATHS
        self.sources = MappingProxyType({name: compared[name] for name in PATHS})
        self._compared = dict(self.sources)
        self.original_inputs = MappingProxyType({name: compared[name] for name in CONTINUED_ORIGINAL_PATHS})
        self._continued_inputs = dict(self.original_inputs)
        def captured(capture):
            return {path.relative_to(capture.root).as_posix():
                    {**history.pin(raw), 'mode': witness[2]}
                    for path, (raw, witness) in capture.files.items()}
        observed = set(current.files) | set(original_support.files) | set(self.support.files)
        self.review = {
            'schema': SCHEMA, 'scope': SCOPE, 'input_domain': self.domain,
            'profile': {'path': PROFILE, **PROFILE_PIN}, 'additional_paths': list(PATHS),
            'additional_projected_paths': list(PATHS) if self.domain == CURRENT_DOMAIN else [],
            'actual_inputs': {name: history.pin(inputs[name]) for name in PATHS},
            'comparison_inputs': {name: history.pin(compared[name]) for name in PATHS},
            'continued_original_paths': list(CONTINUED_ORIGINAL_PATHS),
            'continued_original_projected_paths': list(CONTINUED_ORIGINAL_PATHS)
                if self.domain == CURRENT_DOMAIN else [],
            'original_path_continuation_actual_sources': {
                name: history.pin(inputs[name]) for name in CONTINUED_ORIGINAL_PATHS},
            'original_path_continuation_comparison_sources': {
                name: history.pin(compared[name]) for name in CONTINUED_ORIGINAL_PATHS},
            'original_two_path_domain_unchanged': True,
            'physical_input_data_count': len(inputs),
            'current_capture_root': str(current.root),
            'current_capture_sources': captured(current),
            'original_support_root': str(original_support.root),
            'original_support_sources': captured(original_support),
            'observed_physical_source_count': len(observed),
            'complete_inverse_and_forward_replay_verified': True,
            'materialized_owners_use_actual_current_bytes': True,
            'original_test_comparison': {
                'actual_source': history.pin(self._original_sources[ORIGINAL_TEST]),
                'complete_original_source': history.pin(self._source_predecessors[ORIGINAL_TEST]),
                'original_method_names': selected['original_method_names']},
            'extra_support_root': str(self.support.root),
            'extra_support_sources': {name: history.pin(self.support.take(name)) for name in EXTRA_SUPPORT},
            'qualification': dict(QUALIFICATION),
        }
        self._review = canonical(self.review)
        self.verify()

    def support_predecessor(self, name, raw):
        require(name == ORIGINAL_TEST and raw == self._original_sources[name],
                'additional CLI support comparison is not its captured complete test source')
        return self._source_predecessors[name]

    def original_input(self, name, actual):
        require(name in ('hepta/cli.py', 'hepta/hia_cli_native.py')
                and actual == self._inputs[name],
                'additional CLI continuation is not its captured original-path input')
        return self.original_inputs.get(name, actual)

    def verify(self):
        require(self.domain == self._domain and self.paths == PATHS
                and dict(self.sources) == self._compared
                and dict(self.original_inputs) == self._continued_inputs
                and canonical(self.review) == self._review,
                'additional CLI comparison record changed')
        for name, raw in self._inputs.items():
            require(self.current.take(name) == raw
                    and self.current.files.get(self.current.root / name)
                    == history._read(self.current.root / name),
                    'additional CLI physical input changed at terminal: ' + name)
        for name, raw in self._original_sources.items():
            require(self.original_support.take(name) == raw,
                    'additional CLI original source changed at terminal: ' + name)
        self.current.verify()
        self.original_support.verify()
        self.support.verify()


@contextmanager
def retained_original_view(root):
    """Materialize named old support data for the complete original test methods."""
    from tools import hia_cli_assembly_source_history as assembly
    from tools import hia_native_package_cli_input_successor as original
    current, extra = reader._Capture(root), reader._Capture(ROOT)
    selected, rows, engine = _load(extra)
    original_source(ORIGINAL, current.take(ORIGINAL), selected, engine)
    original_source(ORIGINAL_TEST, current.take(ORIGINAL_TEST), selected, engine)
    retained_profile_raw = current.take(reader.PROFILE)
    require(history.pin(retained_profile_raw) == reader.PROFILE_PIN,
            'additional CLI retained test selected another original physical profile')
    retained = json.loads(retained_profile_raw)
    original_profile_raw = current.take(ORIGINAL_PROFILE)
    require(pin(original_profile_raw) == ORIGINAL_PROFILE_PIN,
            'retained CLI original two-path test profile changed')
    original_relations = json.loads(original_profile_raw)['source_relations']
    names = set(retained['current_input_sources']) | {
        original.SELF, original.PROFILE, original.TEST, original.READER,
        original.RETAINED_PROFILE, history.SELF,
        assembly.SOURCE, assembly.ENGINE, assembly.DISCOVERY, assembly.FIXTURE,
        assembly.NATIVE_CAPTURE}
    physical = {name: current.take(name) for name in sorted(names)}
    prepared = dict(physical)
    for name in PATHS + CONTINUED_ORIGINAL_PATHS:
        require(pin(physical[name]) == rows[name]['after'],
                'retained CLI test view requires the complete actual public/typed inputs')
        prepared[name] = engine.project(physical[name], rows[name], reverse=True)
        expected = (retained['current_input_sources'][name] if name in PATHS
                    else original_relations[name]['current_source'])
        require(history.pin(prepared[name]) == expected
                and engine.project(prepared[name], rows[name], reverse=False) == physical[name],
                'retained CLI test view lost a complete input inverse')
    current.verify()
    extra.verify()
    with TemporaryDirectory(prefix='hia-original-cli-two-path-inputs-') as directory:
        stage = Path(directory).resolve()
        for name, raw in prepared.items():
            destination = stage / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(raw)
            mode = current.files[current.root / name][1][2]
            destination.chmod(mode)
        materialized = reader._Capture(stage)
        for name, raw in prepared.items():
            require(materialized.take(name) == raw,
                    'retained CLI original test input differs during materialization: ' + name)
        materialized.verify()
        report = {'scope': RETAINED_DOMAIN, 'physical_current_source_count': len(physical),
                  'changed_fixture_paths': list(PATHS + CONTINUED_ORIGINAL_PATHS),
                  'additional_support_paths': list(PATHS),
                  'continued_original_paths': list(CONTINUED_ORIGINAL_PATHS),
                  'original_method_names': selected['original_method_names'],
                  'physical_capture_rewritten': False, 'current_product_execution_qualified': False}
        try:
            yield stage, report
        finally:
            materialized.verify()
            current.verify()
            extra.verify()


def bind_retained_original_scope(namespace):
    """Change only class fixture setup; preserve every original test method and ID."""
    require(namespace.get('__name__') in ('tests.test_hia_native_package_cli_input_successor',
                                        'test_hia_native_package_cli_input_successor', '__main__')
            and Path(namespace['__file__']).resolve() == ROOT / ORIGINAL_TEST,
            'additional CLI test scope selected another physical module')
    controls = namespace['PackageCliInputSuccessorTests']
    setup, teardown = controls.setUpClass, controls.tearDownClass
    source_root = namespace['ROOT']
    active = {'context': None}

    def set_up_class(cls):
        require(cls is controls and active['context'] is None and namespace['ROOT'] == source_root,
                'retained CLI original test scope is already active')
        context = retained_original_view(source_root)
        stage, report = context.__enter__()
        active['context'] = context
        namespace['ROOT'] = stage
        cls.retained_original_input_review = report
        try:
            setup()
        except BaseException:
            namespace['ROOT'] = source_root
            active['context'] = None
            context.__exit__(*sys.exc_info())
            raise

    def tear_down_class(cls):
        context = active['context']
        require(context is not None, 'retained CLI original test scope is absent')
        try:
            teardown()
        finally:
            namespace['ROOT'] = source_root
            active['context'] = None
            context.__exit__(None, None, None)

    controls.setUpClass = classmethod(set_up_class)
    controls.tearDownClass = classmethod(tear_down_class)
