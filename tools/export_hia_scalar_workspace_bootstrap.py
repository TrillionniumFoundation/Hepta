"""Export current workspace construction through the complete original reader.

The selected preparation's complete physical record and actual author calls
must agree with both committed source views. The exact COMMON metadata is
mapped through its complete existing inverse before the original metadata
gate. Original native roots, journals, products, budgets and publication
checks remain unchanged. This observer grants no cold or release acceptance.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys
from types import CodeType, FunctionType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import export_hia_borrowed_u64_bootstrap as selector
from tools import export_hia_native_cold_bootstrap as retained
from tools import hia_scalar_workspace_native_prepare as preparation

SELF = 'tools/export_hia_scalar_workspace_bootstrap.py'
TEST = 'tests/test_hia_scalar_workspace_export.py'
PROFILE = preparation.PROFILE
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINALS = {
    'tools/export_hia_native_cold_bootstrap.py':
        (retained, (48009, '5774c1bd2549576790fe04a1b979dc1a57f87d2a3d8e4d2c927c2088ac7feb5d')),
    'tools/export_hia_borrowed_u64_bootstrap.py':
        (selector, (6507, '6060729e58aebe82272be44554fb1d2dccc14d89f1dbfb743afa8c08635b3f77')),
    preparation.SELF:
        (preparation, (24754, 'afc04798cfa1c94619f77b4c7b55e5f459e843bbf1cb494bfbac351aee98abc0')),
}


def require(condition, message):
    if not condition:
        raise ValueError('native workspace export: ' + message)


def checked_originals(read=None):
    """Bind complete source files and their actually loaded function bodies."""
    for name, (module, expected) in ORIGINALS.items():
        path = Path(module.__file__).resolve(strict=True)
        require(path == ROOT / name, 'original reader loaded another checkout')
        raw = path.read_bytes() if read is None else read(name)
        require(preparation.pin(raw) == expected, 'complete original reader differs: ' + name)
        tree = ast.parse(raw)
        code = compile(raw, str(path), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
        codes = {item.co_name: item for item in code.co_consts if type(item) is CodeType}
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                require(not node.decorator_list, 'undeclared reader decorator')
                pairs = [(vars(module).get(node.name), codes[node.name])]
            elif isinstance(node, ast.ClassDef):
                actual = vars(module).get(node.name)
                require(type(actual) is type, 'original reader class differs')
                methods = {item.co_name: item for item in codes[node.name].co_consts
                           if type(item) is CodeType}
                pairs = [(vars(actual).get(method.name), methods[method.name])
                         for method in node.body if isinstance(method, ast.FunctionDef)]
            else:
                continue
            for function, expected_code in pairs:
                require(type(function) is FunctionType and function.__globals__ is vars(module)
                        and preparation.loaded._code_shape(function.__code__)
                            == preparation.loaded._code_shape(expected_code),
                        'loaded complete original reader differs: ' + name)
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'export reader differs from executing bytes')


def check_executed_sources(source):
    require(source.root == ROOT, 'export requires its actual source checkout')
    checked_originals(source.read)
    require(source.read(SELF) == EXECUTED_SOURCE, 'executing export source differs')
    source.read(TEST)
    source_files = preparation._source_files(source.read('tools/hia_selfhost_contract.py'))
    manifest = source.read('MANIFEST.in').decode('utf-8').splitlines()
    require(all(source_files.count(name) == 1 and manifest.count('include ' + name) == 1
                for name in (SELF, TEST)), 'export support is not registered exactly once')


def reviewed_metadata(raw):
    checked_originals()
    for role in ('common', 'operator', 'borrowed'):
        preparation._original(role)
    previous = preparation.common.metadata_predecessor(raw)
    # The full old metadata pin, ordered sixty-phase catalog and original
    # node count remain the original reader's own complete implementation.
    result = retained.reviewed_preparation_metadata(previous)
    require(result == retained.CURRENT_QUALIFICATION_NODES,
            'complete metadata inverse changed the qualification domain')
    return result


def verify_committed(record, expected, current_read, base_read):
    """Check every recorded physical source and both complete Git views."""
    require(type(record) is dict
            and retained.json_bytes(record) == retained.json_bytes(expected),
            'actual complete preparation selection record differs')
    for name, row in record['selection_sources'].items():
        raw = current_read(name, row)
        require(raw == base_read(name)
                and retained.pin(raw) == retained.content_pin(row),
                'complete preparation input differs from its current or original commit: ' + name)


def expected_calls(root, producer):
    """The unchanged main's eleven original calls, with explicit new authors."""
    authority = str(root / preparation.AUTHORITY)
    module = preparation.MODULE
    phases = 'tools.generate_hia_common_source_phase_plans'
    return (
        ('release-source-dependencies', 'tools.hia_native_release_dependencies', ['--check-source-files']),
        ('release-stage-recipes', 'tools.generate_hia_release_stage_recipes', []),
        ('worker-native-authority', module, ['--worker', '--native-source-authority', authority]),
        ('source-qualification-phases', phases, ['--source', str(root)]),
        ('native-contract-producer', None, [producer]),
        ('worker-native-authority-check', module,
            ['--worker', '--native-source-authority', authority, '--check']),
        ('source_release_cold_admit-check', 'tools.generate_hia_source_release_cold_admit',
            ['--contract-root', str(root), '--native-source-authority', authority, '--check']),
        ('cold_report_admit-check', 'tools.generate_hia_cold_report_admit',
            ['--contract-root', str(root), '--native-source-authority', authority, '--check']),
        ('release-stage-recipes-check', 'tools.generate_hia_release_stage_recipes', ['--check']),
        ('source-qualification-phases-check', phases, ['--source', str(root), '--check']),
        ('release-contract-check', 'tools.generate_hia_selfhost_contract', ['--check']),
    )


def check_calls(root, prep):
    calls = prep.get('calls')
    expected = expected_calls(root, prep['native_producer']['path'])
    require(type(calls) is list and len(calls) == len(expected),
            'complete original preparation call inventory differs')
    interpreters = set()
    for row, (label, module, arguments) in zip(calls, expected):
        require(type(row) is dict and row.get('label') == label and row.get('returncode') == 0,
                'actual preparation author order or outcome differs')
        argv = row.get('argv')
        require(type(argv) is list and all(type(word) is str for word in argv),
                'actual preparation argv field or type differs')
        if module is None:
            require(argv == arguments, 'actual native producer selection differs')
            continue
        code = ('import sys,runpy;sys.path.insert(0,' + repr(str(root))
                + ');sys.argv=[' + repr(module) + ']+ ' + repr(arguments)
                + ';runpy.run_module(' + repr(module) + ",run_name='__main__')")
        require(len(argv) == 5 and Path(argv[0]).is_absolute()
                and argv[1:] == ['-I', '-B', '-c', code],
                'actual isolated preparation author selection differs: ' + label)
        interpreters.add(argv[0])
    require(len(interpreters) == 1, 'preparation used inconsistent original interpreters')


def check_preparation_selection(source, prep):
    require(source.root == ROOT, 'preparation belongs to another physical checkout')
    require(preparation.RECORD in prep, 'actual current preparation selection receipt is missing')
    checked_originals()
    actual = preparation.capture_selection(source.root)
    try:
        verify_committed(prep[preparation.RECORD], actual.record(), source.read,
            lambda name: retained.git(source.root, 'show', prep['base_commit'] + ':' + name))
        check_calls(source.root, prep)
    finally:
        actual.verify()


def select_program(raw):
    checked_originals()
    # This complete selector proves its full inverse to both original reader
    # bodies. Only its explicitly named profile argument changes privately.
    factory = preparation.service.retained_function(selector, 'select_program',
        ORIGINALS['tools/export_hia_borrowed_u64_bootstrap.py'][1],
        {'selection': SimpleNamespace(PROFILE=PROFILE)})
    return factory(raw)


def export_function():
    selected = select_program(Path(retained.__file__).read_bytes())
    namespace = dict(vars(retained),
        _check_u64_export_sources=check_executed_sources,
        _check_u64_preparation_selection=check_preparation_selection,
        _reviewed_u64_metadata=reviewed_metadata)
    exec(compile(ast.fix_missing_locations(selected),
                 '<scalar-workspace-complete-bootstrap-export>', 'exec'), namespace)
    return namespace['main']


def main():
    return export_function()()


if __name__ == '__main__':
    main()
