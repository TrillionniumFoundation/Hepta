"""Current native source selection with a complete, separate stage-38 comparison.

The native authority and release table describe the current physical checkout.
The unchanged scalar-leaf readers receive only the explicitly named ad80 Git
data in a separate tree. Only a fresh native producer and matching cold gate can
qualify the derived current contract.
"""
from __future__ import annotations
import argparse
import ast
import base64
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_cli_custody_source_gate as physical
from tools import hia_native_final_consumer_successor as lineage
from tools import hia_native_final_component_package as package
from tools import hia_native_encoder_source_successor as identity
from tools import hia_audit_package_successor as splices
from tools import hia_scalar_leaf_native_prepare as leaf
from tools import hia_selfhost_process_owner as process_owner

SELF = 'tools/hia_native_continuation_source.py'
AUTHOR = 'tools/generate_hia_native_continuation_source.py'
PREPARE = 'tools/hia_native_continuation_prepare.py'
OBSERVER = 'tools/capture_hia_native_continuation_source_manifest.py'
TEST = 'tests/test_hia_native_continuation_source.py'
PREPARE_TEST = 'tests/test_hia_native_continuation_prepare.py'
REGISTRATION_TEST = 'tests/test_hia_native_continuation_registration.py'
REGISTRATION_RETAINED_TEST = 'tests/test_hia_native_continuation_registration_retained.py'
IDEMPOTENT_AUTHOR = 'tools/hia_native_continuation_idempotent_author.py'
IDEMPOTENT_AUTHOR_TEST = 'tests/test_hia_native_continuation_idempotent_author.py'
FIXTURE = 'tests/fixtures/hia_native_continuation_source_v1.json'
ARCHIVE = 'tests/fixtures/hia_native_continuation_retained_v1.json.gz'
PROFILE_PIN = {'bytes': 1250587, 'sha256': '4dea3f5ce965ea841c4b3f0fb9a88b64c5f70a448266f9e86b7282df1ae8ad36'}
BASE_HEAD = 'ad80d119f23ee2b2397df896daadff71a930fe84'
SCHEMA = 'hepta.hia.native-continuation-source.v1'
PROFILE = 'native-continuation-explicit-source-v1'
AUTHORITY, COLD, CONTRACT = leaf.AUTHORITY, leaf.COLD, leaf.CONTRACT
TABLE, CATALOG, OWNER = leaf.TABLE, leaf.CATALOG, leaf.OWNER
DEPENDENCIES = 'tools/hia_native_release_dependencies.py'
AUTHOR_NAMES = (CATALOG, OWNER, DEPENDENCIES)
ORIGINAL_TEST = 'tests/test_hia_scalar_leaf_native_prepare.py'
COMPILER_SUPPORT = (
    'tools/hia_current_compiler_source_successor.py',
    'tools/generate_hia_current_compiler_source_successor.py',
    'tools/qualify_hia_current_release_toolchain.py',
    'tools/hia_current_release_toolchain_binding.py',
    'tools/generate_hia_current_release_toolchain_binding.py',
    'tests/test_hia_current_compiler_source_successor.py',
    'tests/test_hia_current_release_toolchain_binding.py',
    'tests/fixtures/hia_current_compiler_source_successor_v1.json',
    'docs/HIA_CURRENT_RELEASE_TOOLCHAIN_BINDING_V1.json',
    'docs/HIA_CURRENT_RELEASE_TOOLCHAIN_CONSTRUCTION_V1.json',
)
SUPPORT = (AUTHOR, PREPARE, OBSERVER, TEST, PREPARE_TEST,
           'tests/test_hia_native_collection_capacity.py', REGISTRATION_TEST,
           REGISTRATION_RETAINED_TEST, IDEMPOTENT_AUTHOR, IDEMPOTENT_AUTHOR_TEST,
           *COMPILER_SUPPORT,
           '.github/workflows/hia-core.yml',
           '.github/workflows/hia-native-record.yml',
           'docs/HIA_CURRENT_RECORD_BOOTSTRAP.md',
           'docs/HIA_MAIN_SOURCE_DOMAINS.md',
           'tests/test_hia_current_arm64_target_dispatch.py',
           'tests/test_hia_current_verified_record_bootstrap_source.py',
           'tests/test_hia_main_source_domains.py',
           'tools/qualify_hia_arm64_pipeline.py',
           'tools/qualify_hia_current_arm64_components.py',
           'tools/qualify_hia_current_verified_record_bootstrap.py',
           'tools/qualify_hia_main_source_domains.py',
           'tools/qualify_hia_mcp_job_bridge_current.py',
           'tools/qualify_hia_mcp_selfhost_profile.py',
           'tools/qualify_hia_worker_compiler_product.py',
           'tools/qualify_hia_worker_compiler_selection.py',
           'tests/test_hia_retained_record_bootstrap_source.py',
           'tools/qualify_hia_retained_record_bootstrap_source.py',
           'tools/qualify_hia_current_ndu_compiler_binding.py',
           'docs/HIA_CURRENT_NDU_COMPILER_CONSTRUCTION_V1.json',
           'docs/HIA_CURRENT_NDU_COMPILER_NATIVE_CALLS_V1.json',
           'docs/HIA_CURRENT_NDU_COMPILER_BINDING_V1.json',
           'docs/HIA_CURRENT_NDU_PACKAGE_POLICY_V1.json',
           'tests/test_hia_current_ndu_compiler_binding.py',
           'tools/generate_hia_current_ndu_compiler_binding.py',
           'tools/hia_current_ndu_compiler_binding.py',
           'tools/qualify_hia_current_ndu_package_policy.py',
           'tests/test_hia_agent_schema_null_literals.py',
    'tools/qualify_hia_current_public_proof_binding.py',
    'docs/HIA_CURRENT_PUBLIC_PROOF_CONSTRUCTION_V1.json',
    'docs/HIA_CURRENT_PUBLIC_PROOF_NATIVE_CALLS_V1.json',
    'docs/HIA_CURRENT_PUBLIC_PROOF_SOURCE_IDENTITIES_V1.json',
    'tools/hia_current_public_proof_binding.py',
    'tools/generate_hia_current_public_proof_binding.py',
    'docs/HIA_CURRENT_PUBLIC_PROOF_BINDING_V1.json',
    'tests/test_hia_current_public_proof_binding.py',
    'tools/qualify_hia_current_public_proof_consumers.py',
    'docs/HIA_CURRENT_PUBLIC_PROOF_CONSUMERS_V1.json',
    'docs/HIA_CURRENT_PUBLIC_PROOF_CONSUMER_NATIVE_CALLS_V1.json',
    'tools/qualify_hia_current_shared_source_stages.py',
    'tests/test_hia_mcp_catalog_bounded_keys.py',
    'tools/hia_current_llvm_public_component_layout.py',
    'docs/HIA_CURRENT_LLVM_PUBLIC_COMPONENT_LAYOUT_V1.json',
    'tools/qualify_hia_current_llvm_component_layout.py',
    'tools/qualify_hia_current_mcp_service_session.py',
    'tests/test_hia_current_mcp_service_session_source.py',
    'tools/hia_current_llvm_component_identity.py',
    'docs/HIA_CURRENT_LLVM_COMPONENT_LAYOUT_NATIVE_V1.json',
    'tools/hia_current_shared_stage_binding.py',
    'tools/generate_hia_current_shared_stage_binding.py',
    'docs/HIA_CURRENT_SHARED_STAGE_BINDING_V1.json',
    'docs/HIA_CURRENT_SHARED_STAGES_NATIVE_V1.json',
    'tests/test_hia_current_shared_stage_binding.py',
    'tests/fixtures/hia_current_continuation_shared_source_v1.json',
    'tests/test_hia_current_continuation_shared_source.py',
    'tools/hia_current_continuation_shared_source.py',
    'tools/qualify_hia_current_generation_sidecar.py',
    'tools/hia_current_generation_sidecar_binding.py',
    'tools/generate_hia_current_generation_sidecar_binding.py',
    'tests/test_hia_current_generation_sidecar_binding.py',
    'docs/HIA_CURRENT_GENERATION_SIDECAR_CONSTRUCTION_V1.json',
    'docs/HIA_CURRENT_GENERATION_SIDECAR_BINDING_V1.json',
)
READERS = (physical, lineage, package, identity, splices, leaf, process_owner)
PACKAGE_SCOPE = ('Selection', 'extend_caller_profile', 'current_sdist_support')
READER_BYTES = {Path(module.__file__).relative_to(ROOT).as_posix():
                Path(module.__file__).read_bytes() for module in READERS}
QUALIFICATION = {
    'physical_current_capture_rewritten': False,
    'original_tests_or_readers_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_claimed': False,
    'whole_cold_qualified': False,
    'whole_native_delivery_qualified': False,
}
PENDING = {'schema': SCHEMA, 'status': 'PENDING_NATIVE_DOMAIN_FREEZE',
           'historical_head': BASE_HEAD, 'qualification': QUALIFICATION}
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = lineage.require, lineage.pin, lineage.canonical


def template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one native continuation source binding required')
    return result


def original_ids(raw):
    tree = ast.parse(raw)
    result = []
    for owner in sorted((node for node in tree.body if isinstance(node, ast.ClassDef)),
                        key=lambda node: node.name):
        for name in sorted(node.name for node in owner.body
                           if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')):
            result.append(ORIGINAL_TEST[:-3].replace('/', '.') + '.' + owner.name + '.' + name)
    require(len(result) == len(set(result)) == 18,
            'complete original stage-38 test inventory differs')
    return result


def historical_names(index, read):
    observed = set()
    def original(name):
        require(name in index, 'original native reader requested an absent Git input: ' + name)
        observed.add(name)
        return read(name)
    names = set(physical.source_names(index, original('tools/hia_selfhost_contract.py'), original('MANIFEST.in')))
    selected = leaf.relation(original)
    native_paths, cold_paths = complete_native(original(AUTHORITY), original(COLD))
    require(len(native_paths) == 1890 and len(cold_paths) == 1889,
            'complete original native authority differs')
    names.update(native_paths)
    names.update(observed)
    for field in ('retained_reads', 'retained_dependencies', 'retained_selection'):
        names.update(selected[field])
    require(names <= set(index) and ORIGINAL_TEST in names and leaf.SELF in names and leaf.FIXTURE in names,
            'complete original stage-38 source scope is absent')
    return sorted(names)


def complete_native(authority_raw, cold_raw):
    authority = json.loads(authority_raw, object_pairs_hook=lineage._object)
    cold = json.loads(cold_raw, object_pairs_hook=lineage._object)
    require(type(authority) is dict and set(authority) == {'schema', 'paths'}
            and authority['schema'] == 'hepta.hia.native-source-authority.v1'
            and type(cold) is dict and set(cold) == {'schema', 'mode', 'files'}
            and cold['schema'] == 'hepta.hia.native-source-files.v1'
            and cold['mode'] == 'native_only', 'complete native source catalogs differ')
    paths, files = authority['paths'], cold['files']
    require(type(paths) is list and type(files) is list
            and all(type(name) is str for name in (*paths, *files))
            and paths == sorted(set(paths)) and files == sorted(set(files))
            and paths == sorted([*files, CONTRACT]),
            'native authority and complete cold inventory differ')
    for name in paths:
        lineage.relative(name)
    return paths, files


def author_predecessor(name, baseline, selected):
    require(name in AUTHOR_NAMES, 'undeclared native continuation author')
    if name == DEPENDENCIES:
        require(pin(baseline) == identity.pair(leaf.workspace.PINS['dependencies']),
                'complete stage-38 dependencies author differs from the original workspace pin')
        return baseline
    return leaf.predecessor(baseline, name, selected)


def verify_author_relations(rows, current, retained, selected):
    require(type(rows) is dict and set(rows) == set(AUTHOR_NAMES),
            'complete native author relation inventory differs')
    for name in AUTHOR_NAMES:
        row = rows[name]
        actual = current(name)
        original = author_predecessor(name, retained(name), selected)
        require(row['path'] == name and splices.project(actual, row, reverse=True) == original
                and splices.project(original, row, reverse=False) == actual,
                'native author inverse does not compose through the real stage-38 bytes')


def package_loaded_functions(raw, bindings):
    """Check every original body using explicitly held package binding objects."""
    from hepta import hia_loaded_source as loaded
    require(set(bindings) == set(vars(package)), 'complete package binding inventory differs')
    code = compile(raw, package.__file__, 'exec', dont_inherit=True,
                   optimize=sys.flags.optimize)
    codes = {item.co_name: item for item in code.co_consts if type(item) is CodeType}

    def check(function, expected, decorators):
        if isinstance(function, (staticmethod, classmethod)):
            function = function.__func__
        if decorators:
            require(len(decorators) == 1 and isinstance(decorators[0], ast.Name)
                    and decorators[0].id == 'contextmanager', 'undeclared package source decorator')
            wrapped = getattr(function, '__wrapped__', None)
            reference = contextmanager(lambda: None)
            require(type(function) is FunctionType and function.__closure__ is not None
                    and len(function.__closure__) == 1
                    and function.__closure__[0].cell_contents is wrapped
                    and loaded._code_shape(function.__code__) == loaded._code_shape(reference.__code__),
                    'complete original package context owner differs')
            function = wrapped
        require(type(function) is FunctionType and function.__globals__ is vars(package)
                and loaded._code_shape(function.__code__) == loaded._code_shape(expected),
                'loaded complete original package function differs')

    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef):
            check(bindings.get(node.name), codes[node.name], node.decorator_list)
        elif isinstance(node, ast.ClassDef):
            cls = bindings.get(node.name)
            require(type(cls) is type, 'complete original package class differs')
            methods = {item.co_name: item for item in codes[node.name].co_consts
                       if type(item) is CodeType}
            for method in node.body:
                if isinstance(method, ast.FunctionDef):
                    check(vars(cls).get(method.name), methods[method.name], method.decorator_list)


class Stage38Inputs:
    """Named historical data; the underlying physical capture stays current."""
    def __init__(self, source_inputs):
        require(type(source_inputs) is SourceInputs, 'actual native source inputs required')
        self.source_inputs = source_inputs

    def take(self, name):
        return self.source_inputs.retained(name)


class SourceInputs:
    """Hold actual descriptors; inverse bytes are separately named Git data."""
    def __init__(self, root=ROOT, *, read=None):
        self.root = Path(root).absolute()
        self.package_originals = tuple(getattr(package, name) for name in PACKAGE_SCOPE)
        capture_root = self.root
        callback = None if read is None else lambda path: read(path.relative_to(capture_root).as_posix())
        self.capture = physical.Capture(self.root, take=callback)
        require(self.capture.read(SELF) == EXECUTED_SOURCE,
                'native continuation reader differs from its executing source')
        identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        declarations = [node.value for node in ast.parse(EXECUTED_SOURCE).body
                        if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == 'PROFILE_PIN'
                                for target in node.targets)]
        require(len(declarations) == 1 and ast.literal_eval(declarations[0]) == PROFILE_PIN,
                'native source fixture binding differs from its executing declaration')
        raw = self.capture.read(FIXTURE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'native continuation source domain has not been sealed')
        value = json.loads(raw, object_pairs_hook=lineage._object)
        require(canonical(value) == raw and set(value) == {
            'schema', 'profile', 'reader_template', 'source_base', 'historical_source',
            'support', 'readers', 'history', 'native', 'release', 'author_relations',
            'original_ids', 'registration', 'generated_artifacts', 'qualification'}
            and value['schema'] == SCHEMA and value['profile'] == PROFILE
            and value['reader_template'] == pin(template(EXECUTED_SOURCE))
            and value['qualification'] == QUALIFICATION
            and value['generated_artifacts'] == {
                CONTRACT: 'FRESH_NATIVE_PRODUCER_REQUIRED_AND_COLD_NOT_TRANSFERRED'}
            and set(value['support']) == set(SUPPORT)
            and set(value['readers']) == set(READER_BYTES),
            'native continuation changed its explicit source scope')
        for name, expected in value['support'].items():
            require(pin(self.capture.read(name)) == expected, 'native continuation support changed: ' + name)
        for module in READERS:
            name = Path(module.__file__).relative_to(ROOT).as_posix()
            raw = self.capture.read(name)
            require(raw == READER_BYTES[name] and pin(raw) == value['readers'][name],
                    'complete source reader differs: ' + name)
            identity.loaded_functions(module, raw)
        packed = self.capture.read(ARCHIVE)
        require(pin(packed) == value['history']['compressed'], 'complete stage-38 source archive differs')
        payload = package._inflate(packed, value['history']['raw'])
        history = json.loads(payload, object_pairs_hook=lineage._object)
        require(canonical(history) == payload and set(history) == {
            'schema', 'historical_git', 'source_base_git', 'names',
            'current', 'retained', 'relations', 'absent', 'generated'}
            and history['schema'] == SCHEMA + '.history',
            'complete historical native source archive fields differ')
        self.base = lineage.checked_git_index(history['source_base_git'])
        self.old_index = lineage.checked_git_index(history['historical_git'])
        require(history['historical_git']['head'] == BASE_HEAD
                and {key: history['historical_git'][key] for key in ('head', 'tree')}
                    == value['historical_source']
                and {key: history['source_base_git'][key] for key in ('head', 'tree')}
                    == value['source_base'], 'native source Git endpoints differ')
        names = history['names']
        categories = [set(history[key]) for key in ('current', 'absent', 'generated')]
        require(names == sorted(set(names)) and set(names) <= set(self.old_index)
                and set(history['retained']) == set(names)
                and set.union(*categories) == set(names)
                and sum(map(len, categories)) == len(names)
                and set(history['relations']) <= categories[0]
                and categories[2] == {CONTRACT},
                'complete historical native input inventory differs')
        self.spec, self.history = value, history
        self._spec, self._history = canonical(value), canonical(history)
        require(historical_names(self.old_index, self.retained) == names,
                'historical native source comparison omitted an original input')
        require(original_ids(self.retained(ORIGINAL_TEST)) == value['original_ids']
                and self.capture.read(ORIGINAL_TEST) == self.retained(ORIGINAL_TEST),
                'the complete original stage-38 tests changed')
        previous = leaf.relation(self.retained)
        old_paths, old_cold = complete_native(self.retained(AUTHORITY), self.retained(COLD))
        require(len(old_paths) == 1890 and len(old_cold) == 1889
                and previous['profile'] == 'native-scalar-leaf-1890-stage38-v1',
                'historical scalar-leaf domain differs')
        paths, files = complete_native(self.current(AUTHORITY), self.current(COLD))
        native = value['native']
        require(set(native) == {'authority_paths', 'cold_paths', 'inputs', 'added', 'removed'}
                and native['authority_paths'] == paths and native['cold_paths'] == files
                and set(native['inputs']) == set(files)
                and native['added'] == sorted(set(paths) - set(old_paths))
                and native['removed'] == sorted(set(old_paths) - set(paths)),
                'current native source membership changed an undeclared endpoint')
        for name in files:
            require(pin(self.current(name)) == native['inputs'][name],
                    'complete current native input differs: ' + name)
        current_inventory = leaf.workspace._source_files(self.current('tools/hia_selfhost_contract.py'))
        manifest = list(package.manifest_names(self.current('MANIFEST.in')))
        require(value['registration'] == {'source_files': list(current_inventory), 'manifest': manifest}
                and all(current_inventory.count(name) == manifest.count(name) == 1
                        for name in (SELF, FIXTURE, ARCHIVE, *SUPPORT)),
                'new native source support is not registered exactly once')
        verify_author_relations(value['author_relations'], self.current, self.retained, previous)
        self._owners = (self.root, self.capture, self.spec, self.history, self.base, self.old_index,
                        self.package_originals)
        self._capture_maps = self.capture.files, self.capture.parents
        self.verify()

    def current(self, name):
        require(name != CONTRACT and name in self.base,
                'preparation requires a committed current input, not a generated contract')
        raw = self.capture.read(name)
        entry = self.base[name]
        require(lineage.git_hash('blob', raw) == entry['blob']
                and stat.S_IMODE(self.capture.files[name][0][2]) == int(entry['mode'], 8) & 0o777,
                'current native source differs from its actual Git endpoint: ' + name)
        return raw

    def retained(self, name):
        require(name in self.history['names'], 'undeclared historical native input: ' + name)
        entry, expected = self.old_index[name], self.history['retained'][name]
        require(set(expected) == {'bytes', 'sha256', 'mode'}
                and expected['mode'] == int(entry['mode'], 8) & 0o777,
                'historical native source mode differs')
        if name in self.history['generated'] or name in self.history['absent']:
            category = 'generated' if name == CONTRACT else 'absent'
            row = self.history[category][name]
            require(set(row) == {'pin', 'base64'}, 'complete historical object fields differ')
            if category == 'absent':
                require(name not in self.base and not os.path.lexists(self.root / name),
                        'retired historical input reappeared: ' + name)
            raw = base64.b64decode(row['base64'], validate=True)
            require(pin(raw) == row['pin'], 'complete historical object differs')
        else:
            raw = self.current(name)
            row = self.history['current'][name]
            require(pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                    and stat.S_IMODE(self.capture.files[name][0][2]) == row['mode'],
                    'current historical-comparison input changed: ' + name)
            relation = self.history['relations'].get(name)
            if relation is not None:
                require(relation['path'] == name, 'historical native relation path differs')
                old = splices.project(raw, relation, reverse=True)
                require(splices.project(old, relation, reverse=False) == raw,
                        'historical native source forward replay differs')
                raw = old
        require(pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}
                and lineage.git_hash('blob', raw) == entry['blob'],
                'historical native source differs from its actual Git blob: ' + name)
        return raw

    def verify_package_reader(self, raw):
        originals = dict(zip(PACKAGE_SCOPE, self.package_originals))
        require(len(self.package_originals) == len(PACKAGE_SCOPE),
                'complete original package binding owner differs')
        if all(getattr(package, name) is value for name, value in originals.items()):
            identity.loaded_functions(package, raw)
            return
        merged = sys.modules.get('tools.hia_current_encoder_caller_v3')
        if merged is not None and merged._CURRENT.get() is not None:
            previous = sys.modules.get('tools.hia_current_encoder_caller')
            require(previous is None or previous._CURRENT.get() is None,
                    'undeclared overlapping current package source scopes')
            name = 'tools/hia_current_encoder_caller_v3.py'
            merged_raw = self.capture.read(name)
            require(merged.SELF == name and merged_raw == merged.EXECUTED_SOURCE,
                    'merged package scope differs from its complete physical reader')
            identity.loaded_functions(merged, merged_raw)
            selected = merged._CURRENT.get()
            require(type(selected) is merged.CurrentDomain
                    and canonical(selected.profile) == selected._profile_bytes
                    and name in self.base
                    and stat.S_IMODE(self.capture.files[name][0][2])
                        == int(self.base[name]['mode'], 8) & 0o777,
                    'merged package profile or committed reader mode changed')
            require(merged.verify_native_package_scope(self, originals) == merged_raw,
                    'merged package scope lost its complete native source owner')
            package_loaded_functions(raw, dict(vars(package), **originals))
            return
        current = sys.modules.get('tools.hia_current_encoder_caller')
        require(current is not None, 'undeclared current package source scope')
        selected = current._CURRENT.get()
        require(type(selected) is current.CurrentDomain and selected.continuation is self
                and selected.root == self.root and current.ROOT == self.root
                and current._ORIGINAL_SELECTION is originals['Selection']
                and package.Selection is current.CurrentSelection
                and package.extend_caller_profile is current.extend_caller_profile
                and package.current_sdist_support is current.current_sdist_support,
                'undeclared current package source bindings')
        current_raw = self.current(current.SELF)
        require(current_raw == current.EXECUTED_SOURCE,
                'current package scope differs from its complete committed reader')
        identity.loaded_functions(current, current_raw)
        package_loaded_functions(raw, dict(vars(package), **originals))

    def verify(self):
        require((self.root, self.capture, self.spec, self.history, self.base, self.old_index,
                 self.package_originals) == self._owners
                and all(left is right for left, right in zip(
                    (self.capture, self.spec, self.history, self.base, self.old_index,
                     self.package_originals), self._owners[1:]))
                and self.capture.files is self._capture_maps[0]
                and self.capture.parents is self._capture_maps[1]
                and canonical(self.spec) == self._spec and canonical(self.history) == self._history,
                'native continuation decoded source state changed')
        require(self.capture.read(SELF) == EXECUTED_SOURCE
                and Path(__file__).read_bytes() == EXECUTED_SOURCE,
                'native continuation executing source changed')
        identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        for module in READERS:
            name = Path(module.__file__).relative_to(ROOT).as_posix()
            raw = self.capture.read(name)
            require(raw == READER_BYTES[name], 'native continuation reader changed')
            if module is package:
                self.verify_package_reader(raw)
            else:
                identity.loaded_functions(module, raw)
        for name in self.history['absent']:
            require(not os.path.lexists(self.root / name), 'retired native comparison input reappeared')
        self.capture.verify()

    @contextmanager
    def materialize(self, directory=None):
        self.verify()
        with tempfile.TemporaryDirectory(prefix='hia-native-stage38-', dir=directory) as folder:
            root = Path(folder) / 'source'
            root.mkdir(mode=0o700)
            observed = physical.Capture(root)
            for name in self.history['names']:
                target = root / name
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(self.retained(name))
                target.chmod(self.history['retained'][name]['mode'])
                observed.read(name)
            directories = {path.relative_to(root).as_posix() for path in root.rglob('*') if path.is_dir()}
            try:
                yield root
            finally:
                require({path.relative_to(root).as_posix() for path in root.rglob('*')
                         if path.is_file() or path.is_symlink()} == set(self.history['names'])
                        and {path.relative_to(root).as_posix() for path in root.rglob('*')
                             if path.is_dir()} == directories,
                        'complete historical native physical membership changed')
                observed.verify()
                self.verify()

    def report(self):
        self.verify()
        return {'schema': SCHEMA, 'profile': PROFILE,
                'source_base': self.spec['source_base'],
                'historical_source': self.spec['historical_source'],
                'native_source_count': len(self.spec['native']['authority_paths']),
                'native_cold_source_count': len(self.spec['native']['cold_paths']),
                'added_native_paths': self.spec['native']['added'],
                'removed_native_paths': self.spec['native']['removed'],
                'captured_physical_inputs': len(self.capture.files),
                'retained_input_count': len(self.history['names']),
                'generated_artifacts': deepcopy(self.spec['generated_artifacts']),
                'historical_tests_executed': False,
                'qualification': dict(QUALIFICATION)}


CHILD = r'''
import json, pathlib, sys, unittest
root, destination, request = map(pathlib.Path, sys.argv[1:])
sys.path.insert(0, str(root))
from tools.run_hia_unittest_gate import load_declared_suite
value = json.loads(request.read_bytes())
if value['modules'] != ['tests.test_hia_scalar_leaf_native_prepare']:
    raise ValueError('the complete original stage-38 module is required')
suite, loaded = load_declared_suite(value['modules'])
if list(loaded) != value['original_ids'] or len(loaded) != 18:
    raise ValueError('complete original stage-38 test inventory differs')
started, stopped = [], []
class Result(unittest.TextTestResult):
    def startTest(self, test):
        started.append(test.id())
        super().startTest(test)
    def stopTest(self, test):
        stopped.append(test.id())
        super().stopTest(test)
result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
report = {'loaded_ids': list(loaded), 'started_ids': started, 'stopped_ids': stopped,
          'loaded': len(loaded), 'tests_run': result.testsRun,
          'errors': [(test.id(), message) for test, message in result.errors],
          'failures': [(test.id(), message) for test, message in result.failures],
          'skipped': [(test.id(), reason) for test, reason in result.skipped],
          'expected_failures': [(test.id(), message) for test, message in result.expectedFailures],
          'unexpected_successes': [test.id() for test in result.unexpectedSuccesses]}
with destination.open('x') as stream:
    stream.write(json.dumps(report, sort_keys=True, indent=2) + '\n')
ok = result.wasSuccessful() and not any(report[key] for key in (
    'errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
raise SystemExit(0 if ok and list(loaded) == started == stopped else 1)
'''


def run_original_tests(evidence, *, root=ROOT):
    evidence = Path(evidence).absolute()
    evidence.mkdir(mode=0o700, parents=False, exist_ok=False)
    held = SourceInputs(root)
    request = evidence / 'REQUEST.json'
    request_raw = canonical({'modules': [ORIGINAL_TEST[:-3].replace('/', '.')],
                             'original_ids': held.spec['original_ids']})
    request.write_bytes(request_raw)
    report = held.report()
    with held.materialize() as historical_root:
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith('HEPTA_') and key not in ('PYTHONPATH', 'PYTHONHOME')}
        environment['PYTHONDONTWRITEBYTECODE'] = '1'
        owner = process_owner.run_owned(
            [sys.executable, '-I', '-B', '-c', CHILD, str(historical_root),
             str(evidence / 'CONTROLS.json'), str(request)], cwd=historical_root,
            env=environment, stdout_path=evidence / 'stdout.raw',
            stderr_path=evidence / 'stderr.raw', receipt_path=evidence / 'OWNER.json',
            qualification_seconds=180, cleanup_seconds=3)
        require(owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
                and owner['qualification_seconds'] == 180 and owner['cleanup_seconds'] == 3
                and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True
                and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True,
                'complete original stage-38 controls did not finish in their owned process')
        require(request.read_bytes() == request_raw, 'complete stage-38 request changed')
        controls = json.loads((evidence / 'CONTROLS.json').read_bytes())
        require(controls['loaded_ids'] == controls['started_ids'] == controls['stopped_ids']
                    == held.spec['original_ids']
                and controls['loaded'] == controls['tests_run'] == 18
                and not any(controls[key] for key in ('errors', 'failures', 'skipped',
                                                     'expected_failures', 'unexpected_successes')),
                'original stage-38 controls were omitted, skipped, or failed')
    held.verify()
    report.update(status='PASS', historical_tests_executed=True,
                  original_tests_executed_without_ast_selection=True,
                  retained_controls=controls, owner=owner)
    with (evidence / 'RESULT.json').open('xb') as stream:
        stream.write(canonical(report))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    arguments = parser.parse_args()
    print(json.dumps(run_original_tests(arguments.evidence), sort_keys=True))

