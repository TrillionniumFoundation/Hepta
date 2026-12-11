"""Bind the five complete sidecar callback successor files to actual native evidence.

The old 1,250-node graph and complete metadata remain invertible.  This host
author does not run in the installed HIA release and grants no whole qualification.
"""
from __future__ import annotations
import argparse,copy,gzip,json,struct
from hashlib import sha256
from pathlib import Path
from tools import generate_hia_sidecar_callback_policy as admission
from tools.hia_native_toolchain_binding import parse_graph,encode_graph

ROOT=Path(__file__).resolve().parents[1]
SELF='tools/hia_sidecar_callback_release_binding.py'
AUTHOR='tools/generate_hia_sidecar_callback_policy.py'
METADATA='docs/HIA_NATIVE_GENERATION_CANONICAL_SIDECAR_RELEASE_BUILD.json'
RECIPE='examples/hia_bootstrap/release_stage_generation_sidecar.hiastd'
PROFILE='tests/fixtures/hia_sidecar_callback_release_predecessor.json'
PROFILE_PIN={'bytes':520801,'sha256':'dd7c75b003fa03e0f71f999e9d395ddc99bdd264ff970b13b3165f710e57fcd4'}
OLD_PINS={METADATA:{'bytes':252158,'sha256':'cad8a06f55d68600f37eb544923f104b317bbb5832ca2167a3ca5a6dfde3b33b'},
 RECIPE:{'bytes':71117,'sha256':'2754e95c4e2b6c9e1b0fdf7b565df67a62a907bc027c4e31dc3b63e4668fc40f'}}
NATIVE_PATHS=tuple(sorted((*admission.BASE,METADATA,RECIPE)))
PRODUCT='hia-generation-sidecar-component.so'
COMPILE_PATH='examples/hia_bootstrap/selfhost.hepta'
EXECUTED_SOURCE=Path(__file__).read_bytes()
ROLES={'owner_source':57,'packer_source':56,'carrier_source':567,'owner_flat':69,'packer_flat':68,
 'packer_wrapper':636,'sidecar_packet':831,'sidecar_object':836,'sidecar_image':841}

def need(ok,message):
    if not ok:raise ValueError(message)

def pin(raw):
    need(type(raw) is bytes,'complete immutable bytes required')
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}

def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('ascii')

def _originals(record):
    return {METADATA:record['predecessor'][METADATA]['utf8'].encode('ascii'),
            RECIPE:bytes.fromhex(record['predecessor'][RECIPE]['hex'])}

def _scope(record,evidence):
    need(record['schema']=='hepta.hia.sidecar-callback-release-predecessor.v1'
         and record['native_paths_added']==record['native_paths_deleted']==[]
         and record['whole_cold_qualified'] is False,'sidecar fixed predecessor scope differs')
    old=_originals(record)
    need(set(record['predecessor'])==set(OLD_PINS)
         and {name:pin(raw) for name,raw in old.items()}==OLD_PINS,'complete original sidecar release bytes differ')
    need(evidence['passed'] is True and evidence['all_captured_inputs_unchanged'] is True
         and evidence['source_modified'] is False
         and all(evidence[k] is False for k in ('whole_cold_qualified','whole_release_qualified',
             'same_installation_qualified','native_recipe_qualification_claimed'))
         and evidence['budget_seconds']==1830 and evidence['per_native_call_seconds']==120
         and len(evidence['native_calls'])==117 and 0<=evidence['elapsed_seconds']<=1830,
         'actual sidecar construction scope or native budgets differ')
    need(len(set(row['label'] for row in evidence['native_calls']))==117,'actual native call labels overlap')
    for row in evidence['native_calls']:
        need(row['returncode']==0 and row['sealed_memfd'] is True and row['environment']=={'PATH':''}
             and row['stderr']==pin(b'') and 0<=row['elapsed_seconds']<=120,
             'actual sidecar native call did not pass within its original boundary')
    for name in ('baseline','discovery','replay'):
        row=evidence[name]
        need(row['nodes']==1250 and row['original_publications']==1 and len(row['comparisons'])==392
             and set(row['publications'])=={PRODUCT},'complete sidecar stage observation domain differs')
    for name in ('baseline','replay'):
        need(evidence[name]['literal_edits']==[] and all(row['matched'] is True and row['left']==row['right']
             for row in evidence[name]['comparisons']),'original complete graph comparisons did not pass')
    graph=record['actual_stage21_graph']
    need(graph['nodes']==1250 and graph['publications']==1 and graph['comparisons']==392
         and graph['edits']==evidence['discovery']['literal_edits']
         and graph['bindings']==evidence['complete_original_bindings']
         and graph['subjects']==evidence['replay']['subjects']
         and graph['previous']==OLD_PINS[RECIPE]
         and graph['candidate']==evidence['candidate_graph']==evidence['replay']['graph']
         and graph['replay_comparison_nodes']==[row['node'] for row in evidence['replay']['comparisons']]
         and evidence['discovery']['subjects']==evidence['replay']['subjects'],
         'complete actual stage21 relation differs')
    need(set(record['current_sources'])==set(admission.BASE),'sidecar current source domain differs')
    for name,row in record['actual_records'].items():
        need(pin(encoded(row['record']))=={k:row[k] for k in ('bytes','sha256')},
             'complete actual control record differs: '+name)
    controls=record['actual_records']['policy-controls']['record']
    need(controls['passed'] is True and controls['tests']==13 and controls['observation_count']==1024
         and controls['errors']==controls['failures']==controls['skips']==0
         and controls['all_bytes_and_nine_identity_fields_unchanged'] is True
         and controls['whole_cold_qualified'] is False,'actual HIA policy control scope differs')
    controls=record['actual_records']['transport-controls']['record']
    need(controls['passed'] is True and controls['returncode']==0 and controls['observations']==660
         and controls['unittest']=={'tests':5,'errors':0,'failures':0,'skips':0,'passed':True}
         and controls['instrumented_receivers_are_controls_only'] is True
         and controls['all_bytes_and_nine_identity_fields_unchanged'] is True
         and controls['whole_cold_qualified'] is False,'actual instrumented native ABI control scope differs')
    need(record['actual_records']['double-build']['record']['passed'] is True
         and len(record['actual_records']['double-build']['record']['calls'])==8,
         'complete owner and packer double native compilation differs')
    for row in record['terminal_jobs'].values():
        need(row['record']['exit_code']==0,'actual durable component terminal is not successful')
    return old

def context(root=ROOT,*,read=None):
    root=Path(root);take=read if read is not None else lambda name:(root/name).read_bytes()
    captured={}
    def capture(name):
        raw=take(name);need(type(raw) is bytes and (name not in captured or captured[name]==raw),
             'complete captured sidecar input changed: '+name);captured[name]=raw;return raw
    need(capture(SELF)==EXECUTED_SOURCE,'executing sidecar source binder differs')
    raw=capture(PROFILE);need(pin(raw)==PROFILE_PIN,'complete sidecar release fixture differs')
    record=json.loads(raw);evidences={}
    for label,row in record['evidence'].items():
        packed=capture(row['path']);need(pin(packed)==row['compressed'],'complete sidecar compressed evidence differs')
        expanded=gzip.decompress(packed);need(pin(expanded)==row['uncompressed'],'complete sidecar expanded evidence differs')
        evidences[label]=json.loads(expanded)
    evidence=evidences['native-construction'];old=_scope(record,evidence)
    for name in (AUTHOR,admission.FIXTURE):
        need(pin(capture(name))==evidence['actual_source_pins'][name],'complete sidecar author input differs: '+name)
    sources=admission.generated(root)
    need({name:pin(value) for name,value in sources.items()}==record['current_sources'],
         'full sidecar source author replay differs from actual native compilation')
    original_sources={**admission.fixture(root),
        admission.SOURCE:admission.source_predecessor(sources[admission.SOURCE])}
    physical={name:capture(name) for name in sources}
    need(physical==sources or physical==original_sources,'sidecar sources are not one complete registered endpoint')
    for name,expected in record['source_files'].items():
        if name not in sources:
            need(pin(capture(name))==expected,'retained complete stage21 source differs: '+name)
    need(len(record['source_files'])==46 and len(record['compiled'])==45
         and set(record['compiled'])==set(record['source_files'])-{admission.ADAPTER},
         'complete sidecar source/compiled inventory differs')
    for name,row in record['compiled'].items():
        need(row['source']==record['source_files'][name] and len(record['compiled_calls'][name])>=2,
             'complete repeated native source compilation binding differs')
    need(len(evidences['policy-observations']['observations'])==1024
         and len(evidences['transport-observations']['observations'])==660
         and evidences['policy-observations']['source_and_image_bytes_unchanged'] is True
         and evidences['transport-observations']['images_unchanged'] is True,
         'complete native semantic observation inventory differs')
    need(all(take(name)==value for name,value in captured.items()),'sidecar source relation input changed before termination')
    return record,old,sources,original_sources,captured

def originals(root=ROOT,*,read=None):return context(root,read=read)[1]

def _metadata(ctx):
    record,old,sources,original_sources,captured=ctx
    before=json.loads(old[METADATA]);after=copy.deepcopy(before)
    graph=record['actual_stage21_graph'];subjects=graph['subjects']
    need(record['changed_metadata_source_paths']==sorted([*admission.BASE,COMPILE_PATH])
         and record['changed_metadata_module_paths']==sorted([admission.SOURCE,admission.PACKER,COMPILE_PATH]),
         'finite original metadata source/module relation differs')
    need(set(before['source_files'])==set(record['source_files'])
         and len(before['modules'])==45 and len(before['mechanical_resources'])==10
         and len(before['native_construction_graph'])==15 and len(before['component_inputs'])==17,
         'complete original metadata domains differ')
    for path,identity in record['source_files'].items():
        if path not in record['changed_metadata_source_paths']:
            need(identity==before['source_files'][path],'unrelated original source pin changed')
        after['source_files'][path]=identity
    actual_report=record['evidence']['native-construction']
    for row in after['modules']:
        path=row['path'];actual=record['compiled'][path]
        if path not in record['changed_metadata_module_paths']:
            need(all(row[key]==actual[key] for key in ('source','flat','stats')),
                 'unrelated complete original module changed: '+path)
            continue
        row['retained_compile_origin']=row['compile_origin']
        row['compile_origin']={'report':actual_report['path'],'compressed_report_pin':actual_report['compressed'],
            'report_pin':actual_report['uncompressed'],'source_output_readback':True,
            'scope':'actual-native-component-stage21-only',
            'calls':record['compiled_calls'][path],'source':actual['source'],'flat':actual['flat']}
        for key in ('source','flat','stats'):row[key]=actual[key]
        row['two_builds_identical']=True
    after['compiler']=record['actual_records']['double-build']['record']['seed']
    after['selfhost']=record['compiled'][COMPILE_PATH]['flat']
    after['kits']=record['kits'];after['native_kit_composer']=record['composer']
    for name,identity in record['wrappers'].items():
        need(name in after['wrappers'],'unregistered native wrapper')
        if name!='generation_sidecar_canonical_future_packer':
            need(after['wrappers'][name]['image']==identity,'unrelated native wrapper changed')
        after['wrappers'][name]['image']=identity
    need(set(record['wrappers'])==set(after['wrappers']),'complete twelve wrapper inventory differs')
    need(after['mechanical_resources'][9]['name']=='generation_sidecar_canonical_future_packer'
         and after['mechanical_resources'][9]['source_offset']==4665
         and after['mechanical_resources'][9]['image']=={'bytes':admission.BASE_CARRIER[0],
             'sha256':admission.BASE_CARRIER[1]},'complete original carrier identity differs')
    after['mechanical_resources'][9]['image']=record['carrier']
    for row,actual in zip(after['native_construction_graph'],record['construction'],strict=True):
        need(row['id']==actual['id'] and after['wrappers'][row['packer']]['image']==actual['image'],
             'complete ordered construction role or native packer differs')
        if row['id'] not in ('code','sidecar-object','sidecar-image'):
            need(row['packet']==actual['packet'] and row['output']==actual['output'],
                 'unrelated native construction changed')
        row['packet']=actual['packet'];row['output']=actual['output']
    after['object']=subjects['sidecar_object'];after['text']=record['text']
    after['products']={PRODUCT:subjects['sidecar_image']}
    after['source_bound_dynamic_imports']=record['relocations'];after['exports']=record['exports']
    need(sorted(after['exports'])==sorted(before['exports']) and sorted(record['imports'])==['dlsym','free','malloc'],
         'complete exported/imported C ABI differs')
    need(len(after['source_bound_dynamic_imports'])==7
         and all(a[1:]==b[1:] and 0<=a[0]<after['text']['bytes']
             for a,b in zip(after['source_bound_dynamic_imports'],before['source_bound_dynamic_imports'],strict=True))
         and after['source_bound_dynamic_imports'][:4]==before['source_bound_dynamic_imports'][:4],
         'native relocation domain or unchanged carrier import sites differ')
    after['sidecar_callback_successor']={
        'schema':'hepta.hia.sidecar-callback-release-binding.v1',
        'complete_predecessor_fixture':{'path':PROFILE,**PROFILE_PIN},
        'complete_predecessor_files':OLD_PINS,
        'source_baseline_head':record['source_baseline_head'],
        'actual_native_graph_observation':actual_report,
        'actual_native_compile_calls':8,'actual_native_graph_calls':117,
        'actual_policy_methods':13,'actual_policy_observations':1024,
        'actual_instrumented_abi_methods':5,'actual_instrumented_abi_observations':660,
        'instrumented_receivers_are_controls_only':True,
        'actual_records':{name:{key:row[key] for key in ('bytes','sha256')}
             for name,row in record['actual_records'].items()},
        'semantic_evidence':{name:row for name,row in record['evidence'].items() if name!='native-construction'},
        'changed_native_source_paths':sorted(admission.BASE),
        'metadata_current_compiler_relation':{'old':before['selfhost'],'current':after['selfhost'],
            'source_path':COMPILE_PATH,'actual_complete_source':after['source_files'][COMPILE_PATH],
            'old_metadata_retained_in_full':True},
        'native_paths_added':[],'native_paths_deleted':[],
        'private_callback_protocol':'HIASCB01','private_request_bytes':128,'private_result_bytes':256,
        'original_owner_functions_retained':40,'other_carrier_groups_retained':9,
        'complete_original_graph_inverse':True,'original_graph_nodes':1250,'original_publications':1,
        'original_native_limits_changed':False,'component_controls_passed':True,
        'whole_cold_qualified':False,'whole_release_qualified':False,'whole_installed_qualified':False,
        'full_original_metadata_history_retained':True}
    for key in ('behavior_qualified','installed_final_graph_qualified','full_release_pass','production_activated'):
        need(after[key] is False,'historical component metadata grants a whole qualification')
    need(after['algorithm_roles']==before['algorithm_roles']
         and after['component_inputs']==before['component_inputs']
         and after['mechanical_resources'][:9]==before['mechanical_resources'][:9],
         'original algorithm or unaffected carrier inventory changed')
    raw=encoded(after);need(len(raw)<=1<<20,'original native metadata bound exceeded')
    return raw

def _operands(op,args):
    if op in (1,11,12):return ()
    if op in (2,3,4,13,15,17):return args[:1]
    if op==6:return args[0],args[2]
    if op in (7,8,16):return args
    raise ValueError('unregistered original graph operation')

def _graph(ctx,metadata):
    record,old,sources,original_sources,captured=ctx
    published,nodes=parse_graph(old[RECIPE])
    need(published==1 and len(nodes)==1250 and encode_graph(published,nodes)==old[RECIPE],
         'complete original sidecar native graph differs')
    definitions={h:(i,op,args,data) for i,(op,h,args,data) in enumerate(nodes) if h};users={}
    for index,(op,h,args,data) in enumerate(nodes):
        for parent in _operands(op,args):
            if parent:users.setdefault(parent,[]).append(index)
    relation=record['actual_stage21_graph'];subjects=relation['subjects'];result=list(nodes);seen=set();edits=[]
    expected_subjects={'owner_source':pin(sources[admission.SOURCE]),'packer_source':pin(sources[admission.PACKER]),
        'carrier_source':pin(sources[admission.ADAPTER]),'owner_flat':record['compiled'][admission.SOURCE]['flat'],
        'packer_flat':record['compiled'][admission.PACKER]['flat'],
        'packer_wrapper':record['wrappers']['generation_sidecar_canonical_future_packer'],
        'sidecar_packet':record['construction'][-2]['packet'],
        'sidecar_object':record['construction'][-2]['output'],
        'sidecar_image':record['construction'][-1]['output']}
    need(subjects==expected_subjects and len(relation['bindings'])==18,'finite exact sidecar subjects differ')
    for binding in relation['bindings']:
        role,field=binding['role'],binding['field']
        need(role in ROLES and field in ('bytes','sha256') and (role,field) not in seen,
             'unregistered or overlapping complete sidecar identity view')
        seen.add((role,field));target=ROLES[role];index=binding['node'];handle=binding['handle']
        before=bytes.fromhex(binding['before_hex'])
        need(binding['subject']==target and nodes[index]==(12,handle,(),before),
             'complete original identity literal differs')
        need(definitions[target]==(binding['producer']['node'],binding['producer']['op'],
             tuple(binding['producer']['args']),bytes.fromhex(binding['producer']['hex'])),
             'complete identity source producer differs')
        opcode=13 if field=='sha256' else 17
        view=binding['view'];view_node=binding['view_node']
        need(nodes[view_node]==(opcode,view,(target,),b'')
             and users[view]==binding['view_consumers'] and users[handle]==binding['consumers'],
             'complete original identity consumer set differs')
        data_consumers=[]
        for consumer in users[view]:
            op,h,args,payload=nodes[consumer]
            if op==8:
                need(h==0 and payload==b'' and args in ((view,handle),(handle,view)),
                     'original identity comparison differs')
            else:
                data_consumers.append({'node':consumer,'op':op,'handle':h,'args':list(args),'hex':payload.hex()})
        need(data_consumers==binding['data_consumers'],'original extent data use differs')
        for consumer in users[handle]:
            op,h,args,payload=nodes[consumer]
            need((op==8 and h==0 and payload==b'' and args in ((view,handle),(handle,view)))
                 or (op==7 and h==0 and field=='sha256' and args==(target,handle)
                     and payload==PRODUCT.encode('ascii')),'expected literal gained construction use')
        identity=subjects[role][field]
        after=bytes.fromhex(identity) if field=='sha256' else struct.pack('<Q',identity)
        need(len(after)==len(before) and after!=before,'finite changed identity extent differs')
        result[index]=(12,handle,(),after);edits.append(dict(binding,after_hex=after.hex()))
    edits.sort(key=lambda row:row['node'])
    need(edits==relation['edits'] and pin(encode_graph(published,result))==relation['candidate'],
         'actual discovered complete graph relation differs')
    need(nodes[1242][0:2]==(1,846) and nodes[1243]==(4,847,(846,0,0),b'')
         and nodes[1244]==(13,848,(847,),b'') and nodes[1246]==(8,0,(848,849),b'')
         and nodes[1247]==(17,850,(847,),b'') and nodes[1249]==(8,0,(850,851),b''),
         'complete original metadata source capture/comparison differs')
    for index,handle,field in ((1245,849,'sha256'),(1248,851,'bytes')):
        a=OLD_PINS[METADATA][field];b=pin(metadata)[field]
        before=bytes.fromhex(a) if field=='sha256' else struct.pack('<Q',a)
        after=bytes.fromhex(b) if field=='sha256' else struct.pack('<Q',b)
        need(nodes[index]==(12,handle,(),before) and users[handle]==[index+1],
             'complete original metadata binding differs')
        result[index]=(12,handle,(),after)
    changed={i for i,(a,b) in enumerate(zip(nodes,result,strict=True)) if a!=b}
    need(changed=={row['node'] for row in edits}|{1245,1248} and len(changed)==20
         and all(a[:3]==b[:3] and (i in changed or a==b)
              for i,(a,b) in enumerate(zip(nodes,result,strict=True)))
         and [n for n in nodes if n[0]==7]==[n for n in result if n[0]==7],
         'original native graph operation/edge/publication changed')
    raw=encode_graph(published,result)
    need(len(raw)==len(old[RECIPE]) and len(raw)<1<<20 and max(n[1] for n in result)<2048,
         'original bounded graph extent or handle domain changed')
    return raw

def _endpoints(ctx):
    metadata=_metadata(ctx)
    return {**ctx[2],METADATA:metadata,RECIPE:_graph(ctx,metadata)}

def outputs(root=ROOT,*,read=None):
    ctx=context(root,read=read);return _endpoints(ctx)

def predecessor(path,raw,root=ROOT):
    ctx=context(root);before={**ctx[1],**ctx[3]};current=_endpoints(ctx)
    need(path in before and raw in (before[path],current[path]),'complete sidecar successor endpoint differs: '+path)
    return before[path]

def predecessors(read,root=ROOT):
    """Recover all five full preimages once; current capture remains physical."""
    need(callable(read),'complete current physical source reader required')
    ctx=context(root,read=read);before={**ctx[1],**ctx[3]};current=_endpoints(ctx)
    physical={name:read(name) for name in NATIVE_PATHS}
    need(physical==current or physical==before,'five sidecar files are not a complete registered endpoint')
    need(all(read(name)==value for name,value in physical.items()),'complete physical sidecar endpoint drift')
    return before

def checked_relations(root=ROOT,*,read=None):
    root=Path(root);take=read if read is not None else lambda name:(root/name).read_bytes()
    ctx=context(root,read=take);before={**ctx[1],**ctx[3]};current=_endpoints(ctx)
    physical={name:take(name) for name in NATIVE_PATHS}
    need(physical==current,'complete current sidecar release endpoint required')
    need(all(take(name)==value for name,value in physical.items()),'current sidecar physical readback drift')
    return {name:{'before':pin(before[name]),'after':pin(current[name])} for name in NATIVE_PATHS}

def generated(root=ROOT):
    root=Path(root);ctx=context(root);before={**ctx[1],**ctx[3]};current=_endpoints(ctx)
    for name,raw in current.items():
        need((root/name).read_bytes() in (before[name],raw),'unregistered complete sidecar release source: '+name)
    return {name:current[name] for name in (METADATA,RECIPE)}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args();rows=[]
    for name,raw in generated().items():
        path=ROOT/name;changed=path.read_bytes()!=raw
        if args.check and changed:raise ValueError('sidecar release endpoint differs: '+name)
        if not args.check and changed:path.write_bytes(raw);path.chmod(0o644)
        rows.append({'path':name,**pin(raw),'changed':changed})
    checked_relations(ROOT)
    print(json.dumps({'outputs':rows,'original_nodes':1250,'changed_literals':20,
        'original_publications':1,'native_paths_added':[],'native_paths_deleted':[],
        'whole_cold_qualified':False},sort_keys=True))

if __name__=='__main__':main()
