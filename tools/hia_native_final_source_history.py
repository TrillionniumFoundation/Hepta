"""Complete final source endpoints over the unchanged 1934-source history."""
from __future__ import annotations
import json
from pathlib import Path
from tools import hia_native_final_source_profile as current
from tools import hia_public_typed_source_history as previous
ROOT=Path(__file__).resolve().parents[1]
SELF='tools/hia_native_final_source_history.py'
AUTHOR='tools/generate_hia_native_final_source_history.py'
PROFILE='tests/fixtures/hia_native_final_source_history_v1.json'
PROFILE_PIN = None
SCHEMA='hepta.hia.native-final-source-history.v1'
BASE_COMMIT='6ee48bde2eb3a83bd614878b5686a97800568e22'
PREVIOUS_PIN=(9222,'b412f1ac2df57ef4de35d973a0833c74fc88671f4780f7175c933fcfb1c41313')
OWNER,WORKER_PATHS=previous.OWNER,previous.WORKER_PATHS
GATE_ALIAS,GATE_PRODUCT=previous.GATE_ALIAS,previous.GATE_PRODUCT
RELATION_PATHS=previous.RELATION_PATHS
EXECUTED_SOURCE=Path(__file__).read_bytes()
require,pin,service=current.require,current.pin,current.SERVICE
canonical,mapping_pin,splices=previous.canonical,previous.mapping_pin,previous.splices

def checked_previous():
    current.checked_previous()
    require((ROOT/SELF).read_bytes()==EXECUTED_SOURCE,'executing final history reader differs')
    require(pin(Path(previous.__file__).read_bytes())==PREVIOUS_PIN,'complete prior public history reader differs')
    previous.checked_previous()

def checked_relation(value):
    checked_previous()
    require(type(value)is dict and set(value)=={
        'schema','base_commit','native_source_profile','source_count','parent_source_count',
        'source_authority','parent_authority','cold_catalog','native_additions','native_deletions',
        'relations','physical_capture_rewritten','native_execution_claimed',
        'whole_cold_qualified','whole_native_delivery_qualified'}
        and value['schema']==SCHEMA and value['base_commit']==BASE_COMMIT
        and value['native_source_profile']==current.PROFILE
        and value['source_count']==current.SOURCE_COUNT and value['parent_source_count']==1934
        and value['source_authority']==dict(zip(('bytes','sha256'),current.AUTHORITY_PIN))
        and value['parent_authority']==dict(zip(('bytes','sha256'),previous.current.AUTHORITY_PIN))
        and value['cold_catalog']==dict(zip(('bytes','sha256'),current.COLD_PIN))
        and value['native_additions']==list(current.ADDITIONS)
        and value['native_deletions']==list(current.RETIRED)
        and set(value['relations'])==set(RELATION_PATHS)
        and all(value[k] is False for k in ('physical_capture_rewritten','native_execution_claimed',
                  'whole_cold_qualified','whole_native_delivery_qualified')),
        'final history changed its complete pending source scope')
    parent=previous.load_relation()
    for name in RELATION_PATHS:
        row=value['relations'][name]
        require(row['path']==name and row['before']==parent['relations'][name]['after'],
                'complete actual 1934-source endpoint differs: '+name)
    return value

def load_relation():
    raw=(ROOT/PROFILE).read_bytes()
    require(PROFILE_PIN is not None and mapping_pin(raw)==PROFILE_PIN,
            'complete final source history is missing or pending')
    value=json.loads(raw)
    require(canonical(value)==raw,'complete final source history is noncanonical')
    return checked_relation(value)

def predecessor(name,raw,*,relation=None):
    relation=load_relation() if relation is None else relation
    require(name in RELATION_PATHS,'registered complete final source relation required')
    row=relation['relations'][name]
    old=splices.project(raw,row,reverse=True)
    require(splices.project(old,row,reverse=False)==raw,'complete final source replay differs: '+name)
    return old

def worker_predecessor(role,raw,*,relation=None):
    require(role in WORKER_PATHS,'registered final Worker role required')
    relation=load_relation() if relation is None else relation
    old=predecessor(WORKER_PATHS[role],raw,relation=relation)
    require(previous.worker_current(role,old)==old,'complete prior public Worker endpoint differs')
    previous.worker_predecessor(role,old)
    if role=='record':
        value=json.loads(raw)
        require(canonical(value)==raw and value['table_path']==WORKER_PATHS['table']
                and value['source_path']==WORKER_PATHS['policy'],'complete final Worker record shape differs')
        authority=value['sources']['native_source_authority']
        selected=current.canonical({'schema':authority['schema'],'paths':authority['paths']})
        current.inverse_authority(selected)
        from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES
        expected=[n for n in authority['paths'] if Path(n).suffix in SOURCE_SUFFIXES]
        require(value['sources']['runtime_files']==expected,'final Worker runtime domain differs')
        table,policy=(relation['relations'][WORKER_PATHS[k]]['after'] for k in ('table','policy'))
        require({'bytes':value['table_bytes'],'sha256':value['table_sha256']}==table
                and value['source_sha256']==policy['sha256'],'final record omits complete table/policy pins')
    return old

def worker_current(role,raw,*,relation=None):
    relation=load_relation() if relation is None else relation
    row=relation['relations'][WORKER_PATHS[role]]
    if mapping_pin(raw)==row['after']:
        worker_predecessor(role,raw,relation=relation)
        return raw
    result=splices.project(raw,row,reverse=False)
    require(worker_predecessor(role,result,relation=relation)==raw,'complete Worker inverse differs')
    return result

def owner_public_predecessor(raw,*,relation=None):
    old=predecessor(OWNER,raw,relation=relation)
    previous.owner_typed_predecessor(old)
    from tools import generate_hia_native_distribution_entry as entry
    before=entry._common_helpers(old.decode()).encode()
    after=entry._common_helpers(raw.decode()).encode()
    require(before==after and pin(after)==previous.frontend.HELPERS_PIN,
            'final owner changed inherited complete frontend helpers')
    return old

def owner_original_predecessor(raw,*,relation=None):
    return previous.owner_original_predecessor(owner_public_predecessor(raw,relation=relation))

def validate_current(read=None,*,relation=None):
    read=(lambda name:(ROOT/name).read_bytes()) if read is None else read
    relation=load_relation() if relation is None else checked_relation(relation)
    result={}
    for role,name in WORKER_PATHS.items():
        raw=read(name);old=worker_predecessor(role,raw,relation=relation)
        result[name]={'before':mapping_pin(old),'after':mapping_pin(raw)}
    raw=read(OWNER);old=owner_public_predecessor(raw,relation=relation)
    result[OWNER]={'before':mapping_pin(old),'after':mapping_pin(raw)}
    alias,product=read(GATE_ALIAS),read(GATE_PRODUCT)
    require(alias==product,'complete final cold gate alias differs from product')
    paths=json.loads(read(current.AUTHORITY))['paths']
    cold=json.loads(read(current.COLD_FILES))['files']
    require(GATE_ALIAS not in paths and GATE_ALIAS not in cold
            and GATE_PRODUCT in paths and GATE_PRODUCT in cold,'cold gate alias domain differs')
    for name,raw in ((GATE_ALIAS,alias),(GATE_PRODUCT,product)):
        old=predecessor(name,raw,relation=relation)
        previous.predecessor(name,old)
        result[name]={'before':mapping_pin(old),'after':mapping_pin(raw),'complete_gate_alias_equal':True}
    return result
