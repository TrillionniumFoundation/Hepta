from pathlib import Path
import base64,collections,hashlib,json,re
ROOT=Path('/tmp/hia-typed-json-development-96e358')
E=ROOT/'native-protocol-v1/complete-evidence-v1'
D=E/'originals/native'
def strict(raw):
 def pairs(rows):
  d={}
  for k,v in rows:
   assert k not in d
   d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def doc(path):return strict(path.read_bytes())
def owner(x):
 assert x['complete'] is True and x['observed_echild'] is True and x['external_operator_unit_cleanup_required'] is False
 assert all(x[k]==[] for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'))
r=doc(D/'RESULT.json');assert pin((D/'RESULT.json').read_bytes())=={'bytes':13422,'sha256':'ee2a9072204914f11dbac97f037add38fd3b451fab1dddfe3702ed0fe219d478'}
assert r['passed'] is True and r['errors']==[] and r['actual_methods']==159 and r['actual_prior_methods']==77 and r['actual_json_methods']==82
assert r['elapsed_seconds']<r['aggregate_budget_seconds']==900 and r['original_compile_seconds']==20 and r['nominal_call_seconds']==30
assert r['source_file_count']==9342 and r['source_bytes']==601610133
for a,b in [('source_before','source_after'),('environment_before','environment_after'),('built_products_before','built_products_after'),('products_before','products_after')]:assert r[a]==r[b]
assert r['full_source_environment_products_unchanged'] is True
for s in r['steps']:assert s['passed'] and s['returncode']==0 and not s['errors'];owner(s['process_owner'])
owner(r['terminal_process_owner']);assert len(r['steps'])==4
ids=[]
for label,n,reportname,pinfield in [('02-prior-native-cases',77,'PRIOR-NATIVE-TESTS.json','prior_test_report'),('03-native-json-cases',82,'JSON-NATIVE-TESTS.json','json_test_report')]:
 raw=(D/reportname).read_bytes();assert pin(raw)==r[pinfield];v=strict(raw)
 assert v['passed'] and v['expected_methods']==v['tests_run']==n
 assert all(v[k]==[] for k in ('errors','failures','skipped','expected_failures','unexpected_successes'))
 log=(D/(label+'.stderr')).read_bytes();step=next(x for x in r['steps'] if x['label']==label)
 assert pin(log)=={k:step['stderr'][k] for k in ('bytes','sha256')}
 lines=re.findall(r'^test_\S+ \(([^\n]+)\) \.\.\. ok$',log.decode(),re.M)
 assert len(lines)==len(set(lines))==n
 assert re.search(r'\nRan '+str(n)+r' tests in [0-9.]+s\n\nOK\n?$',log.decode())
 ids.extend(lines)
assert len(ids)==len(set(ids))==159
j=doc(D/'JSON-NATIVE-TESTS.json');old=doc(D/'PRIOR-NATIVE-TESTS.json')
fixture=(E/'originals/source/tests/fixtures/hia_typed_workspace_vectors_v1.json').read_bytes()
assert hashlib.sha256(fixture).hexdigest()==j['independent_vectors_sha256']==old['independent_vectors_sha256']=='4f31356e692945b9309c980a320b21dc0f646c3d4de437505c0075e7abd69e9d'
vectors={x['name']:x for x in strict(fixture)['cases']};cases={x['name']:x for x in j['cases']};assert len(vectors)==len(cases)==len(j['cases'])==68 and vectors.keys()==cases.keys()
counts=collections.Counter(x['expected_stage'] for x in cases.values());assert counts=={None:22,'types':38,'functions':3,'nominal':3,'framing':2}
wire_comparisons=0;type_reply_comparisons=0
for name,row in cases.items():
 v=vectors[name];assert row['expected_stage']==v['expected_stage']
 raw=json.dumps(v['document'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
 assert hashlib.sha256(raw).hexdigest()==row['input_sha256']
 if row['expected_stage']=='framing':assert 'first_type_returncode' not in row;continue
 for key,filename in [('types_base64','types.bin'),('functions_base64','functions.bin')]:
  assert pin(base64.b64decode(v[key],validate=True))==row['captured_outputs'][filename];wire_comparisons+=1
 assert row['first_type_returncode']==v['independent_type_return_code']
 if row['expected_stage']=='types':assert row['type_refusal_output_unchanged'] and 'function_returncode' not in row
 else:assert pin(base64.b64decode(v['expected-types_base64'],validate=True))==row['captured_outputs']['types-result.bin'];type_reply_comparisons+=1
 if row['expected_stage'] is None:assert row['status']=='NATIVE_ADMITTED_UNPUBLISHED'
 if row['expected_stage']=='nominal':
  expected='E_HIA_TYPE: nominal return types differ' if name=='unused_nominal_return_mismatch' else 'E_HIA_CALL: nominal call argument types differ'
  assert row['refusal']==expected and row['native_nominal_capture']['diagnostic']['returncode']==2 and row['native_nominal_capture']['admission']['returncode']!=0
assert wire_comparisons==132 and type_reply_comparisons==28
assert len(old['actual_first_native_type_observations'])==66
for row in old['actual_first_native_type_observations']:
 assert row['output_capacity']==1048576
 assert row['facts_sha256']==cases[row['name']]['captured_outputs']['types.bin']['sha256']
 assert row['native_returncode']==cases[row['name']]['first_type_returncode']
 if cases[row['name']]['expected_stage']=='types':assert row['output_unchanged'] is True
b=doc(D/'build/BUILD-RESULT.json');assert b['passed'] is True and b['host_emitter_used'] is False
assert set(b['native_compile_receipts'])=={'framing','types','functions','materializer','exports','primitive'}
for name,x in b['native_compile_receipts'].items():
 assert x['status']=='returned' and x['forbidden_compiler_modules_loaded']==[] and x['source_unchanged'] is True
 assert x['image_sha256']==b['compiler_sha256']=='0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'
 assert x['wall_elapsed_ns']<20*10**9 and x['produced_bytes']<=(1<<20) and x['input_bytes']<=(1<<20)
 assert x['limits']=={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576}
for flag in ('new_source_matching_cold','production_activated','whole_language_selfhost_qualified'):assert r[flag] is False
import stat,tarfile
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
archive=E/'originals.tar.xz';archive_pin=pin(archive.read_bytes())
assert archive_pin=={'bytes':2944400,'sha256':'98420efc556ca126f7f1d030f2145abe7caa24a681fe8f903d8f35ccd5591389'}
with tarfile.open(archive) as t:
 members=t.getmembers();assert len(members)==len({x.name for x in members})==923
 assert all(x.isfile() and not x.name.startswith('/') and '..' not in Path(x.name).parts for x in members)
 bodies={x.name:t.extractfile(x).read() for x in members}
 modes={x.name:x.mode for x in members}
manifest=strict(bodies['MANIFEST.json']);assert manifest['original_members']==len(manifest['files'])==921
assert set(bodies)==set(manifest['files'])|{'MANIFEST.json','DATA-REVIEW.json'}
assert pin(bodies['MANIFEST.json'])=={'bytes':513619,'sha256':'cf1284ab370cd45c52644ed098a082f314c89cce187b8305194d0a23d8a35880'}
assert pin(bodies['DATA-REVIEW.json'])=={'bytes':23300,'sha256':'dc7fd242baf1ae9ec4f875a021ec19bcd84b2ca61c64ee71f81e2ccf66fe73ab'}
assert sum(len(bodies[name]) for name in manifest['files'])==52442704
assert sum(map(len,bodies.values()))==52979623
for name,row in manifest['files'].items():
 assert pin(bodies[name])=={k:row[k] for k in ('bytes','sha256')},name
 assert modes[name]==row['mode'],name
 assert bodies[name]==(E/'originals'/name).read_bytes(),name
for name in ('MANIFEST.json','DATA-REVIEW.json'):assert bodies[name]==(E/name).read_bytes()
collector=doc(E/'RESULT.json');assert collector['passed'] and collector['product_executed'] is False
assert {k:collector['archive'][k] for k in ('bytes','sha256')}==archive_pin
assert collector['manifest']==pin(bodies['MANIFEST.json']) and collector['data_review']==pin(bodies['DATA-REVIEW.json'])
for name,result_key in [('INPUTS','source'),('ENVIRONMENT','environment'),('BUILT','built_products'),('PRODUCTS','products')]:
 assert bodies['native/'+name+'-before.json']==bodies['native/'+name+'-after.json']
 assert pin(bodies['native/'+name+'-before.json'])==r[result_key+'_before']==r[result_key+'_after']
assert pin(bodies['native/BASE-before.json'])==r['pristine_F4_base']
base=strict(bodies['native/BASE-before.json']);current=strict(bodies['native/INPUTS-before.json'])
assert len(base['files'])==9324 and sum(x['bytes'] for x in base['files'].values())==600290683
assert len(current['files'])==9342 and sum(x['bytes'] for x in current['files'].values())==601610133
assert base['head']==current['head']==r['base_head']=='017242f1b0464149237165772a1d83fb01fbe3ca'
assert base['parent']==current['parent']==r['base_parent']=='17cd3de53a8da933cbe3425a3e5e11c2469c747e'
assert base['tree']==current['tree']==r['base_tree']=='d363c81b38d4b4ad4eb09f8cc648956382b67df1'
assert tree(base['files'])==base['tree'] and tree(current['files'])=='abe0c61a8a4c08a2b39af9735d9e780f81647449'
assert current['staged']==base['staged'] and len(base['staged'])==9324
assert all(current['files'][name]==row for name,row in base['files'].items())
new_paths=sorted(set(current['files'])-set(base['files']));assert len(new_paths)==18
assert sorted(item[3:].decode() for item in bytes.fromhex(current['status_hex']).split(b'\0') if item)==new_paths
assert base['status_hex']==''
for row in current['files'].values():
 assert stat.S_ISREG(row['physical'][2]) and row['physical'][3]==1
 assert row['bytes']==row['physical'][6] and stat.S_IMODE(row['physical'][2])==row['mode']
 assert row['git_mode']==('100755' if row['mode']&0o111 else '100644')
sources={name[7:]:raw for name,raw in bodies.items() if name.startswith('source/')};assert len(sources)==74
assert set(new_paths).issubset(sources)
for name,raw in sources.items():
 row=current['files'][name];assert pin(raw)=={k:row[k] for k in ('bytes','sha256')} and gid('blob',raw)==row['git_blob']
rawcommit=bodies['preparation/COMMIT.raw'];assert gid('commit',rawcommit)==base['head'] and pin(rawcommit)==base['raw_commit']==current['raw_commit']
for stem in ('BASE-INPUTS','INPUTS','ORIGINAL-VENV','PRIVATE-VENV'):
 assert bodies['preparation/'+stem+'-before.json']==bodies['preparation/'+stem+'-after.json']
prep=strict(bodies['preparation/PREPARATION.json']);assert prep['passed'] and not prep['errors'] and prep['elapsed_seconds']<prep['preparation_budget_seconds']==900
assert prep['product_protocols_executed'] is False and prep['package_installation_executed'] is False
owner(prep['post_environment_process_owner']);owner(prep['terminal_process_owner'])
assert prep['base_before']==pin(bodies['preparation/BASE-INPUTS-before.json'])==prep['base_after']
assert prep['private_source_before']==pin(bodies['preparation/INPUTS-before.json'])==prep['private_source_after']
for step in r['steps']:
 assert strict(bodies['native/'+step['label']+'.RESULT.json'])==step
 for stream in ('stdout','stderr'):assert pin(bodies['native/'+step['label']+'.'+stream])=={k:step[stream][k] for k in ('bytes','sha256')}
built=strict(bodies['native/BUILT-before.json']);assert len(built)==54
for name,row in built.items():assert pin(bodies['native/build/'+name])=={k:row[k] for k in ('bytes','sha256')}
images={}
for role,receipt in b['native_compile_receipts'].items():
 prefix='native/build/native/'+role
 assert strict(bodies[prefix+'.receipt.json'])==receipt
 request=strict(bodies[prefix+'.request.json']);im=bodies[prefix+'.image.bin'];inp=bodies[prefix+'.input.bin'];out=bodies[prefix+'.output.bin']
 assert request['capacity']==request['workspace_size']==len(out)==1048576 and request['workspace_fill']==0
 assert request['image_sha256']==receipt['image_sha256']==b['compiler_sha256']
 assert pin(inp)=={'bytes':receipt['input_bytes'],'sha256':receipt['input_sha256']}
 assert request['source_sha256']==receipt['source_sha256']==pin(inp)['sha256']
 assert pin(im)=={'bytes':receipt['produced_bytes'],'sha256':receipt['produced_sha256']}
 assert hashlib.sha256(out).hexdigest()==receipt['output_sha256'] and out[:len(im)]==im
 assert any(pin(inp)=={k:x[k] for k in ('bytes','sha256')} for x in current['files'].values())
 native_manifest=strict(bodies['native/build/native/'+role+'-manifest.json'])
 assert native_manifest['image_sha256']==pin(im)['sha256'] and native_manifest['source_sha256']==pin(inp)['sha256']
 assert native_manifest['compiler_sha256']==b['compiler_sha256'];images[role]=pin(im)
nominal=strict(bodies['native/build/nominal/manifest.json'])
assert pin(bodies['native/build/nominal/hia-nominal-constructor'])=={'bytes':nominal['executable_bytes'],'sha256':nominal['executable_sha256']}
assert nominal['cold_report_sha256'] is None and len(nominal['source_sha256'])==25
assert all(current['files'][path]['sha256']==sha for path,sha in nominal['source_sha256'].items())
captured_count=0
for name,row in cases.items():
 prefix='observations/json-82/'+name+'/'
 assert strict(bodies[prefix+'observation.json'])==row
 assert hashlib.sha256(bodies[prefix+'input.json']).hexdigest()==row['input_sha256']
 assert strict(bodies[prefix+'input.json'])==vectors[name]['document']
 for filename,p in row.get('captured_outputs',{}).items():assert pin(bodies[prefix+filename])==p;captured_count+=1
for group,job,digest,budget in [('native','1a2588d332a-e37d-1f423','9f9cb8faeded32cca3ff4dd0d204594daf0ebee41c29d879802767510b83001c',930)]:
 launch=strict(bodies['authority/'+group+'_launch_raw.json']);terminal=strict(bodies['authority/'+group+'_status_raw.json']);request=strict(bodies['protocol/'+group.upper()+'-REQUEST.json'])
 assert launch['job']['id']==terminal['job_id']==job and launch['job']['host']==request['host']=='ai395'
 assert launch['job']['request_digest']==digest and launch['reused'] is False and launch['launch']['ok']
 for key in ('args','cwd','executable','idempotency_key'):assert launch['job'][key]==request[key]
 assert request['timeout_seconds']==budget and terminal['state']=='succeeded' and terminal['exit_code']==0
 assert terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed']
 assert not terminal['cancelled'] and not terminal['timed_out'] and not terminal['automatic_retry']
 assert all(value is None for value in terminal['log_errors'].values()) and not any(terminal['log_truncated'].values())
report={
 'schema':'hepta.audit.root-typed-json159-complete-readback.v1','passed_data_review':True,
 'archive':archive_pin,'manifest':pin(bodies['MANIFEST.json']),'result':pin(bodies['native/RESULT.json']),
 'complete_original_members':921,'complete_original_bytes':52442704,'archive_members':923,
 'full_source_maps':{'files':9342,'bytes':601610133,'base_files':9324,'added_development_files':18,'reconstructed_development_tree':'abe0c61a8a4c08a2b39af9735d9e780f81647449'},
 'full_source_bodies_read':74,'actual_unique_methods':159,'prior_methods':77,'new_json_methods':82,'skipped':0,
 'shared_fixture_cases':68,'independent_facts_byte_comparisons':132,'independent_type_reply_byte_comparisons':28,
 'captured_json_output_files_read':captured_count,'old_type_canary_observations_metadata_read':66,
 'six_native_images_and_full_compile_buffers_read':images,'compile_budget_seconds':20,'nominal_call_seconds':30,
 'strict_native_process_owners':5,'aggregate_budget_seconds':900,'actual_elapsed_seconds':r['elapsed_seconds'],
 'scope':'EXISTING_FINITE_TYPED_JSON_DEVELOPMENT_COMPONENT; COMPLETE_ARCHIVE_DATA_REVIEW',
 'not_claimed':['All 601610133 source body bytes read locally','All old full 1 MiB type-canary bodies transferred','New source matching cold','Single executable pipeline','Full language Core selfhosting','F5 product qualification','Production activation'],
 'new_product_execution':False}
out=E/'ROOT-COMPLETE-READBACK.json';raw=(json.dumps(report,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode();assert not out.exists();out.write_bytes(raw);print(json.dumps({'path':str(out),**pin(raw),'passed':True}))
