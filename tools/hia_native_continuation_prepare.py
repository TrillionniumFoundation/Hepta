"""Prepare the complete current native profile with exact original program inverses."""
from __future__ import annotations
import ast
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
            self.history_readers = 0
        def visit_Call(self, node):
            prior = 'original_history(read_source)'
            selected = 'original_history(leaf._frontend_history_reader(read_source, selected))'
            before, after = (selected, prior) if self.reverse else (prior, selected)
            if ast.dump(node, include_attributes=False) == ast.dump(
                    ast.parse(before, mode='eval').body, include_attributes=False):
                self.history_readers += 1
                return ast.copy_location(ast.parse(after, mode='eval').body, node)
            return self.generic_visit(node)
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
    if selected.history_readers != 1 or (selected.literals, selected.imports, selected.attributes) != (5, 1, 1):
        raise ValueError('complete early-author selection inventory differs')
    guard = chosen.body[0].body[2]
    if not isinstance(guard, ast.If) or not isinstance(guard.body[0], ast.Raise):
        raise ValueError('original empty-cache guard moved')
    chosen.body[0].body.insert(3, ast.parse('_check_author_source()').body[0])
    chosen = _collection_capacity_early_program(chosen)
    restored = _collection_capacity_early_program(chosen, reverse=True)
    check = restored.body[0].body.pop(3)
    if ast.dump(check, include_attributes=False) != ast.dump(ast.parse('_check_author_source()').body[0], include_attributes=False):
        raise ValueError('early-author source admission changed')
    inverse = Select(True)
    restored = inverse.visit(restored)
    if inverse.history_readers != 1 or (inverse.literals, inverse.imports, inverse.attributes) != (5, 1, 1) or ast.dump(restored, include_attributes=False) != ast.dump(first, include_attributes=False):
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


_COLLECTION_CAPACITY_BEFORE = (82194, 'c38355a798077ece8b916697106eb99e904db8106bf69bc396a5025c4ee802be')
_COLLECTION_CAPACITY_AFTER = (82839, '31c7a5e22f305c070e55c2cf9636fb7e98a5d7807726d209ebfa9cf29d3906ed')
_COLLECTION_CAPACITY_EDITS = (
    (2641, 2641, b'', b'    "bootstrap_receipts": (580000, 8 * 128),\n    "temporary_capture_pin": (608000, 192),\n    "subprocess_receipt": (610000, 128),\n    # HIASET01 admits 400 total members, each with its retained 384-byte row.\n    # Keep the whole table below the separately live source-bootstrap records.\n    "member_records": (696320, 400 * 384),\n    "source_bootstrap_records": (850000, 32 * 384),\n    "stage_stream_records": (880000, 8 * 432),\n'),
    (33193, 33622, b'    return choose(size >= 64 and size <= 1073872896 and files >= 1 and files <= 384 and volumes >= 1 and volumes <= 4 and json_object_count(w,1) == 7,1,0)\n', b'    return choose(size >= 64 and size <= 1073872896 and files >= 1 and files <= 400 and volumes >= 1 and volumes <= 4 and json_object_count(w,1) == 7,1,0)\n'),
    (33929, 34358, b'    return 700000+index*384\n', b'    return 696320+index*384\n'),
    (34237, 34666, b'', b'    if volumes == 0 or volumes > 4 or count == 0 or count > 400:\n        return 0\n'),
    (34723, 35234, b'        if get(w,row) != at or get(w,row+16) != first or extent < 24 or extent > 268435456 or at > get(w,evidence(12)+8) or extent > get(w,evidence(12)+8)-at or count == 0 or count > 384-first or nonzero(w,row+32) == 0:\n', b'        if get(w,row) != at or get(w,row+16) != first or extent < 24 or extent > 268435456 or at > get(w,evidence(12)+8) or extent > get(w,evidence(12)+8)-at or count == 0 or count > 384 or first > ctl(w,44) or count > ctl(w,44)-first or nonzero(w,row+32) == 0:\n'),
    (36044, 36597, b'', b'        if index < get(w,vr+16) or index-get(w,vr+16) >= get(w,vr+24):\n            return 0\n'),
)

def _collection_capacity_replace(tree, before, after):
    expected = ast.dump(before, include_attributes=False)
    count = 0

    class Select(ast.NodeTransformer):
        def visit(self, node):
            nonlocal count
            if ast.dump(node, include_attributes=False) == expected:
                count += 1
                return ast.copy_location(deepcopy(after), node)
            return super().visit(node)

    result = Select().visit(deepcopy(tree))
    if count != 1:
        raise ValueError('one complete collection-capacity author selection required')
    return result


def _collection_capacity_early_program(first, *, reverse=False):
    edits = (
        ('original_program(raw)', '_collection_capacity_author_program(original_program(raw))'),
        ('return result', 'return _collection_capacity_history(result)'),
    )
    chosen = deepcopy(first)
    for before, after in (tuple(reversed(edits)) if reverse else edits):
        if reverse:
            before, after = after, before
        left, right = ast.parse(before).body[0], ast.parse(after).body[0]
        if isinstance(left, ast.Expr):
            left, right = left.value, right.value
        chosen = _collection_capacity_replace(chosen, left, right)
    return ast.fix_missing_locations(chosen)


def _collection_capacity_author_program(first):
    before = ast.parse('generated, layout = retained_output(source, read_source)').body[0]
    after = ast.parse('generated, layout = history.collection_capacity_outputs(retained_output, scope, source, read_source)').body[0]
    chosen = _collection_capacity_replace(first, before, after)
    restored = _collection_capacity_replace(chosen, after, before)
    if ast.dump(restored, include_attributes=False) != ast.dump(first, include_attributes=False):
        raise ValueError('complete inherited collection-capacity author inverse differs')
    return ast.fix_missing_locations(chosen)


def _collection_capacity_history(history):
    if hasattr(history, 'collection_capacity_outputs'):
        raise ValueError('collection-capacity author scope is already selected')
    history.collection_capacity_outputs = _collection_capacity_outputs
    return history


def _collection_capacity_predecessor(raw):
    if type(raw) is not bytes or (len(raw), sha256(raw).hexdigest()) != _COLLECTION_CAPACITY_AFTER:
        raise ValueError('complete current collection-capacity generator differs')
    previous = raw
    for old_at, new_at, removed, added in reversed(_COLLECTION_CAPACITY_EDITS):
        if previous[new_at:new_at + len(added)] != added:
            raise ValueError('collection-capacity source inverse changed an exact edit')
        previous = previous[:new_at] + removed + previous[new_at + len(added):]
    if (len(previous), sha256(previous).hexdigest()) != _COLLECTION_CAPACITY_BEFORE:
        raise ValueError('complete retained collection-capacity generator differs')
    replay = previous
    for old_at, new_at, removed, added in reversed(_COLLECTION_CAPACITY_EDITS):
        if replay[old_at:old_at + len(removed)] != removed:
            raise ValueError('collection-capacity forward replay changed an exact edit')
        replay = replay[:old_at] + added + replay[old_at + len(removed):]
    if replay != raw:
        raise ValueError('complete collection-capacity forward replay differs')
    return previous


def _collection_capacity_check_function(function, owner, expected, code_shape,
                                        defaults=None, kwdefaults=None):
    if (type(function) is not FunctionType or function.__globals__ is not owner
            or code_shape(function.__code__) != code_shape(expected)
            or function.__defaults__ != defaults or function.__kwdefaults__ != kwdefaults
            or function.__closure__ is not None):
        raise ValueError('complete loaded collection-capacity author function or owner differs')


def _collection_capacity_outputs(retained_output, scope, source, read_source):
    # Invoked only inside the unchanged original author's actual Git capture.
    # The inherited private function scope selects a reviewed current generator;
    # every physical capture row and the five complete output comparisons stay.
    from types import CodeType
    from hepta import hia_loaded_source as loaded
    from tools import generate_hia_native_distribution_entry as entry
    typed_name = 'tools/author_hia_typed_native_distribution_frontend.py'
    entry_name = 'tools/generate_hia_native_distribution_entry.py'
    typed_raw = read_source(typed_name)
    actual = read_source(entry_name)
    if (Path(source) != ROOT or read_source(_SELF_NAME) != _EARLY_SOURCE
            or Path(__file__).read_bytes() != _EARLY_SOURCE
            or Path(entry.__file__).absolute() != ROOT / entry_name
            or (len(typed_raw), sha256(typed_raw).hexdigest()) != (
                7162, 'a97addeaceefcb7e33049bf9e0d84719b9bc41c2ba8598554024affa28a448cb')):
        raise ValueError('complete captured collection-capacity author source differs')
    declarations = {target.id: ast.literal_eval(node.value)
                    for node in ast.parse(typed_raw).body if isinstance(node, ast.Assign)
                    for target in node.targets if isinstance(target, ast.Name) and target.id == 'ENTRY_PIN'}
    if (declarations != {'ENTRY_PIN': _COLLECTION_CAPACITY_BEFORE}
            or scope.get('ENTRY_PIN') != _COLLECTION_CAPACITY_BEFORE
            or type(retained_output) is not FunctionType
            or retained_output.__globals__ is not scope):
        raise ValueError('complete retained collection-capacity entry binding differs')
    previous = _collection_capacity_predecessor(actual)
    for namespace, raw, filename, selected_names in (
        (vars(entry), actual, str(ROOT / entry_name), None),
        ({'_typed_outputs': retained_output}, typed_raw, str(ROOT / typed_name), {'_typed_outputs'}),
    ):
        code = compile(raw, filename, 'exec', dont_inherit=True, optimize=sys.flags.optimize)
        codes = {item.co_name: item for item in code.co_consts if type(item) is CodeType}
        declarations = {node.name: node for node in ast.parse(raw).body
                        if isinstance(node, ast.FunctionDef)}
        names = selected_names if selected_names is not None else {
            name for name in declarations}
        for name in names:
            function = namespace.get(name)
            if name not in codes:
                raise ValueError('complete loaded collection-capacity author function differs: ' + name)
            owner = scope if selected_names is not None else namespace
            def default_value(node):
                if isinstance(node, ast.Name) and node.id == 'ROOT':
                    return ROOT
                return ast.literal_eval(node)
            declaration = declarations[name]
            defaults = tuple(default_value(node) for node in declaration.args.defaults) or None
            kwdefaults = {arg.arg: default_value(node) for arg, node in
                          zip(declaration.args.kwonlyargs, declaration.args.kw_defaults)
                          if node is not None} or None
            _collection_capacity_check_function(function, owner, codes[name], loaded._code_shape,
                                                defaults, kwdefaults)
    old_pin = scope['ENTRY_PIN']
    scope['ENTRY_PIN'] = _COLLECTION_CAPACITY_AFTER
    try:
        generated, layout = retained_output(source, read_source)
    finally:
        scope['ENTRY_PIN'] = old_pin
    if read_source(entry_name) != actual or _collection_capacity_predecessor(actual) != previous:
        raise ValueError('complete collection-capacity source changed during authoring')
    relation = {
        'path': entry_name,
        'before': dict(zip(('bytes', 'sha256'), _COLLECTION_CAPACITY_BEFORE)),
        'after': dict(zip(('bytes', 'sha256'), _COLLECTION_CAPACITY_AFTER)),
        'exact_edits': len(_COLLECTION_CAPACITY_EDITS),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rows_rewritten': False,
        'original_five_output_comparison_required': True,
        'native_executed': False,
        'whole_native_distribution_qualified': False,
    }
    return generated, dict(layout, collection_capacity_source_selection=relation)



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
        result = original_history(leaf._frontend_history_reader(read_source, selected))
        result.native_continuation_source_selection = {'scope': 'ACTUAL_CONTINUATION_SOURCES_WITH_RETAINED_STAGE38_AND_WORKSPACE_COMPARISON', 'source_composition': leaf._relation_pin(), 'catalog': selected['source_relations'][leaf.CATALOG], 'owner': selected['source_relations'][leaf.OWNER], 'retained_workspace_comparison': result.scalar_workspace_source_selection, 'complete_inverse_and_forward_replay_verified': True, 'physical_capture_rows_rewritten': False, 'historical_qualification_transferred': False, 'native_executed': False, 'whole_native_distribution_qualified': False}
        return _collection_capacity_history(result)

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
        original = _collection_capacity_author_program(original_program(raw))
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
from tools import hia_native_continuation_idempotent_author as idempotent
from tools import hia_current_compiler_source_successor as compiler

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
DEPENDENCIES = inputs.DEPENDENCIES
PARENTS = dict(leaf.PARENTS)
QUALIFICATION = dict(leaf.QUALIFICATION)
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('native continuation preparation: ' + message)


def relation(read):
    require(read(SELF) == EXECUTED_SOURCE and Path(__file__).read_bytes() == EXECUTED_SOURCE,
            'executing continuation preparation source differs')
    source.loaded_functions(encoder._ExecutionNamespace(globals()), EXECUTED_SOURCE)
    selected = inputs.SourceInputs(ROOT, read=read)
    result = dict(selected.spec, source_relations=selected.spec['author_relations'])
    selected.verify()
    return result


def _frontend_history_reader(read_source, selected):
    """Replay the registered dependency predecessor only inside the inherited reader."""
    def retained(name):
        raw = read_source(name)
        if name != DEPENDENCIES:
            return raw
        row = selected['source_relations'][name]
        require(row['before'] == source.pair(workspace.PINS['dependencies'])
                and source.pin(raw) == row['after'],
                'complete captured frontend dependency endpoint differs')
        original = predecessor(raw, name, selected)
        require(source.pin(original) == row['before'],
                'complete frontend dependency predecessor differs')
        return original
    return retained


def _catalog_pins():
    capture = _capture()
    selected = inputs.SourceInputs(ROOT, read=capture.take)
    result = {name: tuple(source.pin(selected.current(name))[key] for key in ('bytes', 'sha256'))
              for name in (AUTHORITY, COLD, TABLE)}
    selected.verify()
    capture.verify()
    return result


def _relation_pin(capture=None):
    if capture is None:
        capture = _capture()
    else:
        require(type(capture) is custody._Capture and capture.root == ROOT,
                'the complete original physical capture and source root are required')
        require(Path(__file__).resolve(strict=True) == ROOT / SELF
                and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
                'executing preparation differs')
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
                native_continuation_source_relation=_relation_pin(capture), qualification=dict(QUALIFICATION))


def _authority(raw):
    capture = _capture()
    selected = inputs.SourceInputs(ROOT, read=capture.take)
    require(selected.current(AUTHORITY) == raw, 'complete actual native authority required')
    selected.verify()
    capture.verify()
    return raw


def _cold_catalog(path, value):
    capture = _capture()
    selected = inputs.SourceInputs(ROOT, read=capture.take)
    require(Path(path) == ROOT / COLD and selected.current(COLD) == source.canonical(value),
            'complete actual current cold catalog differs')
    selected.verify()
    capture.verify()


def _continuation_retained_read(capture):
    selected = inputs.SourceInputs(ROOT, read=capture.take)
    selected.verify()
    return selected.retained


def _continuation_current_ndu_policy(previous, capture):
    from tools import hia_current_ndu_compiler_binding as ndu
    require(ndu.PROFILE_NAME == 'current-compiler-v100', 'explicit current NDU compiler profile differs')
    result = ndu.select_policy(previous, capture.take)
    capture.verify()
    return result


def _continuation_current_proof_metadata(previous, capture):
    from tools import hia_current_public_proof_binding as proof
    require(proof.PROFILE_NAME == 'current-compiler-public-proof-v101',
            'explicit current public proof profile differs')
    result = proof.select_metadata(previous, capture.take)
    capture.verify()
    return result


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


def _export_calls(original, root, producer):
    labels = ('release-source-dependencies', 'release-stage-recipes',
              'worker-native-authority', 'source-qualification-phases',
              'native-contract-producer', 'worker-native-authority-check',
              'source_release_cold_admit-check', 'cold_report_admit-check',
              'release-stage-recipes-check', 'source-qualification-phases-check',
              'release-contract-check')
    require(type(original) is tuple and len(original) == len(labels)
            and all(type(row) is tuple and len(row) == 3
                    and type(row[2]) is list and all(type(word) is str for word in row[2])
                    for row in original)
            and tuple(row[0] for row in original) == labels,
            'complete original eleven-call export inventory differs')
    require(original[4] == ('native-contract-producer', None, [producer]),
            'complete original native producer call differs')
    changes = {
        'release-stage-recipes': ('tools.generate_hia_release_stage_recipes', []),
        'source-qualification-phases': ('tools.generate_hia_common_source_phase_plans', ['--source', str(root)]),
        'release-stage-recipes-check': ('tools.generate_hia_release_stage_recipes', ['--check']),
        'source-qualification-phases-check': ('tools.generate_hia_common_source_phase_plans', ['--source', str(root), '--check']),
    }
    selected = []
    for label, module, arguments in original:
        if label in changes:
            require((module, arguments) == changes[label],
                    'complete original publication call differs: ' + label)
            selected.append((label, idempotent.MODULE, ['--module', module, *arguments]))
        else:
            selected.append((label, module, arguments))
    restored = []
    for label, module, arguments in selected:
        if label in changes:
            before, previous_arguments = changes[label]
            require(module == idempotent.MODULE
                    and arguments == ['--module', before, *previous_arguments],
                    'selected publication call inverse differs')
            restored.append((label, before, arguments[2:]))
        else:
            restored.append((label, module, arguments))
    require(tuple(restored) == original,
            'complete original eleven-call export inverse differs')
    return tuple(selected)


def _current_export_calls(original, root, producer):
    """Extend the retained eleven calls at the two explicit compiler binding points."""
    before = _export_calls(original, root, producer)
    result = []
    for row in before:
        result.append(row)
        label = row[0]
        if label in ('release-stage-recipes', 'release-stage-recipes-check'):
            check = label.endswith('-check')
            result.append(('current-compiler-release-bindings' + ('-check' if check else ''),
                           'tools.hia_current_shared_stage_binding',
                           ['--root', str(root)] + ([] if check else ['--write'])))
    require(len(result) == 13 and tuple(result[:2] + result[3:10] + result[11:]) == before,
            'complete current export call planner inverse differs')
    return tuple(result)


def _export_planner(preparation):
    # Select by the independently captured preparation identity, never the
    # submitted receipt length. An explicit current preparation cannot fall back.
    identity = (preparation.PROFILE, preparation.RECORD, preparation.SCHEMA)
    if identity == (PROFILE, 'native_continuation_source_composition', SELECTION_SCHEMA):
        return _current_export_calls
    require(identity == (workspace.PROFILE, workspace.RECORD, workspace.SCHEMA),
            'unknown export call planner preparation profile')
    return _export_calls


def _export_expected_calls_program(raw):
    name = 'tools/export_hia_scalar_workspace_bootstrap.py'
    require(source.pin(raw) == source.pair(PARENTS[name]),
            'complete original export reader differs')
    original = ast.parse(raw)
    nodes = [node for node in original.body if isinstance(node, ast.FunctionDef)
             and node.name == 'expected_calls']
    require(len(nodes) == 1, 'one complete original export call planner required')
    before, after = nodes[0], deepcopy(nodes[0])
    after.body = ast.parse('return _continuation_export_calls(\n'
                          '    _continuation_original_expected_calls(root, producer), root, producer)').body
    selected = encoder._program(raw, [(before, after)])
    functions = [node for node in selected.body if isinstance(node, ast.FunctionDef)
                 and node.name == 'expected_calls']
    return ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[]))


def _select_export_calls(module, raw):
    program = _export_expected_calls_program(raw)
    original = module.expected_calls
    require(type(original) is FunctionType and original.__globals__ is vars(module)
            and original.__name__ == 'expected_calls'
            and original.__defaults__ is None and original.__kwdefaults__ is None
            and original.__closure__ is None,
            'complete original export call planner ownership differs')
    code = compile(raw, module.__file__, 'exec', dont_inherit=True)
    expected = [item for item in code.co_consts if getattr(item, 'co_name', None) == 'expected_calls']
    require(len(expected) == 1
            and workspace.loaded._code_shape(original.__code__) == workspace.loaded._code_shape(expected[0]),
            'loaded complete original export call planner differs')
    require('_continuation_original_expected_calls' not in vars(module)
            and '_continuation_export_calls' not in vars(module),
            'export call planner was already selected')
    module._continuation_original_expected_calls = original
    module._continuation_export_calls = _export_planner(module.preparation)
    exec(compile(program, '<native-continuation-export-calls>',
                 'exec', dont_inherit=True), vars(module))


def _checked_export_function(module, actual, expected, raw):
    """Admit the one derived planner before the retained loaded-code comparison."""
    name = Path(module.__file__).relative_to(ROOT).as_posix()
    if name != 'tools/export_hia_scalar_workspace_bootstrap.py' or expected.co_name != 'expected_calls':
        return actual
    program = _export_expected_calls_program(raw)
    code = compile(program, '<native-continuation-export-calls>', 'exec', dont_inherit=True)
    chosen = [item for item in code.co_consts if getattr(item, 'co_name', None) == 'expected_calls']
    require(len(chosen) == 1 and type(actual) is FunctionType
            and actual is module.expected_calls and actual.__globals__ is vars(module)
            and actual.__name__ == 'expected_calls'
            and actual.__defaults__ is None and actual.__kwdefaults__ is None
            and actual.__closure__ is None
            and workspace.loaded._code_shape(actual.__code__) == workspace.loaded._code_shape(chosen[0])
            and getattr(module, '_continuation_export_calls', None) is _export_planner(module.preparation),
            'complete selected export call planner differs')
    original = getattr(module, '_continuation_original_expected_calls', None)
    require(type(original) is FunctionType and original.__globals__ is vars(module)
            and original.__name__ == 'expected_calls'
            and original.__defaults__ is None and original.__kwdefaults__ is None
            and original.__closure__ is None
            and workspace.loaded._code_shape(original.__code__) == workspace.loaded._code_shape(expected),
            'complete retained export call planner differs')
    return original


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
    _select_export_calls(module, raw)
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
        path=ROOT / SELF, additions={'_leaf_publication_modules': _publication_modules,
                                    '_continuation_checked_export_function': _checked_export_function})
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


def _initial_pins(capture, selected):
    catalogs = {}
    for name in (AUTHORITY, COLD, TABLE):
        value = source.pin(capture.take(name))
        catalogs[name] = (value['bytes'], value['sha256'])
    row = selected['source_relations'][CATALOG]
    require(row['before'] == source.pair(workspace.PINS['catalog']),
            'complete retained catalog author endpoint differs')
    authors = dict(workspace.PINS, catalog=(row['after']['bytes'], row['after']['sha256']))
    row = selected['source_relations'][DEPENDENCIES]
    require(row['before'] == source.pair(workspace.PINS['dependencies']),
            'complete retained dependencies author endpoint differs')
    authors['dependencies'] = (row['after']['bytes'], row['after']['sha256'])
    return catalogs, authors


def preparation():
    capture = _capture()
    selected = relation(capture.take)
    catalog_pins, author_pins = _initial_pins(capture, selected)
    raw = _parent(workspace, capture.take)
    module = encoder._execute(preparation_program(raw, selected), name='tools._scalar_leaf_preparation', path=ROOT / SELF, additions={'_leaf_catalog_pins': _catalog_pins, '_leaf_author_pins': _author_pins, '_leaf_catalogs': _catalogs, '_leaf_authority': _authority, '_leaf_cold_catalog': _cold_catalog, '_leaf_relation_pin': _relation_pin, '_continuation_retained_read': _continuation_retained_read, '_continuation_catalog_pins': catalog_pins, '_continuation_author_pins': author_pins, '_continuation_worker_edits': idempotent.worker_edits, '_continuation_preparation_edits': idempotent.preparation_edits, '_continuation_construction_function': idempotent.construction_function, '_continuation_compiler_graph': compiler.graph, '_continuation_current_ndu_policy': _continuation_current_ndu_policy, '_continuation_current_proof_metadata': _continuation_current_proof_metadata})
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
    for name, previous, replacement in (
        ('CATALOG_PINS', '_leaf_catalog_pins()', '_continuation_catalog_pins'),
        ('PINS', '_leaf_author_pins()', '_continuation_author_pins'),
    ):
        before, after = encoder._assignment(tree, name, replacement)
        require(ast.dump(before.value, include_attributes=False)
                == ast.dump(ast.parse(previous, mode='eval').body, include_attributes=False),
                'complete original factory pin initializer differs: ' + name)
        edits.append((before, after))
    for name, hook in (('WORKER_EDITS', '_continuation_worker_edits'),
                       ('PREPARATION_EDITS', '_continuation_preparation_edits')):
        before, after = encoder._assignment(tree, name, 'None')
        after.value = ast.Call(func=ast.Name(id=hook, ctx=ast.Load()),
                               args=[deepcopy(before.value)], keywords=[])
        edits.append((before, after))
    constructors = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == 'construction_function']
    require(len(constructors) == 1, 'one complete retained construction factory required')
    factories = [node for node in ast.walk(constructors[0]) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                 and node.func.value.id == 'service' and node.func.attr == 'retained_function']
    require(len(factories) == 1, 'one complete retained construction function binding required')
    factory = deepcopy(factories[0])
    factory.func = ast.Name(id='_continuation_construction_function', ctx=ast.Load())
    edits.append((factories[0], factory))
    before_graph = ast.parse("build = common._graph_scope()['graph'](root, entry=entry)").body[0]
    after_graph = ast.parse('build = _continuation_compiler_graph(root, entry=entry)').body[0]
    require(sum(ast.dump(node, include_attributes=False) == ast.dump(before_graph, include_attributes=False)
                for node in ast.walk(tree)) == 1,
            'one complete original compiler graph selection required')
    edits.append((before_graph, after_graph))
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
    require(ast.dump(new.values[at], include_attributes=False)
            == ast.dump(ast.parse('_leaf_relation_pin()', mode='eval').body, include_attributes=False),
            'complete original physical relation record differs')
    new.values[at] = ast.parse('_leaf_relation_pin(self.capture)', mode='eval').body
    require('current_ndu_compiler_profile' not in keys, 'current NDU profile record already exists')
    new.keys.append(ast.Constant('current_ndu_compiler_profile'))
    new.values.append(ast.Constant('current-compiler-v100'))
    require('current_public_proof_profile' not in keys, 'current public proof profile record already exists')
    new.keys.append(ast.Constant('current_public_proof_profile'))
    new.values.append(ast.Constant('current-compiler-public-proof-v101'))
    edits.append((old, new))
    for before, after in (
        ('self.capture.take(constructor.ndu.PACKAGE_POLICY) == policy',
         'self.capture.take(constructor.ndu.PACKAGE_POLICY) == _continuation_current_ndu_policy(policy, self.capture)'),
        ('path = ROOT / constructor.ndu.PACKAGE_POLICY',
         'raw, path = _continuation_current_ndu_policy(raw, capture), ROOT / constructor.ndu.PACKAGE_POLICY'),
        ('self.capture.take(constructor.METADATA) == metadata',
         'self.capture.take(constructor.METADATA) == _continuation_current_proof_metadata(metadata, self.capture)'),
        ('capture.take(constructor.METADATA) == metadata',
         'capture.take(constructor.METADATA) == _continuation_current_proof_metadata(metadata, capture)'),
    ):
        left, right = (ast.parse(value).body[0] for value in (before, after))
        if isinstance(left, ast.Expr):
            left, right = left.value, right.value
        require(sum(ast.dump(node, include_attributes=False) == ast.dump(left, include_attributes=False)
                    for node in ast.walk(tree)) == 1, 'one complete retained NDU comparison or author boundary required')
        edits.append((left, right))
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
    readers = [node for node in tree.body if isinstance(node, ast.FunctionDef)
               and node.name == 'checked_readers']
    require(len(readers) == 1, 'one complete original publication reader check required')
    target = ast.parse('for actual, expected in pairs:\n    pass').body[0].target
    loops = [node for node in ast.walk(readers[0]) if isinstance(node, ast.For)
             and ast.dump(node.target, include_attributes=False)
                 == ast.dump(target, include_attributes=False)
             and isinstance(node.iter, ast.Name) and node.iter.id == 'pairs']
    require(len(loops) == 1, 'one complete original loaded-function comparison required')
    before, after = loops[0], deepcopy(loops[0])
    after.body.insert(0, ast.parse('actual = _continuation_checked_export_function(module, actual, expected, raw)').body[0])
    edits.append((before, after))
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
