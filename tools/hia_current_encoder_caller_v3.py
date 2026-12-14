"""Current merged caller inputs, independent retained comparison data.

This source gate grants no native, cold, installed, or deployment qualification.
The original nineteen selectors and every original assertion remain unchanged.
"""
from __future__ import annotations

import argparse
import ast
import base64
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import hia_native_encoder_source_successor as encoder
from tools import hia_native_continuation_source as native
from tools import hia_native_final_component_package as package
from tests import hia_current_caller_input_profile as caller

SELF = 'tools/hia_current_encoder_caller_v3.py'
TEST = 'tests/test_hia_current_encoder_caller_v3.py'
AUTHOR = 'tools/generate_hia_current_encoder_caller_v3.py'
BINDINGS = 'tests/hia_current_resource_binding_scope_v3.py'
DOCUMENT = 'docs/HIA_CURRENT_ENCODER_CALLER_V3.md'
PROFILE = 'tests/fixtures/hia_current_encoder_caller_v3.json'
PROFILE_PIN = None
SCHEMA = 'hepta.hia.current-encoder-caller.v3'
SCOPE = 'ACTUAL_MERGED_CALLER_SOURCE_INVENTORY'
BOUND_SUPPORT = (AUTHOR, TEST, BINDINGS, DOCUMENT)
SUPPORT = (SELF, PROFILE, *BOUND_SUPPORT)
SOURCE_PROFILES = {'native-main1941-stage46': (1941, 1940)}
SOURCE_PROFILE = 'native-main1941-stage46'
RELEASE_STAGES = 46
RESOURCE_COUNT = 338
ROLE_NAMES = (
    'DISCOVERY_FILES', 'NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES',
    'COMPILER_BUILD_FILES', 'SCALAR_LEAF_BUILD_FILES', 'PUBLICATION_BUILD_FILES',
    'BACKEND_BUILD_FILES', 'EMITTER_BUILD_FILES', 'BYTE_WRAPPER_BUILD_FILES',
    'MACHINE_OBJECT_BUILD_FILES', 'EXECUTION_OBSERVATION_BUILD_FILES',
    'CONTINUATION_BUILD_FILES', 'OBJECT_VALIDATION_FILES',
)
RETAINED_PROFILES = {
    'tests/fixtures/hia_current_encoder_caller_v1.json':
        {'bytes': 60595, 'sha256': 'dcf6972bf1ccd53b3dc72d7ad40565a9cc196603b023743535dacf8dd9a7c8fe'},
    'tests/fixtures/hia_current_encoder_caller_v2.json':
        {'bytes': 60611, 'sha256': '0fd9d7960184780811f3e306b026a1ffafa0ae338db7081505f08b36b188ea68'},
}
PLAN_FIELDS = ('selectors', 'test_ids', 'ordinary_modules', 'ordinary_ids', 'ordinary_additions')
QUALIFICATION = {
    'physical_capture_rewritten': False,
    'original_test_assertions_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_qualified': False,
    'whole_cold_qualified': False,
    'installed_product_qualified': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()
_CURRENT = ContextVar('hia_explicit_current_caller', default=None)
_ORIGINAL_SELECTION = package.Selection
_ORIGINAL_ROLES = caller.original_resource_roles

require, pin, canonical = encoder.require, encoder.pin, encoder.canonical
PENDING = {'schema': SCHEMA, 'status': 'PENDING_CURRENT_SOURCE_FREEZE',
           'qualification': QUALIFICATION}


def resource_roles(raw):
    tree = ast.parse(raw)
    result = {}
    for name in ROLE_NAMES:
        declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == name
                                for target in node.targets)]
        require(len(declarations) == 1, 'one complete merged resource role required: ' + name)
        values = ast.literal_eval(declarations[0])
        require(type(values) is tuple and all(type(value) is str for value in values),
                'merged resource roles require complete literal tuples')
        result[name] = values
    return result


def resource_paths(roles):
    require(set(roles) == set(ROLE_NAMES), 'complete merged resource role membership differs')
    return (tuple('docs/' + name for name in roles['DISCOVERY_FILES'])
            + tuple(name for role in ROLE_NAMES[1:] for name in roles[role]))


def check_resource_registration(resources, manifest, inventory):
    """Keep the generated contract separate from its own construction inputs."""
    require(len(resources) == len(set(resources)) == RESOURCE_COUNT
            and resources.count(encoder.CONTRACT) == 1
            and all(manifest.count(name) == 1
                    and inventory.count(name) == (0 if name == encoder.CONTRACT else 1)
                    for name in resources),
            'complete resource registration or generated-contract exclusion differs')


def native_binding(domain):
    return {'source_base': domain.spec['source_base'],
            'reader': {'path': native.SELF, **pin(domain.capture.read(native.SELF))},
            'fixture': {'path': native.FIXTURE, **pin(domain.capture.read(native.FIXTURE))},
            'archive': {'path': native.ARCHIVE, **pin(domain.capture.read(native.ARCHIVE))},
            'stages': domain.spec['release']['stages']}


def native_reader_predecessor(domain):
    row = domain.profile['native_reader_base']
    require(type(row) is dict and set(row) == {'blob', 'bytes', 'sha256', 'base64'}
            and SELF in domain.continuation.base,
            'complete merged caller reader Git base is absent')
    before = base64.b64decode(row['base64'], validate=True)
    actual = domain.take(SELF)
    require(pin(before) == {key: row[key] for key in ('bytes', 'sha256')}
            and package.lineage.git_hash('blob', before) == row['blob']
            == domain.continuation.base[SELF]['blob']
            and actual == EXECUTED_SOURCE
            and encoder.template(before) == encoder.template(actual)
            and pin(encoder.template(actual)) == domain.profile['reader_template'],
            'merged caller reader changed outside its exact profile declaration')
    return before


def verify_native_package_scope(source_inputs, originals):
    """Verify only this explicit v3 package scope, including its Git base."""
    selected = _CURRENT.get()
    require(type(selected) is CurrentDomain and selected.continuation is source_inputs
            and selected.root == source_inputs.root == ROOT
            and set(originals) == set(native.PACKAGE_SCOPE)
            and _ORIGINAL_SELECTION is originals['Selection']
            and package.Selection is CurrentSelection
            and package.extend_caller_profile is extend_caller_profile
            and package.current_sdist_support is current_sdist_support,
            'undeclared merged caller package source bindings')
    actual = selected.take(SELF)
    require(actual == EXECUTED_SOURCE
            and pin(selected.take(PROFILE)) == PROFILE_PIN
            and selected.profile['native_source'] == native_binding(source_inputs),
            'complete merged caller scope or native endpoint changed')
    encoder.loaded_functions(sys.modules[__name__], actual)
    native_reader_predecessor(selected)
    return actual


def checked_function(module, name, raw):
    from hepta import hia_loaded_source as loaded
    function = vars(module).get(name)
    code = compile(raw, module.__file__, 'exec', dont_inherit=True,
                   optimize=sys.flags.optimize)
    candidates = [item for item in code.co_consts
                  if type(item) is CodeType and item.co_name == name]
    require(len(candidates) == 1 and type(function) is FunctionType
            and function.__globals__ is vars(module)
            and loaded._code_shape(function.__code__) == loaded._code_shape(candidates[0]),
            'actual loaded source function differs: ' + module.__name__ + '.' + name)


def registration_predecessor(name, raw):
    require(name in encoder.REGISTRATIONS, 'undeclared registration input')
    declarations = [(('include ' + value + '\n') if name == 'MANIFEST.in'
                     else ("    '" + value + "',\n")).encode() for value in SUPPORT]
    counts = [raw.splitlines(keepends=True).count(value) for value in declarations]
    require(counts == [0] * len(SUPPORT) or counts == [1] * len(SUPPORT),
            'current caller registration is partial or duplicated')
    if not any(counts):
        return raw
    previous = b''.join(line for line in raw.splitlines(keepends=True)
                        if line not in declarations)
    require(all(previous.count(value) == 0 for value in declarations),
            'current caller registration inverse contains another declaration')
    return previous


class CurrentDomain:
    def __init__(self, root=ROOT, source_profile=None):
        self.root = Path(root).absolute()
        require(self.root == ROOT == self.root.resolve(strict=True),
                'current caller must select its actual executing source root')
        self.physical = package.Capture(self.root)
        self.closed = False
        self.profile = None
        raw = self.take(SELF)
        require(raw == EXECUTED_SOURCE, 'current caller executing reader differs')
        encoder.loaded_functions(sys.modules[__name__], raw)
        declarations = [node.value for node in ast.parse(raw).body
                        if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == 'PROFILE_PIN'
                                for target in node.targets)]
        require(len(declarations) == 1, 'one complete caller fixture declaration required')
        declaration = ast.literal_eval(declarations[0])
        require(PROFILE_PIN is not None, 'merged caller source profile has not been sealed')
        require(declaration == PROFILE_PIN,
                'current caller complete fixture binding differs')
        fixture = self.take(PROFILE)
        require(pin(fixture) == PROFILE_PIN, 'current caller complete fixture differs')
        value = json.loads(fixture, object_pairs_hook=encoder.unique)
        require(canonical(value) == fixture and set(value) == {
            'schema', 'scope', 'source_base', 'source_profile', 'reader_template',
            'support', 'parents', 'agent_relation', 'selectors', 'test_ids',
            'test_sources', 'ordinary_modules', 'ordinary_ids', 'ordinary_additions',
            'native_source', 'native_reader_base', 'resource_roles', 'retained_profiles',
            'qualification'}, 'current caller fixture fields differ')
        require(value['schema'] == SCHEMA and value['scope'] == SCOPE
                and type(value['source_base']) is dict
                and set(value['source_base']) == {'head', 'tree'}
                and value['reader_template'] == pin(encoder.template(raw))
                and value['qualification'] == QUALIFICATION
                and set(value['support']) == set(BOUND_SUPPORT)
                and value['retained_profiles'] == RETAINED_PROFILES,
                'current caller fixture changed its declared source scope')
        retained = {}
        for name, expected in RETAINED_PROFILES.items():
            original = self.take(name)
            require(pin(original) == expected, 'complete retained caller authority differs: ' + name)
            retained[name] = json.loads(original, object_pairs_hook=encoder.unique)
        original = retained['tests/fixtures/hia_current_encoder_caller_v2.json']
        require(all(value[field] == original[field] for field in PLAN_FIELDS),
                'the original complete caller plans changed')
        self.profile = value
        self._profile_bytes = canonical(value)
        self.source_profile = source_profile or value['source_profile']
        require(self.source_profile in SOURCE_PROFILES, 'undeclared actual native source profile')
        for group in ('support', 'parents', 'test_sources'):
            for name, expected in value[group].items():
                require(pin(self.take(name)) == expected,
                        'complete current caller support differs: ' + name)
        require(len(value['selectors']) == len(set(value['selectors'])) == 19
                and len(value['test_ids']) == len(set(value['test_ids'])) == 183
                and len(value['ordinary_ids']) == len(set(value['ordinary_ids'])) == 132
                and len(value['ordinary_additions']) == len(set(value['ordinary_additions'])) == 20,
                'complete current test plans differ')
        from tools import hia_scalar_leaf_native_prepare as leaf
        encoder.loaded_functions(native, self.take(native.SELF))
        encoder.loaded_functions(leaf, self.take(leaf.SELF))
        self.continuation = native.SourceInputs(self.root, read=self.take)
        require(self.continuation.spec['release']['stages'] == RELEASE_STAGES
                and value['native_source'] == native_binding(self.continuation),
                'current merged native continuation source endpoint differs')
        native_reader_predecessor(self)
        self.leaf = leaf
        self.leaf_relation = leaf.relation(self.continuation.retained)
        self.previous = leaf.PreviousInputs(native.Stage38Inputs(self.continuation),
                                           self.leaf_relation)
        self.encoder_relation = encoder.relation(self.previous.take)
        self._relation_bytes = canonical(self.encoder_relation)
        self._leaf_bytes = canonical(self.leaf_relation)
        self.native = tuple(json.loads(self.take(encoder.AUTHORITY))['paths'])
        self.cold = tuple(json.loads(self.take(encoder.COLD))['files'])
        counts = SOURCE_PROFILES[self.source_profile]
        require(len(self.native) == len(set(self.native)) == counts[0]
                and len(self.cold) == len(set(self.cold)) == counts[1]
                and set(self.native) == set(self.cold) | {encoder.CONTRACT}
                and not set(SUPPORT).intersection(self.native),
                'actual complete native and cold source domains differ')
        self.manifest = tuple(package.manifest_names(self.take(package.MANIFEST)))
        self.inventory = package.lineage.literal_inventory(self.take(package.INVENTORY), 'SOURCE_FILES')
        self.registered = all(self.manifest.count(name) == self.inventory.count(name) == 1
                              for name in SUPPORT)
        require(self.registered, 'complete merged caller support is not registered exactly once')
        self.roles = resource_roles(self.take(caller.CONTRACT))
        require({name: list(values) for name, values in self.roles.items()} == value['resource_roles'],
                'actual merged resource roles differ from their complete profile')
        self.resources = resource_paths(self.roles)
        check_resource_registration(self.resources, self.manifest, self.inventory)
        require(set(self.roles['NATIVE_SOURCE_FILES']) <= set(self.native),
                'actual complete resource declarations differ')
        initial = package._caller_initial_support(self)
        self.original_support = tuple(name for name in initial
                                      if name not in package.native.RETIRED
                                      and name not in self.resources)
        self.additional_support = tuple(name for name in self.manifest
                                        if name not in set(self.resources) | set(self.original_support))
        support = self.original_support + self.additional_support
        require(len(support) == len(set(support)) and not set(support).intersection(self.resources)
                and set(self.manifest) == set(support) | set(self.resources)
                and not set(package.native.RETIRED).intersection(self.manifest),
                'actual resources and support do not exactly cover the manifest')
        old_profile_raw = self.take(package.PROFILE)
        require(pin(old_profile_raw) == package.PROFILE_PIN,
                'complete retained package profile differs')
        old_profile = json.loads(old_profile_raw)
        packed = self.take(package.HISTORY)
        require(pin(packed) == old_profile['history']['compressed'],
                'complete retained package archive differs')
        payload = package._inflate(packed, old_profile['history']['raw'])
        self.history = json.loads(payload, object_pairs_hook=package.lineage._object)
        require(canonical(self.history) == payload, 'retained package archive is noncanonical')
        self.base = package.lineage.checked_git_index(self.history['source_base_git'])
        self.domains = {label: package.lineage.checked_git_index(data['git'])
                        for label, data in self.history['domains'].items()}
        self.agent_previous()
        for name in self.manifest:
            self.take(name)
        self._physical_owner = self.physical
        self._physical_files = self.physical.files
        self._physical_parents = self.physical.parents
        self._physical_rows = dict(self.physical.files)
        self._domain_state = (self.root, self.source_profile, self.native, self.cold,
                              self.manifest, self.inventory, self.resources,
                              self.original_support, self.additional_support,
                              self.registered, canonical(self.roles))
        self.verify()

    def take(self, name):
        require(not self.closed, 'current caller capture is closed')
        return self.physical.take(name)

    def encoder_read(self, name):
        raw = self.take(name)
        return registration_predecessor(name, raw) if name in encoder.REGISTRATIONS else raw

    def agent_previous(self):
        row = self.profile['agent_relation']
        require(row['path'] == caller.CONTRACT, 'undeclared contract comparison path')
        current = self.take(caller.CONTRACT)
        previous = package.splices.project(current, row, reverse=True)
        require(package.splices.project(previous, row, reverse=False) == current
                and package.lineage.git_hash('blob', previous) == self.base[caller.CONTRACT]['blob'],
                'complete current contract comparison and forward replay differ')
        return previous

    def retained_agent(self, label, name):
        require(label in ('public', 'final') and name == caller.CONTRACT,
                'undeclared current caller historical buffer')
        current = self.agent_previous()
        relation = self.history['domains'][label]['relations'].get(name)
        previous = package.splices.project(current, relation, reverse=True) if relation else current
        require((not relation or package.splices.project(previous, relation, reverse=False) == current)
                and package.lineage.git_hash('blob', previous) == self.domains[label][name]['blob'],
                'complete named resource comparison differs')
        return previous

    def verify(self):
        require(not self.closed and canonical(self.profile) == self._profile_bytes
                and canonical(self.encoder_relation) == self._relation_bytes
                and canonical(self.leaf_relation) == self._leaf_bytes,
                'current caller source domain or reviewed relation changed')
        require(self.physical is self._physical_owner
                and self.physical.files is self._physical_files
                and self.physical.parents is self._physical_parents
                and all(self.physical.files.get(path) == row
                        for path, row in self._physical_rows.items())
                and (self.root, self.source_profile, self.native, self.cold,
                     self.manifest, self.inventory, self.resources,
                     self.original_support, self.additional_support,
                     self.registered, canonical(self.roles)) == self._domain_state,
                'actual complete source ownership or inventory changed')
        require(self.take(SELF) == EXECUTED_SOURCE and pin(self.take(PROFILE)) == PROFILE_PIN,
                'current caller complete reader or fixture changed')
        encoder.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        self.physical.verify()
        encoder.loaded_functions(native, self.take(native.SELF))
        require(type(self.continuation) is native.SourceInputs
                and self.continuation.root == self.root
                and type(self.previous.capture) is native.Stage38Inputs
                and self.previous.capture.source_inputs is self.continuation
                and tuple(self.continuation.spec['native']['authority_paths']) == self.native
                and tuple(self.continuation.spec['native']['cold_paths']) == self.cold
                and self.profile['native_source'] == native_binding(self.continuation),
                'merged caller comparison lost its complete physical owner')
        native_reader_predecessor(self)
        self.continuation.verify()

    def current_contract(self):
        from tools import build_hia_json_preflight as preflight
        from tools import hia_release_contract as release
        require(preflight.ROOT == release.ROOT == self.root,
                'actual source contract selected another root')
        for module, name in ((preflight, 'current_sources'), (release, 'validate_release_contract')):
            path = Path(module.__file__).resolve().relative_to(self.root).as_posix()
            checked_function(module, name, self.take(path))
        sources = preflight.current_sources()
        require(sources == {name: sha256(self.take(name)).hexdigest() for name in self.native},
                'actual current source contract differs from the full native domain')
        self.verify()
        return {'status': 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED',
                'source_profile': self.source_profile, 'native_sources': len(sources),
                'source_sha256': pin(canonical(sources))['sha256'],
                'qualification': dict(QUALIFICATION)}

    def close(self):
        self.verify()
        self.closed = True


class CurrentSelection:
    def __init__(self, root=ROOT, read=None):
        self.domain = _CURRENT.get()
        require(type(self.domain) is CurrentDomain and Path(root).absolute() == self.domain.root,
                'current source selection requires its explicit live domain')
        self.root = self.domain.root
        self.physical = self.domain.physical
        self.callback = read

    def take(self, name):
        raw = self.domain.take(name)
        require(self.callback is None or self.callback(name) == raw,
                'current source callback changed physical bytes: ' + name)
        return raw

    def base_read(self, name):
        return self.take(name)

    def retained_read(self, label, name):
        return self.domain.retained_agent(label, name)

    def verify(self):
        self.domain.verify()


def extend_caller_profile(base, read, extend_previous):
    domain = _CURRENT.get()
    require(type(domain) is CurrentDomain and callable(extend_previous),
            'explicit current caller source scope required')
    raw = domain.take(caller.PROFILE)
    require(pin(raw) == caller.PROFILE_PIN and base == json.loads(raw),
            'original complete caller fixture differs')
    selected = CurrentSelection(domain.root, read)
    result = deepcopy(base)
    result['original_sdist_support'] = list(domain.original_support)
    result['additional_sdist_support'] = list(domain.additional_support)
    result['current_manifest'] = pin(selected.take(package.MANIFEST))
    result['current_contract'] = pin(selected.take(caller.CONTRACT))
    result['current_resource_caller'] = pin(selected.take(caller.RESOURCE_CALLER))
    result['current_trace_sources'] = {name: pin(selected.take(name))
                                       for name in base['current_trace_sources']}
    result['actual_current_source_selection'] = {
        'scope': SCOPE, 'source_profile': domain.source_profile,
        'manifest_files': len(domain.manifest), 'resources': len(domain.resources),
        'qualification': dict(QUALIFICATION)}
    selected.verify()
    return result


def current_sdist_support(original, additional):
    domain = _CURRENT.get()
    require(type(domain) is CurrentDomain
            and original == package._caller_initial_support(domain)
            and additional == domain.additional_support,
            'actual complete source support declaration differs')
    domain.verify()
    return domain.original_support + domain.additional_support


@contextmanager
def current_resource_roles(namespace):
    from tests import hia_native_final_resource_binding_scope as bindings
    from tests import hia_retained_solver_contract_data as solver
    from hepta import hia_agent_contract as contract
    selected = CurrentSelection(namespace['ROOT'])
    helper = selected.take(caller.SELF)
    bindings._function_matches(helper, _ORIGINAL_ROLES.__wrapped__)
    bindings._compiler_comparison(selected, selected.take(caller.CONTRACT))
    modules = tuple((module, package.custody._namespace(module))
                    for module in (caller, solver, contract))
    private = dict(vars(caller), ROLE_NAMES=ROLE_NAMES,
                   roles=resource_roles, resources=resource_paths,
                   _current_closed_compiler=lambda raw: bindings._compiler_comparison(selected, raw))
    exec(compile(ast.fix_missing_locations(bindings._role_program(helper)),
                 '<explicit-current-resource-role-comparison>', 'exec'), private)
    try:
        with private['original_resource_roles'](namespace) as review:
            yield review
    finally:
        for module, expected in modules:
            package.custody._verify_namespace(module, expected)
        selected.verify()


@contextmanager
def current_scope(root=ROOT, *, source_profile=None, domain=None):
    from tests import hia_native_final_resource_binding_scope as bindings
    from tools import hia_additive_caller_source_admission as admission
    from tools import hia_additive_caller_source_history as history
    from tools import hia_current_deadline_caller as deadline
    from tests import hia_current_resource_binding_scope_v3 as resource_binding
    require(_CURRENT.get() is None, 'nested current caller selection is undeclared')
    owned = domain is None
    selected = CurrentDomain(root, source_profile) if owned else domain
    require(type(selected) is CurrentDomain and selected.root == Path(root).absolute()
            and (source_profile is None or selected.source_profile == source_profile),
            'live current caller selection belongs to another source domain')
    replacements = (
        (package, 'Selection', CurrentSelection),
        (package, 'extend_caller_profile', extend_caller_profile),
        (package, 'current_sdist_support', current_sdist_support),
        (caller, 'original_resource_roles', current_resource_roles),
        (caller, 'ROLE_NAMES', ROLE_NAMES),
        (caller, 'roles', resource_roles),
        (caller, 'resources', resource_paths),
        (bindings, 'current_resource_roles', current_resource_roles),
        (bindings, 'CurrentResourceObserver', resource_binding.CurrentResourceObserver),
        (admission, 'capture_caller_terminal_admission', deadline.capture_caller_terminal_admission),
        (admission, 'complete_current_inventory', deadline.complete_current_inventory),
        (history, 'complete_current_inventory', deadline.complete_current_inventory),
    )
    saved = [(module, name, getattr(module, name)) for module, name, value in replacements]
    token = _CURRENT.set(selected)
    try:
        for module, name, value in replacements:
            setattr(module, name, value)
        yield selected
    finally:
        changed = [(module.__name__, name) for module, name, value in replacements
                   if getattr(module, name) is not value]
        for module, name, value in saved:
            setattr(module, name, value)
        _CURRENT.reset(token)
        controls = sys.modules.get('tests.test_hia_agent_installed_resources')
        if controls is not None and getattr(controls, 'current_sdist_support', None) is current_sdist_support:
            controls.current_sdist_support = next(value for module, name, value in saved
                                                  if module is package and name == 'current_sdist_support')
        try:
            require(not changed, 'current caller source bindings changed inside the explicit scope')
            selected.verify()
        finally:
            if owned:
                selected.close()


def validate_current_inventory(domain, original, proof, *, original_ids=None):
    from tools import hia_current_deadline_caller as deadline
    from tools import hia_additive_caller_source_history as history
    from tools import hia_selfhost_contract as hosted
    from tools.run_hia_unittest_gate import load_declared_suite
    ids = original['ordinary_ordered_ids'] if original_ids is None else original_ids
    require(ids == original['ordinary_ordered_ids']
            and original['ordinary_modules'] == domain.profile['ordinary_modules'],
            'original complete caller modules or ordered IDs changed')
    required = {row['path'] for row in original['callers'].values()}
    captures = proof.get('captured_files')
    require(type(captures) is dict and required <= set(captures),
            'current admission omitted an original complete physical capture')
    for name, expected in captures.items():
        require(pin(domain.take(name)) == expected,
                'current admission relabelled physical source: ' + name)
    inventory = deadline.complete_current_inventory(original['ordinary_modules'], ids, proof)
    suite, observed = load_declared_suite(original['ordinary_modules'])
    require(suite.countTestCases() == 132 and list(observed) == domain.profile['ordinary_ids']
            and list(observed) == inventory['complete_ordered_ids']
            and inventory['additional_ordered_ids'] == domain.profile['ordinary_additions']
            and [name for name in observed if name in ids] == ids,
            'actual unfiltered loader and complete current inventory differ')
    checked_function(hosted, 'file_digests', domain.take('tools/hia_selfhost_contract.py'))
    history.bind_source_capture(proof, hosted.file_digests())
    domain.verify()
    return inventory


def current_caller_admission(domain):
    from tools import qualify_hia_emission_callers as emission
    raw = domain.take(emission.FIXTURE_NAME)
    require(sha256(raw).hexdigest() == emission.FIXTURE_SHA256,
            'complete original emission authority differs')
    original = json.loads(raw)
    evidence = []
    emission.admit_original_sources(domain.root, original, terminal_evidence=evidence)
    require(len(evidence) == 1, 'one complete current admit/finish receipt required')
    proof = evidence[0]
    inventory = validate_current_inventory(domain, original, proof)
    rejected = []
    for fault in ('missing-relation', 'wrong-physical', 'missing-capture',
                  'missing-method', 'extra-method', 'duplicate-method', 'reordered-original'):
        modified, ids = deepcopy(proof), list(original['ordinary_ordered_ids'])
        path = original['callers'][original['ordinary_modules'][0]]['path']
        if fault == 'missing-relation':
            require('current_deadline_source_admission' in modified,
                    'current deadline admission has no distinct physical relation')
            del modified['current_deadline_source_admission']
        elif fault == 'wrong-physical':
            modified['captured_files'][path]['sha256'] = '0' * 64
        elif fault == 'missing-capture':
            del modified['captured_files'][path]
        elif fault == 'missing-method':
            ids.pop()
        elif fault == 'extra-method':
            ids.append('tests.unreviewed.Class.test_unreviewed')
        elif fault == 'duplicate-method':
            ids.append(ids[0])
        else:
            ids.reverse()
        try:
            validate_current_inventory(domain, original, modified, original_ids=ids)
        except ValueError:
            rejected.append(fault)
        else:
            raise ValueError('current caller mutation gained admission: ' + fault)
    domain.verify()
    return {'scope': SCOPE, 'source_profile': domain.source_profile,
            'actual_current_methods': len(inventory['complete_ordered_ids']),
            'actual_unfiltered_ids': inventory['complete_ordered_ids'],
            'additional_current_ids': inventory['additional_ordered_ids'],
            'complete_physical_sources': proof['captured_files'],
            'actual_source_admit_and_finish_completed': True,
            'rejected_mutations': rejected, 'runtime_methods_executed': False,
            'qualification': dict(QUALIFICATION)}


def load_original_suite(domain, selectors=None):
    from tools.run_hia_unittest_gate import load_declared_suite
    selected = domain.profile['selectors'] if selectors is None else list(selectors)
    require(selected == domain.profile['selectors'], 'original complete nineteen-selector plan differs')
    suite, identities = load_declared_suite(selected)
    require(list(identities) == domain.profile['test_ids'] and suite.countTestCases() == 183,
            'original complete source test IDs or order differ')
    return suite, identities


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-profile', choices=tuple(SOURCE_PROFILES), default=None)
    parser.add_argument('--report', type=Path)
    parser.add_argument('selectors', nargs='*')
    args = parser.parse_args()
    report = {'schema': SCHEMA + '.report', 'status': 'HOLD',
              'qualification': dict(QUALIFICATION),
              'historical_comparison_controls_passed': 0}
    passed = False
    try:
        with current_scope(source_profile=args.source_profile) as domain:
            suite, identities = load_original_suite(domain, args.selectors or None)
            report['original_source_test_ids'] = list(identities)
            report['current_132_source_admission'] = current_caller_admission(domain)
            report['current_source_contract'] = domain.current_contract()
            require(domain.registered, 'all current caller support must be registered')
            result = unittest.TextTestRunner(verbosity=2).run(suite)
            report['original_source_controls'] = {
                'scope': 'ORIGINAL_ASSERTIONS_WITH_ACTUAL_CURRENT_INPUTS',
                'planned': 183, 'executed': result.testsRun,
                'errors': [(case.id(), detail) for case, detail in result.errors],
                'failures': [(case.id(), detail) for case, detail in result.failures],
                'skipped': [(case.id(), detail) for case, detail in result.skipped],
                'expected_failures': len(result.expectedFailures),
                'unexpected_successes': len(result.unexpectedSuccesses),
                'historical_comparison_controls_executed': 0,
            }
            passed = (result.testsRun == 183 and result.wasSuccessful()
                      and not (result.errors or result.failures or result.skipped
                               or result.expectedFailures or result.unexpectedSuccesses))
            domain.verify()
    except (ValueError, OSError, ImportError) as error:
        report['refusal'] = str(error)
        print(str(error), file=sys.stderr)
    report['status'] = 'CURRENT_SOURCE_CONTROLS_PASS' if passed else 'HOLD'
    if args.report:
        args.report.write_bytes(canonical(report))
    print(json.dumps({'status': report['status'], 'qualification': QUALIFICATION}, sort_keys=True))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
