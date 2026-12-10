"""Compose the reviewed integration with complete retained package sources.

Physical captures always retain the actual current files. Prior package readers
receive separately verified complete predecessors for their fixed comparisons.
This reader publishes source identities, never native execution qualification.
"""
import ast
import json
from pathlib import Path

from tools import hia_cli_custody_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_integrated_package_successor.py'
AUTHOR = 'tools/generate_hia_integrated_package_successor.py'
TEST = 'tests/test_hia_integrated_package_successor.py'
PROFILE = 'tests/fixtures/hia_integrated_package_source_successor_v1.json'
PROFILE_PIN = {'bytes': 788274, 'sha256': 'c14770b0c6186765fd879ce4764abe356842944ccb715e415ad68df8416fcdf4'}
BASE_COMMIT = '882a55233bfe557418a545ed233105fa4adb32af'
TRACE_COMMIT = '9dcc8256ef89d18cc959b77bfd8eb8107c1a3f64'
TRACE = 'tools/build_hia_native_distribution.py'
TRACE_PREVIOUS = {'bytes': 48886, 'sha256': '14605d2456af74e4c2b188c4d6ebc4311daa6d141aa7b71f5a38affc34dd8f06'}
TRACE_CURRENT = {'bytes': 51201, 'sha256': 'da2bb4145aeecd99657edd251a6db5bfe8a3be2c880bce68d0651951d1408174'}
MANIFEST, INVENTORY, CALLER, ASSEMBLY = previous.MANIFEST, previous.SOURCE_INVENTORY, previous.CALLER, previous.ASSEMBLY
REGISTRATION = (MANIFEST, INVENTORY, CALLER, ASSEMBLY)
AUTHORITY, COLD_FILES = previous.previous.AUTHORITY, previous.previous.COLD_FILES
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PRODUCTION = 'docs/hia_background_bridge_successor_evidence/native-contract-production.json.gz'
ADDITIONAL_SUPPORT = (
    SELF, AUTHOR, TEST, PROFILE,
    'tests/test_hia_verified_record_bootstrap_source.py',
    'tools/hia_native_package_cli_input_successor.py',
    'tests/test_hia_native_package_cli_input_successor.py',
    'tests/fixtures/hia_native_package_cli_input_successor_v1.json',
    'tools/hia_native_package_optional_target_successor.py',
    'tests/test_hia_native_package_optional_target_successor.py',
    'tests/fixtures/hia_native_package_optional_target_successor_v1.json',
    'docs/HIA_BACKGROUND_BRIDGE_SUCCESSOR_V1.json',
    'docs/hia_background_bridge_successor_evidence/README.md',
    'docs/hia_background_bridge_successor_evidence/native-contract-production.json.gz',
    'docs/hia_background_bridge_successor_evidence/native-derivation.json.gz',
    'docs/hia_background_bridge_successor_evidence/observer.py.txt',
    'docs/hia_background_bridge_successor_evidence/source-builder.json',
    'docs/hia_background_bridge_successor_evidence/source-builder.py.txt',
    'tests/hia_background_bridge_predecessor_controls.py',
    'tests/test_hia_background_bridge_feedback.py',
    'tests/test_hia_background_bridge_successor.py',
    'tools/hia_background_bridge_native_prepare.py',
    'tools/hia_background_bridge_prepare.py',
    'tools/hia_background_bridge_successor.py',
)
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def compose_registration(retained):
    """Append the explicit support set and change only the two reader bindings."""
    old = {name: retained(name) for name in REGISTRATION}
    names = [line.removeprefix('include ') for line in old[MANIFEST].decode().splitlines()
             if line.startswith('include ')]
    require(old[MANIFEST].endswith(b'\n') and len(names) == len(set(names))
            and not set(names).intersection(ADDITIONAL_SUPPORT), 'integration manifest predecessor differs')
    manifest = old[MANIFEST] + b''.join(('include ' + name + '\n').encode()
                                      for name in ADDITIONAL_SUPPORT)
    source = old[INVENTORY]
    nodes = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple), 'integration source inventory differs')
    node = nodes[0]
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at:at + 1] == b')' and source[at - 1:at] == b'\n', 'integration inventory delimiter differs')
    inventory = source[:at] + b''.join(('    ' + repr(name) + ',\n').encode()
                                      for name in ADDITIONAL_SUPPORT) + source[at:]
    before = b'from tools import hia_cli_custody_package_successor as audit_successor'
    after = b'from tools import hia_integrated_package_successor as audit_successor'
    require(old[CALLER].count(before) == 1 and after not in old[CALLER], 'integration caller binding differs')
    caller = old[CALLER].replace(before, after)
    import re
    assembly, count = re.subn(rb'(?m)^NATIVE_CAPTURE_PIN = [^\n]+$',
        ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode(), old[ASSEMBLY])
    require(count == 1, 'integration assembly binding differs')
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(pin(canonical(selected)) == PROFILE_PIN, 'integration selected profile changed')
    originals = {name: roundtrip(read(name), row) for name, row in selected['source_relations'].items()}
    return lambda name: originals[name] if name in originals else read(name)


def validate_native_record(read, retained):
    """Check the actual producer's complete old receipt without granting a cold pass."""
    import gzip
    from copy import deepcopy
    from tools import hia_current_package_successor as validator
    from tools import hia_background_bridge_native_prepare as preparation
    record = json.loads(gzip.decompress(read(PRODUCTION)))
    require(record['schema'] == 'hepta.hia.background-bridge-native-contract-production.v1'
            and record['status'] == 'native_produced'
            and record['predecessor_commit'] == 'be1a7affa7ac7e68a08a05d4db2a928e792ac026'
            and record['producer_source_commit'] == '8973a1da7c8d5599c36168e221e896f66eda6083'
            and all(record[key] is False for key in ('historical_qualification_reused',
                'native_authority_membership_changed', 'native_contract_nonidentity_declarations_changed',
                'whole_cold_qualified', 'whole_native_delivery_qualified', 'whole_release_qualified')),
            'integration native production scope differs')
    current = read(CONTRACT)
    prior = retained(CONTRACT)
    before, after = json.loads(prior), json.loads(current)
    restored = deepcopy(after)
    restored['source_identity']['files'] = before['source_identity']['files']
    require(restored == before, 'integration native contract changed a nonidentity declaration')
    native = record['actual_production']
    validator.validate_production(native, current, record, {CONTRACT: prior}, read=read)
    preparation.validate_record(native['preparation']['background_bridge_successor'], read)
    preparation.previous.validate_record(native['preparation']['generation_composite_successor'], read)
    for name, expected in record['reviewed_native_inputs'].items():
        require(pin(read(name)) == expected, 'integration actual native input differs: ' + name)


def profile(read):
    captured = {}
    def take(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw, 'integration input changed during capture: ' + name)
        captured[name] = raw
        return raw
    try:
        require(take(SELF) == EXECUTED_SOURCE, 'integration reader differs from executing source')
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN, 'complete integration profile differs')
        selected = json.loads(raw)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'status', 'base_commit', 'additional_sdist_support', 'source_relations',
            'support_source_pins', 'trace_relation', 'native_source_inputs', 'native_domain',
            'physical_capture_rewritten', 'native_execution_claimed', 'whole_native_delivery_qualified'}
            and selected['schema'] == 'hepta.hia.integrated-package-source-successor.v1'
            and selected['status'] == 'source_support_bound' and selected['base_commit'] == BASE_COMMIT
            and selected['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and all(selected[key] is False for key in ('physical_capture_rewritten',
                'native_execution_claimed', 'whole_native_delivery_qualified')),
            'integration profile changed its source-only scope')
        rows = selected['source_relations']
        require(type(rows) is dict and set(REGISTRATION) <= set(rows), 'integration relation domain differs')
        for name, row in rows.items():
            require(type(name) is str and not name.startswith('/')
                    and all(part not in ('', '.', '..') for part in name.split('/'))
                    and row['path'] == name, 'integration relation path is not canonical')
        require(set(selected['support_source_pins']) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                'integration support pin domain differs')
        for name, expected in selected['support_source_pins'].items():
            require(pin(take(name)) == expected, 'integration support source differs: ' + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained) == {name: take(name) for name in REGISTRATION},
                'integration registration changed another source statement')
        previous.profile(retained)
        require(set(selected['native_source_inputs']) == set(previous.DEFAULT_INPUTS),
                'integration native source identity domain differs')
        for name, expected in selected['native_source_inputs'].items():
            require(pin(take(name)) == expected, 'integration native source input differs: ' + name)
        authority = json.loads(take(AUTHORITY))['paths']
        cold = json.loads(take(COLD_FILES))['files']
        require(authority == json.loads(retained(AUTHORITY))['paths']
                and cold == json.loads(retained(COLD_FILES))['files']
                and len(authority) == 1912 and len(cold) == 1911
                and selected['native_domain'] == {'authority': 1912, 'cold': 1911}
                and not set(ADDITIONAL_SUPPORT).intersection(authority)
                and not set(ADDITIONAL_SUPPORT).intersection(cold),
                'integration promoted support files into the native source domain')
        validate_native_record(take, retained)
        trace = selected['trace_relation']
        require(trace['path'] == TRACE and trace['before'] == TRACE_PREVIOUS
                and trace['after'] == TRACE_CURRENT and pin(take(TRACE)) == TRACE_CURRENT
                and pin(roundtrip(take(TRACE), trace)) == TRACE_PREVIOUS,
                'integration trace source relation differs')
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'integration input changed at terminal readback: ' + name)


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST))
            and result['current_trace_sources'][TRACE] == TRACE_PREVIOUS,
            'integration caller predecessor differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'integration support is already registered')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_trace_sources'][TRACE] = TRACE_CURRENT
    result['integrated_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'physical_manifest': pin(read(MANIFEST)),
        'physical_caller': pin(read(CALLER)), 'physical_trace_source': pin(read(TRACE)),
        'trace_complete_predecessor': TRACE_PREVIOUS,
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    return result


