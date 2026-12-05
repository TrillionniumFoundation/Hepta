"""Actual private module origins for three historical metadata controls only.

This context loads unchanged declarations from a physically separate fixture.
It never relabels an already loaded module's origin or changes the retained
Fixture reader. Repository files remain current and are checked at both ends.
"""
from contextlib import contextmanager
import importlib
import importlib.util
import os
from pathlib import Path
import stat
import sys
from types import ModuleType

from tests import hia_retained_solver_contract_data as data_source

SOURCE = 'tests/hia_retained_metadata_data.py'
CONTROLS = 'tests.test_hia_retained_caller_source_fixture'
CONTROL_SOURCE = 'tests/test_hia_retained_caller_source_fixture.py'
MODULES = (
    'tools.run_hia_unittest_gate',
    'tests.test_hia_agent_journal_native',
    'tests.test_hia_execution_budget_native',
    'tests.test_hia_slot_ledger_native',
)
METHOD_IDS = frozenset(CONTROLS + '.RetainedCallerSourceFixtureTests.' + name for name in (
    'test_historical_metadata_body_exception_restores_current_plan_and_retains_false_flags',
    'test_metadata_parent_replacement_is_refused_and_restores_the_actual_parent',
    'test_metadata_partial_import_restores_current_modules_parent_aliases_and_all_62_ids',
))
_OWN_PATH = Path(__file__).absolute()
_OWN_SOURCE = data_source._physical(_OWN_PATH)


def _origin(module, root, name, expected):
    path = root / (name.replace('.', '/') + '.py')
    if (not isinstance(module, ModuleType)
            or type(getattr(module, '__file__', None)) is not str
            or Path(module.__file__).absolute() != path
            or data_source._physical(path) != expected):
        raise ValueError('historical metadata data module has a foreign actual origin')


def _private_inventory(root, expected_files):
    expected_files = set(expected_files)
    expected_directories = {'.'}
    for name in expected_files:
        expected_directories.update(parent.as_posix() for parent in Path(name).parents)
    files, directories = set(), {'.'}
    pending = [root]
    try:
        while pending:
            directory = pending.pop()
            with os.scandir(directory) as entries:
                for entry in entries:
                    path = directory / entry.name
                    name = path.relative_to(root).as_posix()
                    mode = entry.stat(follow_symlinks=False).st_mode
                    if stat.S_ISREG(mode) and name in expected_files:
                        files.add(name)
                    elif stat.S_ISDIR(mode) and name in expected_directories:
                        directories.add(name)
                        pending.append(path)
                    else:
                        raise ValueError('historical metadata private inventory has an extra file or alias')
    except OSError as error:
        raise ValueError('historical metadata private inventory unavailable') from error
    if files != expected_files or directories != expected_directories:
        raise ValueError('historical metadata private inventory is incomplete')


@contextmanager
def metadata_data(actual_root, private_root, captured, controls, method_id):
    """Keep the original method body, while giving it actual private origins."""
    actual_root, private_root = Path(actual_root).absolute(), Path(private_root).absolute()
    if (method_id not in METHOD_IDS or actual_root == private_root
            or actual_root != actual_root.resolve(strict=True)
            or private_root != private_root.resolve(strict=True)
            or not isinstance(controls, ModuleType)
            or sys.modules.get(CONTROLS) is not controls
            or Path(getattr(controls, '__file__', '')).absolute() != actual_root / CONTROL_SOURCE
            or getattr(controls, 'ROOT', None) != actual_root):
        raise ValueError('historical metadata data scope or controls origin differs')
    own = data_source._physical(actual_root / SOURCE)
    if own != _OWN_SOURCE or data_source._physical(_OWN_PATH) != _OWN_SOURCE:
        raise ValueError('historical metadata data helper source differs')
    control_source = data_source._physical(actual_root / CONTROL_SOURCE)
    original = dict(captured)
    root_object = controls.ROOT
    control_origin = controls.__file__
    bytecode = sys.dont_write_bytecode
    expected_prior = {'bytes': data_source.PRIOR[0], 'sha256': data_source.PRIOR[1]}
    expected_proof = {'bytes': data_source.PROOF_PRIOR[0], 'sha256': data_source.PROOF_PRIOR[1]}
    expected_tools = {'bytes': data_source.TOOLS_PRIOR[0], 'sha256': data_source.TOOLS_PRIOR[1]}
    with data_source.prepare(actual_root, captured, expected_prior=expected_prior,
                             expected_proof=expected_proof, expected_tools=expected_tools) as data:
        private_expected = dict(data.sources)

        def verify_files():
            if captured != original:
                raise ValueError('historical metadata actual capture changed')
            _private_inventory(private_root, private_expected)
            for name, expected in original.items():
                if data_source._physical(actual_root / name) != expected:
                    raise ValueError('historical metadata actual repository input changed')
            for name, expected in private_expected.items():
                if data_source._physical(private_root / name) != expected:
                    raise ValueError('historical metadata private input changed')
            if (data_source._physical(actual_root / CONTROL_SOURCE) != control_source
                    or data_source._physical(actual_root / SOURCE) != own
                    or data_source._physical(_OWN_PATH) != _OWN_SOURCE):
                raise ValueError('historical metadata controls or executing helper changed')

        verify_files()
        absent = object()
        saved, parents, aliases = {}, {}, {}
        for name in (*MODULES, CONTROLS):
            parent_name, child = name.rsplit('.', 1)
            parent = sys.modules.get(parent_name)
            if not isinstance(parent, ModuleType):
                raise ValueError('historical metadata original parent is unavailable')
            saved[name] = sys.modules.get(name, absent)
            parents[parent_name] = parent
            aliases[name] = (parent, child, child in vars(parent), vars(parent).get(child))
        installed = {}
        admitted = False
        try:
            for name in (*MODULES, CONTROLS):
                module = importlib.import_module(name)
                expected = (control_source if name == CONTROLS else
                            original[name.replace('.', '/') + '.py'])
                _origin(module, actual_root, name, expected)
                parent_name, child = name.rsplit('.', 1)
                parent = parents[parent_name]
                if (sys.modules.get(parent_name) is not parent
                        or getattr(parent, child, None) is not module):
                    raise ValueError('historical metadata original parent aliases differ')
            sys.dont_write_bytecode = True
            for name in MODULES:
                path = private_root / (name.replace('.', '/') + '.py')
                spec = importlib.util.spec_from_file_location(name, path)
                if spec is None or spec.loader is None:
                    raise ValueError('historical metadata private loader unavailable')
                module = importlib.util.module_from_spec(spec)
                installed[name] = module
                sys.modules[name] = module
                parent, child, _, _ = aliases[name]
                setattr(parent, child, module)
                spec.loader.exec_module(module)
                _origin(module, private_root, name, private_expected[name.replace('.', '/') + '.py'])
            controls.ROOT = private_root
            sys.dont_write_bytecode = bytecode
            admitted = True
            verify_files()
            yield {
                'scope': 'PRIVATE_HISTORICAL_METADATA_CONTROL_DATA_ONLY',
                'method_id': method_id,
                'actual_repository_root': str(actual_root),
                'private_fixture_root': str(private_root),
                'actual_private_modules': list(MODULES),
                'private_exact_file_and_directory_inventory': True,
                'already_loaded_module_origins_relabelled': False,
                'repository_source_rewritten': False,
                'current_product_execution_qualified': False,
                'historical_methods_executed_as_current': False,
            }
        finally:
            try:
                if admitted:
                    if (controls.ROOT is not private_root
                            or sys.modules.get(CONTROLS) is not controls
                            or sys.dont_write_bytecode is not bytecode):
                        raise ValueError('historical metadata controls scope changed')
                    parent, child, _, _ = aliases[CONTROLS]
                    if (sys.modules.get(CONTROLS.rsplit('.', 1)[0]) is not parent
                            or getattr(parent, child, None) is not controls):
                        raise ValueError('historical metadata controls parent alias changed')
                    _origin(controls, actual_root, CONTROLS, control_source)
                    for name, module in installed.items():
                        parent_name, child = name.rsplit('.', 1)
                        parent = parents[parent_name]
                        if (sys.modules.get(parent_name) is not parent
                                or sys.modules.get(name) is not module
                                or getattr(parent, child, None) is not module):
                            raise ValueError('historical metadata private module aliases changed')
                        _origin(module, private_root, name,
                                private_expected[name.replace('.', '/') + '.py'])
                verify_files()
            finally:
                controls.ROOT = root_object
                controls.__file__ = control_origin
                sys.dont_write_bytecode = bytecode
                for name, parent in parents.items():
                    sys.modules[name] = parent
                for name, module in saved.items():
                    if module is absent:
                        sys.modules.pop(name, None)
                    else:
                        sys.modules[name] = module
                    parent, child, existed, value = aliases[name]
                    if existed:
                        setattr(parent, child, value)
                    else:
                        vars(parent).pop(child, None)
