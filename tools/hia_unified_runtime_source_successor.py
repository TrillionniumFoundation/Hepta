"""Closed 1889-source successor for the integrated native runtime.

All comparisons are explicitly reconstructed data. Actual current bytes remain
in the physical capture. This module registers one new native HIA source and
two changed HIA bodies; it transfers no cold, installation or execution result.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from tools import hia_enum_workspace_source_successor as enum_source
from tools import hia_native_encoder_source_successor as retained
from tools import hia_audit_package_successor as splice

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_unified_runtime_source_successor.py'
ENTRY = 'tools/hia_unified_runtime_native_profile.py'
TEST = 'tests/test_hia_unified_runtime_native_profile.py'
PROFILE = 'tests/fixtures/hia_unified_runtime_source_successor_v1.json'
GUIDE = 'docs/HIA_UNIFIED_NATIVE_RUNTIME_1889.md'
PROFILE_PIN = {'bytes': 413322, 'sha256': '2d7f39f243a0dac82397cfd5310edec8dac57a8a93966d2107944ce578ed00c9'}
SCHEMA = 'hepta.hia.unified-runtime-source-successor.v1'
SCOPE = 'ONE_NATIVE_LEDGER_AND_TWO_WIRE_BODIES_WITH_COMPLETE_1888_SOURCE_INVERSE'
BASE_HEAD = '6e7111358cf738a4cbae58d1a1c5573b5b7303e8'
BASE_TREE = '58c9f77acd5c7644b1fb70bd02dbcbd2e4e69476'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COLD = 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
REGISTRATIONS = ('MANIFEST.in', 'tools/hia_selfhost_contract.py')
NATIVE_ADDITION = 'examples/hia_bootstrap/installed_release_ledger.hepta'
NATIVE_CHANGES = (
    'examples/hia_bootstrap/mcp_service_session.hepta',
    'examples/hia_bootstrap/mcp_http_session_policy.hepta',
)
HOST_CHANGES = (
    'tools/generate_hia_mcp_service_session.py',
    'tools/bind_hia_installed_worker_provider.py',
)
RELATIONS = (AUTHORITY, COLD, *REGISTRATIONS, *NATIVE_CHANGES, *HOST_CHANGES)
# Populated by the registration author before the relation is bound.
# Unbound source is deliberately unusable.
SUPPORT_SOURCES = ('docs/HIA_INSTALLED_RELEASE_LEDGER.md', 'docs/HIA_INSTALLED_RELEASE_LEDGER_HELPER_V1.md', 'docs/HIA_UNIFIED_NATIVE_RUNTIME_1889.md', 'docs/HIA_WORKER_RELEASE_SUBJECT_V1.md', 'examples/hia_bootstrap/installed_release_ledger.hepta', 'hepta/hia_installed_release_helper_ops.py', 'hepta/hia_installed_release_journal.py', 'hepta/hia_installed_release_ledger_native.py', 'hepta/hia_installed_release_ledger_protocol.py', 'tests/fixtures/hia_unified_runtime_source_successor_v1.json', 'tests/test_hia_unified_runtime_native_profile.py', 'tests/test_hia_worker_release_subject.py', 'tools/build_hia_installed_release_ledger_candidate.py', 'tools/build_hia_mcp_service_session_candidate.py', 'tools/generate_hia_installed_release_ledger.py', 'tools/generate_hia_unified_runtime_source_relation.py', 'tools/hia_installed_release_ledger_helper.py', 'tools/hia_unified_runtime_native_profile.py', 'tools/hia_unified_runtime_source_successor.py', 'tools/hia_worker_release_subject.py', 'tools/qualify_hia_installed_release_ledger.py', 'tools/qualify_hia_installed_release_ledger_helper.py', 'tools/qualify_hia_mcp_whole_wire_admission.py')
PARENTS = {'tools/hia_native_encoder_profile.py': {'bytes': 14844, 'sha256': 'ed82fc01695feb6cb28dc51195c3afa03239eac288a452377eb17cb9fcb0475d'}, 'tools/hia_native_encoder_source_successor.py': {'bytes': 19951, 'sha256': 'd60e58a9cc5ee67a142de9a15efce629dc5b196e0011efe3ccd8888c63a6d514'}, 'tools/hia_scalar_workspace_native_prepare.py': {'bytes': 24754, 'sha256': 'afc04798cfa1c94619f77b4c7b55e5f459e843bbf1cb494bfbac351aee98abc0'}, 'tools/hia_audit_package_successor.py': {'bytes': 5844, 'sha256': 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'}, 'tools/export_hia_scalar_workspace_bootstrap.py': {'bytes': 9788, 'sha256': '7639b4ac2032c83ef64d8c628673d968df052235653aec44b5558785ffb05467'}, 'tools/bind_hia_scalar_workspace_delivery.py': {'bytes': 32077, 'sha256': '3827e3a5aa1153521b4ef5c94e3108055f984bd959536dd2870cbf1c54012058'}, 'tools/hia_enum_workspace_source_successor.py': {'bytes': 12591, 'sha256': '958715a2ba3e7dc01f5a6de5af5befc3f94e5beb1bbf2a6c89ea9c893e7270c5'}, 'tools/hia_enum_workspace_native_profile.py': {'bytes': 15122, 'sha256': '7b2f5f7bd6bee61a6502a44981bc30b5102b4764210b668cac6962a7bf7965c6'}}
BASE_ENDPOINTS = {'docs/HIA_NATIVE_SOURCE_AUTHORITY.json': {'bytes': 113462, 'sha256': 'a6dbaa5aa4291f1c213e64851705dbf9091dade2d46550ec7d1e51d8b12b2044'}, 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json': {'bytes': 113440, 'sha256': '974d37f1823df2dcffba9b1528e89a4956bd10f1923945b051071f607f250851'}, 'MANIFEST.in': {'bytes': 241210, 'sha256': 'ef67b46f602dae0c753d8fba37dd8f99e46024c70bd3cd859953cfa673cf6255'}, 'tools/hia_selfhost_contract.py': {'bytes': 404793, 'sha256': 'a4721df0854c61a3471fd59ae663fb72633851b7d1c872a834b70a5f5b617151'}, 'examples/hia_bootstrap/mcp_service_session.hepta': {'bytes': 286088, 'sha256': 'be3ce63cd276a6462d18c6dff81cd35157de0cb2fa097427d9dd4ec9c81fe215'}, 'examples/hia_bootstrap/mcp_http_session_policy.hepta': {'bytes': 313350, 'sha256': 'b3c37ffb61a3d9e71b5312f4c09da81aef7a80c72027bc3d1dd0e61a5c4aaf11'}, 'tools/generate_hia_mcp_service_session.py': {'bytes': 15357, 'sha256': '96c1c0c70ec75affd34ebe8b639b8efdc651a435887ab8d9c1ea4094ef5f13ab'}, 'tools/bind_hia_installed_worker_provider.py': {'bytes': 4953, 'sha256': '72023b50556faf93955f5d0ecc7a7a6beb766b31946f48e7cc73bedb99f76097'}}
CONSTRUCTOR_REGISTRATION_NAMES = ('tools/hia_current_constructor_release_binding.py', 'tools/hia_current_prepare_c6_source_generation.py', 'tools/generate_hia_current_prepare_c6_source_history.py', 'tools/hia_current_prepare_c6_source_generation_binding.py', 'tools/hia_current_constructor_component_replay.py', 'tools/hia_current_constructor_physical_evidence.py', 'tools/verify_hia_current_constructor_components.py', 'tests/test_hia_current_constructor_preparation.py', 'docs/hia_current_constructor_prepare_evidence/source-history.json.gz', 'docs/hia_current_constructor_prepare_evidence/physical-manifest.json', 'docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz', 'docs/HIA_CURRENT_CONSTRUCTOR_ORDINARY_PREPARATION.md')
CONSTRUCTOR_REGISTRATION_ENDPOINTS = {'MANIFEST.in': {'before': {'bytes': 240346, 'sha256': '22a442f73b348abfd0d6e7738b87c0399201aa8a0aefa574de496c526cabacd8'}, 'after': {'bytes': 241210, 'sha256': 'ef67b46f602dae0c753d8fba37dd8f99e46024c70bd3cd859953cfa673cf6255'}}, 'tools/hia_selfhost_contract.py': {'before': {'bytes': 403937, 'sha256': '64ae69bb4f522b8be49f4f8512f031200aa431f3b0f162a874d4c688d4ed0a45'}, 'after': {'bytes': 404793, 'sha256': 'a4721df0854c61a3471fd59ae663fb72633851b7d1c872a834b70a5f5b617151'}}}
CONTRIBUTIONS = {'docs/HIA_INSTALLED_RELEASE_LEDGER.md': {'source_commit': 'c50bb173fc085b4591b9135aaa7b5134aebf1f61', 'bytes': 7375, 'sha256': 'b11f586e91a7f8b644b711b93d1294b399698000ee48a62f1455c7ac20af4500'}, 'examples/hia_bootstrap/installed_release_ledger.hepta': {'source_commit': 'c50bb173fc085b4591b9135aaa7b5134aebf1f61', 'bytes': 70936, 'sha256': '699fc626434ab5420a938e6565a05e8c71f2add1697e2c970908b331b48eb46d'}, 'hepta/hia_installed_release_ledger_native.py': {'source_commit': 'c50bb173fc085b4591b9135aaa7b5134aebf1f61', 'bytes': 3198, 'sha256': '641f44b2855332a0d2c45fb3cef121c873e5d1cb26dd3506d6386469e965b086'}, 'hepta/hia_installed_release_ledger_protocol.py': {'source_commit': 'c50bb173fc085b4591b9135aaa7b5134aebf1f61', 'bytes': 3215, 'sha256': '1ba7eb15105513f571f5922b939c9a1cd244d820d34db4cbcbba61f5d334e2d4'}, 'tools/build_hia_installed_release_ledger_candidate.py': {'source_commit': 'c50bb173fc085b4591b9135aaa7b5134aebf1f61', 'bytes': 3015, 'sha256': 'bb9f23e621f01dfcd77398682fcd9ba32b6fbebc69b5295ea8cff4c62e185f02'}, 'tools/generate_hia_installed_release_ledger.py': {'source_commit': 'c50bb173fc085b4591b9135aaa7b5134aebf1f61', 'bytes': 12363, 'sha256': '3f65be8400e079b05d7a5fa727e618aa781100ec048b4fec6304ac2957880718'}, 'tools/qualify_hia_installed_release_ledger.py': {'source_commit': 'c50bb173fc085b4591b9135aaa7b5134aebf1f61', 'bytes': 24942, 'sha256': '97bbad73794ecbfa6cc1cc3654977da7366aef09c235a8c8bd4dbab694cc87bd'}, 'tools/hia_installed_release_ledger_helper.py': {'source_commit': 'ce8a38df1f242d2edd655f60a881c7651f010faf', 'bytes': 13274, 'sha256': '002304ea9b1175c209bba5efcb90594563da84f7615d6aaece7976443bb5583b'}, 'hepta/hia_installed_release_helper_ops.py': {'source_commit': 'ce8a38df1f242d2edd655f60a881c7651f010faf', 'bytes': 5839, 'sha256': 'db94c7bbe3cf85f68b9262755644b13a5ad6927f9633fedc123cc6f06281ecdd'}, 'hepta/hia_installed_release_journal.py': {'source_commit': 'ce8a38df1f242d2edd655f60a881c7651f010faf', 'bytes': 19272, 'sha256': '461f2e2708d67fd5d9ff84d50b8a0bb1217a4b555e220d5a38fef92d2a098401'}, 'tools/qualify_hia_installed_release_ledger_helper.py': {'source_commit': 'ce8a38df1f242d2edd655f60a881c7651f010faf', 'bytes': 16616, 'sha256': '4c75bd847e3b62563d430bad6a3342217bb4ef2fb93c8017675d23ae34a701c3'}, 'docs/HIA_INSTALLED_RELEASE_LEDGER_HELPER_V1.md': {'source_commit': 'ce8a38df1f242d2edd655f60a881c7651f010faf', 'bytes': 8419, 'sha256': '0a12d26d6a057bf57e5157eeea55324879bd6fef7cb65e8752bbf5aa5fc59ccd'}, 'docs/HIA_WORKER_RELEASE_SUBJECT_V1.md': {'source_commit': '33c3a026adbe7e2c163dce1897e73e898da5aade', 'bytes': 8004, 'sha256': 'cf2229a4dbb3dbfd61b2cf04d30c405cffe9bec368e2c1c5d98eac075a82caf1'}, 'tests/test_hia_worker_release_subject.py': {'source_commit': '33c3a026adbe7e2c163dce1897e73e898da5aade', 'bytes': 12073, 'sha256': '5d7fa8c64d8df7ec0a92f055a13491986a50f3d072cfc9ffb6ed1a47e258ad77'}, 'tools/hia_worker_release_subject.py': {'source_commit': '33c3a026adbe7e2c163dce1897e73e898da5aade', 'bytes': 23811, 'sha256': '7421919e2a4871bc57730504b85ad299d33b9e7a715817c20be53f7fa86d77f9'}, 'tools/bind_hia_installed_worker_provider.py': {'source_commit': '33c3a026adbe7e2c163dce1897e73e898da5aade', 'bytes': 10099, 'sha256': 'cb0b3f436ff662ac57b6092cb8d61bfbd2a409f6daca0b9ece8c089750e4f679'}, 'tools/generate_hia_mcp_service_session.py': {'source_commit': '4af1a0814eb171ef727da438334d8d85398ec84d', 'bytes': 16529, 'sha256': '4af750078b5f16b74a5c315d714d84f6ced3d10230bb4426f2cf1c0599793152'}, 'examples/hia_bootstrap/mcp_service_session.hepta': {'source_commit': '4af1a0814eb171ef727da438334d8d85398ec84d', 'bytes': 292078, 'sha256': 'a31ca829a21549674b1af25c12a77bfa2bb1470b564f5ff46a14152deae469af'}, 'examples/hia_bootstrap/mcp_http_session_policy.hepta': {'source_commit': '4af1a0814eb171ef727da438334d8d85398ec84d', 'bytes': 319433, 'sha256': '71e7511a57a920a4458293139ae5d0aff0c1403b10f22a92c44a851eba6d6aa6'}, 'tools/qualify_hia_mcp_whole_wire_admission.py': {'source_commit': '4af1a0814eb171ef727da438334d8d85398ec84d', 'bytes': 24507, 'sha256': 'e3edb3c43add01c32090285112b7b41d6aebdeb817f8abbbf4713c5887f9a34d'}, 'tools/build_hia_mcp_service_session_candidate.py': {'source_commit': '4af1a0814eb171ef727da438334d8d85398ec84d', 'bytes': 16199, 'sha256': '1c00d42005b5694deded4a4c9d19036b08111499a63e5d8735c5e406668dc4cd'}}
QUALIFICATION = {
    'physical_capture_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_qualified': False,
    'cold_qualified': False,
    'installed_worker_qualified': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()


def require(value, message):
    if not value:
        raise ValueError('unified native source successor: ' + message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate source relation field')
        result[key] = value
    return result


def template(raw):
    value, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$',
                           b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete relation binding required')
    return value


def declared(name):
    values = [node.value for node in ast.parse(EXECUTED_SOURCE).body
              if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name
                      for target in node.targets)]
    require(len(values) == 1, 'one complete source declaration required: ' + name)
    return ast.literal_eval(values[0])


def parent(module, read):
    path = Path(module.__file__).resolve(strict=True)
    name = path.relative_to(ROOT).as_posix()
    require(name in PARENTS and path == ROOT / name,
            'undeclared complete retained reader')
    raw = read(name)
    require(pin(raw) == PARENTS[name], 'complete retained reader differs: ' + name)
    retained.loaded_functions(module, raw)
    return raw


def predecessor(raw, name, selected):
    require(name in RELATIONS, 'undeclared predecessor input')
    row = selected['source_relations'][name]
    before = splice.project(raw, row, reverse=True)
    require(splice.project(before, row, reverse=False) == raw,
            'complete source forward replay differs: ' + name)
    return before


def catalog_predecessor(raw, *, cold, selected):
    name, key = (COLD, 'files') if cold else (AUTHORITY, 'paths')
    before = predecessor(raw, name, selected)
    require(pin(before) == BASE_ENDPOINTS[name],
            'complete retained 1888 catalog differs')
    original = json.loads(before, object_pairs_hook=unique)
    current = json.loads(raw, object_pairs_hook=unique)
    expected = dict(original, **{key: sorted([*original[key], NATIVE_ADDITION])})
    require(len(original[key]) == 1888 - int(cold)
            and NATIVE_ADDITION not in original[key]
            and current == expected and canonical(current) == raw
            and len(current[key]) == len(set(current[key])) == 1889 - int(cold)
            and all(not path.endswith(('.py', '.rs', '.elf', '.flat'))
                    for path in current[key])
            and (CONTRACT in current[key]) == (not cold),
            'native domain changes more than the one declared HIA addition')
    require(set(NATIVE_CHANGES) <= set(original[key]),
            'changed wire bodies must already be retained native inputs')
    return before


def _registration_membership(before, current, names, *, manifest_annotation=b''):
    from tools import hia_scalar_workspace_native_prepare as previous
    old_manifest, old_contract = (before[name] for name in REGISTRATIONS)
    manifest, contract = (current[name] for name in REGISTRATIONS)
    additions = {('include ' + name + '\n').encode() for name in names}
    lines = manifest.splitlines(keepends=True)
    retained_lines = b''.join(line for line in lines if line not in additions)
    if manifest_annotation:
        require(type(manifest_annotation) is bytes
                and retained_lines.count(manifest_annotation) == 1,
                'complete retained constructor annotation differs')
        retained_lines = retained_lines.replace(manifest_annotation, b'', 1)
    require(all(lines.count(line) == 1 for line in additions)
            and retained_lines == old_manifest,
            'manifest changes more than the exact named additions')
    old_names, now_names = previous._source_files(old_contract), previous._source_files(contract)
    require(all(now_names.count(name) == 1 and name not in old_names for name in names)
            and tuple(name for name in now_names if name not in names) == old_names,
            'construction declaration changes its retained source sequence')
    tree, original = ast.parse(contract), ast.parse(old_contract)
    declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'SOURCE_FILES'
                for target in node.targets)]
    require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
            'one complete construction source tuple required')
    declarations[0].elts = [node for node in declarations[0].elts
        if not (isinstance(node, ast.Constant) and node.value in names)]
    require(ast.dump(tree, include_attributes=False) ==
            ast.dump(original, include_attributes=False),
            'complete construction registration AST inverse differs')


def check_registration(selected, read):
    current = {name: read(name) for name in REGISTRATIONS}
    before = {name: predecessor(raw, name, selected)
              for name, raw in current.items()}
    _registration_membership(before, current, SUPPORT_SOURCES)


def constructor_registration_predecessor(raw, name, selected):
    """The retained A8/A9 -> acc84 comparison removes only the A7 support block."""
    require(name in REGISTRATIONS, 'undeclared constructor registration')
    row = selected['constructor_registration_relations'][name]
    require(pin(raw) == CONSTRUCTOR_REGISTRATION_ENDPOINTS[name]['after'],
            'complete A8/A9 registration differs')
    result = splice.project(raw, row, reverse=True)
    require(pin(result) == CONSTRUCTOR_REGISTRATION_ENDPOINTS[name]['before']
            and splice.project(result, row, reverse=False) == raw,
            'complete retained constructor registration inverse differs')
    return result


def enum_input(raw, name, selected):
    before = predecessor(raw, name, selected) if name in RELATIONS else raw
    return (constructor_registration_predecessor(before, name, selected)
            if name in REGISTRATIONS else before)


def relation(read):
    require(read(SELF) == EXECUTED_SOURCE and
            (ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing source selector differs')
    retained.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    require(PROFILE_PIN is not None and PROFILE_PIN == declared('PROFILE_PIN'),
            'source relation is unbound or its declaration changed')
    for name in ('SUPPORT_SOURCES', 'PARENTS', 'BASE_ENDPOINTS',
                 'CONSTRUCTOR_REGISTRATION_NAMES',
                 'CONSTRUCTOR_REGISTRATION_ENDPOINTS', 'CONTRIBUTIONS', 'QUALIFICATION'):
        require(globals()[name] == declared(name),
                'executing complete source declaration changed: ' + name)
    require(SUPPORT_SOURCES and len(SUPPORT_SOURCES) == len(set(SUPPORT_SOURCES))
            and NATIVE_ADDITION in SUPPORT_SOURCES
            and not set(SUPPORT_SOURCES).intersection(RELATIONS),
            'new support registration domain differs')
    parent(retained, read)
    parent(splice, read)
    parent(enum_source, read)
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, 'complete current source relation differs')
    value = json.loads(raw, object_pairs_hook=unique)
    require(canonical(value) == raw and set(value) == {
        'schema', 'scope', 'source_base', 'native_addition', 'native_changes',
        'source_relations', 'constructor_registration_relations',
        'support', 'parents', 'contributions', 'reader_template', 'qualification'},
        'complete relation fields differ')
    require(value['schema'] == SCHEMA and value['scope'] == SCOPE
            and value['source_base'] == {'head': BASE_HEAD, 'tree': BASE_TREE}
            and value['native_addition'] == NATIVE_ADDITION
            and value['native_changes'] == list(NATIVE_CHANGES)
            and set(value['source_relations']) == set(RELATIONS)
            and set(value['constructor_registration_relations']) == set(REGISTRATIONS)
            and set(value['support']) == set(SUPPORT_SOURCES) - {SELF, PROFILE}
            and value['parents'] == PARENTS
            and value['contributions'] == CONTRIBUTIONS
            and value['reader_template'] == pin(template(EXECUTED_SOURCE))
            and value['qualification'] == QUALIFICATION
            and all(flag is False for flag in value['qualification'].values()),
            'relation changes the closed source or qualification domain')
    for name, expected in PARENTS.items():
        require(pin(read(name)) == expected, 'complete retained source differs: ' + name)
    for name, expected in value['support'].items():
        require(pin(read(name)) == expected, 'complete current support differs: ' + name)
    for name, row in value['source_relations'].items():
        require(set(row) == {'path', 'before', 'after', 'edits'} and row['path'] == name
                and row['before'] == BASE_ENDPOINTS[name],
                'complete relation endpoint or fields differ')
        predecessor(read(name), name, value)
    for name, item in CONTRIBUTIONS.items():
        require(set(item) == {'source_commit', 'bytes', 'sha256'}
                and len(item['source_commit']) == 40
                and pin(read(name)) == {key: item[key] for key in ('bytes', 'sha256')},
                'complete frozen contribution differs: ' + name)
    for name in (AUTHORITY, COLD):
        catalog_predecessor(read(name), cold=name == COLD, selected=value)
    check_registration(value, read)
    a8 = {name: predecessor(read(name), name, value) for name in REGISTRATIONS}
    acc84 = {}
    for name, row in value['constructor_registration_relations'].items():
        require(set(row) == {'path', 'before', 'after', 'edits'} and row['path'] == name
                and {key: row[key] for key in ('before', 'after')} ==
                    CONSTRUCTOR_REGISTRATION_ENDPOINTS[name],
                'complete constructor registration relation differs')
        acc84[name] = constructor_registration_predecessor(a8[name], name, value)
    _registration_membership(acc84, a8, CONSTRUCTOR_REGISTRATION_NAMES,
        manifest_annotation=b'# Complete current constructor source relations and bounded component evidence.\n')
    return value


class PreviousInputs:
    """Current captured bytes -> explicitly named acc84 comparison data."""
    def __init__(self, capture, selected):
        self.capture, self.selected = capture, selected

    def take(self, name):
        return enum_input(self.capture.take(name), name, self.selected)

    def verify(self):
        self.capture.verify()


def current_observation():
    from tools import hia_native_package_cli_history as custody
    from tools import build_hia_json_preflight as preflight
    capture = custody._Capture(ROOT)
    selected = relation(capture.take)
    authority = json.loads(capture.take(AUTHORITY), object_pairs_hook=unique)['paths']
    cold = json.loads(capture.take(COLD), object_pairs_hook=unique)['files']
    require(len(authority) == 1889 and len(cold) == 1888
            and set(authority) == set(cold) | {CONTRACT},
            'complete current source domains differ')
    capture.take(CONTRACT)
    try:
        observed = preflight.current_sources()
    except ValueError as error:
        require(str(error) == 'release source contract differs from the current source closure',
                'current native contract failed for another reason: ' + str(error))
        status, refusal = 'HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT', str(error)
    else:
        require(set(observed) == set(authority),
                'current native contract admitted another source domain')
        status, refusal = 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED', None
    capture.verify()
    return {'schema': SCHEMA + '.current-observation', 'source_count': 1889,
            'cold_source_count': 1888, 'contract_status': status,
            'contract_refusal': refusal, 'relation': {'path': PROFILE, **PROFILE_PIN},
            'physical_source_count': len(capture.files),
            'qualification': dict(QUALIFICATION)}
