"""A separate native-source successor above the sealed current package.

The 1912-source authority, original preparation entry, current 39-member package
profile and all older profiles remain byte-for-byte immutable. This reader
reconstructs their exact inputs in a labelled view; physical captures are never
replaced. A draft admits source review only. Package admission requires a new
actual native producer invocation that started from the sealed current contract.
"""
from copy import deepcopy
import ast
from hashlib import sha256
import json
from pathlib import Path

from tools import hia_current_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_decoder_package_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
AUTHOR = 'tools/generate_hia_decoder_package_successor.py'
PROFILE = 'tests/fixtures/hia_decoder_package_source_successor_v1.json'
EVIDENCE = 'tests/fixtures/hia_decoder_native_contract_production_v1.json'
PROFILE_PIN = {'bytes': 106091, 'sha256': '57898802f252fc6c38dfb99bafa946851e059592cac1c1508f35a6f4e398f72e'}
BASE_COMMIT = '7c369d02e8c38917ac09693a80a7473080e15b64'
MANIFEST, CONTRACT, AUTHORITY = previous.MANIFEST, previous.CONTRACT, previous.AUTHORITY
SOURCE_INVENTORY = previous.SOURCE_INVENTORY
CALLER = 'tests/hia_current_caller_input_profile.py'
NATIVE = 'examples/hia_bootstrap/safe_core_x64_decode.hepta'
DECODER_AUTHOR = 'tools/generate_hia_safe_core_x64_decode.py'
DECODER_CONTROL = 'tests/test_hia_safe_core_literal_safety.py'
PRIOR_CONTRACT = {'bytes': 374601, 'sha256': '712a32fab8730cdbb140e2b78aa59f24160e419af02b568d345cec6a32719c3a'}
IMMUTABLE_CURRENT = {
    previous.SELF: {'bytes': 20929, 'sha256': '8377ddc428e5ac811e86d9ed06dd91b91a3f3aa08a8b0aacd76229069524371f'},
    previous.PROFILE: {'bytes': 860619, 'sha256': '8ce89957965ba1ba6b7773b8de3b3d0969439b2ffc3c4b875e943fbcf4265bb1'},
    previous.EVIDENCE: {'bytes': 815706, 'sha256': '563f5e7c67668949b68076d5f4429e2d2c8c47cf324c97a836b5bb69dfa64606'},
    'tools/generate_hia_current_package_successor.py': {'bytes': 9104, 'sha256': '56a1a3ac5ddcaff7c602bbfc67746afc8dfc7bef11c2f5ff70e2c678e03c5104'},
    AUTHORITY: previous.CURRENT_AUTHORITY,
    'tools/hia_current_native_source_profile.py': {'bytes': 4201, 'sha256': '8de6b8edd0069c3baba2111df85c3fdbf266b4824f9fa743ff0794dd67548425'},
    'tools/hia_current_native_prepare.py': {'bytes': 5767, 'sha256': 'dbf04278c89488583a62b21ad1f845a8294474c0fbbf4ba7cc311712a434852a'},
    'tests/test_hia_current_native_source_profile.py': {'bytes': 10139, 'sha256': 'b1204172e8f535b21a31b16200317f6a0f8fcff5f06acd26b8bf0e5b6ebadebc'},
    'tests/test_hia_current_package_successor.py': {'bytes': 8767, 'sha256': 'f08d34878b3a8ed721579b9b7b2069b383c1501f12bb902469d2ce8edd162233'},
}
PREVIOUS_INPUTS = {
    CONTRACT: PRIOR_CONTRACT,
    MANIFEST: {'bytes': 213838, 'sha256': 'c58efcd9ba90c63ad0b1d1eb945eb8b59550d06b212aa4ab8fccb481c4d27b48'},
    SOURCE_INVENTORY: {'bytes': 377682, 'sha256': '775a556812704bcdfc7df43ef09415b1b3f3581f44d6607d54caf8876588251a'},
    CALLER: {'bytes': 18499, 'sha256': 'df79c3482e8a01e8d86342d8e9935073db38307c34222eb2481a64b7c84aaf3a'},
    NATIVE: {'bytes': 406411, 'sha256': 'c1b9251f9aa00f23949af176fe3a6afeb2da2cdddf1decdae3458bea3de15175'},
    DECODER_AUTHOR: {'bytes': 123654, 'sha256': 'a1a81c72837ebee26783cbac51073ddc8792e7d4a0d0816beb3ccc2fbe67568e'},
}
REVIEWED_INPUTS = {
    DECODER_AUTHOR: {'bytes': 126817, 'sha256': '142050bd214665a8b37bf1ecfc56d9f37fa576cb7aac05f11a193de146e9abf1'},
    NATIVE: {'bytes': 417880, 'sha256': 'f55440f2e734c3629801c9fd47418e02733c183df1814db3a1e3370fe995e9ec'},
    DECODER_CONTROL: {'bytes': 8204, 'sha256': '49720d0713c4fab63a38076645b8e483fbc6e1bbe0ed8c099915cd78017bc836'},
}
ADDITIONAL_SUPPORT = (
    EVIDENCE,
    PROFILE,
    'tests/test_hia_decoder_package_successor.py',
    DECODER_CONTROL,
    AUTHOR,
    SELF,
)
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def validate_contract_successor(before_raw, after_raw, authority_raw):
    """Only file identities may change, within the unchanged exact authority."""
    require(pin(before_raw) == PRIOR_CONTRACT
            and pin(authority_raw) == previous.CURRENT_AUTHORITY,
            'decoder successor requires the exact sealed predecessor and authority')
    before, after = json.loads(before_raw), json.loads(after_raw)
    old, new = before['source_identity']['files'], after['source_identity']['files']
    require(len(old) == 1911 and set(new) == set(old)
            and set(new) == set(json.loads(authority_raw)['paths']) - {CONTRACT}
            and new[NATIVE] == REVIEWED_INPUTS[NATIVE]['sha256'],
            'decoder native contract changed membership or omitted the reviewed source')
    restored = deepcopy(after)
    restored['source_identity']['files'] = old
    require(restored == before,
            'decoder native contract changed an original nonidentity declaration')


def validate_catalogs(read, retained):
    require(read(MANIFEST) == retained(MANIFEST) + b''.join(
        ('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT),
        'decoder manifest is not the exact declared append-only successor')
    previous.audit._names(read(MANIFEST))
    current, old = ast.parse(read(SOURCE_INVENTORY)), ast.parse(retained(SOURCE_INVENTORY))
    nodes = [node for node in current.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0].value, ast.Tuple),
            'decoder source inventory declaration differs')
    suffix = nodes[0].value.elts[-len(ADDITIONAL_SUPPORT):]
    require(all(isinstance(node, ast.Constant) and type(node.value) is str for node in suffix)
            and tuple(node.value for node in suffix) == ADDITIONAL_SUPPORT,
            'decoder source inventory additions differ')
    del nodes[0].value.elts[-len(ADDITIONAL_SUPPORT):]
    require(ast.dump(current, include_attributes=False) == ast.dump(old, include_attributes=False),
            'decoder source inventory changed another declaration')
    before = b'from tools import hia_current_package_successor as audit_successor'
    after = b'from tools import hia_decoder_package_successor as audit_successor'
    caller = retained(CALLER)
    require(caller.count(before) == 1 and read(CALLER) == caller.replace(before, after),
            'decoder package caller changed more than its explicit current reader selection')


def validate_production(evidence, contract, selected, retained, *, read):
    require(type(evidence) is dict and set(evidence) == {
        'schema', 'status', 'predecessor_production_record', 'actual_production',
        'whole_native_delivery_qualified'}, 'decoder producer evidence fields differ')
    require(evidence['schema'] == 'hepta.hia.decoder-native-contract-production.v1'
            and evidence['status'] == 'native_produced'
            and evidence['whole_native_delivery_qualified'] is False
            and evidence['predecessor_production_record'] == IMMUTABLE_CURRENT[previous.EVIDENCE],
            'decoder producer evidence changed its scope or predecessor')
    actual = evidence['actual_production']
    old = json.loads(read(previous.EVIDENCE))
    require(actual['preparation_record'] != old['preparation_record']
            and actual['preparation']['base_commit'] != old['preparation']['base_commit'],
            'historical current production cannot be relabelled as decoder production')
    previous.validate_production(actual, contract,
        {'reviewed_native_inputs': {NATIVE: REVIEWED_INPUTS[NATIVE]}},
        {CONTRACT: retained(CONTRACT)}, read=read)
    changed = set(actual['preparation']['changed_sources'])
    require(changed == set(selected['derived_native_sources'])
            and CONTRACT in changed and NATIVE not in changed,
            'decoder preparation changed-source relation domain differs')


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
                'decoder source changed between captures: ' + name)
        captured[name] = raw
        return raw
    try:
        require(capture(SELF) == EXECUTED_SOURCE, 'decoder successor differs from its executing reader')
        raw = capture(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete decoder package profile differs')
        value = json.loads(raw)
        require(type(value) is dict and set(value) == {
            'schema', 'base_commit', 'status', 'source_relations', 'derived_native_sources',
            'reviewed_inputs', 'added_source_pins', 'additional_sdist_support',
            'native_production_record', 'native_execution_claimed', 'whole_native_delivery_qualified'},
            'decoder package profile fields differ')
        require(canonical(value) == raw
                and value['schema'] == 'hepta.hia.decoder-package-source-successor.v1'
                and value['base_commit'] == BASE_COMMIT
                and value['status'] in ('pending_native_contract', 'native_contract_bound')
                and value['reviewed_inputs'] == REVIEWED_INPUTS
                and value['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
                and value['native_execution_claimed'] is False
                and value['whole_native_delivery_qualified'] is False,
                'decoder package source profile changed its declared scope')
        for name, expected in IMMUTABLE_CURRENT.items():
            require(pin(capture(name)) == expected, 'sealed current source changed: ' + name)
        for name, expected in REVIEWED_INPUTS.items():
            require(pin(capture(name)) == expected, 'reviewed decoder source changed: ' + name)
        relations, derived = value['source_relations'], value['derived_native_sources']
        require(type(derived) is list and derived == sorted(set(derived))
                and set(relations) == set(PREVIOUS_INPUTS) | set(derived),
                'decoder complete source relation domain differs')
        retained = _retained(capture, value)
        old_files = json.loads(retained(CONTRACT))['source_identity']['files']
        for name, row in relations.items():
            require(row['path'] == name, 'decoder relation path differs')
            if name in PREVIOUS_INPUTS:
                require(row['before'] == PREVIOUS_INPUTS[name], 'decoder predecessor endpoint differs: ' + name)
            else:
                require(name in old_files and row['before']['sha256'] == old_files[name],
                        'decoder derived predecessor is outside the sealed native closure: ' + name)
        support = value['added_source_pins']
        require(set(support) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE, EVIDENCE},
                'decoder package added source domain differs')
        for name, expected in support.items():
            require(pin(capture(name)) == expected, 'decoder package added source changed: ' + name)
        validate_catalogs(capture, retained)
        original = previous.source_profile(retained)
        require(pin(canonical(original)) == IMMUTABLE_CURRENT[previous.PROFILE],
                'complete sealed current package predecessor differs')
        evidence_raw = capture(EVIDENCE)
        require(pin(evidence_raw) == value['native_production_record'],
                'complete decoder producer evidence differs')
        evidence = json.loads(evidence_raw)
        if value['status'] == 'pending_native_contract':
            require(not derived and pin(capture(CONTRACT)) == PRIOR_CONTRACT
                    and evidence == {'schema': 'hepta.hia.decoder-native-contract-production.v1',
                        'status': 'pending_native_contract', 'whole_native_delivery_qualified': False},
                    'decoder draft fabricated a native contract seal')
            for name, digest in old_files.items():
                if name != NATIVE:
                    require(sha256(capture(name)).hexdigest() == digest,
                            'unreviewed native source changed before decoder preparation: ' + name)
        else:
            validate_contract_successor(retained(CONTRACT), capture(CONTRACT), capture(AUTHORITY))
            validate_production(evidence, capture(CONTRACT), value, retained, read=capture)
        return value
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'decoder source changed at terminal readback: ' + name)


def profile(read):
    selected = source_profile(read)
    require(selected['status'] == 'native_contract_bound',
            'decoder package remains pending actual native-produced contract')
    for name, digest in json.loads(read(CONTRACT))['source_identity']['files'].items():
        require(sha256(read(name)).hexdigest() == digest, 'decoder native closure changed: ' + name)
    return selected


def retained_current_reader(read, *, selected=None):
    selected = source_profile(read) if selected is None else selected
    require(pin(canonical(selected)) == PROFILE_PIN, 'selected decoder profile changed')
    return _retained(read, selected)


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_current_reader(read, selected=selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)),
            'sealed current package selected another predecessor manifest')
    existing = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not existing.intersection(ADDITIONAL_SUPPORT), 'decoder support additions overlap')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['decoder_package_input_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'physical_manifest': pin(read(MANIFEST)), 'physical_contract': pin(read(CONTRACT)),
        'retained_current_manifest': pin(retained(MANIFEST)),
        'retained_current_contract': pin(retained(CONTRACT)),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    return result
