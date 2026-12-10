"""Bind Store admission to its complete 521-node original release graph.

This host author retains all six publications. Installed HIA execution does not
import it. Component observations do not qualify the whole cold or installed set.
"""
from __future__ import annotations
import argparse,copy,json,struct
from hashlib import sha256
from pathlib import Path
from tools import generate_hia_service_store_admission as admission
from tools.hia_native_toolchain_binding import parse_graph,encode_graph

ROOT=Path(__file__).resolve().parents[1]
METADATA='docs/HIA_NATIVE_SERVICE_SLOT_LEASE_RELEASE_BUILD.json'
RECIPE='examples/hia_bootstrap/release_stage_service_slot_lease.hiastd'
PROFILE='tests/fixtures/hia_service_store_release_predecessor.json'
PROFILE_PIN={'bytes':160798,'sha256':'88e677562ede9b5099c67b7df7b186dfafb21817c53f9de06b1b4cd930fab090'}
OLD_PINS={METADATA:{'bytes':45106,'sha256':'508978445d7bb7592c6ea6bcb0f0f07b13dd18fd4824ed7e3a3a3f330cc33fbe'},
          RECIPE:{'bytes':42168,'sha256':'eae445faeb4601228021cd93a63dee698c5860a55aaf3ba00d07aa6fe525b9df'}}
PRODUCT='hia-service-slot-lease-store-unique'

def pin(raw):
    if type(raw) is not bytes:raise ValueError('complete immutable source bytes required')
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def need(ok,message):
    if not ok:raise ValueError(message)

def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode('ascii')

def profile(root=ROOT):
    raw=(Path(root)/PROFILE).read_bytes()
    need(pin(raw)==PROFILE_PIN,'complete Store release predecessor fixture differs')
    record=json.loads(raw)
    need(record['schema']=='hepta.hia.store-admission-release-predecessor.v1'
         and record['native_source_count']==1878 and record['whole_cold_qualified'] is False,
         'Store release predecessor scope differs')
    need(set(record['predecessor'])==set(OLD_PINS),'Store release predecessor domain differs')
    for path,expected in OLD_PINS.items():
        row=record['predecessor'][path]
        value=row['utf8'].encode('ascii') if path==METADATA else bytes.fromhex(row['hex'])
        need(pin(value)==expected=={k:row[k] for k in ('bytes','sha256')},'complete Store predecessor differs: '+path)
    for name,row in record['actual_records'].items():
        need(pin(encoded(row['record']))=={k:row[k] for k in ('bytes','sha256')},'complete actual observation differs: '+name)
        need(row['record']['passed'] is True and row['record']['whole_cold_qualified'] is False,
             'actual observation qualification scope differs: '+name)
    build=record['actual_records']['build']['record'];wrapper=record['actual_records']['wrapper']['record']
    controls=record['actual_records']['controls']['record']
    need(len(build['compile_calls'])==8 and build['compiler_timeout_seconds']==120
         and build['native_source_count']==1878
         and build['all_source_bytes_and_nine_identity_fields_unchanged'] is True
         and build['seed_bytes_and_nine_identity_fields_unchanged'] is True,
         'actual complete Store compile custody differs')
    need(len(wrapper['native_calls'])==6,'actual Store wrapper build domain differs')
    need(controls['tests']==13 and controls['observation_count']==1210
         and controls['errors']==controls['failures']==controls['skips']==0
         and controls['all_source_and_image_bytes_and_nine_identity_fields_unchanged'] is True,
         'actual Store semantic controls differ')
    for label in ('old','new'):
        need(wrapper['products'][label]['product']==build['products'][label]['executable'],
             'native wrapper and direct HIA products disagree')
    for name,row in record['observed_terminal_jobs'].items():
        need(row['exit.json']['record']['exit_code']==0,'actual terminal failed: '+name)
    return record

def originals(root=ROOT):
    record=profile(root)
    return {METADATA:record['predecessor'][METADATA]['utf8'].encode('ascii'),
            RECIPE:bytes.fromhex(record['predecessor'][RECIPE]['hex'])}

def product_prefix(prefix,body_bytes):
    result=bytearray(prefix);total=len(prefix)+body_bytes
    struct.pack_into('<Q',result,96,total);struct.pack_into('<Q',result,104,total)
    struct.pack_into('<i',result,176+admission.HOLE,len(prefix)-176-admission.HOLE-4)
    return bytes(result)

def context(root=ROOT):
    record=profile(root);old=originals(root);sources=admission.generated(root)
    need({name:pin(raw) for name,raw in sources.items()}==record['current_sources'],
         'complete actual Store successor sources differ')
    source_fixture=admission.fixture(root)
    before_carrier=admission.original_text(source_fixture[admission.ADAPTER])
    after_carrier,_=admission.assembled_text(sources[admission.ADAPTER])
    old_prefix=admission.original_prefix(source_fixture[admission.PACKER],before_carrier)
    new_prefix=old_prefix[:176]+after_carrier;old_metadata=json.loads(old[METADATA])
    build=record['actual_records']['build']['record'];wrapper=record['actual_records']['wrapper']['record']
    old_product=next(row for row in old_metadata['products'] if row['name']==PRODUCT)
    need(old_product['body']==build['products']['old']['transport']
         and old_product['packer_flat']==build['products']['old']['packer']
         and old_product['native_packer']==wrapper['products']['old']['native_packer']
         and old_product['product']==build['products']['old']['executable']
         and bytes.fromhex(old_product['layout']['prefix_hex'])==product_prefix(old_prefix,old_product['body']['bytes']),
         'historical Store declaration differs from actual old native products')
    for name,raw in source_fixture.items():
        need(pin(raw)==old_metadata['source_files'][name],'historical Store source declaration differs')
    need(pin(admission.source_predecessor(sources[admission.SOURCE]))==old_metadata['source_files'][admission.SOURCE],
         'retained complete original Store owner differs')
    return record,old,sources,old_metadata,old_prefix,new_prefix

def _metadata(ctx):
    record,old,sources,before,old_prefix,new_prefix=ctx;after=copy.deepcopy(before)
    build=record['actual_records']['build']['record'];wrapper=record['actual_records']['wrapper']['record']
    for name,raw in sources.items():after['source_files'][name]=pin(raw)
    after['compiled'][admission.SOURCE]=build['products']['new']['transport']
    after['compiled'][admission.PACKER]=build['products']['new']['packer']
    old_product=next(row for row in before['products'] if row['name']==PRODUCT)
    new_product=next(row for row in after['products'] if row['name']==PRODUCT)
    new_product.update({'body':build['products']['new']['transport'],
                        'packer_flat':build['products']['new']['packer'],
                        'native_packer':wrapper['products']['new']['native_packer'],
                        'product':build['products']['new']['executable']})
    new_product['layout']['prefix_hex']=product_prefix(new_prefix,new_product['body']['bytes']).hex()
    new_product['layout']['body_offset']=len(new_prefix)
    need(new_product['layout']['call_hole']==old_product['layout']['call_hole']==176+admission.HOLE,
         'original Store single patch hole differs')
    after['store_admission_successor']={
      'schema':'hepta.hia.store-admission-release-binding.v1','historical_declarations':OLD_PINS,
      'complete_predecessor_fixture':{'path':PROFILE,**PROFILE_PIN},
      'changed_native_source_paths':sorted(sources),
      'unchanged_product_names':[row['name'] for row in before['products'] if row['name']!=PRODUCT],
      'actual_component_records':{name:{k:row[k] for k in ('bytes','sha256')}
                                  for name,row in record['actual_records'].items()},
      'actual_native_compile_calls':10,'actual_native_packer_process_calls':4,
      'actual_semantic_methods':13,'actual_semantic_observations':1210,
      'native_source_paths_added':[],'native_source_paths_deleted':[],
      'original_native_limits_changed':False,'original_syscall_deadline_bytes_unchanged':True,
      'complete_521_node_predecessor_inverse':True,'publication_count':6,
      'component_controls_passed':True,'whole_release_qualified':False,
      'whole_cold_qualified':False,'whole_installed_qualified':False}
    for a,b in zip(before['products'],after['products'],strict=True):
        if a['name']!=PRODUCT:need(a==b,'unrelated native service product changed')
    return encoded(after)

def _graph(ctx,metadata):
    record,old,sources,before,old_prefix,new_prefix=ctx;after=json.loads(metadata)
    old_product=next(row for row in before['products'] if row['name']==PRODUCT)
    new_product=next(row for row in after['products'] if row['name']==PRODUCT)
    published,nodes=parse_graph(old[RECIPE])
    need(published==6 and len(nodes)==521,'original Store graph domain differs')
    result=list(nodes)
    replacements=(
      (229,156,232,158,before['source_files'][admission.PACKER],after['source_files'][admission.PACKER]),
      (235,160,238,162,before['compiled'][admission.PACKER],after['compiled'][admission.PACKER]),
      (241,164,244,166,before['source_files'][admission.SOURCE],after['source_files'][admission.SOURCE]),
      (247,168,250,170,before['compiled'][admission.SOURCE],after['compiled'][admission.SOURCE]),
      (287,196,290,198,pin(old[METADATA]),pin(metadata)),
      (311,214,314,216,before['source_files'][admission.ADAPTER],after['source_files'][admission.ADAPTER]),
      (429,296,431,297,old_product['native_packer'],new_product['native_packer']),
      (436,301,439,303,old_product['product'],new_product['product']))
    changed=set()
    for hash_index,hash_handle,size_index,size_handle,a,b in replacements:
        need(nodes[hash_index]==(12,hash_handle,(),bytes.fromhex(a['sha256']))
             and nodes[size_index]==(12,size_handle,(),struct.pack('<Q',a['bytes'])),
             'exact historical Store literal differs')
        result[hash_index]=(12,hash_handle,(),bytes.fromhex(b['sha256']))
        result[size_index]=(12,size_handle,(),struct.pack('<Q',b['bytes']))
        changed.update((hash_index,size_index))
    need(nodes[441]==(15,304,(299,0,len(old_prefix)),b'')
         and nodes[442]==(12,305,(),product_prefix(old_prefix,old_product['body']['bytes']))
         and nodes[443]==(8,0,(304,305),b'')
         and nodes[444]==(15,306,(299,len(old_prefix),old_product['body']['bytes']),b'')
         and nodes[445]==(8,0,(306,33),b'') and nodes[446]==(7,0,(299,301),PRODUCT.encode()),
         'complete original Store construction and publication operations differ')
    result[441]=(15,304,(299,0,len(new_prefix)),b'')
    result[442]=(12,305,(),product_prefix(new_prefix,new_product['body']['bytes']))
    result[444]=(15,306,(299,len(new_prefix),new_product['body']['bytes']),b'')
    changed.update((441,442,444))
    need(len(changed)==19 and all(a==b for i,(a,b) in enumerate(zip(nodes,result,strict=True)) if i not in changed),
         'unrelated Store graph operation changed')
    need([n for n in nodes if n[0]==7]==[n for n in result if n[0]==7],
         'original six Store publications changed')
    raw=encode_graph(published,result)
    need(len(raw)<1048576 and len(result)==521 and max(n[1] for n in result)<=2048,
         'original Store graph native bounds exceeded')
    return raw

def outputs(root=ROOT):
    ctx=context(root);metadata=_metadata(ctx)
    return {METADATA:metadata,RECIPE:_graph(ctx,metadata)}

def metadata_forward(root=ROOT):return outputs(root)[METADATA]
def graph_forward(root=ROOT):return outputs(root)[RECIPE]

def predecessor(path,raw,root=ROOT):
    """Recover one complete original native file, after exact successor replay."""
    ctx=context(root);record,old,sources,before,old_prefix,new_prefix=ctx
    originals_by_path={**old,**admission.fixture(root),
                       admission.SOURCE:admission.source_predecessor(sources[admission.SOURCE])}
    need(path in originals_by_path,'unregistered Store predecessor path')
    old_raw=originals_by_path[path]
    if raw==old_raw:return old_raw
    expected=sources.get(path)
    if path in (METADATA,RECIPE):
        metadata=_metadata(ctx);expected=metadata if path==METADATA else _graph(ctx,metadata)
    need(raw==expected,'complete Store successor endpoint differs: '+path)
    return old_raw

def generated(root=ROOT):
    root=Path(root);result=outputs(root);old=originals(root)
    for name,raw in result.items():
        need((root/name).read_bytes() in (old[name],raw),'unrelated Store release endpoint: '+name)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args();rows=[]
    for name,raw in generated().items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('Store release endpoint differs: '+name)
        if not args.check and changed:path.write_bytes(raw);path.chmod(0o644)
        rows.append({'path':name,**pin(raw),'changed':changed})
    print(json.dumps({'outputs':rows,'original_operations':521,'changed_operations':19,
                     'original_publications':6,'complete_predecessor_inverse':True,
                     'native_paths_added':[],'native_paths_deleted':[],
                     'whole_cold_qualified':False},sort_keys=True))

if __name__=='__main__':main()
