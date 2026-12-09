"""Current package inputs with exact historical F7 data and fresh native custody.

Historical profiles remain immutable. Their complete source comparisons receive
separately reconstructed predecessor bytes; physical captures remain current.
Only an actual current native preparation can close the package declaration.
"""
from copy import deepcopy
import ast
from hashlib import sha256
import json
from pathlib import Path
import stat

from tools import hia_audit_package_successor as audit
from tools import hia_f7_package_successor as f7

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_package_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = 'tests/fixtures/hia_current_package_source_successor_v1.json'
EVIDENCE = 'tests/fixtures/hia_current_native_contract_production_v1.json'
PROFILE_PIN = {'bytes': 860618, 'sha256': '5843f512125e79acfbcd16782482a54453b52c00ae79b957438e0ae9a7ec6f2b'}
BASE_COMMIT = '4e8ca1a0e692f8c799911519262c67f96d29707a'
MANIFEST, CONTRACT, AUTHORITY = f7.MANIFEST, f7.CONTRACT, f7.AUTHORITY
SOURCE_INVENTORY = 'tools/hia_selfhost_contract.py'
COLD_FILES = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
TABLE = 'examples/hia_bootstrap/release_stage_sources.tsv'
ADDED_NATIVE = 'examples/hia_bootstrap/background_rank_error_status_packer.hepta'
CURRENT_AUTHORITY = {'bytes': 115217, 'sha256': '9c91ed2a76c82c997815ff449ad5e5a47f5cc1806ecff1e549027675b6d2809f'}
IMMUTABLE_F7 = {
    f7.SELF: {'bytes': 14239, 'sha256': 'f6be6c6e267eea6f3e6406af4ada868c29d3dcd67ebfe661dcbe0a360487b0f5'},
    f7.PROFILE: {'bytes': 16874, 'sha256': 'e11483357fb5f2ba27105dfd969a3e0ddbe2a2e4103e69e0d8ee4d6e8e5b3d76'},
    f7.EVIDENCE: {'bytes': 139133, 'sha256': 'af3589d4bcb6488572809929a486d68165c171c16d5a5fa858ee08b56ca86e24'},
    **f7.IMMUTABLE_V1,
}
BASE_CATALOGS = {
    TABLE: {'bytes': 121228, 'sha256': 'd8a04b44ecfea32104b112ee917db44820efc63605b51586f9f615f5402c9f80'},
    COLD_FILES: {'bytes': 115123, 'sha256': '4ed01afcc9c8b29af65e2005d32fa6b325ae3dd244a8b4d680516b708473f39e'},
}
REVIEWED_NATIVE_CHANGES = tuple(sorted((
    'docs/HIA_AGENT_MACRO_POLICY.md', 'docs/HIA_NATIVE_NDU_RANK_BUILD.json',
    'examples/hia_bootstrap/ndu_package_members.hepta',
    'examples/hia_bootstrap/ndu_rank_binding.hepta',
    'examples/hia_bootstrap/release_stage_background_rank.hiastd',
    'examples/hia_bootstrap/release_stage_generation_root.hiastd',
    'examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd',
    AUTHORITY, COLD_FILES, TABLE,
)))
ADDITIONAL_SUPPORT = (
    'docs/HIA_NATIVE_BACKGROUND_RANK_STATUS.md',
    'docs/HIA_NATIVE_BACKGROUND_RANK_STATUS_V1.json',
    'docs/HIA_NDU_BINDING_RELEASE_SUCCESSOR_V1.json',
    'docs/HIA_NDU_BINDING_STRICT_CONSTRUCTION_V1.json',
    'docs/HIA_NDU_BINDING_STRICT_SUCCESSOR_V1.json',
    'docs/hia_background_rank_status_evidence/native-probe.json',
    'docs/hia_background_rank_status_evidence/native-seeds.json',
    'docs/hia_background_rank_status_evidence/observer.py.txt',
    'docs/hia_background_rank_status_evidence/strict-binding-native-construction.json',
    'docs/hia_background_rank_status_evidence/strict-binding-observer.py.txt',
    'examples/hia_bootstrap/background_rank_error_status_packer.hepta',
    'tests/fixtures/hia_cli_assembly_source_successor.json',
    'tests/fixtures/hia_current_native_contract_production_v1.json',
    'tests/fixtures/hia_current_package_source_successor_v1.json',
    'tests/fixtures/hia_distribution_fixture_mode_successor.json',
    'tests/hia_distribution_fixture_mode_history.py',
    'tests/test_hia_background_rank_status.py',
    'tests/test_hia_cli_assembly_source_history.py',
    'tests/test_hia_current_native_source_profile.py',
    'tests/test_hia_current_package_successor.py',
    'tests/test_hia_current_source_compiler_binding.py',
    'tests/test_hia_distribution_fixture_modes.py',
    'tests/test_hia_native_input_capture.py',
    'tests/test_hia_ndu_binding_release_successor.py',
    'tests/test_hia_ndu_binding_strict_types.py',
    'tests/test_hia_ndu_binding_successor.py',
    'tests/test_hia_program_selfhost_deadline.py',
    'tests/test_hia_sdist_input_capture.py',
    'tests/test_hia_source_contract_input_capture.py',
    'tools/build_hia_ndu_binding_successor.py',
    'tools/generate_hia_current_package_successor.py',
    'tools/hia_background_rank_status.py',
    'tools/hia_cli_assembly_source_history.py',
    'tools/hia_current_native_prepare.py',
    'tools/hia_current_native_source_profile.py',
    'tools/hia_current_package_successor.py',
    'tools/hia_ndu_binding_release_successor.py',
    'tools/hia_ndu_binding_successor.py',
    'tools/qualify_hia_current_source_compiler_binding.py',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'current package requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def roundtrip(raw, relation):
    previous = audit.project(raw, relation, reverse=True)
    require(audit.project(previous, relation, reverse=False) == raw,
            'current package complete source replay differs')
    return previous


def baseline_inputs(read):
    """Derive endpoints from the unchanged, independently pinned F7 authority."""
    for name, expected in IMMUTABLE_F7.items():
        require(pin(read(name)) == expected, 'immutable F7 source changed: ' + name)
    value = json.loads(read(f7.PROFILE))
    require(value['status'] == 'native_contract_bound', 'original F7 profile was not sealed')
    return {**{name: row['after'] for name, row in value['source_relations'].items()},
            **value['added_source_pins'], AUTHORITY: f7.AUTHORITY_PIN,
            CONTRACT: value['contract_relation']['after'], **BASE_CATALOGS}


def validate_catalogs(read, previous):
    current_manifest = read(MANIFEST)
    require(current_manifest == previous[MANIFEST] + b''.join(
        ('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT),
        'current manifest is not its exact append-only source successor')
    audit._names(current_manifest)
    current, prior = ast.parse(read(SOURCE_INVENTORY)), ast.parse(previous[SOURCE_INVENTORY])
    nodes = [node for node in current.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0].value, ast.Tuple),
            'current package source inventory declaration differs')
    suffix = nodes[0].value.elts[-len(ADDITIONAL_SUPPORT):]
    require(all(isinstance(node, ast.Constant) and type(node.value) is str for node in suffix)
            and tuple(node.value for node in suffix) == ADDITIONAL_SUPPORT,
            'current package source inventory additions differ')
    del nodes[0].value.elts[-len(ADDITIONAL_SUPPORT):]
    require(ast.dump(current, include_attributes=False) == ast.dump(prior, include_attributes=False),
            'current source inventory changed another declaration')
    old_authority, authority = json.loads(previous[AUTHORITY]), json.loads(read(AUTHORITY))
    require(pin(read(AUTHORITY)) == CURRENT_AUTHORITY
            and len(old_authority['paths']) == 1911 and len(authority['paths']) == 1912
            and authority == dict(old_authority, paths=sorted([*old_authority['paths'], ADDED_NATIVE])),
            'current native authority changed more than the explicit rank status source')
    old_cold, cold = json.loads(previous[COLD_FILES]), json.loads(read(COLD_FILES))
    require(cold == dict(old_cold, files=sorted([*old_cold['files'], ADDED_NATIVE])),
            'current cold source catalog changed another membership')
    anchor = b'output\t20\thia-background-rank.so\n'
    row = b'resource\t20\t' + ADDED_NATIVE.encode() + b'\n'
    require(previous[TABLE].count(anchor) == 1 and row not in previous[TABLE]
            and read(TABLE) == previous[TABLE].replace(anchor, row + anchor),
            'current release source table changed another stage or publication')


def validate_contract_successor(previous, current, authority):
    before, after = json.loads(previous), json.loads(current)
    old, new = before['source_identity']['files'], after['source_identity']['files']
    require(len(old) == 1910 and len(new) == 1911
            and set(new) == set(old) | {ADDED_NATIVE}
            and set(new) == set(json.loads(authority)['paths']) - {CONTRACT},
            'current native contract changed an undeclared source domain')
    restored = deepcopy(after)
    restored['source_identity']['files'] = old
    require(restored == before, 'current native contract changed an original nonidentity declaration')


def validate_production(evidence, current, selected, previous, *, read=None):
    """Require a new actual producer receipt, without reusing F7 qualification."""
    require(evidence.get('schema') == 'hepta.hia.current-native-contract-production.v1'
            and evidence.get('status') == 'native_produced'
            and evidence.get('whole_native_delivery_qualified') is False,
            'current native contract has no actual production record')
    report, seed = evidence['preparation'], evidence['preseed']
    require(report['schema'] == 'hepta.hia.current-native-source-preparation.v1'
            and report['passed'] is True and seed['passed'] is True
            and report['target_or_successor_compiler_used'] is False
            and seed['target_or_successor_compiler_used'] is False
            and report['whole_cold_qualified'] is False
            and report['whole_native_delivery_qualified'] is False
            and report['source_count'] == 1912 and report['phase_count'] == 60
            and report['plan_regeneration_twice_exact'] is True
            and report['source_authority'] == CURRENT_AUTHORITY
            and report['native_contract'] == pin(current),
            'current native preparation source, scope or original phase inventory differs')
    from tools import hia_current_native_prepare as preparation
    read = read or (lambda name: (ROOT / name).read_bytes())
    def selection(record, schema, profile, names, *, authority=False):
        fields = {'schema', 'profile', 'selection_sources', 'native_execution_claimed',
                  'whole_cold_qualified', 'whole_native_delivery_qualified'}
        if authority:
            fields.add('source_authority')
        require(type(record) is dict and set(record) == fields
                and record['schema'] == schema and record['profile'] == profile
                and all(record[key] is False for key in (
                    'native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified'))
                and set(record['selection_sources']) == set(names)
                and (not authority or record['source_authority'] == CURRENT_AUTHORITY),
                'current native preparation selected-source scope differs')
        for name, row in record['selection_sources'].items():
            identity = row.get('identity')
            require(set(row) == {'bytes', 'sha256', 'identity'}
                    and {key: row[key] for key in ('bytes', 'sha256')} == pin(read(name))
                    and type(identity) is list and len(identity) == 9
                    and all(type(value) is int and value >= 0 for value in identity)
                    and stat.S_ISREG(identity[2]) and identity[3] == 1 and identity[6] == row['bytes'],
                    'current native preparation selected physical source differs: ' + name)
    selection(report['current_native_source_successor'], preparation.SCHEMA,
              preparation.current.PROFILE, preparation.SOURCES, authority=True)
    borrowed = preparation.borrowed.selection
    selection(report['borrowed_u64_successor'], borrowed.SCHEMA, borrowed.PROFILE, borrowed.SOURCES)
    product = report['native_producer']
    require(product == seed['products']['hia-source-contract'], 'current native producer differs from its preseed')
    rows = [row for row in report['calls'] if row['label'] == 'native-contract-producer']
    require(len(rows) == 1, 'one actual current native producer invocation required')
    row, ownership = rows[0], rows[0]['process_ownership']
    require(row['argv'] == [product['path']] and row['returncode'] == 0
            and row['stdout'] == pin(current) and row['input'] == evidence['producer_input']
            and ownership['status'] == 'OWNED_PROCESS_COMPLETED'
            and ownership['preparation_completed'] is True
            and ownership['cleanup']['complete'] is True
            and ownership['cleanup']['observed_echild'] is True
            and ownership['work_deadline_ns'] - ownership['work_started_ns'] == 30_000_000_000,
            'current native producer output or original process deadline differs')
    owner_raw, request_raw = (bytes.fromhex(evidence[key]) for key in ('producer_owner_hex', 'producer_request_hex'))
    owner, request = json.loads(owner_raw), json.loads(request_raw)
    require(pin(owner_raw)['sha256'] == ownership['receipt_sha256']
            and pin(request_raw)['sha256'] == owner['request_sha256']
            and owner['status'] == ownership['status'] and owner['returncode'] == 0
            and owner['cleanup'] == ownership['cleanup']
            and request['qualification_seconds'] == 30 and request['cleanup_seconds'] == 3,
            'current native producer ownership request differs')
    before, after = evidence['before_sources'], evidence['after_sources']
    old_files = json.loads(previous[CONTRACT])['source_identity']['files']
    new_files = json.loads(current)['source_identity']['files']
    paths = set(new_files) | {CONTRACT}
    require(paths <= set(before) and paths <= set(after), 'current native preparation omitted a source capture')
    for name in paths:
        if name == CONTRACT:
            require(before[name] == pin(previous[CONTRACT]) and after[name] == pin(current),
                    'native contract producer did not start from the declared predecessor')
        elif name in selected['reviewed_native_inputs']:
            require(before[name] == selected['reviewed_native_inputs'][name],
                    'reviewed native input differs before preparation: ' + name)
        else:
            require(before[name]['sha256'] == old_files[name],
                    'unreviewed native input changed before preparation: ' + name)
        if name != CONTRACT:
            require(after[name]['sha256'] == new_files[name],
                    'native output contract differs from actual terminal source capture: ' + name)
    changed = sorted(name for name in paths if before[name] != after[name])
    require(changed == sorted(report['changed_sources']), 'native preparation changed-source inventory differs')


def source_profile(read):
    captured = {}
    def capture(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw,
                'current package source changed between captures: ' + name)
        captured[name] = raw
        return raw
    try:
        require(capture(SELF) == EXECUTED_SOURCE, 'current package reader differs from executed bytes')
        raw = capture(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete current package profile differs')
        value = json.loads(raw)
        require(canonical(value) == raw
                and value['schema'] == 'hepta.hia.current-package-source-successor.v1'
                and value['base_commit'] == BASE_COMMIT
                and value['status'] in ('pending_native_contract', 'native_contract_bound')
                and value['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
                and value['native_execution_claimed'] is False
                and value['whole_native_delivery_qualified'] is False,
                'current package source profile changed its declared scope')
        expected = baseline_inputs(capture)
        relations = value['source_relations']
        require(set(relations) == set(expected), 'current package complete predecessor domain differs')
        previous = {}
        for name, endpoint in expected.items():
            require(relations[name]['path'] == name and relations[name]['before'] == endpoint,
                    'current package predecessor endpoint differs: ' + name)
            previous[name] = roundtrip(capture(name), relations[name])
        support = value['added_source_pins']
        require(set(support) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE, EVIDENCE},
                'current package complete added source domain differs')
        for name, endpoint in support.items():
            require(pin(capture(name)) == endpoint, 'current package added source changed: ' + name)
        require(set(value['reviewed_native_inputs']) == set(REVIEWED_NATIVE_CHANGES) | {ADDED_NATIVE},
                'current package reviewed native input domain differs')
        validate_catalogs(capture, previous)
        evidence_raw = capture(EVIDENCE)
        require(pin(evidence_raw) == value['native_production_record'],
                'complete current native production record differs')
        evidence = json.loads(evidence_raw)
        if value['status'] == 'pending_native_contract':
            require(capture(CONTRACT) == previous[CONTRACT]
                    and evidence == {'schema': 'hepta.hia.current-native-contract-production.v1',
                                     'status': 'pending_native_contract',
                                     'whole_native_delivery_qualified': False},
                    'pending current package fabricated a native contract seal')
            for name, endpoint in value['reviewed_native_inputs'].items():
                require(pin(capture(name)) == endpoint, 'pending reviewed native source changed: ' + name)
        else:
            validate_contract_successor(previous[CONTRACT], capture(CONTRACT), capture(AUTHORITY))
            validate_production(evidence, capture(CONTRACT), value, previous, read=capture)
        return value
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'current package source changed at terminal readback: ' + name)


def profile(read):
    selected = source_profile(read)
    require(selected['status'] == 'native_contract_bound',
            'current package remains pending actual current native-produced contract')
    contract = json.loads(read(CONTRACT))
    for name, digest in contract['source_identity']['files'].items():
        require(sha256(read(name)).hexdigest() == digest, 'current native closure source changed: ' + name)
    return selected


def retained_f7_reader(read, *, selected=None):
    """Return labelled historical bytes without altering any physical capture."""
    selected = source_profile(read) if selected is None else selected
    require(pin(canonical(selected)) == PROFILE_PIN, 'current package selected profile changed')
    previous = {name: roundtrip(read(name), relation)
                for name, relation in selected['source_relations'].items()}
    return lambda name: previous[name] if name in previous else read(name)


def extend_caller_profile(previous, read, extend_previous):
    selected = profile(read)
    retained = retained_f7_reader(read, selected=selected)
    def current_package_inputs(base, historical):
        # The unchanged old package relation owns the old manifest. The current
        # imported NDU reader is bound to its actual physical source and data.
        return extend_previous(base, lambda name: historical(name) if name == MANIFEST else read(name))
    result = f7.extend_caller_profile(previous, retained, current_package_inputs)
    require(result['current_manifest'] == pin(retained(MANIFEST)), 'retained F7 manifest selection differs')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'current package source additions overlap')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['current_package_input_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN}, 'physical_manifest': pin(read(MANIFEST)),
        'physical_contract': pin(read(CONTRACT)), 'retained_f7_manifest': pin(retained(MANIFEST)),
        'retained_f7_contract': pin(retained(CONTRACT)),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    return result
