"""Explicit historical data for five unchanged package source assertions.

The actual current inputs stay under terminal physical custody. A separate
directory contains only the selected prior caller or producer bytes; the
current package inventory and installed proof are checked in their own domain.
No historical assertion grants current product or native execution evidence.
"""
from contextlib import contextmanager
from hashlib import sha256
import ast
import json
from pathlib import Path
import tempfile

from tools import hia_current_source_generation as generation
from tests import hia_installed_resource_history as history

SELF = 'tests/hia_retained_installed_inventory_inputs.py'
ROOT = Path(__file__).absolute().parents[1]
_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
DOMAINS = {
    'installed-caller': (
        'tests.test_hia_installed_resource_history',
        ('test_current_source_replays_complete_current_and_historical_predecessors',
         'test_all_thirty_methods_remain_and_twenty_eight_are_unchanged',
         'test_terminal_fixture_and_physical_source_mutation_refuse')),
    'word-inventory': (
        'tests.test_hia_package_resource_inventory',
        ('test_current_admission_keeps_every_original_resource_once',
         'test_current_word_resource_keeps_the_complete_original_inventory')),
}
_ROLE_NAMES = (
    'DISCOVERY_FILES', 'NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES',
    'COMPILER_BUILD_FILES', 'PUBLICATION_BUILD_FILES', 'BACKEND_BUILD_FILES',
    'EMITTER_BUILD_FILES', 'BYTE_WRAPPER_BUILD_FILES', 'MACHINE_OBJECT_BUILD_FILES',
    'EXECUTION_OBSERVATION_BUILD_FILES', 'CONTINUATION_BUILD_FILES',
)
_FIXED_DOMAIN = json.dumps((DOMAINS, _ROLE_NAMES), sort_keys=True)


def _pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _executed():
    if (Path(__file__).absolute() != _EXECUTED_PATH
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
            or json.dumps((DOMAINS, _ROLE_NAMES), sort_keys=True) != _FIXED_DOMAIN):
        raise ValueError('retained package input reader changed')


class Inputs:
    def __init__(self, root, domain):
        _executed()
        if domain not in DOMAINS:
            raise ValueError('unknown retained package source domain')
        self.current = generation.PhysicalHistory(Path(root).absolute(), Path.read_bytes)
        capture = self.current.capture
        base = self.current.root
        read = lambda name: capture(base / name)
        if (read(SELF) != _EXECUTED_SOURCE
                or read(generation.SELF) != Path(generation.__file__).read_bytes()):
            raise ValueError('retained package input executing source differs')
        read(DOMAINS[domain][0].replace('.', '/') + '.py')
        if domain == 'installed-caller':
            actual = read(history.PATH)
            previous, relation = generation.retained_installed_proof_source_predecessor(
                self.current, actual)
            current = history.current_records(base, take=capture)
            if _pin(previous) != current['current_caller_relation']['current']:
                raise ValueError('retained installed caller complete endpoint differs')
            history.records(base, take=capture)
            read(current['binding_review']['helper']['path'])
            replacement = {history.PATH: previous}
        else:
            from tests import hia_retained_solver_contract_data as solver
            from tests import hia_retained_caller_source_fixture as fixture
            from tools import hia_frozen_component_sources as engine
            producer = 'hepta/hia_agent_contract.py'
            for name, module in ((solver.SOURCE, solver), (fixture.SOURCE, fixture),
                                 ('tools/hia_frozen_component_sources.py', engine)):
                if read(name) != Path(module.__file__).read_bytes():
                    raise ValueError('retained inventory relation executing source differs')
            actual = read(producer)
            word = fixture.SOURCE_SUCCESSORS[producer]
            expected = {'bytes': word['new_bytes'], 'sha256': word['new_sha256']}
            previous = solver.predecessor(actual, expected)
            engine.history_inverse(previous, word, {
                'bytes': word['old_bytes'], 'sha256': word['old_sha256']})
            tree = ast.parse(previous)
            roles = {}
            for name in _ROLE_NAMES:
                values = [n.value for n in tree.body if isinstance(n, ast.Assign)
                          and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
                if len(values) != 1:
                    raise ValueError('retained producer role declaration differs')
                roles[name] = ast.literal_eval(values[0])
            names = tuple('docs/' + n for n in roles['DISCOVERY_FILES']) + tuple(
                n for role in _ROLE_NAMES[1:] for n in roles[role])
            if len(names) != 346 or len(set(names)) != 346:
                raise ValueError('retained Word resource domain differs')
            for name in (*names, 'setup.py',
                         'tests/fixtures/hia_package_resource_inventory_cdc4.py.txt'):
                read(name)
            replacement = {producer: previous}
            relation = {'complete_physical_current': _pin(actual),
                        'complete_retained_comparison': _pin(previous),
                        'complete_inverse_and_forward_replay_verified': True}
        self.original = {name: (replacement.get(name, raw), mode)
                         for name, (raw, mode) in self.current._initial.items()}
        self._original = dict(self.original)
        self._current = self.current
        self._bindings = (self.current.root, self.current.take, self.current.captures,
                          self.current._initial, self.current._identities)
        self._before = (dict(self.current.captures), dict(self.current._initial),
                        dict(self.current._identities))
        self.report = {
            'schema': 'hepta.hia.retained-installed-inventory-inputs.v1',
            'domain': domain,
            'complete_current_inputs': {n: {**_pin(raw), 'mode': mode}
                for n, (raw, mode) in sorted(self.current._initial.items())},
            'explicit_replacements': {n: _pin(raw) for n, raw in replacement.items()},
            'source_relation': relation,
            'physical_capture_rewritten': False,
            'historical_assertions_changed': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }
        self._report = json.dumps(self.report, sort_keys=True)
        self.verify()

    def verify(self):
        _executed()
        now = (self.current.root, self.current.take, self.current.captures,
               self.current._initial, self.current._identities)
        if (self.current is not self._current
                or any(a is not b for a, b in zip(now, self._bindings, strict=True))
                or (self.current.captures, self.current._initial,
                    self.current._identities) != self._before
                or self.original != self._original
                or json.dumps(self.report, sort_keys=True) != self._report):
            raise ValueError('retained package source custody or review changed')
        generation._terminal_physical(self.current)


@contextmanager
def selected_inputs(namespace, domain):
    _executed()
    if domain not in DOMAINS:
        raise ValueError('unknown retained package source domain')
    module = DOMAINS[domain][0]
    if (namespace.get('__name__') != module or namespace.get('ROOT') != ROOT
            or Path(namespace.get('__file__', '')).absolute()
               != ROOT / (module.replace('.', '/') + '.py')):
        raise ValueError('retained package assertion source namespace differs')
    prepared = Inputs(ROOT, domain)
    keys = ('ROOT', 'PREVIOUS') if domain == 'word-inventory' else ('ROOT',)
    saved = {name: namespace[name] for name in keys}
    with tempfile.TemporaryDirectory(prefix='hia-explicit-package-source-') as directory:
        stage = Path(directory)
        materialized = generation.PhysicalHistory(stage, Path.read_bytes)
        for name, (raw, mode) in prepared.original.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(mode)
            materialized.capture(path)
        selected = {'ROOT': stage}
        if domain == 'word-inventory':
            selected['PREVIOUS'] = stage / 'tests/fixtures/hia_package_resource_inventory_cdc4.py.txt'
        namespace.update(selected)
        try:
            yield prepared, materialized
        finally:
            changed = any(namespace.get(name) is not value for name, value in selected.items())
            namespace.update(saved)
            try:
                if changed:
                    raise ValueError('retained package assertion input binding changed')
                names = {path.relative_to(stage).as_posix() for path in stage.rglob('*')
                         if path.is_file() or path.is_symlink()}
                if names != set(prepared.original):
                    raise ValueError('retained package physical input inventory changed')
                generation._terminal_physical(materialized)
                for name, row in prepared.original.items():
                    if materialized._initial.get(name) != row:
                        raise ValueError('retained package physical input was relabelled')
            finally:
                prepared.verify()


def bind(test, namespace, domain):
    if domain not in DOMAINS:
        raise ValueError('unknown retained package source domain')
    if test._testMethodName in DOMAINS[domain][1]:
        test.enterContext(selected_inputs(namespace, domain))
