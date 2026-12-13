"""Prepare the complete current native profile with exact original program inverses."""
from __future__ import annotations
import ast
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from hashlib import sha256
from types import FunctionType, ModuleType
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
_LEAF_SOURCE = 'tools/hia_scalar_leaf_native_prepare.py'
_SELF_NAME = 'tools/hia_native_continuation_prepare.py'
_EARLY_SOURCE = Path(__file__).read_bytes()


def _author_ast(raw):
    if (len(raw), sha256(raw).hexdigest()) != (
            35836, '5966026e917a81b428c4391217830f0ad41eb4b9a63e9f10ad1185cb485786f5'):
        raise ValueError('complete stage-38 early author differs')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == '_author_entry']
    if len(nodes) != 1:
        raise ValueError('one complete stage-38 early author required')
    first = ast.Module(body=[nodes[0]], type_ignores=[])
    changes = {
        'scalar leaf author requires a fresh isolated source entry':
            'native continuation author requires a fresh isolated source entry',
        'tools._scalar_leaf_frontend_author': 'tools._native_continuation_frontend_author',
        'ACTUAL_LEAF_SOURCES_WITH_RETAINED_WORKSPACE_COMPARISON':
            'ACTUAL_CONTINUATION_SOURCES_WITH_RETAINED_STAGE38_AND_WORKSPACE_COMPARISON',
        'tools/hia_scalar_leaf_native_prepare.py': 'tools/hia_native_continuation_prepare.py',
        'return generated, dict(layout, scalar_workspace_frontend_source_selection=history.scalar_workspace_source_selection, scalar_leaf_frontend_source_selection=history.scalar_leaf_source_selection)':
            'return generated, dict(layout, scalar_workspace_frontend_source_selection=history.scalar_workspace_source_selection, native_continuation_frontend_source_selection=history.native_continuation_source_selection)',
    }
    class Select(ast.NodeTransformer):
        def __init__(self, reverse=False):
            self.reverse = reverse
            self.values = {value: key for key, value in changes.items()} if reverse else changes
            self.literals, self.imports, self.attributes = 0, 0, 0
        def visit_Constant(self, node):
            if type(node.value) is str and node.value in self.values:
                node.value = self.values[node.value]
                self.literals += 1
            return node
        def visit_ImportFrom(self, node):
            before, after = ('hia_native_continuation_prepare', 'hia_scalar_leaf_native_prepare') if self.reverse else ('hia_scalar_leaf_native_prepare', 'hia_native_continuation_prepare')
            for alias in node.names:
                if node.module == 'tools' and alias.name == before and alias.asname == 'leaf':
                    alias.name = after
                    self.imports += 1
            return node
        def visit_Attribute(self, node):
            before, after = ('native_continuation_source_selection', 'scalar_leaf_source_selection') if self.reverse else ('scalar_leaf_source_selection', 'native_continuation_source_selection')
            if node.attr == before:
                node.attr = after
                self.attributes += 1
            return self.generic_visit(node)
    chosen = deepcopy(first)
    selected = Select()
    chosen = selected.visit(chosen)
    if (selected.literals, selected.imports, selected.attributes) != (5, 1, 1):
        raise ValueError('complete early-author selection inventory differs')
    guard = chosen.body[0].body[2]
    if not isinstance(guard, ast.If) or not isinstance(guard.body[0], ast.Raise):
        raise ValueError('original empty-cache guard moved')
    chosen.body[0].body.insert(3, ast.parse('_check_author_source()').body[0])
    restored = deepcopy(chosen)
    check = restored.body[0].body.pop(3)
    if ast.dump(check, include_attributes=False) != ast.dump(ast.parse('_check_author_source()').body[0], include_attributes=False):
        raise ValueError('early-author source admission changed')
    inverse = Select(True)
    restored = inverse.visit(restored)
    if (inverse.literals, inverse.imports, inverse.attributes) != (5, 1, 1) or ast.dump(restored, include_attributes=False) != ast.dump(first, include_attributes=False):
        raise ValueError('complete original early-author AST inverse differs')
    return ast.fix_missing_locations(chosen)


def _check_author_source():
    own = Path(__file__).read_bytes()
    if own != _EARLY_SOURCE or Path(__file__).resolve(strict=True) != ROOT / _SELF_NAME:
        raise ValueError('complete executing early-author source changed')
    expected = _author_ast((ROOT / _LEAF_SOURCE).read_bytes())
    nodes = [node for node in ast.parse(own).body
             if isinstance(node, ast.FunctionDef) and node.name == '_author_entry']
    if len(nodes) != 1 or ast.dump(ast.Module(body=nodes, type_ignores=[]), include_attributes=False) != ast.dump(expected, include_attributes=False):
        raise ValueError('complete selected early-author body differs')


def _author_entry():
    """Keep repository imports behind the original private empty-cache guard."""
    from types import CodeType
    if any((name == 'hepta' or name.startswith(('hepta.', 'tools.')) for name in sys.modules)):
        raise ValueError('native continuation author requires a fresh isolated source entry')
    _check_author_source()
    own = Path(__file__).read_bytes()
    executing = _author_entry
    parent_name = 'tools/author_hia_scalar_workspace_distribution_frontend.py'
    parent_raw = (ROOT / parent_name).read_bytes()
    if (len(parent_raw), sha256(parent_raw).hexdigest()) != (12864, '1a519da32080f830ea516da6e0a0bafd201bca165c39245e623f2e219f1b167c'):
        raise ValueError('complete original scalar workspace author differs')
    namespace = {'__name__': 'tools._native_continuation_frontend_author', '__file__': str(ROOT / parent_name), '__package__': 'tools'}
    exec(compile(ast.parse(parent_raw), str(ROOT / parent_name), 'exec'), namespace)
    original_history = namespace['_selected_history']
    original_catalog = namespace['catalog_predecessor']
    original_owner = namespace['owner_predecessor']
    original_relation = namespace['_current_owner_relation']
    original_program = namespace['selected_program']
    actual = {}

    def selected_history(read_source):
        from tools import hia_native_continuation_prepare as leaf
        from tools import author_hia_scalar_workspace_distribution_frontend as parent
        leaf.require(leaf.ROOT == ROOT and read_source(leaf.SELF) == own and (Path(__file__).read_bytes() == own), 'actual early author differs from the complete current source')
        codes = {code.co_name: code for code in compile(own, __file__, 'exec', dont_inherit=True).co_consts if type(code) is CodeType}
        leaf.require(executing.__globals__ is globals() and executing is globals()['_author_entry'] and (leaf.workspace.loaded._code_shape(executing.__code__) == leaf.workspace.loaded._code_shape(codes['_author_entry'])), 'executing early author function differs from its captured source')
        selected = leaf.relation(read_source)
        leaf._parent(parent, read_source)
        actual.update(leaf=leaf, selected=selected)
        result = original_history(read_source)
        result.native_continuation_source_selection = {'scope': 'ACTUAL_CONTINUATION_SOURCES_WITH_RETAINED_STAGE38_AND_WORKSPACE_COMPARISON', 'source_composition': leaf._relation_pin(), 'catalog': selected['source_relations'][leaf.CATALOG], 'owner': selected['source_relations'][leaf.OWNER], 'retained_workspace_comparison': result.scalar_workspace_source_selection, 'complete_inverse_and_forward_replay_verified': True, 'physical_capture_rows_rewritten': False, 'historical_qualification_transferred': False, 'native_executed': False, 'whole_native_distribution_qualified': False}
        return result

    def catalog_predecessor(raw):
        leaf, selected = (actual['leaf'], actual['selected'])
        return original_catalog(leaf.predecessor(raw, leaf.CATALOG, selected))

    def owner_predecessor(raw):
        leaf, selected = (actual['leaf'], actual['selected'])
        return original_owner(leaf.predecessor(raw, leaf.OWNER, selected))

    def owner_relation(row):
        retained = original_relation(row)
        leaf, selected = (actual['leaf'], actual['selected'])
        relation = selected['source_relations'][leaf.OWNER]
        leaf.require(retained['after'] == relation['before'], 'complete retained author owner endpoint differs')
        return dict(retained, after=relation['after'])

    def selected_program(raw):
        original = original_program(raw)
        before = ast.parse('return generated, dict(layout, scalar_workspace_frontend_source_selection=history.scalar_workspace_source_selection)').body[0]
        after = ast.parse('return generated, dict(layout, scalar_workspace_frontend_source_selection=history.scalar_workspace_source_selection, native_continuation_frontend_source_selection=history.native_continuation_source_selection)').body[0]
        chosen = namespace['_replace'](deepcopy(original), before, after)
        restored = namespace['_replace'](deepcopy(chosen), after, before)
        if ast.dump(restored, include_attributes=False) != ast.dump(original, include_attributes=False):
            raise ValueError('complete original frontend report AST inverse differs')
        return ast.fix_missing_locations(chosen)
    namespace.update(SELF='tools/hia_native_continuation_prepare.py', EXECUTED_SOURCE=own, _selected_history=selected_history, catalog_predecessor=catalog_predecessor, owner_predecessor=owner_predecessor, _current_owner_relation=owner_relation, selected_program=selected_program)
    changes = namespace['CHANGES']
    if changes[0] != (namespace['PARENT'], parent_name):
        raise ValueError('complete original frontend entry substitution differs')
    namespace['CHANGES'] = ((namespace['PARENT'], namespace['SELF']), *changes[1:])
    arguments = sys.argv
    sys.argv = [arguments[0], *arguments[2:]]
    try:
        return namespace['main']()
    finally:
        sys.argv = arguments

if __name__ == '__main__' and sys.argv[1:2] == ['--author']:
    raise SystemExit(_author_entry())

from tools import hia_scalar_leaf_native_prepare as leaf
from tools import hia_native_continuation_source as inputs

encoder, source, workspace, engine, custody = (
    leaf.encoder, leaf.source, leaf.workspace, leaf.engine, leaf.custody)
SELF = inputs.PREPARE
TEST = inputs.PREPARE_TEST
FIXTURE = inputs.FIXTURE
MODULE = 'tools.hia_native_continuation_prepare'
PROFILE = inputs.PROFILE
SCHEMA = 'hepta.hia.native-continuation-source-composition.v1'
SELECTION_SCHEMA = 'hepta.hia.native-continuation-preparation-selection.v1'
AUTHORITY, COLD, CONTRACT = inputs.AUTHORITY, inputs.COLD, inputs.CONTRACT
TABLE, CATALOG, OWNER = inputs.TABLE, inputs.CATALOG, inputs.OWNER
PARENTS = dict(leaf.PARENTS)
QUALIFICATION = dict(leaf.QUALIFICATION)
EXECUTED_SOURCE = Path(__file__).read_bytes()
# The original long-lived preparation owner holds author inputs. The complete
# native comparison has its own descriptor owner and does not retain another
# full native tree in every nested export or publication capture.
PHASE_INPUTS = tuple(dict.fromkeys((SELF, inputs.SELF, inputs.FIXTURE, inputs.ARCHIVE,
    *inputs.SUPPORT, *inputs.READER_BYTES, AUTHORITY, COLD, TABLE, CATALOG, OWNER,
    'MANIFEST.in', 'tools/hia_selfhost_contract.py')))
_CONSTRUCTION_SOURCES = ContextVar('native_continuation_construction_sources', default=None)


def require(value, message):
    if not value:
        raise ValueError('native continuation preparation: ' + message)


def check_phase_inputs(read, physical_read):
    for name in PHASE_INPUTS:
        require(read(name) == physical_read(name),
                'preparation callback substituted a complete author input: ' + name)


@contextmanager
def construction_source_scope():
    """Share one descriptor owner only while constructing an author namespace."""
    require(_CONSTRUCTION_SOURCES.get() is None,
            'native source construction scopes must not overlap')
    held = []
    token = _CONSTRUCTION_SOURCES.set(held)
    try:
        yield held
    finally:
        try:
            require(_CONSTRUCTION_SOURCES.get() is held and len(held) <= 1,
                    'complete construction source owner was replaced')
            if held:
                require(type(held[0]) is inputs.SourceInputs and held[0].root == ROOT,
                        'construction source scope belongs to another physical owner')
                held[0].verify()
        finally:
            _CONSTRUCTION_SOURCES.reset(token)


def construction_source_owner():
    held = _CONSTRUCTION_SOURCES.get()
    require(held is None or type(held) is list and len(held) <= 1,
            'complete construction source scope differs')
    if not held:
        selected = inputs.SourceInputs(ROOT)
        if held is not None:
            held.append(selected)
    else:
        selected = held[0]
    require(type(selected) is inputs.SourceInputs and selected.root == ROOT,
            'construction source owner belongs to another physical domain')
    return selected


def source_selection(read):
    raw = read(inputs.SELF)
    require(inputs.ROOT == ROOT and Path(inputs.__file__).resolve(strict=True) == ROOT / inputs.SELF
            and raw == inputs.EXECUTED_SOURCE and (ROOT / inputs.SELF).read_bytes() == raw,
            'complete native source owner differs from its executing source')
    source.loaded_functions(inputs, raw)
    selected = construction_source_owner()
    check_phase_inputs(read, selected.capture.read)
    selected.verify()
    return selected


def relation(read):
    require(read(SELF) == EXECUTED_SOURCE and Path(__file__).read_bytes() == EXECUTED_SOURCE,
            'executing continuation preparation source differs')
    source.loaded_functions(encoder._ExecutionNamespace(globals()), EXECUTED_SOURCE)
    selected = source_selection(read)
    result = dict(selected.spec, source_relations=selected.spec['author_relations'])
    selected.verify()
    return result


def _catalog_pins():
    capture = _capture()
    selected = source_selection(capture.take)
    result = {name: tuple(source.pin(selected.current(name))[key] for key in ('bytes', 'sha256'))
              for name in (AUTHORITY, COLD, TABLE)}
    selected.verify()
    capture.verify()
    return result


def _relation_pin():
    capture = _capture()
    relation(capture.take)
    capture.verify()
    return {'path': FIXTURE, **inputs.PROFILE_PIN}


def retained_selection(capture, selected):
    # The complete historical tree includes executable Git files. Its own
    # descriptor owner admits their exact modes; the original preparation
    # capture keeps its existing source-mode domain and terminal verification.
    held = inputs.SourceInputs(ROOT)
    require(selected == dict(held.spec, source_relations=held.spec['author_relations']),
            'historical physical comparison belongs to another native domain')
    with held.materialize() as target:
        code = ('import runpy,sys;sys.path.insert(0,sys.argv.pop(1));'
                'sys.argv=["tools.hia_scalar_leaf_native_prepare","--check-profile"];'
                'runpy.run_module("tools.hia_scalar_leaf_native_prepare",run_name="__main__")')
        process = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(target)],
            cwd=target, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, check=False)
        require(process.returncode == 0, 'complete physical stage-38 comparison failed: '
                + process.stderr.decode(errors='replace')[-4000:])
        value = json.loads(process.stdout, object_pairs_hook=source.unique)
        require(value['profile'] == 'native-scalar-leaf-1890-stage38-v1'
                and value['source_count'] == 1890 and value['cold_source_count'] == 1889
                and value['release']['stages'] == 38 and value['release']['publications'] == 154
                and value['original_main_ast_inverse'] is True
                and all(value[name] is False for name in (
                    'historical_qualification_transferred', 'native_execution_claimed',
                    'whole_cold_qualified', 'whole_native_delivery_qualified')),
                'complete physical stage-38 comparison changed its qualification domain')
    held.verify()
    capture.verify()
    return {'source_count': 1890, 'cold_source_count': 1889, 'stages': 38, 'publications': 154,
            'comparison': 'ACTUAL_PHYSICAL_STAGE38_PREDECESSOR_DATA_ONLY',
            'original_main_ast_inverse': True, 'qualification': dict(QUALIFICATION)}


def _catalogs(capture):
    from tools import generate_hia_release_extension_catalog as catalog
    from tools import hia_native_release_dependencies as dependencies
    selected = relation(capture.take)
    previous = retained_selection(capture, selected)
    authority, cold = inputs.complete_native(capture.take(AUTHORITY), capture.take(COLD))
    require(authority == selected['native']['authority_paths'] and cold == selected['native']['cold_paths'],
            'actual complete current native domains differ')
    raw = capture.take(TABLE)
    replay, report = catalog.generated_table(ROOT, source_table=raw)
    require(replay == raw and all(report[name] == selected['release'][name] for name in (
                'catalog_profile', 'stages', 'publications', 'registered_dags', 'extension_stages')),
            'complete current release catalog replay differs')
    release = dependencies.release_dependencies(ROOT)
    require(sorted(release['required_sources']) == selected['release']['required_sources']
            and list(release['publications']) == selected['release']['ordered_publications']
            and set(release['required_sources']) <= set(authority),
            'actual complete current release closure differs')
    dependencies.check_source_files(ROOT, release['required_sources'])
    dependencies.check_authorities(ROOT, release['required_sources'])
    return dict(report, native_source_count=len(authority), native_cold_source_count=len(cold),
                release_source_count=len(release['required_sources']), retained_stage38_domain=previous,
                native_continuation_source_relation=_relation_pin(), qualification=dict(QUALIFICATION))


def _authority(raw):
    capture = _capture()
    selected = source_selection(capture.take)
    require(selected.current(AUTHORITY) == raw, 'complete actual native authority required')
    selected.verify()
    capture.verify()
    return raw


def _cold_catalog(path, value):
    capture = _capture()
    selected = source_selection(capture.take)
    require(Path(path) == ROOT / COLD and selected.current(COLD) == source.canonical(value),
            'complete actual current cold catalog differs')
    selected.verify()
    capture.verify()


def _continuation_retained_read(capture):
    selected = source_selection(capture.take)
    selected.verify()
    return selected.retained


def _capture():
    require(Path(__file__).resolve(strict=True) == ROOT / SELF
            and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing preparation differs')
    source.loaded_functions(encoder._ExecutionNamespace(globals()), EXECUTED_SOURCE)
    return custody._Capture(ROOT)


def _parent(module, read):
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(name in PARENTS and path == ROOT / name, 'undeclared original parent reader')
    raw = read(name)
    require(source.pin(raw) == source.pair(PARENTS[name]),
            'complete original parent reader differs: ' + name)
    source.loaded_functions(module, raw)
    return raw


def predecessor(raw, name, selected):
    require(name in selected['source_relations'], 'undeclared predecessor source')
    row = selected['source_relations'][name]
    before = engine.project(raw, row, reverse=True)
    require(engine.project(before, row, reverse=False) == raw,
            'complete predecessor forward replay differs: ' + name)
    return before


def _author_pins():
    capture = _capture()
    selected = relation(capture.take)
    row = selected['source_relations'][CATALOG]
    require(row['before'] == source.pair(workspace.PINS['catalog']),
            'complete retained catalog author endpoint differs')
    result = dict(workspace.PINS, catalog=(row['after']['bytes'], row['after']['sha256']))
    capture.verify()
    return result


def generate(root=ROOT, entry=True):
    return preparation().generate(root, entry=entry)


def export():
    from tools import export_hia_scalar_workspace_bootstrap as previous
    capture = _capture()
    relation(capture.take)
    raw = _parent(previous, capture.take)
    module = ModuleType('tools._scalar_leaf_export')
    module.__dict__.update(vars(previous))
    module.__dict__.update(preparation=preparation(), SELF=SELF, TEST=TEST,
                           PROFILE=PROFILE, EXECUTED_SOURCE=EXECUTED_SOURCE)
    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef):
            old = vars(previous)[node.name]
            require(not node.decorator_list and type(old) is FunctionType
                    and old.__globals__ is vars(previous),
                    'complete original export function ownership differs')
            chosen = FunctionType(old.__code__, vars(module), old.__name__,
                                  old.__defaults__, old.__closure__)
            chosen.__kwdefaults__ = old.__kwdefaults__
            vars(module)[node.name] = chosen
    source.loaded_functions(module, raw)
    module.checked_originals(capture.take)
    capture.verify()
    return module


def _publication_modules():
    from tools import bind_hia_scalar_workspace_delivery as previous
    modules = previous.modules()
    modules.export = export()
    return modules


def binding():
    from tools import bind_hia_scalar_workspace_delivery as previous
    capture = _capture()
    relation(capture.take)
    raw = _parent(previous, capture.take)
    module = encoder._execute(binding_program(raw), name='tools._scalar_leaf_binding',
        path=ROOT / SELF, additions={'_leaf_publication_modules': _publication_modules})
    module.checked_readers(module.modules(), capture.take)
    capture.verify()
    return module


def current_observation():
    from tools.build_hia_json_preflight import current_sources
    selection = preparation().capture_selection()
    record = selection.record()
    try:
        actual = current_sources()
    except ValueError as exc:
        require('release source contract differs from the current source closure' in str(exc),
                'unexpected source contract refusal: ' + str(exc))
        record['current_contract'] = 'HOLD_REQUIRES_ACTUAL_NATIVE_PREPARATION'
    else:
        authority = json.loads((ROOT / AUTHORITY).read_bytes())['paths']
        require(set(actual) == set(authority), 'current source contract has a different domain')
        record['current_contract'] = 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED'
    selection.verify()
    return record


def main():
    if sys.argv[1:2] in (['--export'], ['--bind']):
        arguments = sys.argv
        selected = arguments[1]
        sys.argv = [arguments[0], *arguments[2:]]
        try:
            return export().main() if selected == '--export' else binding().main()
        finally:
            sys.argv = arguments
    if sys.argv[1:] in (['--check'], ['--check-profile']):
        selection = preparation().capture_selection()
        print(json.dumps(selection.record(), indent=2, sort_keys=True))
        selection.verify()
        return
    if sys.argv[1:] == ['--current-contract']:
        record = current_observation()
        require(record['current_contract'] == 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED',
                'actual native preparation has not regenerated the current source contract')
        print(json.dumps(record, indent=2, sort_keys=True))
        return
    return preparation().main()

def preparation():
    with construction_source_scope():
        capture = _capture()
        relation(capture.take)
        raw = _parent(workspace, capture.take)
        module = encoder._execute(preparation_program(raw), name='tools._scalar_leaf_preparation', path=ROOT / SELF, additions={'_leaf_catalog_pins': _catalog_pins, '_leaf_author_pins': _author_pins, '_leaf_catalogs': _catalogs, '_leaf_authority': _authority, '_leaf_cold_catalog': _cold_catalog, '_leaf_relation_pin': _relation_pin, '_continuation_retained_read': _continuation_retained_read})
        require(module.PROFILE == PROFILE and module.MODULE == MODULE and (module.SELF == SELF) and (module.TEST == TEST), 'selected preparation public identity differs')
        capture.verify()
        return module

def _select(first, edits):
    chosen = deepcopy(first)
    for before, after in edits:
        chosen = encoder._replace(chosen, before, after)
    restored = deepcopy(chosen)
    for before, after in reversed(edits):
        restored = encoder._replace(restored, after, before)
    require(ast.dump(restored, include_attributes=False) == ast.dump(first, include_attributes=False),
            'complete stage-38 program AST inverse differs')
    return ast.fix_missing_locations(chosen)


def preparation_program(raw, selected=None):
    if selected is None:
        capture = _capture()
        selected = relation(capture.take)
        capture.verify()
    first = leaf.preparation_program(raw)
    tree = deepcopy(first)
    current = len(selected['native']['authority_paths'])
    cold = len(selected['native']['cold_paths'])
    require(current == cold + 1 and selected['release']['stages'] >= 39,
            'an explicit current native source domain is required')
    edits = [encoder._assignment(tree, name, repr(value)) for name, value in (
        ('SELF', SELF), ('TEST', TEST), ('MODULE', MODULE), ('PROFILE', PROFILE),
        ('RECORD', 'native_continuation_source_composition'), ('SCHEMA', SELECTION_SCHEMA),
        ('CATALOG_PROFILE', selected['release']['catalog_profile']))]
    before = 'from tools.hia_scalar_leaf_native_prepare import generate'
    after = 'from tools.hia_native_continuation_prepare import generate'
    literals = [node for node in ast.walk(tree) if isinstance(node, ast.Constant)
                and type(node.value) is str and before in node.value]
    require(len(literals) == 1 and literals[0].value.count(before) == 1,
            'one complete current preparation import required')
    edits.append((literals[0], ast.Constant(literals[0].value.replace(before, after))))
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Selection']
    require(len(classes) == 1, 'one complete original physical selection required')
    record = next(node for node in classes[0].body if isinstance(node, ast.FunctionDef) and node.name == 'record')
    returned = [node.value for node in record.body if isinstance(node, ast.Return)]
    require(len(returned) == 1 and isinstance(returned[0], ast.Dict), 'original physical record differs')
    old, new = returned[0], deepcopy(returned[0])
    keys = [key.value for key in new.keys]
    for key, expected, value in (('source_count', 1890, current), ('cold_source_count', 1889, cold)):
        at = keys.index(key)
        require(isinstance(new.values[at], ast.Constant) and new.values[at].value == expected,
                'original stage-38 source count differs')
        new.values[at] = ast.Constant(value)
    at = keys.index('leaf_source_relation')
    new.keys[at] = ast.Constant('native_continuation_source_relation')
    edits.append((old, new))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
             and node.func.value.id == 'constructor'
             and node.func.attr in ('source_profile', 'metadata', 'package_policy')]
    require(len(calls) == 5, 'complete retained constructor comparison inventory differs')
    for node in calls:
        require(node.args and isinstance(node.args[0], ast.Attribute) and node.args[0].attr == 'take',
                'original constructor comparison does not use its physical capture')
        replacement = deepcopy(node)
        replacement.args[0] = ast.Call(func=ast.Name(id='_continuation_retained_read', ctx=ast.Load()),
                                      args=[deepcopy(node.args[0].value)], keywords=[])
        edits.append((node, replacement))
    return _select(first, edits)


def binding_program(raw, selected=None):
    if selected is None:
        capture = _capture()
        selected = relation(capture.take)
        capture.verify()
    first = leaf.binding_program(raw)
    tree = deepcopy(first)
    count = len(selected['native']['authority_paths'])
    edits = [encoder._assignment(tree, name, repr(value)) for name, value in (
        ('SELF', SELF), ('TEST', TEST), ('PROFILE', PROFILE),
        ('SCHEMA', 'hepta.hia.native-continuation-thirteen-product-binding.v1'),
        ('RECEIPT', 'native-continuation-publication-binding.json'))]
    for name, expected in (('report_scopes', 3), ('check_bootstrap', 1), ('bind', 1)):
        nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
        require(len(nodes) == 1, 'one complete original publication function required')
        before, after = nodes[0], deepcopy(nodes[0])
        numbers = [node for node in ast.walk(after) if isinstance(node, ast.Constant)
                   and type(node.value) is int and node.value == 1890]
        require(len(numbers) == expected, 'complete original publication count inventory differs')
        for node in numbers:
            node.value = count
        edits.append((before, after))
    return _select(first, edits)


if __name__ == '__main__':
    main()
