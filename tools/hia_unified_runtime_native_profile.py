"""Explicit 1889-source preparation, export and thirteen-product binding.

Retained scalar/encoder/enum programs remain unchanged. Named complete source
comparisons reconstruct the 1888/1887 domain while physical captures retain
the new ledger and both wire bodies. Every original native owner, deadline,
receipt, post-check and delivery predicate remains required. No historical
cold, service-only protocol result or installed release is inherited.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import FunctionType, ModuleType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_unified_runtime_source_successor as source

SELF = 'tools/hia_unified_runtime_native_profile.py'
TEST = 'tests/test_hia_unified_runtime_native_profile.py'
MODULE = 'tools.hia_unified_runtime_native_profile'
PROFILE = 'native-unified-runtime-1889-stage37-v1'
RECORD = 'unified_runtime_source_successor'
SCHEMA = 'hepta.hia.unified-runtime-preparation-selection.v1'
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('unified native runtime profile: ' + message)


class _ExecutionNamespace:
    """Expose the actual executing globals, including the original runpy path."""
    def __init__(self, namespace):
        require(type(namespace) is dict and '__file__' in namespace,
                'complete executing source namespace required')
        self.__dict__ = namespace


def _capture():
    from tools import hia_native_package_cli_history as custody
    require(Path(__file__).resolve(strict=True) == ROOT / SELF
            and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing profile differs')
    source.retained.loaded_functions(_ExecutionNamespace(globals()), EXECUTED_SOURCE)
    return custody._Capture(ROOT)


def _replace(tree, before, after):
    expected, found = ast.dump(before, include_attributes=False), 0

    class Replace(ast.NodeTransformer):
        def visit(self, node):
            nonlocal found
            if ast.dump(node, include_attributes=False) == expected:
                found += 1
                return ast.copy_location(deepcopy(after), node)
            return super().visit(node)

    result = Replace().visit(tree)
    require(found == 1, 'one complete original AST node required')
    return result


def _assignment(tree, name, expression):
    found = [node for node in tree.body if isinstance(node, ast.Assign)
             and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == name]
    require(len(found) == 1, 'one original source assignment required: ' + name)
    return found[0], ast.parse(name + ' = ' + expression).body[0]


def _definition(tree, name, replacement):
    found = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(found) == 1, 'one complete original function required: ' + name)
    return found[0], ast.parse(replacement).body[0]


def _program(raw, edits):
    original, selected = ast.parse(raw), ast.parse(raw)
    for before, after in edits:
        selected = _replace(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(edits):
        restored = _replace(restored, after, before)
    require(ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
            'complete retained program AST inverse differs')
    return ast.fix_missing_locations(selected)


def _execute(tree, *, name, path, additions=None):
    module = ModuleType(name)
    module.__dict__.update(__file__=str(path), __package__='tools', **(additions or {}))
    exec(compile(tree, '<' + name + '>', 'exec', dont_inherit=True), module.__dict__)
    return module


def preparation_program(raw):
    expected = source.PARENTS['tools/hia_scalar_workspace_native_prepare.py']
    require(source.pin(raw) == expected, 'complete original preparation selector differs')
    tree = ast.parse(raw)
    edits = [_assignment(tree, name, repr(value)) for name, value in (
        ('SELF', SELF), ('TEST', TEST), ('MODULE', MODULE), ('PROFILE', PROFILE),
        ('RECORD', RECORD), ('SCHEMA', SCHEMA))]
    edits.append(_assignment(tree, 'CATALOG_PINS', '_encoder_catalog_pins()'))
    before = 'from tools.hia_scalar_workspace_native_prepare import generate'
    after = 'from tools.hia_unified_runtime_native_profile import generate'
    literals = [node for node in ast.walk(tree) if isinstance(node, ast.Constant)
                and type(node.value) is str and before in node.value]
    require(len(literals) == 1 and literals[0].value.count(before) == 1,
            'one exact preparation construction import required')
    edits.append((literals[0], ast.Constant(literals[0].value.replace(before, after))))
    for name, replacement in (
        ('_checked_catalogs', 'def _checked_catalogs(capture):\n    return _encoder_catalogs(capture)'),
        ('compose_authority', 'def compose_authority(raw):\n    return _encoder_authority(raw)'),
        ('write_cold_catalog', 'def write_cold_catalog(path, value):\n    return _encoder_cold_catalog(path, value)'),
    ):
        edits.append(_definition(tree, name, replacement))
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Selection']
    require(len(classes) == 1, 'one complete physical selection owner required')
    methods = [node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name == 'record']
    require(len(methods) == 1, 'one complete physical selection record required')
    returns = [node.value for node in methods[0].body if isinstance(node, ast.Return)]
    require(len(returns) == 1 and isinstance(returns[0], ast.Dict), 'complete selection record differs')
    old, new = returns[0], deepcopy(returns[0])
    keys = [key.value for key in new.keys]
    for key, before, after in (('source_count', 1884, 1889), ('cold_source_count', 1883, 1888)):
        require(keys.count(key) == 1, 'one complete selection source domain required')
        at = keys.index(key)
        require(isinstance(new.values[at], ast.Constant) and new.values[at].value == before,
                'complete retained selection source domain differs')
        new.values[at] = ast.Constant(after)
    new.keys.append(ast.Constant('unified_runtime_source_relation'))
    new.values.append(ast.parse('_encoder_relation_pin()', mode='eval').body)
    edits.append((old, new))
    return _program(raw, edits)


def _catalog_pins():
    from tools import hia_scalar_workspace_native_prepare as previous
    capture = _capture()
    selected = source.relation(capture.take)
    result = dict(previous.CATALOG_PINS)
    for name in (source.AUTHORITY, source.COLD):
        row = selected['source_relations'][name]['after']
        result[name] = row['bytes'], row['sha256']
    capture.verify()
    return result


def _relation_pin():
    return {'path': source.PROFILE, **source.PROFILE_PIN}


def _catalogs(capture):
    from tools import hia_enum_workspace_native_profile as previous
    selected = source.relation(capture.take)
    source.parent(previous, capture.take)
    historical = previous._catalogs(source.PreviousInputs(capture, selected))
    require(historical['native_source_count'] == 1888
            and historical['native_cold_source_count'] == 1887
            and historical['stages'] == 37 and historical['publications'] == 153,
            'complete retained enum comparison changed its domain')
    authority = json.loads(capture.take(source.AUTHORITY), object_pairs_hook=source.unique)['paths']
    cold = json.loads(capture.take(source.COLD), object_pairs_hook=source.unique)['files']
    require(len(authority) == 1889 and len(cold) == 1888
            and set(authority) == set(cold) | {source.CONTRACT},
            'complete current unified source domains differ')
    return dict(historical, native_source_count=1889, native_cold_source_count=1888,
                retained_enum_domain={'native_sources': 1888, 'cold_sources': 1887,
                                      'stages': 37, 'publications': 153},
                unified_runtime_source_relation=_relation_pin(),
                qualification=dict(source.QUALIFICATION))

def _authority(raw):
    from tools import hia_scalar_workspace_native_prepare as previous
    capture = _capture()
    selected = source.relation(capture.take)
    source.parent(previous, capture.take)
    require(capture.take(source.AUTHORITY) == raw,
            'complete actual unified authority required')
    projected = source.PreviousInputs(capture, selected)
    enum_selected = source.enum_source.relation(projected.take)
    before = source.catalog_predecessor(raw, cold=False, selected=selected)
    encoder = source.enum_source.catalog_predecessor(
        before, cold=False, selected=enum_selected)
    encoder_inputs = source.enum_source.PreviousInputs(projected, enum_selected)
    encoder_selected = source.retained.relation(encoder_inputs.take)
    older = source.retained.catalog_predecessor(
        encoder, cold=False, selected=encoder_selected)
    require(previous.compose_authority(older) == older,
            'complete retained authority comparison differs')
    capture.verify()
    return raw

def _cold_catalog(path, value):
    capture = _capture()
    selected = source.relation(capture.take)
    require(Path(path) == ROOT / source.COLD, 'current cold catalog path differs')
    raw = source.canonical(value)
    source.catalog_predecessor(raw, cold=True, selected=selected)
    require(capture.take(source.COLD) == raw, 'current complete cold catalog bytes differ')
    # The declared current catalog is already exact. Preserve its physical
    # identity instead of writing equal bytes into the active capture.
    capture.verify()


def preparation():
    from tools import hia_scalar_workspace_native_prepare as previous
    capture = _capture()
    source.relation(capture.take)
    raw = source.parent(previous, capture.take)
    module = _execute(preparation_program(raw), name='tools._unified_runtime_preparation',
        path=ROOT / SELF, additions={
            '_encoder_catalog_pins': _catalog_pins, '_encoder_catalogs': _catalogs,
            '_encoder_authority': _authority, '_encoder_cold_catalog': _cold_catalog,
            '_encoder_relation_pin': _relation_pin})
    require(module.PROFILE == PROFILE and module.MODULE == MODULE
            and module.SELF == SELF and module.TEST == TEST,
            'selected preparation public identity differs')
    capture.verify()
    return module


def generate(root=ROOT, entry=True):
    return preparation().generate(root, entry=entry)


def export():
    from tools import export_hia_scalar_workspace_bootstrap as previous
    capture = _capture()
    source.relation(capture.take)
    raw = source.parent(previous, capture.take)
    # Reuse each actual complete original code object, including its physical
    # filename and line table. Only the declared private source selection is
    # different; the original loaded-code identity guard remains unchanged.
    module = ModuleType('tools._unified_runtime_export')
    module.__dict__.update(vars(previous))
    module.__dict__.update(preparation=preparation(), SELF=SELF, TEST=TEST,
                           PROFILE=PROFILE, EXECUTED_SOURCE=EXECUTED_SOURCE)
    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef):
            old = vars(previous)[node.name]
            require(not node.decorator_list and type(old) is FunctionType
                    and old.__globals__ is vars(previous),
                    'complete original export function ownership differs')
            selected = FunctionType(old.__code__, vars(module), old.__name__,
                                    old.__defaults__, old.__closure__)
            selected.__kwdefaults__ = old.__kwdefaults__
            vars(module)[node.name] = selected
    source.retained.loaded_functions(module, raw)
    module.checked_originals(capture.take)
    capture.verify()
    return module


def binding_program(raw):
    expected = source.PARENTS['tools/bind_hia_scalar_workspace_delivery.py']
    require(source.pin(raw) == expected, 'complete original delivery reader differs')
    tree = ast.parse(raw)
    edits = [_assignment(tree, name, repr(value)) for name, value in (
        ('SELF', SELF), ('TEST', TEST), ('PROFILE', PROFILE),
        ('SCHEMA', 'hepta.hia.unified-runtime-thirteen-product-binding.v1'),
        ('RECEIPT', 'unified-runtime-publication-binding.json'))]
    for name, count in (('report_scopes', 3), ('check_bootstrap', 1), ('bind', 1)):
        found = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
        require(len(found) == 1, 'one complete retained publication function required')
        old, new = found[0], deepcopy(found[0])
        values = [node for node in ast.walk(new) if isinstance(node, ast.Constant)
                  and type(node.value) is int and node.value == 1884]
        require(len(values) == count, 'complete retained publication source count differs')
        for node in values:
            node.value = 1889
        edits.append((old, new))
    edits.append(_definition(tree, 'modules', 'def modules():\n    return _encoder_publication_modules()'))
    return _program(raw, edits)


def _publication_modules():
    from tools import bind_hia_scalar_workspace_delivery as previous
    result = previous.modules()
    result.export = export()
    return result


def binding():
    from tools import bind_hia_scalar_workspace_delivery as previous
    capture = _capture()
    source.relation(capture.take)
    raw = source.parent(previous, capture.take)
    module = _execute(binding_program(raw), name='tools._unified_runtime_binding',
        path=ROOT / SELF, additions={'_encoder_publication_modules': _publication_modules})
    module.checked_readers(module.modules(), capture.take)
    capture.verify()
    return module


def main():
    mode = sys.argv[1:2]
    if mode in (['--export'], ['--bind'], ['--check-profile'], ['--current-contract']):
        arguments = sys.argv
        sys.argv = [arguments[0], *arguments[2:]]
        try:
            if mode == ['--export']:
                return export().main()
            if mode == ['--bind']:
                return binding().main()
            require(len(sys.argv) == 1, 'source observation accepts no unlisted arguments')
            if mode == ['--current-contract']:
                observed = source.current_observation()
                require(observed['contract_status'] == 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED',
                        'the real current native source contract has not been regenerated')
                print(json.dumps(observed, sort_keys=True))
                return
            selected = preparation().capture_selection(ROOT)
            print(json.dumps(selected.record(), sort_keys=True))
            selected.verify()
            return
        finally:
            sys.argv = arguments
    return preparation().main()


if __name__ == '__main__':
    main()
