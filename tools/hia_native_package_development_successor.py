"""Exact package comparisons after six development and six native catalog additions.

Physical captures remain current. Only the named retained optional-target
comparison receives a materialized historical data view. Current native
admission still calls the real release-contract validator and can remain HOLD.
"""
from __future__ import annotations

import ast
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from types import MappingProxyType, SimpleNamespace
import unittest

from tools import hia_audit_package_successor as engine
from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_optional_target_successor as original
from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_package_development_successor.py'
AUTHOR = 'tools/generate_hia_native_package_development_successor.py'
TEST = 'tests/test_hia_native_package_development_successor.py'
DOCUMENT = 'docs/HIA_PACKAGE_DEVELOPMENT_COMPARISON_SUCCESSOR.md'
PROFILE = 'tests/fixtures/hia_native_package_development_successor_v1.json'
PROFILE_PIN = {'bytes': 42906, 'sha256': '6efb4ae0b4bf3b047da84255d260fb0c24a31e9d1fe8e8e20d883c4f4af2f335'}
BASE_COMMIT = '589b7f63c4d0942660a85b42ebb1c3e651b4519b'
SCHEMA = 'hepta.hia.native-package-development-comparison-successor.v1'
SCOPE = 'EXACT_SIX_DEVELOPMENT_ONE_CONSTRUCTOR_AND_FIVE_SCALAR_NATIVE_ADDITIONS_WITH_SEPARATE_AUTHORING_CUSTODY'
STATUS = 'SOURCE_COMPARISON_ONLY_NATIVE_QUALIFICATION_HOLD'
SOURCE = original.SOURCE
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COLD_FILES = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
CONTROLS = (original.DEVELOPMENT, original.SUFFIX_TEST, original.TEST)
COMPARISONS = (SOURCE, AUTHORITY, COLD_FILES)
ADDITIONS = (
    'examples/hia_bootstrap/core_primitive_json_cli_packer.hepta',
    'examples/hia_bootstrap/core_primitive_json_frontend.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_adapter.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_packer.hepta',
    'examples/hia_bootstrap/selfhost_borrowed_projector.hepta',
    'tools/hia_selfhost_borrowed_coordinator.S',
)
CATALOG_PARENT = 'docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_SOURCE_V1.json'
CATALOG_PARENT_PIN = {'bytes': 29496, 'sha256': '10983805900ade33584da6410e737f4d4b8b53b0f7cc98ae9a21644c2ce3dcea'}
CATALOG_ADDITION_PINS = {
    'docs/HIA_CURRENT_CONSTRUCTOR_CONSUMERS_V1.json': {'bytes': 3638, 'sha256': '3e67b022392291e7d81beb11d27eee670b5769c9da744310374f09f2be570134'},
}
SCALAR_NATIVE_INPUT_PINS = {
    'examples/hia_bootstrap/release_stage_scalar_workspace.hiastd': {'bytes': 19175, 'sha256': '31d24d8a4322179c6b338b73d39d2684e4714871c3a62d9182212f72cb594abd'},
    'examples/hia_bootstrap/scalar_module_object.hepta': {'bytes': 251931, 'sha256': 'd614d4493f49be1d4c0723c7ae5c4a68ff26626ed85533e58995e7903e1e6d06'},
    'examples/hia_bootstrap/scalar_workspace_pipeline_packer.hepta': {'bytes': 30552, 'sha256': 'b9c2b39b460226a767d020bc04193652ad782baa7beae7bf251e5129905b52d0'},
    'examples/hia_bootstrap/scalar_workspace_projector.hepta': {'bytes': 328432, 'sha256': 'd9a5e68ab9602b88ac16db4471d3536c6f9aa591a0ef813a109eb4a0ee87974b'},
    'tools/hia_scalar_workspace_pipeline.S': {'bytes': 5617, 'sha256': 'b1a9ab71894b3b6ce3a37b3a7c3571a9e350fa06dd577029e9acfa850457c6f4'},
}
SCALAR_AUTHORING_INPUT_PINS = {
    'tests/test_hia_scalar_workspace_pipeline.py': {'bytes': 50417, 'sha256': '7ffecca418cc5765461b7bc24fad7f857116ae1a97897ee31b696143d133df3b'},
    'tools/generate_hia_scalar_module_object.py': {'bytes': 25020, 'sha256': '0b6170a442286b0193a5d3084b5433835725ac1af0db0ea435825c8a7a1b7999'},
    'tools/generate_hia_scalar_workspace_pipeline.py': {'bytes': 7057, 'sha256': '6c529e3b84a3a3266d2a806862ae2b978cf5441d14d028df5dba0727e36be1d6'},
    'tools/generate_hia_scalar_workspace_projector.py': {'bytes': 13807, 'sha256': '4b8b35e21dbb8568008f4932a469c8c94c004f665671aa830808aef094a4116b'},
    'tools/generate_hia_scalar_workspace_release.py': {'bytes': 3895, 'sha256': '37937c8886c08e8ec52f6994ce3b521ce611fe3c600c179dd211525fa2416888'},
    'tools/hia_scalar_module_support.py': {'bytes': 34917, 'sha256': '845e2352a9380108ff7f04c46bc9b9a10a57e27893bb7696c81bc636b04124a1'},
}
SCALAR_CATALOG_SOURCE_BASE = {
    'head': '8581a15c30d21cc0d5b791377ef7511a88c09d8b',
    'tree': '2cd129706f6483f99592492ec00e69a5da5fc65e',
}
CATALOG_COMPARISON_PIN = {'bytes': 38764, 'sha256': '98c1b4d19faeeb436a2d01d7b7b09b696ab90f1f2889150443b7f30f045cd8e9'}
CATALOG_COMPARISON_SOURCE_BASE = {
    'head': 'af2c61d3ca027c6c303937c16d6190d98cb0a417',
    'tree': '85329a94cc449091f20970301bf16a8ffee87ad6',
}
SCALAR_CATALOG_BASE_PINS = {
    AUTHORITY: {'bytes': 112913, 'sha256': 'ed079d9b3b3065d89809dc9ed838ad9ac2da9c2331234bd5b244dd79d6716476'},
    COLD_FILES: {'bytes': 112891, 'sha256': 'dbaba71fdd1454c75562a413bda4b44e878b26b868153daa7ef9ed0cff7024e4'},
}
CATALOG_INPUTS = (CATALOG_PARENT, *CATALOG_ADDITION_PINS,
                  *SCALAR_NATIVE_INPUT_PINS, *SCALAR_AUTHORING_INPUT_PINS)
RETAINED_NATIVE_SOURCE_COUNT = 1878
SCALAR_PARENT_SOURCE_COUNT = RETAINED_NATIVE_SOURCE_COUNT + len(CATALOG_ADDITION_PINS)
CURRENT_NATIVE_SOURCE_COUNT = SCALAR_PARENT_SOURCE_COUNT + len(SCALAR_NATIVE_INPUT_PINS)
PARENTS = {
    CATALOG_PARENT: CATALOG_PARENT_PIN,
    **CATALOG_ADDITION_PINS,
    **SCALAR_NATIVE_INPUT_PINS,
    **SCALAR_AUTHORING_INPUT_PINS,
    'tools/hia_native_final_source_profile.py': {'bytes': 16473, 'sha256': 'd3c5d9fdc5e8c5da995384590fa14a6d96ed0cf2c42c52523d9743f9d2cca196'},
    'tools/hia_native_retirement_source_profile.py': {'bytes': 15692, 'sha256': '6ea29caea5e8a193dda25724e5d1d83a9e8f76db7aec025d0376f438fb677516'},
    'docs/HIA_NATIVE_SOURCE_COMPOSITION.json': {'bytes': 8172, 'sha256': '1a67fbc4f09a40e8c61f26344446cc98f686c319a098466573d3fa30a5849e06'},
    'docs/HIA_CORE_NATIVE_RETIREMENT.json': {'bytes': 152793, 'sha256': 'e9a4b0dec3b52dab75a1780718ee37b74d97ddd1fa9336b013a2fa30bb964935'},
    'tests/fixtures/hia_typed_borrowed_package_source_successor_v1.json': {'bytes': 1059803, 'sha256': 'eb24dce655b6c667d6e6d7ee1bee2f912baa2ff3640420c93e4f2645788a1a2e'},
    'tests/fixtures/hia_primitive_archive_package_source_successor_v1.json': {'bytes': 7000, 'sha256': '28bd3bd6fd9ab61c6acbbf207abd9bc3c315a5126c3513b4def004bdf38279f0'},
    'tests/fixtures/hia_public_typed_native_package_source_successor_v1.json': {'bytes': 9796027, 'sha256': 'afa068ebcd25264061b34a49af5c1535f87df7ee6e20b0892eafcaea61365de4'},
}
IMMUTABLE = {
    'tools/hia_audit_package_successor.py': {'bytes': 5844, 'sha256': 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'},
    original.SELF: {'bytes': 6393, 'sha256': '04c31c088c72994e21b183dedbd91c09f1440c698a9327f09f1f12564bf847bc'},
    reader.SELF: {'bytes': 14368, 'sha256': '37a6a651124b2ab928160f010ff8b2e97fa9b55bdca4e0517eb185c7773b1e4b'},
    history.SELF: {'bytes': 13367, 'sha256': '0a0f47c08e0ce0d58171307cd2502ab285770215a6a7e7a05939071c39dae005'},
    original.PROFILE: {'bytes': 7889, 'sha256': '7bd6a4d27ea9515679b48b57cb8e31429ba4c1dd8e974786d75d2d770806f1c4'},
    'tests/fixtures/hia_authoring_source_suffix_v1.json': {'bytes': 12579, 'sha256': '72f00ce47ae97b4ffd50b26e7d27f7174f2e7b9a689f1472c260e89e4944aa27'},
}
CONTROL_PINS = {
    original.DEVELOPMENT: {'bytes': 18967, 'sha256': 'c07bf76544059b08f3af0b4451caec60e7bf2b8fd9f6253496c9c842ebd71d63'},
    original.SUFFIX_TEST: {'bytes': 12072, 'sha256': 'fc0edae0e14c72eb179b8e84b553ba5c641aba8c03ab5f6fa6af6f09c9ce96f9'},
    original.TEST: {'bytes': 9447, 'sha256': 'b62b6b6a854f0c250913bbd0c8e228c7c04d3ea87529a29fe1447a8ea6394571'},
}
QUALIFICATION = {
    'physical_current_inputs_rewritten': False,
    'original_test_methods_rewritten': False,
    'original_expected_or_pins_rewritten': False,
    'live_current_sources_replaced': False,
    'native_execution_qualified': False,
    'cold_qualified': False,
    'whole_native_delivery_qualified': False,
}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
require = history.require


def pin(raw):
    require(type(raw) is bytes, 'package comparison requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def pairs(items):
    result = {}
    for name, value in items:
        require(name not in result, 'duplicate package comparison field')
        result[name] = value
    return result


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete package comparison profile binding required')
    return result


def checked_catalog_additions(read):
    """Validate the already published constructor relation and complete metadata."""
    raw = read(CATALOG_PARENT)
    require(pin(raw) == CATALOG_PARENT_PIN,
            'complete constructor catalog source relation differs')
    selected = json.loads(raw, object_pairs_hook=pairs)
    require(canonical(selected) == raw
            and selected['schema'] == 'hepta.hia.current-constructor-consumer-sources.v1'
            and selected['profile'] == 'constructor-dispatch-v99'
            and selected['additions'] == CATALOG_ADDITION_PINS,
            'constructor catalog additions differ from their complete source relation')
    for name, expected in (CATALOG_ADDITION_PINS | SCALAR_NATIVE_INPUT_PINS
                           | SCALAR_AUTHORING_INPUT_PINS).items():
        require(pin(read(name)) == expected,
                'complete current catalog or authoring addition differs: ' + name)


def checked_retained_catalog_comparison(raw):
    """Read the exact public B comparison data, authored from public source A."""
    require(pin(raw) == CATALOG_COMPARISON_PIN,
            'complete retained public catalog comparison differs')
    value = json.loads(raw, object_pairs_hook=pairs)
    require(canonical(value) == raw and value['schema'] == SCHEMA
            and value['scope'] == 'EXACT_SIX_DEVELOPMENT_ADDITIONS_ONE_NATIVE_CATALOG_ADDITION_AND_RETAINED_OPTIONAL_COMPARISONS'
            and value['status'] == STATUS and value['qualification'] == QUALIFICATION
            and value['base_commit'] == BASE_COMMIT
            and value['source_base'] == CATALOG_COMPARISON_SOURCE_BASE
            and set(value['source_relations']) == set(COMPARISONS + CONTROLS),
            'retained public catalog comparison scope differs')
    for name, expected in SCALAR_CATALOG_BASE_PINS.items():
        require(value['source_relations'][name]['path'] == name
                and value['source_relations'][name]['after'] == expected,
                'complete retained catalog comparison endpoint differs: ' + name)
    return value


def scalar_catalog_predecessor(raw, *, cold):
    """Remove exactly five complete scalar inputs to the public whole catalog."""
    require(type(raw) is bytes, 'complete immutable scalar catalog required')
    value = json.loads(raw, object_pairs_hook=pairs)
    key = 'files' if cold else 'paths'
    fields = {'schema', 'mode', 'files'} if cold else {'schema', 'paths'}
    schema = ('hepta.hia.native-source-files.v1' if cold
              else 'hepta.hia.native-source-authority.v1')
    names = value.get(key) if type(value) is dict else None
    require(type(value) is dict and set(value) == fields and value['schema'] == schema
            and (not cold or value['mode'] == 'native_only')
            and type(names) is list and all(type(name) is str for name in names)
            and len(names) == CURRENT_NATIVE_SOURCE_COUNT - int(cold)
            and names == sorted(set(names)) and canonical(value) == raw
            and set(SCALAR_NATIVE_INPUT_PINS) <= set(names)
            and not set(SCALAR_AUTHORING_INPUT_PINS) & set(names)
            and ((CONTRACT not in names) if cold else (CONTRACT in names)),
            'complete current scalar catalog domain differs')
    parent = canonical(dict(value, **{key: [name for name in names
                                           if name not in SCALAR_NATIVE_INPUT_PINS]}))
    require(pin(parent) == SCALAR_CATALOG_BASE_PINS[COLD_FILES if cold else AUTHORITY],
            'complete public scalar catalog predecessor differs')
    before = json.loads(parent, object_pairs_hook=pairs)
    replay = canonical(dict(before, **{key: sorted([*before[key], *SCALAR_NATIVE_INPUT_PINS])}))
    require(replay == raw, 'complete scalar catalog forward replay differs')
    return parent


def checked_scalar_membership(authority, cold, manifest, source_files):
    """Keep the real five native and six host inputs in their declared domains."""
    from tools import hia_native_package_custody as custody
    native, host = set(SCALAR_NATIVE_INPUT_PINS), set(SCALAR_AUTHORING_INPUT_PINS)
    require(type(authority) is list and type(cold) is list
            and type(manifest) is bytes and type(source_files) is tuple
            and native <= set(authority) & set(cold)
            and not host & (set(authority) | set(cold))
            and not (native | host) & (set(custody.DEVELOPMENT_PACKAGE_SOURCES)
                                      | set(custody.OPTIONAL_TARGET_SOURCES)
                                      | set(custody.HOST_TRANSPORT_INCLUDES))
            and all(Path(name).suffix == '.py' for name in host),
            'scalar native and host package input domains differ')
    lines = manifest.decode('utf-8').splitlines()
    require(all(not line.strip() or line.startswith('#') or line.startswith('include ')
                for line in lines), 'current scalar package manifest is not explicit')
    for name in sorted(native | host):
        require(lines.count('include ' + name) == 1 and source_files.count(name) == 1,
                'current scalar input is not registered exactly once: ' + name)


def catalog_predecessor(raw, *, cold):
    """Replay the five scalar and one constructor additions as distinct layers."""
    raw = scalar_catalog_predecessor(raw, cold=cold)
    from tools import hia_native_final_source_profile as final
    require(type(raw) is bytes, 'complete immutable current catalog required')
    value = json.loads(raw, object_pairs_hook=pairs)
    key = 'files' if cold else 'paths'
    fields = {'schema', 'mode', 'files'} if cold else {'schema', 'paths'}
    schema = ('hepta.hia.native-source-files.v1' if cold
              else 'hepta.hia.native-source-authority.v1')
    names = value.get(key) if type(value) is dict else None
    require(type(value) is dict and set(value) == fields and value['schema'] == schema
            and (not cold or value['mode'] == 'native_only')
            and type(names) is list and all(type(name) is str for name in names)
            and len(names) == SCALAR_PARENT_SOURCE_COUNT - int(cold)
            and names == sorted(set(names)) and canonical(value) == raw
            and set(CATALOG_ADDITION_PINS) <= set(names)
            and ((CONTRACT not in names) if cold else (CONTRACT in names)),
            'complete current constructor catalog domain differs')
    parent = canonical(dict(value, **{key: [name for name in names
                                           if name not in CATALOG_ADDITION_PINS]}))
    expected = final.COLD_PIN if cold else final.AUTHORITY_PIN
    require(pin(parent) == {'bytes': expected[0], 'sha256': expected[1]},
            'complete retained final catalog endpoint differs')
    replay = canonical(dict(json.loads(parent),
                            **{key: sorted([*json.loads(parent)[key], *CATALOG_ADDITION_PINS])}))
    require(replay == raw, 'complete constructor catalog forward replay differs')
    return parent


def declarations(raw, name):
    nodes = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    require(len(nodes) == 1, 'one exact package declaration required: ' + name)
    node = nodes[0]
    if isinstance(node, ast.Call):
        require(isinstance(node.func, ast.Name) and node.func.id == 'frozenset'
                and len(node.args) == 1 and not node.keywords,
                'package declaration is not a literal frozen set')
        node = node.args[0]
    return ast.literal_eval(node)


def bodies(raw):
    lines = raw.splitlines(keepends=True)
    return {node.name: b''.join(lines[node.lineno - 1:node.end_lineno])
            for node in ast.parse(raw).body if isinstance(node, (ast.FunctionDef, ast.ClassDef))}


def compose_classifier(before):
    """The existing four borrowed and two primitive additions, byte for byte."""
    require(type(before) is bytes and not any(name.encode() in before for name in ADDITIONS),
            'package comparison classifier predecessor differs')
    anchor = b'    "tools/hia_core_unpack_transaction.S",\n'
    borrowed = ('selfhost_borrowed_adapter.hepta', 'selfhost_borrowed_packer.hepta',
                'selfhost_borrowed_projector.hepta')
    extra = b''.join(('    "examples/hia_bootstrap/' + name + '",\n').encode() for name in borrowed)
    extra += b'    "tools/hia_selfhost_borrowed_coordinator.S",\n'
    require(before.count(anchor) == 1, 'package comparison borrowed insertion differs')
    selected = before.replace(anchor, anchor + extra)
    anchor = b'DEVELOPMENT_PACKAGE_SOURCES = frozenset({\n'
    extra = (b'    # Explicit primitive frontend components are archived development sources.\n'
             b'    # The default public native owner uses its separate admitted 1934-source domain.\n'
             b'    "examples/hia_bootstrap/core_primitive_json_cli_packer.hepta",\n'
             b'    "examples/hia_bootstrap/core_primitive_json_frontend.hepta",\n')
    require(selected.count(anchor) == 1, 'package comparison primitive insertion differs')
    return selected.replace(anchor, anchor + extra)


class Comparison:
    def __init__(self, root=ROOT):
        self.current, self.support = reader._Capture(root), reader._Capture(ROOT)
        require(self.support.take(SELF) == _EXECUTED_SOURCE
                and history._read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
                'package comparison executing reader differs')
        raw = self.support.take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete package comparison profile is unbound or changed')
        selected = json.loads(raw, object_pairs_hook=pairs)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'scope', 'status', 'base_commit', 'source_base', 'additions',
            'parents', 'immutable', 'control_pins', 'reader_template', 'support',
            'source_relations', 'qualification'}
            and selected['schema'] == SCHEMA and selected['scope'] == SCOPE
            and selected['status'] == STATUS and selected['base_commit'] == BASE_COMMIT
            and selected['additions'] == list(ADDITIONS) and selected['parents'] == PARENTS
            and selected['immutable'] == IMMUTABLE and selected['control_pins'] == CONTROL_PINS
            and selected['qualification'] == QUALIFICATION
            and selected['reader_template'] == pin(template(_EXECUTED_SOURCE))
            and set(selected['support']) == {AUTHOR, TEST, DOCUMENT}
            and set(selected['source_relations']) == set(COMPARISONS + CONTROLS),
                'package comparison changed its complete source-only scope')
        for name, expected in (PARENTS | IMMUTABLE | selected['support']).items():
            require(pin(self.support.take(name)) == expected,
                    'complete package comparison support differs: ' + name)
        for module, name, executed in ((engine, 'tools/hia_audit_package_successor.py', engine.EXECUTED_SOURCE),
                                      (original, original.SELF, original._EXECUTED_SOURCE),
                                      (reader, reader.SELF, reader._EXECUTED_SOURCE),
                                      (history, history.SELF, history._EXECUTED_SOURCE)):
            require(Path(module.__file__).resolve() == ROOT / name
                    and history._read(ROOT / name)[0] == self.support.take(name) == executed,
                    'package comparison imported support differs: ' + name)
        checked_catalog_additions(self.current.take)
        self.physical, self.previous = {}, {}
        for name, row in selected['source_relations'].items():
            require(row['path'] == name, 'package comparison relation path differs')
            actual = self.current.take(name)
            prior = engine.project(actual, row, reverse=True)
            require(engine.project(prior, row, reverse=False) == actual,
                    'complete package comparison forward replay differs: ' + name)
            self.physical[name], self.previous[name] = actual, prior
        for name in (AUTHORITY, COLD_FILES):
            catalog_predecessor(self.physical[name], cold=name == COLD_FILES)
        legacy = json.loads(self.support.take(original.PROFILE), object_pairs_hook=pairs)
        for name in COMPARISONS:
            expected = (legacy['source_relations'][name]['current_source'] if name == SOURCE
                        else legacy['unchanged_inputs'][name])
            require(history.pin(self.previous[name]) == expected,
                    'package comparison selected another original endpoint: ' + name)
        for name in CONTROLS:
            require(pin(self.previous[name]) == CONTROL_PINS[name],
                    'package comparison complete original control differs: ' + name)
            old_classes = {n: v for n, v in bodies(self.previous[name]).items()
                           if n.endswith('Tests')}
            new_classes = {n: v for n, v in bodies(self.physical[name]).items()
                           if n.endswith('Tests')}
            require(old_classes == new_classes,
                    'package comparison changed an original complete test class: ' + name)
        require(declarations(self.previous[original.DEVELOPMENT], 'EXPECTED')
                == declarations(self.physical[original.DEVELOPMENT], 'EXPECTED'),
                'package comparison changed original EXPECTED')
        old_development = set(declarations(self.previous[SOURCE], 'DEVELOPMENT_PACKAGE_SOURCES'))
        new_development = set(declarations(self.physical[SOURCE], 'DEVELOPMENT_PACKAGE_SOURCES'))
        require(len(old_development) == 22 and len(new_development) == 28
                and new_development == old_development | set(ADDITIONS)
                and not old_development & set(ADDITIONS)
                and compose_classifier(self.previous[SOURCE]) == self.physical[SOURCE]
                and bodies(self.previous[SOURCE]) == bodies(self.physical[SOURCE]),
                'package comparison changed more than six constant development declarations')
        self.physical = MappingProxyType(dict(self.physical))
        self.previous = MappingProxyType(dict(self.previous))
        self.sources = MappingProxyType(dict(self.previous))
        self._sources = dict(self.previous)
        self.review = {
            'schema': SCHEMA, 'scope': SCOPE, 'status': STATUS,
            'profile': {'path': PROFILE, **PROFILE_PIN}, 'source_base': selected['source_base'],
            'actual_inputs': {name: pin(raw) for name, raw in self.physical.items()},
            'comparison_inputs': {name: pin(raw) for name, raw in self.previous.items()},
            'complete_inverse_and_forward_replay_verified': True,
            'original_development_count': 22, 'current_development_count': 28,
            'additional_development_paths': list(ADDITIONS),
            'scalar_native_additions': list(SCALAR_NATIVE_INPUT_PINS),
            'scalar_host_authoring_additions': list(SCALAR_AUTHORING_INPUT_PINS),
            'scalar_catalog_predecessor': dict(SCALAR_CATALOG_SOURCE_BASE),
            'qualification': dict(QUALIFICATION),
        }
        self._review = canonical(self.review)
        self.verify()

    def verify(self):
        require(dict(self.sources) == self._sources and self.previous == self._sources
                and canonical(self.review) == self._review,
                'package comparison source view or review changed')
        for name, raw in self.physical.items():
            require(self.current.take(name) == raw,
                    'package comparison physical source changed: ' + name)
        self.current.verify()
        self.support.verify()


@contextmanager
def retained_optional_view(root=ROOT, *, extra=()):
    """Materialize only named comparison data, never a release or native image."""
    selected = Comparison(root)
    legacy = json.loads(selected.support.take(original.PROFILE), object_pairs_hook=pairs)
    suffix = json.loads(selected.support.take('tests/fixtures/hia_authoring_source_suffix_v1.json'))
    allowed = set(suffix['source_relations']) | {original.DEVELOPMENT}
    require(set(extra) <= allowed, 'package comparison requested an unlisted extra input')
    names = {original.SELF, original.PROFILE, *legacy['source_relations'],
             *legacy['unchanged_inputs'], *legacy['support_sources'], *original.ADDITIONS, *extra}
    prepared = {}
    for name in sorted(names):
        actual = selected.current.take(name)
        prepared[name] = selected.previous.get(name, actual)
    selected.verify()
    with TemporaryDirectory(prefix='hia-retained-package-comparison-') as directory:
        stage = Path(directory).resolve()
        for name, raw in prepared.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(0o644)
        materialized = reader._Capture(stage)
        for name, raw in prepared.items():
            require(materialized.take(name) == raw,
                    'materialized package comparison differs: ' + name)
        try:
            yield stage, selected
        finally:
            materialized.verify()
            selected.verify()


def project(raw, *, reverse=False, root=ROOT):
    """Compose six development additions with the unchanged optional relation."""
    pin(raw)
    with retained_optional_view(root) as (stage, selected):
        if reverse:
            require(raw == selected.physical[SOURCE], 'complete current package classifier differs')
            return original.project(selected.previous[SOURCE], reverse=True, root=stage)
        result = original.project(raw, root=stage)
        require(result == selected.previous[SOURCE], 'complete retained package classifier differs')
        return selected.physical[SOURCE]


def retained_source(root, name):
    with retained_optional_view(root, extra=(name,)) as (stage, selected):
        return original.retained_source(stage, name)


class RetainedOptionalSuite(unittest.TestSuite):
    """Run every unchanged optional control against its explicit original data."""
    def __init__(self, suite, namespace):
        super().__init__([suite])
        self.namespace = namespace
        self.review = None

    def run(self, result, debug=False):
        namespace = self.namespace
        source_root, original_module = namespace['ROOT'], namespace['successor']
        require(Path(namespace['__file__']).resolve() == ROOT / original.TEST
                and Path(source_root) == ROOT and original_module is original,
                'retained optional suite selected another actual test module')
        with retained_optional_view(source_root) as (stage, selected):
            def selected_project(raw, *, reverse=False, root=stage):
                return original.project(raw, reverse=reverse, root=root)
            proxy = SimpleNamespace(**dict(vars(original), project=selected_project))
            namespace['ROOT'], namespace['successor'] = stage, proxy
            try:
                super().run(result, debug=debug)
            finally:
                selected_scope = namespace['ROOT'] == stage and namespace['successor'] is proxy
                namespace['ROOT'], namespace['successor'] = source_root, original_module
                require(selected_scope, 'retained optional test input selection changed')
            self.review = dict(selected.review, input_domain='EXPLICIT_RETAINED_OPTIONAL_TEST_DATA')
        return result


def retained_optional_suite(suite, namespace):
    selected = RetainedOptionalSuite(suite, namespace)
    require(selected.countTestCases() == suite.countTestCases(),
            'retained optional suite changed the original test count')
    return selected


def current_inventory_observation(root=ROOT):
    """Observe actual package data and the real contract gate without qualification."""
    from tools import hia_native_package_custody as custody
    from tools import build_hia_json_preflight as preflight
    from tools.hia_selfhost_contract import SOURCE_FILES
    require(Path(root).resolve(strict=True) == ROOT and preflight.ROOT == ROOT,
            'current package observation requires the actual executing checkout')
    selected = Comparison(root)
    capture = selected.current
    require(capture.take(SOURCE) == custody.SELF_BYTES,
            'current package classifier differs from executing source')
    authority = json.loads(capture.take(AUTHORITY), object_pairs_hook=pairs)['paths']
    cold = json.loads(capture.take(COLD_FILES), object_pairs_hook=pairs)['files']
    require(len(authority) == len(set(authority)) == CURRENT_NATIVE_SOURCE_COUNT
            and len(cold) == len(set(cold)) == CURRENT_NATIVE_SOURCE_COUNT - 1
            and set(authority) == set(cold) | {CONTRACT},
            'current package catalog source-only domain differs')
    expected = set(declarations(selected.sources[original.DEVELOPMENT], 'EXPECTED')) | set(ADDITIONS)
    require(set(custody.DEVELOPMENT_PACKAGE_SOURCES) == expected
            and not expected & (set(authority) | set(custody.OPTIONAL_TARGET_SOURCES)
                                | set(custody.HOST_TRANSPORT_INCLUDES)),
            'current development sources overlap another source domain')
    manifest = capture.take('MANIFEST.in')
    capture.take('tools/hia_selfhost_contract.py')
    checked_scalar_membership(authority, cold, manifest, SOURCE_FILES)
    lines = manifest.decode().splitlines()
    names = [custody._name(line[8:]) for line in lines if line.startswith('include ')]
    require(all(not line.strip() or line.startswith('#') or line.startswith('include ') for line in lines),
            'current package manifest is not explicit')
    for name in sorted(expected):
        require(lines.count('include ' + name) == 1 and SOURCE_FILES.count(name) == 1,
                'current development source is not registered exactly once: ' + name)
        capture.take(name)
    outside = {name for name in names if Path(name).suffix in custody.PACKAGE_SOURCE_SUFFIXES
               and name not in authority and name not in custody.HOST_TRANSPORT_INCLUDES
               and name not in custody.OPTIONAL_TARGET_SOURCES}
    require(outside == expected, 'current package source classification is incomplete')
    contract_raw = capture.take(CONTRACT)
    for name in ('tools/build_hia_json_preflight.py', 'tools/hia_release_contract.py'):
        capture.take(name)
    # This is the real public source-map admission. A source-only comparison
    # must never substitute a map for it or turn its rejection into admission.
    try:
        live = preflight.current_sources()
    except ValueError as error:
        require(str(error) == 'release source contract differs from the current source closure',
                'current package contract gate failed for another reason: ' + str(error))
        contract_status, reason = 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT', str(error)
    else:
        require(set(live) == set(authority), 'admitted current source map differs from authority')
        contract_status, reason = 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED', None
    selected.verify()
    return {'schema': SCHEMA + '.current-observation', 'status': STATUS,
            'development_count': len(expected), 'additional_development_paths': list(ADDITIONS),
            'scalar_native_additions': list(SCALAR_NATIVE_INPUT_PINS),
            'scalar_host_authoring_additions': list(SCALAR_AUTHORING_INPUT_PINS),
            'native_source_count': len(authority), 'cold_source_count': len(cold),
            'retained_contract_source_count': len(json.loads(contract_raw)['source_identity']['files']),
            'contract_status': contract_status, 'contract_refusal': reason,
            'physical_source_count': len(capture.files), 'qualification': dict(QUALIFICATION)}
