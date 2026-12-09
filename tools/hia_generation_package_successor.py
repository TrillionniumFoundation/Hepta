"""A separate generation-composite source successor above the sealed decoder.

Every predecessor seal and all original preparation selectors remain immutable.
Only the reviewed four native sources may differ before the unchanged native
producer runs. Complete source relations reconstruct the sealed predecessor;
physical current captures remain current and grant no inherited qualification.
"""
from copy import deepcopy
import ast
from hashlib import sha256
import json
from pathlib import Path

from tools import hia_decoder_package_successor as previous
from tools import hia_current_package_successor as native_validator
from tools import hia_generation_composite_successor as composite

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_generation_package_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
AUTHOR = 'tools/generate_hia_generation_package_successor.py'
PROFILE = 'tests/fixtures/hia_generation_package_source_successor_v1.json'
EVIDENCE = 'tests/fixtures/hia_generation_native_contract_production_v1.json'
PROFILE_PIN = {'bytes': 601386, 'sha256': 'eccdddf0192ea6318e4f368b23842ed942084510aaaac62ba89417521619f92a'}
BASE_COMMIT = '421231c8e156d4f9b396d4e81476078e34e6d07c'
MANIFEST, CONTRACT, AUTHORITY = previous.MANIFEST, previous.CONTRACT, previous.AUTHORITY
SOURCE_INVENTORY = previous.SOURCE_INVENTORY
CALLER = 'tests/hia_current_caller_input_profile.py'
PREVIOUS_INPUTS = {'MANIFEST.in': {'bytes': 214182, 'sha256': 'cc61a219235eb60799bd5b3ec0ddaee5a18191236143af861931e4b74662df5c'}, 'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json': {'bytes': 3370, 'sha256': '2ff73bbdcbea15ba2821965f26e370eb7755c44217bef497fd0f04efda633cfd'}, 'docs/HIA_SELFHOST_CORE_SUPPORT.json': {'bytes': 374601, 'sha256': '48ad356c769a31f06a7b78263af5d598038e7cd902bdabafa74bb486db4b168e'}, 'examples/hia_bootstrap/generation_component_identity_catalog.hepta': {'bytes': 57098, 'sha256': '63ae2e5b6e1f4170e78d3ec0799306b8206846dadb55da45b98f147f76ac183c'}, 'examples/hia_bootstrap/release_stage_generation_root.hiastd': {'bytes': 107716, 'sha256': 'a79eeea7930e85c1abf356bd1367f511bd7e1e157ea6ba90f432bca749c882de'}, 'examples/hia_bootstrap/release_stage_generation_sidecar.hiastd': {'bytes': 71117, 'sha256': '22db60fd320b681ae434ba9844392cfe7054fc292189cef6a7b4491289b75007'}, 'tests/hia_current_caller_input_profile.py': {'bytes': 18499, 'sha256': 'b4d867ed4f63fd6efceccc50e7e33a782662bdfdfcb9dc289701be37a7901667'}, 'tools/hia_selfhost_contract.py': {'bytes': 378020, 'sha256': '33e89a4a2fc146276e74a456dc2e574bd67a674fb6e6bf18d0d6402cb37686b4'}}
IMMUTABLE_DECODER = {'tests/fixtures/hia_decoder_native_contract_production_v1.json': {'bytes': 853646, 'sha256': '6e2214cd2cd4e27d0921a31b06725c45d1774696f393a817e1a9671c32a238ba'}, 'tests/fixtures/hia_decoder_package_source_successor_v1.json': {'bytes': 106533, 'sha256': '268baf6973fedad2b6e0ed9712e636662c6344abe6fea88e62bc4a274cd1d84d'}, 'tests/test_hia_decoder_package_successor.py': {'bytes': 11727, 'sha256': '1ba9437b6ce04c3f1d4c0757ea351a95fe56acd4b0fe24d10a56025ceff53af0'}, 'tools/generate_hia_decoder_package_successor.py': {'bytes': 9379, 'sha256': 'db8bee059968640b105e0bb3ac058391dcd5789c309d88dac19876a2b74e6b1c'}, 'tools/hia_decoder_package_successor.py': {'bytes': 14849, 'sha256': '1762eb3b59c023869927561cf0abfb787df104eb9ad5dbacc7422f4ef9c0376b'}}
REVIEWED_INPUTS = {'docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json': {'bytes': 3370, 'sha256': '7b1a5fe8b107151f5f620cfa12745786260a90fb417e4fcf766ce077297dcee8'}, 'examples/hia_bootstrap/generation_component_identity_catalog.hepta': {'bytes': 57099, 'sha256': '53a5214c2699e815334c5eaaba567880966b532cbaba8b82525d34a72efacb48'}, 'examples/hia_bootstrap/release_stage_generation_root.hiastd': {'bytes': 107716, 'sha256': 'ccbcea70afdfef5e8df57ac82dbeca5683264431b62361ced75a9a39b450722d'}, 'examples/hia_bootstrap/release_stage_generation_sidecar.hiastd': {'bytes': 71117, 'sha256': '2754e95c4e2b6c9e1b0fdf7b565df67a62a907bc027c4e31dc3b63e4668fc40f'}}
REVIEWED_NATIVE = dict(REVIEWED_INPUTS)
IMMUTABLE_PREDECESSOR = {**previous.IMMUTABLE_CURRENT, **IMMUTABLE_DECODER}
PRIOR_CONTRACT = PREVIOUS_INPUTS.get(CONTRACT)
ADDITIONAL_SUPPORT = (
    EVIDENCE, PROFILE, 'tests/test_hia_generation_package_successor.py', AUTHOR, SELF,
    'tools/hia_generation_composite_prepare.py', 'tools/hia_generation_native_prepare.py',
    'tests/hia_generation_predecessor_controls.py', 'tests/test_hia_generation_preparation.py',
    composite.SELF, composite.PROFILE, composite.EVIDENCE, composite.OBSERVER,
    composite.PROBE, composite.PROBE_OBSERVER, 'tests/test_hia_generation_composite_successor.py',
    'docs/hia_generation_borrowed_composite_evidence/README.md',
)
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def validate_contract_successor(before_raw, after_raw, authority_raw):
    require(pin(before_raw) == PRIOR_CONTRACT
            and pin(authority_raw) == native_validator.CURRENT_AUTHORITY,
            'generation successor requires the exact sealed decoder and authority')
    before, after = json.loads(before_raw), json.loads(after_raw)
    old, new = before['source_identity']['files'], after['source_identity']['files']
    require(len(old) == 1911 and set(new) == set(old)
            and set(new) == set(json.loads(authority_raw)['paths']) - {CONTRACT}
            and len(REVIEWED_NATIVE) == 4
            and all(new[name] == value['sha256'] for name, value in REVIEWED_NATIVE.items()),
            'generation native contract changed membership or omitted a reviewed source')
    restored = deepcopy(after)
    restored['source_identity']['files'] = old
    require(restored == before, 'generation native contract changed an original nonidentity declaration')


def validate_catalogs(read, retained):
    require(read(MANIFEST) == retained(MANIFEST) + b''.join(
        ('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT),
        'generation manifest is not the exact declared append-only successor')
    native_validator.audit._names(read(MANIFEST))
    current, old = ast.parse(read(SOURCE_INVENTORY)), ast.parse(retained(SOURCE_INVENTORY))
    nodes = [node for node in current.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0].value, ast.Tuple),
            'generation source inventory declaration differs')
    suffix = nodes[0].value.elts[-len(ADDITIONAL_SUPPORT):]
    require(all(isinstance(node, ast.Constant) and type(node.value) is str for node in suffix)
            and tuple(node.value for node in suffix) == ADDITIONAL_SUPPORT,
            'generation source inventory additions differ')
    del nodes[0].value.elts[-len(ADDITIONAL_SUPPORT):]
    require(ast.dump(current, include_attributes=False) == ast.dump(old, include_attributes=False),
            'generation source inventory changed another declaration')
    before = b'from tools import hia_decoder_package_successor as audit_successor'
    after = b'from tools import hia_generation_package_successor as audit_successor'
    caller = retained(CALLER)
    require(caller.count(before) == 1 and read(CALLER) == caller.replace(before, after),
            'generation package caller changed more than its explicit reader selection')


def validate_production(evidence, contract, selected, retained, *, read):
    require(type(evidence) is dict and set(evidence) == {
        'schema', 'status', 'predecessor_production_record', 'actual_production',
        'whole_native_delivery_qualified'}, 'generation producer evidence fields differ')
    require(evidence['schema'] == 'hepta.hia.generation-native-contract-production.v1'
            and evidence['status'] == 'native_produced'
            and evidence['whole_native_delivery_qualified'] is False
            and evidence['predecessor_production_record'] == IMMUTABLE_DECODER[previous.EVIDENCE],
            'generation producer evidence changed its scope or predecessor')
    actual = evidence['actual_production']
    old = json.loads(read(previous.EVIDENCE))['actual_production']
    require(actual['preparation_record'] != old['preparation_record']
            and actual['preparation']['base_commit'] != old['preparation']['base_commit'],
            'historical decoder production cannot be relabelled as generation production')
    native_validator.validate_production(actual, contract,
        {'reviewed_native_inputs': REVIEWED_NATIVE}, {CONTRACT: retained(CONTRACT)}, read=read)
    from tools import hia_generation_native_prepare as entry
    entry.validate_record(actual['preparation']['generation_composite_successor'], read)
    changed = set(actual['preparation']['changed_sources'])
    require(changed == set(selected['derived_native_sources']) and CONTRACT in changed,
            'generation preparation changed-source relation domain differs')


def _retained(read, selected):
    values = {name: roundtrip(read(name), row)
              for name, row in selected['source_relations'].items()}
    return lambda name: values[name] if name in values else read(name)


def source_profile(read):
    captured = {}
    def capture(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw,
                'generation source changed between captures: ' + name)
        captured[name] = raw
        return raw
    try:
        require(capture(SELF) == EXECUTED_SOURCE, 'generation successor differs from its executing reader')
        raw = capture(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete generation package profile differs')
        value = json.loads(raw)
        require(type(value) is dict and set(value) == {
            'schema', 'base_commit', 'status', 'source_relations', 'derived_native_sources',
            'reviewed_inputs', 'added_source_pins', 'additional_sdist_support',
            'native_production_record', 'native_execution_claimed', 'whole_native_delivery_qualified'},
            'generation package profile fields differ')
        require(canonical(value) == raw
                and value['schema'] == 'hepta.hia.generation-package-source-successor.v1'
                and value['base_commit'] == BASE_COMMIT
                and value['status'] in ('pending_native_contract', 'native_contract_bound')
                and value['reviewed_inputs'] == REVIEWED_INPUTS
                and value['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
                and value['native_execution_claimed'] is False
                and value['whole_native_delivery_qualified'] is False,
                'generation package source profile changed its declared scope')
        for name, expected in IMMUTABLE_PREDECESSOR.items():
            require(pin(capture(name)) == expected, 'sealed predecessor source changed: ' + name)
        for name, expected in REVIEWED_INPUTS.items():
            require(pin(capture(name)) == expected, 'reviewed generation source changed: ' + name)
        composite_before = composite.predecessors(capture)
        require(set(composite_before) == set(REVIEWED_INPUTS)
                and all(pin(raw) == PREVIOUS_INPUTS[name] for name, raw in composite_before.items()),
                'generation construction differs from the complete package predecessor')
        relations, derived = value['source_relations'], value['derived_native_sources']
        require(type(derived) is list and derived == sorted(set(derived))
                and set(relations) == set(PREVIOUS_INPUTS) | set(derived),
                'generation complete source relation domain differs')
        retained = _retained(capture, value)
        old_files = json.loads(retained(CONTRACT))['source_identity']['files']
        for name, row in relations.items():
            require(row['path'] == name, 'generation relation path differs')
            if name in PREVIOUS_INPUTS:
                require(row['before'] == PREVIOUS_INPUTS[name], 'generation predecessor endpoint differs: ' + name)
            else:
                require(name in old_files and row['before']['sha256'] == old_files[name],
                        'generation derived predecessor is outside the sealed native closure: ' + name)
        support = value['added_source_pins']
        require(set(support) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE, EVIDENCE},
                'generation package added source domain differs')
        for name, expected in support.items():
            require(pin(capture(name)) == expected, 'generation package added source changed: ' + name)
        validate_catalogs(capture, retained)
        original = previous.source_profile(retained)
        require(pin(canonical(original)) == IMMUTABLE_DECODER[previous.PROFILE],
                'complete sealed decoder predecessor differs')
        evidence_raw = capture(EVIDENCE)
        require(pin(evidence_raw) == value['native_production_record'],
                'complete generation producer evidence differs')
        evidence = json.loads(evidence_raw)
        if value['status'] == 'pending_native_contract':
            require(not derived and pin(capture(CONTRACT)) == PRIOR_CONTRACT
                    and evidence == {'schema': 'hepta.hia.generation-native-contract-production.v1',
                        'status': 'pending_native_contract', 'whole_native_delivery_qualified': False},
                    'generation draft fabricated a native contract seal')
            for name, digest in old_files.items():
                if name not in REVIEWED_NATIVE:
                    require(sha256(capture(name)).hexdigest() == digest,
                            'unreviewed native source changed before generation preparation: ' + name)
        else:
            validate_contract_successor(retained(CONTRACT), capture(CONTRACT), capture(AUTHORITY))
            validate_production(evidence, capture(CONTRACT), value, retained, read=capture)
        return value
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'generation source changed at terminal readback: ' + name)


def profile(read):
    selected = source_profile(read)
    require(selected['status'] == 'native_contract_bound',
            'generation package remains pending actual native-produced contract')
    for name, digest in json.loads(read(CONTRACT))['source_identity']['files'].items():
        require(sha256(read(name)).hexdigest() == digest, 'generation native closure changed: ' + name)
    return selected


def retained_decoder_reader(read, *, selected=None):
    selected = source_profile(read) if selected is None else selected
    require(pin(canonical(selected)) == PROFILE_PIN, 'selected generation profile changed')
    return _retained(read, selected)


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_decoder_reader(read, selected=selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)),
            'sealed decoder package selected another predecessor manifest')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'generation support additions overlap')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['generation_package_input_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'physical_manifest': pin(read(MANIFEST)), 'physical_contract': pin(read(CONTRACT)),
        'retained_decoder_manifest': pin(retained(MANIFEST)),
        'retained_decoder_contract': pin(retained(CONTRACT)),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    return result
