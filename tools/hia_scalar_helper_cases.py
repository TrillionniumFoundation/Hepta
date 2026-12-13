"""Complete retained helper bodies and original finite semantic observations."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from tools import hia_retained_git_sources as git_sources
from tools.generate_hia_scalar_helper_history import COMMIT, FIXTURE, PATHS
from tools.hia_borrowed_history import original_functions
from tools.hia_borrowed_pipeline_cases import constant, instruction, function, module, workspace

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1


def history(root=ROOT):
    raw = (Path(root) / FIXTURE).read_bytes()
    result = git_sources.read(raw, commit=COMMIT, paths=PATHS)
    if (Path(root) / FIXTURE).read_bytes() != raw:
        raise ValueError('complete helper archive changed')
    return result


def original_case(name, root=ROOT):
    raw = history(root)['tests/test_hia_scalar_helper_modules_native.py']
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name == name]
    if len(nodes) != 1 or name != 'unsigned_predicate_workspace':
        raise ValueError('one explicit complete original helper case required')
    selected = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    scope = {'legacy': SimpleNamespace(WORKSPACE_SCHEMA='hepta.hia.core-workspace.v1')}
    exec(compile(selected, '<complete-original-helper-case>', 'exec'), scope)
    return scope[name]()


def compiler_workspace(root=ROOT):
    original = original_functions(root)
    values = tuple(range(18)) + (1 << 63, MASK)
    weights = tuple(0x8100000000000001 + i * 0x001020304050607 for i in range(len(values)))
    operations = [constant('acc0', 'u64', 0)]
    for index, (value, weight) in enumerate(zip(values, weights, strict=True)):
        operations += [constant('input' + str(index), 'u64', value),
                       instruction('call', ('input' + str(index),), (('class' + str(index), 'u64'),), function='f98'),
                       constant('weight' + str(index), 'u64', weight),
                       instruction('int.mul.wrap', ('class' + str(index), 'weight' + str(index)), (('term' + str(index), 'u64'),)),
                       instruction('int.add.wrap', ('acc' + str(index), 'term' + str(index)), (('acc' + str(index + 1), 'u64'),))]
    entry = function('entry', [], operations, 'acc' + str(len(values)))
    value = workspace('compiler_scalar', [
        module('compiler_scalar', [entry, copy.deepcopy(original['f98'])], ['entry'],
               [{'alias': 'f96', 'module': 'compiler_integer', 'symbol': 'f96'}]),
        module('compiler_integer', [copy.deepcopy(original['f96'])], ['f96'])])
    classes = [int(value in {1, 2, 3, 4, 5, 10, 11, 12, 13, 14, 15, 16}) for value in values]
    expected = sum(value * weight for value, weight in zip(classes, weights, strict=True)) & MASK
    if expected != 894761945399590642:
        raise ValueError('complete original helper arithmetic differs')
    return value, expected


def positives(root=ROOT):
    original, expected = compiler_workspace(root)
    predicate = original_case('unsigned_predicate_workspace', root)
    from tests.test_hia_scalar_workspace_pipeline import project, project_sixteen_u64
    slots, values, weights = project_sixteen_u64()
    return [('real-f98-f96', original, expected),
            ('unsigned-predicates-and-select', predicate, (0x8123456789abcdef + 0x123456789abcdef0) & MASK),
            ('pure-v2', project(7, typ='u64', initial=0x8100000000000001), 0x8100000000000008),
            ('sixteen-scalar-slots', slots, sum(v * w for v, w in zip(values, weights, strict=True)) & MASK)]


def refusals(root=ROOT):
    seed, _ = compiler_workspace(root)
    rows = []
    def changed(label, edit):
        value = copy.deepcopy(seed)
        edit(value)
        rows.append((label, value))
    changed('unknown-entry-module', lambda w: w.update(entry='missing'))
    changed('unexported-import', lambda w: w['modules'][1].update(exports=[]))
    for label, effects in (('erase-call-effects', []), ('missing-trap', ['read', 'write']),
                           ('duplicate-effects', ['read', 'read', 'write', 'trap']),
                           ('undeclared-allocation', ['alloc', 'read', 'write', 'trap'])):
        changed(label, lambda w, effects=effects: w['modules'][0]['core']['functions'][0].update(effects=effects))
    changed('resource-parameter', lambda w: w['modules'][1]['core']['functions'][0]['params'][0].update(type='mutbuf'))
    changed('explicit-return-loans', lambda w: w['modules'][1]['core']['functions'][0].update(return_loans=[]))
    return rows
