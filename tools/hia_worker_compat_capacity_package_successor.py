"""Bind the complete C package and its exact compatibility DAG capacity repair.

The predecessor is the independently checked ab53 actual COMMON production.
This pending source layer adds two changed HIA inputs and the exact author
inverse. C's complete producer record remains bound to its retained source;
the new repair requires its own native production and qualification.
The non-authority cold report alias is synchronized to the complete verified
C gate product, with its own full predecessor and equality control.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re

from tools import hia_common_native_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_worker_compat_capacity_package_successor.py'
AUTHOR = 'tools/generate_hia_worker_compat_capacity_package_successor.py'
TEST = 'tests/test_hia_worker_compat_capacity_package_successor.py'
PROFILE = 'tests/fixtures/hia_worker_compat_capacity_package_source_successor_v1.json'
PROFILE_PIN = {'bytes': 427118, 'sha256': '8225c8ac213886a47ce064f82a1229e0f6eead4f9602ccf808f707645644bdde'}
BASE_COMMIT = 'ab53f91799708b2e8305e28c3861f85f7a792049'
REPAIR_COMMIT = '6ff23175b2036e11bf64c69797c7a2188f2eaad5'
SCHEMA = 'hepta.hia.worker-compat-capacity-package-source-successor.v1'
STATUS = 'source_support_bound_pending_native_producer'
REGISTRATION = previous.REGISTRATION
MANIFEST, INVENTORY, CALLER, ASSEMBLY = REGISTRATION
CONTRACT, AUTHORITY, COLD_FILES = previous.CONTRACT, previous.AUTHORITY, previous.COLD_FILES
AGENT_CONTRACT = previous.AGENT_CONTRACT
OWNER_AUTHOR = 'tools/generate_hia_worker_install_owner.py'
NATIVE_CHANGES = ('examples/hia_bootstrap/worker_install_v1_dag.hepta',
                  'examples/hia_bootstrap/worker_install_v2_dag.hepta')
GATE_ALIAS = 'examples/hia_bootstrap/cold_report_admit.hepta'
GATE_PRODUCT = 'examples/hia_bootstrap/source_release_cold_admit.hepta'
REPAIR_RELATIONS = (*NATIVE_CHANGES, GATE_ALIAS, OWNER_AUTHOR,
    'tests/hia_worker_release_alias_controls.py', 'tests/test_hia_worker_release_alias.py',
    'tools/qualify_hia_worker_release_alias.py')
RELATION_PATHS = tuple(sorted((*REGISTRATION, *REPAIR_RELATIONS)))
COMPONENT_EVIDENCE = 'docs/HIA_NATIVE_WORKER_COMPAT_CAPACITY_20261210.json'
COMPONENT_EVIDENCE_PIN = {'bytes': 3422, 'sha256': 'bc3b227ba21b9f40add0fc6e0d55fa07882e7530544f49b18f61027885d1c710'}
ADDITIONAL_SUPPORT = (SELF, AUTHOR, TEST, PROFILE,
    'tools/qualify_hia_worker_compat_capacity.py',
    'docs/HIA_NATIVE_WORKER_COMPAT_CAPACITY_20261210.md', COMPONENT_EVIDENCE)
CHECKOUT_ONLY = previous.CHECKOUT_ONLY
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical, roundtrip, forward = (
    previous.require, previous.pin, previous.canonical, previous.roundtrip, previous.previous.forward)


def compose_registration(retained):
    originals = {name: retained(name) for name in REGISTRATION}
    names = [line[8:] for line in originals[MANIFEST].decode().splitlines() if line.startswith('include ')]
    require(originals[MANIFEST].endswith(b'\n') and len(names) == len(set(names))
        and not set(names).intersection(ADDITIONAL_SUPPORT)
        and not CHECKOUT_ONLY.intersection(ADDITIONAL_SUPPORT), 'capacity package support domain differs')
    manifest = originals[MANIFEST] + b''.join(('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT)
    source = originals[INVENTORY]
    nodes = [node.value for node in ast.parse(source).body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES' for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple), 'complete capacity source inventory differs')
    node = nodes[0]
    require(all((isinstance(value, ast.Constant) and type(value.value) is str)
        or (isinstance(value, ast.Starred) and isinstance(value.value, ast.Name))
        for value in node.elts), 'capacity source inventory expression differs')
    require(not {value.value for value in node.elts if isinstance(value, ast.Constant)}
        .intersection(ADDITIONAL_SUPPORT), 'capacity source inventory support overlaps')
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at - 1:at + 1] == b'\n)', 'complete capacity inventory delimiter differs')
    inventory = source[:at] + b''.join(('    ' + repr(name) + ',\n').encode()
        for name in ADDITIONAL_SUPPORT) + source[at:]
    before = b'from tools import hia_common_native_package_successor as audit_successor'
    after = b'from tools import hia_worker_compat_capacity_package_successor as audit_successor'
    require(originals[CALLER].count(before) == 1 and after not in originals[CALLER],
            'capacity package caller selection differs')
    caller = originals[CALLER].replace(before, after)
    assembly, count = re.subn(rb'(?m)^NATIVE_CAPTURE_PIN = [^\n]+$',
        ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode(), originals[ASSEMBLY])
    require(count == 1, 'one complete capacity caller binding required')
    return {MANIFEST: manifest, INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def retained_reader(read, selected):
    require(PROFILE_PIN is not None and pin(canonical(selected)) == PROFILE_PIN,
            'selected complete capacity package profile differs')
    rows = selected['source_relations']
    originals = {name: roundtrip(read(name), row) for name, row in rows.items()}

    def retained(name):
        raw = read(name)
        if name in originals:
            require(pin(raw) == rows[name]['after'], 'current capacity package input changed: ' + name)
            return originals[name]
        return raw

    return retained


def author_relation(read, retained):
    """Require the complete original author plus only its two explicit edits."""
    original = retained(OWNER_AUTHOR)
    edits = (
        (b'def policy_source(*,stage=False,protocol="03"):',
         b'def policy_source(*,stage=False,protocol="03",compact_header=True):'),
        (b"    if stage and protocol=='03':\n",
         b'    # Every retained protocol has the same fixed, read-only artifact guards.\n'
         b'    # Their unbound legacy form exceeds the original 1536-block compiler limit\n'
         b'    # after current authoring. Keep it available only to equivalence controls.\n'
         b'    if stage and compact_header:\n'),
    )
    current = original
    for before, after in edits:
        require(current.count(before) == 1 and after not in current,
                'complete capacity author predecessor statement differs')
        current = current.replace(before, after)
    require(current == read(OWNER_AUTHOR), 'capacity author changed another complete source byte')
    inverse = current
    for before, after in reversed(edits):
        require(inverse.count(after) == 1, 'capacity author inverse statement differs')
        inverse = inverse.replace(after, before)
    require(inverse == original, 'complete capacity author inverse differs')
    return {'path': OWNER_AUTHOR, 'before': pin(original), 'after': pin(current),
        'complete_inverse_and_forward_replay_verified': True, 'statement_edits': 2,
        'protocols': ['01', '02', '03'], 'default_compacts_fixed_header': True,
        'uncompacted_equivalence_control_retained': True, 'compiler_limits_changed': False}


def component_evidence(read, retained):
    raw = read(COMPONENT_EVIDENCE)
    require(pin(raw) == COMPONENT_EVIDENCE_PIN, 'actual capacity component evidence differs')
    value = previous.production.unique(raw)
    require(canonical(value) == raw and value['schema'] == 'hepta.hia.worker-compat-capacity-component.v1'
        and value['passed'] is True
        and value['limits'] == {'functions': 128, 'blocks': 1536, 'instructions': 8192,
            'source_bytes': 1048576, 'image_bytes': 1048576, 'compile_seconds': 20}
        and all(value[key] is False for key in ('whole_cold_qualified',
            'installed_request_executed', 'whole_native_delivery_qualified')),
        'capacity component evidence changed its bounded scope')
    rows = {row['label']: row for row in value['compiles']}
    for number, name in zip(('01', '02'), NATIVE_CHANGES):
        for label, expected, status in (('original', retained(name), 18), ('repaired', read(name), 0)):
            row = rows[number + '-' + label]
            require({'bytes': row['input_bytes'], 'sha256': row['input_sha256']} == pin(expected)
                and row['returncode'] == status and row['stderr_bytes'] == 0
                and row['output_bytes'] == (0 if status else 640837),
                'complete native capacity component source/result differs')
    controls = value['header_controls']
    require(controls == {'count': 1483, 'native_calls': 4449, 'observed_field_bytes': 184,
        'case_stream_sha256': 'a7fdbaf8aeb1b774017fc919b0a675df9ab2d9f7ad46901039e56faaffc1b634',
        'independent_layout_equal': True, 'complete_readonly_buffers_equal': True},
        'independent capacity header evidence differs')
    return {'path': COMPONENT_EVIDENCE, **pin(raw), 'scope': 'two_complete_dag_compilations_and_header_equivalence',
        'native_producer_for_current_package': False, 'whole_cold_qualified': False,
        'installed_request_executed': False, 'whole_native_delivery_qualified': False}


def alias_relation(read, retained):
    before, current, product = retained(GATE_ALIAS), read(GATE_ALIAS), read(GATE_PRODUCT)
    authority = json.loads(read(AUTHORITY))['paths']
    cold = json.loads(read(COLD_FILES))['files']
    require(current == product and product == retained(GATE_PRODUCT),
            'complete non-authority gate alias differs from verified C product')
    require(GATE_ALIAS not in authority and GATE_ALIAS not in cold
        and GATE_PRODUCT in authority and GATE_PRODUCT in cold,
        'non-authority gate alias or native product domain differs')
    return {'path': GATE_ALIAS, 'native_product': GATE_PRODUCT,
        'before': pin(before), 'after': pin(current), 'complete_bytes_equal': True,
        'alias_is_native_authority_member': False, 'native_execution_claimed': False}


def native_state(read, retained, predecessor):
    authority_raw, cold_raw = read(AUTHORITY), read(COLD_FILES)
    require(authority_raw == retained(AUTHORITY) and cold_raw == retained(COLD_FILES),
            'capacity package changed the complete native authority or cold catalog')
    paths, cold_paths = json.loads(authority_raw)['paths'], json.loads(cold_raw)['files']
    require(len(paths) == len(set(paths)) == 1924 and len(cold_paths) == len(set(cold_paths)) == 1923
        and set(paths) == set(cold_paths) | {CONTRACT}
        and not set(ADDITIONAL_SUPPORT).intersection(paths), 'capacity package/native domains differ')
    contract = read(CONTRACT)
    require(contract == retained(CONTRACT), 'pending capacity package cannot admit a new native producer output')
    changed = sorted(name for name in paths if read(name) != retained(name))
    require(changed == list(NATIVE_CHANGES), 'capacity package changed another native input')
    prior = predecessor['native_production']
    require(prior['changed_sources'] == list(previous.NATIVE_OUTPUTS)
        and prior['native_contract_provenance_bound'] is True
        and prior['native_contract'] == pin(contract)
        and prior['source_head'] == previous.production.SOURCE_HEAD
        and all(prior[key] is False for key in ('whole_cold_qualified',
            'whole_native_delivery_qualified')),
        'complete C predecessor actual native production differs')
    historical = (*previous.NATIVE_OUTPUTS, *previous.ADDITIONAL_SUPPORT)
    require(len(historical) == len(set(historical)) == 8
        and not set(historical).intersection(RELATION_PATHS)
        and all(read(name) == retained(name) for name in historical),
        'capacity repair changed actual C outputs or production support')
    return {'status': 'pending_same_source_native_producer', 'production_record': None,
        'authority': pin(authority_raw), 'cold_catalog': pin(cold_raw),
        'authority_count': 1924, 'cold_count': 1923,
        'reviewed_changed_native_sources': changed,
        'reviewed_changed_nonnative_aliases': [GATE_ALIAS],
        'retained_C_production': prior,
        'retained_C_production_evidence': predecessor['production_evidence'],
        'retained_C_native_outputs': {name: pin(read(name)) for name in previous.NATIVE_OUTPUTS},
        'retained_C_support': {name: pin(read(name)) for name in previous.ADDITIONAL_SUPPORT},
        'actual_existing_contract': pin(contract),
        'source_pins': {name: pin(read(name)) for name in sorted(cold_paths)},
        'existing_contract_qualifies_current_sources': False, 'historical_production_reused': False}


def profile(read):
    captured = {}

    def take(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw,
                'capacity package input changed during capture: ' + name)
        captured[name] = raw
        return raw

    try:
        require(take(SELF) == EXECUTED_SOURCE, 'capacity package reader differs from executing source')
        raw = take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN, 'complete capacity package profile differs')
        selected = previous.production.unique(raw)
        require(canonical(selected) == raw and set(selected) == {
            'schema', 'status', 'base_commit', 'repair_commit', 'predecessor_profile',
            'additional_sdist_support', 'source_relations', 'support_source_pins',
            'author_relation', 'component_evidence', 'alias_relation', 'native_state', 'checkout_only_sources_read',
            'physical_capture_rewritten', 'native_execution_claimed', 'whole_cold_qualified',
            'whole_native_delivery_qualified'}
            and selected['schema'] == SCHEMA and selected['status'] == STATUS
            and selected['base_commit'] == BASE_COMMIT and selected['repair_commit'] == REPAIR_COMMIT
            and selected['predecessor_profile'] == {'path': previous.PROFILE, **previous.PROFILE_PIN}
            and selected['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and selected['checkout_only_sources_read'] == []
            and all(selected[key] is False for key in ('physical_capture_rewritten',
                'native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified')),
            'capacity package changed its pending source-only scope')
        require(set(selected['source_relations']) == set(RELATION_PATHS)
            and all(row['path'] == name for name, row in selected['source_relations'].items())
            and not set(RELATION_PATHS).intersection(CHECKOUT_ONLY), 'capacity complete relation domain differs')
        require(set(selected['support_source_pins']) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                'capacity support source pin domain differs')
        for name, expected in selected['support_source_pins'].items():
            require(pin(take(name)) == expected, 'capacity current support source differs: ' + name)
        retained = retained_reader(take, selected)
        require(compose_registration(retained) == {name: take(name) for name in REGISTRATION},
                'capacity registration changed another source statement')
        require(author_relation(take, retained) == selected['author_relation'], 'capacity author relation differs')
        require(component_evidence(take, retained) == selected['component_evidence'],
                'capacity native component provenance differs')
        require(alias_relation(take, retained) == selected['alias_relation'],
                'complete gate alias source relation differs')
        prior = previous.profile(retained)
        require(native_state(take, retained, prior) == selected['native_state'],
                'capacity current pending source identity differs')
        require(not set(captured).intersection(CHECKOUT_ONLY), 'checkout observer leaked into capacity package')
        return selected
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'capacity package input changed at terminal readback: ' + name)


def require_current_native_production(read):
    profile(read)
    raise ValueError('compatibility capacity package is pending its actual same-source native producer')


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_reader(read, selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)), 'capacity predecessor manifest differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'capacity support was already registered')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_contract'] = pin(read(AGENT_CONTRACT))
    result['worker_compat_capacity_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'status': STATUS,
        'physical_manifest': pin(read(MANIFEST)), 'physical_caller': pin(read(CALLER)),
        'native_authority_count': 1924, 'cold_source_count': 1923,
        'native_production_pending': True, 'prior_B_or_C_production_is_current_authority': False,
        'reviewed_changed_native_sources': list(NATIVE_CHANGES),
        'reviewed_changed_nonnative_aliases': [GATE_ALIAS],
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }
    return result
