"""Explicit complete physical inputs for the unchanged Slot source controls.

The private view contains retained comparison data. Current Slot v4 and native
qualification remain separate, with no old pass transferred to current code.
"""
from contextlib import contextmanager
from hashlib import sha256
import ast
import json
from pathlib import Path
import sys
import tempfile

from tests import hia_retained_caller_source_fixture as base

SOURCE = 'tests/hia_slot_terminal_source_fixture.py'
FIXTURE = 'tests/fixtures/hia_slot_terminal_source_fixture_v2.json'
FIXTURE_SHA256 = '7539547663963a6ace7e1aef6f7df84dcb149f4611495fc9ddb6251763c60a6a'
CONTROL = 'tests/test_hia_slot_worker_terminal.py'
CLASS = 'tests.test_hia_slot_worker_terminal.SlotWorkerTerminalSourceTests'
RETAINED = ('tests/test_hia_slot_operations_native.py', 'tools/build_hia_slot_operations.py')
_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE = base._physical(_EXECUTED_PATH)


def _executed():
    if (Path(__file__).absolute() != _EXECUTED_PATH
            or base._physical(_EXECUTED_PATH) != _EXECUTED_SOURCE):
        raise ValueError('Slot fixture executing reader changed')


def _methods(raw):
    text = raw.decode()
    return {node.name: ast.get_source_segment(text, node)
            for node in ast.walk(ast.parse(raw))
            if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')}


class SlotTerminalFixture(base.Fixture):
    """Reuse the held physical capture and complete stage verification."""
    def __init__(self, root, *, control_module=None, take=Path.read_bytes):
        _executed()
        self.root = Path(root).absolute()
        if self.root != self.root.resolve(strict=True):
            raise ValueError('Slot fixture root is redirected')
        self.domain, self.take = 'slot-terminal', take
        self.captured, self.loaded = {}, {}
        self.temporary, self.stage = None, None
        self.closed, self.sealed, self.scope = False, None, None
        self.stage_sealed, self.report_raw = None, None
        self.current62_ids = ()
        try:
            frozen = self.read(FIXTURE)
            if sha256(frozen).hexdigest() != FIXTURE_SHA256:
                raise ValueError('Slot fixture complete authority changed')
            value = json.loads(frozen, object_pairs_hook=base._pairs)
            fields = {'schema', 'scope', 'class', 'physical_current', 'relations',
                      'source_commits', 'original_terminal_authority', 'control_entry_relation',
                      'original_test_methods_modified', 'native_qualification_transferred'}
            if (set(value) != fields or value['schema'] != 'hepta.hia.slot-terminal-source-fixture.v2'
                    or value['scope'] != 'RETAINED_SOURCE_CONTROL_DATA_ONLY'
                    or value['class'] != CLASS or set(value['relations']) != set(RETAINED)
                    or set(value['source_commits']) != set(RETAINED)
                    or value['original_test_methods_modified'] is not False
                    or value['native_qualification_transferred'] is not False):
                raise ValueError('Slot fixture authority scope changed')
            physical = {name: self.read(base._name(name)) for name in value['physical_current']}
            from tests.hia_branch_integration_history import predecessor as integration_predecessor
            physical = {name: integration_predecessor(
                name, raw, root=self.root,
                take=lambda path: self.read(Path(path).relative_to(self.root).as_posix()))
                for name, raw in physical.items()}
            if {name: base._pin(raw) for name, raw in physical.items()} != value['physical_current']:
                raise ValueError('Slot fixture current source group is mixed or unreviewed')
            if self.read(SOURCE) != _EXECUTED_SOURCE[0]:
                raise ValueError('Slot fixture captured another executing reader')
            from tools import hia_frozen_component_sources as engine
            if base._pin(self.read(base.ENGINE)) != base.ENGINE_PIN:
                raise ValueError('Slot fixture complete inverse engine changed')
            self.bind(SOURCE, sys.modules[__name__])
            self.bind(base.SOURCE, base)
            self.bind(base.ENGINE, engine)
            from tests import hia_installed_distribution_history as installed
            from tests import hia_component_authoring_history as component
            self.bind('tests/hia_installed_distribution_history.py', installed)
            self.bind('tests/hia_component_authoring_history.py', component)
            from tests import hia_slot_worker_terminal as terminal
            from tools import read_hia_slot_worker_terminal as terminal_reader
            self.bind('tests/hia_slot_worker_terminal.py', terminal)
            self.bind('tools/read_hia_slot_worker_terminal.py', terminal_reader)
            if control_module is not None:
                self.bind(CONTROL, control_module)
            entry = value['control_entry_relation']
            original_control = engine.history_inverse(
                physical[CONTROL], entry,
                {'bytes': entry['old_bytes'], 'sha256': entry['old_sha256']})
            if _methods(original_control) != _methods(physical[CONTROL]):
                raise ValueError('Slot fixture changed an original Source method')
            original = value['original_terminal_authority']
            authority_raw = physical[original['path']]
            if base._pin(authority_raw) != {key: original[key] for key in ('bytes', 'sha256')}:
                raise ValueError('Slot fixture original terminal authority changed')
            terminal = json.loads(authority_raw, object_pairs_hook=base._pairs)
            stages = dict(self.captured)
            for name in RETAINED:
                expected = terminal['source_successors'][name]['current']
                restored = engine.history_inverse(physical[name], value['relations'][name], expected)
                stages[name] = (restored, self.captured[name][1])
            self.temporary = tempfile.TemporaryDirectory(prefix='hia-slot-retained-source-')
            self.stage = Path(self.temporary.name)
            for name, (data, mode) in stages.items():
                path = self.stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                path.chmod(mode)
            self.stage_sealed = tuple(sorted(stages.items()))
            self.sealed = (tuple(sorted(self.captured.items())), tuple(sorted(self.loaded.items())))
            self.report_raw = json.dumps({
                'schema': value['schema'], 'scope': value['scope'], 'class': CLASS,
                'physical_current': {name: {**base._pin(data), 'mode': mode}
                                     for name, (data, mode) in self.sealed[0]},
                'retained_comparison_stage': {name: {**base._pin(data), 'mode': mode}
                                             for name, (data, mode) in self.stage_sealed},
                'complete_inverse_and_forward_replay_verified': True,
                'original_test_methods_modified': False,
                'physical_capture_rewritten': False,
                'current_native_qualification_transferred': False,
            }, sort_keys=True, separators=(',', ':'))
            self.scope = (self.root, self.domain, self.take, self.stage,
                          self.current62_ids, self.stage_sealed, self.report_raw)
            self.verify()
        except BaseException:
            if self.temporary is not None:
                self.temporary.cleanup()
            raise

    def verify(self):
        _executed()
        super().verify()
        _executed()


@contextmanager
def _class_scope(module, bound):
    root = Path(module.ROOT).absolute()
    if bound[0] != root / CONTROL or base._physical(bound[0]) != bound[1]:
        raise ValueError('Slot Source class origin changed')
    fixture = SlotTerminalFixture(root, control_module=module)
    from tests import hia_installed_distribution_history as installed
    from tests import hia_component_authoring_history as component
    try:
        with base._roots([(owner, fixture.stage) for owner in (module, installed, component)]):
            yield fixture
    finally:
        fixture.close()
        if base._physical(bound[0]) != bound[1]:
            raise ValueError('Slot Source class changed at terminal')


def bind(cls):
    _executed()
    if (cls.__name__ != 'SlotWorkerTerminalSourceTests'
            or cls.__module__ not in ('tests.test_hia_slot_worker_terminal',
                                     'test_hia_slot_worker_terminal', '__main__')
            or '_slot_terminal_source_fixture_bound' in cls.__dict__):
        raise ValueError('Slot fixture can bind only its declared Source class once')
    module = sys.modules[cls.__module__]
    if getattr(module, cls.__name__, None) is not cls:
        raise ValueError('Slot Source class is not its actual module binding')
    path = Path(module.__file__).absolute()
    bound = (path, base._physical(path))
    original = cls.setUpClass

    @classmethod
    def setUpClass(selected):
        if selected is not cls:
            raise ValueError('Slot fixture cannot transfer to another Source class')
        from contextlib import ExitStack
        scope = ExitStack()
        selected.addClassCleanup(scope.close)
        scope.enter_context(_class_scope(module, bound))
        original()

    cls.setUpClass = setUpClass
    cls._slot_terminal_source_fixture_bound = bound
