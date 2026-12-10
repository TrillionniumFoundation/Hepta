"""Bind the current CLI custody reader above the unchanged Apple package.

The package selector is the only caller-helper change. The assembly history
reader must bind that complete current helper, while frozen package comparisons
receive exact predecessor bytes. Native source and execution scopes do not grow.
"""
import ast
import json
from pathlib import Path
from tools import hia_apple_package_successor as previous

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_cli_custody_package_successor.py'
AUTHOR = 'tools/generate_hia_cli_custody_package_successor.py'
TEST = 'tests/test_hia_cli_custody_package_successor.py'
PROFILE = 'tests/fixtures/hia_cli_custody_package_source_successor_v1.json'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE_PIN = {'bytes': 5161, 'sha256': '65af1b42dcac397bba02cc67625f949a48888ef9114a8f710b338767d39edcd0'}
BASE_COMMIT = '03be269353d305d9022dd623a5df33bd89fd7d43'
MANIFEST, SOURCE_INVENTORY, CALLER = previous.MANIFEST, previous.SOURCE_INVENTORY, previous.CALLER
ASSEMBLY = 'tools/hia_cli_assembly_source_history.py'
PREVIOUS_INPUTS = {
    MANIFEST: {'bytes': 215795, 'sha256': '9810a8a511a4a5132ab8e15dc6ab8277c95b69997e60d1415f2b5e3abf08e4aa'},
    SOURCE_INVENTORY: {'bytes': 379606, 'sha256': '5e4f18d31311a38fed069b6d6f4c08c164125a1b897f8e61d438945bc112dbcb'},
    CALLER: {'bytes': 18497, 'sha256': 'fd8ae0940e2dd6a0bd437d22cbc9994907ca11a4e7ba4b2d6d0151cfdcb2242c'},
    ASSEMBLY: {'bytes': 8375, 'sha256': 'afbc7b95228137fcce773de0cc815c4025080c929e05f4d68fa6d1494e5bbaa6'},
}
IMMUTABLE_APPLE = {
    previous.SELF: {'bytes': 14085, 'sha256': '3f601327d4a1e599e5e6c23f7187e455a7a951d90f1e4a2a5c51e2e753cabf59'},
    previous.AUTHOR: {'bytes': 5826, 'sha256': '20a669aa624d50315edb1a39517c63db075aadfa8e461cb6e8ee2d104ed57882'},
    previous.TEST: {'bytes': 8665, 'sha256': '7ee2d89f06d9498a741b03230ccfbdac487fdbdcfe2185cb4e82943deb495a7a'},
    previous.PROFILE: {'bytes': 7888, 'sha256': '4aa371a73bce71070f192ec78cae68f38e45531a704c9576433afa1d5829c1eb'},
}
DEFAULT_INPUTS = previous.DEFAULT_INPUTS
ADDITIONAL_SUPPORT = (PROFILE, TEST, AUTHOR, SELF)
require, pin, canonical, roundtrip = previous.require, previous.pin, previous.canonical, previous.roundtrip


def compose_sources(retained):
    """Four complete source changes; all physical custody code is retained."""
    raw = {name: retained(name) for name in PREVIOUS_INPUTS}
    require(all(pin(raw[name]) == expected for name, expected in PREVIOUS_INPUTS.items()),
            'complete CLI custody predecessor differs')
    manifest = raw[MANIFEST]
    require(manifest.endswith(b'\n') and not any(
        ('include ' + name + '\n').encode() in manifest for name in ADDITIONAL_SUPPORT),
        'CLI custody support already registered or manifest incomplete')
    manifest += b''.join(('include ' + name + '\n').encode() for name in ADDITIONAL_SUPPORT)
    source = raw[SOURCE_INVENTORY]
    tree = ast.parse(source)
    nodes = [node.value for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                     for target in node.targets)]
    require(len(nodes) == 1 and isinstance(nodes[0], ast.Tuple),
            'CLI custody source inventory differs')
    node = nodes[0]
    at = sum(map(len, source.splitlines(keepends=True)[:node.end_lineno - 1])) + node.end_col_offset - 1
    require(source[at:at + 1] == b')' and source[at - 1:at] == b'\n',
            'CLI custody source inventory delimiter differs')
    addition = b''.join(('    ' + repr(name) + ',\n').encode() for name in ADDITIONAL_SUPPORT)
    inventory = source[:at] + addition + source[at:]
    before = b'from tools import hia_apple_package_successor as audit_successor'
    after = b'from tools import hia_cli_custody_package_successor as audit_successor'
    require(raw[CALLER].count(before) == 1 and after not in raw[CALLER],
            'CLI custody caller selection differs')
    caller = raw[CALLER].replace(before, after)
    old_pin = b"NATIVE_CAPTURE_PIN = {'bytes': 18499, 'sha256': 'df79c3482e8a01e8d86342d8e9935073db38307c34222eb2481a64b7c84aaf3a'}"
    require(raw[ASSEMBLY].count(old_pin) == 1, 'CLI assembly custody pin predecessor differs')
    assembly = raw[ASSEMBLY].replace(old_pin, ('NATIVE_CAPTURE_PIN = ' + repr(pin(caller))).encode())
    return {MANIFEST: manifest, SOURCE_INVENTORY: inventory, CALLER: caller, ASSEMBLY: assembly}


def _retained(read, selected):
    rows = {name: roundtrip(read(name), relation)
            for name, relation in selected['source_relations'].items()}
    return lambda name: rows[name] if name in rows else read(name)


def source_profile(read):
    captured = {}
    def capture(name):
        raw = read(name)
        pin(raw)
        require(name not in captured or captured[name] == raw,
                'CLI custody source changed between captures: ' + name)
        captured[name] = raw
        return raw
    try:
        require(capture(SELF) == EXECUTED_SOURCE, 'CLI custody reader differs from executed bytes')
        raw = capture(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete CLI custody package profile differs')
        value = json.loads(raw)
        require(type(value) is dict and set(value) == {
            'schema', 'status', 'base_commit', 'source_relations', 'added_source_pins',
            'additional_sdist_support', 'predecessor_profile', 'unchanged_native_inputs',
            'native_contract_written', 'native_execution_claimed', 'whole_native_delivery_qualified'}
            and canonical(value) == raw
            and value['schema'] == 'hepta.hia.cli-custody-source-package-successor.v1'
            and value['status'] == 'source_support_bound'
            and value['base_commit'] == BASE_COMMIT
            and value['additional_sdist_support'] == list(ADDITIONAL_SUPPORT)
            and value['predecessor_profile'] == IMMUTABLE_APPLE[previous.PROFILE]
            and value['unchanged_native_inputs'] == DEFAULT_INPUTS
            and all(value[key] is False for key in ('native_contract_written',
                'native_execution_claimed', 'whole_native_delivery_qualified')),
            'CLI custody package changed its declared scope')
        for name, expected in {**IMMUTABLE_APPLE, **DEFAULT_INPUTS}.items():
            require(pin(capture(name)) == expected, 'immutable CLI custody input changed: ' + name)
        authority = json.loads(capture(previous.AUTHORITY))['paths']
        cold = json.loads(capture(previous.COLD_FILES))['files']
        require(len(authority) == 1912 and len(cold) == 1911
                and not (set(ADDITIONAL_SUPPORT) | set(PREVIOUS_INPUTS)).intersection(authority)
                and not (set(ADDITIONAL_SUPPORT) | set(PREVIOUS_INPUTS)).intersection(cold),
                'CLI custody repair changed the native source scope')
        relations = value['source_relations']
        require(type(relations) is dict and set(relations) == set(PREVIOUS_INPUTS),
                'CLI custody source relation domain differs')
        for name, relation in relations.items():
            require(relation['path'] == name and relation['before'] == PREVIOUS_INPUTS[name],
                    'CLI custody predecessor endpoint differs: ' + name)
        support = value['added_source_pins']
        require(type(support) is dict and set(support) == {TEST, AUTHOR},
                'CLI custody added source domain differs')
        for name, expected in support.items():
            require(pin(capture(name)) == expected, 'CLI custody added source changed: ' + name)
        retained = _retained(capture, value)
        require(compose_sources(retained) == {name: capture(name) for name in PREVIOUS_INPUTS},
                'CLI custody repair changed another source statement')
        original = previous.profile(retained)
        require(pin(canonical(original)) == IMMUTABLE_APPLE[previous.PROFILE],
                'complete Apple predecessor did not replay')
        return value
    finally:
        for name, raw in tuple(captured.items()):
            require(read(name) == raw, 'CLI custody source changed at terminal readback: ' + name)


def profile(read):
    return source_profile(read)


def retained_apple_reader(read, *, selected=None):
    selected = profile(read) if selected is None else selected
    require(pin(canonical(selected)) == PROFILE_PIN, 'selected CLI custody profile changed')
    return _retained(read, selected)


def extend_caller_profile(base, read, extend_previous):
    selected = profile(read)
    retained = retained_apple_reader(read, selected=selected)
    result = previous.extend_caller_profile(base, retained, extend_previous)
    require(result['current_manifest'] == pin(retained(MANIFEST)),
            'CLI custody package selected another Apple manifest')
    names = set(result['original_sdist_support']) | set(result['additional_sdist_support'])
    require(not names.intersection(ADDITIONAL_SUPPORT), 'CLI custody support additions overlap')
    result['additional_sdist_support'] += list(ADDITIONAL_SUPPORT)
    result['current_manifest'] = pin(read(MANIFEST))
    result['cli_custody_package_successor'] = {
        'profile': {'path': PROFILE, **PROFILE_PIN},
        'physical_manifest': pin(read(MANIFEST)), 'physical_caller': pin(read(CALLER)),
        'physical_assembly_history': pin(read(ASSEMBLY)),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False, 'native_contract_written': False,
        'native_execution_claimed': False, 'whole_native_delivery_qualified': False,
    }
    return result
