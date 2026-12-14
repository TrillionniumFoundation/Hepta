"""Observe all 216 merged native resources through actual production reads.

The original observer stays unchanged; the selected complete function has a
checked AST inverse. Seventeen added sources have explicit real runtime owners.
This source observation grants no installed or native execution qualification.
"""
from __future__ import annotations

import ast
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
from importlib import import_module
from types import CodeType

from hepta import hia_agent_contract as contract
from tests import hia_native_resource_bindings as original
from tools import hia_native_final_component_package as package

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/hia_current_resource_binding_scope_v3.py'
TEST = 'tests/test_hia_current_encoder_caller_v3.py'
OBSERVER = 'tests/hia_native_resource_bindings.py'
AGENT = 'hepta/hia_agent_contract.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = {'bytes': 20827, 'sha256': '25bc4b9c1fbec9a583eeaa3a0bfb67ba592ba7fea5dce743220a70d2d0221a7b'}
METHOD = 'test_complete_source_binding_map_matches_each_actual_runtime_bridge'
ROLE_METHOD = 'test_source_builder_roles_remain_closed_and_compiler_data_remains_packaged'
CALLER = 'tests/hia_current_caller_input_profile.py'
SOLVER = 'tests/hia_retained_solver_contract_data.py'
COMPILER_INPUTS = (
    'examples/hia_bootstrap/core_json_cli_packer.hepta',
    'examples/hia_bootstrap/selfhost_aarch64.hepta',
)
RETAINED_ADDITIONS = (
    'docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json',
    'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json',
    'examples/hia_bootstrap/core_cli/register_relay.hepta',
    'examples/hia_bootstrap/core_public_json_cli_packer.hepta',
    'examples/hia_bootstrap/core_public_json_frontend.hepta',
    'examples/hia_bootstrap/core_typed_workspace.hepta',
    'examples/hia_bootstrap/core_typed_workspace_json.hepta',
    'examples/hia_bootstrap/core_typed_workspace_materializer.hepta',
    'examples/hia_bootstrap/core_typed_workspace_projector.hepta',
)
MERGED_RUNTIME_BINDINGS = (
    ('examples/hia_bootstrap/arm64_encoding.hepta', 'hepta.hia_arm64_encoding_native', None),
    ('examples/hia_bootstrap/arm64_object_container.hepta', 'hepta.hia_arm64_object_container_native', None),
    ('examples/hia_bootstrap/arm64_scalar_lowering.hepta', 'hepta.hia_arm64_scalar_lowering_native', None),
    ('examples/hia_bootstrap/arm64_scalar_packet.hepta', 'hepta.hia_arm64_scalar_packet_native', None),
    ('examples/hia_bootstrap/scalar_module_object.hepta', 'hepta.hia_scalar_module_object_native', 'object'),
    ('examples/hia_bootstrap/elf_static_linker.hepta', 'hepta.hia_scalar_module_object_native', 'linker'),
    ('examples/hia_bootstrap/scalar_helper_module_object.hepta', 'hepta.hia_scalar_module_object_native', 'helper-object'),
    ('examples/hia_bootstrap/scalar_helper_module_frontend.hepta', 'hepta.hia_scalar_helper_module_frontend_native', None),
    ('examples/hia_bootstrap/borrowed_module_object.hepta', 'hepta.hia_borrowed_module_native', 'borrowed-object'),
    ('examples/hia_bootstrap/borrowed_module_frontend.hepta', 'hepta.hia_borrowed_module_native', 'borrowed-module-frontend'),
    ('examples/hia_bootstrap/borrowed_module_linker.hepta', 'hepta.hia_borrowed_module_native', 'borrowed-linker'),
    ('examples/hia_bootstrap/borrowed_write_module_object.hepta', 'hepta.hia_borrowed_write_native', 'borrowed-write-object'),
    ('examples/hia_bootstrap/borrowed_write_module_frontend.hepta', 'hepta.hia_borrowed_write_native', 'borrowed-write-module-frontend'),
    ('examples/hia_bootstrap/borrowed_write_module_linker.hepta', 'hepta.hia_borrowed_write_native', 'borrowed-write-linker'),
    ('examples/hia_bootstrap/borrowed_cfg_module_object.hepta', 'hepta.hia_borrowed_cfg_native', 'borrowed-cfg-object'),
    ('examples/hia_bootstrap/borrowed_cfg_module_frontend.hepta', 'hepta.hia_borrowed_cfg_native', 'borrowed-cfg-module-frontend'),
    ('examples/hia_bootstrap/borrowed_cfg_module_linker.hepta', 'hepta.hia_borrowed_cfg_native', 'borrowed-cfg-linker'),
)
MERGED_ADDITIONS = tuple(row[0] for row in MERGED_RUNTIME_BINDINGS)
ADDITIONS = RETAINED_ADDITIONS + MERGED_ADDITIONS
ROLES = (
    'NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES', 'COMPILER_BUILD_FILES',
    'SCALAR_LEAF_BUILD_FILES', 'OBJECT_VALIDATION_FILES',
    'PUBLICATION_BUILD_FILES', 'BACKEND_BUILD_FILES', 'EMITTER_BUILD_FILES',
    'BYTE_WRAPPER_BUILD_FILES', 'MACHINE_OBJECT_BUILD_FILES',
    'EXECUTION_OBSERVATION_BUILD_FILES', 'CONTINUATION_BUILD_FILES',
    'TYPED_PROGRAM_BUILD_FILES',
)
SCOPE = 'CURRENT_216_SOURCE_BRIDGES_AND_ACTUAL_IDENTITY_SERIALIZATION'
require, pin = package.require, package.pin


def _dump(node):
    return ast.dump(node, include_attributes=False)


def _replace(tree, before, after):
    old, new = ast.parse(before).body, ast.parse(after).body
    matches = []
    for parent in ast.walk(tree):
        for _, body in ast.iter_fields(parent):
            if type(body) is list:
                for index, node in enumerate(body):
                    if isinstance(node, ast.stmt) and _dump(node) == _dump(old[0]):
                        require([_dump(item) for item in body[index:index + len(old)]]
                                == [_dump(item) for item in old],
                                'complete resource observer selection statements differ')
                        matches.append((body, index))
    require(len(matches) == 1, 'one complete resource observer selection required')
    body, index = matches[0]
    body[index:index + len(old)] = deepcopy(new)


def program(raw):
    require(pin(raw) == ORIGINAL_PIN, 'complete original resource observer differs')
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)
             and node.name == 'observe_native_source_bindings']
    require(len(nodes) == 1, 'one complete original resource observer function required')
    before = ast.Module(body=nodes, type_ignores=[])
    selected = deepcopy(before)
    changes = (
        ('assert len(CUSTODY_NATIVE_RESOURCES) == 138',
         'assert len(CUSTODY_NATIVE_RESOURCES) == 108'),
        ('assert len(declared) == len(set(declared)) == 246',
         'assert len(declared) == len(set(declared)) == 216'),
        ('assert name not in resolved, name',
         'assert _observed_current_counts[name] < _expected_current_counts[name], name\n'
         '_observed_current_counts[name] += 1\n'
         'assert name not in resolved or resolved[name] == source, name'),
        ('assert set(resolved) == set(reads) == set(declared)',
         'assert set(resolved) == set(reads) == set(declared)\n'
         'assert _observed_current_counts == _expected_current_counts'),
    )
    for old, new in changes:
        _replace(selected, old, new)
    restored = deepcopy(selected)
    for old, new in reversed(changes):
        _replace(restored, new, old)
    require(_dump(restored) == _dump(before),
            'complete original resource observer function inverse differs')
    return selected


def _literal(raw, name):
    nodes = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    require(len(nodes) == 1, 'one complete resource declaration required: ' + name)
    return ast.literal_eval(nodes[0])


def _function_matches(raw, function):
    compiled = compile(raw, function.__code__.co_filename, 'exec', dont_inherit=True)
    matches = [code for code in compiled.co_consts if isinstance(code, CodeType)
               and code.co_name == function.__name__]
    require(len(matches) == 1 and function.__code__ == matches[0],
            'loaded resource observer or identity producer code differs from complete source')


class CurrentResourceObserver:
    def __init__(self, root=ROOT, *, read=None):
        self.selected = package.Selection(root, read)
        self.root = self.selected.root
        require(self.root == ROOT == package.ROOT,
                'current resource observer selected another physical source root')
        require(self.selected.base_read(SELF) == EXECUTED_SOURCE,
                'executing current resource observer differs')
        self.selected.base_read(TEST)
        self.old_source = self.selected.base_read(OBSERVER)
        self.agent_source = self.selected.base_read(AGENT)
        require(pin(self.old_source) == ORIGINAL_PIN
                and Path(original.__file__).resolve() == self.root / OBSERVER
                and Path(contract.__file__).resolve() == self.root / AGENT
                and contract.ROOT == self.root,
                'current resource observer or producer module origin differs')
        self.old_function = original.observe_native_source_bindings
        _function_matches(self.old_source, self.old_function)
        _function_matches(self.agent_source, contract.installation_manifest)
        for name in ('LEGACY_RUNTIME_RESOURCES', 'ADDED_RUNTIME_RESOURCES',
                     'CUSTODY_NATIVE_RESOURCES', 'EXPECTED_BUNDLED_SOURCE_BINDINGS'):
            require(getattr(original, name) == _literal(self.old_source, name),
                    'original resource declaration differs from its complete source: ' + name)
        require(RETAINED_ADDITIONS == _literal(EXECUTED_SOURCE, 'RETAINED_ADDITIONS')
                and MERGED_RUNTIME_BINDINGS == _literal(EXECUTED_SOURCE, 'MERGED_RUNTIME_BINDINGS')
                and MERGED_ADDITIONS == tuple(row[0] for row in MERGED_RUNTIME_BINDINGS)
                and ADDITIONS == RETAINED_ADDITIONS + MERGED_ADDITIONS
                and ROLES == _literal(EXECUTED_SOURCE, 'ROLES'),
                'current resource selection declarations changed')
        runtime = (*original.LEGACY_RUNTIME_RESOURCES, *original.ADDED_RUNTIME_RESOURCES)
        retired = set(original.CUSTODY_NATIVE_RESOURCES) & set(package.native.RETIRED)
        self.custody = tuple(name for name in original.CUSTODY_NATIVE_RESOURCES
                             if name not in retired) + ADDITIONS
        require(len(runtime) == len(set(runtime)) == 108 and len(retired) == 56
                and not set(runtime).intersection(package.native.RETIRED)
                and len(self.custody) == len(set(self.custody)) == 108,
                'current resource runtime, retirement or custody domain differs')
        public_agent = self.selected.retained_read('public', AGENT)
        public_native = package.lineage.literal_inventory(public_agent, 'NATIVE_SOURCE_FILES')
        old_declared = set((*runtime, *original.CUSTODY_NATIVE_RESOURCES))
        final_native = package.lineage.literal_inventory(
            self.selected.retained_read('final', AGENT), 'NATIVE_SOURCE_FILES')
        require(old_declared <= set(public_native)
                and set(public_native) - old_declared == set(RETAINED_ADDITIONS) - set(package.native.ADDITIONS)
                and set(final_native) == (set(public_native) - retired) | set(package.native.ADDITIONS)
                and len(set(public_native) - old_declared) == 7
                and len(package.native.ADDITIONS) == 2
                and not old_declared.intersection(ADDITIONS)
                and len(MERGED_ADDITIONS) == len(set(MERGED_ADDITIONS)) == 17
                and not set(MERGED_ADDITIONS).intersection(final_native),
                'current resource additions differ from the complete public and final contracts')
        roles = {name: package.lineage.literal_inventory(self.agent_source, name) for name in ROLES}
        require(all(getattr(contract, name) == values for name, values in roles.items()),
                'loaded current resource roles differ from their complete source')
        self.names = (*runtime, *self.custody)
        require(len(self.names) == len(set(self.names)) == 216
                and set(roles['NATIVE_SOURCE_FILES']) == set(self.names)
                and set(self.names) == set(final_native) | set(MERGED_ADDITIONS)
                and len(roles['NATIVE_SOURCE_FILES']) == 216,
                'complete actual current resource inventory differs')
        authority = json.loads(self.selected.base_read(package.native.AUTHORITY))['paths']
        require(set(self.names) <= set(authority),
                'current resource escaped the separately declared native authority')
        self.expected = Counter(name for names in roles.values() for name in names
                                if name in self.names)
        require(set(self.expected) == set(self.names) and sum(self.expected.values()) == 232,
                'complete production resource lookup multiplicities differ')
        self.bridges = []
        for name, module_name, key in MERGED_RUNTIME_BINDINGS:
            module = import_module(module_name)
            source = module.SOURCE if key is None else module.SOURCES[key]
            require(source == self.root / name and source.is_file(),
                    'merged native bridge selected another physical source: ' + name)
            module_path = Path(module.__file__).resolve().relative_to(self.root).as_posix()
            self.selected.base_read(module_path)
            self.bridges.append((name, module, key, source, module_path))
        self.bridges = tuple(self.bridges)
        self.source_pins = {name: pin(self.selected.base_read(name)) for name in self.names}
        self._initial = (self.names, self.custody, self.bridges, tuple(sorted(self.expected.items())),
                         package.canonical(self.source_pins))
        self._old_namespace = package.custody._namespace(original)
        self._agent_namespace = package.custody._namespace(contract)
        self.calls = 0
        self._record = None
        self._sealed_record = None
        self.verify()

    def verify(self):
        require((self.names, self.custody, self.bridges, tuple(sorted(self.expected.items())),
                 package.canonical(self.source_pins)) == self._initial,
                'complete current resource observation domain changed')
        require(type(self.calls) is int
                and ((self.calls == 0 and self._record is None and self._sealed_record is None)
                     or (self.calls == 1 and self._record is not None
                         and package.canonical(self._record) == self._sealed_record)),
                'complete current resource observation record changed')
        package.custody._verify_namespace(original, self._old_namespace)
        package.custody._verify_namespace(contract, self._agent_namespace)
        _function_matches(self.old_source, self.old_function)
        _function_matches(self.agent_source, contract.installation_manifest)
        for name, module, key, source, module_path in self.bridges:
            actual = module.SOURCE if key is None else module.SOURCES[key]
            require(actual == source == self.root / name
                    and Path(module.__file__).resolve() == self.root / module_path,
                    'merged native bridge source owner changed: ' + name)
            self.selected.base_read(module_path)
        for name, expected in self.source_pins.items():
            require(pin(self.selected.base_read(name)) == expected,
                    'actual current resource changed during observation: ' + name)
        self.selected.verify()

    def observe(self, resource_root, bundled):
        self.verify()
        require(self.calls == 0, 'current resource observation already completed')
        require(Path(resource_root).resolve(strict=True) == self.root
                and bundled == _literal(self.old_source, 'EXPECTED_BUNDLED_SOURCE_BINDINGS'),
                'actual resource root or complete runtime bundle binding differs')
        counts = Counter()
        namespace = dict(vars(original), CUSTODY_NATIVE_RESOURCES=self.custody,
                         _observed_current_counts=counts, _expected_current_counts=self.expected)
        exec(compile(ast.fix_missing_locations(program(self.old_source)),
                     '<explicit-current-216-resource-observer>', 'exec'), namespace)
        try:
            observed = namespace['observe_native_source_bindings'](self.root, bundled)
            require(set(observed) == set(self.names) and counts == self.expected,
                    'complete actual current resource observation differs')
            self.calls += 1
            self._record = {
                'scope': SCOPE, 'original_runtime_resources': 108,
                'additional_runtime_sources': 17, 'other_custody_resources': 91,
                'observed_resources': len(observed), 'physical_resource_lookups': sum(counts.values()),
                'source_pins': deepcopy(self.source_pins),
                'lookup_multiplicities': dict(counts),
                'complete_original_function_ast_inverse_verified': True,
                'old_246_controls_execution_claimed': False,
                'physical_capture_rewritten': False,
                'whole_native_delivery_qualified': False, 'installed_worker_qualified': False,
            }
            self._sealed_record = package.canonical(self._record)
            return observed
        finally:
            self.verify()

    def report(self):
        self.verify()
        require(self.calls == 1 and self._record is not None,
                'one complete actual current resource observation required')
        return deepcopy(self._record)
