"""Close explicit package resources and retain complete original custody controls.

Complete predecessor bytes feed the unchanged previous readers. Every physical
capture remains current. Native sources and actual producer identity stay
unchanged; this host-source layer grants no new native or installed qualification.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

from tools import hia_primitive_archive_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_package_resource_closure_successor.py'
AUTHOR = 'tools/generate_hia_package_resource_closure_successor.py'
TEST = 'tests/test_hia_package_resource_closure_successor.py'
PROFILE = 'tests/fixtures/hia_package_resource_closure_source_successor_v1.json'
PROFILE_PIN = {'bytes': 11595, 'sha256': '49e2e5fe193d55a777bc0de26ab388282c4ad0c227b89c006e0fd7c8f846c643'}
BASE_COMMIT = 'b2afd5ece204d277d42f50cfcab7159007bbf906'
FEATURE_COMMIT = '4a0e039f1d2603ed750693996f21ad3bb65a928f'
SCHEMA = 'hepta.hia.package-resource-closure-source-successor.v1'
STATUS = 'complete_package_resources_bound_native_inputs_unchanged'
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
TARGET = 'tests/test_hia_native_package_custody.py'
BEFORE_PIN = {'bytes': 27042, 'sha256': 'c41a5c7d2949420f267d0512b0e8aedb6e830f7bd0fa2b83bd2da7001025cdad'}
AFTER_PIN = {'bytes': 27042, 'sha256': '4bd8b99b9c2992a19fabc38f7a67bf0f272b4eddfdb2cb0bf974917b41532003'}
RESOURCE_PINS = {
    'docs/HIA_NATIVE_SOURCE_AUTHORITY.json': {'bytes': 116577, 'sha256': 'b9a17f7b5741ca22b851f0d13cbf779185eb827b5d0d97160192d87d26558c19'},
    'examples/hia_bootstrap/native_controller_filter_packer.hepta': {'bytes': 14276, 'sha256': 'acacededc72234b76ce53af79ee311d7cd86fda7216e62992653f6ef5263281d'},
    'examples/hia_bootstrap/source_native_filter_pack.hepta': {'bytes': 34539, 'sha256': '970e4de3827db0631246415281fcd5a550461bb8cfebb003ffdf917b08d94d89'},
}
ADDITIONAL_RESOURCES = tuple(RESOURCE_PINS)
FEATURE_SUPPORT = (
    'tools/hia_public_native_package_custody.py',
    'tools/hia_public_native_package_cli_comparison.py',
    'tests/test_hia_public_native_package_custody.py',
    'tests/fixtures/hia_public_native_package_cli_comparison_v1.json',
    'tests/fixtures/hia_public_custody_comparison_source_relation_v1.json',
    'tests/fixtures/hia_public_custody_original_wheel_v1.json.gz',
)
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE, *FEATURE_SUPPORT)
ADDITIONAL_SDIST = (*ADDITIONAL_RESOURCES, *ADDITIONAL_SUPPORT)
ADDITIONAL_INVENTORY = (AUTHORITY, *ADDITIONAL_SUPPORT)
RELATION_PATHS = tuple(sorted((*REGISTRATION, TARGET)))
CHECKOUT_ONLY = previous.CHECKOUT_ONLY
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def validate_feature(before, after):
    require(pin(before) == BEFORE_PIN and pin(after) == AFTER_PIN,
            'complete original custody selector endpoints differ')
    old = b'    from tools.hia_native_package_source_history import retain_original_guard_suite\n'
    new = b'    from tools.hia_public_native_package_custody import retain_original_guard_suite\n'
    require(before.count(old) == 1 and after == before.replace(old, new),
            'custody selection changed another original statement')
    def originals(raw):
        text = raw.decode()
        return {node.name: ast.get_source_segment(text, node)
                for node in ast.parse(text).body
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name != 'load_tests'}
    require(originals(before) == originals(after),
            'an original custody test method, class or helper changed')


def compose_registration(retained):
    originals = {name: retained(name) for name in REGISTRATION}
    names = [line[8:] for line in originals[MANIFEST].decode().splitlines()
             if line.startswith('include ')]
    require(originals[MANIFEST].endswith(b'\n') and len(names) == len(set(names))
            and not set(names).intersection(ADDITIONAL_SDIST)
            and not CHECKOUT_ONLY.intersection(ADDITIONAL_SDIST),
            'package resource closure package support domain differs')
    manifest = originals[MANIFEST] + b''.join(
        ('include ' + name + '\n').encode() for name in ADDITIONAL_SDIST)
    source = originals[INVENTORY]
    nodes = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple),
            'package resource closure complete source inventory tuple differs')
    node = nodes[0]
    require(all((isinstance(value, ast.Constant) and type(value.value) is str)
                or (isinstance(value, ast.Starred) and isinstance(value.value, ast.Name))
                for value in node.elts),
            'package resource closure complete source inventory expression differs')
    existing = {value.value for value in node.elts if isinstance(value, ast.Constant)}
    require(not existing.intersection(ADDITIONAL_INVENTORY),
            'package resource closure source inventory support overlaps')
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at - 1:at + 1] == b'\n)', 'package resource closure inventory delimiter differs')
    inventory = source[:at] + b''.join(
        ('    ' + repr(name) + ',\n').encode() for name in ADDITIONAL_INVENTORY) + source[at:]
    before = b'from tools import hia_primitive_archive_package_successor as audit_successor'
    after = b'from tools import hia_package_resource_closure_successor as audit_successor'
    require(originals[CALLER].count(before) == 1 and after not in originals[CALLER],
            'package resource closure caller selection differs')
    caller = originals[CALLER].replace(before, after)
    assembly, count = re.subn(rb'(?m)^NATIVE_CAPTURE_PIN = [^\n]+$',
        ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode(), originals[ASSEMBLY])
    require(count == 1, 'one complete package resource closure caller binding required')
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(PROFILE_PIN is not None and pin(canonical(selected)) == PROFILE_PIN,
            'selected complete package resource closure profile differs')
    rows = selected['source_relations']
    require(set(rows) == set(RELATION_PATHS), 'complete resource source relation domain differs')
    originals = {name: roundtrip(read(name), row) for name, row in rows.items()}
    validate_feature(originals[TARGET], read(TARGET))

    def retained(name):
        raw = read(name)
        if name in originals:
            require(pin(raw) == rows[name]['after'],
                    'current package resource closure input changed: ' + name)
            return originals[name]
        return raw
    return retained


def resource_state(read):
    manifest = read(MANIFEST).decode().splitlines()
    for name, expected in RESOURCE_PINS.items():
        require(manifest.count('include ' + name) == 1 and pin(read(name)) == expected,
                'complete resource is absent, duplicated or changed: ' + name)
    return {'added_explicit_resources': RESOURCE_PINS, 'resource_bytes_changed': False,
            'new_native_execution_claimed': False, 'installed_qualification_transferred': False}


def native_state(read, retained):
    authority, cold, contract = (read(name) for name in (AUTHORITY, COLD_FILES, CONTRACT))
    require(authority == retained(AUTHORITY) and cold == retained(COLD_FILES)
            and contract == retained(CONTRACT),
            'package resource closure host edit changed a native authority, catalog or contract')
    paths, cold_paths = json.loads(authority)['paths'], json.loads(cold)['files']
    require(len(paths) == len(set(paths)) == 1934
            and len(cold_paths) == len(set(cold_paths)) == 1933
            and set(paths) == set(cold_paths) | {CONTRACT}
            and not set((*ADDITIONAL_SUPPORT, TARGET)).intersection(paths)
            and set(ADDITIONAL_RESOURCES) <= set(paths),
            'package resource closure package/native domains differ')
    rows = {}
    for name in sorted(paths):
        raw = read(name)
        require(raw == retained(name), 'package resource closure edit changed native source: ' + name)
        rows[name] = pin(raw)
    return {
        'authority': pin(authority), 'cold_catalog': pin(cold), 'native_contract': pin(contract),
        'authority_count': len(paths), 'cold_source_count': len(cold_paths),
        'complete_native_source_pins_sha256': pin(canonical(rows))['sha256'],
        'reviewed_changed_native_sources': [],
        'native_production_source_head': previous.previous.production.SOURCE_HEAD,
        'native_production_source_tree': previous.previous.production.SOURCE_TREE,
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
                'package resource closure input changed during capture: ' + name)
        captured[name] = raw
        return raw
    try:
        require(take(SELF) == EXECUTED_SOURCE,
                'package resource closure reader differs from executing source')
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete package resource closure source profile differs')
        selected = previous.previous.production.unique(raw)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'status', 'base_commit', 'feature_commit', 'predecessor_profile',
            'additional_sdist_resources', 'additional_sdist_support', 'additional_source_inventory',
            'source_relations', 'support_source_pins', 'resource_state', 'native_state', 'checkout_only_sources_read', 'physical_capture_rewritten',
            'native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified'}
            and selected['schema'] == SCHEMA and selected['status'] == STATUS
            and selected['base_commit'] == BASE_COMMIT
            and selected['feature_commit'] == FEATURE_COMMIT
            and selected['predecessor_profile'] == {'path': previous.PROFILE, **previous.PROFILE_PIN}
            and selected['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and selected['additional_sdist_resources'] == list(ADDITIONAL_RESOURCES)
            and selected['additional_source_inventory'] == list(ADDITIONAL_INVENTORY)
            and selected['checkout_only_sources_read'] == []
            and all(selected[key] is False for key in (
                'physical_capture_rewritten', 'native_execution_claimed',
                'whole_cold_qualified', 'whole_native_delivery_qualified')),
            'package resource closure profile changed its host-source-only scope')
        require(set(selected['source_relations']) == set(RELATION_PATHS)
            and all(row['path'] == name for name, row in selected['source_relations'].items())
            and not set(RELATION_PATHS).intersection(CHECKOUT_ONLY),
            'package resource closure complete source relation domain differs')
        require(set(selected['support_source_pins']) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                'package resource closure support source pin domain differs')
        for name, expected in selected['support_source_pins'].items():
            require(pin(take(name)) == expected,
                    'package resource closure current support source differs: ' + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained) == {name: take(name) for name in REGISTRATION},
                'package resource closure registration changed another source statement')
        require(resource_state(take) == selected['resource_state'], 'complete resource state differs')
        previous.profile(retained)
        require(native_state(take, retained) == selected['native_state'],
                'package resource closure current native input identity differs')
        require(not set(captured).intersection(CHECKOUT_ONLY),
                'checkout observer leaked into package resource closure capture')
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw,
                    'package resource closure input changed at terminal readback: ' + name)


def require_current_native_production(read):
    selected = profile(read)
    retained = retained_reader(read, selected)
    return previous.require_current_native_production(retained)


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)),
            'package resource closure predecessor manifest differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SDIST),
            'package resource closure support was already registered')
    result['additional_sdist_support'] += list(ADDITIONAL_SDIST)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_contract'] = pin(read(AGENT_CONTRACT))
    result['package_resource_closure_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS,
        'physical_manifest': pin(read(MANIFEST)), 'physical_caller': pin(read(CALLER)),
        'physical_custody_test': pin(read(TARGET)),
        'native_authority_count': 1934, 'cold_source_count': 1933,
        'complete_inverse_and_forward_replay_verified': True,
        'native_source_inputs_unchanged': True, 'native_production_record_relabelled': False,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    return result
