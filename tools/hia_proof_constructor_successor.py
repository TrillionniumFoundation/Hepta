"""Exact proof-DAG successor for the independently rebuilt current constructor.

Historical proof assertions and the old metadata are still executed. The new
metadata has separate construction and semantic scopes; no historical test
result is relabelled as a result for the successor facade.
"""
from __future__ import annotations
from hashlib import sha256
import json,struct
from pathlib import Path
from tools.hia_native_toolchain_binding import parse_graph,encode_graph

ROOT=Path(__file__).resolve().parents[1]
SELF='tools/hia_proof_constructor_successor.py'
METADATA='docs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json'
OLD_METADATA='docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json'
RECIPE='examples/hia_bootstrap/release_stage_proof.hiastd'
SOURCE_TABLE='examples/hia_bootstrap/release_stage_sources.tsv'
CONSTANTS = {'metadata': {'bytes': 83673, 'sha256': '4d3e017a8b920dea3f54d2c430cdb000d1d7fb6474fccf38c35d5c3627566730'}, 'old_metadata': {'bytes': 97135, 'sha256': '1125c22648288ff05e0a6e29af788c525f74a98fc1949c69cc996b6a79015e05'}, 'graph_before': {'bytes': 53715, 'sha256': '2e6f0b1e22fe3262535e769016515fc4d73da93463d69884abbeeba670d703af'}, 'graph_after': {'bytes': 54192, 'sha256': '4232256fd5350c7d717a8dd567c71b6ddcbf1dff580af1260a9f2ab267d1c1bc'}, 'table_before': {'bytes': 127223, 'sha256': 'cf2f4102190d7059288d3728cbd09bb06deb60ca891fb5ee78532483566f0a14'}, 'table_after': {'bytes': 127277, 'sha256': '78c6895fe8704167612fb3cf94518c1508ead81a30c8dab849f853a1c151fcde'}, 'resource_row': 'resource\t18\tdocs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json\n', 'capture_tag': 3544428844805081416, 'old_normalizer': {'bytes': 5980873, 'sha256': '84619bd15d8408f52c04519af11664cc4fa52cac352e7ad6680b6d50429123c6'}, 'old_facade': {'bytes': 16146940, 'sha256': '558c78e5578bc3b1be00a3591dc6b3f5988338e679d0593a496af9ce73a1f6b0'}, 'products': {'hia-native-call-proof': {'bytes': 3267251, 'sha256': 'a5440cfbc97727141c044f717626ff2f69b0b0a5e4435acee4809d34ba76c123'}, 'hia-native-scalar-proof': {'bytes': 3481995, 'sha256': '70723c58b11223654bfa000a31ad07c1688014e00e479148cb38bd221ee18a09'}, 'hia-nominal-constructor': {'bytes': 6308553, 'sha256': '6d9d48b0e72edd87829c490a852abd8702a551d3c69dd5d78ce67e533dcc0f6b'}, 'hia-rank-public-proof.bin': {'bytes': 16474620, 'sha256': '988d59aa320d08a0fa6c45cb7dcaacad0fcef2d9c17938889420b719dd1f8c40'}}}

def pin(raw):
    if type(raw) is not bytes:raise ValueError('complete immutable bytes required')
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def need(condition,message):
    if not condition:raise ValueError(message)

def metadata(read=None):
    read=read or (lambda path:(ROOT/path).read_bytes())
    raw=read(METADATA);need(pin(raw)==CONSTANTS['metadata'],'complete successor metadata differs')
    record=json.loads(raw)
    need(record['schema']=='hepta.hia.proof-constructor-successor.v1'
         and record['native_construction_passed'] is True
         and record['original_semantic_groups_status']=='historical-not-transferred'
         and record['successor_semantics_qualified'] is False
         and record['whole_native_release_qualified'] is False,'successor scope differs')
    old=read(OLD_METADATA);need(pin(old)==CONSTANTS['old_metadata'],'complete historical proof metadata differs')
    need(record['historical_declaration']=={'path':OLD_METADATA,**pin(old)},'historical metadata binding differs')
    observed=record['native_construction']
    encoded=(json.dumps(observed['report'],sort_keys=True,indent=2)+'\n').encode()
    need(pin(encoded)==observed['record'],'complete actual construction observation differs')
    build=observed['report']
    need(build['passed'] is True and build['native_call_count']==52
         and len(build['native_calls'])==52 and build['proof_modules_double_compile_identical'] is True
         and build['normalizer_rebuilt_from_current_source'] is True
         and build['original_u64_binding_checked'] is True
         and build['source_and_seed_unchanged'] is True
         and build['component_semantics_qualified'] is False
         and build['whole_native_release_qualified'] is False,'actual native construction scope differs')
    need(build['products']==record['current_products']==CONSTANTS['products'],'actual product identities differ')
    return raw,record

def constants():
    c=CONSTANTS
    return (
      (909,572,struct.pack('<Q',c['old_normalizer']['bytes']),struct.pack('<Q',c['products']['hia-nominal-constructor']['bytes'])),
      (912,574,bytes.fromhex(c['old_normalizer']['sha256']),bytes.fromhex(c['products']['hia-nominal-constructor']['sha256'])),
      (918,579,struct.pack('<Q',c['old_facade']['bytes']),struct.pack('<Q',c['products']['hia-rank-public-proof.bin']['bytes'])),
      (921,581,bytes.fromhex(c['old_facade']['sha256']),bytes.fromhex(c['products']['hia-rank-public-proof.bin']['sha256'])),
    )

def metadata_nodes(raw,old_capture):
    name=Path(METADATA).name.encode('ascii');path=METADATA.encode('ascii')
    payload=struct.pack('<3Q',1,len(name),len(path))+name+path
    need(old_capture[:3]==(1,582,(CONSTANTS['capture_tag'],)),'historical source-capture operation differs')
    return [
      (1,588,old_capture[2],payload),(4,589,(588,0,0),b''),
      (17,590,(589,),b''),(12,591,(),struct.pack('<Q',len(raw))),(8,0,(590,591),b''),
      (13,592,(589,),b''),(12,593,(),sha256(raw).digest()),(8,0,(592,593),b''),
    ]

def forward(previous,read=None):
    raw,record=metadata(read)
    need(pin(previous)==CONSTANTS['graph_before'],'complete 935-node predecessor differs')
    publications,nodes=parse_graph(previous)
    need(publications==4 and len(nodes)==935,'original proof graph domain differs')
    need(nodes[907]==(11,570,(),b'hia-nominal-constructor'),'normalizer import differs')
    need(nodes[908]==(17,571,(570,),b'') and nodes[910]==(8,0,(571,572),b'')
         and nodes[911]==(13,573,(570,),b'') and nodes[913]==(8,0,(573,574),b''),'original constructor checks differ')
    need(nodes[917]==(17,578,(577,),b'') and nodes[919]==(8,0,(578,579),b'')
         and nodes[920]==(13,580,(577,),b'') and nodes[922]==(8,0,(580,581),b''),'original facade checks differ')
    result=list(nodes)
    for index,handle,old,new in constants():
        need(nodes[index]==(12,handle,(),old),'original exact product literal differs')
        result[index]=(12,handle,(),new)
    need(nodes[-1]==(7,0,(583,587),b'hia-native-proof-build.json'),'original metadata publication differs')
    result=result[:-1]+metadata_nodes(raw,nodes[926])+[(7,0,(589,593),nodes[-1][3])]
    out=encode_graph(publications,result)
    need(len(result)==943 and len(out)<=1048576 and max(n[1] for n in result)==593,'original graph bounds exceeded')
    if CONSTANTS.get('graph_after') is not None:
        need(pin(out)==CONSTANTS['graph_after'],'complete successor graph differs')
    return out

def predecessor(current,read=None):
    raw,_=metadata(read)
    if pin(current)==CONSTANTS['graph_before']:return current
    need(pin(current)==CONSTANTS['graph_after'],'unregistered current proof graph')
    publications,nodes=parse_graph(current)
    need(publications==4 and len(nodes)==943,'successor proof graph domain differs')
    need(nodes[934:942]==metadata_nodes(raw,nodes[926])
         and nodes[942]==(7,0,(589,593),b'hia-native-proof-build.json'),'complete metadata successor operations differ')
    result=nodes[:934]+[(7,0,(583,587),b'hia-native-proof-build.json')]
    for index,handle,old,new in constants():
        need(result[index]==(12,handle,(),new),'exact current product literal differs')
        result[index]=(12,handle,(),old)
    restored=encode_graph(publications,result)
    need(pin(restored)==CONSTANTS['graph_before'] and forward(restored,read)==current,'complete old graph inverse/replay differs')
    return restored

def source_table_predecessor(raw):
    if pin(raw)==CONSTANTS['table_before']:return raw
    need(pin(raw)==CONSTANTS['table_after'],'unregistered complete source table')
    row=CONSTANTS['resource_row'].encode('ascii')
    need(raw.count(row)==1,'new proof resource is not unique')
    before=raw.replace(row,b'',1)
    need(pin(before)==CONSTANTS['table_before'],'complete old source table differs')
    return before

def source_table_forward(raw):
    old=source_table_predecessor(raw)
    marker=('resource\t18\t'+OLD_METADATA+'\n').encode('ascii')
    row=CONSTANTS['resource_row'].encode('ascii')
    need(old.count(marker)==1 and row not in old,'historical proof resource row differs')
    after=old.replace(marker,marker+row,1)
    need(pin(after)==CONSTANTS['table_after'],'complete current source table differs')
    return after

def generated(read=None):
    read=read or (lambda path:(ROOT/path).read_bytes())
    from tools import generate_hia_proof_native_release as previous
    from tools import hia_borrowed_u64_release_binding as u64
    original,_,_=previous.build_recipe()
    old=u64.bind_graph(original.binary(),'proof',profile=u64.load_profile(ROOT))
    need(pin(old)==CONSTANTS['graph_before'],'complete retained author chain differs')
    current=read(RECIPE)
    need(predecessor(current,read)==old,'current proof source did not inverse to its actual original author')
    result={RECIPE:forward(old,read),SOURCE_TABLE:source_table_forward(read(SOURCE_TABLE))}
    need(predecessor(result[RECIPE],read)==old,'complete generated graph round trip differs')
    return result
