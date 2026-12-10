"""Exact complete source relations for the public/typed native derivation.

Only independently bound full byte endpoints are admitted. Historical Worker
and release-owner readers receive their complete recovered predecessor bytes.
Actual current source files and descriptor capture rows are never substituted.
"""
from __future__ import annotations
import json
from pathlib import Path

from tools import hia_public_typed_source_profile as current
from tools import hia_typed_current_source_derivation as previous
from tools import hia_audit_package_successor as splices
from tools import author_hia_typed_native_distribution_frontend as frontend

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_public_typed_source_history.py'
AUTHOR = 'tools/generate_hia_public_typed_source_history.py'
PROFILE = 'tests/fixtures/hia_public_typed_source_history_v2.json'
PROFILE_PIN = {'bytes': 25862, 'sha256': '8886d438450f457ae310982032262e909236ce7501283120514f5f289ac43158'}
SCHEMA = 'hepta.hia.public-typed-source-history.v1'
BASE_COMMIT = '4bc562c3cea636eb44160bc6ba2e401bd86b7954'
OWNER = frontend.OWNER
WORKER_PATHS = previous.WORKER_PATHS
GATE_ALIAS = 'examples/hia_bootstrap/cold_report_admit.hepta'
GATE_PRODUCT = 'examples/hia_bootstrap/source_release_cold_admit.hepta'
PARENT_GATE_PIN = (366535, 'c73c19f7673d1ca42b3dd504a67090f4c9ccfb5436bc930984a3c3cde0c93eb3')
RELATION_PATHS = tuple(sorted((*WORKER_PATHS.values(), OWNER, GATE_ALIAS, GATE_PRODUCT)))
PREVIOUS_PIN = (14366, 'a9926869b36808810f2c10bd75e164735a9e04359794c8635ce555a4feaf21e8')
FRONTEND_PIN = (7162, 'a97addeaceefcb7e33049bf9e0d84719b9bc41c2ba8598554024affa28a448cb')
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin = current.require, current.pin


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def mapping_pin(raw):
    return dict(zip(('bytes', 'sha256'), pin(raw)))


def checked_previous():
    current.checked_previous()
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'public/typed history reader differs from executing source')
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN
            and pin(Path(frontend.__file__).read_bytes()) == FRONTEND_PIN,
            'complete retained typed Worker or frontend reader differs')


def load_relation():
    checked_previous()
    raw = (ROOT / PROFILE).read_bytes()
    require(PROFILE_PIN is not None and mapping_pin(raw) == PROFILE_PIN,
            'complete public/typed source history profile differs or is pending')
    value = json.loads(raw)
    require(canonical(value) == raw and set(value) == {
        'schema', 'base_commit', 'native_source_profile', 'source_count',
        'parent_source_count', 'source_authority', 'parent_authority',
        'cold_catalog', 'native_additions', 'relations',
        'physical_capture_rewritten', 'native_execution_claimed',
        'whole_cold_qualified', 'whole_native_delivery_qualified'}
        and value['schema'] == SCHEMA and value['base_commit'] == BASE_COMMIT
        and value['native_source_profile'] == current.PROFILE
        and value['source_count'] == current.SOURCE_COUNT
        and value['parent_source_count'] == current.PARENT_SOURCE_COUNT
        and value['source_authority'] == dict(zip(('bytes', 'sha256'), current.AUTHORITY_PIN))
        and value['parent_authority'] == dict(zip(('bytes', 'sha256'), current.PARENT_AUTHORITY_PIN))
        and value['cold_catalog'] == dict(zip(('bytes', 'sha256'), current.COLD_PIN))
        and value['native_additions'] == list(current.ADDITIONS)
        and set(value['relations']) == set(RELATION_PATHS)
        and all(value[key] is False for key in ('physical_capture_rewritten',
            'native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified')),
        'public/typed source history changed its exact pending scope')
    old = previous.load_relation()['worker_records']
    for role, name in WORKER_PATHS.items():
        row = value['relations'][name]
        require(row['path'] == name and row['before'] == old[role]['after'],
                'complete retained typed Worker endpoint differs: ' + role)
    row = value['relations'][OWNER]
    require(row['path'] == OWNER and row['before'] ==
            dict(zip(('bytes', 'sha256'), frontend.OWNER_AFTER)),
            'complete retained typed release-owner endpoint differs')
    for name in (GATE_ALIAS, GATE_PRODUCT):
        require(value['relations'][name]['path'] == name
                and value['relations'][name]['before'] == dict(zip(('bytes', 'sha256'), PARENT_GATE_PIN)),
                'complete retained CP gate/alias endpoint differs')
    return value


def predecessor(name, raw, *, relation=None):
    relation = load_relation() if relation is None else relation
    require(name in RELATION_PATHS, 'registered public/typed complete relation required')
    row = relation['relations'][name]
    old = splices.project(raw, row, reverse=True)
    require(splices.project(old, row, reverse=False) == raw,
            'complete public/typed source relation forward replay differs: ' + name)
    return old


def worker_predecessor(role, raw, *, relation=None):
    require(role in WORKER_PATHS, 'registered public/typed Worker role required')
    relation = load_relation() if relation is None else relation
    name = WORKER_PATHS[role]
    old = predecessor(name, raw, relation=relation)
    require(previous.worker_current(role, old) == old,
            'full retained typed Worker endpoint differs from its original reader')
    previous.worker_predecessor(role, old)
    if role == 'record':
        value = json.loads(raw)
        require(canonical(value) == raw and value['table_path'] == WORKER_PATHS['table']
                and value['source_path'] == WORKER_PATHS['policy'],
                'complete current Worker record shape differs')
        authority = value['sources']['native_source_authority']
        selected = current.encoded({'schema': authority['schema'], 'paths': authority['paths']})
        current.inverse_authority(selected)
        from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES
        expected_runtime = [n for n in authority['paths'] if Path(n).suffix in SOURCE_SUFFIXES]
        require(value['sources']['runtime_files'] == expected_runtime,
                'current Worker runtime domain differs from its full native authority')
        table, policy = (relation['relations'][WORKER_PATHS[k]]['after'] for k in ('table', 'policy'))
        require({'bytes': value['table_bytes'], 'sha256': value['table_sha256']} == table
                and value['source_sha256'] == policy['sha256'],
                'current Worker record does not bind its complete table and policy')
    return old


def worker_current(role, raw, *, relation=None):
    relation = load_relation() if relation is None else relation
    row = relation['relations'][WORKER_PATHS[role]]
    if mapping_pin(raw) == row['after']:
        worker_predecessor(role, raw, relation=relation)
        return raw
    result = splices.project(raw, row, reverse=False)
    require(worker_predecessor(role, result, relation=relation) == raw,
            'complete public/typed Worker inverse differs')
    return result


def owner_typed_predecessor(raw, *, relation=None):
    old = predecessor(OWNER, raw, relation=relation)
    frontend.owner_predecessor(old)
    from tools import generate_hia_native_distribution_entry as entry
    before = entry._common_helpers(old.decode()).encode()
    after = entry._common_helpers(raw.decode()).encode()
    require(before == after and pin(after) == frontend.HELPERS_PIN,
            'public/typed release owner changed inherited frontend helpers')
    return old


def owner_original_predecessor(raw, *, relation=None):
    return frontend.owner_predecessor(owner_typed_predecessor(raw, relation=relation))


def validate_current(read=None):
    read = (lambda name: (ROOT / name).read_bytes()) if read is None else read
    relation = load_relation()
    result = {}
    for role, name in WORKER_PATHS.items():
        raw = read(name)
        old = worker_predecessor(role, raw, relation=relation)
        result[name] = {'before': mapping_pin(old), 'after': mapping_pin(raw)}
    raw = read(OWNER)
    result[OWNER] = {'before': mapping_pin(owner_typed_predecessor(raw, relation=relation)),
                     'after': mapping_pin(raw)}
    alias, product = read(GATE_ALIAS), read(GATE_PRODUCT)
    require(alias == product, 'complete public/typed cold gate alias differs from native product')
    paths = json.loads(read(current.AUTHORITY))['paths']
    cold = json.loads(read(current.COLD_FILES))['files']
    require(GATE_ALIAS not in paths and GATE_ALIAS not in cold
            and GATE_PRODUCT in paths and GATE_PRODUCT in cold,
            'non-authority cold gate alias changed its exact native domain relation')
    for name, raw in ((GATE_ALIAS, alias), (GATE_PRODUCT, product)):
        old = predecessor(name, raw, relation=relation)
        result[name] = {'before': mapping_pin(old), 'after': mapping_pin(raw),
                       'complete_gate_alias_equal': True}
    return result
