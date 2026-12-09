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



# These four source successors are additional to the immutable seven-file
# AArch64 fixture. Each admits one complete current byte string, restores the
# fixture's exact current string, and separately replays the full oldest-to-new
# relation. The historical fixture and its original inverse remain unchanged.
_CURRENT_INPUT_SUCCESSORS_RAW = zlib.decompress(base64.b64decode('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', validate=True))
_CURRENT_INPUT_SUCCESSORS_PIN = {'bytes': 260931, 'sha256': '9061f88e3f48f37e3b9b1caf1c14697dea434b17d9146f7e0fc5daa4dbd495cd'}


def current_input_relation(name, current, retained, engine):
    """Compose only fixed complete source successors after both inverses agree."""
    predecessor_pin = {'bytes': retained['new_bytes'], 'sha256': retained['new_sha256']}
    if pin(current) == predecessor_pin:
        return retained, current, None
    _require(pin(_CURRENT_INPUT_SUCCESSORS_RAW) == _CURRENT_INPUT_SUCCESSORS_PIN,
             'current CLI source-successor records changed')
    records = json.loads(_CURRENT_INPUT_SUCCESSORS_RAW, object_pairs_hook=_pairs)
    _require(set(records) == {
        'examples/hia_bootstrap/cli_control.hepta', 'hepta/cli.py',
        'tests/test_hia_cli_native.py', 'tools/generate_hia_cli_discovery_json.py'},
        'current CLI source-successor inventory changed')
    row = records.get(name)
    _require(type(row) is dict and set(row) == {
        'retained_relation_sha256', 'successor', 'composed'}
        and row['retained_relation_sha256'] == sha256(json.dumps(
            retained, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
        'current CLI source successor changed its original relation: ' + name)
    predecessor = engine.history_inverse(current, row['successor'], predecessor_pin)
    oldest_pin = {'bytes': retained['old_bytes'], 'sha256': retained['old_sha256']}
    oldest = engine.history_inverse(predecessor, retained, oldest_pin)
    _require(engine.history_inverse(current, row['composed'], oldest_pin) == oldest,
             'composed CLI successor does not preserve its complete original inverse')
    return row['composed'], predecessor, {
        'complete_predecessor': predecessor_pin, 'complete_current': pin(current),
        'complete_original': oldest_pin,
        'retained_relation_sha256': row['retained_relation_sha256'],
        'complete_inverse_and_forward_replay_verified': True,
        'current_product_qualified': False, 'cold_qualification_transferred': False,
    }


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
        self.fixture = fixture
        self.relations = {}
        self.retained_relations, self.input_successors = {}, {}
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
            self.retained_relations[name] = copy.deepcopy(relation)
            relation, bound_predecessor, successor = current_input_relation(name, current, relation, engine)
            if successor is not None:
                self.input_successors[name] = successor
            prior = engine.history_inverse(current, relation,
                {'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
            git_blob = lambda value: sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest()
            _require(git_blob(bound_predecessor) == row['current_git_blob']
                     and git_blob(prior) == row['old_git_blob'],
                     'CLI complete source Git object identity differs')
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
            # The current author is separately bound by its complete physical
            # relation. Historical controls retain the exact predecessor author.
            declared = self._views.get(name, current)
            _require(pin(declared) == expected,
                     'complete retained CLI qualification module changed: ' + name)
        self._fixture_bytes = raw
        self._fixture_record = json.dumps(fixture, sort_keys=True, separators=(',', ':'))
        self._views_before = dict(self._views)
        self._relations_before = copy.deepcopy(self.relations)
        self._retained_before = copy.deepcopy(self.retained_relations)
        self._successors_before = copy.deepcopy(self.input_successors)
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
                     and self._views == self._views_before
                     and self.relations == self._relations_before
                     and self.retained_relations == self._retained_before
                     and self.input_successors == self._successors_before,
                     'CLI source relation or projected bytes changed')
        for name, (raw, mode) in tuple(self._rows.items()):
            _require(self.capture(name) == raw, 'CLI source final callback differs')
        for name, row in self._rows.items():
            _require(read(self.root / name) == row, 'CLI source changed after final callback: ' + name)

    def prior(self, name):
        self.capture(name)
        return self._views.get(name, self.captured[name])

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
            'current_input_successors': copy.deepcopy(self.input_successors),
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
