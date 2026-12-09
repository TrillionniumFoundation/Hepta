from pathlib import Path
import base64, collections, hashlib, json, re, stat, tarfile

ROOT=Path('/tmp/hia-typed-nested-record-development-96e358')
E=ROOT/'native-protocol-v1/complete-evidence-v1'
PUB=Path('/tmp/hia-typed-nested-record-development-publication-96e358')

def strict(raw):
    def pairs(rows):
        d={}
        for k,v in rows:
            assert k not in d
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))

def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def pinned(raw,p):assert pin(raw)=={k:p[k] for k in ('bytes','sha256')}
def gid(kind,raw):return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def tree(rows):
    root={}
    for path,row in rows.items():
        parts=path.split('/');assert all(s not in ('','.','..') for s in parts)
        node=root
        for part in parts[:-1]:node=node.setdefault(part,{})
        assert parts[-1] not in node
        node[parts[-1]]=(row['git_mode'],row['git_blob'])
    def walk(node):
        entries=[]
        for name,value in node.items():
            if isinstance(value,dict):mode,sha,key='40000',walk(value),name.encode()+b'/'
            else:mode,sha=value;key=name.encode()
            entries.append((key,mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
        return gid('tree',b''.join(raw for _,raw in sorted(entries)))
    return walk(root)

def owner(x):
    assert x['complete'] is True and x['observed_echild'] is True and x['external_operator_unit_cleanup_required'] is False
    assert x['cleanup_budget_seconds']==3
    assert all(x[k]==[] for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'))

archive_pin=pin((E/'originals.tar.xz').read_bytes())
assert archive_pin=={'bytes':3014696,'sha256':'153d5f7a56fb62c2e3c0c1552e37a0d4b3da6981ec1e692463d429b147db0471'}
with tarfile.open(E/'originals.tar.xz') as tf:
    members=tf.getmembers();assert len(members)==len({x.name for x in members})==1163
    assert all(x.isfile() and not x.name.startswith('/') and '..' not in Path(x.name).parts for x in members)
    bodies={x.name:tf.extractfile(x).read() for x in members};modes={x.name:x.mode for x in members}
manifest=strict(bodies['MANIFEST.json']);data=strict(bodies['DATA-REVIEW.json'])
assert manifest['original_members']==len(manifest['files'])==1161
assert set(bodies)==set(manifest['files'])|{'MANIFEST.json','DATA-REVIEW.json'}
assert pin(bodies['MANIFEST.json'])=={'bytes':654625,'sha256':'92efa1e052fe7b74cfbc9993ee1b2a2d7e50595acf21819b5596188c38b10828'}
assert pin(bodies['DATA-REVIEW.json'])=={'bytes':29785,'sha256':'c7a70e350a97575cf4ee4985578ba1bf41f7125c935056d3b6a5af940915ebe5'}
assert sum(map(len,bodies.values()))==53982206
for name,row in manifest['files'].items():
    pinned(bodies[name],row);assert modes[name]==row['mode'] and bodies[name]==(E/'originals'/name).read_bytes(),name
for name in ('MANIFEST.json','DATA-REVIEW.json'):assert bodies[name]==(E/name).read_bytes()
collector=strict((E/'RESULT.json').read_bytes())
assert collector['passed'] and not collector['product_executed']
pinned((E/'originals.tar.xz').read_bytes(),collector['archive'])
assert collector['manifest']==pin(bodies['MANIFEST.json']) and collector['data_review']==pin(bodies['DATA-REVIEW.json'])
assert collector['archive_members']==1163 and collector['original_members']==1161 and collector['uncompressed_bytes']==53982206

r=strict(bodies['native/RESULT.json'])
assert pin(bodies['native/RESULT.json'])=={'bytes':16283,'sha256':'c307a472585f4b4fea6cd66c7fabd191451797f1b37dfa4e9e747e1f2a89966e'}
small_path=ROOT/'native-protocol-v1/ai-native-v1/ROOT-SMALL-RESULT-REVIEW.json'
small_raw=small_path.read_bytes();small=strict(small_raw)
assert pin(small_raw)=={'bytes':2232,'sha256':'29bd54f2237d375c8fd104fac96b103e4566938c5a4431add0eef85d5d605f78'}
assert small['passed_data_review'] and small['result']==pin(bodies['native/RESULT.json'])
assert r['passed'] and r['errors']==[] and r['actual_methods']==209
assert (r['actual_prior_methods'],r['actual_json_methods'],r['actual_nested_methods'])==(77,82,50)
assert r['elapsed_seconds']<r['aggregate_budget_seconds']==900 and r['original_compile_seconds']==20 and r['nominal_call_seconds']==30
assert r['source_file_count']==9346 and r['source_bytes']==602010266 and r['full_source_environment_products_unchanged']
for flag in ('new_source_matching_cold','production_activated','whole_language_selfhost_qualified','github_actions_executed'):assert r[flag] is False
assert len(r['steps'])==5
for step in r['steps']:
    assert step['passed'] and step['returncode']==0 and not step['errors'];owner(step['process_owner'])
    assert strict(bodies['native/'+step['label']+'.RESULT.json'])==step
    for stream in ('stdout','stderr'):pinned(bodies['native/'+step['label']+'.'+stream],step[stream])
owner(r['terminal_process_owner'])
for prefix,key in [('INPUTS','source'),('ENVIRONMENT','environment'),('BUILT','built_products'),('PRODUCTS','products')]:
    a,b=bodies['native/'+prefix+'-before.json'],bodies['native/'+prefix+'-after.json']
    assert a==b and pin(a)==r[key+'_before']==r[key+'_after']
base=strict(bodies['native/BASE-before.json']);current=strict(bodies['native/INPUTS-before.json'])
pinned(bodies['native/BASE-before.json'],r['pristine_F4_base'])
assert len(base['files'])==9324 and sum(x['bytes'] for x in base['files'].values())==600290683
assert len(current['files'])==9346 and sum(x['bytes'] for x in current['files'].values())==602010266
assert base['head']==current['head']==r['base_head']=='017242f1b0464149237165772a1d83fb01fbe3ca'
assert base['parent']==current['parent']==r['base_parent']=='17cd3de53a8da933cbe3425a3e5e11c2469c747e'
assert base['tree']==current['tree']==r['base_tree']=='d363c81b38d4b4ad4eb09f8cc648956382b67df1'
assert tree(base['files'])==base['tree']
logical_tree=tree(current['files']);assert logical_tree=='e8272498015ac076ce1c105b455fd9e427ecad1e'
assert current['staged']==base['staged'] and len(base['staged'])==9324 and base['status_hex']==''
assert all(current['files'][name]==row for name,row in base['files'].items())
new_paths=sorted(set(current['files'])-set(base['files']));assert len(new_paths)==22
assert sorted(x[3:].decode() for x in bytes.fromhex(current['status_hex']).split(b'\0') if x)==new_paths
for row in current['files'].values():
    assert stat.S_ISREG(row['physical'][2]) and row['physical'][3]==1
    assert row['bytes']==row['physical'][6] and stat.S_IMODE(row['physical'][2])==row['mode']
    assert row['git_mode']==('100755' if row['mode']&0o111 else '100644')
source_bodies={name[7:]:raw for name,raw in bodies.items() if name.startswith('source/')}
assert len(source_bodies)==78 and set(new_paths)<=set(source_bodies)
for name,raw in source_bodies.items():
    row=current['files'][name];pinned(raw,row);assert gid('blob',raw)==row['git_blob']
publication=strict((PUB/'PUBLICATION-PLAN.json').read_bytes());pub_map=strict((PUB/'COMPLETE-LOGICAL-SOURCE-MAP.json').read_bytes())
assert publication['expected_tree']==logical_tree and publication['complete_source_files']==9346 and publication['complete_source_bytes']==602010266
assert set(pub_map)==set(current['files'])
for name,row in pub_map.items():
    for k in ('bytes','sha256','git_mode','git_blob'):assert row[k]==current['files'][name][k],(name,k)
assert len(publication['changed_files'])==11 and publication['modified']==7 and publication['added']==4
for row in publication['changed_files']:
    raw=(PUB/'source'/row['path']).read_bytes();assert raw==source_bodies[row['path']];pinned(raw,row);assert gid('blob',raw)==row['git_blob']

ids=[];reports={}
for label,n,filename,key in [('02-prior-native-cases',77,'PRIOR-NATIVE-TESTS.json','prior_test_report'),('03-native-json-cases',82,'JSON-NATIVE-TESTS.json','json_test_report'),('04-native-nested-cases',50,'NESTED-NATIVE-TESTS.json','nested_test_report')]:
    raw=bodies['native/'+filename];pinned(raw,r[key]);assert raw==(ROOT/'native-protocol-v1/ai-native-v1'/filename).read_bytes()
    v=strict(raw);assert v['passed'] and v['expected_methods']==v['tests_run']==n
    assert all(v[k]==[] for k in ('errors','failures','skipped','expected_failures','unexpected_successes'))
    log=bodies['native/'+label+'.stderr'];lines=re.findall(r'^test_\S+ \(([^\n]+)\) \.\.\. ok$',log.decode(),re.M)
    assert len(lines)==len(set(lines))==n and re.search(r'\nRan '+str(n)+r' tests in [0-9.]+s\n\nOK\n?$',log.decode())
    ids+=lines;reports[n]=v
assert len(ids)==len(set(ids))==209 and ids==data['unique_method_ids']
oldE=Path('/tmp/hia-typed-json-development-96e358/native-protocol-v1/complete-evidence-v1/originals/native')
oldids=[]
for label in ('02-prior-native-cases','03-native-json-cases'):
    oldids+=re.findall(r'^test_\S+ \(([^\n]+)\) \.\.\. ok$',(oldE/(label+'.stderr')).read_text(),re.M)
assert ids[:159]==oldids
old_fixture=source_bodies['tests/fixtures/hia_typed_workspace_vectors_v1.json']
assert hashlib.sha256(old_fixture).hexdigest()=='4f31356e692945b9309c980a320b21dc0f646c3d4de437505c0075e7abd69e9d'
vectors={x['name']:x for x in strict(old_fixture)['cases']}
cases={x['name']:x for x in reports[82]['cases']};assert len(vectors)==len(cases)==68 and set(vectors)==set(cases)
wire=reply=captured=0
for name,row in cases.items():
    v=vectors[name];prefix='observations/json-82/'+name+'/'
    assert strict(bodies[prefix+'observation.json'])==row and strict(bodies[prefix+'input.json'])==v['document']
    assert hashlib.sha256(bodies[prefix+'input.json']).hexdigest()==row['input_sha256']
    for filename,p in row.get('captured_outputs',{}).items():pinned(bodies[prefix+filename],p);captured+=1
    assert row['expected_stage']==v['expected_stage']
    if row['expected_stage']=='framing':continue
    for key,filename in [('types_base64','types.bin'),('functions_base64','functions.bin')]:
        assert bodies[prefix+filename]==base64.b64decode(v[key],validate=True);wire+=1
    assert row['first_type_returncode']==v['independent_type_return_code']
    if row['expected_stage']=='types':assert row['type_refusal_output_unchanged']
    else:assert bodies[prefix+'types-result.bin']==base64.b64decode(v['expected-types_base64'],validate=True);reply+=1
assert wire==132 and reply==28

nested_fixture=source_bodies['tests/fixtures/hia_typed_workspace_nested_vectors_v1.json']
assert hashlib.sha256(nested_fixture).hexdigest()==reports[50]['vectors_sha256']=='d91c3dc705255b5d3d50dbeb2b995a6155b8a1d21994fbc69f278ccb3944a974'
nv={x['name']:x for x in strict(nested_fixture)['cases']};nc={x['name']:x for x in reports[50]['cases']}
assert len(nv)==len(nc)==len(reports[50]['cases'])==44 and set(nv)==set(nc)
new_captured=0
for name,row in nc.items():
    v=nv[name];prefix='observations/nested-50/'+name+'/'
    assert strict(bodies[prefix+'observation.json'])==row and strict(bodies[prefix+'input.json'])==v['document']
    assert hashlib.sha256(bodies[prefix+'input.json']).hexdigest()==row['input_sha256']
    assert row['expected_stage']==v['expected_stage'] and row['completed_expected_boundary']
    for filename,p in row.get('captured_outputs',{}).items():pinned(bodies[prefix+filename],p);new_captured+=1
    if row['expected_stage']=='nominal':
        expected=v['expected_diagnostic'];assert set(expected)=={'code','message'}
        assert row['refusal']==expected['code']+': '+expected['message'] and row['native_nominal_capture']['diagnostic']['returncode']==2
    if 'nominal-input.json' in row.get('captured_outputs',{}) and v.get('expected_materialized_types') is not None:
        materialized=strict(bodies[prefix+'nominal-input.json']);assert materialized['types']==v['expected_materialized_types']
controls=collections.Counter(x['control'] for x in reports[50]['controls'])
assert controls=={'refusal-output':20,'private-layout-memo':3,'reply-version':2}
for x in reports[50]['controls']:
    if x['control']=='private-layout-memo':assert x['guard_bytes_unchanged']==128
    elif x['control']=='reply-version':assert x['refused'] is True
    else:assert x['output_bytes_unchanged']>0

b=strict(bodies['native/build/BUILD-RESULT.json']);built=strict(bodies['native/BUILT-before.json'])
assert b['passed'] and not b['host_emitter_used'] and len(built)==55
for name,row in built.items():pinned(bodies['native/build/'+name],row)
assert set(b['native_compile_receipts'])=={'framing','types','functions','materializer','exports','primitive'}
images={}
for role,receipt in b['native_compile_receipts'].items():
    prefix='native/build/native/'+role
    assert strict(bodies[prefix+'.receipt.json'])==receipt
    request=strict(bodies[prefix+'.request.json']);im=bodies[prefix+'.image.bin'];inp=bodies[prefix+'.input.bin'];out=bodies[prefix+'.output.bin']
    assert receipt['status']=='returned' and receipt['forbidden_compiler_modules_loaded']==[] and receipt['source_unchanged']
    assert receipt['wall_elapsed_ns']<20*10**9
    assert receipt['image_sha256']==request['image_sha256']==b['compiler_sha256']=='0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'
    assert request['capacity']==request['workspace_size']==len(out)==1048576 and request['workspace_fill']==0
    assert receipt['limits']=={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576}
    assert pin(inp)=={'bytes':receipt['input_bytes'],'sha256':receipt['input_sha256']} and request['source_sha256']==receipt['source_sha256']==pin(inp)['sha256']
    assert pin(im)=={'bytes':receipt['produced_bytes'],'sha256':receipt['produced_sha256']}==small['six_native_compile_receipts'][role]
    assert hashlib.sha256(out).hexdigest()==receipt['output_sha256'] and out[:len(im)]==im
    input_sources=[p for p,row in current['files'].items() if pin(inp)=={k:row[k] for k in ('bytes','sha256')}]
    assert input_sources
    for p in input_sources:
        if p in source_bodies:assert source_bodies[p]==inp
    nm=strict(bodies[prefix+'-manifest.json']);assert nm['image_sha256']==pin(im)['sha256'] and nm['source_sha256']==pin(inp)['sha256'] and nm['compiler_sha256']==b['compiler_sha256']
    images[role]=pin(im)
nominal=strict(bodies['native/build/nominal/manifest.json'])
assert pin(bodies['native/build/nominal/hia-nominal-constructor'])=={'bytes':nominal['executable_bytes'],'sha256':nominal['executable_sha256']}
assert nominal['cold_report_sha256'] is None and len(nominal['source_sha256'])==25
assert all(current['files'][p]['sha256']==s for p,s in nominal['source_sha256'].items())

raw_commit=bodies['preparation/COMMIT.raw'];assert gid('commit',raw_commit)==base['head'] and pin(raw_commit)==base['raw_commit']==current['raw_commit']
prep=strict(bodies['preparation/PREPARATION.json'])
assert prep['passed'] and not prep['errors'] and prep['elapsed_seconds']<prep['preparation_budget_seconds']==900
assert not prep['product_protocols_executed'] and not prep['package_installation_executed']
owner(prep['post_environment_process_owner']);owner(prep['terminal_process_owner'])
for stem in ('BASE-INPUTS','INPUTS','ORIGINAL-VENV','PRIVATE-VENV'):assert bodies['preparation/'+stem+'-before.json']==bodies['preparation/'+stem+'-after.json']
for role,jid,digest,budget in [('native','1a258e400b7-e37d-1ff14','505c4813457221f3dc38f872c03770b9aa5f15d1ce8ac59f9e37330715b36acd',930),('preparation','1a258e2df03-e37d-1fef5','5077d9874e49f86878eae63c9abea4d3998e1e8b738c7e6abccc610e72a969b1',930)]:
    launch=strict(bodies['authority/'+role+'_launch_raw.json']);terminal=strict(bodies['authority/'+role+'_status_raw.json']);request=strict(bodies['protocol/'+role.upper()+'-REQUEST.json'])
    assert launch['job']['id']==terminal['job_id']==jid and launch['job']['host']==request['host']=='ai395'
    assert launch['job']['request_digest']==digest and not launch['reused'] and launch['launch']['ok']
    for key in ('args','cwd','executable','idempotency_key'):assert launch['job'][key]==request[key]
    assert request['timeout_seconds']==budget and terminal['state']=='succeeded' and terminal['exit_code']==0
    assert terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed']
    assert not terminal['cancelled'] and not terminal['timed_out'] and not terminal['automatic_retry']
    assert all(x is None for x in terminal['log_errors'].values()) and not any(terminal['log_truncated'].values())

report={'schema':'hepta.audit.root-nested209-complete-originals-review.v1','passed_data_review':True,'new_product_execution':False,'archive':archive_pin,'manifest':pin(bodies['MANIFEST.json']),'result':pin(bodies['native/RESULT.json']),'complete_original_members':1161,'complete_original_bytes':sum(len(bodies[k]) for k in manifest['files']),'archive_members':1163,'all_tar_and_local_original_bodies_and_modes_read':True,'full_source_maps':{'files':9346,'bytes':602010266,'base_files':9324,'additional_development_paths':22,'reconstructed_logical_tree':logical_tree,'actual_git_head_remains_F4':True},'all_78_source_bodies_and_22_development_paths_verified':True,'eleven_file_publication_map_and_all_bodies_match_actual':True,'actual_unique_methods':209,'unchanged_old159_order':True,'new_methods':50,'new_documents':44,'skipped':0,'old_independent_facts_full_byte_comparisons':132,'old_full_type_replies_full_byte_comparisons':28,'old_json_captured_output_bodies_read':captured,'new_nested_captured_output_bodies_read':new_captured,'new_controls_observations':dict(controls),'six_native_images_and_full_1MiB_compile_buffers_read':images,'built_original_bodies_read':55,'strict_native_owners':6,'strict_preparation_owners':2,'elapsed_seconds':r['elapsed_seconds'],'aggregate_seconds':900,'compile_each_seconds':20,'nominal_seconds':30,'not_claimed':['All602010266 source body bytes locally read','All oldtype-canary or newcontrol guard full buffer bodies retained; those control assertions are bound to actual reports and complete test sources','New source matching cold','Single native executable for entire pipeline','Whole language selfhosting','F5 product qualification','Production activation']}
out=E/'ROOT-COMPLETE-READBACK.json';assert not out.exists();raw=(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();out.write_bytes(raw)
print(json.dumps({'path':str(out),**pin(raw),'passed_data_review':True,'logical_tree':logical_tree}))
