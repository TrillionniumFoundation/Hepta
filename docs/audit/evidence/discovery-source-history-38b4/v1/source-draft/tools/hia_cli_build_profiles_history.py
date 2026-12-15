"""Bind current build-profile discovery to complete retained CLI test inputs.

This explicit successor keeps the old SourceHistory domain and fixtures intact.
Every historical view comes from a complete inverse of a captured physical file;
an inverse result is never passed off as a physical read. These byte relations
do not establish semantic equivalence, executing-code identity, cold admission,
installation qualification, or native delivery qualification.
"""
from __future__ import annotations

import base64
import copy
from hashlib import sha1
import json
from pathlib import Path
from types import ModuleType
import zlib

from tools import hia_cli_discovery_source_history as retained
from tools import hia_frozen_component_sources as engine

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_cli_build_profiles_history.py'
FIXTURE = 'tests/fixtures/hia_cli_discovery_build_profiles_successor.json'
FIXTURE_PIN = {'bytes': 681006, 'sha256': 'b77a9f9109174efab47f6215bf6ce2950a55aecd6530ecba0261becf21e4a287'}
SCHEMA = 'hepta.hia.cli-discovery-build-profiles-source-successor.v1'
SCOPE = 'CURRENT_BUILD_PROFILES_U64_WITH_COMPLETE_RETAINED_CLI_CONTROLS'
RETAINED_READER_PIN = {'bytes': 32965, 'sha256': '050e1664836838a41cbce8472bcafcb05441bc6b40e7d9d6daf373d90a75aa07'}
NATIVE_BRIDGE = 'hepta/hia_cli_native.py'
NATIVE_BRIDGE_ORIGINAL = {'bytes': 29441, 'sha256': '5343ade1cc156af32244b13e2170a47f08dd789791c75df65872b5b344d47563'}
DISTRIBUTION = 'tests/hia_distribution_fixture.py'
EXECUTED_PATH = Path(__file__).resolve(strict=True)
EXECUTED_SOURCE = EXECUTED_PATH.read_bytes()
require = retained._require


def identity(raw):
    value = retained.pin(raw)
    return {**value, 'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def unpack_inverse(current, packed, expected):
    """Strict finite data decoding followed by the unchanged complete replay."""
    require(type(packed) is dict and type(expected) is dict
            and set(expected) == {'bytes', 'sha256', 'git_blob'},
            'build-profile source relation identity shape differs')
    if set(packed) == {'identity'}:
        require(packed['identity'] == expected == identity(current),
                'build-profile identity relation differs')
        return current, None
    require(set(packed) == {'record', 'zlib_base64'}
            and type(packed['zlib_base64']) is str
            and len(packed['zlib_base64']) <= 4 << 20,
            'build-profile compressed relation shape differs')
    encoded = base64.b64decode(packed['zlib_base64'], validate=True)
    decoder = zlib.decompressobj()
    raw = decoder.decompress(encoded, (4 << 20) + 1)
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
            and len(raw) <= 4 << 20 and identity(raw) == packed['record'],
            'build-profile compressed relation differs')
    record = json.loads(raw, object_pairs_hook=retained._pairs)
    prior = engine.history_inverse(current, record, {k: expected[k] for k in ('bytes', 'sha256')})
    require(identity(prior) == expected, 'build-profile complete predecessor differs')
    return prior, record


class BuildProfilesSourceHistory(retained.SourceHistory):
    """Current physical inputs with separately named complete historical views."""

    def __init__(self, root=ROOT, *, take=Path.read_bytes):
        self.root = Path(root).resolve(strict=True)
        self.take = take
        self.captured, self._rows = {}, {}
        self._views, self._native_predecessors = {}, {}
        self._intermediates, self._portable_ast, self.relations = {}, {}, {}
        self._temporary = self._support_rows = self._stage_rows = self._stage = None
        self._fixture_guards = None
        require(self.capture(SELF) == EXECUTED_SOURCE,
                'build-profile source reader differs from its physical source')
        require(self.capture(retained.SELF) == retained._EXECUTED_SOURCE
                and retained.pin(self.captured[retained.SELF]) == RETAINED_READER_PIN,
                'retained complete source-history reader changed')
        require(retained.pin(self.capture(retained.ENGINE)) == retained.ENGINE_PIN
                and retained.read(Path(engine.__file__).resolve(strict=True))[0] == self.captured[retained.ENGINE],
                'build-profile inverse engine differs from its physical source')
        raw = self.capture(FIXTURE)
        require(retained.pin(raw) == FIXTURE_PIN, 'complete build-profile source fixture changed')
        fixture = json.loads(raw, object_pairs_hook=retained._pairs)
        require(set(fixture) == {'schema', 'scope', 'source_basis', 'original_domain', 'files',
                'author_intermediates', 'generation_sources', 'standalone_generation_sources', 'current_generation',
                'current_capabilities', 'standalone_capabilities', 'cold_qualification_transferred', 'whole_native_delivery_qualified'}
                and fixture['schema'] == SCHEMA and fixture['scope'] == SCOPE
                and fixture['cold_qualification_transferred'] is False
                and fixture['whole_native_delivery_qualified'] is False,
                'build-profile source fixture changed its explicit scope')
        fixed = {retained.SELF: RETAINED_READER_PIN, retained.ENGINE: retained.ENGINE_PIN,
            retained.FIXTURE: retained.FIXTURE_PIN,
            retained.WORD_SUCCESSOR: retained.WORD_SUCCESSOR_PIN,
            retained.AST_IDENTITY_SUCCESSOR: retained.AST_IDENTITY_SUCCESSOR_PIN,
            retained.OPTIONAL_HELPER_SUCCESSOR: retained.OPTIONAL_HELPER_SUCCESSOR_PIN}
        require(set(fixture['original_domain']) == set(fixed),
                'build-profile original input domain differs')
        for name, expected in fixed.items():
            original = self.capture(name)
            require(retained.pin(original) == expected
                    and identity(original) == fixture['original_domain'][name],
                    'retained source-history input changed: ' + name)
        original_fixture = json.loads(self.captured[retained.FIXTURE], object_pairs_hook=retained._pairs)
        require(set(fixture['files']) == set(original_fixture['files']) | {DISTRIBUTION, NATIVE_BRIDGE},
                'build-profile complete relation path inventory differs')
        for name, row in fixture['files'].items():
            require(set(row) == {'current', 'native_predecessor', 'original',
                                'to_native_predecessor', 'to_original'},
                    'build-profile whole-file relation shape differs')
            actual = self.capture(name)
            require(identity(actual) == row['current'], 'build-profile current source differs: ' + name)
            previous, previous_record = unpack_inverse(actual, row['to_native_predecessor'], row['native_predecessor'])
            prior, record = unpack_inverse(actual, row['to_original'], row['original'])
            if name in original_fixture['files']:
                require(identity(prior)['git_blob'] == original_fixture['files'][name]['old_git_blob'],
                        'build-profile relation changed an original CLI source')
            elif name == NATIVE_BRIDGE:
                require(retained.pin(prior) == NATIVE_BRIDGE_ORIGINAL,
                        'build-profile relation changed the original native bridge')
            self._views[name], self._native_predecessors[name] = prior, previous
            self.relations[name] = {'original': record, 'native_predecessor': previous_record}
        expected_intermediates = {
            'generic_word': ('current_git_blob', retained.WORD_SUCCESSOR, self._intermediates),
            'portable_ast': ('current_git_blob', retained.AST_IDENTITY_SUCCESSOR, self._portable_ast)}
        require(set(fixture['author_intermediates']) == set(expected_intermediates),
                'build-profile author predecessor inventory differs')
        for label, (key, old_path, destination) in expected_intermediates.items():
            row = fixture['author_intermediates'][label]
            require(set(row) == {'predecessor', 'relation'}, 'build-profile author relation shape differs')
            before, _record = unpack_inverse(self.captured[retained.WORD_AUTHOR], row['relation'], row['predecessor'])
            old_value = json.loads(self.captured[old_path], object_pairs_hook=retained._pairs)
            require(identity(before)['git_blob'] == old_value[key],
                    'build-profile complete intermediate author differs')
            destination[retained.WORD_AUTHOR] = before
        for name, expected in original_fixture['original_modules'].items():
            current = self.capture(name)
            require(retained.pin(self._views.get(name, current)) == expected,
                    'complete retained CLI qualification module changed: ' + name)
        sources = fixture['generation_sources']
        require(type(sources) is list and len(sources) == 19
                and len({row['path'] for row in sources}) == 19,
                'build-profile complete generation source inventory differs')
        for row in sources:
            require(set(row) == {'path', 'bytes', 'sha256', 'git_blob'}
                    and identity(self.capture(row['path'])) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')},
                    'build-profile complete generation source changed')
        standalone = fixture['standalone_generation_sources']
        require(type(standalone) is list and len(standalone) == 20 and standalone[:-1] == sources
                and set(standalone[-1]) == {'path', 'bytes', 'sha256', 'git_blob'}
                and standalone[-1]['path'] == 'tools/generate_hia_agent_stdio.py',
                'build-profile standalone generation source inventory differs')
        row = standalone[-1]
        require(identity(self.capture(row['path'])) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')},
                'build-profile standalone writer source changed')
        generated = self.capture('examples/hia_bootstrap/cli_discovery_json.hepta')
        require(retained.pin(generated) == {'bytes': fixture['current_generation']['source_bytes'],
                    'sha256': fixture['current_generation']['source_sha256']},
                'build-profile generated discovery source differs')
        self.fixture = fixture
        self._fixture_record = json.dumps(fixture, sort_keys=True, separators=(',', ':'))
        self._views_before = dict(self._views)
        self._native_before = dict(self._native_predecessors)
        self._intermediates_before, self._portable_ast_before = dict(self._intermediates), dict(self._portable_ast)
        self._relations_before = copy.deepcopy(self.relations)
        self.verify()

    def verify(self):
        require(self.captured == {name: raw for name, (raw, _mode) in self._rows.items()}
                and retained.read(EXECUTED_PATH)[0] == EXECUTED_SOURCE
                and retained.read(retained._EXECUTED_PATH)[0] == retained._EXECUTED_SOURCE,
                'build-profile captured inputs or physical readers changed')
        require(json.dumps(self.fixture, sort_keys=True, separators=(',', ':')) == self._fixture_record
                and self._views == self._views_before
                and self._native_predecessors == self._native_before
                and self._intermediates == self._intermediates_before
                and self._portable_ast == self._portable_ast_before
                and self.relations == self._relations_before,
                'build-profile source relation or historical view changed')
        for name, (raw, _mode) in tuple(self._rows.items()):
            require(self.capture(name) == raw, 'build-profile source final callback differs')
        for name, row in self._rows.items():
            require(retained.read(self.root / name) == row,
                    'build-profile source changed after terminal capture: ' + name)

    def current_capabilities(self):
        self.verify()
        return copy.deepcopy(self.fixture['current_capabilities'])

    def control_selection(self):
        return retained.selected_ast(self.capture(retained.CONTROL), retained.CONTROL_EDITS)

    def test_selection(self):
        return retained.selected_ast(self.capture(retained.TEST), retained.TEST_EDITS, guarded_native=True)

    def controls(self):
        selected, proof = self.control_selection()
        module = ModuleType('tools._hia_cli_discovery_build_profiles_controls')
        module.__file__, module.__package__ = str(self.root / retained.CONTROL), 'tools'
        module._current_capabilities = self.current_capabilities
        exec(compile(selected, module.__file__, 'exec'), vars(module))
        self.control_ast = proof
        return module

    def test_scope(self):
        controls = self.controls()
        selected, proof = self.test_selection()
        module = ModuleType('tests.test_hia_cli_discovery_json')
        module.__file__, module.__package__ = str(self.root / retained.TEST), 'tests'
        module.__dict__.update(_current_controls=controls,
            _current_capabilities=self.current_capabilities,
            _current_generation=copy.deepcopy(self.fixture['current_generation']),
            _prior_source=self.prior, _before_default_cli=self.before_default_cli,
            _scope_guard=self.verify, _current_fixture_guard=self.fixture_guard)
        exec(compile(selected, module.__file__, 'exec'), vars(module))
        self.test_ast = proof
        self.verify()
        return module

    def report(self):
        self.verify()
        return {'schema': 'hepta.hia.cli-discovery-current-source-scope.v1', 'scope': SCOPE,
            'fixture': {'path': FIXTURE, **FIXTURE_PIN},
            'retained_source_history_domain': retained.SCOPE,
            'complete_inputs': {name: {**retained.pin(raw), 'mode': mode}
                                for name, (raw, mode) in sorted(self._rows.items())},
            'complete_predecessors': {name: identity(raw) for name, raw in sorted(self._views.items())},
            'complete_native_predecessors': {name: identity(raw) for name, raw in sorted(self._native_predecessors.items())},
            'complete_author_intermediates': {name: copy.deepcopy(row['predecessor'])
                                             for name, row in self.fixture['author_intermediates'].items()},
            'controls_ast': getattr(self, 'control_ast', None),
            'tests_ast': getattr(self, 'test_ast', None),
            'selection_ast': getattr(self, 'selection_ast', None),
            'qualifier_environment_ast': getattr(self, 'qualifier_environment_ast', None),
            'fixture_guard_relation': None if self._fixture_guards is None else self._fixture_guards.report(),
            'current_generation': copy.deepcopy(self.fixture['current_generation']),
            'cold_qualification_transferred': False, 'whole_native_delivery_qualified': False}
