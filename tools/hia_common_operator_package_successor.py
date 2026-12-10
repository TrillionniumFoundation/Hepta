"""Bind COMMON, full-width operator and workspace sources pending production.

The complete B package remains a separately checked predecessor. Its actual
producer record continues to describe B. Current C source bytes have their own
physical capture and cannot borrow B's native contract or release status.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

from tools import hia_typed_native_package_successor as previous
from tools import hia_common_operator_successor as current

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_common_operator_package_successor.py'
AUTHOR = 'tools/generate_hia_common_operator_package_successor.py'
TEST = 'tests/test_hia_common_operator_package_successor.py'
PROFILE = 'tests/fixtures/hia_common_operator_package_source_successor_v1.json'
PROFILE_PIN = {'bytes': 843293, 'sha256': 'bd2bf43c1edc57577d8e64799c20fb2916c6438014444371c27b15bd2af91449'}
BASE_COMMIT = 'a2b18ab121ec3c955cb6bdbe87cf4f18d857b9f7'
FEATURE_COMMIT = 'fb54288bb052843cb393ce1a93ba581394ea0670'
SCHEMA = 'hepta.hia.common-operator-package-source-successor.v1'
STATUS = 'source_support_bound_pending_native_producer'
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
METADATA = 'docs/HIA_NATIVE_SELFHOST_METADATA.json'
NATIVE_CHANGES = (
    METADATA,
    'examples/hia_bootstrap/agent_stdio_dispatch.hepta',
    'examples/hia_bootstrap/agent_stdio_packer.hepta',
    'examples/hia_bootstrap/core_json_cli_packer.hepta',
    'examples/hia_bootstrap/core_json_frontend.hepta',
    'examples/hia_bootstrap/core_workspace_cli_packer.hepta',
    'examples/hia_bootstrap/elf_static_linker.hepta',
    'examples/hia_bootstrap/release_member_sources.tsv',
    'examples/hia_bootstrap/source_filter_member.hepta',
)
FEATURE_RELATIONS = (
    'docs/HIA_AGENT_STDIO_NATIVE.md',
    'docs/HIA_NATIVE_ELF_LINKER.md',
    *NATIVE_CHANGES,
    'hepta/hia_core_json_frontend_native.py',
    'tests/test_hia_agent_stdio.py',
    'tests/test_hia_borrowed_u64_descriptor.py',
    'tests/test_hia_borrowed_u64_export.py',
    'tests/test_hia_core_json_cli.py',
    'tests/test_hia_core_json_frontend_native.py',
    'tests/test_hia_elf_linker.py',
    'tests/test_hia_source_filter_member.py',
    'tools/build_hia_core_json_cli.py',
    'tools/compile_hia_core_json.py',
    'tools/export_hia_borrowed_u64_bootstrap.py',
    'tools/generate_hia_agent_stdio.py',
    'tools/generate_hia_core_json_cli.py',
    'tools/generate_hia_core_json_frontend.py',
    'tools/generate_hia_elf_linker.py',
    INVENTORY,
)
RELATION_PATHS = tuple(sorted(set(REGISTRATION) | set(FEATURE_RELATIONS)))
COMPONENT_SUPPORT = (
    'tools/generate_hia_common_source_phase_plans.py',
    'docs/HIA_WORKSPACE_INSTALLED_COMPOSITION.md',
    'tests/hia_common_operator_predecessor_controls.py',
    'tests/test_hia_common_operator_successor.py',
    'tests/test_hia_workspace_release_member.py',
    'tools/hia_borrowed_u64_operator_profile.py',
    'tools/hia_common_operator_native_prepare.py',
    'tools/hia_common_operator_successor.py',
)
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE, *COMPONENT_SUPPORT)
CHECKOUT_ONLY = previous.CHECKOUT_ONLY | frozenset((
    'tools/derive_hia_common_operator_publication.py',
    'tools/hia_common_operator_source_derivation.py',
    'tools/export_hia_common_operator_bootstrap.py',
    'tests/test_hia_common_operator_publication.py',
    'tools/author_hia_typed_native_distribution_frontend.py',
    'tests/test_hia_typed_native_distribution_authoring.py',
))
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def forward(before, relation):
    """Replay the whole reviewed feature edit, checking both complete endpoints."""
    require(pin(before) == relation['before'], 'feature registration predecessor differs')
    pieces, cursor = [], 0
    for edit in relation['edits']:
        at = edit['old_offset']
        old, new = bytes.fromhex(edit['old_hex']), bytes.fromhex(edit['new_hex'])
        require(type(at) is int and cursor <= at <= len(before)
            and before[at:at + len(old)] == old, 'complete feature registration splice differs')
        pieces.extend((before[cursor:at], new))
        cursor = at + len(old)
    result = b''.join((*pieces, before[cursor:]))
    require(pin(result) == relation['after'] and roundtrip(result, relation) == before,
            'complete feature registration forward/inverse differs')
    return result


def compose_registration(retained, feature_inventory):
    originals = {name: retained(name) for name in REGISTRATION}
    require(feature_inventory['path'] == INVENTORY, 'feature inventory path differs')
    originals[INVENTORY] = forward(originals[INVENTORY], feature_inventory)
    names = [line[8:] for line in originals[MANIFEST].decode().splitlines() if line.startswith('include ')]
    require(originals[MANIFEST].endswith(b'\n') and len(names) == len(set(names))
        and not set(names).intersection(ADDITIONAL_SUPPORT)
        and not CHECKOUT_ONLY.intersection(ADDITIONAL_SUPPORT), 'C package support domain differs')
    manifest = originals[MANIFEST] + b''.join(('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT)
    source = originals[INVENTORY]
    nodes = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES' for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple), 'C complete source inventory tuple differs')
    node = nodes[0]
    require(all((isinstance(value, ast.Constant) and type(value.value) is str)
        or (isinstance(value, ast.Starred) and isinstance(value.value, ast.Name))
        for value in node.elts), 'C complete source inventory expression differs')
    existing = {value.value for value in node.elts if isinstance(value, ast.Constant)}
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'C source inventory support overlaps')
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at - 1:at + 1] == b'\n)', 'C complete inventory delimiter differs')
    inventory = source[:at] + b''.join(('    ' + repr(name) + ',\n').encode()
        for name in ADDITIONAL_SUPPORT) + source[at:]
    before = b'from tools import hia_typed_native_package_successor as audit_successor'
    after = b'from tools import hia_common_operator_package_successor as audit_successor'
    require(originals[CALLER].count(before) == 1 and after not in originals[CALLER],
            'C package caller selection differs')
    caller = originals[CALLER].replace(before, after)
    assembly, count = re.subn(rb'(?m)^NATIVE_CAPTURE_PIN = [^\n]+$',
        ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode(), originals[ASSEMBLY])
    require(count == 1, 'one complete C assembly caller binding required')
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(PROFILE_PIN is not None and pin(canonical(selected)) == PROFILE_PIN,
            'selected complete C package profile differs')
    rows = selected['source_relations']
    originals = {name: roundtrip(read(name), row) for name, row in rows.items()}

    def retained(name):
        raw = read(name)
        if name in originals:
            require(pin(raw) == rows[name]['after'], 'current C package input changed: ' + name)
            return originals[name]
        return raw

    return retained


def native_state(read, retained):
    authority_raw, cold_raw = read(AUTHORITY), read(COLD_FILES)
    require(authority_raw == retained(AUTHORITY) and cold_raw == retained(COLD_FILES),
            'C package changed the complete native authority or cold catalog')
    paths, cold_paths = json.loads(authority_raw)['paths'], json.loads(cold_raw)['files']
    require(len(paths) == len(set(paths)) == 1924 and len(cold_paths) == len(set(cold_paths)) == 1923
        and set(paths) == set(cold_paths) | {CONTRACT}
        and not set(ADDITIONAL_SUPPORT).intersection(paths), 'C package/native domains differ')
    contract = read(CONTRACT)
    require(contract == retained(CONTRACT), 'pending C package cannot admit a new native producer output')
    changed = sorted(name for name in paths if read(name) != retained(name))
    require(changed == list(NATIVE_CHANGES), 'C changed more than its nine reviewed native inputs')
    metadata = read(METADATA)
    require(pin(metadata) == dict(zip(('bytes', 'sha256'), current.CURRENT_METADATA)),
            'C complete COMMON/operator metadata differs')
    require(current.metadata_operator(metadata) != retained(METADATA)
        and current.operator.metadata_retained(current.metadata_operator(metadata)) == retained(METADATA),
        'C metadata does not recover the complete B declaration')
    current.checked_receipt(read(current.RECEIPT_PATH))
    require(read(current.RECEIPT_PATH) == retained(current.RECEIPT_PATH),
            'C changed the retained original receipt or its 17-input domain')
    return {'status': 'pending_same_source_native_producer', 'production_record': None,
        'authority': pin(authority_raw), 'cold_catalog': pin(cold_raw),
        'authority_count': 1924, 'cold_count': 1923,
        'reviewed_changed_native_sources': changed, 'current_metadata': pin(metadata),
        'actual_existing_contract': pin(contract),
        'source_pins': {name: pin(read(name)) for name in sorted(cold_paths)},
        'existing_contract_qualifies_current_sources': False, 'historical_production_reused': False}


def profile(read):
    captured = {}

    def take(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw, 'C package input changed during capture: ' + name)
        captured[name] = raw
        return raw

    try:
        require(take(SELF) == EXECUTED_SOURCE, 'C package reader differs from executing source')
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN, 'complete C package profile differs')
        selected = previous.production.unique(raw)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'status', 'base_commit', 'feature_commit', 'predecessor_profile',
            'additional_sdist_support', 'source_relations', 'feature_inventory_relation',
            'support_source_pins', 'native_state', 'checkout_only_sources_read',
            'physical_capture_rewritten', 'native_execution_claimed', 'whole_cold_qualified',
            'whole_native_delivery_qualified'}
            and selected['schema'] == SCHEMA and selected['status'] == STATUS
            and selected['base_commit'] == BASE_COMMIT and selected['feature_commit'] == FEATURE_COMMIT
            and selected['predecessor_profile'] == {'path': previous.PROFILE, **previous.PROFILE_PIN}
            and selected['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and selected['checkout_only_sources_read'] == []
            and all(selected[key] is False for key in ('physical_capture_rewritten',
                'native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified')),
            'C package changed its pending source-only scope')
        require(set(selected['source_relations']) == set(RELATION_PATHS)
            and all(row['path'] == name for name, row in selected['source_relations'].items())
            and not set(RELATION_PATHS).intersection(CHECKOUT_ONLY), 'C complete source relation domain differs')
        require(set(selected['support_source_pins']) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                'C support source pin domain differs')
        for name, expected in selected['support_source_pins'].items():
            require(pin(take(name)) == expected, 'C current support source differs: ' + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained, selected['feature_inventory_relation'])
            == {name: take(name) for name in REGISTRATION}, 'C registration changed another source statement')
        previous.profile(retained)
        require(native_state(take, retained) == selected['native_state'], 'C current pending source identity differs')
        require(not set(captured).intersection(CHECKOUT_ONLY), 'checkout observer leaked into C package input capture')
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'C package input changed at terminal readback: ' + name)


def require_current_native_production(read):
    profile(read)
    raise ValueError('COMMON/operator package is pending its actual same-source native producer')


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)), 'C package predecessor manifest differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'C package support was already registered')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_contract'] = pin(read(AGENT_CONTRACT))
    result['common_operator_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS,
        'physical_manifest': pin(read(MANIFEST)), 'physical_caller': pin(read(CALLER)),
        'native_authority_count': 1924, 'cold_source_count': 1923,
        'native_production_pending': True, 'prior_B_production_is_current_authority': False,
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    return result
