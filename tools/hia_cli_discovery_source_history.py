"""Bound the AArch64 discovery input to every retained CLI control.

Only qualification inputs are projected. Product sources, original test files,
the R5/v8/v9 fixtures, cold admission and all original execution limits remain
separate. Seven complete byte relations include forward replay. No cold or
installation qualification is transferred to the retained comparison view.
"""
from __future__ import annotations
import ast
import base64
import copy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
from types import ModuleType
import zlib

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_cli_discovery_source_history.py'
FIXTURE = 'tests/fixtures/hia_cli_discovery_aarch64_source_successor.json'
FIXTURE_PIN = {'bytes': 266103, 'sha256': '1091627bb8296477e3eb47f5645eca69aac69f59c608cfa29d09865250c93c33'}
WORD_AUTHOR = 'tools/generate_hia_cli_discovery_json.py'
WORD_SUCCESSOR = 'tests/fixtures/hia_cli_discovery_generic_word_successor.json'
WORD_SUCCESSOR_PIN = {'bytes': 27665, 'sha256': '91c302e7511c863f763270cfd6d0cec65786aa106f401ddff5df4c9189a47796'}
AST_IDENTITY_SUCCESSOR = 'tests/fixtures/hia_cli_discovery_ast_identity_successor.json'
AST_IDENTITY_SUCCESSOR_PIN = {'bytes': 31664, 'sha256': '181c227a6397290596528092624df553a0eef01098b38724fbcd48ad003eea0f'}
OPTIONAL_HELPER_SUCCESSOR = 'tests/fixtures/hia_cli_discovery_optional_helper_successor.json'
OPTIONAL_HELPER_SUCCESSOR_PIN = {'bytes': 31278, 'sha256': 'd7b21088cd0baedf1f10bd1707e34251c601f8a2af778c6a159c31ed182b3e5f'}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
CONTROL = 'tools/hia_cli_discovery_controls.py'
TEST = 'tests/test_hia_cli_discovery_json.py'
SELECTION_TEST = 'tests/test_hia_cli_discovery_selection.py'
QUALIFIER = 'tools/qualify_hia_cli_discovery_json.py'
CALLER_QUALIFIER = 'tools/qualify_hia_cli_discovery_callers.py'
FIXTURE_GUARD = 'tools/hia_cli_fixture_snapshot.py'
CURRENT_GENERATION = {'source_sha256': '75a61016a151b6a80fd558c06da182e1d25652220b9d38cb6fe8fcf5c3935dcc', 'source_bytes': 340439, 'counts': {'blocks': 255, 'functions': 41, 'max_ssa': 597, 'operations': 7689}, 'table_sha256': '3741f6f3a6cd0ff41d01d9417813bc86130c43af100b9d8361554d78ee1a02aa'}
SCOPE = 'CURRENT_AARCH64_METADATA_WITH_COMPLETE_RETAINED_CLI_CONTROLS'
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('CLI source relation requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _pairs(items):
    result = {}
    for name, value in items:
        _require(name not in result, 'duplicate CLI source-relation field')
        result[name] = value
    return result


def read(path):
    """Read a sole regular file through nofollow directory descriptors."""
    path = Path(path).absolute()
    descriptor = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    try:
        for part in path.parts[1:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=descriptor)
            os.close(descriptor)
            descriptor = following
        leaf = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                       dir_fd=descriptor)
        before = os.fstat(leaf)
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and 0 <= before.st_size <= 128 << 20,
                 'CLI source input is not a bounded independent regular file')
        chunks = []
        while True:
            block = os.read(leaf, 65536)
            if not block:
                break
            chunks.append(block)
        raw = b''.join(chunks)
        after = os.fstat(leaf)
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        _require(len(raw) == before.st_size and all(
            getattr(before, name) == getattr(after, name) for name in fields),
            'CLI source input changed during descriptor capture')
        return raw, stat.S_IMODE(before.st_mode)
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(descriptor)


def current_capabilities():
    """Extend the independently fixed v8/v9 value by exactly two target fields."""
    from tools.hia_cli_discovery_compat import dual_version_capabilities
    value = dual_version_capabilities()
    selfhost = value['build']['selfhost']
    _require('output_targets' not in selfhost and 'aarch64_scope' not in selfhost,
             'retained CLI capability domain changed')
    selfhost['output_targets'] = ['x86_64-unknown-linux-gnu', 'aarch64-unknown-linux-gnu']
    selfhost['aarch64_scope'] = ('explicit development cross compiler, scalar ELF object; '
                                'no installation qualification')
    return value


def _ast(node):
    return ast.dump(node, include_attributes=False)


def selected_ast(raw, edits, *, guarded_native=False):
    """Select exact fixture expressions, then reverse the entire original AST."""
    original = ast.parse(raw)
    selected = copy.deepcopy(original)
    applied = []
    for before, after, expected in edits:
        old = ast.parse(before).body
        new = ast.parse(after).body
        _require(len(old) == 1, 'a CLI fixture selector must name one complete statement')
        found = []
        for owner in ast.walk(selected):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    found.extend((values, i) for i, node in enumerate(values)
                                 if isinstance(node, ast.AST) and _ast(node) == _ast(old[0]))
        _require(len(found) == expected, 'CLI fixture statement inventory differs: ' + before)
        for values, i in reversed(found):
            values[i:i + 1] = copy.deepcopy(new)
        applied.append((old, new, expected))
    native_guard = None
    if guarded_native:
        classes = [n for n in selected.body if isinstance(n, ast.ClassDef)
                   and n.name == 'CliDiscoveryJsonNativeTests']
        _require(len(classes) == 1, 'complete native CLI class inventory differs')
        guards = [n for n in classes[0].body if isinstance(n, ast.FunctionDef)
                  and n.name == 'guard']
        _require(len(guards) == 1, 'complete native CLI guard inventory differs')
        native_guard = copy.deepcopy(guards[0].body)
        call = ast.parse('_scope_guard()').body[0]
        guards[0].body = [copy.deepcopy(call), *guards[0].body, copy.deepcopy(call)]
    restored = copy.deepcopy(selected)
    if guarded_native:
        cls = next(n for n in restored.body if isinstance(n, ast.ClassDef)
                   and n.name == 'CliDiscoveryJsonNativeTests')
        guard = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'guard')
        _require(_ast(guard.body[0]) == _ast(ast.parse('_scope_guard()').body[0])
                 and _ast(guard.body[-1]) == _ast(ast.parse('_scope_guard()').body[0])
                 and [_ast(n) for n in guard.body[1:-1]] == [_ast(n) for n in native_guard],
                 'CLI additional source guard changed an original statement')
        guard.body = guard.body[1:-1]
    for old, new, expected in reversed(applied):
        found = []
        for owner in ast.walk(restored):
            for _, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    for i in range(len(values) - len(new) + 1):
                        if (all(isinstance(n, ast.AST) for n in values[i:i+len(new)])
                                and [_ast(n) for n in values[i:i+len(new)]] == [_ast(n) for n in new]):
                            found.append((values, i))
        _require(len(found) == expected, 'CLI fixture inverse statement inventory differs')
        for values, i in reversed(found):
            values[i:i + len(new)] = copy.deepcopy(old)
    _require(_ast(restored) == _ast(original), 'complete CLI control AST inverse differs')
    return ast.fix_missing_locations(selected), {
        'original_ast_sha256': sha256(_ast(original).encode()).hexdigest(),
        'selected_ast_sha256': sha256(_ast(selected).encode()).hexdigest(),
        'complete_inverse_identical': True,
        'fixture_statement_selections': len(edits),
        'additional_native_source_guards': 2 if guarded_native else 0,
    }


CONTROL_EDITS = (
    ("from tools.hia_cli_discovery_compat import dual_version_capabilities, fixture, legacy_catalog_owner",
     "from tools.hia_cli_discovery_compat import dual_version_capabilities, fixture, legacy_catalog_owner\n"
     "dual_version_capabilities = _current_capabilities", 1),
)
TEST_EDITS = (
    ("from tools import hia_cli_discovery_controls as controls", "controls = _current_controls", 1),
    ("self.assertEqual(cli.agent_capabilities(), compat.dual_version_capabilities())",
     "self.assertEqual(cli.agent_capabilities(), _current_capabilities())", 1),
    ("word_capabilities = generator.capabilities_from_source((ROOT / 'hepta/cli.py').read_text())",
     "word_capabilities = generator.capabilities_from_source(_prior_source('hepta/cli.py'))", 1),
    ("byte_capabilities = generator.capabilities_from_source((ROOT / 'hepta/cli.py').read_text())",
     "byte_capabilities = generator.capabilities_from_source(_prior_source('hepta/cli.py'))", 1),
    ("expected = compat.CURRENT_DISCOVERY_GENERATION", "expected = _current_generation", 1),
    ("actual = (ROOT / name).read_text()", "actual = _prior_source(name).decode('utf-8')", 1),
    ("actual = compat.before_default_cli(name, actual)", "actual = _before_default_cli(name, actual)", 1),
    ("self.assertEqual(observed['source_sha256'], compat.CURRENT_DISCOVERY_GENERATION['source_sha256'])",
     "self.assertEqual(observed['source_sha256'], _current_generation['source_sha256'])", 1),
    ("qualifier.admit_fixture(cls.cold)", "_current_fixture_guard(cls.cold)", 1),
)


class SourceHistory:
    def __init__(self, root=ROOT, *, take=Path.read_bytes):
        self.root = Path(root).resolve(strict=True)
        self.take = take
        self.captured, self._rows = {}, {}
        self._views = {}
        self._temporary = None
        self._support_rows = None
        self._stage_rows = None
        self._stage = None
        self._fixture_guards = None
        _require(self.capture(SELF) == _EXECUTED_SOURCE,
                 'CLI source-history reader differs from its selected physical source')
        raw = self.capture(FIXTURE)
        _require(pin(raw) == FIXTURE_PIN, 'complete CLI source-relation fixture changed')
        fixture = json.loads(raw, object_pairs_hook=_pairs)
        _require(set(fixture) == {'schema', 'scope', 'public_source_parent', 'files', 'original_modules',
                                  'current_generation', 'cold_qualification_transferred',
                                  'whole_native_delivery_qualified'}
                 and fixture['schema'] == 'hepta.hia.cli-discovery-aarch64-source-successor.v1'
                 and fixture['scope'] == SCOPE
                 and fixture['public_source_parent'] == 'ee88ad054991251a11a01c6161c88bc01714ec06'
                 and fixture['current_generation'] == CURRENT_GENERATION
                 and fixture['cold_qualification_transferred'] is False
                 and fixture['whole_native_delivery_qualified'] is False
                 and len(fixture['files']) == 7,
                 'CLI source relation changed its fixed scope')
        from tools import hia_frozen_component_sources as engine
        _require(pin(self.capture(ENGINE)) == ENGINE_PIN
                 and read(Path(engine.__file__).resolve(strict=True))[0] == self.captured[ENGINE],
                 'CLI source inverse engine differs')
        successor_raw = self.capture(WORD_SUCCESSOR)
        _require(pin(successor_raw) == WORD_SUCCESSOR_PIN,
                 'complete generic word source relation changed')
        successor = json.loads(successor_raw, object_pairs_hook=_pairs)
        _require(set(successor) == {'schema', 'scope', 'path', 'public_source_parent',
                                  'predecessor_git_blob', 'current_git_blob',
                                  'to_predecessor', 'to_original',
                                  'cold_qualification_transferred', 'whole_native_delivery_qualified'}
                 and successor['schema'] == 'hepta.hia.cli-discovery-generic-word-source-successor.v1'
                 and successor['scope'] == 'GENERIC_WORD_AUTHOR_WITH_COMPLETE_DISCOVERY_PREDECESSOR'
                 and successor['path'] == WORD_AUTHOR
                 and successor['public_source_parent'] == '7dffa867f8fa6cea68ecc1eafb373196850c0468'
                 and successor['cold_qualification_transferred'] is False
                 and successor['whole_native_delivery_qualified'] is False,
                 'generic word source relation changed its fixed scope')
        self.word_successor = successor
        self._word_successor_record = json.dumps(successor, sort_keys=True, separators=(',', ':'))
        ast_raw = self.capture(AST_IDENTITY_SUCCESSOR)
        _require(pin(ast_raw) == AST_IDENTITY_SUCCESSOR_PIN,
                 'complete portable AST source relation changed')
        ast_successor = json.loads(ast_raw, object_pairs_hook=_pairs)
        _require(set(ast_successor) == set(successor)
                 and ast_successor['schema'] == 'hepta.hia.cli-discovery-ast-identity-source-successor.v1'
                 and ast_successor['scope'] == 'PORTABLE_AST_IDENTITY_WITH_COMPLETE_DISCOVERY_PREDECESSORS'
                 and ast_successor['path'] == WORD_AUTHOR
                 and ast_successor['public_source_parent'] == 'da0f69b82556e6889f812d274d399b7992a04789'
                 and ast_successor['cold_qualification_transferred'] is False
                 and ast_successor['whole_native_delivery_qualified'] is False,
                 'portable AST source relation changed its fixed scope')
        self.ast_successor = ast_successor
        self._ast_successor_record = json.dumps(ast_successor, sort_keys=True, separators=(',', ':'))
        optional_raw = self.capture(OPTIONAL_HELPER_SUCCESSOR)
        _require(pin(optional_raw) == OPTIONAL_HELPER_SUCCESSOR_PIN,
                 'complete optional helper source relation changed')
        optional_successor = json.loads(optional_raw, object_pairs_hook=_pairs)
        _require(set(optional_successor) == set(successor)
                 and optional_successor['schema'] == 'hepta.hia.cli-discovery-optional-helper-source-successor.v1'
                 and optional_successor['scope'] == 'OPTIONAL_COMPLETE_HELPER_GROUP_WITH_ALL_RETAINED_DISCOVERY_PREDECESSORS'
                 and optional_successor['path'] == WORD_AUTHOR
                 and optional_successor['public_source_parent'] == '843301d133e26a05b30f956afa8e4a2d432f9114'
                 and optional_successor['cold_qualification_transferred'] is False
                 and optional_successor['whole_native_delivery_qualified'] is False,
                 'optional helper source relation changed its fixed scope')
        self.optional_successor = optional_successor
        self._optional_successor_record = json.dumps(optional_successor, sort_keys=True, separators=(',', ':'))
        self._intermediates = {}
        self._portable_ast = {}
        self.fixture = fixture
        self.relations = {}
        for name, row in fixture['files'].items():
            _require(set(row) == {'old_git_blob', 'current_git_blob', 'relation_bytes',
                                  'relation_sha256', 'relation_zlib_base64'},
                     'CLI whole-file relation fields differ')
            packed = base64.b64decode(row['relation_zlib_base64'], validate=True)
            decoder = zlib.decompressobj()
            relation_raw = decoder.decompress(packed, (4 << 20) + 1)
            _require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
                     and len(relation_raw) <= 4 << 20
                     and pin(relation_raw) == {'bytes': row['relation_bytes'],
                                              'sha256': row['relation_sha256']},
                     'CLI compressed source relation differs')
            relation = json.loads(relation_raw, object_pairs_hook=_pairs)
            current = self.capture(name)
            actual = current
            assembly = None
            if name in ('hepta/cli.py', 'tests/test_hia_cli_native.py'):
                from tools.hia_cli_assembly_source_history import project
                current, assembly = project(self.root, name, actual,
                    take=lambda path: self.capture(path.relative_to(self.root).as_posix()))
            if name == WORD_AUTHOR:
                step = optional_successor['to_predecessor']
                ast_current = engine.history_inverse(actual, step, {
                    'bytes': step['old_bytes'], 'sha256': step['old_sha256']})
                self._portable_ast[name] = ast_current
                step = ast_successor['to_predecessor']
                word_current = engine.history_inverse(ast_current, step, {
                    'bytes': step['old_bytes'], 'sha256': step['old_sha256']})
                self._intermediates[name] = word_current
                step = successor['to_predecessor']
                current = engine.history_inverse(word_current, step, {
                    'bytes': step['old_bytes'], 'sha256': step['old_sha256']})
            prior = engine.history_inverse(current, relation,
                {'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
            git_blob = lambda value: sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest()
            _require(git_blob(current) == row['current_git_blob']
                     and git_blob(prior) == row['old_git_blob'],
                     'CLI complete source Git object identity differs')
            if assembly is not None:
                restored = engine.history_inverse(actual, assembly, {
                    'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
                _require(restored == prior,
                         'assembly input relation changed the complete original CLI source')
                relation, current = assembly, actual
            if name == WORD_AUTHOR:
                _require(git_blob(current) == successor['predecessor_git_blob']
                         and git_blob(word_current) == successor['current_git_blob']
                         and git_blob(word_current) == ast_successor['predecessor_git_blob']
                         and git_blob(ast_current) == ast_successor['current_git_blob']
                         and git_blob(ast_current) == optional_successor['predecessor_git_blob']
                         and git_blob(actual) == optional_successor['current_git_blob'],
                         'generic word complete source Git object identity differs')
                complete = successor['to_original']
                restored = engine.history_inverse(word_current, complete, {
                    'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
                _require(restored == prior,
                         'generic word relation did not preserve the complete original author')
                complete = ast_successor['to_original']
                restored = engine.history_inverse(ast_current, complete, {
                    'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
                _require(restored == prior,
                         'portable AST relation did not preserve the complete original author')
                complete = optional_successor['to_original']
                restored = engine.history_inverse(actual, complete, {
                    'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
                _require(restored == prior,
                         'optional helper relation did not preserve the complete original author')
                relation, current = complete, actual
            forward = prior
            for hunk in reversed(relation['hunks']):
                old, new = bytes.fromhex(hunk['old_hex']), bytes.fromhex(hunk['new_hex'])
                start = hunk['old_offset']
                _require(forward[start:start + len(old)] == old, 'CLI source forward hunk differs')
                forward = forward[:start] + new + forward[start + len(old):]
            _require(forward == current, 'CLI complete source forward replay differs')
            self._views[name] = prior
            self.relations[name] = relation
        for name, expected in fixture['original_modules'].items():
            current = self.capture(name)
            if name == 'tests/hia_distribution_fixture.py':
                from tests.hia_distribution_fixture_mode_history import predecessor
                self._views[name] = predecessor(self.root, name, current,
                    take=lambda path: self.capture(path.relative_to(self.root).as_posix()))
            # The current author is separately bound by its complete physical
            # relation. Historical controls retain the exact predecessor author.
            declared = self._views.get(name, current)
            _require(pin(declared) == expected,
                     'complete retained CLI qualification module changed: ' + name)
        # The assembly-input bridge is a third physical CLI successor. Keep
        # the immutable compatibility reader and both old profiles unchanged;
        # only this explicitly historical view receives its complete parent.
        from tools import hia_cli_assembly_source_history as assembly
        self._views[assembly.NATIVE_SOURCE], self._native_bridge_capture = (
            assembly.native_bridge_predecessor(self.root, self.capture(assembly.NATIVE_SOURCE),
                take=lambda path: self.capture(path.relative_to(self.root).as_posix())))
        self._fixture_bytes = raw
        self._fixture_record = json.dumps(fixture, sort_keys=True, separators=(',', ':'))
        self._views_before = dict(self._views)
        self._intermediates_before = dict(self._intermediates)
        self._portable_ast_before = dict(self._portable_ast)
        self._relations_before = copy.deepcopy(self.relations)
        self.verify()

    def capture(self, name):
        _require(type(name) is str and name and not name.startswith('/')
                 and all(p not in ('', '.', '..', '.git') for p in name.split('/')),
                 'CLI source path is outside the fixed root')
        path = self.root / name
        before = read(path)
        raw = self.take(path)
        _require(type(raw) is bytes and raw == before[0] and read(path) == before,
                 'CLI source callback differs from complete physical bytes')
        _require(name not in self._rows or self._rows[name] == before,
                 'CLI source bytes or mode changed between captures: ' + name)
        self._rows[name] = before
        self.captured[name] = raw
        return raw

    def fixture_guard(self, path):
        """Reobserve every original input only at the selected discarded call."""
        self.verify()
        if self._fixture_guards is None:
            raw = self.capture(FIXTURE_GUARD)
            namespace = {'__name__': 'tools._hia_current_cli_fixture_snapshot',
                         '__package__': 'tools', '__file__': str(self.root / FIXTURE_GUARD)}
            exec(compile(raw, str(self.root / FIXTURE_GUARD), 'exec'), namespace)
            self._fixture_guards = namespace['FixtureGuards'](self.root, dict(self._rows))
        self._fixture_guards.check(path, dict(self._rows))
        self.verify()

    def finish_fixture_guards(self):
        if self._fixture_guards is not None:
            self._fixture_guards.finish()

    def verify(self):
        _require(self.captured == {name: raw for name, (raw, mode) in self._rows.items()}
                 and read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
                 'CLI captured inputs or executing reader changed')
        if hasattr(self, '_fixture_record'):
            _require(json.dumps(self.fixture, sort_keys=True, separators=(',', ':')) == self._fixture_record
                     and json.dumps(self.word_successor, sort_keys=True, separators=(',', ':')) == self._word_successor_record
                     and json.dumps(self.ast_successor, sort_keys=True, separators=(',', ':')) == self._ast_successor_record
                     and json.dumps(self.optional_successor, sort_keys=True, separators=(',', ':')) == self._optional_successor_record
                     and self._views == self._views_before
                     and self._intermediates == self._intermediates_before
                     and self._portable_ast == self._portable_ast_before
                     and self.relations == self._relations_before,
                     'CLI source relation or projected bytes changed')
        for name, (raw, mode) in tuple(self._rows.items()):
            _require(self.capture(name) == raw, 'CLI source final callback differs')
        for name, row in self._rows.items():
            _require(read(self.root / name) == row, 'CLI source changed after final callback: ' + name)
        self._native_bridge_capture.verify()

    def prior(self, name):
        self.capture(name)
        return self._views.get(name, self.captured[name])

    def word_author_predecessor(self):
        """Return the complete physically bound author before AST serialization."""
        self.verify()
        return self._intermediates[WORD_AUTHOR]

    def portable_ast_predecessor(self):
        """Return the complete portable AST author before optional helper admission."""
        self.verify()
        return self._portable_ast[WORD_AUTHOR]

    def comparison_root(self):
        """Create a physical view for retained data readers, without imports."""
        if self._stage is not None:
            return self._stage
        self.verify()
        self._temporary = tempfile.TemporaryDirectory(prefix='hia-cli-complete-source-view-')
        self._stage = Path(self._temporary.name) / 'source'
        self._stage.mkdir(mode=0o700)
        tracked = subprocess.check_output(
            ['/usr/bin/git', '--no-replace-objects', '-C', str(self.root), 'ls-files', '-z'],
            env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'GIT_OPTIONAL_LOCKS': '0',
                 'GIT_NO_LAZY_FETCH': '1'}, timeout=30).decode().split('\0')
        from tools.hia_selfhost_contract import SOURCE_FILES
        names = sorted(set(n for n in tracked if n) | set(SOURCE_FILES) | set(self._rows))
        self._support_rows, self._stage_rows = {}, {}
        for name in names:
            row = read(self.root / name)
            _require(self.take(self.root / name) == row[0]
                     and read(self.root / name) == row, 'CLI support capture is not physical')
            raw = self._views.get(name, row[0])
            target = self._stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(raw)
            target.chmod(row[1])
            self._support_rows[name] = row
            self._stage_rows[name] = (raw, row[1])
        self.verify_view()
        return self._stage

    def verify_view(self):
        self.verify()
        if self._stage is not None:
            for name, row in self._support_rows.items():
                _require(read(self.root / name) == row, 'CLI physical support changed: ' + name)
            for name, row in self._stage_rows.items():
                _require(read(self._stage / name) == row, 'CLI comparison support changed: ' + name)

    def before_default_cli(self, name, raw):
        from tools.hia_cli_discovery_compat import before_default_cli
        root = self.comparison_root()
        _require((root / name).read_bytes() == raw.encode(),
                 'CLI comparison argument differs from complete projected source')
        return before_default_cli(name, raw, root=root)

    def controls(self):
        selected, proof = selected_ast(self.capture(CONTROL), CONTROL_EDITS)
        module = ModuleType('tools._hia_cli_discovery_current_controls')
        module.__file__ = str(self.root / CONTROL)
        module.__package__ = 'tools'
        module._current_capabilities = current_capabilities
        exec(compile(selected, module.__file__, 'exec'), vars(module))
        self.control_ast = proof
        return module

    def test_scope(self):
        controls = self.controls()
        selected, proof = selected_ast(self.capture(TEST), TEST_EDITS, guarded_native=True)
        module = ModuleType('tests.test_hia_cli_discovery_json')
        module.__file__ = str(self.root / TEST)
        module.__package__ = 'tests'
        module.__dict__.update(_current_controls=controls,
            _current_capabilities=current_capabilities,
            _current_generation=copy.deepcopy(CURRENT_GENERATION),
            _prior_source=self.prior, _before_default_cli=self.before_default_cli,
            _scope_guard=self.verify, _current_fixture_guard=self.fixture_guard)
        exec(compile(selected, module.__file__, 'exec'), vars(module))
        self.test_ast = proof
        self.verify()
        return module


    def selection_scope(self, json_module=None):
        """Retain all ordinary-route tests, selecting only their two input owners."""
        json_module = self.test_scope() if json_module is None else json_module
        edits = (
            ("from tests.test_hia_cli_discovery_json import CliDiscoveryJsonNativeTests",
             "CliDiscoveryJsonNativeTests = _current_json_tests.CliDiscoveryJsonNativeTests", 1),
            ("from tools.hia_cli_discovery_controls import original_oracles, save",
             "original_oracles = _current_controls.original_oracles\nsave = _current_controls.save", 1),
        )
        selected, proof = selected_ast(self.capture(SELECTION_TEST), edits)
        module = ModuleType('tests.test_hia_cli_discovery_selection')
        module.__file__ = str(self.root / SELECTION_TEST)
        module.__package__ = 'tests'
        module.__dict__.update(_current_json_tests=json_module,
                               _current_controls=self.controls())
        exec(compile(selected, module.__file__, 'exec'), vars(module))
        self.selection_ast = proof
        self.verify()
        return module

    def report(self):
        self.verify()
        return {
            'schema': 'hepta.hia.cli-discovery-current-source-scope.v1', 'scope': SCOPE,
            'complete_inputs': {name: {**pin(raw), 'mode': mode}
                                for name, (raw, mode) in sorted(self._rows.items())},
            'complete_predecessors': {name: pin(raw) for name, raw in sorted(self._views.items())},
            'generic_word_author_predecessor': {
                'fixture': WORD_SUCCESSOR, **WORD_SUCCESSOR_PIN,
                'complete_intermediate_and_original_replay': True,
                'cold_qualification_transferred': False},
            'portable_ast_author_predecessor': {
                'fixture': AST_IDENTITY_SUCCESSOR, **AST_IDENTITY_SUCCESSOR_PIN,
                'complete_intermediate_and_original_replay': True,
                'cold_qualification_transferred': False},
            'optional_helper_author_predecessor': {
                'fixture': OPTIONAL_HELPER_SUCCESSOR, **OPTIONAL_HELPER_SUCCESSOR_PIN,
                'complete_intermediate_and_original_replay': True,
                'cold_qualification_transferred': False},
            'controls_ast': getattr(self, 'control_ast', None),
            'tests_ast': getattr(self, 'test_ast', None),
            'selection_ast': getattr(self, 'selection_ast', None),
            'qualifier_environment_ast': getattr(self, 'qualifier_environment_ast', None),
            'fixture_guard_relation': (None if self._fixture_guards is None
                                       else self._fixture_guards.report()),
            'current_generation': copy.deepcopy(CURRENT_GENERATION),
            'cold_qualification_transferred': False,
            'whole_native_delivery_qualified': False,
        }

    def close(self):
        try:
            self.finish_fixture_guards()
            self.verify_view()
        finally:
            if self._temporary is not None:
                self._temporary.cleanup()
                self._temporary = None
