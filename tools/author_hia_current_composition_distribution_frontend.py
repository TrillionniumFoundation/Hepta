"""Normal current frontend author with two explicit full-source comparisons.

The actual distribution profile guards and release-entry PPID behavior remain
unchanged. Retained source bytes serve only the existing inherited helper and
history comparisons. The original empty-cache author, physical Git capture and
complete five-output comparison run in full; no native HIA product is executed.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/author_hia_current_composition_distribution_frontend.py'
PARENT = 'tools/author_hia_scalar_workspace_distribution_frontend.py'
TYPED = 'tools/author_hia_typed_native_distribution_frontend.py'
CANONICAL = 'tools/hia_current_composition_canonical_profile.py'
TEST = 'tests/test_hia_current_composition_canonical_profile.py'
PROFILE = 'native-current-composition-1913-v1'
PARENT_PIN = (12864, '1a519da32080f830ea516da6e0a0bafd201bca165c39245e623f2e219f1b167c')
TYPED_PIN = (7162, 'a97addeaceefcb7e33049bf9e0d84719b9bc41c2ba8598554024affa28a448cb')
CANONICAL_PIN = (38856, '07a9e7c4568e1862cbd24232e31321fe7280f13bddbf66b34e3d21b2f7d1616f')
DISTRIBUTION = 'tools/build_hia_native_distribution.py'
DISTRIBUTION_BEFORE = (51201, 'da2bb4145aeecd99657edd251a6db5bfe8a3be2c880bce68d0651951d1408174')
DISTRIBUTION_AFTER = (52049, '2e4825accca03e0be860b11183e367778d46908142f36898ccf23a7f0149daef')
RELEASE_ENTRY = 'tools/generate_hia_release_build_entry.py'
RELEASE_ENTRY_BEFORE = (50407, '206caa6e902629c97e191ea9a76f8b65e5331b47c84971f6d7065c55fba32622')
RELEASE_ENTRY_AFTER = (50407, 'be9ced0725cf17695a3ceb9255090340eb4e353133693d764af61847a5c5196a')
JSON_HELPERS_PIN = (10269, '5ad27b041dc079ddf10fbcbee4c3022ec226cfe9db17743f9b8495a6c7211621')
DISTRIBUTION_GUARD = (
    b'    from hepta import hia_agent_contract_profile as contract_profile\n'
    b'    if Path(contract_profile.__file__).resolve(strict=True).parents[1] != ROOT:\n'
    b'        raise ValueError("native construction profile must belong to the selected source")\n'
    b'    if contract_profile.installed_contract_profile() != contract_profile.NATIVE_C703:\n'
    b'        raise ValueError("native default construction requires the fixed native-c703-v1 profile")\n'
)
DISTRIBUTION_HEADERS = (
    b'def prepare_metadata(metadata_directory):\n',
    b'def _invoke_distribution(output, *, cold_directory=None, cold_only=False):\n'
    b'    """Call one native owner and read its result without implementing its stages."""\n',
)
RELEASE_ENTRY_OLD = b'    if phase == 2:\n        if r < 2 or r > 2147483647:\n'
RELEASE_ENTRY_NEW = b'    if phase == 2:\n        if r < 1 or r > 2147483647:\n'
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('current composition frontend: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source required')
    return len(raw), sha256(raw).hexdigest()


def record(value):
    return dict(zip(('bytes', 'sha256'), value))


def distribution_predecessor(raw):
    require(pin(raw) == DISTRIBUTION_AFTER, 'complete current distribution reader differs')
    old = raw
    for header in DISTRIBUTION_HEADERS:
        selected = header + DISTRIBUTION_GUARD
        require(old.count(selected) == 1, 'named current distribution guard differs')
        old = old.replace(selected, header, 1)
    require(pin(old) == DISTRIBUTION_BEFORE, 'complete retained distribution reader differs')
    replay = old
    for header in DISTRIBUTION_HEADERS:
        require(replay.count(header) == 1, 'named retained distribution function differs')
        replay = replay.replace(header, header + DISTRIBUTION_GUARD, 1)
    require(replay == raw, 'complete distribution forward replay differs')
    return old


def release_entry_predecessor(raw):
    require(pin(raw) == RELEASE_ENTRY_AFTER, 'complete current release-entry author differs')
    require(raw.count(RELEASE_ENTRY_NEW) == 1, 'exact current PPID source differs')
    old = raw.replace(RELEASE_ENTRY_NEW, RELEASE_ENTRY_OLD, 1)
    require(pin(old) == RELEASE_ENTRY_BEFORE and old.count(RELEASE_ENTRY_OLD) == 1,
            'complete retained release-entry author differs')
    require(old.replace(RELEASE_ENTRY_OLD, RELEASE_ENTRY_NEW, 1) == raw,
            'complete release-entry forward replay differs')
    return old


def _shape(node):
    return ast.dump(node, include_attributes=False)


def _one(tree, name):
    found = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name]
    require(len(found) == 1, 'one complete named function required: ' + name)
    return found[0]


def _replace(tree, before, after):
    expected = _shape(before)
    count = 0
    class Replace(ast.NodeTransformer):
        def visit(self, node):
            nonlocal count
            if _shape(node) == expected:
                count += 1
                return ast.copy_location(deepcopy(after), node)
            return super().visit(node)
    value = Replace().visit(tree)
    require(count == 1, 'one complete exact source node required')
    return value


def _program(raw, expected, edits):
    require(pin(raw) == expected, 'complete retained author source differs')
    original = ast.parse(raw)
    chosen = deepcopy(original)
    for before, after in edits:
        chosen = _replace(chosen, before, after)
    restored = deepcopy(chosen)
    for before, after in reversed(edits):
        restored = _replace(restored, after, before)
    require(_shape(restored) == _shape(original), 'complete original author AST inverse differs')
    return ast.fix_missing_locations(chosen)


def typed_entry_program(raw):
    require(pin(raw) == TYPED_PIN, 'complete original typed author differs')
    tree = ast.parse(raw)
    old = _one(tree, 'selected_entry')
    new = deepcopy(old)
    assignment = ast.parse('retained[OWNER] = owner_predecessor(inputs[OWNER])').body[0]
    matches = [i for i, n in enumerate(new.body) if _shape(n) == _shape(assignment)]
    require(len(matches) == 1, 'exact retained owner comparison required')
    addition = ast.parse(
        'retained[_CURRENT_RELEASE_ENTRY] = _current_release_entry_predecessor(inputs[_CURRENT_RELEASE_ENTRY])\n'
        'old_json = entry._json_helpers(retained[_CURRENT_RELEASE_ENTRY].decode("utf-8")).encode("utf-8")\n'
        'new_json = entry._json_helpers(inputs[_CURRENT_RELEASE_ENTRY].decode("utf-8")).encode("utf-8")\n'
        'need(old_json == new_json and pin(new_json) == _CURRENT_JSON_HELPERS_PIN,\n'
        '     "complete inherited frontend JSON helpers changed")\n').body
    index = matches[0] + 1
    new.body[index:index] = addition
    chosen = _program(raw, TYPED_PIN, [(old, new)])
    return ast.fix_missing_locations(ast.Module(body=[_one(chosen, 'selected_entry')], type_ignores=[]))


def _load_typed(namespace, raw, filename):
    require(type(namespace) is dict and filename == str(ROOT / TYPED),
            'private typed author namespace or path differs')
    tree = typed_entry_program(raw)
    # This is the original complete standard-library-only module load. The
    # single private function is replaced afterwards, before the old main runs.
    exec(compile(ast.parse(raw), filename, 'exec', dont_inherit=True, optimize=0), namespace)
    namespace.update(_CURRENT_RELEASE_ENTRY=RELEASE_ENTRY,
                     _CURRENT_JSON_HELPERS_PIN=JSON_HELPERS_PIN,
                     _current_release_entry_predecessor=release_entry_predecessor)
    exec(compile(tree, filename, 'exec', dont_inherit=True, optimize=0), namespace)


def _reader_input(name, actual):
    # The original callback has already read actual current bytes through the
    # original descriptor/Git capture. Only this one historical comparison is
    # projected; the loaded distribution consumer remains untouched.
    return distribution_predecessor(actual) if name == DISTRIBUTION else actual


def _scope():
    return {'profile': PROFILE, 'current_author': {'path': SELF, **record(pin(EXECUTED_SOURCE))},
            'distribution': {'path': DISTRIBUTION, 'before': record(DISTRIBUTION_BEFORE),
                             'after': record(DISTRIBUTION_AFTER), 'named_guards': 2},
            'release_entry': {'path': RELEASE_ENTRY, 'before': record(RELEASE_ENTRY_BEFORE),
                              'after': record(RELEASE_ENTRY_AFTER), 'changed_bytes': 1},
            'complete_inherited_json_helpers': record(JSON_HELPERS_PIN),
            'complete_inverse_and_forward_replay_verified': True,
            'actual_consumer_profile_guards_changed': False,
            'actual_release_entry_ppid_changed': False,
            'physical_capture_rows_rewritten': False,
            'native_executed': False, 'whole_native_distribution_qualified': False}


def _admit_current(read_source):
    # This hook executes inside the original fresh-cache author, before any
    # historical module is imported. Every actual file enters its real capture.
    require(Path(__file__).resolve(strict=True) == ROOT / SELF
            and read_source(SELF) == EXECUTED_SOURCE,
            'executing current author differs from Git capture')
    for name, expected in ((PARENT, PARENT_PIN), (TYPED, TYPED_PIN), (CANONICAL, CANONICAL_PIN),
                           (DISTRIBUTION, DISTRIBUTION_AFTER), (RELEASE_ENTRY, RELEASE_ENTRY_AFTER)):
        require(pin(read_source(name)) == expected, 'complete current input differs: ' + name)
    read_source(TEST)
    declaration = ast.parse(read_source('tools/hia_selfhost_contract.py'))
    rows = [n for n in declaration.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'SOURCE_FILES' for t in n.targets)]
    require(len(rows) == 1 and sum(isinstance(n, ast.Constant) and n.value == SELF
                                  for n in ast.walk(rows[0].value)) == 1,
            'current author must be explicitly registered once')
    require(read_source('MANIFEST.in').decode().splitlines().count('include ' + SELF) == 1,
            'current author package declaration differs')
    from tools import hia_current_composition_canonical_profile as current
    require(read_source(CANONICAL) == current.EXECUTED_SOURCE,
            'loaded current profile differs from physical capture')
    current._loaded_functions(current, current.EXECUTED_SOURCE)
    current._loaded_functions(current._ExecutionNamespace(globals()), EXECUTED_SOURCE)
    current._native_profile(read_source)
    require(pin(read_source(current.AUTHORITY)) == current.AUTHORITY_PIN,
            'actual current 1913 authority differs')


def frontend_program(raw):
    require(pin(raw) == PARENT_PIN, 'complete scalar-workspace author differs')
    original = ast.parse(raw)
    edits = []
    old = _one(original, '_selected_history')
    new = deepcopy(old)
    new.body.insert(0, ast.parse('_current_frontend_admit(read_source)').body[0])
    reader = _one(new, 'retained_reader_source')
    require(_shape(reader.body[-1]) == _shape(ast.parse('return actual').body[0]),
            'complete original retained reader tail differs')
    reader.body[-1] = ast.parse('return _current_reader_input(name, actual)').body[0]
    dictionaries = [n.value for n in new.body if isinstance(n, ast.Assign)
                    and _shape(n.targets[0]) == _shape(ast.parse("scope['scalar_workspace_source_selection'] = None").body[0].targets[0])]
    require(len(dictionaries) == 1 and isinstance(dictionaries[0], ast.Dict),
            'original source-selection evidence differs')
    dictionaries[0].keys.append(ast.Constant('current_composition_frontend_source_selection'))
    dictionaries[0].values.append(ast.parse('_current_frontend_scope()', mode='eval').body)
    edits.append((old, new))

    old = _one(original, 'selected_program')
    new = deepcopy(old)
    values = [n.value for n in new.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'edits' for t in n.targets)]
    require(len(values) == 1 and isinstance(values[0], ast.Tuple) and len(values[0].elts) == 3,
            'complete retained public-author edit inventory differs')
    values[0].elts.append(ast.parse(
        "(_statement(\"exec(compile(ast.parse(raw), str(ROOT / PREVIOUS), 'exec'), old)\"),"
        " _statement(\"_current_load_typed(old, raw, str(ROOT / PREVIOUS))\"))", mode='eval').body)
    edits.append((old, new))

    old = _one(original, 'main')
    new = deepcopy(old)
    namespace = [n.value for n in new.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'namespace' for t in n.targets)]
    require(len(namespace) == 1 and isinstance(namespace[0], ast.Dict),
            'complete original author execution namespace differs')
    namespace[0].keys.append(ast.Constant('_current_load_typed'))
    namespace[0].values.append(ast.Name(id='_current_load_typed', ctx=ast.Load()))
    edits.append((old, new))
    return _program(raw, PARENT_PIN, edits)


def main():
    arguments = sys.argv[1:]
    require(arguments.count('--source-profile') == 1, 'one explicit current profile required')
    index = arguments.index('--source-profile')
    require(index + 1 < len(arguments) and arguments[index + 1] == PROFILE,
            'unknown explicit current frontend profile')
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
            'isolated Python -I -B with assertions required')
    raw = (ROOT / PARENT).read_bytes()
    tree = frontend_program(raw)
    namespace = {'__name__': 'tools._current_composition_retained_frontend_author',
                 '__package__': 'tools', '__file__': str(ROOT / PARENT),
                 '_current_frontend_admit': _admit_current,
                 '_current_reader_input': _reader_input,
                 '_current_frontend_scope': _scope,
                 '_current_load_typed': _load_typed}
    exec(compile(tree, str(ROOT / PARENT), 'exec', dont_inherit=True, optimize=0), namespace)
    previous_argv = sys.argv
    try:
        sys.argv = [previous_argv[0], *arguments[:index], *arguments[index + 2:]]
        return namespace['main']()
    finally:
        sys.argv = previous_argv


if __name__ == '__main__':
    main()
