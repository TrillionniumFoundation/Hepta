from pathlib import Path
import hashlib,json,stat,struct,tarfile
E=Path('/tmp/hia-typed-nested-record-e2e-96e358/complete-evidence-v1')
OLD=Path('/tmp/hia-typed-nested-record-development-96e358/native-protocol-v1/complete-evidence-v1/originals')
def strict(raw):
 def pairs(rows):
  d={}
  for k,v in rows:assert k not in d;d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def take(row):return {k:row[k] for k in ('bytes','sha256')}
def owner(row):
 assert row['complete'] and row['observed_echild'] and row['external_operator_unit_cleanup_required'] is False
 assert all(row[k]==[] for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'))
def gid(kind,raw):return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
archive=E/'originals.tar.xz';archive_pin=pin(archive.read_bytes())
assert archive_pin=={'bytes':2094836,'sha256':'cb0239323b2c3ffb92076d626ccd316b759a43b3435057c0a3dc9139e30dae85'}
with tarfile.open(archive) as t:
 members=t.getmembers();assert len(members)==len({x.name for x in members})==182
 assert all(x.isfile() and not x.name.startswith('/') and '..' not in Path(x.name).parts for x in members)
 bodies={x.name:t.extractfile(x).read() for x in members};modes={x.name:x.mode for x in members}
manifest=strict(bodies['MANIFEST.json']);assert manifest['original_members']==len(manifest['files'])==180
assert set(bodies)==set(manifest['files'])|{'MANIFEST.json','DATA-REVIEW.json'}
assert pin(bodies['MANIFEST.json'])=={'bytes':87697,'sha256':'20f8b35d39991c1d8faeb0e7791e8152b2d4c3d79697430c1cc21297a8b57205'}
assert sum(map(len,bodies.values()))==44777363
for name,row in manifest['files'].items():
 assert pin(bodies[name])==take(row),name
 assert modes[name]==row['mode'],name
 assert bodies[name]==(E/'originals'/name).read_bytes(),name
for name in ('MANIFEST.json','DATA-REVIEW.json'):assert bodies[name]==(E/name).read_bytes()
collector=strict((E/'RESULT.json').read_bytes());assert collector['passed'] and collector['product_executed'] is False
assert take(collector['archive'])==archive_pin and collector['manifest']==pin(bodies['MANIFEST.json']) and collector['data_review']==pin(bodies['DATA-REVIEW.json'])
r=strict(bodies['native/RESULT.json']);assert pin(bodies['native/RESULT.json'])=={'bytes':12403,'sha256':'89cdda95cae9908de68125087a6995bf9cd88b24381fd7f9ac831b27e33d0b14'}
assert r['passed'] and not r['errors'] and r['elapsed_seconds']==7.723456920590252<r['aggregate_budget_seconds']==300
assert r['original_compile_seconds']==r['actual_machine_call_seconds']==20 and r['nominal_call_seconds']==30
assert r['actual_functional_programs']==1 and r['actual_new_native_compile_calls']==3 and r['actual_argument']==r['actual_return_value']==42
assert r['source_case']=='three_module_nested_record' and r['entry_only_dynamic_export']==['main']
assert r['full_source_environment_products_unchanged'] and r['native_type_policy_before_erasure']
for flag in ('github_actions_executed','new_source_matching_cold','performance_or_ABI_research','production_activated','single_executable_pipeline','whole_language_selfhost_qualified'):assert r[flag] is False
for name,key in [('INPUTS','source'),('ENVIRONMENT','environment'),('PRODUCTS','products'),('PIPELINE','pipeline'),('SUPPORT','support')]:
 assert bodies['native/'+name+'-before.json']==bodies['native/'+name+'-after.json']
 assert pin(bodies['native/'+name+'-before.json'])==r[key+'_before']==r[key+'_after']
assert bodies['native/INPUTS-before.json']==(OLD/'native/INPUTS-before.json').read_bytes()
assert bodies['native/ENVIRONMENT-before.json']==(OLD/'native/ENVIRONMENT-before.json').read_bytes()
current=strict(bodies['native/INPUTS-before.json']);assert len(current['files'])==r['source_file_count']==9346
assert sum(row['bytes'] for row in current['files'].values())==r['source_bytes']==602010266
sources={name[7:]:raw for name,raw in bodies.items() if name.startswith('source/')};assert len(sources)==32
for name,raw in sources.items():
 assert pin(raw)==take(current['files'][name]) and gid('blob',raw)==current['files'][name]['git_blob']
 assert stat.S_ISREG(current['files'][name]['physical'][2]) and current['files'][name]['physical'][3]==1
assert len(r['steps'])==4
for step in r['steps']:
 assert step['passed'] and step['returncode']==0 and not step['errors'];owner(step['process_owner'])
 assert strict(bodies['native/'+step['label']+'.RESULT.json'])==step
 for stream in ('stdout','stderr'):assert pin(bodies['native/'+step['label']+'.'+stream])==take(step[stream])
owner(r['terminal_process_owner'])
prior=strict(bodies['native/PRODUCTS-before.json']);assert len(prior)==57
for name,row in prior.items():
 path='prior-products/'+name.replace(':','/');assert pin(bodies[path])==take(row)
 if name.startswith('nested209-build:'):
  assert bodies[path]==(OLD/'native/build'/name.split(':',1)[1]).read_bytes()
assert pin(bodies['prior-products/compiler'])=={'bytes':645560,'sha256':'0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'}
for name in ('SUPPORT','PIPELINE'):
 rows=strict(bodies['native/'+name+'-before.json'])
 for path,row in rows.items():assert pin(bodies['native/'+name.lower()+'/'+path])==take(row)
support=strict(bodies['native/support/SUPPORT-RESULT.json']);assert support['passed'] and support['fresh_cold'] is False and support['host_emitter_used'] is False and support['original_compile_seconds']==20
assert set(support['roles'])=={'frontend','shared-linker'}
pipeline=strict(bodies['native/pipeline/PIPELINE-RESULT.json']);assert pipeline['passed'] and pin(bodies['native/pipeline/PIPELINE-RESULT.json'])==r['native_pipeline_result']
limits={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576}
compile_pins={}
for role,prefix,suffix,receipt in [*( (name,'native/support/'+name,'.image.bin',row['native_compile_receipt']) for name,row in support['roles'].items()),('program','native/pipeline/compile/core-json-program','.o',pipeline['frontend_receipt']['native_compile_receipt'])]:
 assert strict(bodies[prefix+'.receipt.json'])==receipt
 request=strict(bodies[prefix+'.request.json']);inp=bodies[prefix+'.input.bin'];out=bodies[prefix+'.output.bin'];im=bodies[prefix+suffix]
 assert receipt['status']=='returned' and receipt['abi_status']==0 and receipt['forbidden_compiler_modules_loaded']==[] and receipt['source_unchanged']
 assert receipt['wall_elapsed_ns']<20*10**9 and receipt['limits']==limits
 assert request['capacity']==request['workspace_size']==len(out)==1048576 and request['workspace_fill']==0
 assert receipt['image_sha256']==request['image_sha256']==pin(bodies['prior-products/compiler'])['sha256']
 assert pin(inp)=={'bytes':receipt['input_bytes'],'sha256':receipt['input_sha256']}
 assert receipt['source_sha256']==request['source_sha256']==pin(inp)['sha256']
 assert pin(im)=={'bytes':receipt['produced_bytes'],'sha256':receipt['produced_sha256']}
 assert hashlib.sha256(out).hexdigest()==receipt['output_sha256'] and out[:len(im)]==im
 compile_pins[role]=pin(im)
 if role in support['roles']:
  row=support['roles'][role];assert pin(im)==row['image_pin'] and pin(inp)==row['source_pin']
  assert pin(bodies['native/support/'+role+'-manifest.json'])==row['manifest_pin']
  path=row['source'].removeprefix(r['source']+'/');assert path in sources and inp==sources[path]
assert pipeline['input']==pin(bodies['protocol/input-workspace.json'])=={'bytes':2487,'sha256':'bc0bda50371794e7dfcf1fddad529d5099e28162c0a2d256c14eac368785d568'}
assert pipeline['primitive_core']==pin(bodies['native/pipeline/primitive-core.json'])
assert take(pipeline['object'])==pin(bodies['native/pipeline/compile/core-json-program.o'])
assert take(pipeline['shared_library'])==pin(bodies['native/pipeline/record-example.so'])
assert pipeline['typed_link_receipt']==pin(bodies['native/pipeline/TYPED-LINK-RECEIPT.json'])
typed=strict(bodies['native/pipeline/TYPED-LINK-RECEIPT.json'])
assert typed['status']=='NATIVE_ADMITTED_UNPUBLISHED' and typed['native_type_identity_checked_before_erasure'] and typed['facts_captured_by_hia'] and typed['raw_json_decoded_by_hia']
assert typed['workspace_bytes']==pipeline['input']['bytes'] and typed['workspace_sha256']==pipeline['input']['sha256']
assert typed['linked_core_bytes']==pipeline['primitive_core']['bytes'] and typed['linked_core_sha256']==pipeline['primitive_core']['sha256']
for flag in ('host_json_value_graph','host_nominal_or_primitive_fallback','host_type_or_function_resolver','fresh_cold_qualified','production_activated','single_native_executable_pipeline'):assert typed[flag] is False
assert set(typed['native_owner_source_bindings'])=={'framing','types','functions','materializer','exports','primitive'}
for flag in ('native_json_frontend','native_machine_code_emission','native_shared_linker','native_type_identity_before_erasure'):assert pipeline[flag] is True
for flag in ('host_IR_resolver_or_emitter','system_C_compiler_or_linker','fresh_cold_qualified','single_executable_pipeline','whole_language_selfhost_qualified','production_activated'):assert pipeline[flag] is False
assert pipeline['native_linker_identity_before']==pipeline['native_linker_identity_after']
assert pipeline['object_inspection']=={'defined':['main'],'undefined':[]}
elf=bodies['native/pipeline/record-example.so'];assert elf[:7]==b'\x7fELF\x02\x01\x01'
eh=struct.unpack_from('<16sHHIQQQIHHHHHH',elf);assert eh[1:4]==(3,62,1) and eh[11]==64
shoff,shsize,shnum=eh[6],eh[11],eh[12];assert shoff+shsize*shnum<=len(elf)
sections=[struct.unpack_from('<IIQQQQIIQQ',elf,shoff+i*shsize) for i in range(shnum)]
exports=[];undefined=[]
for sh in sections:
 if sh[1]!=11:continue
 assert sh[9]==24 and sh[5]%24==0 and sh[6]<len(sections)
 st=sections[sh[6]];strings=elf[st[4]:st[4]+st[5]]
 for off in range(sh[4],sh[4]+sh[5],24):
  name,info,other,index,value,size=struct.unpack_from('<IBBHQQ',elf,off)
  assert name<len(strings)
  end=strings.find(b'\0',name);assert end>=name;s=strings[name:end].decode()
  if not s:continue
  if info>>4 in (1,2):
   (exports if index else undefined).append(s)
assert exports==['main'] and not undefined
actual=strict(bodies['native/EXECUTION-RESULT.json']);assert pin(bodies['native/EXECUTION-RESULT.json'])==r['actual_execution_result']
assert actual['passed'] and actual['returncode']==0 and actual['elapsed_seconds']<actual['execution_timeout_seconds']==20
assert pin(bodies['native/actual-call.stdout'])==actual['stdout'] and pin(bodies['native/actual-call.stderr'])==actual['stderr']
call=strict(bodies['native/actual-call.stdout']);assert call==actual['actual_call'] and call['passed']
assert call['actual_ctypes_machine_code_call'] and call['sealed_memfd'] and call['host_expected_value_is_not_an_interpreter_result']
assert call['argument']==call['actual']==call['expected']==42 and call['entry']=='main' and call['entry_signature']=='original scalar u64(u64)'
assert call['native_shared_library']==pin(elf) and call['private_library_exports_absent']==['read_leaf','read_box','visible_to_importers']
assert call['performance_measurement'] is False and call['standalone_process_executable'] is False
launch=strict(bodies['authority/native_launch_raw.json']);terminal=strict(bodies['authority/native_status_raw.json']);request=strict(bodies['protocol/NATIVE-REQUEST.json'])
assert launch['job']['id']==terminal['job_id']=='1a258fa81e6-e37d-2018f'
assert launch['job']['request_digest']=='f0699dbe87463e6bda58c31beffb846a1899462aa5a98db4033e81aef9472af1'
assert launch['job']['host']==request['host']=='ai395' and launch['reused'] is False and launch['launch']['ok']
for key in ('args','cwd','executable','idempotency_key'):assert launch['job'][key]==request[key]
assert request['timeout_seconds']==330 and terminal['state']=='succeeded' and terminal['exit_code']==0
assert terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed']
assert not terminal['cancelled'] and not terminal['timed_out'] and not terminal['automatic_retry']
assert all(v is None for v in terminal['log_errors'].values()) and not any(terminal['log_truncated'].values())
report={'schema':'hepta.audit.root-typed-nested-record-e2e-complete-readback.v1','passed_data_review':True,'archive':archive_pin,'manifest':pin(bodies['MANIFEST.json']),
 'complete_original_members':180,'complete_original_bytes':sum(len(bodies[x]) for x in manifest['files']),'archive_members':182,
 'complete_source_maps_read':9346,'selected_complete_source_bodies_read':32,'all57_prior_product_bodies_read':True,
 'three_compile_products_and_full_output_buffers_read':compile_pins,'shared_ELF':pin(elf),'independently_parsed_dynamic_exports':exports,
 'strict_process_owners':5,'aggregate_seconds':300,'actual_seconds':r['elapsed_seconds'],'each_compile_seconds':20,'nominal_seconds':30,'machine_call_seconds':20,
 'actual_functional_programs':1,'actual_argument_and_return':[42,42],'scope':'EXISTING_SCALAR_ABI_FUNCTIONAL_THREE_MODULE_NESTED_RECORD_E2E; COMPLETE_DATA_REVIEW',
 'not_claimed':['All 602010266 source body bytes read locally','New ABI research','Performance comparison','Fresh matching-source cold','Standalone process-entry executable','Single executable pipeline','Whole language or F5 product qualification','Production activation'],
 'new_product_execution':False}
out=E/'ROOT-COMPLETE-READBACK.json';raw=(json.dumps(report,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode();assert not out.exists();out.write_bytes(raw);print(json.dumps({'path':str(out),**pin(raw),'passed':True}))
