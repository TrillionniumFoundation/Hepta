"""Add optional Apple source support above one immutable generation seal.

The native authority, native contract and release inputs stay byte exact.
Historical generation checks receive a complete three-file predecessor view;
current physical captures are never changed into historical captures.
"""
import ast
import json
from pathlib import Path
from tools import hia_generation_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_apple_package_successor.py'
AUTHOR = 'tools/generate_hia_apple_package_successor.py'
TEST = 'tests/test_hia_apple_package_successor.py'
PROFILE = 'tests/fixtures/hia_apple_package_source_successor_v1.json'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE_PIN = {'bytes': 7888, 'sha256': '4aa371a73bce71070f192ec78cae68f38e45531a704c9576433afa1d5829c1eb'}
BASE_COMMIT = 'd096a9e723fdcad4484b8f518e22a5591258d050'
MANIFEST, SOURCE_INVENTORY, CALLER = previous.MANIFEST, previous.SOURCE_INVENTORY, previous.CALLER
CONTRACT, AUTHORITY = previous.CONTRACT, previous.AUTHORITY
COLD_FILES = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
TABLE = 'examples/hia_bootstrap/release_stage_sources.tsv'
PREVIOUS_INPUTS = {'MANIFEST.in': {'bytes': 215245,
                 'sha256': 'ca295a671aca7591540697dffcc19350bce3f913cd1a67ca2efce93f5cc2863a'},
 'tests/hia_current_caller_input_profile.py': {'bytes': 18502,
                                               'sha256': '892643da777ca08e0997b9bfcfbc0115a56bba9e91bbe8c4408a028aa14f38e5'},
 'tools/hia_selfhost_contract.py': {'bytes': 379066,
                                    'sha256': 'ee8d6402545143b2ef3f0ad8260c21099865113e2dadeca89ea4606948429bdf'}}
IMMUTABLE_GENERATION = {'tests/fixtures/hia_generation_native_contract_production_v1.json': {'bytes': 858839,
                                                                      'sha256': '77c6b12925e4c2aff75c9c97c63a32bdd0a654350acadace2397303317d005a0'},
 'tests/fixtures/hia_generation_package_source_successor_v1.json': {'bytes': 601386,
                                                                    'sha256': 'eccdddf0192ea6318e4f368b23842ed942084510aaaac62ba89417521619f92a'},
 'tests/test_hia_generation_package_successor.py': {'bytes': 12214,
                                                    'sha256': 'c626d0796d692ab5869b4bcd37244e6bb634c23cc4dfb8995cb8b5f0218ddac5'},
 'tools/generate_hia_generation_package_successor.py': {'bytes': 9608,
                                                        'sha256': 'f47770e49fb39178025ae89bd666d3736681e8739e0446e811719b98e199ba8f'},
 'tools/hia_generation_package_successor.py': {'bytes': 16182,
                                               'sha256': '30a005718ce967ce65c597757d92c3caf1fc07aefe4aeaa53432b7438d8d8bfe'}}
DEFAULT_INPUTS = {'docs/HIA_COLD_NATIVE_SOURCE_FILES.json': {'bytes': 115195,
                                            'sha256': 'ed9e0315de927ba0eb2b7221c97b6c8caafb0fec32f56a433221822b8085e6d9'},
 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json': {'bytes': 115217,
                                           'sha256': '9c91ed2a76c82c997815ff449ad5e5a47f5cc1806ecff1e549027675b6d2809f'},
 'docs/HIA_SELFHOST_CORE_SUPPORT.json': {'bytes': 374601,
                                         'sha256': '0890553441c9e098127e59e0dabfe792a54c08a3f9ccf16426bb3284ba3567f9'},
 'examples/hia_bootstrap/release_stage_sources.tsv': {'bytes': 121305,
                                                      'sha256': 'd9700a14fdc9843119dfb2c9d287d87ecef3019f9014346b51ec73c38190045c'}}
PAYLOAD_PINS = {
    'docs/HIA_APPLE_DIRECT_MACHO_SOURCE_V2.json': {'bytes': 58362, 'sha256': '8b48566dd3b7236a213c1aa1918ef62cd57f3851f0de3adcc2f629712758e547'},
    'examples/hia_bootstrap/selfhost_aarch64_ios_macho.hepta': {'bytes': 471743, 'sha256': '8ac51c91dd7c37361b832a62ccba7d946abd2532180cbbadbc1021ac8e29928d'},
    'examples/hia_bootstrap/selfhost_aarch64_macos_macho.hepta': {'bytes': 471705, 'sha256': 'ea91d275ed2964d540ef49f03b0663e013167ff2c73d98aadeded8d88534ae63'},
    'tests/test_hia_selfhost_aarch64_macho.py': {'bytes': 19074, 'sha256': '45faceb9b8424c2a29b3757df2efdeed01f9809ed900eaf3f028a8443323edcf'},
    'tools/generate_hia_selfhost_aarch64_macho.py': {'bytes': 7852, 'sha256': 'ef8c9fb65bf9888c98a4e5cca62138f056542fdb0a762e28cc988f4310d9429a'},
    'tools/hia_selfhost_aarch64_macho_codegen.py': {'bytes': 6605, 'sha256': 'e7be5455b57c165b414da0265c3cef4fb29bd9807cd5ccf3b65c452be2dfe2ef'},
}
ADDITIONAL_SUPPORT = (*tuple(PAYLOAD_PINS), PROFILE, TEST, AUTHOR, SELF)
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def bound_predecessor():
    require(type(BASE_COMMIT) is str and len(BASE_COMMIT) == 40
            and set(BASE_COMMIT) <= set('0123456789abcdef'),
            'Apple source package has no reviewed sealed predecessor')
    require(set(PREVIOUS_INPUTS) == {MANIFEST, SOURCE_INVENTORY, CALLER}
            and set(DEFAULT_INPUTS) == {CONTRACT, AUTHORITY, COLD_FILES, TABLE}
            and set(IMMUTABLE_GENERATION) == {
                previous.SELF, previous.PROFILE, previous.EVIDENCE,
                previous.AUTHOR, 'tests/test_hia_generation_package_successor.py'},
            'Apple source predecessor domain differs')
    require(len(PAYLOAD_PINS) == 6 and len(set(ADDITIONAL_SUPPORT)) == 10,
            'Apple source support domain differs')


def compose_catalogs(retained):
    """Append only the ten declared members and select one explicit reader."""
    bound_predecessor()
    raw = {name: retained(name) for name in PREVIOUS_INPUTS}
    require(all(pin(raw[name]) == expected for name, expected in PREVIOUS_INPUTS.items()),
            'complete sealed generation source catalog differs')
    manifest = raw[MANIFEST]
    require(manifest.endswith(b'\n'), 'complete predecessor manifest requires its final newline')
    old_members = previous.native_validator.audit._names(manifest)
    require(not set(ADDITIONAL_SUPPORT).intersection(old_members),
            'Apple support already belongs to predecessor manifest')
    manifest += b''.join(('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT)
    source = raw[SOURCE_INVENTORY]
    tree = ast.parse(source)
    nodes = [node.value for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple),
            'complete predecessor source inventory declaration differs')
    node = nodes[0]
    lines = source.splitlines(keepends=True)
    at = sum(len(line) for line in lines[:node.end_lineno - 1]) + node.end_col_offset - 1
    require(source[at:at + 1] == b')' and (at == 0 or source[at - 1:at] == b'\n'),
            'source inventory closing delimiter differs')
    addition = b''.join(('    ' + repr(name) + ',\n').encode() for name in ADDITIONAL_SUPPORT)
    inventory = source[:at] + addition + source[at:]
    before = b'from tools import hia_generation_package_successor as audit_successor'
    after = b'from tools import hia_apple_package_successor as audit_successor'
    require(raw[CALLER].count(before) == 1 and after not in raw[CALLER],
            'sealed generation caller selection differs')
    return {MANIFEST: manifest, SOURCE_INVENTORY: inventory,
            CALLER: raw[CALLER].replace(before, after)}


def validate_catalogs(read, retained):
    expected = compose_catalogs(retained)
    require(all(read(name) == raw for name, raw in expected.items()),
            'Apple source catalog or caller is not its exact append-only successor')
    previous.native_validator.audit._names(read(MANIFEST))
    current, original = ast.parse(read(SOURCE_INVENTORY)), ast.parse(retained(SOURCE_INVENTORY))
    node = next(node.value for node in current.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                        for target in node.targets))
    suffix = node.elts[-len(ADDITIONAL_SUPPORT):]
    require(all(isinstance(value, ast.Constant) and type(value.value) is str for value in suffix)
            and tuple(value.value for value in suffix) == ADDITIONAL_SUPPORT,
            'Apple source inventory suffix differs')
    del node.elts[-len(ADDITIONAL_SUPPORT):]
    require(ast.dump(current, include_attributes=False) == ast.dump(original, include_attributes=False),
            'Apple source inventory changed an original statement')


def _retained(read, selected):
    values = {name: roundtrip(read(name), row)
              for name, row in selected['source_relations'].items()}
    return lambda name: values[name] if name in values else read(name)


def source_profile(read):
    bound_predecessor()
    captured = {}
    def capture(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw,
                'Apple source changed between captures: ' + name)
        captured[name] = raw
        return raw
    try:
        require(capture(SELF) == EXECUTED_SOURCE,
                'Apple successor differs from its executing reader')
        raw = capture(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete Apple source package profile differs')
        value = json.loads(raw)
        require(type(value) is dict and set(value) == {
            'schema', 'status', 'base_commit', 'source_relations', 'added_source_pins',
            'additional_sdist_support', 'payload_source_pins', 'predecessor_profile',
            'unchanged_native_inputs', 'native_contract_written', 'native_execution_claimed',
            'whole_native_delivery_qualified'}, 'Apple source package fields differ')
        require(canonical(value) == raw
                and value['schema'] == 'hepta.hia.apple-optional-source-package-successor.v1'
                and value['status'] == 'source_support_bound'
                and value['base_commit'] == BASE_COMMIT
                and value['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
                and value['payload_source_pins'] == PAYLOAD_PINS
                and value['predecessor_profile'] == IMMUTABLE_GENERATION[previous.PROFILE]
                and value['unchanged_native_inputs'] == DEFAULT_INPUTS
                and value['native_contract_written'] is False
                and value['native_execution_claimed'] is False
                and value['whole_native_delivery_qualified'] is False,
                'Apple source package changed its declared scope')
        for name, expected in {**IMMUTABLE_GENERATION, **DEFAULT_INPUTS, **PAYLOAD_PINS}.items():
            require(pin(capture(name)) == expected, 'immutable Apple package input changed: ' + name)
        authority, cold = json.loads(capture(AUTHORITY)), json.loads(capture(COLD_FILES))
        require(len(authority['paths']) == 1912 and len(cold['files']) == 1911
                and not set(ADDITIONAL_SUPPORT).intersection(authority['paths'])
                and not set(ADDITIONAL_SUPPORT).intersection(cold['files']),
                'optional Apple support changed the default native source scope')
        relations = value['source_relations']
        require(type(relations) is dict and set(relations) == set(PREVIOUS_INPUTS),
                'Apple source relation domain differs')
        for name, row in relations.items():
            require(row['path'] == name and row['before'] == PREVIOUS_INPUTS[name],
                    'Apple complete predecessor endpoint differs: ' + name)
        support = value['added_source_pins']
        require(type(support) is dict and set(support) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE},
                'Apple added source binding domain differs')
        for name, expected in support.items():
            require(pin(capture(name)) == expected, 'Apple added support changed: ' + name)
        retained = _retained(capture, value)
        validate_catalogs(capture, retained)
        original = previous.profile(retained)
        require(original['status'] == 'native_contract_bound'
                and pin(canonical(original)) == IMMUTABLE_GENERATION[previous.PROFILE],
                'complete sealed generation predecessor did not replay')
        return value
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'Apple source changed at terminal readback: ' + name)


def profile(read):
    return source_profile(read)


def retained_generation_reader(read, *, selected=None):
    selected = source_profile(read) if selected is None else selected
    require(pin(canonical(selected)) == PROFILE_PIN, 'selected Apple source profile changed')
    return _retained(read, selected)


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_generation_reader(read, selected=selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)),
            'sealed generation package selected another predecessor manifest')
    names = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not names.intersection(ADDITIONAL_SUPPORT), 'Apple support additions overlap')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['apple_optional_source_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'physical_manifest': pin(read(MANIFEST)), 'physical_contract': pin(read(CONTRACT)),
        'retained_generation_manifest': pin(retained(MANIFEST)),
        'retained_generation_contract': pin(retained(CONTRACT)),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_contract_written': False,
        'native_execution_claimed': False, 'whole_native_delivery_qualified': False,
    }
    return result
