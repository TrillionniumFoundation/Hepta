"""Exact current compiler source relation; no historical pass is transferred.

The four reviewed call targets use the already present u32 word reader.  Both
complete source endpoints are fixed.  The old borrowed-u64 profile remains an
unchanged predecessor, and current native construction is a separate record.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from types import CodeType, FunctionType, ModuleType

from tools import hia_borrowed_u64_cold_profile as borrowed
from tools import hia_common_operator_successor as common
from tools import hia_native_encoder_source_successor as identity
from tools import generate_hia_cold_source_phase_plans as phases

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_compiler_source_successor.py'
SOURCE = 'examples/hia_bootstrap/selfhost.hepta'
PREVIOUS_HEAD = 'ad80d119f23ee2b2397df896daadff71a930fe84'
CURRENT_HEAD = 'f98c98e9109b7bed4b8896c2972ed51059d10085'
PREVIOUS_SOURCE = {'bytes': 475486, 'sha256': 'd128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b'}
CURRENT_SOURCE = {'bytes': 475486, 'sha256': '0970f0d5fecf96f0e8fd206ff269202705760fcd8a484cde2776527b19435df2'}
PREVIOUS_COMPILER = {'bytes': 646696, 'sha256': 'cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03'}
CURRENT_COMPILER = {'bytes': 646696, 'sha256': '6a36d0579215aa5be10caa52c1de632589e5a25003d7ac58dea6936b60d8c2d3'}
CALL_TARGET_OFFSETS = (400860, 400905, 402370, 402829)
PROFILE = 'word32-current-compiler-source-v1'
FIXTURE = 'tests/fixtures/hia_current_compiler_source_successor_v1.json'
PROFILE_PIN = {'bytes': 49492, 'sha256': 'db47b61c44734afa4fe793d26c68730842af18611d9c7a103354ba8b2ab84384'}
CONSTRUCTION = 'docs/HIA_CURRENT_RELEASE_TOOLCHAIN_CONSTRUCTION_V1.json'
READER_PINS = {
    'tools/hia_borrowed_u64_cold_profile.py': (17233, '51a87b38247b76b2ce940a1fa481b68645107193e8ca7ed199fe5077dc7b3eba'),
    'tools/hia_borrowed_u64_operator_profile.py': (2596, '4af43e56be5d86a8188653e840bc52bd01ffcfba7b0748e2e928b35f3380385d'),
    'tools/hia_common_operator_successor.py': (7847, 'f724e20023fb7105399c1c1679e144f2158de3d57aa10c7c137f68da99efa7fd'),
    'tools/hia_front_word_c2_service_profile.py': (5679, '5fe851e4d62c8821f4310f7c21edaa7a31ef4e9291108130c0f89acbb4780093'),
    'tools/hia_front_word_c2_profile.py': (11270, 'ea06cb90918e7301f126a71a5cbadf5633994060b59258d58a5a374780fd71ee'),
    'tools/hia_c2_source_history.py': (17422, 'f6bd20bbe7d1799dc927338d044976857cf9204f19d5ef5def0319c703b3b130'),
    'tools/generate_hia_cold_source_phase_plans.py': (10943, 'cf76f32c37123edbff9bea88040448cd7627a32164c0d320eb698d33a652243c'),
}
IDENTITY_PIN = (19951, 'd60e58a9cc5ee67a142de9a15efce629dc5b196e0011efe3ccd8888c63a6d514')
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('current compiler source: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def source_predecessor(raw):
    """Recover every byte of the fixed old source, from the exact current one."""
    require(pin(raw) == CURRENT_SOURCE, 'unreviewed complete current compiler source')
    restored = bytearray(raw)
    for offset in CALL_TARGET_OFFSETS:
        require(raw[offset - 2:offset + 2] == b'f39"', 'reviewed u32 call target differs')
        restored[offset] = ord('7')
    previous = bytes(restored)
    require(pin(previous) == PREVIOUS_SOURCE, 'complete compiler source inverse differs')
    replay = bytearray(previous)
    for offset in CALL_TARGET_OFFSETS:
        require(previous[offset - 2:offset + 2] == b'f37"', 'original u64 call target differs')
        replay[offset] = ord('9')
    require(bytes(replay) == raw, 'complete compiler source forward replay differs')
    return previous


def checked_current_source(raw):
    source_predecessor(raw)
    return raw


def template(raw):
    require(type(raw) is bytes, 'complete reader bytes required')
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one current compiler source profile binding required')
    return result


def _canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def _unique(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, 'duplicate source binding field')
        result[name] = value
    return result


def _shape(code):
    fields = ('co_argcount', 'co_posonlyargcount', 'co_kwonlyargcount', 'co_nlocals',
              'co_stacksize', 'co_flags', 'co_code', 'co_names', 'co_varnames',
              'co_freevars', 'co_cellvars', 'co_name', 'co_qualname', 'co_filename',
              'co_firstlineno', 'co_linetable', 'co_exceptiontable')
    def constant(value):
        if type(value) is CodeType:
            return ('code', _shape(value))
        if type(value) in (tuple, frozenset):
            converted = [constant(item) for item in value]
            return (type(value).__name__, tuple(converted) if type(value) is tuple else frozenset(converted))
        return (type(value), value)
    return tuple(getattr(code, name) for name in fields), tuple(constant(v) for v in code.co_consts)


def _module_name(name):
    require(type(name) is str and name.endswith('.py') and not name.startswith('/')
            and all(part not in ('', '.', '..') for part in name.split('/')),
            'normalized source module path required')
    return name[:-3].replace('/', '.').removesuffix('.__init__')


def _verify_module(module, raw):
    """Compare actual definitions, defaults, literal guards and import objects."""
    require(type(module) is ModuleType and sys.modules.get(module.__name__) is module,
            'original executing module object differs')
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(path == ROOT / name and _module_name(name) == module.__name__,
            'loaded source module location differs')
    tree = ast.parse(raw)
    code = compile(raw, str(path), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
    namespace = vars(module)
    require(namespace.get('ROOT', ROOT) == ROOT, 'original module source root differs: ' + name)

    def expected(pool, node):
        first_line = min([node.lineno, *(item.lineno for item in node.decorator_list)])
        rows = [item for item in pool if type(item) is CodeType
                and item.co_name == node.name and item.co_firstlineno == first_line]
        require(len(rows) == 1, 'complete original function code inventory differs: ' + name + ':' + node.name)
        return rows[0]

    def function(actual, node, pool, owner=None):
        decorators = [ast.unparse(item) for item in node.decorator_list]
        if decorators == ['property']:
            require(type(actual) is property, 'original property descriptor differs')
            actual = actual.fget
        elif decorators == [node.name + '.setter']:
            require(type(actual) is property, 'original property setter descriptor differs')
            actual = actual.fset
        elif decorators in (['staticmethod'], ['classmethod']):
            require(type(actual) is (staticmethod if decorators == ['staticmethod'] else classmethod),
                    'original method descriptor differs')
            actual = actual.__func__
        elif owner is not None and not decorators and node.name in ('__new__', '__init_subclass__', '__class_getitem__'):
            # Python applies these descriptors while constructing a class,
            # even when the original definition has no explicit decorator.
            descriptor = staticmethod if node.name == '__new__' else classmethod
            require(type(actual) is descriptor, 'original implicit method descriptor differs')
            actual = actual.__func__
        elif decorators == ['contextmanager']:
            wrapped = getattr(actual, '__wrapped__', None)
            require(type(actual) is FunctionType and actual.__closure__ is not None
                    and len(actual.__closure__) == 1 and actual.__closure__[0].cell_contents is wrapped
                    and _shape(actual.__code__) == _shape(contextmanager(lambda: None).__code__),
                    'complete original contextmanager wrapper differs')
            actual = wrapped
        elif decorators == ['lru_cache(maxsize=3)']:
            reference = lru_cache(maxsize=3)(lambda: None)
            require(type(actual) is type(reference) and actual.cache_parameters() == reference.cache_parameters(),
                    'original cache wrapper differs')
            actual = actual.__wrapped__
        else:
            require(not decorators, 'unreviewed original function decorator')
        wanted = expected(pool, node)
        require(type(actual) is FunctionType and actual.__globals__ is namespace
                and _shape(actual.__code__) == _shape(wanted),
                'loaded complete original function differs: ' + name + ':' + node.name)
        defaults = tuple(eval(compile(ast.Expression(item), str(path), 'eval'), namespace)
                         for item in node.args.defaults)
        keyword = {arg.arg: eval(compile(ast.Expression(value), str(path), 'eval'), namespace)
                   for arg, value in zip(node.args.kwonlyargs, node.args.kw_defaults, strict=True) if value is not None}
        require(actual.__defaults__ == (defaults or None) and actual.__kwdefaults__ == (keyword or None),
                'loaded original default arguments differ: ' + name + ':' + node.name)
        if wanted.co_freevars:
            require(wanted.co_freevars == ('__class__',) and actual.__closure__ is not None
                    and len(actual.__closure__) == 1 and actual.__closure__[0].cell_contents is owner,
                    'loaded original method class binding differs')
        else:
            require(actual.__closure__ is None, 'unexpected original function closure')

    # A few original modules explicitly retain an old body under a named
    # reference before rebinding the public name to a native adapter. Follow
    # exactly those source-level aliases and verify both complete bodies.
    functions = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions[node.name] = node
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if isinstance(node.value, ast.Name) and node.value.id in functions:
                        functions[target.id] = functions[node.value.id]
                    elif target.id in functions:
                        del functions[target.id]
    for alias, node in functions.items():
        function(namespace.get(alias), node, code.co_consts)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            cls = namespace.get(node.name)
            require(type(cls) is type and cls.__module__ == module.__name__,
                    'loaded complete original class differs: ' + name + ':' + node.name)
            class_code = expected(code.co_consts, node)
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    function(vars(cls).get(item.name), item, class_code.co_consts, cls)
        elif isinstance(node, ast.Assign):
            try:
                literal = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if name == 'hepta/hia_loaded_source.py' and target.id in ('_MODULES', '_TAINTED', '_VERIFIED'):
                        # These three owned registration sets intentionally grow
                        # during the module's original registration protocol.
                        # Its actual checker bodies and imports are still fixed.
                        continue
                    value = literal
                    selected = dict(namespace)
                    selected[target.id] = value
                    for later in tree.body:
                        if later.lineno <= node.lineno:
                            continue
                        writes = any(isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)
                                     and item.id == target.id for item in ast.walk(later))
                        if writes and isinstance(later, (ast.Assign, ast.AugAssign, ast.For)):
                            # Original source composition (for example the
                            # chain emitter's named byte fragments) runs only
                            # in a separate data namespace.
                            replay = ast.Module(body=[later], type_ignores=[])
                            exec(compile(replay, str(path), 'exec', dont_inherit=True), selected)
                    require(namespace.get(target.id) == selected[target.id],
                            'original literal guard binding differs: ' + name + ':' + target.id)

    candidates = {}
    def imports(nodes):
        for node in nodes:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    target = alias.asname or alias.name.split('.')[0]
                    imported = importlib.import_module(alias.name if alias.asname else target)
                    candidates.setdefault(target, []).append(imported)
            elif isinstance(node, ast.ImportFrom) and node.module != '__future__':
                package = module.__package__
                origin = importlib.import_module('.' * node.level + (node.module or ''), package=package)
                for alias in node.names:
                    require(alias.name != '*', 'unreviewed wildcard source import')
                    expected_value = getattr(origin, alias.name, None)
                    if expected_value is None and hasattr(origin, '__path__'):
                        expected_value = importlib.import_module(origin.__name__ + '.' + alias.name)
                    candidates.setdefault(alias.asname or alias.name, []).append(expected_value)
            elif isinstance(node, (ast.If, ast.Try)):
                imports(node.body)
                imports(node.orelse)
                if isinstance(node, ast.Try):
                    for handler in node.handlers:
                        imports(handler.body)
                    imports(node.finalbody)
    imports(tree.body)
    for key, choices in candidates.items():
        if key in namespace and key not in functions:
            require(any(namespace[key] is item for item in choices),
                    'original imported binding differs: ' + name + ':' + key)


def _read(path):
    path = Path(path)
    before = path.lstat()
    witness = lambda row: (row.st_dev, row.st_ino, row.st_mode, row.st_nlink,
                           row.st_size, row.st_mtime_ns, row.st_ctime_ns)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not path.is_symlink(),
            'ordinary single-link source file required: ' + str(path))
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    try:
        require(witness(os.fstat(fd)) == witness(before), 'source changed at descriptor admission')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read()
        require(witness(os.fstat(fd)) == witness(before) == witness(path.lstat())
                and len(raw) == before.st_size, 'source changed during descriptor capture')
        return raw, witness(before)
    finally:
        os.close(fd)


def _original_readers():
    result = {}
    for name, expected in READER_PINS.items():
        raw = _read(ROOT / name)[0]
        require((len(raw), sha256(raw).hexdigest()) == expected,
                'complete retained reader differs: ' + name)
        module = importlib.import_module(_module_name(name))
        _verify_module(module, raw)
        result[name] = raw
    raw = _read(ROOT / 'tools/hia_native_encoder_source_successor.py')[0]
    require((len(raw), sha256(raw).hexdigest()) == IDENTITY_PIN, 'original loaded-source reader differs')
    _verify_module(identity, raw)
    return result


def selected_program(raw):
    require(pin(raw) == dict(zip(('bytes', 'sha256'), READER_PINS['tools/hia_borrowed_u64_cold_profile.py'])),
            'complete original compiler profile required')
    original = ast.parse(raw)
    selected = deepcopy(original)
    before = ast.parse('require(pin(source) == COMPILER, "complete u64 compiler source differs")').body[0]
    after = ast.parse('_checked_current_compiler_source(source)').body[0]
    def replace(tree, old, new):
        count = 0
        for parent in ast.walk(tree):
            for _, value in ast.iter_fields(parent):
                if type(value) is list:
                    for index, node in enumerate(value):
                        if isinstance(node, ast.stmt) and ast.dump(node, include_attributes=False) == ast.dump(old, include_attributes=False):
                            value[index] = deepcopy(new)
                            count += 1
        require(count == 1, 'one complete original compiler source check required')
    replace(selected, before, after)
    restored = deepcopy(selected)
    replace(restored, after, before)
    require(ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
            'complete original compiler profile AST inverse differs')
    return ast.fix_missing_locations(selected)


def _selected_scope():
    originals = _original_readers()
    raw = originals['tools/hia_borrowed_u64_cold_profile.py']
    scope = {'__file__': borrowed.__file__, '__package__': 'tools',
             '__name__': '_hia_current_compiler_source_profile'}
    exec(compile(selected_program(raw), borrowed.__file__, 'exec', dont_inherit=True), scope)
    scope['metadata_predecessor'] = common.metadata_predecessor
    scope['_checked_current_compiler_source'] = checked_current_source
    require(scope['COMPILER'] == borrowed.COMPILER
            and scope['CURRENT_PROFILE'] == borrowed.CURRENT_PROFILE,
            'historical compiler/source profile constants changed')
    return scope


def _profile(root):
    require(Path(root).absolute() == ROOT == Path(root).resolve(strict=True),
            'current compiler reader requires its executing physical checkout')
    own = _read(ROOT / SELF)[0]
    require(own == EXECUTED_SOURCE, 'current compiler reader changed after import')
    _verify_module(sys.modules[__name__], own)
    require(PROFILE_PIN is not None, 'current compiler profile has not been frozen')
    raw = _read(ROOT / FIXTURE)[0]
    require(pin(raw) == PROFILE_PIN, 'complete current compiler profile differs')
    profile = json.loads(raw, object_pairs_hook=_unique)
    require(_canonical(profile) == raw and profile['schema'] == 'hepta.hia.current-compiler-source-successor.v1'
            and profile['profile'] == PROFILE and profile['reader_template'] == pin(template(own))
            and profile['previous_source'] == PREVIOUS_SOURCE and profile['current_source'] == CURRENT_SOURCE
            and profile['previous_compiler'] == PREVIOUS_COMPILER and profile['current_compiler'] == CURRENT_COMPILER
            and profile['call_target_offsets'] == list(CALL_TARGET_OFFSETS)
            and profile['retained_readers'] == {name: dict(zip(('bytes', 'sha256'), value)) for name, value in READER_PINS.items()}
            and all(profile['qualification'][name] is False for name in (
                'historical_qualification_transferred', 'whole_cold_qualified',
                'whole_native_delivery_qualified', 'whole_program_retirement')),
            'complete current compiler source profile or scope differs')
    return profile


class Capture:
    """Hold current physical bytes independently of any predecessor data view."""
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.profile = _profile(root)
        names = sorted(set(self.profile['physical_input_paths']) | set(self.profile['execution_inputs'])
                       | {SELF, FIXTURE, CONSTRUCTION})
        self.rows = {name: _read(self.root / name) for name in names}
        self.modules = {}
        for name, expected in self.profile['execution_inputs'].items():
            require(pin(self.rows[name][0]) == expected, 'complete original execution input differs: ' + name)
            module = importlib.import_module(_module_name(name))
            _verify_module(module, self.rows[name][0])
            self.modules[name] = module
        for name, expected in self.profile['fixed_inputs'].items():
            require(pin(self.rows[name][0]) == expected, 'complete current compiler input differs: ' + name)
        require(self.rows[SELF][0] == EXECUTED_SOURCE and pin(self.rows[FIXTURE][0]) == PROFILE_PIN,
                'current compiler reader/profile changed during capture')
        source_predecessor(self.rows[SOURCE][0])

    def verify(self):
        for name, before in self.rows.items():
            require(_read(self.root / name) == before, 'current source capture changed: ' + name)
        for name, module in self.modules.items():
            _verify_module(module, self.rows[name][0])
        require(self.rows[SELF][0] == EXECUTED_SOURCE and _profile(self.root) == self.profile,
                'current compiler selection changed during operation')

    def record(self):
        return {'profile': PROFILE, 'profile_sha256': PROFILE_PIN['sha256'],
                'inputs': {name: pin(row[0]) for name, row in self.rows.items()},
                'loaded_execution_inputs': sorted(self.modules),
                'retained_readers': len(READER_PINS),
                'source_inverse_verified': True, 'physical_capture_rewritten': False,
                'whole_cold_qualified': False, 'whole_native_delivery_qualified': False}


def checked_sources(root=ROOT):
    capture = Capture(root)
    try:
        catalog = _selected_scope()['checked_sources'](root)
        require(len(catalog) == 60 and sum(row['node_count'] for row in catalog) == 479890,
                'complete original sixty-phase qualification topology differs')
        return catalog
    finally:
        capture.verify()


def checked_generations(root=ROOT):
    profile = _profile(root)
    raw = _read(Path(root) / CONSTRUCTION)[0]
    require(pin(raw) == profile['construction'], 'complete current component construction record differs')
    report = json.loads(raw, object_pairs_hook=_unique)
    require(report['schema'] == 'hepta.hia.current-release-toolchain-construction.v1'
            and report['passed'] is True and report['source_inputs_unchanged'] is True
            and report['source_pins'][SOURCE] == CURRENT_SOURCE
            and report['generations'] == [dict(label=label, **CURRENT_COMPILER) for label in ('B1', 'B2', 'B3')]
            and report['previous_complete_toolchain_reproduced'] is True
            and report['two_complete_current_constructions_identical'] is True
            and len(report['abi_calls']) == 13 and len(report['native_calls']) == 45
            and all(report[name] is False for name in (
                'whole_cold_qualified', 'whole_release_qualified',
                'whole_native_delivery_qualified', 'whole_program_retirement',
                'ordinary_cold_admission_called_or_replaced')),
            'current native component record scope or generations differ')
    checked_current_source(_read(Path(root) / SOURCE)[0])
    return {'schema': 'hepta.hia.current-compiler-generations-binding.v1',
            'source': dict(CURRENT_SOURCE), 'compiler': dict(CURRENT_COMPILER),
            'construction': {'path': CONSTRUCTION, **profile['construction']},
            'generations': report['generations'], 'historical_qualification_reused': False,
            'full_cold_qualification': False, 'whole_program_retirement': False}


def graph(root=ROOT, *, entry=True):
    capture = Capture(root)
    try:
        build = _selected_scope()['graph'](root, entry=entry)
        require(len(build.stages) == 7 and all(len(stage.bindings) <= 64 for stage in build.stages),
                'complete original construction topology or import bound differs')
        actual = {f'{stage.index:02d}-{stage.name}.hiacases': pin(stage.p.pack()) for stage in build.stages}
        require(not entry or actual == capture.profile['construction_plans'],
                'complete original construction plans differ')
        sources = sorted({row['source'] for stage in build.stages for row in stage.bindings if row['kind'] == 1})
        require(sources == capture.profile['construction_source_paths'],
                'complete original construction source binding inventory differs')
        return build
    finally:
        capture.verify()
