"""Read-only collection of the actual returned-loan machine-code E2E and its pre-product failure."""
from pathlib import Path, PurePosixPath
import argparse, base64, hashlib, io, json, os, re, stat, tarfile, time
p=argparse.ArgumentParser();p.add_argument('--metadata',type=Path,required=True);p.add_argument('--metadata-sha256',required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args();started=time.monotonic();deadline=started+180
ROOT=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-workspace-native-dev-recovery-v1')
SOURCE=ROOT/'source';PRIOR=ROOT/'native-component-v1'
RUN=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-record-e2e-recovery-v2')
OLD_RUN=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-record-e2e-recovery-v1')
PROTOCOL=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-record-e2e-protocol-recovery-v1')
RECOVERY=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-record-e2e-products-recovery-v2')
NATIVE_PROTOCOL=Path('/home/qq/hia-audit-96e358051fdd-verifier-returned-workspace-protocol-recovery-v1')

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
m=doc(metadata_raw);assert m['schema']=='hepta.audit.returned-e2e-complete-collection-metadata.v1'
assert m['output']==str(a.output) and not a.output.exists()
assert pin(regular(Path(__file__).resolve(strict=True))[0])==m['collector']['pin']
files={};originals={};total=0;inventories={};directories={}
a.output.mkdir(mode=0o700)
for name,row in m['supplied'].items():
    raw=base64.b64decode(row['base64'],validate=True)
    assert pin(raw)=={k:row[k] for k in ('bytes','sha256')};generated(name,raw)
for label,job in m['jobs'].items():
    status=carrier(files['authority/'+label+'-status.original.json'])
    assert status['job_id']==job['id'] and status['state']==job['state'] and status['exit_code']==job['exit_code']
    assert status['output_complete'] and status['output_durable'] and status['terminal_publication_confirmed'] and not status['timed_out']
    launch=carrier(files['authority/'+label+'-launch.original.json'])
    assert launch['job']['id']==job['id'] and launch['job']['idempotency_key']==job['key'] and launch['job']['request_digest']==job['digest']
    if 'authority/'+label+'-process.original.json' in files:
        process=carrier(files['authority/'+label+'-process.original.json']);assert process['job_id']==job['id']
        for channel in ('stdout','stderr'):
            row=process[channel];raw=bytes.fromhex(row['bytes_hex'])
            assert row['offset']==0 and row['eof'] and row['next_offset']==row['size']==len(raw) and row['text']==raw.decode()
            generated('authority/'+label+'.'+channel,raw)
for name,row in m['originals'].items():add(name,Path(row['path']),row)
prep=doc(files['preparation/original/PREPARATION.json'])
recovery=doc(files['preparation/product-recovery/PREPARATION.json'])
assert prep['passed'] and not prep['product_executed'] and prep['budget_seconds']==120 and prep['elapsed_seconds']<120
assert prep['input_count']==21 and prep['original_all_bytes_physical_unchanged']
assert prep['all_new_files_0600_uid_gid1000_single_link'] and prep['all_new_directories_0700_uid_gid1000']
assert recovery['passed'] and not recovery['product_executed'] and recovery['budget_seconds']==120 and recovery['elapsed_seconds']<120
assert recovery['original_all_captured_bytes_physical_unchanged'] and recovery['old_temporary_paths_restored'] is False
assert recovery['nominal_descriptor_derived'] is False and recovery['prior_component_unchanged']
assert len(recovery['old_protocol_inputs'])==len(prep['inputs'])==21
for name,row in recovery['old_protocol_inputs'].items():
    assert row==prep['inputs'][name] and row['path']==str(PROTOCOL/name)
    exact_ref('protocol/original21/'+name,PROTOCOL/name,row)
    assert originals['protocol/original21/'+name]['mode']==0o600
for name in prep['directories']:
    path=Path(name);s=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700
    assert s.st_uid==s.st_gid==1000;directories[name]=list(physical(s))
for name,row in recovery['created'].items():
    assert row['path']==str(RECOVERY/name)
    exact_ref('protocol/product-recovery/'+name,RECOVERY/name,row)
baseline=doc(files['protocol/product-recovery/BASELINE.json'])
request=doc(files['protocol/product-recovery/NATIVE-REQUEST.json'])
assert baseline['output']==str(RUN) and baseline['source']==str(SOURCE)
assert baseline['budgets']=={'actual_machine_call_seconds':20,'aggregate_seconds':300,'each_nominal_subprocess_seconds':30,'each_original_native_compile_seconds':20,'process_cleanup_seconds':3,'supervisor_seconds':330}
assert request['idempotency_key']==m['jobs']['native-v2']['key'] and request['timeout_seconds']==330
assert request['args']==['-I','-B',str(PROTOCOL/'returned-record-e2e-owner-v1.py'),'--baseline',str(RECOVERY/'BASELINE.json'),'--baseline-sha256',pin(files['protocol/product-recovery/BASELINE.json'])['sha256'],'--runner-sha256',pin(files['protocol/original21/returned-record-e2e-owner-v1.py'])['sha256']]
assert baseline['component_driver']['sha256']==pin(files['protocol/original21/returned-record-e2e-component-v1.py'])['sha256']
assert baseline['head']==m['head'] and baseline['tree']==m['tree'] and baseline['parent']==m['parent']
result=doc(add('current/RESULT.json',RUN/'RESULT.json',m['result']))
assert result['passed'] and not result['errors'] and result['elapsed_seconds']<300 and result['full_source_environment_products_unchanged']
assert (result['aggregate_budget_seconds'],result['original_compile_seconds'],result['nominal_call_seconds'],result['actual_machine_call_seconds'])==(300,20,30,20)
assert (result['actual_new_native_compile_calls'],result['actual_functional_programs'],result['native_refused_programs'])==(3,1,2)
assert result['actual_argument']==result['actual_return_value']==42
for key in ('new_source_matching_cold','whole_language_selfhost_qualified','production_activated','github_actions_executed','single_executable_pipeline','performance_or_ABI_research'):assert result[key] is False
labels=['00-environment','01-support-native-compiles','02-typed-json-to-native-ELF','03-actual-native-entry']
assert [row['label'] for row in result['steps']]==labels
for row in result['steps']:
    assert row['passed'] and row['returncode']==0 and not row['errors'];strict_owner(row['process_owner'])
    assert doc(add('current/'+row['label']+'.RESULT.json',RUN/(row['label']+'.RESULT.json')))==row
    for channel in ('stdout','stderr'):
        stream=row[channel];assert stream['path']==str(RUN/(row['label']+'.'+channel))
        exact_ref('current/'+row['label']+'.'+channel,Path(stream['path']),stream)
strict_owner(result['terminal_process_owner'])
maps={}
for stem,key in [('INPUTS','source'),('ENVIRONMENT','environment'),('PRODUCTS','products'),('SUPPORT','support'),('PIPELINE','pipeline')]:
    before=add('current/'+stem+'-before.json',RUN/(stem+'-before.json'),result[key+'_before'])
    after=add('current/'+stem+'-after.json',RUN/(stem+'-after.json'),result[key+'_after'])
    assert before==after;maps[stem]=doc(before)
source_map=maps['INPUTS'];rows=source_map['files']
assert (source_map['head'],source_map['tree'],source_map['parent'])==(m['head'],m['tree'],m['parent'])
assert len(rows)==9372 and sum(x['bytes'] for x in rows.values())==605946454
base=doc(add('source-authority/DEVELOPMENT-INPUTS-before.json',Path(baseline['original_map']['path']),baseline['original_map']))
base_rows={x['path']:x for x in base['files']};assert len(base_rows)==9358
assert len(baseline['new_files'])==14 and set(rows)==set(base_rows)|set(baseline['new_files']) and set(base_rows).isdisjoint(baseline['new_files'])
for name,row in base_rows.items():assert all(rows[name][k]==row[k] for k in ('bytes','sha256','mode','git_blob','git_mode'))
for name,row in baseline['new_files'].items():assert all(rows[name][k]==row[k] for k in ('bytes','sha256','git_blob'))
assert source_map['staged']=={n:{k:r[k] for k in ('git_mode','git_blob')} for n,r in base_rows.items()}
assert logical_tree(base_rows)==m['tree'] and logical_tree(rows)==m['logical_tree']
commit=add('source-authority/DEVELOPMENT-BASE-COMMIT.reconstructed.raw',NATIVE_PROTOCOL/'DEVELOPMENT-BASE-COMMIT.reconstructed.raw',baseline['raw_commit'])
assert source_map['raw_commit']==pin(commit) and hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest()==m['head']
headers=commit.split(b'\n\n',1)[0].splitlines()
assert [x for x in headers if x.startswith(b'tree ')]==[b'tree '+m['tree'].encode()]
assert [x for x in headers if x.startswith(b'parent ')]==[b'parent '+m['parent'].encode()]
assert set(maps['PRODUCTS'])==set(baseline['products']) and len(maps['PRODUCTS'])==117
for name,row in maps['PRODUCTS'].items():
    assert all(row[k]==baseline['products'][name][k] for k in ('path','bytes','sha256'))
    exact_ref('prior-products/'+name,Path(row['path']),row)
    assert originals['prior-products/'+name]['mode']==baseline['products'][name]['mode']
assert len(recovery['unchanged_original_build_products'])==115
assert all(name.startswith('returned319-build:') for name in recovery['unchanged_original_build_products'])
prior_build_names=sorted(name.removeprefix('returned319-build:') for name in recovery['unchanged_original_build_products'])
assert len(set(prior_build_names))==115 and names(PRIOR/'build')==prior_build_names
inventories[str(PRIOR/'build')]=prior_build_names
for name,row in recovery['unchanged_original_build_products'].items():
    assert maps['PRODUCTS'][name]==row
assert set(recovery['created'])=={'B3.flat','hia-nominal-constructor','BASELINE.json','NATIVE-REQUEST.json'}
for name,row in recovery['created'].items():
    if name in ('B3.flat','hia-nominal-constructor'):
        role='compiler' if name=='B3.flat' else 'nominal'
        assert files['protocol/product-recovery/'+name]==files['prior-products/'+role]
for directory,count in [('support',17),('pipeline',26)]:
    selected=maps[directory.upper()]
    assert len(selected)==count and names(RUN/directory)==sorted(selected)
    inventories[str(RUN/directory)]=sorted(selected)
    for name,row in selected.items():exact_ref('current/'+directory+'/'+name,RUN/directory/name,row)
execution=doc(add('current/EXECUTION-RESULT.json',RUN/'EXECUTION-RESULT.json',result['actual_execution_result']))
for channel in ('stdout','stderr'):add('current/actual-call.'+channel,RUN/('actual-call.'+channel),execution[channel])
call=doc(files['current/actual-call.stdout'])
assert execution['passed'] and execution['returncode']==0 and execution['execution_timeout_seconds']==20 and execution['elapsed_seconds']<20
assert execution['actual_call']==call and call['passed'] and call['actual_ctypes_machine_code_call'] and call['sealed_memfd']
assert call['argument']==call['actual']==call['expected']==42 and call['entry']=='main'
assert call['private_library_exports_absent']==baseline['expected_absent_library_exports'] and not call['standalone_process_executable']
pipeline=doc(files['current/pipeline/PIPELINE-RESULT.json'])
assert pin(files['current/pipeline/PIPELINE-RESULT.json'])==result['native_pipeline_result'] and pipeline['passed']
assert pipeline['object_inspection']=={'defined':['main'],'undefined':['calloc','free']}
inspection=doc(files['current/pipeline/LINKED-ELF-INSPECTION.json']);assert pipeline['shared_elf_inspection']==inspection
assert inspection['dynamic_exports']==['main'] and inspection['unresolved_imports']==['calloc','free'] and inspection['kind']=='ET_DYN' and inspection['machine']==62
assert inspection['source_exports_rechecked'] and pipeline['external_allocator_and_dynamic_loader_in_trusted_runtime']
assert pipeline['external_allocator_imports']==['calloc','free']
for key in ('host_IR_resolver_or_emitter','system_C_compiler_or_linker','freestanding_allocation','fresh_cold_qualified','whole_language_selfhost_qualified','production_activated','single_executable_pipeline'):assert pipeline[key] is False
assert files['current/pipeline/linked-unadmitted.bin']==files['current/pipeline/record-example.so']
assert pin(files['current/pipeline/record-example.so'])==call['native_shared_library']=={k:pipeline['shared_library'][k] for k in ('bytes','sha256')}
assert pin(files['current/pipeline/linked-unadmitted.bin'])=={k:pipeline['unadmitted_evidence'][k] for k in ('bytes','sha256')}
assert pipeline['native_linker_identity_before']==pipeline['native_linker_identity_after']
refusal=doc(files['current/pipeline/RETURNED-REFUSAL-RESULT.json'])
assert pin(files['current/pipeline/RETURNED-REFUSAL-RESULT.json'])==result['returned_refusal_result']==pipeline['returned_refusal_result']
assert refusal['passed'] and refusal['all_refused_before_program_compile'] and refusal['native_refused_programs']==2 and len(refusal['cases'])==2
expected_errors={'local_owned_storage_cannot_escape_as_parameter_loan':'returned loan must be its declared parameter or a direct child','caller_cannot_drop_owner_while_returned_mutable_is_live':'owner moved/dropped/returned while borrowed'}
assert {x['case'] for x in refusal['cases']}==set(expected_errors)
for case in refusal['cases']:
    name=case['case'];prefix='current/pipeline/refusal-'+name+'/'
    assert case['passed'] and case['stage']=='nominal' and case['exact_native_stdin_and_stdout_retained']
    assert case['expected_diagnostic']=={'code':'E_HIA_LOAN','message':expected_errors[name]}
    assert case['actual_refusal']=='E_HIA_LOAN: '+expected_errors[name]
    assert not case['program_compile_started'] and not case['object_or_library_created']
    assert case['native_capture']['executable_sha256']==baseline['products']['nominal']['sha256']
    for channel in ('admission','diagnostic'):
        capture=case['native_capture'][channel];raw=files[prefix+'nominal-'+channel+'.stdout']
        assert capture['returncode']==2 and capture['leader_reaped'] and capture['stdout_complete'] and capture['stderr_complete'] and capture['stderr_bytes']==0
        assert capture['wall_seconds']<30 and not capture['runtime_executable_dependencies']
        assert pin(raw)=={'bytes':capture['stdout_bytes'],'sha256':capture['stdout_sha256']}
        assert pin(files[prefix+'nominal-input.json'])=={'bytes':capture['stdin_bytes'],'sha256':capture['stdin_sha256']} and capture['stdin_written_bytes']==capture['stdin_bytes']
    assert not files[prefix+'nominal-admission.stdout']
typed=doc(files['current/pipeline/TYPED-LINK-RECEIPT.json'])
assert pin(files['current/pipeline/TYPED-LINK-RECEIPT.json'])==pipeline['typed_link_receipt']
assert typed['status']=='NATIVE_ADMITTED_UNPUBLISHED' and typed['native_type_identity_checked_before_erasure']
assert typed['nominal_profile']==4 and typed['parameter_field_origins_checked_by_native_nominal_owner']
assert [x['stage'] for x in typed['stages']]==['framing','types','functions','materializer','nominal','exports','primitive']
for key in ('host_json_value_graph','host_type_or_function_resolver','host_nominal_or_primitive_fallback'):assert typed[key] is False
assert pin(files['current/pipeline/primitive-core.json'])=={'bytes':typed['linked_core_bytes'],'sha256':typed['linked_core_sha256']}==pipeline['primitive_core']
nominal=typed['nominal_owner'];capture=nominal['capture']
assert capture['returncode']==0 and capture['leader_reaped'] and capture['stdout_complete'] and capture['stderr_complete'] and capture['stderr_bytes']==0 and capture['wall_seconds']<30
assert nominal['executable_sha256']==baseline['products']['nominal']['sha256'] and nominal['compiler_sha256']==baseline['products']['compiler']['sha256']
assert not nominal['host_semantic_fallback'] and nominal['kernel_executable_seals']==15
assert pin(files['current/pipeline/positive-nominal/nominal-input.json'])=={'bytes':capture['stdin_bytes'],'sha256':capture['stdin_sha256']}
assert pin(files['current/pipeline/positive-nominal/nominal-admission.stdout'])=={'bytes':capture['stdout_bytes'],'sha256':capture['stdout_sha256']}
actual_component=doc(files['prior-products/returned319-build:returned-component.json'])
assert actual_component['nominal']==str(PRIOR/'build/nominal/manifest.json')
nominal_manifest=doc(files['prior-products/returned319-build:nominal/manifest.json'])
assert nominal_manifest['executable_path']=='hia-nominal-constructor'
assert recovery['actual_selected_nominal']['path']==str(PRIOR/'build/nominal/hia-nominal-constructor')
assert files['prior-products/returned319-build:nominal/hia-nominal-constructor']==files['prior-products/nominal']
assert len(m['source_bodies'])==148
for name,expected in m['source_bodies'].items():
    assert name in rows and {k:rows[name][k] for k in ('bytes','sha256')}=={k:expected[k] for k in ('bytes','sha256')}
    raw=exact_ref('source/'+name,SOURCE/name,rows[name])
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==rows[name]['git_blob']
assert set(baseline['new_files'])<=set(m['source_bodies'])
for name,sha in nominal['source_sha256'].items():assert rows[name]['sha256']==sha and 'source/'+name in files
assert set(typed['native_owner_source_bindings'])=={'framing','types','functions','materializer','exports','primitive'}
for role,row in typed['native_owner_source_bindings'].items():
    name=Path(row['source_path']).relative_to(SOURCE).as_posix();actual=rows[name];v=actual['physical']
    assert row['source_bytes']==actual['bytes'] and row['source_sha256']==row['admitted_source_sha256']==actual['sha256']
    assert row['source_physical']==[v[0],v[1],v[2],v[4],v[3],*v[6:]]
    assert any(value['sha256']==row['image_sha256'] and name.endswith('.image.bin') for name,value in maps['PRODUCTS'].items())
limits={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576}
receipts={}
for prefix,role,suffix in [('support','frontend','.image.bin'),('support','shared-linker','.image.bin'),('pipeline/compile','core-json-program','.o')]:
    at='current/'+prefix+'/'+role;receipt=doc(files[at+'.receipt.json']);receipts[role]=receipt
    assert receipt['status']=='returned' and receipt['source_unchanged'] and not receipt['forbidden_compiler_modules_loaded']
    assert receipt['abi_status']==0 and receipt['limits']==limits and receipt['image_sha256']==baseline['products']['compiler']['sha256']
    assert receipt['wall_elapsed_ns']<20_000_000_000
    assert receipt['workspace_header']['64']<=128 and receipt['workspace_header']['80']<=1536 and receipt['workspace_header']['112']<=8192
    assert pin(files[at+'.input.bin'])=={'bytes':receipt['input_bytes'],'sha256':receipt['input_sha256']}
    assert pin(files[at+'.output.bin'])=={'bytes':1048576,'sha256':receipt['output_sha256']}
    assert pin(files[at+suffix])=={'bytes':receipt['produced_bytes'],'sha256':receipt['produced_sha256']}
    assert files[at+'.output.bin'][:receipt['produced_bytes']]==files[at+suffix]
assert pipeline['frontend_receipt']['native_compile_receipt']==receipts['core-json-program']
assert pipeline['frontend_receipt']['Python_payload_decoder_or_Core_verifier_used'] is False
failed=doc(add('history/native-v1/RESULT.json',OLD_RUN/'RESULT.json',m['failed_result']))
assert not failed['passed'] and failed['steps']==[] and failed['errors'] and failed['elapsed_seconds']<300
strict_owner(failed['terminal_process_owner'])
for stem,key in [('INPUTS','source'),('ENVIRONMENT','environment')]:
    before=add('history/native-v1/'+stem+'-before.json',OLD_RUN/(stem+'-before.json'),failed[key+'_before'])
    after=add('history/native-v1/failure_'+key+'_after.json',OLD_RUN/('failure_'+key+'_after.json'),failed['failure_'+key+'_after'])
    assert before==after==files['current/'+stem+'-before.json']
assert not (OLD_RUN/'01-support-native-compiles.RESULT.json').exists()
assert not (OLD_RUN/'EXECUTION-RESULT.json').exists()
assert any('FileNotFoundError' in str(x) for x in failed['errors'])
reference_archive,reference_identity=regular(Path(recovery['archive']['path']))
assert pin(reference_archive)=={k:recovery['archive'][k] for k in ('bytes','sha256')}
summary={'schema':'hepta.audit.returned-loan-machine-e2e-complete-data-review.v1','passed':True,'actual_native_job':m['jobs']['native-v2'],
 'actual_native_result':m['result'],'elapsed_seconds':result['elapsed_seconds'],'one_machine_code_program':True,'argument':42,'actual':42,
 'two_exact_nominal_refusals_before_compile':expected_errors,'positive_and_two_refusal_raw_stdin_stdout_copied':True,
 'four_phase_owners_and_terminal_echild':True,'three_original_compile_receipts_and_full_1MiB_outputs':True,
 'compiled_object':pin(files['current/pipeline/compile/core-json-program.o']),'raw_unadmitted_and_admitted_ELF_equal':True,
 'shared_elf':pin(files['current/pipeline/record-example.so']),'actual_call_raw_stdout_copied':True,
 'dynamic_exports':['main'],'undefined_imports':['calloc','free'],'existing_allocator_loader_in_TCB':True,
 'old21_inputs_exact_full_bytes_physical':True,'new_product_recovery4_exact_full_bytes_physical':True,
 'source_files':9372,'source_bytes':605946454,'source_actual_HEAD':m['head'],'source_actual_tree':m['tree'],'source_overlay_logical_tree':m['logical_tree'],
 'complete_source_before_after_maps_equal':True,'complete_source_body_copied':False,'selected_complete_source_bodies':148,
 'environment_before_after_maps_equal':True,'full_environment_bodies_copied':False,
 'prior_products_full_bodies':117,'support_complete_files':17,'pipeline_complete_files':26,
 'old_tmp_paths_recreated':False,'old_product_byte_recovery_uses_explicit_new_physical_identity':True,
 'original_v1_preproduct_failure_preserved':True,'original_native_v1_failure_not_reclassified':True,
 'reference_archive_body_copied':False,'reference_archive_whole_bytes_hash_reread':True,
 'raw_index_observation_only':True,'source_paths_full_domain_not_basename_matched':True,
 'protocol_scope':'EXACT_ORIGINAL21_PLUS_SELECTED_RECOVERY4; TRANSPORT_SIDECARS_NOT_PRODUCT_INPUTS',
 'directory_scope':'PROTOCOL_DIRECTORIES_KIND_MODE_UID_AND_FULL_PHYSICAL_BEFORE_AFTER; EXACT_BUILD_SUPPORT_PIPELINE_MEMBER_SETS',
 'native_executed_by_collector':False,'new_cold_qualification':False,'F5_delivery_qualification':False,'whole_language_qualification':False,'single_executable_pipeline':False,'performance_or_new_ABI_qualification':False}
summary_raw=encoded(summary)
with (a.output/'DATA-REVIEW.json').open('xb') as f:f.write(summary_raw)
files['DATA-REVIEW.json']=summary_raw
add('collector/collector.py',Path(__file__).resolve(strict=True),m['collector']['pin'])
add('collector/METADATA.json',a.metadata,{'bytes':len(metadata_raw),'sha256':a.metadata_sha256})
collect_request=doc(add('collector/COLLECTION-REQUEST.json',Path(m['request']['path'])))
assert collect_request['idempotency_key']==m['request']['key'] and collect_request['timeout_seconds']==210
assert collect_request['args']==['-I','-B',m['collector']['path'],'--metadata',str(a.metadata),'--metadata-sha256',a.metadata_sha256,'--output',str(a.output)]
manifest={'schema':'hepta.audit.exact-original-evidence-archive.v1','files':originals,'original_members':len(originals),'data_review':pin(summary_raw),
 'scope':'RETURNED_MACHINE_E2E1_PLUS2REFUSALS; ORIGINAL_FAILURE_AND_RECOVERY; 148SOURCE;117PRIOR;17SUPPORT;26PIPELINE'}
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
for path,identity in directories.items():
    s=Path(path).lstat();assert list(physical(s))==identity and stat.S_ISDIR(s.st_mode) and Path(path).resolve(strict=True)==Path(path)
reference_after,reference_after_identity=regular(Path(recovery['archive']['path']))
assert reference_after==reference_archive and reference_after_identity==reference_identity
assert time.monotonic()<deadline
archive_raw,_=regular(archive,64<<20)
final={'schema':'hepta.audit.returned-e2e-evidence-collection.v1','passed':True,'archive':{'path':str(archive),**pin(archive_raw)},
 'manifest':pin(manifest_raw),'data_review':pin(summary_raw),'archive_members':len(files),'original_members':len(originals),
 'uncompressed_bytes':sum(map(len,files.values())),'elapsed_seconds':time.monotonic()-started,'product_executed':False}
with (a.output/'RESULT.json').open('xb') as f:f.write(encoded(final))
print(json.dumps(final,sort_keys=True))
