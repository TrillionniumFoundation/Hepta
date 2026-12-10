"""Bind actual typed native producer bytes to the complete pending package.

The retained A view is used only to replay its pending package assertions. The
current physical view contains the actual 24 native outputs and their source
bound production record. Cold, installed and complete delivery qualification
are deliberately not conferred by this source-provenance layer.
"""
from __future__ import annotations

import ast
import gzip
import json
from pathlib import Path
import re

from tools import hia_typed_borrowed_package_successor as previous
from tools import hia_typed_native_contract_production as production

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_typed_native_package_successor.py'
AUTHOR = 'tools/generate_hia_typed_native_package_successor.py'
TEST = 'tests/test_hia_typed_native_package_successor.py'
PROFILE = 'tests/fixtures/hia_typed_native_package_source_successor_v1.json'
EVIDENCE = 'docs/hia_typed_native_package_evidence/native-contract-production.json.gz'
PROFILE_PIN = {'bytes': 2539026, 'sha256': 'ee86deec4dab108e64c38959ccf92b4d4c8a6cc12d238a3eb7d30159c79253ab'}
BASE_COMMIT = production.SOURCE_HEAD
SCHEMA = 'hepta.hia.typed-native-package-source-successor.v1'
STATUS = 'source_bound_to_actual_native_production'
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
QUALIFIER = 'tools/qualify_hia_native_default_distribution.py'
NATIVE_OUTPUTS = (
    'docs/HIA_ARTIFACT_PAGE_MANIFEST_CURRENT_RECORDS.json',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'docs/HIA_WORKER_MANIFEST_COMPAT_V1_RECORDS.json',
    'docs/HIA_WORKER_MANIFEST_DEFAULT_RECORDS.json',
    'examples/hia_bootstrap/artifact_page_manifest_current_tables.hiastd',
    'examples/hia_bootstrap/cold_build_recipe.hiadat',
    'examples/hia_bootstrap/cold_build_sources.hiadat',
    'examples/hia_bootstrap/cold_source_bootstrap_recipe.hiadat',
    'examples/hia_bootstrap/source_artifact_page_manifest_current.hepta',
    'examples/hia_bootstrap/source_release_cold_admit.hepta',
    'examples/hia_bootstrap/source_worker_install_identity.hepta',
    'examples/hia_bootstrap/source_worker_manifest_compat_v1.hepta',
    'examples/hia_bootstrap/source_worker_manifest_current.hepta',
    'examples/hia_bootstrap/source_worker_manifest_default.hepta',
    'examples/hia_bootstrap/worker_install_dag.hepta',
    'examples/hia_bootstrap/worker_install_identity_paths.hiastd',
    'examples/hia_bootstrap/worker_install_owner.hepta',
    'examples/hia_bootstrap/worker_install_v1_dag.hepta',
    'examples/hia_bootstrap/worker_install_v1_owner.hepta',
    'examples/hia_bootstrap/worker_install_v2_dag.hepta',
    'examples/hia_bootstrap/worker_install_v2_owner.hepta',
    'examples/hia_bootstrap/worker_manifest_compat_v1_tables.hiastd',
    'examples/hia_bootstrap/worker_manifest_current_tables.hiastd',
    'examples/hia_bootstrap/worker_manifest_default_tables.hiastd',
)
RELATION_PATHS = tuple(sorted((*REGISTRATION, *NATIVE_OUTPUTS, QUALIFIER)))
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE, production.SELF, EVIDENCE)
CHECKOUT_ONLY = previous.CHECKOUT_ONLY | frozenset((
    'tests/test_hia_default_qualification_directories.py',
))
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def compose_registration(retained):
    originals = {name: retained(name) for name in REGISTRATION}
    names = [line[8:] for line in originals[MANIFEST].decode().splitlines() if line.startswith('include ')]
    require(originals[MANIFEST].endswith(b'\n') and len(names) == len(set(names))
        and not set(names).intersection(ADDITIONAL_SUPPORT)
        and not CHECKOUT_ONLY.intersection(ADDITIONAL_SUPPORT), 'native package support scope differs')
    manifest = originals[MANIFEST] + b''.join(('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT)
    source = originals[INVENTORY]
    values = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES' for target in node.targets)]
    require(len(values) == 1 and isinstance(values[0], ast.Tuple), 'complete package source tuple differs')
    node = values[0]
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at - 1:at + 1] == b'\n)', 'complete package source tuple delimiter differs')
    inventory = source[:at] + b''.join(('    ' + repr(name) + ',\n').encode()
                                     for name in ADDITIONAL_SUPPORT) + source[at:]
    before = b'from tools import hia_typed_borrowed_package_successor as audit_successor'
    after = b'from tools import hia_typed_native_package_successor as audit_successor'
    require(originals[CALLER].count(before) == 1 and after not in originals[CALLER],
        'complete package caller selection differs')
    caller = originals[CALLER].replace(before, after)
    assembly, count = re.subn(rb'(?m)^NATIVE_CAPTURE_PIN = [^\n]+$',
        ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode(), originals[ASSEMBLY])
    require(count == 1, 'one complete assembly caller binding required')
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(PROFILE_PIN is not None and pin(canonical(selected)) == PROFILE_PIN,
        'selected native package profile differs')
    rows = selected['source_relations']
    originals = {name: roundtrip(read(name), row) for name, row in rows.items()}

    def retained(name):
        current = read(name)
        if name in originals:
            require(pin(current) == rows[name]['after'], 'current native package source changed: ' + name)
            return originals[name]
        return current

    return retained


def decode_production(raw):
    require(type(raw) is bytes and raw[:3] == b'\x1f\x8b\x08' and len(raw) <= 8 << 20,
        'actual native production archive differs')
    body = gzip.decompress(raw)
    require(len(body) <= 64 << 20, 'actual native production archive exceeds its fixed scope')
    value = production.unique(body)
    require(canonical(value) == body, 'actual native production record is not canonical')
    return value


def profile(read):
    captured = {}

    def take(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw, 'native package input changed during capture: ' + name)
        captured[name] = raw
        return raw

    try:
        require(take(SELF) == EXECUTED_SOURCE and take(production.SELF) == production.EXECUTED_SOURCE,
            'native package reader differs from its executing source')
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN, 'complete native package profile differs')
        selected = production.unique(raw)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'status', 'base_commit', 'predecessor_profile', 'additional_sdist_support',
            'source_relations', 'support_source_pins', 'production_evidence', 'native_production',
            'checkout_only_sources_read', 'physical_capture_rewritten', 'historical_qualification_reused',
            'whole_cold_qualified', 'whole_native_delivery_qualified'}
            and selected['schema'] == SCHEMA and selected['status'] == STATUS
            and selected['base_commit'] == BASE_COMMIT
            and selected['predecessor_profile'] == {'path': previous.PROFILE, **previous.PROFILE_PIN}
            and selected['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and selected['checkout_only_sources_read'] == []
            and all(selected[key] is False for key in ('physical_capture_rewritten',
                'historical_qualification_reused', 'whole_cold_qualified', 'whole_native_delivery_qualified')),
            'native package changed its source-provenance-only scope')
        require(set(selected['source_relations']) == set(RELATION_PATHS)
            and all(row['path'] == name for name, row in selected['source_relations'].items()),
            'native package complete relation domain differs')
        require(set(selected['support_source_pins']) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE, EVIDENCE},
            'native package support pin domain differs')
        for name, expected in selected['support_source_pins'].items():
            require(pin(take(name)) == expected, 'actual native package support differs: ' + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained) == {name: take(name) for name in REGISTRATION},
            'native package registration changed another statement')
        prior = previous.profile(retained)
        require(take(AUTHORITY) == retained(AUTHORITY) and take(COLD_FILES) == retained(COLD_FILES),
            'native package changed the admitted 1924/1923 domains')
        evidence = take(EVIDENCE)
        require(selected['production_evidence'] == {'path': EVIDENCE, **pin(evidence)},
            'complete actual native production evidence differs')
        actual = production.validate(decode_production(evidence), take, retained, prior)
        require(actual == selected['native_production'] and actual['changed_sources'] == list(NATIVE_OUTPUTS),
            'actual native production differs from its complete package binding')
        require(not set(captured).intersection(CHECKOUT_ONLY), 'checkout observer leaked into installed package reads')
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'native package input changed at terminal readback: ' + name)


def require_current_native_production(read):
    """Return proven source provenance; this is not a cold or installed gate."""
    return profile(read)['native_production']


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)), 'native package predecessor manifest differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'native package support is already registered')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_contract'] = pin(read(AGENT_CONTRACT))
    result['typed_native_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS,
        'physical_manifest': pin(read(MANIFEST)), 'physical_caller': pin(read(CALLER)),
        'physical_agent_contract': pin(read(AGENT_CONTRACT)),
        'native_authority_count': 1924, 'cold_source_count': 1923,
        'actual_native_production': selected['native_production'],
        'prior_pending_profile_preserved': True, 'historical_qualification_reused': False,
        'complete_inverse_and_forward_replay_verified': True, 'physical_capture_rewritten': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    return result
