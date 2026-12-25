"""Freeze distinct f30 scanner production timing inputs before measurement."""
from pathlib import Path
import hashlib,json
P=Path;home=P(__file__).resolve().parent;parent=home.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
nested=P('/workspace/scratch/686d2b155c4e/hia-recovered-2019-1225/recovered-receipts/2017-nested.json')
nr=nested.read_bytes();need(sha(nr)=='2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010','exact recovered original nested source inputs')
d=json.loads(nr)
q=(parent/'actual-full/candidate/qualification.json').read_bytes()
need(sha(q)=='ad0a391b583ec08d9c8e6e0b4fb3538a015291c27303e8feffd5a42a687ce080','exact prior actual f30 correctness')
families=('independent_function_name_reference','independent_explicit_export_reference','independent_keyword_reference',
 'independent_explicit_trap_reference','independent_signed_reference','independent_scalar_cast_reference','independent_effect_reference','independent_multi_result_reference')
records={}
for name in families:
    for key in ('cases','programs','refusals','traps'):
        for i,r in enumerate(d[name].get(key,[])):
            source=r.get('source')
            if not isinstance(source,str):continue
            raw=source.encode();h=sha(raw)
            records.setdefault(h,{'origin':'exact recovered nested:'+name+'/'+key+'/'+str(i),'id':str(r.get('id',r.get('name',i))),
                                  'sha256':h,'bytes':len(raw),'method':'invoke','raw':raw})
need(len(records)==652,'exact eligible distinct original source inventory')
ranked=sorted(records.values(),key=lambda r:(-r['bytes'],r['sha256']))[:48]
splits={'primary':ranked[::2],'heldout':ranked[1::2]}
for profile in ('classic','keyword'):
    raw=(parent/'generated-corrected'/(profile+'-original.hepta')).read_bytes()
    splits['primary'].insert(0,{'origin':'exact historical/current ordinary HIA source','id':'whole-'+profile+'-original',
                               'sha256':sha(raw),'bytes':len(raw),'method':'compile_stage','raw':raw})
for label in ('original','modified'):
    source=d['independent_function_name_reference']['alpha_compiler'][label]['source'].encode()
    need(len(source)==785561,'exact original alpha-renamed source extent')
    splits['heldout'].insert(0,{'origin':'exact original nested alpha compiler source '+label,'id':'whole-alpha-'+label,
                               'sha256':sha(source),'bytes':len(source),'method':'compile_stage','raw':source})
out=home/'inputs';out.mkdir();seen=set()
for split,rows in splits.items():
    need(len(rows)==26,'exact fixed input count per split')
    for i,r in enumerate(rows):
        need(r['sha256'] not in seen,'primary or heldout source overlap');seen.add(r['sha256'])
        raw=r.pop('raw');p=out/(r['sha256']+'.hepta');p.write_bytes(raw)
        need(sha(p.read_bytes())==r['sha256'],'exact input readback')
        r['path']=str(p);r['position']=i
images={}
for profile,labels in (('classic',('classic-original','classic-candidate')),('keyword',('original-keyword-bundle','candidate-keyword-bundle'))):
    images[profile]={}
    for side,label in zip(('A','B'),labels):
        p=parent/'actual-full/candidate/compiled'/(label+'.image.bin');b=p.read_bytes()
        images[profile][side]={'path':str(p),'sha256':sha(b),'bytes':len(b)}
value={'schema':'dot.hia.f30-inline-word-scan-whole-production-preregister.v1',
       'historical_cold_sha256':'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f',
       'historical_B3_sha256':'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',
       'historical_original_nested_sha256':sha(nr),'exact_f30_correctness_PR':2046,'exact_f30_correctness_sha256':sha(q),
       'selection_rule':'all 652 distinct actual original source bytes collected from listed frozen independent refs; sorted descending source bytes then SHA; 48 largest alternating split; add two normal original full compiler sources to primary and exact two original alpha compiler sources to heldout; no performance-based selection',
       'ordered_families':families,'images':images,'splits':splits,
       'sequence':['A','B','B','A','B','A','A','B'],'baseline_candidate_pair_indices':[[0,1],[3,2],[5,4],[6,7]],
       'profiles':['classic','keyword'],'arms_per_profile_split':8,'owner_qualification_seconds':180,'owner_cleanup_seconds':3,
       'original_capacity':1048576,'original_workspace_size':1048576,'original_workspace_fill':0,
       'original_max_workers':1,'timed_scope':'all 26 exact fresh original compile_stage/invoke calls in fixed order; original child IO and native execution included; raw comparisons and custody outside arm stopwatch',
       'metrics':{'minimum_wall_saving_ns_each_pair':1000000000,'maximum_geometric_cpu_ratio':0.95,'maximum_geometric_wall_ratio':0.95,
                  'pass_requires_each_profile_and_each_split':True,'heldout_disjoint_and_no_pooled_claim':True},
       'archive_policy':'durable raw per arm; each separate terminal campaign complete byte/mode readback, publish remote raw custody before any next campaign; retain interruption/refusal; no replacement',
       'failure_policy':'no adoption if any bar fails; no rerun after refusal, no pooled claim or threshold change; full current cold remains separate',
       'timing_started':False}
(home/'preregister.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
print(sha((home/'preregister.json').read_bytes()),[(k,len(v),sum(x['bytes'] for x in v)) for k,v in splits.items()])
