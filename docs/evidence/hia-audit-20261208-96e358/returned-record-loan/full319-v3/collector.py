"""Pure data collector of the completed returned-loan component; no product execution."""
from pathlib import Path, PurePosixPath
import argparse, base64, hashlib, io, json, os, re, stat, tarfile, time
p=argparse.ArgumentParser();p.add_argument('--metadata',type=Path,required=True);p.add_argument('--metadata-sha256',required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args();started=time.monotonic();deadline=started+180
ROOT=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-workspace-native-dev-recovery-v1')
RUN=ROOT/'native-component-v1';SOURCE=ROOT/'source'
PROTOCOL=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-workspace-protocol-recovery-v1')

def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def physical(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def regular(path,limit=16<<20):
    assert time.monotonic()<deadline
    assert path.is_absolute() and path.resolve(strict=True)==path
    before=path.lstat();fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        first=os.fstat(fd);assert stat.S_ISREG(first.st_mode) and first.st_nlink==1
        assert physical(first)==physical(before) and first.st_size<=limit
        chunks=[];left=first.st_size+1
        while left:
            b=os.read(fd,min(1<<20,left))
            if not b:break
            chunks.append(b);left-=len(b)
        raw=b''.join(chunks)
        assert len(raw)==first.st_size and physical(os.fstat(fd))==physical(first)
    finally:os.close(fd)
    assert path.resolve(strict=True)==path and physical(path.lstat())==physical(first)
    return raw,physical(first)

def doc(raw):return json.loads(raw)

def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()

def names(directory):
    result=[]
    for current,folders,files in os.walk(directory,followlinks=False):
        for name in folders:
            s=(Path(current)/name).lstat();assert stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode)
        for name in files:result.append((Path(current)/name).relative_to(directory).as_posix())
        assert len(result)<4096
    return sorted(result)

def add(name,path,expected=None):
    global total
    assert name not in files and not name.startswith('/') and '..' not in PurePosixPath(name).parts
    raw,identity=regular(path)
    if expected:assert pin(raw)=={k:expected[k] for k in ('bytes','sha256')},name
    files[name]=raw;originals[name]={'path':str(path),**pin(raw),'mode':stat.S_IMODE(identity[2]),'physical':list(identity)}
    total+=len(raw);assert total<512<<20
    return raw

def generated(name,raw):
    assert name not in files
    files[name]=raw
    originals[name]={'path':None,**pin(raw),'mode':0o444,'scope':'EXACT_SUPPLIED_REVIEW_OR_AUTHORITY_BYTES'}

def logical_tree(rows):
    tree={}
    for path,row in rows.items():
        node=tree;parts=PurePosixPath(path).parts
        for part in parts[:-1]:node=node.setdefault(part,{})
        assert parts[-1] not in node;node[parts[-1]]=(row['git_mode'],row['git_blob'])
    def digest(node):
        payload=b''
        for name,value in sorted(node.items(),key=lambda item:(item[0]+('/' if isinstance(item[1],dict) else '')).encode()):
            mode,blob=('40000',digest(value)) if isinstance(value,dict) else value
            payload+=mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(blob)
        return hashlib.sha1(b'tree '+str(len(payload)).encode()+b'\0'+payload).hexdigest()
    return digest(tree)

def carrier(raw):
    value=doc(raw)
    if 'content' in value:
        parts=[v['text'] for v in value['content'] if v.get('type')=='text']
        assert len(parts)==1 and not value.get('isError',False)
        value=doc(parts[0])
    return value

def strict_owner(value):
    assert value['complete'] and value['observed_echild']
    assert not any(value[k] for k in ('errors','live_children_killed','remaining_direct_children'))
    assert value['cleanup_budget_seconds']==3

def exact_ref(name,path,row,physical_record=True):
    body=add(name,path,row)
    if physical_record and 'physical' in row:
        assert originals[name]['physical']==row['physical'],name
    return body

metadata_raw,_=regular(a.metadata)
assert hashlib.sha256(metadata_raw).hexdigest()==a.metadata_sha256
m=doc(metadata_raw)
assert m['schema']=='hepta.audit.returned319-complete-evidence-metadata-recovery.v3'
assert str(a.output)==m['output'] and not a.output.exists()
assert pin(regular(Path(__file__).resolve(strict=True))[0])==m['collector']['pin']
files={};originals={};total=0;inventories={}
a.output.mkdir(mode=0o700)
for name,row in m['supplied'].items():
    raw=base64.b64decode(row['base64'],validate=True)
    assert pin(raw)=={k:row[k] for k in ('bytes','sha256')};generated(name,raw)
for label,job in m['jobs'].items():
    status=carrier(files['authority/'+label+'-status.raw.json'])
    assert status['job_id']==job['id'] and status['state']=='succeeded' and status['exit_code']==0
    assert status['output_complete'] and status['output_durable'] and status['terminal_publication_confirmed'] and not status['timed_out']
launch=carrier(files['authority/native-launch.raw.json'])
assert launch['job']['id']==m['jobs']['native']['id'] and launch['job']['request_digest']==m['jobs']['native']['digest']
assert launch['job']['idempotency_key']==m['jobs']['native']['key']
process=carrier(files['authority/native-process-read.raw.json'])
assert process['job_id']==m['jobs']['native']['id']
for channel in ('stdout','stderr'):
    row=process[channel];raw=bytes.fromhex(row['bytes_hex'])
    assert row['offset']==0 and row['eof'] and row['next_offset']==row['size']==len(raw) and raw.decode()==row['text']
    generated('authority/native-process.'+channel,raw)
assert len(m['protocol'])==11
for name,row in m['protocol'].items():
    add('protocol/'+name,PROTOCOL/name,row)
    assert originals['protocol/'+name]['mode']==0o600
baseline=doc(files['protocol/returned-workspace-native-baseline-v1.json'])
assert baseline['source']==str(SOURCE) and baseline['output']==str(RUN)
assert baseline['head']==m['base_head'] and baseline['tree']==m['base_tree'] and baseline['parent']==m['base_parent']
for name,row in m['durable_originals'].items():add(name,Path(row['path']),row)
prep=doc(add('preparation/PREPARATION.json',ROOT/'PREPARATION.json',m['preparation']))
assert prep['passed'] and not prep['errors'] and prep['elapsed_seconds']<900 and prep['preparation_budget_seconds']==900
assert not prep['product_protocols_executed'] and prep['target_actual_HEAD_is_published_development_parent']
assert prep['private_parent_files']==9358 and prep['private_parent_bytes']==604161609
strict_owner(prep['post_environment_process_owner']);strict_owner(prep['terminal_process_owner'])
prep_maps=[('BASE-INPUTS-before.json','base_before'),('BASE-INPUTS-after.json','base_after'),('INPUTS-before.json','private_source_before'),('INPUTS-after.json','private_source_after'),
 ('DEVELOPMENT-INPUTS-before.json','development_source_before'),('DEVELOPMENT-INPUTS-after.json','development_source_after'),('DEVELOPMENT-INPUTS-final.json','development_source_final'),
 ('ORIGINAL-VENV-before.json','original_venv_before'),('ORIGINAL-VENV-after.json','original_venv_after'),('PRIVATE-VENV-before.json','private_venv_before'),('PRIVATE-VENV-after.json','private_venv_after')]
for name,key in prep_maps:add('preparation/'+name,ROOT/name,prep[key])
for name in ('environment.stdout','environment.stderr','COMMIT.raw'):add('preparation/'+name,ROOT/name)
for before,after in [('BASE-INPUTS-before.json','BASE-INPUTS-after.json'),('INPUTS-before.json','INPUTS-after.json'),('DEVELOPMENT-INPUTS-before.json','DEVELOPMENT-INPUTS-after.json'),
 ('DEVELOPMENT-INPUTS-before.json','DEVELOPMENT-INPUTS-final.json'),('ORIGINAL-VENV-before.json','ORIGINAL-VENV-after.json'),('PRIVATE-VENV-before.json','PRIVATE-VENV-after.json')]:
    assert files['preparation/'+before]==files['preparation/'+after]
result=doc(add('native/RESULT.json',RUN/'RESULT.json',m['native_result']))
assert result['passed'] and not result['errors'] and result['actual_methods']==319 and result['elapsed_seconds']<900
assert result['aggregate_budget_seconds']==900 and result['original_compile_seconds']==20 and result['nominal_call_seconds']==30
assert result['full_source_environment_products_unchanged']
for key in ('whole_language_selfhost_qualified','new_source_matching_cold','production_activated','github_actions_executed','old_259_are_tests_of_returned_owners','legacy_209_are_tests_of_resource_owners'):assert result[key] is False
labels=['00-environment','01-native-build','02-prior-native-cases','03-native-json-cases','04-native-nested-cases','05-native-resource-cases','06-native-returned-cases']
assert [x['label'] for x in result['steps']]==labels
all_ids=[];method_groups=[]
for index,step in enumerate(result['steps']):
    assert step['passed'] and step['returncode']==0 and not step['errors']
    assert doc(add('native/'+step['label']+'.RESULT.json',RUN/(step['label']+'.RESULT.json')))==step
    strict_owner(step['process_owner'])
    for channel in ('stdout','stderr'):
        row=step[channel];assert row['path']==str(RUN/(step['label']+'.'+channel))
        exact_ref('native/'+step['label']+'.'+channel,Path(row['path']),row)
    if index>=2:
        log=files['native/'+step['label']+'.stderr'].decode()
        ids=re.findall(r'^(test\S+) \(([^)]+)\) \.\.\. ok$',log,re.M);expected=[77,82,50,50,60][index-2]
        assert len(ids)==expected and len(set(ids))==expected and re.search(r'\nRan '+str(expected)+r' tests in [0-9.]+s\n\nOK\n?\Z',log)
        identifiers=[owner+'::'+method for method,owner in ids];all_ids.extend(identifiers)
        method_groups.append({'label':step['label'],'count':expected,'ids':identifiers})
strict_owner(result['terminal_process_owner']);assert len(all_ids)==len(set(all_ids))==319
maps={}
for stem,key in [('INPUTS','source'),('ENVIRONMENT','environment'),('PRODUCTS','products'),('BUILT','built_products')]:
    before=add('native/'+stem+'-before.json',RUN/(stem+'-before.json'),result[key+'_before'])
    after=add('native/'+stem+'-after.json',RUN/(stem+'-after.json'),result[key+'_after'])
    assert before==after;maps[stem]=doc(before)
base_capture=doc(add('native/BASE-before.json',RUN/'BASE-before.json',result['pristine_published_development_base']))
source_map=maps['INPUTS'];rows=source_map['files'];base_rows=base_capture['files']
assert source_map['head']==base_capture['head']==m['base_head'] and source_map['tree']==base_capture['tree']==m['base_tree']
assert source_map['parent']==base_capture['parent']==m['base_parent']
assert len(rows)==9372 and sum(x['bytes'] for x in rows.values())==605946454 and len(base_rows)==9358
assert set(rows)==set(base_rows)|set(baseline['new_files']) and set(base_rows).isdisjoint(baseline['new_files']) and len(baseline['new_files'])==14
assert source_map['staged']==base_capture['staged']=={n:{k:r[k] for k in ('git_mode','git_blob')} for n,r in base_rows.items()}
for name,row in base_rows.items():assert rows[name]==row
for name,row in baseline['new_files'].items():
    assert all(rows[name][k]==row[k] for k in ('bytes','sha256','git_blob')) and rows[name]['git_mode']=='100644' and rows[name]['mode']==0o644
assert logical_tree(base_rows)==m['base_tree'] and logical_tree(rows)==m['overlay_tree']
commit=files['protocol/DEVELOPMENT-BASE-COMMIT.reconstructed.raw']
assert pin(commit)==source_map['raw_commit']==baseline['raw_commit']
assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==m['base_head']
headers=commit.split(b'\n\n',1)[0].splitlines()
assert [x for x in headers if x.startswith(b'tree ')]==[b'tree '+m['base_tree'].encode()]
assert [x for x in headers if x.startswith(b'parent ')]==[b'parent '+m['base_parent'].encode()]

# The exact 113-path scope comes from the retained complete pre-run source
# review. Every body is also bound independently to the actual native full map.
# No older checkpoint draft is inferred to be current source by basename.
source_review=doc(files['reviews/ROOT-STATIC-PROTOCOL-REVIEW-v1.json'])
assert source_review['passed_static'] and source_review['selected_reference_bodies']==99 and source_review['new_source_bodies']==14
assert len(source_review['source_bodies'])==113 and set(baseline['new_files'])<=set(source_review['source_bodies'])
selected={}
for name,expected in source_review['source_bodies'].items():
    assert name in rows and {k:rows[name][k] for k in ('bytes','sha256')}==expected
    raw=exact_ref('source/'+name,SOURCE/name,rows[name])
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==rows[name]['git_blob']
    selected[name]=raw
assert len(selected)==113
for archive_name,count,expected in [('PUBLISHED-PARENT-34-SOURCE.tar.xz',34,base_rows),('returned-workspace-new-source-v1.tar.xz',14,baseline['new_files'])]:
    with tarfile.open(fileobj=io.BytesIO(files['protocol/'+archive_name]),mode='r:xz') as tar:
        members=tar.getmembers();assert len(members)==count and len({x.name for x in members})==count
        relative_names=[]
        for member in members:
            # Both independently retained archives use this exact transport
            # prefix. Preserve complete relative paths; no basename matching.
            assert member.isfile() and not member.sparse and member.name.startswith('development-source/')
            relative=member.name[len('development-source/'):]
            assert relative and PurePosixPath(relative).as_posix()==relative and not relative.startswith('/')
            assert '..' not in PurePosixPath(relative).parts and relative in expected and relative in rows
            assert relative not in relative_names;relative_names.append(relative)
            assert member.mode==(int(rows[relative]['git_mode'],8)&0o777)==rows[relative]['mode']
            raw=tar.extractfile(member).read();assert pin(raw)=={k:expected[relative][k] for k in ('bytes','sha256')}
            assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==rows[relative]['git_blob']
            assert raw==files['source/'+relative]
        assert len(relative_names)==count
        if count==14:assert set(relative_names)==set(baseline['new_files'])
assert names(RUN/'build')==sorted(maps['BUILT']) and len(maps['BUILT'])==115
inventories[str(RUN/'build')]=sorted(maps['BUILT'])
for name,row in maps['BUILT'].items():exact_ref('native/build/'+name,RUN/'build'/name,row)
# The old F2 tmp product path disappeared after the successful 319 run.
# Keep its actual original before/after maps. Copy the exact archived product
# bytes from the separately admitted recovery, recording its different path and
# physical identity rather than pretending that the old path remained live.
recovery_status=carrier(files['authority/product-recovery-preparation-status.raw.json'])
assert recovery_status['job_id']==m['product_recovery_job']['id'] and recovery_status['state']=='succeeded' and recovery_status['exit_code']==0
assert recovery_status['output_complete'] and recovery_status['output_durable'] and recovery_status['terminal_publication_confirmed'] and not recovery_status['timed_out']
recovery_launch=carrier(files['authority/product-recovery-preparation-launch.raw.json'])
assert recovery_launch['job']['id']==m['product_recovery_job']['id'] and recovery_launch['job']['request_digest']==m['product_recovery_job']['digest']
assert recovery_launch['job']['idempotency_key']==m['product_recovery_job']['key']
recovery=doc(files['product-recovery/PREPARATION.json'])
assert recovery['passed'] and recovery['product_executed'] is False and recovery['original_all_captured_bytes_physical_unchanged']
assert len(recovery['old_protocol_inputs'])==21 and len(recovery['unchanged_original_build_products'])==115
assert recovery['logical_tree']==m['overlay_tree'] and recovery['source_map']==result['source_before']
assert recovery['old_temporary_paths_restored'] is False and recovery['nominal_descriptor_derived'] is False
reference_archive,reference_archive_identity=regular(Path(recovery['archive']['path']))
assert pin(reference_archive)=={k:recovery['archive'][k] for k in ('bytes','sha256')}
recovery_rows=[]
assert set(maps['PRODUCTS'])==set(baseline['products'])=={'compiler','nominal'}
for name,row in maps['PRODUCTS'].items():
    assert {k:row[k] for k in ('path','bytes','sha256')}=={k:baseline['products'][name][k] for k in ('path','bytes','sha256')}
    filename='B3.flat' if name=='compiler' else 'hia-nominal-constructor'
    recovered=recovery['created'][filename]
    raw=exact_ref('original-product-bytes-from-sealed-archive/'+name,Path(recovered['path']),recovered)
    assert pin(raw)=={k:row[k] for k in ('bytes','sha256')}
    assert originals['original-product-bytes-from-sealed-archive/'+name]['mode']==baseline['products'][name]['mode']
    recovery_rows.append({'role':name,'original_runtime_path':row['path'],'original_runtime_physical':row['physical'],
                          'recovered_path':recovered['path'],'recovered_physical':recovered['physical'],
                          'archive_member':recovery['recovered_from_members'][name]['member'],'bytes_and_sha256':pin(raw)})
build=doc(files['native/build/BUILD-RESULT.json']);assert build['passed'] and len(build['native_compile_receipts'])==13
assert (build['legacy_native_compile_count'],build['resource_native_compile_count'],build['returned_native_compile_count'])==(6,3,4)
compile_rows=[]
for role,receipt in build['native_compile_receipts'].items():
    assert receipt['status']=='returned' and receipt['abi_status']==0 and receipt['source_unchanged'] and not receipt['forbidden_compiler_modules_loaded']
    assert receipt['image_sha256']==baseline['products']['compiler']['sha256'] and receipt['wall_elapsed_ns']<20_000_000_000
    assert receipt['limits']=={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576}
    h=receipt['workspace_header'];assert h['64']<=128 and h['80']<=1536 and h['112']<=8192
    rel=Path(receipt['produced_image']).relative_to(RUN/'build').as_posix();assert rel.endswith('.image.bin')
    prefix='native/build/'+rel[:-len('.image.bin')]
    image=files['native/build/'+rel];source=files[prefix+'.input.bin'];output=files[prefix+'.output.bin']
    assert pin(image)=={'bytes':receipt['produced_bytes'],'sha256':receipt['produced_sha256']}
    assert pin(source)=={'bytes':receipt['input_bytes'],'sha256':receipt['input_sha256']}
    assert len(output)==1048576 and hashlib.sha256(output).hexdigest()==receipt['output_sha256']
    assert output[:len(image)]==image and doc(files[prefix+'.receipt.json'])==receipt
    blob=hashlib.sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest()
    matched=[name for name,row in rows.items() if row['bytes']==len(source) and row['sha256']==receipt['input_sha256'] and row['git_blob']==blob]
    assert matched
    compile_rows.append({'role':role,'source_paths_in_full_9372_map':matched,'input':pin(source),'complete_output':pin(output),'image':pin(image),'functions':h['64'],'blocks':h['80'],'instructions':h['112'],'wall_elapsed_ns':receipt['wall_elapsed_ns']})
case_root=RUN/'case-observations';case_names=names(case_root);inventories[str(case_root)]=case_names
for name in case_names:add('cases/'+name,case_root/name)
reports={}
for name,count,key,scope in [('PRIOR',77,'prior_test_report','prior-77'),('JSON',82,'json_test_report','json-82'),('NESTED',50,'nested_test_report','nested-50'),('RESOURCE',50,'resource_test_report','resource-50'),('RETURNED',60,'returned_test_report','returned-60')]:
    value=doc(add('native/'+name+'-NATIVE-TESTS.json',RUN/(name+'-NATIVE-TESTS.json'),result[key]));reports[name]=value
    assert value['passed'] and value['tests_run']==count and not any(value[k] for k in ('failures','errors','skipped','expected_failures','unexpected_successes'))
    for case in value.get('cases',value.get('native_case_observations',[])):
        for filename,expected in case.get('captured_outputs',{}).items():
            archive_name='cases/'+scope+'/'+case['name']+'/'+filename
            assert archive_name in files and pin(files[archive_name])==expected
returned=reports['RETURNED'];cases=returned['cases']
assert len(cases)==51 and {x['name'] for x in cases}==set(baseline['expected_returned_case_names'])
assert {str(stage):sum(x['expected_stage']==stage for x in cases) for stage in (None,'framing','types','nominal')}=={'None':9,'framing':5,'types':7,'nominal':30}
assert sum('first_type_returncode' in x for x in cases)==46 and sum('function_returncode' in x for x in cases)==39
nominal_rows=[]
for case in cases:
    prefix='cases/returned-60/'+case['name']+'/'
    assert hashlib.sha256(files[prefix+'input.json']).hexdigest()==case['input_sha256']
    if case['expected_stage']=='nominal':
        expected=baseline['returned_exact_nominal_diagnostics'][case['name']]
        assert case['refusal']==expected['code']+': '+expected['message']
        capture=case['native_nominal_capture'];input_raw=files[prefix+'nominal-input.json']
        for channel in ('admission','diagnostic'):
            row=capture[channel];raw=files[prefix+'nominal-'+channel+'.stdout']
            assert row['returncode']==2 and row['leader_reaped'] and row['wall_seconds']<=30
            assert row['stdout_complete'] and row['stderr_complete'] and row['stderr_bytes']==0
            assert pin(input_raw)=={'bytes':row['stdin_bytes'],'sha256':row['stdin_sha256']} and row['stdin_written_bytes']==len(input_raw)
            assert pin(raw)=={'bytes':row['stdout_bytes'],'sha256':row['stdout_sha256']}
        assert not files[prefix+'nominal-admission.stdout']
        nominal_rows.append({'case':case['name'],'exact_refusal':case['refusal'],'input':pin(input_raw),'diagnostic_stdout':pin(files[prefix+'nominal-diagnostic.stdout'])})
    elif case['expected_stage'] is None:
        receipt=doc(files[prefix+'link-receipt.json'])
        assert receipt['nominal_profile']==4 and receipt['parameter_field_origins_checked_by_native_nominal_owner']
        assert [x['stage'] for x in receipt['stages']]==['framing','types','functions','materializer','nominal','exports','primitive']
        assert receipt['host_type_or_function_resolver'] is False
        assert pin(files[prefix+'linked-core.json'])=={'bytes':receipt['linked_core_bytes'],'sha256':receipt['linked_core_sha256']}
publication={'schema':'hepta.audit.returned-development-publication-materials.v1','sole_parent_for_future_commit':m['base_head'],'base_tree':m['base_tree'],'logical_tree':m['overlay_tree'],
 'files':9372,'bytes':605946454,'new_files':baseline['new_files'],'actual_native_methods':319,'actual_native_job':m['jobs']['native']['id'],
 'old259_are_tests_of_new_owners':False,'native_E2E_executed':False,'cold_qualified':False,'F5_delivery_qualified':False,'whole_language_qualified':False,
 'new_commit_or_ref_created_by_collector':False}
generated('publication/PUBLICATION-MATERIALS.json',encoded(publication))
review={'schema':'hepta.audit.returned319-complete-data-review.v1','passed':True,'job_id':m['jobs']['native']['id'],'native_result':m['native_result'],
 'actual_elapsed_seconds':result['elapsed_seconds'],'actual_unique_method_count':319,'method_groups':method_groups,'old_259_are_tests_of_returned_owners':False,
 'returned_cases':51,'returned_control_methods':9,'returned_control_observation_rows':len(returned['controls']),'returned_acceptances':9,'framing_refusals':5,'type_refusals':7,'exact_nominal_refusals':30,
 'eight_strict_native_owners':True,'two_preparation_owners':True,'source_files':9372,'source_bytes':605946454,'base_commit':m['base_head'],'logical_tree':m['overlay_tree'],
 'full_source_before_after_captured_maps_equal':True,'selected_complete_source_bodies':len(selected),'complete_115_built_files_copied':True,'complete_source_606MB_body_copied':False,
 'full_venv_bodies_copied':False,'environment_scope':'PRIVATE_VENV_AND_INTERPRETER_FILE_MAPS; NOT_ENTIRE_HOST_RUNTIME','complete_original_compiler_and_nominal_bytes_copied':True,
 'original_product_runtime_paths_fully_reread_at_collection':False,'product_runtime_before_after_maps_preserved':True,
 'product_recovery_rows':recovery_rows,'reference_evidence_archive':recovery['archive'],'reference_archive_body_copied':False,
 'reference_archive_complete_hash_reread':True,'restored_product_bytes_do_not_inherit_new_cold_qualification':True,
 'compile_count':13,'compile_rows':compile_rows,'new30_nominal_raw_input_output_rows':nominal_rows,'case_file_count':len(case_names),
 'all_existing_case_directory_files_copied':True,'historical_missing_stdin_stdout_canary_bytes_reconstructed':False,
 'source_maps':result['source_before'],'environment_maps':result['environment_before'],'product_maps':result['products_before'],'built_maps':result['built_products_before'],
 'raw_index_observation_only':True,'exact_original_protocol_inputs':11,'transport_sidecars_not_product_inputs':True,'original_transfer_carrier_lost_to_FS_reset':True,
 'cold_qualified':False,'new_machine_code_E2E_qualified':False,'F5_delivery_qualified':False,'single_executable_pipeline':False,'whole_language_qualified':False,'native_executed_by_collector':False}
review_raw=encoded(review)
with (a.output/'DATA-REVIEW.json').open('xb') as f:f.write(review_raw)
files['DATA-REVIEW.json']=review_raw
add('collector/collector.py',Path(__file__).resolve(strict=True),m['collector']['pin'])
add('collector/METADATA.json',a.metadata,{'bytes':len(metadata_raw),'sha256':a.metadata_sha256})
request_raw=add('collector/COLLECTION-REQUEST.json',Path(m['request']['path']))
request=doc(request_raw);assert request['idempotency_key']==m['request']['key'] and request['timeout_seconds']==210
assert request['args']==['-I','-B',m['collector']['path'],'--metadata',str(a.metadata),'--metadata-sha256',a.metadata_sha256,'--output',str(a.output)]
manifest={'schema':'hepta.audit.exact-original-evidence-archive.v1','files':originals,'original_members':len(originals),'data_review':pin(review_raw),
 'scope':'EXACT11_INPUTS;113_CURRENT_SOURCE;115_BUILT_FILES;ALL_ACTUAL_CASE_FILES;NATIVE0'}
manifest_raw=encoded(manifest)
with (a.output/'MANIFEST.json').open('xb') as f:f.write(manifest_raw)
files['MANIFEST.json']=manifest_raw
archive=a.output/'originals.tar.xz'
with archive.open('xb') as raw:
    with tarfile.open(fileobj=raw,mode='w:xz',preset=6) as tar:
        for name,data in sorted(files.items()):
            info=tarfile.TarInfo(name);info.size=len(data);info.mode=originals.get(name,{}).get('mode',0o444);info.mtime=0;info.uid=info.gid=0;tar.addfile(info,io.BytesIO(data))
with tarfile.open(archive,'r:xz') as tar:
    members=tar.getmembers();assert len(members)==len(files) and {x.name for x in members}==set(files)
    for member in members:
        assert member.isfile() and not member.sparse and member.size==len(files[member.name]) and member.mode==originals.get(member.name,{}).get('mode',0o444)
        assert tar.extractfile(member).read()==files[member.name]
for name,row in originals.items():
    if row['path'] is not None:
        raw,identity=regular(Path(row['path']));assert raw==files[name] and list(identity)==row['physical']
for path,expected in inventories.items():assert names(Path(path))==expected
reference_after,reference_after_identity=regular(Path(recovery['archive']['path']))
assert reference_after==reference_archive and reference_after_identity==reference_archive_identity
assert time.monotonic()<deadline
archive_raw,_=regular(archive,64<<20)
final={'schema':'hepta.audit.returned319-evidence-collection.v1','passed':True,'archive':{'path':str(archive),**pin(archive_raw)},'manifest':pin(manifest_raw),
 'data_review':pin(review_raw),'publication_materials':pin(files['publication/PUBLICATION-MATERIALS.json']),'archive_members':len(files),'original_members':len(originals),
 'uncompressed_bytes':sum(map(len,files.values())),'elapsed_seconds':time.monotonic()-started,'product_executed':False}
with (a.output/'RESULT.json').open('xb') as f:f.write(encoded(final))
print(json.dumps(final,sort_keys=True))
