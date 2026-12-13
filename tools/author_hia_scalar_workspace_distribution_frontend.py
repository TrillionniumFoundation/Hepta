"""Author the current frontend through exact scalar-workspace source inverses.

The complete original empty-cache author and its five-output comparison remain
mandatory. The two catalog insertions and one release-owner registration are
reversed to their complete final-profile endpoints in private reader scopes.
Physical Git captures always contain current bytes. No native status is granted.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import CodeType, FunctionType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/author_hia_scalar_workspace_distribution_frontend.py'
PARENT = 'tools/author_hia_public_typed_native_distribution_frontend.py'
PARENT_PIN = (3294, '6ec7251e4769add08b9a85c6b89175de41abf61c2eb5ef304ada79e530bcf468')
HISTORY = 'tools/hia_native_final_source_history.py'
HISTORY_PIN = (10508, '499212d2cf6d0f542afa55647777568a4cbec2fb0763345e3054484e256f3977')
PROFILE = 'tools/hia_native_final_source_profile.py'
PROFILE_PIN = (16473, 'd3c5d9fdc5e8c5da995384590fa14a6d96ed0cf2c42c52523d9743f9d2cca196')
CATALOG = 'tools/generate_hia_release_extension_catalog.py'
CATALOG_BEFORE = (13061, '3b7bb533e29e4af932dace029ffdb120be78282537f0b5ecadc56f6905b928c2')
CATALOG_AFTER = (13388, 'b740bbc7431409cf4a4e572cb7a936efe7bbc947a1de4ab51801bb4133a07ca3')
OWNER = 'tools/generate_hia_release_owner.py'
OWNER_BEFORE = (112301, '6b944b4f053383e859811e4a8e1f36f699bdf3eb79c5934a27b65e709394e3c8')
OWNER_AFTER = (112321, '5002ba5fe7e02108ebf3b910ea8244c88a7ca9b9e9657a882c6b645241c671df')
CATALOG_INSERTIONS = (
    b"NATIVE_SCALAR_WORKSPACE_DAGS = (*NATIVE_VALUE_DAGS, 'scalar_workspace')\n"
    b"NATIVE_SCALAR_WORKSPACE_EXTENSIONS = {**NATIVE_VALUE_EXTENSIONS, 'scalar_workspace': 37}\n\n\n",
    b"    if tuple(names) == NATIVE_SCALAR_WORKSPACE_DAGS:\n"
    b"        return BASE_GROUPS, NATIVE_SCALAR_WORKSPACE_EXTENSIONS, 'current-native-scalar-workspace-thirty-seven'\n",
)
OWNER_INSERTIONS = (b", 'scalar_workspace'",)
CHANGES = (
    (PARENT, SELF),
    ('tools/hia_public_typed_source_history.py', HISTORY),
    ('public_typed_owner_source_selection', 'scalar_workspace_owner_source_selection'),
    ('retained_typed_owner', 'retained_final_owner'),
)
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('scalar workspace frontend: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return len(raw), sha256(raw).hexdigest()


def record(value):
    return dict(zip(('bytes', 'sha256'), value))


def _predecessor(raw, before, after, insertions, label):
    require(pin(raw) == after, 'complete current ' + label + ' differs')
    old, removed = raw, []
    for addition in insertions:
        require(old.count(addition) == 1, 'exact ' + label + ' insertion differs')
        at = old.index(addition)
        removed.append((at, addition))
        old = old[:at] + old[at + len(addition):]
    require(pin(old) == before, 'complete retained ' + label + ' differs')
    replay = old
    for at, addition in reversed(removed):
        replay = replay[:at] + addition + replay[at:]
    require(replay == raw, 'complete ' + label + ' forward replay differs')
    return old


def catalog_predecessor(raw):
    return _predecessor(raw, CATALOG_BEFORE, CATALOG_AFTER,
                        CATALOG_INSERTIONS, 'catalog author')


def owner_predecessor(raw):
    return _predecessor(raw, OWNER_BEFORE, OWNER_AFTER,
                        OWNER_INSERTIONS, 'release owner')


def _replace(tree, before, after):
    old = ast.dump(before, include_attributes=False)
    count = 0

    class Replace(ast.NodeTransformer):
        def visit(self, node):
            nonlocal count
            if ast.dump(node, include_attributes=False) == old:
                count += 1
                return ast.copy_location(deepcopy(after), node)
            return super().visit(node)

    result = Replace().visit(tree)
    require(count == 1, 'exact one complete author statement or expression required')
    return result


def _statement(source):
    value = ast.parse(source).body
    require(len(value) == 1, 'one complete source statement required')
    return value[0]


def _constants(tree, changes):
    for before, after in changes:
        tree = _replace(tree, ast.Constant(before), ast.Constant(after))
    return tree


def reader_program(raw):
    require(pin(raw) == PROFILE_PIN, 'complete final source reader differs')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == 'checked_previous']
    require(len(nodes) == 1, 'complete final reader function inventory differs')
    original = ast.Module(body=nodes, type_ignores=[])
    before = ast.parse('(ROOT / name).read_bytes()', mode='eval').body
    after = ast.parse('_retained_reader_source(name)', mode='eval').body
    selected = _replace(deepcopy(original), before, after)
    restored = _replace(deepcopy(selected), after, before)
    require(ast.dump(restored, include_attributes=False)
            == ast.dump(original, include_attributes=False),
            'complete final reader AST inverse differs')
    return ast.fix_missing_locations(selected)


def _checked_functions(module, raw, names):
    # These functions are selected only after the original empty-cache guard.
    from hepta import hia_loaded_source as loaded
    codes = {value.co_name: value for value in
             compile(raw, module.__file__, 'exec', dont_inherit=True).co_consts
             if type(value) is CodeType}
    for name in names:
        value = vars(module).get(name)
        require(type(value) is FunctionType and value.__globals__ is vars(module)
                and name in codes
                and loaded._code_shape(value.__code__) == loaded._code_shape(codes[name]),
                'loaded complete source reader differs: ' + name)


def _selected_history(read_source):
    # No repository import occurs before the retained observer establishes its
    # private empty cache and begins its actual Git/descriptor source capture.
    from tools import hia_native_final_source_history as history
    require(read_source(SELF) == EXECUTED_SOURCE,
            'executing selector differs from current Git capture')
    history_raw, profile_raw = read_source(HISTORY), read_source(PROFILE)
    require(pin(history_raw) == HISTORY_PIN and pin(profile_raw) == PROFILE_PIN
            and history_raw == history.EXECUTED_SOURCE
            and profile_raw == history.current.EXECUTED_SOURCE,
            'complete final history or source profile differs')
    catalog_raw = read_source(CATALOG)
    retained_catalog = catalog_predecessor(catalog_raw)
    owner_predecessor(read_source(OWNER))

    # Every relation data file read by the complete inherited history chain is
    # an actual captured Git input, including the original Worker endpoints.
    for module in (history, history.previous, history.previous.previous,
                   history.previous.previous.history):
        for attribute in ('PROFILE', 'RELATION'):
            name = getattr(module, attribute, None)
            if type(name) is str and name.startswith('tests/fixtures/'):
                expected = getattr(module, attribute + '_PIN')
                require(record(pin(read_source(name))) == expected,
                        'complete captured source relation differs: ' + name)

    _checked_functions(history.current, profile_raw, ('checked_previous',))
    function_names = tuple(node.name for node in ast.parse(history_raw).body
                           if isinstance(node, ast.FunctionDef))
    _checked_functions(history, history_raw, function_names)

    def retained_reader_source(name):
        require(name in history.current.READER_PINS,
                'unregistered complete final reader source')
        actual = read_source(name)
        if name == CATALOG:
            require(actual == catalog_raw, 'captured catalog author changed')
            return retained_catalog
        return actual

    reader_scope = dict(vars(history.current),
                        _retained_reader_source=retained_reader_source)
    exec(compile(reader_program(profile_raw), '<scalar-workspace-final-reader>', 'exec'),
         reader_scope)
    current = SimpleNamespace(**dict(vars(history.current),
                         checked_previous=reader_scope['checked_previous']))
    scope = dict(vars(history), current=current)
    for name in function_names:
        old = getattr(history, name)
        chosen = FunctionType(old.__code__, scope, old.__name__, old.__defaults__, old.__closure__)
        chosen.__kwdefaults__ = old.__kwdefaults__
        scope[name] = chosen
    inherited_owner_inverse = scope['owner_original_predecessor']

    def current_owner_inverse(raw, *, relation=None):
        return inherited_owner_inverse(owner_predecessor(raw), relation=relation)

    scope['owner_original_predecessor'] = current_owner_inverse
    scope['scalar_workspace_source_selection'] = {
        'scope': 'complete-source-inverses-and-identical-inherited-frontend-helpers',
        'catalog_author': {'path': CATALOG, 'before': record(CATALOG_BEFORE),
                           'after': record(CATALOG_AFTER), 'exact_insertions': 2},
        'release_owner': {'path': OWNER, 'before': record(OWNER_BEFORE),
                          'after': record(OWNER_AFTER), 'exact_insertions': 1},
        'retained_history': {'path': HISTORY, **record(HISTORY_PIN)},
        'retained_profile': {'path': PROFILE, **record(PROFILE_PIN)},
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rows_rewritten': False,
        'historical_relation_rows_rewritten': False,
        'original_reader_guards_removed': False,
        'native_executed': False, 'whole_native_distribution_qualified': False,
    }
    return SimpleNamespace(**scope)


def _current_owner_relation(row):
    require(type(row) is dict and row['path'] == OWNER
            and row['after'] == record(OWNER_BEFORE),
            'complete retained final owner endpoint differs')
    return {'before': record(OWNER_BEFORE), 'after': record(OWNER_AFTER)}


def selected_program(raw):
    require(pin(raw) == PARENT_PIN, 'complete original public frontend author differs')
    original = ast.parse(raw)
    selected = _constants(deepcopy(original), CHANGES)
    edits = (
        (_statement('from tools import hia_public_typed_source_history as history'),
         _statement('history = _selected_history(read_source)')),
        (_statement("row = selected['relations'][history.OWNER]"),
         _statement("row = _current_owner_relation(selected['relations'][history.OWNER])")),
        (_statement('return generated, layout'),
         _statement('return generated, dict(layout, scalar_workspace_frontend_source_selection=history.scalar_workspace_source_selection)')),
    )
    for before, after in edits:
        selected = _replace(selected, before, after)
    outputs = [node for node in ast.walk(selected)
               if isinstance(node, ast.FunctionDef) and node.name == 'output']
    require(len(outputs) == 1, 'one complete original output callback required')
    guard = _statement('if read_source(_PARENT_PATH) != _PARENT_SOURCE:\n'
                       '    raise ValueError("complete public author differs from Git capture")')
    outputs[0].body.insert(1, guard)
    restored = deepcopy(selected)
    output = [node for node in ast.walk(restored)
              if isinstance(node, ast.FunctionDef) and node.name == 'output'][0]
    require(ast.dump(output.body[1], include_attributes=False)
            == ast.dump(guard, include_attributes=False), 'complete parent capture guard differs')
    del output.body[1]
    for before, after in reversed(edits):
        restored = _replace(restored, after, before)
    restored = _constants(restored, tuple((after, before) for before, after in reversed(CHANGES)))
    require(ast.dump(restored, include_attributes=False)
            == ast.dump(original, include_attributes=False),
            'complete original frontend author AST inverse differs')
    return ast.fix_missing_locations(selected)


def main():
    raw = (ROOT / PARENT).read_bytes()
    namespace = {'__name__': 'tools._scalar_workspace_retained_frontend_author',
        '__file__': str(ROOT / SELF), '__package__': 'tools',
        '_PARENT_PATH': PARENT, '_PARENT_SOURCE': raw,
        '_selected_history': _selected_history,
        '_current_owner_relation': _current_owner_relation}
    exec(compile(selected_program(raw), '<scalar-workspace-complete-frontend-author>', 'exec'),
         namespace)
    return namespace['main']()


if __name__ == '__main__':
    main()
