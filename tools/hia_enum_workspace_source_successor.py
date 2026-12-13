"""Explicit workspace-v7 source registration; no inherited native qualification.

Current bytes remain in the physical capture. Only complete checked predecessor
data are supplied to the unchanged 1885 catalog/author readers. New native HIA
sources require their own actual contract production and cold observations.
"""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from tools import hia_native_encoder_source_successor as retained
from tools import hia_audit_package_successor as splice

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_enum_workspace_source_successor.py'
ENTRY = 'tools/hia_enum_workspace_native_profile.py'
TEST = 'tests/test_hia_enum_workspace_native_profile.py'
PROFILE = 'tests/fixtures/hia_enum_workspace_source_successor_v1.json'
PROFILE_PIN = {'bytes': 10409, 'sha256': '24d18df6d9fd99d9ad431c38b6019dc01b764de738a8e016b87ca9189fbcf31b'}
SCHEMA = 'hepta.hia.enum-workspace-source-successor.v1'
SCOPE = 'THREE_HIA_ENUM_WORKSPACE_OWNERS_WITH_COMPLETE_1885_SOURCE_INVERSE'
BASE_HEAD = '17f79d24b984b35ae0d1c6c53550cc0cef425a7d'
BASE_TREE = '1322feb7d60e6cf5b9f7f75060cabc51d942752a'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COLD = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
REGISTRATIONS = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
RELATIONS = (AUTHORITY, COLD, *REGISTRATIONS)
NATIVE_SOURCES = (
    'examples/hia_bootstrap/core_enum_workspace.hepta',
    'examples/hia_bootstrap/core_enum_workspace_json.hepta',
    'examples/hia_bootstrap/core_enum_workspace_materializer.hepta',
)
SUPPORT_SOURCES = ["docs/HIA_ENUM_WORKSPACE_V7.md","examples/hia_bootstrap/core_enum_workspace.hepta","examples/hia_bootstrap/core_enum_workspace_json.hepta","examples/hia_bootstrap/core_enum_workspace_materializer.hepta","hepta/hia_enum_workspace_json_native.py","tests/fixtures/hia_enum_workspace_consumer.c","tests/fixtures/hia_enum_workspace_source_successor_v1.json","tests/hia_enum_workspace_cases.py","tests/test_hia_enum_workspace_native.py","tests/test_hia_enum_workspace_native_profile.py","tools/build_hia_enum_workspace.py","tools/generate_hia_enum_workspace.py","tools/generate_hia_enum_workspace_json.py","tools/generate_hia_enum_workspace_materializer.py","tools/hia_enum_workspace_native_profile.py","tools/hia_enum_workspace_source_successor.py"]
PARENTS = {"tools/hia_native_encoder_profile.py":[14844,"ed82fc01695feb6cb28dc51195c3afa03239eac288a452377eb17cb9fcb0475d"],"tools/hia_native_encoder_source_successor.py":[19951,"d60e58a9cc5ee67a142de9a15efce629dc5b196e0011efe3ccd8888c63a6d514"],"tools/hia_scalar_workspace_native_prepare.py":[24754,"afc04798cfa1c94619f77b4c7b55e5f459e843bbf1cb494bfbac351aee98abc0"],"tools/hia_audit_package_successor.py":[5844,"cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10"],"tools/export_hia_scalar_workspace_bootstrap.py":[9788,"7639b4ac2032c83ef64d8c628673d968df052235653aec44b5558785ffb05467"],"tools/bind_hia_scalar_workspace_delivery.py":[32077,"3827e3a5aa1153521b4ef5c94e3108055f984bd959536dd2870cbf1c54012058"]}
BASE_ENDPOINTS = {"docs/HIA_NATIVE_SOURCE_AUTHORITY.json":{"bytes":113276,"sha256":"9aac43e63db61916c64a4f303c19eac24f5b6c396abf22663cb332d71bef4312"},"docs/HIA_COLD_NATIVE_SOURCE_FILES.json":{"bytes":113254,"sha256":"7bbfef54c5c7849987549a2eb148d46c752513e22b77dc777d6c237136e89cf0"},"MANIFEST.in":{"bytes":239506,"sha256":"5bc464d88d202e9431fcb3d274ecfdf2bdeb528723b248ad76d4807c07022458"},"tools/hia_selfhost_contract.py":{"bytes":403113,"sha256":"80e23290a740e69a96438eac3dd09fda2c541c561651f3faa588e9aa411ec97f"}}
QUALIFICATION = {
    'physical_capture_rewritten': False,
    'original_source_or_pins_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_qualified': False,
    'cold_qualified': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('enum workspace source successor: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def pair(value):
    return dict(zip(('bytes', 'sha256'), value))


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate source relation field')
        result[key] = value
    return result


def template(raw):
    value, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete relation binding required')
    return value


def parent(module, read):
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(name in PARENTS and path == ROOT / name, 'undeclared complete parent reader')
    raw = read(name)
    require(pin(raw) == pair(PARENTS[name]), 'complete parent reader differs: ' + name)
    retained.loaded_functions(module, raw)
    return raw


def predecessor(raw, name, selected):
    require(name in RELATIONS, 'undeclared complete predecessor input')
    row = selected['source_relations'][name]
    before = splice.project(raw, row, reverse=True)
    require(splice.project(before, row, reverse=False) == raw,
            'complete predecessor forward replay differs')
    return before


def catalog_predecessor(raw, *, cold, selected):
    name, key = (COLD, 'files') if cold else (AUTHORITY, 'paths')
    before = predecessor(raw, name, selected)
    require(pin(before) == BASE_ENDPOINTS[name], 'complete retained 1885 catalog differs')
    old = json.loads(before, object_pairs_hook=unique)
    current = json.loads(raw, object_pairs_hook=unique)
    expected = dict(old, **{key: sorted([*old[key], *NATIVE_SOURCES])})
    require(len(old[key]) == 1885 - int(cold)
            and not set(old[key]).intersection(NATIVE_SOURCES)
            and current == expected and canonical(current) == raw
            and len(current[key]) == len(set(current[key])) == 1888 - int(cold)
            and (CONTRACT in current[key]) == (not cold),
            'current enum source catalog changes more than the three native owners')
    return before


def check_registration(selected, read):
    from tools import hia_scalar_workspace_native_prepare as previous
    old_manifest, old_contract = (predecessor(read(name), name, selected) for name in REGISTRATIONS)
    manifest, contract = (read(name) for name in REGISTRATIONS)
    additions = {('include ' + name + '\n').encode() for name in SUPPORT_SOURCES}
    lines = manifest.splitlines(keepends=True)
    require(all(lines.count(line) == 1 for line in additions)
            and b''.join(line for line in lines if line not in additions) == old_manifest,
            'source manifest changes more than the exact named support additions')
    old_names, names = previous._source_files(old_contract), previous._source_files(contract)
    require(all(names.count(name) == 1 and name not in old_names for name in SUPPORT_SOURCES)
            and tuple(name for name in names if name not in SUPPORT_SOURCES) == old_names,
            'construction source registration changes its retained sequence')
    current, original = ast.parse(contract), ast.parse(old_contract)
    declarations = [node.value for node in current.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                            for target in node.targets)]
    require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
            'one complete construction source tuple required')
    declarations[0].elts = [node for node in declarations[0].elts
                           if not (isinstance(node, ast.Constant) and node.value in SUPPORT_SOURCES)]
    require(ast.dump(current, include_attributes=False) == ast.dump(original, include_attributes=False),
            'construction registration complete AST inverse differs')


def relation(read):
    require(read(SELF) == EXECUTED_SOURCE and (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing enum source selector differs')
    parent(retained, read)
    parent(splice, read)
    retained.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    values = [node.value for node in ast.parse(EXECUTED_SOURCE).body
              if isinstance(node, ast.Assign)
              and any(isinstance(name, ast.Name) and name.id == 'PROFILE_PIN' for name in node.targets)]
    require(len(values) == 1 and PROFILE_PIN is not None and PROFILE_PIN == ast.literal_eval(values[0]),
            'enum relation is unbound or its complete declaration changed')
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete enum source relation differs')
    value = json.loads(raw, object_pairs_hook=unique)
    require(canonical(value) == raw and set(value) == {
        'schema', 'scope', 'source_base', 'native_sources', 'source_relations',
        'support', 'parents', 'reader_template', 'qualification'},
        'complete enum relation fields differ')
    require(value['schema'] == SCHEMA and value['scope'] == SCOPE
            and value['source_base'] == {'head': BASE_HEAD, 'tree': BASE_TREE}
            and value['native_sources'] == list(NATIVE_SOURCES)
            and set(value['source_relations']) == set(RELATIONS)
            and set(value['support']) == set(SUPPORT_SOURCES) - {SELF, PROFILE}
            and value['parents'] == {name: pair(row) for name, row in PARENTS.items()}
            and value['reader_template'] == pin(template(EXECUTED_SOURCE))
            and value['qualification'] == QUALIFICATION,
            'enum relation changes its closed source or qualification domain')
    for name, expected in PARENTS.items():
        require(pin(read(name)) == pair(expected), 'complete retained parent differs: ' + name)
    for name, expected in value['support'].items():
        require(pin(read(name)) == expected, 'complete current support differs: ' + name)
    for name, row in value['source_relations'].items():
        require(set(row) == {'path', 'before', 'after', 'edits'} and row['path'] == name
                and row['before'] == BASE_ENDPOINTS[name],
                'complete source relation endpoint or fields differ')
        predecessor(read(name), name, value)
    for name in (AUTHORITY, COLD):
        catalog_predecessor(read(name), cold=name == COLD, selected=value)
    check_registration(value, read)
    return value


class PreviousInputs:
    """Named comparison data; the owner still captures actual current bytes."""
    def __init__(self, capture, selected):
        self.capture, self.selected = capture, selected

    def take(self, name):
        raw = self.capture.take(name)
        return predecessor(raw, name, self.selected) if name in RELATIONS else raw

    def verify(self):
        self.capture.verify()


def current_observation():
    from tools import hia_native_package_cli_history as custody
    from tools import build_hia_json_preflight as preflight
    capture = custody._Capture(ROOT)
    selected = relation(capture.take)
    authority = json.loads(capture.take(AUTHORITY), object_pairs_hook=unique)['paths']
    cold = json.loads(capture.take(COLD), object_pairs_hook=unique)['files']
    require(len(authority) == 1888 and len(cold) == 1887
            and set(authority) == set(cold) | {CONTRACT}, 'complete source domains differ')
    capture.take(CONTRACT)
    try:
        observed = preflight.current_sources()
    except ValueError as error:
        require(str(error) == 'release source contract differs from the current source closure',
                'current native contract failed for another reason: ' + str(error))
        status, refusal = 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT', str(error)
    else:
        require(set(observed) == set(authority), 'current native contract admitted another source domain')
        status, refusal = 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED', None
    capture.verify()
    return {'schema': SCHEMA + '.current-observation', 'source_count': 1888,
            'cold_source_count': 1887, 'contract_status': status, 'contract_refusal': refusal,
            'relation': {'path': PROFILE, **PROFILE_PIN},
            'physical_source_count': len(capture.files), 'qualification': dict(QUALIFICATION)}
