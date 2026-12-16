"""Read fixed original prepare data; no project imports or subprocesses."""
from pathlib import Path
import ast, gzip, hashlib, io, json, stat, struct, traceback, zipfile
ROOT=Path('/tmp/runtime-private-header-normal1919-result-49834292719')
ARCHIVE=ROOT/'original.zip'
EXPECTED_SHA='06226bc127ec96b5a2a64c0e74b4e58bc4a730dd7b7a566bdcd5c939a5423b72'
EXPECTED_BYTES=30009026
RUN_ID=49834292719
JOB_ID=153550373436
ARTIFACT_ID=17016978788
MEMBER_COUNT=108
SOURCE_COUNT=11463
SOURCE_BYTES=714015403
RUNNER='88d1e651610b23f2f21c95c7f5935b196dfe6a42'
RUNNER_TREE='ceadeaebc0c23cf8ceb0ce7eec270742fd922f93'
OBSERVER_BLOB='f7c4f03ba5056505bbec27d8136223263d42031d'
SOURCE='188b63b545d58d63db9e32061e982fd922ded3ed'
TREE='74bf6f836d1ea6b94f4cef349d5264c8f8bd14ac'
OWNER='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
CONTRACT='docs/HIA_SELFHOST_CORE_SUPPORT.json'
LABELS=['release-source-dependencies','release-stage-recipes','worker-native-authority',
 'source-qualification-phases','native-contract-producer','worker-native-authority-check',
 'source_release_cold_admit-check','cold_report_admit-check','release-stage-recipes-check',
 'source-qualification-phases-check','release-contract-check']
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def content_pin(raw):return {k:v for k,v in pin(raw).items() if k!='git_blob'}
def decode(raw):
 def unique(pairs):
  result={}
  for k,v in pairs:
   assert k not in result,k
   result[k]=v
  return result
 return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def tree(rows):
 root={}
 for row in rows:
  parts=row['path'].split('/');d=root
  assert all(p not in ('','.','..') for p in parts)
  for name in parts[:-1]:d=d.setdefault(name,{})
  assert parts[-1] not in d
  d[parts[-1]]=(row['mode'],row['git_blob'])
 def digest(d):
  members=[]
  for name,value in d.items():
   directory=isinstance(value,dict)
   mode,sha=('40000',digest(value)) if directory else value
   members.append((name.encode()+(b'/' if directory else b''),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
  raw=b''.join(v for k,v in sorted(members))
  return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 return digest(root)
def source_manifest(raw):
 assert raw[:8]==b'HIASXM01'
 count,version,res=struct.unpack_from('<3Q',raw,8);assert version==1 and res==0
 cur=32;result={};previous=''
 for unused in range(count):
  n,size=struct.unpack_from('<2Q',raw,cur);sha=raw[cur+16:cur+48].hex();cur+=48
  name=raw[cur:cur+n].decode('ascii');cur+=n
  assert name>previous and name not in result
  result[name]=dict(bytes=size,sha256=sha);previous=name
 assert cur==len(raw)
 return result
def index_rows(raw):
 assert raw[:4]==b'DIRC' and struct.unpack_from('>I',raw,4)[0]==2
 assert hashlib.sha1(raw[:-20]).digest()==raw[-20:]
 count=struct.unpack_from('>I',raw,8)[0];cur=12;rows=[]
 for unused in range(count):
  start=cur;fields=struct.unpack_from('>10I',raw,cur);sha=raw[cur+40:cur+60].hex()
  flags=struct.unpack_from('>H',raw,cur+60)[0];assert flags&0xf000==0
  end=raw.index(b'\0',cur+62);name=raw[cur+62:end].decode('utf-8')
  assert flags==min(len(name.encode()),4095)
  cur=start+((end+1-start+7)//8)*8
  assert not any(raw[end:cur])
  rows.append(dict(path=name,mode=format(fields[6],'o'),git_blob=sha))
 extensions=[]
 while cur<len(raw)-20:
  signature=raw[cur:cur+4];size=struct.unpack_from('>I',raw,cur+4)[0];cur+=8
  assert signature==b'TREE' and cur+size<=len(raw)-20
  extensions.append(dict(signature=signature.decode(),**pin(raw[cur:cur+size])))
  cur+=size
 assert cur==len(raw)-20
 return rows,extensions

report={'schema':'hepta.private-header-core-pipeline-normal-prepare-original-data.v1','status':'RUNNING',
 'source':SOURCE,'run':RUN_ID,'job':JOB_ID,'artifact':ARTIFACT_ID,
 'new_product_execution':False,'project_imports':False,'whole_cold_qualified':False,
 'installation_qualified':False,'source_control_qualification_transferred':False,
 'source_maps_are_original_content_and_mode_observations':True,
 'new_local_physical_source_observation':False}
try:
 assert type(EXPECTED_SHA) is str and len(EXPECTED_SHA)==64
 assert all(type(value) is int and value>0 for value in (EXPECTED_BYTES,RUN_ID,JOB_ID,ARTIFACT_ID,MEMBER_COUNT))
 original_stat=ARCHIVE.stat();raw=ARCHIVE.read_bytes()
 assert len(raw)==EXPECTED_BYTES and pin(raw)['sha256']==EXPECTED_SHA
 report['archive']=pin(raw)
 z=zipfile.ZipFile(io.BytesIO(raw));members={}
 for info in z.infolist():
  assert info.filename not in members and not info.is_dir()
  assert not info.filename.startswith('/') and all(p not in ('','.','..') for p in info.filename.split('/'))
  data=z.read(info)
  members[info.filename]=dict(**pin(data),compressed_bytes=info.compress_size,crc32=info.CRC,zip_mode=info.external_attr>>16)
 assert len(members)==MEMBER_COUNT
 report['members']=members
 r=decode(z.read('RESULT.json'));prep=decode(z.read('preparation/report.json'))
 assert r['status']=='PASS' and r['source_head']==SOURCE and r['before_source_tree']==TREE
 assert r['core_component_profile']==prep['core_component_profile']=='current-budgeted-core-components-v1'
 assert r['core_pipeline_profile']==prep['core_pipeline_profile']=='current-core-native-pipeline-v1'
 assert r['private_header_profile']==prep['private_header_profile']=='private-header-core-native-pipeline-v1'
 assert r['limits']['outer_preparation_seconds']==600 and r['limits']['term_wait_seconds']==r['limits']['kill_wait_seconds']==3
 assert len(r['calls'])==1
 outer=r['calls'][0]
 assert outer['returncode']==0 and not outer['timed_out'] and all(outer[k] is True for k in ('leader_reaped','process_group_absent','echild'))
 for stream in ('stdout','stderr'):assert content_pin(z.read(stream))==outer[stream]
 assert not z.read('stderr') and outer['wall_seconds']<=606
 for name in ('whole_cold_qualified','whole_native_delivery_qualified','fresh_preseed_attempted','fresh_preseed_passed','source_control_tests_reexecuted','prior_qualification_transferred','old_physical_identity_reused'):
  assert r[name] is False,name
 assert r['inner_preparation_passed'] and not r['postflight_errors']
 assert content_pin(z.read('preparation/report.json'))=={k:r['preparation_report'][k] for k in ('bytes','sha256')}
 assert prep['passed'] and prep['base_commit']==SOURCE and not prep['whole_cold_qualified']
 assert prep['phase_count']==60 and prep['qualification_nodes']==479890
 assert prep['plan_regeneration_twice_exact'] and not prep['target_or_successor_compiler_used']
 assert [c['label'] for c in prep['calls']]==LABELS
 calls=[]
 for call in prep['calls']:
  name=call['label'];prefix='preparation/'+name
  stdout,stderr=z.read(prefix+'.stdout'),z.read(prefix+'.stderr')
  assert content_pin(stdout)==call['stdout'] and content_pin(stderr)==call['stderr']
  assert call['returncode']==0 and not stderr
  owner_raw=z.read(prefix+'.owner.json');owner=decode(owner_raw)
  request_raw=z.read(prefix+'.owner.json.request.json');request=decode(request_raw)
  declared=call['process_ownership']
  assert all(declared[k]==v for k,v in owner.items())
  assert declared['receipt_sha256']==pin(owner_raw)['sha256']
  assert owner['request_sha256']==pin(request_raw)['sha256']
  limit=30 if name=='native-contract-producer' else 120
  assert owner['qualification_seconds']==request['qualification_seconds']==limit
  assert request['deadline_ns']==request['started_ns']+limit*1000000000
  assert owner['implementation_sha256']==request['implementation_sha256']==OWNER
  assert owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and not owner['timed_out']
  cleanup=owner['cleanup']
  assert all(cleanup[k] is True for k in ('attempted','complete','leader_reaped','observed_echild'))
  assert not cleanup['errors'] and not cleanup['deadline_exceeded'] and not cleanup['remaining_direct_children']
  assert owner['cleanup_seconds']==request['cleanup_seconds']==3 and cleanup['elapsed_ns']<=3000000000
  assert not owner['event_overflow'] and not owner['interrupted_signals']
  assert not z.read(prefix+'.owner.json.stdout.log') and not z.read(prefix+'.owner.json.stderr.log')
  calls.append(dict(label=name,stdout=pin(stdout),stderr=pin(stderr),owner=pin(owner_raw),request=pin(request_raw),seconds=limit,elapsed_ns=call['wall_elapsed_ns'],cleanup_ns=cleanup['elapsed_ns']))
 report['calls']=calls
 maps=[]
 for name in ('before','after'):
  data=gzip.decompress(z.read('SOURCE_'+name.upper()+'.json.gz'))
  declaration=r['source_'+name]
  assert content_pin(data)=={k:declaration[k] for k in ('bytes','sha256')}
  rows=decode(data);assert len(rows)==declaration['files']==SOURCE_COUNT
  assert sum(x['bytes'] for x in rows)==declaration['source_bytes']
  assert not declaration['errors'] and not declaration['unknown']
  assert len({x['path'] for x in rows})==len(rows)
  assert all(x['mode'] in ('100644','100755') for x in rows)
  maps.append({x['path']:x for x in rows})
 before,after=maps
 assert set(before)==set(after) and tree(before.values())==TREE
 assert sum(row['bytes'] for row in before.values())==SOURCE_BYTES
 after_tree=tree(after.values());assert after_tree==r['prepared_tree']
 changed=sorted(k for k in before if before[k]!=after[k])
 assert changed==[x['path'] for x in r['changed_sources']]
 assert CONTRACT in changed
 for item in r['changed_sources']:
  name=item['path'];data=z.read('generated/'+name)
  assert item['before']==before[name] and item['after']==after[name]
  assert all(pin(data)[k]==after[name][k] for k in ('bytes','sha256','git_blob'))
 assert {n[len('generated/'):] for n in members if n.startswith('generated/')}==set(changed)
 indexed,extensions=index_rows(z.read('prepared.index'))
 report['prepared_index_extensions']=extensions
 assert indexed==[{k:row[k] for k in ('path','mode','git_blob')} for row in sorted(after.values(),key=lambda r:r['path'].encode())]
 assert tree(indexed)==after_tree
 assert r['state_before']['head']==r['state_after']['head']==SOURCE
 assert r['state_before']['index']==r['state_after']['index'] and not r['state_before']['status']
 assert r['runner_before']==r['runner_after']==decode(z.read('RUNNER_BEFORE.json'))==decode(z.read('RUNNER_AFTER.json'))
 assert r['runner_before']['head']==RUNNER
 assert r['runner_before']['tree']==RUNNER_TREE
 for name,row in r['runner_before']['files'].items():
  assert all(pin(z.read('runner/'+name))[k]==row[k] for k in ('bytes','sha256','git_blob'))
 assert z.read('DRIVER.py')==z.read('runner/observe_native_prepare.py')
 assert pin(z.read('DRIVER.py'))['git_blob']==OBSERVER_BLOB
 assert r['captured_inputs_before']==r['captured_inputs_after'] and len(r['captured_inputs_before'])==372
 authority_raw=(ROOT/'AUTHORITY.json').read_bytes();authority=decode(authority_raw)
 assert pin(authority_raw)['git_blob']=='967fa323064cd5083bb52a54d4d283ba70302d7a'
 assert all(pin(authority_raw)[k]==after['docs/HIA_NATIVE_SOURCE_AUTHORITY.json'][k] for k in ('bytes','sha256','git_blob'))
 allowed=set(authority['paths'])|{'examples/hia_bootstrap/cold_build_plans/build-plan.json',
  'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
  'examples/hia_bootstrap/cold_plans/reference-core.json',
  'examples/hia_bootstrap/cold_plans/reference-exports.json',
  'examples/hia_bootstrap/cold_plans/original-exports.json',
  'examples/hia_bootstrap/cold_plans/modified-exports.json',
  'examples/hia_bootstrap/cold_report_admit.hepta'}
 physical_maps=[]
 for label,whole in (('before',before),('after',after)):
  declaration=r['source_'+label]['physical_source']
  assert declaration['path']=='SOURCE_'+label.upper()+'_PHYSICAL.json.gz'
  compressed=z.read(declaration['path']);data=gzip.decompress(compressed)
  assert content_pin(compressed)==declaration['compressed']
  assert content_pin(data)=={k:declaration[k] for k in ('bytes','sha256')}
  assert declaration['fields']==['dev','ino','bytes','mtime_ns','ctime_ns','mode','nlink']
  physical=decode(data)
  assert len(physical)==declaration['files']==SOURCE_COUNT and set(physical)==set(whole)
  for path,row in physical.items():
   assert type(row) is list and len(row)==7 and all(type(v) is int for v in row)
   assert row[2]==whole[path]['bytes'] and row[6]==1 and stat.S_ISREG(row[5])
   assert stat.S_IMODE(row[5])==(0o755 if whole[path]['mode']=='100755' else 0o644)
  physical_maps.append(physical)
 physical_before,physical_after=physical_maps
 assert r['source_before']['physical_source']['changes']==[]
 same_bytes_paths={'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
  'examples/hia_bootstrap/cold_plans/base.json',
  'examples/hia_bootstrap/cold_plans/reference-names.json'}
 same_bytes_authors={
  'tools/generate_hia_artifact_page_manifest.py':{'bytes':11241,'sha256':'befc2e35842d9dde75b47b19889674902714422345fe855f887a17b8d33a2617'},
  'tools/generate_hia_cold_source_phase_plans.py':{'bytes':24643,'sha256':'3ae19f0411932047956eb5b1e6948a0917e8f96fe389353de0c407535fd11ba6'},
  'tools/generate_hia_private_header_core_worker_sources.py':{'bytes':3524,'sha256':'dcec3be3b24c7461332ffc6c53b5fa566ff53f6fccbd5f20f42215a4aa599c47'}}
 assert r['same_bytes_writer_domain']==dict(paths=sorted(same_bytes_paths),authors=same_bytes_authors,
  allowed_changed_stat_fields=['mtime_ns','ctime_ns'],whole_current_bytes_required_unchanged=True,
  previous_1918_outer_failure_reclassified=False)
 assert not same_bytes_paths&allowed
 for name in same_bytes_paths:
  assert before[name]==after[name]
  assert all(physical_before[name][i]==physical_after[name][i] for i in (0,1,2,5,6))
 for name,value in same_bytes_authors.items():
  assert value=={k:before[name][k] for k in ('bytes','sha256')}=={k:after[name][k] for k in ('bytes','sha256')}
  assert physical_before[name]==physical_after[name]
  absolute=r['source']+'/'+name
  assert r['captured_inputs_before'][absolute]['pin']==value
  assert r['captured_inputs_before'][absolute]==r['captured_inputs_after'][absolute]
 physical_changes=[]
 for name in sorted(physical_before):
  if physical_before[name]==physical_after[name]:continue
  admitted=name in same_bytes_paths and before[name]==after[name] and all(
   physical_before[name][i]==physical_after[name][i] for i in (0,1,2,5,6))
  physical_changes.append(dict(path=name,before=physical_before[name],after=physical_after[name],
   declared_output_domain=name in allowed,declared_same_bytes_write_domain=name in same_bytes_paths,
   same_bytes_metadata_change_admitted=admitted))
 assert physical_changes==r['source_after']['physical_source']['changes']
 assert all(row['declared_output_domain'] or row['same_bytes_metadata_change_admitted'] for row in physical_changes)
 assert all(name in allowed for name in changed)
 assert {x['path'] for x in physical_changes if x['same_bytes_metadata_change_admitted']}==same_bytes_paths
 report['original_full_source_physical_observations']=dict(files=SOURCE_COUNT,
  fields=['dev','ino','bytes','mtime_ns','ctime_ns','mode','nlink'],
  both_complete_maps_checked=True,changes=physical_changes,
  all_outside_declared_content_and_exact_same_bytes_write_domains_unchanged=True,
  exact_same_bytes_writes=sorted(same_bytes_paths),same_bytes_writer_sources=same_bytes_authors,
  previous_1918_outer_failure_reclassified=False,old1917_physical_map_backfilled=False,
  new_local_source_observation=False)
 native=source_manifest(z.read('preparation/source-manifest.hiasxm'))
 assert len(native)==1919 and sorted(native)==authority['paths']
 header='examples/hia_bootstrap/selfhost_private_header_word.hepta'
 assert before[header]==after[header] and header in native
 assert before[header]['bytes']==477549 and before[header]['git_blob']=='4bba48ea35f011df44377232ba46595290298138'
 assert decode(z.read('preparation/source-manifest.json'))=={k:v['sha256'] for k,v in native.items()}
 assert all(v=={field:after[name][field] for field in ('bytes','sha256')} for name,v in native.items())
 assert sum(v['bytes'] for v in native.values())==prep['source_bytes']
 assert prep['source_count']==r['native_source_count']==len(native)
 for name in ('before','after'):
  rows=decode(z.read('preparation/'+name+'-source-pins.json'))
  assert set(rows)==set(native)|{'examples/hia_bootstrap/cold_build_plans/build-plan.json','examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
  assert len(rows)==1921
  whole=before if name=='before' else after
  assert all(v=={field:whole[path][field] for field in ('bytes','sha256')} for path,v in rows.items())
 support_raw=z.read('generated/'+CONTRACT);support=decode(support_raw)
 assert support_raw==z.read('preparation/native-contract-producer.stdout')
 assert content_pin(support_raw)==prep['native_contract']==r['native_contract']
 assert support['source_identity']['files']=={name:row['sha256'] for name,row in native.items() if name!=CONTRACT}
 assert len(support['source_identity']['files'])==1918
 wire=z.read('preparation/native-contract-producer.input')
 assert wire==z.read('preparation/contract-producer-input.hiascg')
 assert content_pin(wire)==prep['calls'][4]['input'] and wire[:8]==b'HIASCG01'
 ml,il,res=struct.unpack_from('<3Q',wire,8);assert res==0 and len(wire)==32+ml+il
 metadata_raw=wire[32:32+ml];metadata=decode(metadata_raw);inventory=wire[32+ml:]
 assert content_pin(metadata_raw)==prep['metadata']
 assert all(pin(metadata_raw)[k]==after['docs/HIA_NATIVE_SELFHOST_METADATA.json'][k] for k in ('bytes','sha256','git_blob'))
 assert all(support[k]==v for k,v in metadata.items() if k!='source_identity')
 assert inventory[:8]==b'HIASPI01' and struct.unpack_from('<Q',inventory,8)[0]==1919
 cur=16;input_rows={};previous=''
 for unused in range(1919):
  size=struct.unpack_from('<Q',inventory,cur)[0];digest=inventory[cur+8:cur+40].hex();cur+=40
  name=inventory[cur:cur+size].decode('ascii');cur+=size
  assert name>previous and name not in input_rows
  input_rows[name]=digest;previous=name
 assert cur==len(inventory) and set(input_rows)==set(native)
 assert all(digest==(before[name] if name==CONTRACT else after[name])['sha256'] for name,digest in input_rows.items())
 report['prepared_source']=dict(tree=after_tree,files=len(after),bytes=sum(x['bytes'] for x in after.values()),changed=changed,native_count=len(native),support_nonself_count=1918)
 report['contract_producer']=dict(input=pin(wire),metadata=pin(metadata_raw),support=pin(support_raw),output_equals_written_support=True,inventory_all1919_inputs_checked=True)
 old_raw=z.read('originals/ORIGINAL.zip')
 assert pin(old_raw)==dict(bytes=13274599,sha256='b2f368df10bb10366df6d4527f8451d80623bd35f60b98e203444c2f85665927',git_blob='35e98653186e8b064545f461d1e73041ef0ce402')
 assert old_raw==b''.join(z.read('originals/ORIGINAL.zip.part'+str(n).zfill(2)) for n in range(5))
 old_manifest=decode(z.read('originals/ARTIFACT_MANIFEST.json'))
 declared={x['path']:x for x in old_manifest['members']}
 old=zipfile.ZipFile(io.BytesIO(old_raw));seen=set();old_total=0
 restored=decode(z.read('RETAINED_RESTORED_BEFORE.json'))
 restored_root=r['retained_artifact']['restored_root']
 for info in old.infolist():
  assert info.filename not in seen;seen.add(info.filename)
  data=old.read(info);expected=declared[info.filename];old_total+=len(data)
  assert all(pin(data)[k]==expected[k] for k in ('bytes','sha256','git_blob'))
  assert info.CRC==expected['crc32'] and info.external_attr>>16==expected['mode']
  assert restored[info.filename]['pin']==content_pin(data)
  assert restored[info.filename]==r['captured_inputs_before'][restored_root+'/'+info.filename]
 assert seen==set(declared)==set(restored) and len(seen)==343 and old_total==51550571
 preseed_raw=old.read('fresh-preseed/report.json');preseed=decode(preseed_raw)
 assert pin(preseed_raw)['git_blob']=='2c39219402dd8e81b9e2c65916e6b3ee90bf1d01'
 assert content_pin(preseed_raw)=={k:r['retained_preseed'][k] for k in ('bytes','sha256')}
 producer=old.read('fresh-preseed/products/hia-source-contract')
 assert content_pin(producer)=={k:prep['native_producer'][k] for k in ('bytes','sha256')}
 assert prep['calls'][4]['argv']==[prep['native_producer']['path']]
 assert prep['native_producer']['path']==restored_root+'/fresh-preseed/products/hia-source-contract'
 assert r['captured_inputs_before'][prep['native_producer']['path']]['pin']==content_pin(producer)
 request=decode(z.read('preparation/native-contract-producer.owner.json.request.json'))
 script=ast.parse(request['command'][-1])
 assigns=[n for n in script.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Tuple)]
 assert len(assigns)==1
 path,size,digest,argv,env=ast.literal_eval(assigns[0].value)
 assert path.endswith('/preparation/native-contract-producer.input') and size==len(wire) and digest==pin(wire)['sha256']
 assert argv==prep['calls'][4]['argv'] and env=={'PATH':''}
 report['retained_preseed']=dict(original_archive=pin(old_raw),original_report=pin(preseed_raw),members=343,member_bytes=old_total,all_actual_restored_pins_checked=True,new_execution=False,producer=pin(producer))
 assert preseed['passed'] and preseed['current_source_pins_preserved']
 assert not preseed['historical_qualification_reused'] and not preseed['target_or_successor_compiler_used']
 assert len(preseed['invocations'])==61 and len(preseed['initial_roots'])==7 and len(preseed['products'])==6
 assert len(preseed['sources'])==16
 for name,value in preseed['sources'].items():
  assert value=={k:before[name][k] for k in ('bytes','sha256')}=={k:after[name][k] for k in ('bytes','sha256')}
 plan_name='examples/hia_bootstrap/cold_build_plans/build-plan.json'
 if 'generated/'+plan_name in members:
  plan_raw=z.read('generated/'+plan_name);plan_origin='ORIGINAL_GENERATED_MEMBER'
 else:
  plan_raw=(ROOT/'SOURCE_PLAN_BEFORE.json').read_bytes()
  assert pin(plan_raw)['git_blob']=='4318f3aa91f02a205c825fcdf9eccae7b52e24f9'
  assert before[plan_name]==after[plan_name]
  plan_origin='IMMUTABLE_SOURCE_BEFORE_BYTES_UNCHANGED_IN_AFTER_MAP'
 assert all(pin(plan_raw)[k]==after[plan_name][k] for k in ('bytes','sha256','git_blob'))
 report['plan_original_data_origin']=dict(origin=plan_origin,path=plan_name,**pin(plan_raw))
 plan=decode(plan_raw)
 assert len(plan['stages'])==7 and len(plan['publications'])==77 and plan['total_nodes']==5049
 assert sum(x['nodes'] for x in plan['stages'])==5049
 actual_publications=[]
 for stage in plan['stages']:
  start,count=stage['publication_start'],stage['publication_count']
  assert stage['publications']==plan['publications'][start:start+count]
  actual_publications.extend(stage['publications'])
 assert actual_publications==plan['publications']
 new_publications=[x for x in plan['publications'] if x['path'].startswith('components/current-budgeted-core/')]
 assert {x['path'] for x in new_publications}=={'components/current-budgeted-core/'+name+'.flat' for name in ('frontend','object','linker')}
 assert all(x['flags']==1 and x['mode']==0o400 and x['max_bytes']==1048576 for x in new_publications)
 assert plan['stages'][3]['nodes']==593
 catalog=support['native_cold_qualification']['phase_plan_catalog']
 assert len(catalog)==60 and sum(x['node_count'] for x in catalog)==479890
 report['normal_plan']=dict(stages=7,nodes=5049,publications=77,new_raw_flat_publications=new_publications,cold_phases=60,cold_nodes=479890,plan_regeneration_twice_exact_original_receipt=True)
 report.update(original_normal_prepare_status='PASS',outer_seconds=outer['wall_seconds'],observer_seconds=r['wall_seconds'],original_372_captured_file_observations_exact=True,source_control_tests_reexecuted=False,source_commit_unchanged=True,status='DATA_READBACK_PASS')
 after_stat=ARCHIVE.stat()
 fields=('st_dev','st_ino','st_size','st_mode','st_uid','st_gid','st_nlink','st_mtime_ns','st_ctime_ns')
 assert all(getattr(original_stat,k)==getattr(after_stat,k) for k in fields)
 assert pin(ARCHIVE.read_bytes())==report['archive']
 report['archive_after_unchanged']=True
except BaseException:
 report.update(status='DATA_READBACK_FAIL',error=traceback.format_exc())
finally:
 (Path('/tmp/hia-root-active-38b4/normal1919-peer-v1')/'READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k not in ('members','calls')},sort_keys=True))
if report['status']!='DATA_READBACK_PASS':raise SystemExit(1)
