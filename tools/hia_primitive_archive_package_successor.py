"""Bind the exact primitive archive classification to the current native package.

The complete prior package reader receives a checked historical byte inverse.
Every physical capture remains current. The native source domain and the actual
producer record remain unchanged; this host-source edit grants no new native,
cold, installed or delivery qualification.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

from tools import hia_public_typed_produced_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_primitive_archive_package_successor.py'
AUTHOR = 'tools/generate_hia_primitive_archive_package_successor.py'
TEST = 'tests/test_hia_primitive_archive_package_successor.py'
PROFILE = 'tests/fixtures/hia_primitive_archive_package_source_successor_v1.json'
PROFILE_PIN = {'bytes': 7000, 'sha256': '28bd3bd6fd9ab61c6acbbf207abd9bc3c315a5126c3513b4def004bdf38279f0'}
BASE_COMMIT = '2409b434eb1d6d1cd32d12d72aed9d0622877993'
FEATURE_COMMIT = 'cdd997c38616443786334d7529c64b12e41a2342'
SCHEMA = 'hepta.hia.primitive-archive-package-source-successor.v1'
STATUS = 'host_source_bound_native_inputs_unchanged'
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
TARGET = 'tools/hia_native_package_custody.py'
DEVELOPMENT_PATHS = (
    'examples/hia_bootstrap/core_primitive_json_cli_packer.hepta',
    'examples/hia_bootstrap/core_primitive_json_frontend.hepta',
)
BEFORE_PIN = {'bytes': 21701, 'sha256': '4b85c1ced56d971f486a27dfa879cba32f07c58b952656355452324d74bf4633'}
AFTER_PIN = {'bytes': 21997, 'sha256': '0699faa145025481d72851223e64e6eeed448770f4fe222b518606e7e259424c'}
RELATION_PATHS = tuple(sorted((*REGISTRATION, TARGET)))
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE)
CHECKOUT_ONLY = previous.CHECKOUT_ONLY
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def validate_feature(before, after):
    require(pin(before) == BEFORE_PIN and pin(after) == AFTER_PIN,
            'primitive archive complete feature endpoints differ')
    needle = b'DEVELOPMENT_PACKAGE_SOURCES = frozenset({\n'
    addition = (
        b'    # Explicit primitive frontend components are archived development sources.\n'
        b'    # The default public native owner uses its separate admitted 1934-source domain.\n'
        + b''.join(('    "' + name + '",\n').encode() for name in DEVELOPMENT_PATHS)
    )
    require(before.count(needle) == 1 and after == before.replace(needle, needle + addition),
            'primitive archive edit differs from the complete four-line addition')
    def bodies(raw):
        text = raw.decode()
        return {node.name: ast.get_source_segment(text, node) for node in ast.parse(text).body
                if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    require(bodies(before) == bodies(after),
            'primitive archive edit changed an original function or class')


def compose_registration(retained):
    originals = {name: retained(name) for name in REGISTRATION}
    names = [line[8:] for line in originals[MANIFEST].decode().splitlines()
             if line.startswith('include ')]
    require(originals[MANIFEST].endswith(b'\n') and len(names) == len(set(names))
            and not set(names).intersection(ADDITIONAL_SUPPORT)
            and not CHECKOUT_ONLY.intersection(ADDITIONAL_SUPPORT),
            'primitive archive package support domain differs')
    manifest = originals[MANIFEST] + b''.join(
        ('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT)
    source = originals[INVENTORY]
    nodes = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple),
            'primitive archive complete source inventory tuple differs')
    node = nodes[0]
    require(all((isinstance(value, ast.Constant) and type(value.value) is str)
                or (isinstance(value, ast.Starred) and isinstance(value.value, ast.Name))
                for value in node.elts),
            'primitive archive complete source inventory expression differs')
    existing = {value.value for value in node.elts if isinstance(value, ast.Constant)}
    require(not existing.intersection(ADDITIONAL_SUPPORT),
            'primitive archive source inventory support overlaps')
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at - 1:at + 1] == b'\n)', 'primitive archive inventory delimiter differs')
    inventory = source[:at] + b''.join(
        ('    ' + repr(name) + ',\n').encode() for name in ADDITIONAL_SUPPORT) + source[at:]
    before = b'from tools import hia_public_typed_produced_package_successor as audit_successor'
    after = b'from tools import hia_primitive_archive_package_successor as audit_successor'
    require(originals[CALLER].count(before) == 1 and after not in originals[CALLER],
            'primitive archive caller selection differs')
    caller = originals[CALLER].replace(before, after)
    assembly, count = re.subn(rb'(?m)^NATIVE_CAPTURE_PIN = [^\n]+$',
        ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode(), originals[ASSEMBLY])
    require(count == 1, 'one complete primitive archive caller binding required')
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(PROFILE_PIN is not None and pin(canonical(selected)) == PROFILE_PIN,
            'selected complete primitive archive profile differs')
    rows = selected['source_relations']
    originals = {name: roundtrip(read(name), row) for name, row in rows.items()}
    validate_feature(originals[TARGET], read(TARGET))

    def retained(name):
        raw = read(name)
        if name in originals:
            require(pin(raw) == rows[name]['after'],
                    'current primitive archive input changed: ' + name)
            return originals[name]
        return raw
    return retained


def native_state(read, retained):
    authority, cold, contract = (read(name) for name in (AUTHORITY, COLD_FILES, CONTRACT))
    require(authority == retained(AUTHORITY) and cold == retained(COLD_FILES)
            and contract == retained(CONTRACT),
            'primitive archive host edit changed a native authority, catalog or contract')
    paths, cold_paths = json.loads(authority)['paths'], json.loads(cold)['files']
    require(len(paths) == len(set(paths)) == 1934
            and len(cold_paths) == len(set(cold_paths)) == 1933
            and set(paths) == set(cold_paths) | {CONTRACT}
            and not set((*ADDITIONAL_SUPPORT, TARGET, *DEVELOPMENT_PATHS)).intersection(paths),
            'primitive archive package/native domains differ')
    rows = {}
    for name in sorted(paths):
        raw = read(name)
        require(raw == retained(name), 'primitive archive edit changed native source: ' + name)
        rows[name] = pin(raw)
    return {
        'authority': pin(authority), 'cold_catalog': pin(cold), 'native_contract': pin(contract),
        'authority_count': len(paths), 'cold_source_count': len(cold_paths),
        'complete_native_source_pins_sha256': pin(canonical(rows))['sha256'],
        'reviewed_changed_native_sources': [],
        'native_production_source_head': previous.production.SOURCE_HEAD,
        'native_production_source_tree': previous.production.SOURCE_TREE,
        'native_production_record_relabelled': False,
        'new_native_execution_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }


def profile(read):
    captured = {}
    def take(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw,
                'primitive archive input changed during capture: ' + name)
        captured[name] = raw
        return raw
    try:
        require(take(SELF) == EXECUTED_SOURCE,
                'primitive archive reader differs from executing source')
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete primitive archive source profile differs')
        selected = previous.production.unique(raw)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'status', 'base_commit', 'feature_commit', 'predecessor_profile',
            'additional_sdist_support', 'source_relations', 'support_source_pins',
            'native_state', 'checkout_only_sources_read', 'physical_capture_rewritten',
            'native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified'}
            and selected['schema'] == SCHEMA and selected['status'] == STATUS
            and selected['base_commit'] == BASE_COMMIT
            and selected['feature_commit'] == FEATURE_COMMIT
            and selected['predecessor_profile'] == {'path': previous.PROFILE, **previous.PROFILE_PIN}
            and selected['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and selected['checkout_only_sources_read'] == []
            and all(selected[key] is False for key in (
                'physical_capture_rewritten', 'native_execution_claimed',
                'whole_cold_qualified', 'whole_native_delivery_qualified')),
            'primitive archive profile changed its host-source-only scope')
        require(set(selected['source_relations']) == set(RELATION_PATHS)
            and all(row['path'] == name for name, row in selected['source_relations'].items())
            and not set(RELATION_PATHS).intersection(CHECKOUT_ONLY),
            'primitive archive complete source relation domain differs')
        require(set(selected['support_source_pins']) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                'primitive archive support source pin domain differs')
        for name, expected in selected['support_source_pins'].items():
            require(pin(take(name)) == expected,
                    'primitive archive current support source differs: ' + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained) == {name: take(name) for name in REGISTRATION},
                'primitive archive registration changed another source statement')
        previous.profile(retained)
        require(native_state(take, retained) == selected['native_state'],
                'primitive archive current native input identity differs')
        require(not set(captured).intersection(CHECKOUT_ONLY),
                'checkout observer leaked into primitive archive capture')
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw,
                    'primitive archive input changed at terminal readback: ' + name)


def require_current_native_production(read):
    selected = profile(read)
    retained = retained_reader(read, selected)
    return previous.require_current_native_production(retained)


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)),
            'primitive archive predecessor manifest differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT),
            'primitive archive support was already registered')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_contract'] = pin(read(AGENT_CONTRACT))
    result['primitive_archive_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS,
        'physical_manifest': pin(read(MANIFEST)), 'physical_caller': pin(read(CALLER)),
        'physical_custody_module': pin(read(TARGET)),
        'native_authority_count': 1934, 'cold_source_count': 1933,
        'complete_inverse_and_forward_replay_verified': True,
        'native_source_inputs_unchanged': True, 'native_production_record_relabelled': False,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    return result
