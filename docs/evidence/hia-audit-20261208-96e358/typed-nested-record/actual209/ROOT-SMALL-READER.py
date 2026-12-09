from pathlib import Path
import base64,collections,hashlib,json,re
P=Path('/tmp/hia-typed-nested-record-development-96e358/native-protocol-v1');R=P/'ai-native-v1'
SRC=Path('/tmp/hia-typed-nested-record-development-96e358/review-v1/source')
OLD=Path('/tmp/hia-typed-json-development-96e358/native-protocol-v1/complete-evidence-v1/originals/native')
def strict(raw):
 def pairs(rows):
  d={}
  for k,v in rows:assert k not in d;d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs)
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def doc(p):return strict(p.read_bytes())
def owner(x):
 assert x['complete'] and x['observed_echild'] and not x['external_operator_unit_cleanup_required']
 assert all(x[k]==[] for k in ('errors','live_children_killed','remaining_direct_children','interrupted_signals'))
def unpack(p):
 x=doc(p)
 if 'content' in x:return strict(next(y['text'] for y in x['content'] if y['type']=='text'))
 return x
r=doc(R/'RESULT.json');assert pin((R/'RESULT.json').read_bytes())=={'bytes':16283,'sha256':'c307a472585f4b4fea6cd66c7fabd191451797f1b37dfa4e9e747e1f2a89966e'}
assert r['passed'] and r['errors']==[] and r['actual_methods']==209 and r['actual_prior_methods']==77 and r['actual_json_methods']==82 and r['actual_nested_methods']==50
assert r['elapsed_seconds']==68.57754384307191<r['aggregate_budget_seconds']==900 and r['original_compile_seconds']==20 and r['nominal_call_seconds']==30
assert r['source_file_count']==9346 and r['source_bytes']==602010266 and r['full_source_environment_products_unchanged']
for a,b in [('source_before','source_after'),('environment_before','environment_after'),('built_products_before','built_products_after'),('products_before','products_after')]:assert r[a]==r[b]
assert len(r['steps'])==5
for s in r['steps']:assert s['passed'] and s['returncode']==0 and not s['errors'];owner(s['process_owner'])
owner(r['terminal_process_owner'])
for flag in ('new_source_matching_cold','production_activated','whole_language_selfhost_qualified'):assert r[flag] is False
ids=[];reports={}
for label,n,name,key in [('02-prior-native-cases',77,'PRIOR-NATIVE-TESTS.json','prior_test_report'),('03-native-json-cases',82,'JSON-NATIVE-TESTS.json','json_test_report'),('04-native-nested-cases',50,'NESTED-NATIVE-TESTS.json','nested_test_report')]:
 raw=(R/name).read_bytes();assert pin(raw)==r[key];v=strict(raw);reports[name]=v
 assert v['passed'] and v['expected_methods']==v['tests_run']==n
 assert all(v[k]==[] for k in ('errors','failures','skipped','expected_failures','unexpected_successes'))
 log=(R/(label+'.stderr')).read_bytes();step=next(x for x in r['steps'] if x['label']==label)
 assert pin(log)=={k:step['stderr'][k] for k in ('bytes','sha256')}
 lines=re.findall(r'^test_\S+ \(([^\n]+)\) \.\.\. ok$',log.decode(),re.M)
 assert len(lines)==len(set(lines))==n and re.search(r'\nRan '+str(n)+r' tests in [0-9.]+s\n\nOK\n?$',log.decode())
 if n in (77,82):assert lines==re.findall(r'^test_\S+ \(([^\n]+)\) \.\.\. ok$',(OLD/(label+'.stderr')).read_text(),re.M)
 ids.extend(lines)
assert len(ids)==len(set(ids))==209
old=reports['PRIOR-NATIVE-TESTS.json'];j=reports['JSON-NATIVE-TESTS.json'];fixture=(SRC/'tests/fixtures/hia_typed_workspace_vectors_v1.json').read_bytes()
assert hashlib.sha256(fixture).hexdigest()==j['independent_vectors_sha256']==old['independent_vectors_sha256']=='4f31356e692945b9309c980a320b21dc0f646c3d4de437505c0075e7abd69e9d'
vectors={x['name']:x for x in strict(fixture)['cases']};cases={x['name']:x for x in j['cases']};assert len(vectors)==len(cases)==68 and vectors.keys()==cases.keys()
assert collections.Counter(x['expected_stage'] for x in cases.values())=={None:22,'types':38,'functions':3,'nominal':3,'framing':2}
wires=0;replies=0
for name,row in cases.items():
 v=vectors[name];assert row['expected_stage']==v['expected_stage']
 raw=json.dumps(v['document'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode();assert hashlib.sha256(raw).hexdigest()==row['input_sha256']
 if row['expected_stage']=='framing':assert 'first_type_returncode' not in row;continue
 for key,filename in [('types_base64','types.bin'),('functions_base64','functions.bin')]:assert pin(base64.b64decode(v[key],validate=True))==row['captured_outputs'][filename];wires+=1
 assert row['first_type_returncode']==v['independent_type_return_code']
 if row['expected_stage']=='types':assert row['type_refusal_output_unchanged'] and 'function_returncode' not in row
 else:assert pin(base64.b64decode(v['expected-types_base64'],validate=True))==row['captured_outputs']['types-result.bin'];replies+=1
assert wires==132 and replies==28
n=reports['NESTED-NATIVE-TESTS.json'];nfixture=(SRC/'tests/fixtures/hia_typed_workspace_nested_vectors_v1.json').read_bytes()
assert hashlib.sha256(nfixture).hexdigest()==n['vectors_sha256']=='d91c3dc705255b5d3d50dbeb2b995a6155b8a1d21994fbc69f278ccb3944a974'
nv={x['name']:x for x in strict(nfixture)['cases']};nc={x['name']:x for x in n['cases']};assert len(nv)==len(nc)==len(n['cases'])==44 and nv.keys()==nc.keys()
assert collections.Counter(x['expected_stage'] for x in nc.values())=={None:15,'types':20,'nominal':5,'framing':4}
assert collections.Counter(x['scope'] for x in nc.values())=={'COMPLETE_NATIVE_JSON_CHAIN':32,'TYPE_POLICY_ONLY':12}
typecalls=0;functioncalls=0;accept=0;policy=0
nominal_expected={
 'empty_nested_wrapper_identities_are_distinct':'E_HIA_CALL: nominal call argument types differ',
 'nested_record_get_cannot_relabel_inner_origin':'E_HIA_TYPE: nominal output type/arity mismatch',
 'same_layout_distinct_inner_origin':'E_HIA_TYPE: record fields differ from nominal declaration',
 'same_layout_distinct_nested_wrapper_argument':'E_HIA_CALL: nominal call argument types differ',
 'unused_nested_return_identity_mismatch':'E_HIA_TYPE: nominal return types differ'}
for name,row in nc.items():
 v=nv[name];assert row['completed_expected_boundary'] and row['scope']==v['scope'] and row['expected_stage']==v['expected_stage']
 raw=json.dumps(v['document'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode();assert hashlib.sha256(raw).hexdigest()==row['input_sha256']
 if row['expected_stage']=='framing':assert row['native_stages']==['framing'] and 'first_type_returncode' not in row;continue
 assert row['independent_mechanical_facts_equal'];typecalls+=1
 if row['expected_stage']=='types':
  assert row['first_type_returncode']==v['expected_code'] and row['type_refusal_output_unchanged'] and row['native_stages']==['framing','types']
 else:
  assert row['first_type_returncode']==row['captured_outputs']['types-result.bin']['bytes']
  assert row['first_type_full_output_sha256']==row['captured_outputs']['types-result.bin']['sha256']
 if 'function_returncode' in row:functioncalls+=1;assert row['function_returncode']==row['captured_outputs']['functions-result.bin']['bytes']
 if row['expected_stage'] is None:
  assert row['reference_flat_widths']==v['expected_flat_widths']
  if row['scope']=='TYPE_POLICY_ONLY':
   policy+=1;assert row['status']=='NATIVE_TYPE_POLICY_ACCEPTED_ONLY' and row['native_stages']==['framing','types'] and 'function_returncode' not in row
  else:
   accept+=1;assert row['status']=='NATIVE_ADMITTED_UNPUBLISHED' and row['native_stages']==['framing','types','functions','materializer','nominal','exports','primitive']
 if row['expected_stage']=='nominal':
  assert v['expected_code'] is None and row['refusal']==nominal_expected[name] and row['native_stages'][-1]=='nominal-refusal'
  for which in ('admission','diagnostic'):
   o=row['native_nominal_capture'][which];assert o['returncode']==2 and o['leader_reaped'] and o['execution']=='sealed-memfd-exec' and o['wall_seconds']<30 and o['stdout_complete'] and o['stderr_complete']
assert (typecalls,functioncalls,accept,policy)==(40,12,7,8)
controls=n['controls'];assert collections.Counter(x['control'] for x in controls)=={'refusal-output':20,'private-layout-memo':3,'reply-version':2}
for x in controls:
 if x['control']=='refusal-output':assert x['output_bytes_unchanged']>0 and x['returncode']==nv[x['case']]['expected_code']
 if x['control']=='private-layout-memo':assert x['guard_bytes_unchanged']==128 and x['returncode']==nc[x['case']]['first_type_returncode']
 if x['control']=='reply-version':assert x['refused'] and (x['schema'],x['wrong_magic']) in [('hepta.hia.core-workspace.v2','HIATYR03'),('hepta.hia.core-workspace.v3','HIATYR02')]
buildread=unpack(R/'build__BUILD-RESULT.json.read.tool.json');buildraw=base64.b64decode(buildread['data_base64'],validate=True);assert hashlib.sha256(buildraw).hexdigest()==buildread['chunk_sha256'] and buildread['eof']
b=strict(buildraw);assert b['passed'] and b['host_emitter_used'] is False and set(b['native_compile_receipts'])=={'framing','types','functions','materializer','exports','primitive'}
for role,x in b['native_compile_receipts'].items():
 assert x['status']=='returned' and x['forbidden_compiler_modules_loaded']==[] and x['source_unchanged']
 assert x['image_sha256']==b['compiler_sha256']=='0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'
 assert x['wall_elapsed_ns']<20*10**9 and x['produced_bytes']<=1048576 and x['input_bytes']<=1048576
 assert x['limits']=={'address_bytes':268435456,'core_dumpable':False,'cpu_seconds':10,'output_capacity':1048576,'stack_bytes':8388608,'workspace_bytes':1048576}
launch=unpack(P/'NATIVE-LAUNCH.raw.json');terminal=unpack(P/'NATIVE-STATUS-03.tool.json')
assert launch['job']['id']==terminal['job_id']=='1a258e400b7-e37d-1ff14' and launch['job']['request_digest']=='505c4813457221f3dc38f872c03770b9aa5f15d1ce8ac59f9e37330715b36acd'
assert launch['job']['host']=='ai395' and not launch['reused'] and terminal['state']=='succeeded' and terminal['exit_code']==0
assert terminal['output_complete'] and terminal['output_durable'] and terminal['terminal_publication_confirmed'] and not terminal['timed_out']
out={'schema':'hepta.audit.root-nested209-complete-small-result-review.v1','passed_data_review':True,'result':pin((R/'RESULT.json').read_bytes()),'unique_methods':209,'old_unique_methods_and_order_unchanged':159,'new_methods':50,'new_documents':44,'skipped':0,'new_stage_counts':{'type_calls':40,'function_calls':12,'full_chain_acceptances':7,'type_only_acceptances':8,'type_refusals':20,'exact_nominal_refusals':5,'framing_refusals':4},'old_independent_facts_metadata_comparisons':132,'old_full_type_reply_metadata_comparisons':28,'new_control_observation_counts':{'refusal_output':20,'private_layout_memo':3,'wrong_reply_version':2},'strict_process_owners':6,'aggregate_seconds':900,'actual_seconds':r['elapsed_seconds'],'each_compile_seconds':20,'nominal_seconds':30,'six_native_compile_receipts':{role:{'bytes':x['produced_bytes'],'sha256':x['produced_sha256']} for role,x in b['native_compile_receipts'].items()},'scope':'Complete outer, three full method reports, three full method logs, six full compile receipts and actual authority; not complete archive yet','full9346_source_maps_locally_read':False,'all_actual_buffer_bodies_locally_read':False,'all_six_image_bodies_locally_read':False,'new_product_execution':False,'new_matching_source_cold':False,'whole_language_qualified':False,'production_activated':False}
path=R/'ROOT-SMALL-RESULT-REVIEW.json';raw=(json.dumps(out,sort_keys=True,indent=2)+'\n').encode();assert not path.exists();path.write_bytes(raw);print(json.dumps({'path':str(path),**pin(raw)}))
