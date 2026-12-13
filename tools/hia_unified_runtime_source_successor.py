"""Closed 1889-source successor for the integrated native runtime.

All comparisons are explicitly reconstructed data. Actual current bytes remain
in the physical capture. This module registers one new native HIA source and
two changed HIA bodies; it transfers no cold, installation or execution result.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from tools import hia_enum_workspace_source_successor as enum_source
from tools import hia_native_encoder_source_successor as retained
from tools import hia_audit_package_successor as splice

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_unified_runtime_source_successor.py'
ENTRY = 'tools/hia_unified_runtime_native_profile.py'
TEST = 'tests/test_hia_unified_runtime_native_profile.py'
PROFILE = 'tests/fixtures/hia_unified_runtime_source_successor_v1.json'
GUIDE = 'docs/HIA_UNIFIED_NATIVE_RUNTIME_1889.md'
PROFILE_PIN = None
SCHEMA = 'hepta.hia.unified-runtime-source-successor.v1'
SCOPE = 'ONE_NATIVE_LEDGER_AND_TWO_WIRE_BODIES_WITH_COMPLETE_1888_SOURCE_INVERSE'
BASE_HEAD = '6e7111358cf738a4cbae58d1a1c5573b5b7303e8'
BASE_TREE = '58c9f77acd5c7644b1fb70bd02dbcbd2e4e69476'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COLD = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
REGISTRATIONS = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
NATIVE_ADDITION = 'examples/hia_bootstrap/installed_release_ledger.hepta'
NATIVE_CHANGES = (
    'examples/hia_bootstrap/mcp_service_session.hepta',
    'examples/hia_bootstrap/mcp_http_session_policy.hepta',
)
HOST_CHANGES = (
    'tools/generate_hia_mcp_service_session.py',
    'tools/bind_hia_installed_worker_provider.py',
)
RELATIONS = (AUTHORITY, COLD, *REGISTRATIONS, *NATIVE_CHANGES, *HOST_CHANGES)
# Populated by the registration author before the relation is bound.
# Unbound source is deliberately unusable.
SUPPORT_SOURCES = ()
PARENTS = {}
BASE_ENDPOINTS = {}
CONSTRUCTOR_REGISTRATION_NAMES = ()
CONSTRUCTOR_REGISTRATION_ENDPOINTS = {}
CONTRIBUTIONS = {}
QUALIFICATION = {
    'physical_capture_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_qualified': False,
    'cold_qualified': False,
    'installed_worker_qualified': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('unified native source successor: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate source relation field')
        result[key] = value
    return result


def template(raw):
    value, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
                           b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete relation binding required')
    return value


def declared(name):
    values = [node.value for node in ast.parse(EXECUTED_SOURCE).body
              if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name
                      for target in node.targets)]
    require(len(values) == 1, 'one complete source declaration required: ' + name)
    return ast.literal_eval(values[0])


def parent(module, read):
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(name in PARENTS and path == ROOT / name,
            'undeclared complete retained reader')
    raw = read(name)
    require(pin(raw) == PARENTS[name], 'complete retained reader differs: ' + name)
    retained.loaded_functions(module, raw)
    return raw


def predecessor(raw, name, selected):
    require(name in RELATIONS, 'undeclared predecessor input')
    row = selected['source_relations'][name]
    before = splice.project(raw, row, reverse=True)
    require(splice.project(before, row, reverse=False) == raw,
            'complete source forward replay differs: ' + name)
    return before


def catalog_predecessor(raw, *, cold, selected):
    name, key = (COLD, 'files') if cold else (AUTHORITY, 'paths')
    before = predecessor(raw, name, selected)
    require(pin(before) == BASE_ENDPOINTS[name],
            'complete retained 1888 catalog differs')
    original = json.loads(before, object_pairs_hook=unique)
    current = json.loads(raw, object_pairs_hook=unique)
    expected = dict(original, **{key: sorted([*original[key], NATIVE_ADDITION])})
    require(len(original[key]) == 1888 - int(cold)
            and NATIVE_ADDITION not in original[key]
            and current == expected and canonical(current) == raw
            and len(current[key]) == len(set(current[key])) == 1889 - int(cold)
            and all(not path.endswith(('.py', '.rs', '.elf', '.flat'))
                    for path in current[key])
            and (CONTRACT in current[key]) == (not cold),
            'native domain changes more than the one declared HIA addition')
    require(set(NATIVE_CHANGES) <= set(original[key]),
            'changed wire bodies must already be retained native inputs')
    return before


def _registration_membership(before, current, names):
    from tools import hia_scalar_workspace_native_prepare as previous
    old_manifest, old_contract = (before[name] for name in REGISTRATIONS)
    manifest, contract = (current[name] for name in REGISTRATIONS)
    additions = {('include ' + name + '\n').encode() for name in names}
    lines = manifest.splitlines(keepends=True)
    require(all(lines.count(line) == 1 for line in additions)
            and b''.join(line for line in lines if line not in additions) == old_manifest,
            'manifest changes more than the exact named additions')
    old_names, now_names = previous._source_files(old_contract), previous._source_files(contract)
    require(all(now_names.count(name) == 1 and name not in old_names for name in names)
            and tuple(name for name in now_names if name not in names) == old_names,
            'construction declaration changes its retained source sequence')
    tree, original = ast.parse(contract), ast.parse(old_contract)
    declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                for target in node.targets)]
    require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
            'one complete construction source tuple required')
    declarations[0].elts = [node for node in declarations[0].elts
        if not (isinstance(node, ast.Constant) and node.value in names)]
    require(ast.dump(tree, include_attributes=False) ==
            ast.dump(original, include_attributes=False),
            'complete construction registration AST inverse differs')


def check_registration(selected, read):
    current = {name: read(name) for name in REGISTRATIONS}
    before = {name: predecessor(raw, name, selected)
              for name, raw in current.items()}
    _registration_membership(before, current, SUPPORT_SOURCES)


def constructor_registration_predecessor(raw, name, selected):
    """The retained A8/A9 -> acc84 comparison removes only the A7 support block."""
    require(name in REGISTRATIONS, 'undeclared constructor registration')
    row = selected['constructor_registration_relations'][name]
    require(pin(raw) == CONSTRUCTOR_REGISTRATION_ENDPOINTS[name]['after'],
            'complete A8/A9 registration differs')
    result = splice.project(raw, row, reverse=True)
    require(pin(result) == CONSTRUCTOR_REGISTRATION_ENDPOINTS[name]['before']
            and splice.project(result, row, reverse=False) == raw,
            'complete retained constructor registration inverse differs')
    return result


def enum_input(raw, name, selected):
    before = predecessor(raw, name, selected) if name in RELATIONS else raw
    return (constructor_registration_predecessor(before, name, selected)
            if name in REGISTRATIONS else before)


def relation(read):
    require(read(SELF) == EXECUTED_SOURCE and
            (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing source selector differs')
    retained.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    require(PROFILE_PIN is not None and PROFILE_PIN == declared('PROFILE_PIN'),
            'source relation is unbound or its declaration changed')
    for name in ('SUPPORT_SOURCES', 'PARENTS', 'BASE_ENDPOINTS',
                 'CONSTRUCTOR_REGISTRATION_NAMES',
                 'CONSTRUCTOR_REGISTRATION_ENDPOINTS', 'CONTRIBUTIONS', 'QUALIFICATION'):
        require(globals()[name] == declared(name),
                'executing complete source declaration changed: ' + name)
    require(SUPPORT_SOURCES and len(SUPPORT_SOURCES) == len(set(SUPPORT_SOURCES))
            and NATIVE_ADDITION in SUPPORT_SOURCES
            and not set(SUPPORT_SOURCES).intersection(RELATIONS),
            'new support registration domain differs')
    parent(retained, read)
    parent(splice, read)
    parent(enum_source, read)
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete current source relation differs')
    value = json.loads(raw, object_pairs_hook=unique)
    require(canonical(value) == raw and set(value) == {
        'schema', 'scope', 'source_base', 'native_addition', 'native_changes',
        'source_relations', 'constructor_registration_relations',
        'support', 'parents', 'contributions', 'reader_template', 'qualification'},
        'complete relation fields differ')
    require(value['schema'] == SCHEMA and value['scope'] == SCOPE
            and value['source_base'] == {'head': BASE_HEAD, 'tree': BASE_TREE}
            and value['native_addition'] == NATIVE_ADDITION
            and value['native_changes'] == list(NATIVE_CHANGES)
            and set(value['source_relations']) == set(RELATIONS)
            and set(value['constructor_registration_relations']) == set(REGISTRATIONS)
            and set(value['support']) == set(SUPPORT_SOURCES) - {SELF, PROFILE}
            and value['parents'] == PARENTS
            and value['contributions'] == CONTRIBUTIONS
            and value['reader_template'] == pin(template(EXECUTED_SOURCE))
            and value['qualification'] == QUALIFICATION
            and all(flag is False for flag in value['qualification'].values()),
            'relation changes the closed source or qualification domain')
    for name, expected in PARENTS.items():
        require(pin(read(name)) == expected, 'complete retained source differs: ' + name)
    for name, expected in value['support'].items():
        require(pin(read(name)) == expected, 'complete current support differs: ' + name)
    for name, row in value['source_relations'].items():
        require(set(row) == {'path', 'before', 'after', 'edits'} and row['path'] == name
                and row['before'] == BASE_ENDPOINTS[name],
                'complete relation endpoint or fields differ')
        predecessor(read(name), name, value)
    for name, item in CONTRIBUTIONS.items():
        require(set(item) == {'source_commit', 'bytes', 'sha256'}
                and len(item['source_commit']) == 40
                and pin(read(name)) == {key: item[key] for key in ('bytes', 'sha256')},
                'complete frozen contribution differs: ' + name)
    for name in (AUTHORITY, COLD):
        catalog_predecessor(read(name), cold=name == COLD, selected=value)
    check_registration(value, read)
    a8 = {name: predecessor(read(name), name, value) for name in REGISTRATIONS}
    acc84 = {}
    for name, row in value['constructor_registration_relations'].items():
        require(set(row) == {'path', 'before', 'after', 'edits'} and row['path'] == name
                and {key: row[key] for key in ('before', 'after')} ==
                    CONSTRUCTOR_REGISTRATION_ENDPOINTS[name],
                'complete constructor registration relation differs')
        acc84[name] = constructor_registration_predecessor(a8[name], name, value)
    _registration_membership(acc84, a8, CONSTRUCTOR_REGISTRATION_NAMES)
    return value


class PreviousInputs:
    """Current captured bytes -> explicitly named acc84 comparison data."""
    def __init__(self, capture, selected):
        self.capture, self.selected = capture, selected

    def take(self, name):
        return enum_input(self.capture.take(name), name, self.selected)

    def verify(self):
        self.capture.verify()


def current_observation():
    from tools import hia_native_package_cli_history as custody
    from tools import build_hia_json_preflight as preflight
    capture = custody._Capture(ROOT)
    selected = relation(capture.take)
    authority = json.loads(capture.take(AUTHORITY), object_pairs_hook=unique)['paths']
    cold = json.loads(capture.take(COLD), object_pairs_hook=unique)['files']
    require(len(authority) == 1889 and len(cold) == 1888
            and set(authority) == set(cold) | {CONTRACT},
            'complete current source domains differ')
    capture.take(CONTRACT)
    try:
        observed = preflight.current_sources()
    except ValueError as error:
        require(str(error) == 'release source contract differs from the current source closure',
                'current native contract failed for another reason: ' + str(error))
        status, refusal = 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT', str(error)
    else:
        require(set(observed) == set(authority),
                'current native contract admitted another source domain')
        status, refusal = 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED', None
    capture.verify()
    return {'schema': SCHEMA + '.current-observation', 'source_count': 1889,
            'cold_source_count': 1888, 'contract_status': status,
            'contract_refusal': refusal, 'relation': {'path': PROFILE, **PROFILE_PIN},
            'physical_source_count': len(capture.files),
            'qualification': dict(QUALIFICATION)}
