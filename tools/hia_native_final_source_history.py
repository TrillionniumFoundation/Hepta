"""Complete final source endpoints over the unchanged 1934-source history."""
from __future__ import annotations
import json
from copy import deepcopy
from hashlib import sha1
from pathlib import Path
from tools import hia_native_final_source_profile as current
from tools import hia_public_typed_source_history as previous
ROOT=Path(__file__).resolve().parents[1]
SELF='tools/hia_native_final_source_history.py'
AUTHOR='tools/generate_hia_native_final_source_history.py'
PROFILE='tests/fixtures/hia_native_final_source_history_v1.json'
PROFILE_PIN = {'bytes': 64835, 'sha256': 'a37be094551dfd6e76857eb5095179f1ff191f797bfbc2fc800e9260dfe9dedf'}
SCHEMA='hepta.hia.native-final-source-history.v1'
BASE_COMMIT='6ee48bde2eb3a83bd614878b5686a97800568e22'
PREVIOUS_PIN=(9222,'b412f1ac2df57ef4de35d973a0833c74fc88671f4780f7175c933fcfb1c41313')
OWNER=previous.OWNER
WORKER_PROTOCOL='03'
WORKER_PATHS={
    'record':'docs/HIA_WORKER_MANIFEST_DEFAULT_RECORDS.json',
    'table':'examples/hia_bootstrap/worker_manifest_default_tables.hiastd',
    'policy':'examples/hia_bootstrap/source_worker_manifest_default.hepta',
}
# Complete protocol 03 objects from the actual 6ee source tree.  The retired
# protocol 02 reader remains unchanged and is not an alias for this protocol.
WORKER_BASE={
    'record':(330186,'40070f1001303f1217cfb0555d8588dd3d5c55b96070af4d1edfdfe172367db0'),
    'table':(397213,'2b3235102de5aa923eba15ceca1e3c1e6df6646c363452e248802ca29808cd09'),
    'policy':(120142,'95f96ac68b692e368ac32628892d5b5244575bed76ac17d467fa4c89833662b7'),
}
WORKER_BLOBS={
    'record':'c95f06c96f3072e24ea59a356a8d96b6be98950e',
    'table':'42cd121cd1745cec37e5fea0cc28c7ace68a6be0',
    'policy':'4ecf2f2f2a030c91e5cfa42bdb64d6cd0ccc1db2',
}
GATE_ALIAS,GATE_PRODUCT=previous.GATE_ALIAS,previous.GATE_PRODUCT
RELATION_PATHS=(*WORKER_PATHS.values(),OWNER,GATE_ALIAS,GATE_PRODUCT)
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
        'relations','worker_protocol','worker_base','physical_capture_rewritten','native_execution_claimed',
        'whole_cold_qualified','whole_native_delivery_qualified'}
        and value['schema']==SCHEMA and value['base_commit']==BASE_COMMIT
        and value['native_source_profile']==current.PROFILE
        and value['source_count']==current.SOURCE_COUNT and value['parent_source_count']==1934
        and value['source_authority']==dict(zip(('bytes','sha256'),current.AUTHORITY_PIN))
        and value['parent_authority']==dict(zip(('bytes','sha256'),previous.current.AUTHORITY_PIN))
        and value['cold_catalog']==dict(zip(('bytes','sha256'),current.COLD_PIN))
        and value['native_additions']==list(current.ADDITIONS)
        and value['native_deletions']==list(current.RETIRED)
        and value['worker_protocol']==WORKER_PROTOCOL and value['worker_base']==worker_base_identity()
        and set(value['relations'])==set(RELATION_PATHS)
        and all(value[k] is False for k in ('physical_capture_rewritten','native_execution_claimed',
                  'whole_cold_qualified','whole_native_delivery_qualified')),
        'final history changed its complete pending source scope')
    parent=previous.load_relation()
    for name in RELATION_PATHS:
        row=value['relations'][name]
        role=next((role for role,path in WORKER_PATHS.items() if path==name),None)
        before=(dict(zip(('bytes','sha256'),WORKER_BASE[role])) if role is not None
                else parent['relations'][name]['after'])
        require(row['path']==name and row['before']==before,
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

def worker_base_identity():
    return {role:{'path':path,'git_mode':'100644','git_blob':WORKER_BLOBS[role],
                  **dict(zip(('bytes','sha256'),WORKER_BASE[role]))}
            for role,path in WORKER_PATHS.items()}

def checked_worker_base(role,raw):
    require(role in WORKER_PATHS and type(raw)is bytes and pin(raw)==WORKER_BASE[role],
            'complete original default Worker endpoint differs')
    require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==WORKER_BLOBS[role],
            'original default Worker Git blob differs')
    if role=='record':
        value=json.loads(raw)
        require(canonical(value)==raw and value['schema']=='hepta.hia.worker-manifest-records.v3'
                and value['request']=='HIAWMF03' and len(value['records'])==145
                and value['table_path']==WORKER_PATHS['table']
                and value['source_path']==WORKER_PATHS['policy']
                and (value['table_bytes'],value['table_sha256'])==WORKER_BASE['table']
                and value['source_sha256']==WORKER_BASE['policy'][1],
                'complete original protocol 03 record differs')
        authority=value['sources']['native_source_authority']
        old=previous.current.encoded({'schema':authority['schema'],'paths':authority['paths']})
        require(pin(old)==previous.current.AUTHORITY_PIN,'original default record authority differs')
        previous.current.inverse_authority(old)
    return raw

def checked_worker_record(raw,before,endpoints):
    """Five source bindings only; every other protocol 03 byte is inherited."""
    old=json.loads(checked_worker_base('record',before))
    value=json.loads(raw)
    require(canonical(value)==raw,'complete final default Worker record is noncanonical')
    authority=value['sources']['native_source_authority']
    selected=current.canonical({'schema':authority['schema'],'paths':authority['paths']})
    current.inverse_authority(selected)
    from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES
    expected=deepcopy(old)
    expected['sources']['native_source_authority']['paths']=authority['paths']
    expected['sources']['runtime_files']=[n for n in authority['paths'] if Path(n).suffix in SOURCE_SUFFIXES]
    expected['table_bytes']=endpoints['table']['bytes']
    expected['table_sha256']=endpoints['table']['sha256']
    expected['source_sha256']=endpoints['policy']['sha256']
    require(canonical(expected)==raw,
            'default Worker changed bytes outside the five complete source bindings')
    return raw

def worker_predecessor(role,raw,*,relation=None):
    require(role in WORKER_PATHS,'registered final Worker role required')
    relation=load_relation() if relation is None else relation
    old=predecessor(WORKER_PATHS[role],raw,relation=relation)
    checked_worker_base(role,old)
    if role=='record':
        endpoints={key:relation['relations'][path]['after'] for key,path in WORKER_PATHS.items()}
        checked_worker_record(raw,old,endpoints)
    return old

def worker_current(role,raw,*,relation=None):
    require(role in WORKER_PATHS,'registered final Worker role required')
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
