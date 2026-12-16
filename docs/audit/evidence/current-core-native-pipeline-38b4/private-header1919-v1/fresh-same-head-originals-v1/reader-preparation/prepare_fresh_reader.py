"""Derive a data-only fresh61/normal11 reader from the retained normal reader."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

ROOT = Path(__file__).resolve().parent
OLD = Path('/tmp/runtime-private-header-normal1919-result-49834292719/read_original.py')
OUT = ROOT / 'fresh-original-reader-unbound'
base = OLD.read_text()
def pin(raw):
    if isinstance(raw, str): raw = raw.encode()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
assert pin(base)['git_blob'] == '5c69e3a1a55eac40651db3015d28fd97e15dbcd8'
text = base
edits = []
def change(before, after, label):
    global text
    assert before != after and text.count(before) == 1, label
    text = text.replace(before, after, 1)
    edits.append(dict(label=label, before=before, after=after))
def assign(name, value):
    lines=text.splitlines(True)
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.Assign)
              and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name)
    change('\n'+''.join(lines[node.lineno-1:node.end_lineno]), '\n'+name+'='+repr(value)+'\n', 'binding '+name)
for name in ('EXPECTED_SHA','EXPECTED_BYTES','ARTIFACT_ID','MEMBER_COUNT'):
    assign(name,None)
for name,value in dict(RUN_ID=49846639333,JOB_ID=153594356112,SOURCE_COUNT=11465,SOURCE_BYTES=727659582,
    RUNNER='e0897541ffd0c249ca58eb639d6e10d36ef39561',RUNNER_TREE='fa1a008f465120a1b871d481bf300be0a048f2dd',
    OBSERVER_BLOB='e670e0f2f7d34719db5ad1fc9edd408c4ba354eb',SOURCE='352d4edc034859c31fc18eb33c47b36e7d79ee65',
    TREE='6af70ab8737fd0326fb34ca4b0a5728c84902939').items():assign(name,value)
change('import ast, gzip, hashlib, io, json, stat, struct, traceback, zipfile',
       'import ast, gzip, hashlib, io, json, stat, struct, time, traceback, zipfile', 'data reader timing')
change("'schema':'hepta.private-header-core-pipeline-normal-prepare-original-data.v1'",
       "'schema':'hepta.private-header-core-pipeline-fresh-normal-original-data.v1'", 'new explicit observation schema')
change('try:\n assert type(EXPECTED_SHA)', 'started_ns=time.monotonic_ns()\ntry:\n assert type(EXPECTED_SHA)', 'own data elapsed time')
change(" r=decode(z.read('RESULT.json'));prep=decode(z.read('preparation/report.json'))\n",
       " r=decode(z.read('RESULT.json'))\n report['original_observation_status']=r.get('status')\n"
       " assert r['schema']=='hepta.audit.private-header-core-pipeline-fresh-preseed-normal.v1'\n"
       " prep=decode(z.read('preparation/report.json'))\n", 'actual fresh report identity')
start=text.index(' assert len(r[\'calls\'])==1\n')
end=text.index(" assert r['inner_preparation_passed']",start)
change(text[start:end], ''' assert len(r['calls'])==2
 for outer,prefix in zip(r['calls'],('preseed-owner/','')):
  assert outer['returncode']==0 and not outer['timed_out'] and all(outer[k] is True for k in ('leader_reaped','process_group_absent','echild'))
  assert outer['waitpid'] is None
  for stream in ('stdout','stderr'):assert content_pin(z.read(prefix+stream))==outer[stream]
  assert not z.read(prefix+'stderr') and outer['wall_seconds']<=606
 for name in ('whole_cold_qualified','whole_native_delivery_qualified','source_control_tests_reexecuted',
              'prior_qualification_transferred','old_physical_identity_reused','prior_preseed_execution_reused'):
  assert r[name] is False,name
 for name in ('fresh_preseed_attempted','fresh_preseed_passed','preseed_source_unchanged','same_head_preseed_and_preparation'):
  assert r[name] is True,name
 assert r['source_modified'] is False and r['changed_sources']==[]
 assert r['state_before']==r['state_after']
 assert prep['changed_sources']==[] and prep['changed_development_artifacts']==[]
 assert r['limits']==dict(original_native_preseed_invocation_seconds=30,original_module_seconds=120,
  original_contract_producer_seconds=30,outer_preseed_seconds=600,outer_preparation_seconds=600,term_wait_seconds=3,kill_wait_seconds=3)
''', 'two actual owners and strict same-HEAD postconditions')
change(' assert CONTRACT in changed\n', " assert changed==[] and before==after and after_tree==TREE\n", 'no generated-source changes permitted')
change(" assert r['captured_inputs_before']==r['captured_inputs_after'] and len(r['captured_inputs_before'])==372\n",
''' assert set(r['captured_inputs_before'])==set(r['captured_inputs_after'])
 for path,first in r['captured_inputs_before'].items():
  last=r['captured_inputs_after'][path]
  assert set(first)==set(last)=={'pin','stamp','physical_identity_required'}
  assert type(first['physical_identity_required']) is bool and last['physical_identity_required'] is first['physical_identity_required']
  assert set(first['pin'])==set(last['pin'])=={'bytes','sha256'} and first['pin']==last['pin']
  if first['physical_identity_required']:assert first['stamp']==last['stamp']
 report['actual_captured_inputs']=len(r['captured_inputs_before'])
''', 'actual capture cardinality and identity flag semantics')
change(" assert {x['path'] for x in physical_changes if x['same_bytes_metadata_change_admitted']}==same_bytes_paths\n",
       " assert {x['path'] for x in physical_changes if x['same_bytes_metadata_change_admitted']}<=same_bytes_paths\n", 'only actual observed same-byte metadata changes')
change(" support_raw=z.read('generated/'+CONTRACT);support=decode(support_raw)\n",
       " support_raw=z.read('preparation/native-contract-producer.stdout');support=decode(support_raw)\n"
       " assert all(pin(support_raw)[k]==after[CONTRACT][k] for k in ('bytes','sha256','git_blob'))\n", 'actual unchanged contract output')
start=text.index(" old_raw=z.read('originals/ORIGINAL.zip')\n")
end=text.index(" plan_name='examples/hia_bootstrap/cold_build_plans/build-plan.json'\n",start)
fresh = ''' # All following data are from this fresh invocation, not a retained prior execution.
 observer=ast.parse(z.read('DRIVER.py'))
 def literal(name):
  nodes=[n for n in observer.body if isinstance(n,ast.Assign) and len(n.targets)==1
         and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
  assert len(nodes)==1
  return ast.literal_eval(nodes[0].value)
 expected_sources=literal('EXPECTED_SEED_SOURCES');expected_calls=literal('EXPECTED_SEED_CALLS')
 expected_products=literal('EXPECTED_PRODUCTS');root_rows=literal('ROOT_ROWS')
 preseed_raw=z.read('fresh-preseed/report.json');preseed=decode(preseed_raw)
 assert content_pin(preseed_raw)=={k:r['fresh_preseed'][k] for k in ('bytes','sha256')}
 assert preseed['schema']=='hepta.hia.current-independent-entry-tools.v1'
 assert preseed['passed'] is True and preseed['source']==r['source']
 assert preseed['current_source_pins_preserved'] is True
 assert all(preseed[k] is False for k in ('whole_cold_qualified','whole_native_delivery_qualified',
  'target_or_successor_compiler_used','historical_qualification_reused'))
 assert preseed['sources']==expected_sources and len(expected_sources)==16
 assert tuple(x['label'] for x in preseed['invocations'])==expected_calls and len(expected_calls)==61
 assert tuple(sorted(preseed['products']))==expected_products and len(expected_products)==6
 for name,value in expected_sources.items():
  assert value=={k:before[name][k] for k in ('bytes','sha256')}=={k:after[name][k] for k in ('bytes','sha256')}
 original_seed_root=Path(r['fresh_preseed']['path']).parent
 original_evidence=original_seed_root.parent
 def seed_member(locator):
  path=Path(locator)
  assert path.is_absolute() and '..' not in path.parts and path.is_relative_to(original_seed_root)
  member='fresh-preseed/'+path.relative_to(original_seed_root).as_posix()
  assert member in members
  return member
 seed_calls=[]
 for number,call in enumerate(preseed['invocations']):
  assert call['returncode']==0 and call['stderr']==content_pin(b'')
  stem='fresh-preseed/calls/%03d-%s' % (number,call['label'])
  for suffix,key in (('.stdin.bin','input'),('.stdout.bin','stdout'),('.stderr.bin','stderr')):
   assert content_pin(z.read(stem+suffix))==call[key]
  image=z.read(seed_member(call['executable']))
  assert content_pin(image)==call['executable_pin']
  seed_calls.append(dict(label=call['label'],executable=pin(image),input=members[stem+'.stdin.bin'],
                         stdout=members[stem+'.stdout.bin'],stderr=members[stem+'.stderr.bin']))
 for row in preseed['historical_bootstrap_inputs']+preseed['initial_roots']:
  assert content_pin(z.read(seed_member(row['path'])))=={k:row[k] for k in ('bytes','sha256')}
 assert [{k:row[k] for k in ('name','bytes','sha256')} for row in preseed['historical_bootstrap_inputs']]==root_rows
 assert [row['name'] for row in preseed['initial_roots']]==[row['name'] for row in root_rows]
 for name,row in preseed['products'].items():
  assert row['path']==str(original_seed_root/'products'/name)
  assert content_pin(z.read(seed_member(row['path'])))=={k:row[k] for k in ('bytes','sha256')}
 current_roots={row['name']:row for row in preseed['initial_roots']}
 for row in root_rows:
  if row['name'] not in ('hia-cold-qualification-driver','hia-cold-process-owner'):
   assert {k:current_roots[row['name']][k] for k in ('name','bytes','sha256')}==row
 derivations=preseed['current_root_derivations']
 assert derivations==r['fresh_preseed']['current_root_derivations']
 driver=derivations['hia-cold-qualification-driver'];owner=derivations['hia-cold-process-owner']
 assert driver['source_path']=='examples/hia_bootstrap/cold_qualification_driver.hepta'
 assert driver['source']==expected_sources[driver['source_path']]
 assert driver['independent_complete_byte_comparison'] is True and driver['whole_cold_qualification_claimed'] is False
 assert owner['schema']=='hepta.hia.current-owner-root-derivation.v1'
 assert owner['helper_source_head']==SOURCE and owner['native_profile']=='v1' and owner['whole_cold_qualification_claimed'] is False
 assert all(owner[k] is True for k in ('historical_complete_byte_comparison','independent_complete_byte_comparison',
  'native_stdout_selected','policy_source_generation_equal','unchanged_packer_source'))
 for name,row in (('hia-cold-qualification-driver',driver),('hia-cold-process-owner',owner)):
  assert row['product']=={k:current_roots[name][k] for k in ('bytes','sha256')}
 for name,expected in owner['authoring_inputs'].items():
  assert set(expected)=={'path','bytes','sha256'} and expected['path']==r['source']+'/'+name
  assert {k:expected[k] for k in ('bytes','sha256')}=={k:before[name][k] for k in ('bytes','sha256')}
 author=driver['independent_reference_author']
 author_name=Path(author['path']).relative_to(Path(r['source'])).as_posix()
 assert {k:author[k] for k in ('bytes','sha256')}=={k:before[author_name][k] for k in ('bytes','sha256')}
 preseed_driver='tools/hia_native_cold_preseed.py'
 assert preseed['driver']['path']==r['source']+'/'+preseed_driver
 assert {k:preseed['driver'][k] for k in ('bytes','sha256')}=={k:before[preseed_driver][k] for k in ('bytes','sha256')}
 transport_raw=z.read('inputs/original-roots.zip')
 assert pin(transport_raw)=={k:literal('BOUND_INPUTS')['root_transport'][k] for k in ('bytes','sha256','git_blob')}
 root_inventory=decode(z.read('inputs/original-roots/original-roots.json'))
 assert pin(z.read('inputs/original-roots/original-roots.json'))==literal('ROOT_RECEIPT_PIN')
 assert root_inventory['historical_qualification_reused'] is False
 assert [{k:x[k] for k in ('name','bytes','sha256')} for x in root_inventory['bootstrap']]==root_rows
 with zipfile.ZipFile(io.BytesIO(transport_raw)) as transport:
  assert len(transport.infolist())==8 and set(transport.namelist())=={x['name'] for x in root_rows}|{'original-roots.json'}
  for item in transport.infolist():
   assert transport.read(item)==z.read('inputs/original-roots/'+item.filename)
 locator_raw=z.read('inputs/root-transport-locators.json');locator=decode(locator_raw)
 assert preseed['initial_root_receipt']['path']==str(original_evidence/'inputs/root-transport-locators.json')
 assert content_pin(locator_raw)=={k:preseed['initial_root_receipt'][k] for k in ('bytes','sha256')}
 for prior,current in zip(root_inventory['bootstrap'],locator['bootstrap']):
  assert current['path']==str(original_evidence/'inputs/original-roots'/current['name'])
  current['path']=prior['path']
 assert locator==root_inventory and (json.dumps(locator,sort_keys=True,indent=2)+'\\n').encode()==z.read('inputs/original-roots/original-roots.json')
 seed_source_raw=gzip.decompress(z.read('PRESEED_SOURCE_AFTER.json.gz'))
 assert seed_source_raw==gzip.decompress(z.read('SOURCE_BEFORE.json.gz'))
 assert content_pin(seed_source_raw)=={k:r['preseed_source_after'][k] for k in ('bytes','sha256')}
 source_physical=[]
 for label in ('before','after'):
  compressed=z.read('PRESEED_PHYSICAL_'+label.upper()+'.json.gz');data=gzip.decompress(compressed)
  declaration=r['preseed_source_physical_'+label]
  assert content_pin(compressed)==declaration['compressed']
  assert content_pin(data)=={k:declaration[k] for k in ('bytes','sha256')}
  physical=decode(data)
  assert len(physical)==declaration['files']==SOURCE_COUNT and set(physical)==set(before)
  for name,row in physical.items():
   assert len(row)==7 and all(type(x) is int for x in row) and row[2]==before[name]['bytes']
   assert row[6]==1 and stat.S_ISREG(row[5]) and stat.S_IMODE(row[5])==(0o755 if before[name]['mode']=='100755' else 0o644)
  source_physical.append(data)
 assert source_physical[0]==source_physical[1]
 producer=z.read('fresh-preseed/products/hia-source-contract')
 assert content_pin(producer)=={k:prep['native_producer'][k] for k in ('bytes','sha256')}
 assert prep['calls'][4]['argv']==[prep['native_producer']['path']]
 assert prep['native_producer']['path']==str(original_seed_root/'products/hia-source-contract')
 assert r['captured_inputs_before'][prep['native_producer']['path']]['pin']==content_pin(producer)
 request=decode(z.read('preparation/native-contract-producer.owner.json.request.json'))
 script=ast.parse(request['command'][-1])
 assigns=[n for n in script.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Tuple)]
 assert len(assigns)==1
 path,size,digest,argv,env=ast.literal_eval(assigns[0].value)
 assert path.endswith('/preparation/native-contract-producer.input') and size==len(wire) and digest==pin(wire)['sha256']
 assert argv==prep['calls'][4]['argv'] and env=={'PATH':''}
 report['fresh_preseed']=dict(original_report=pin(preseed_raw),native_calls=61,sources=16,products=6,
  original_bootstrap_roots=7,actual_roots=7,actual_derivations=derivations,source_head=SOURCE,
  complete_streams_and_executables_checked=True,source_physical_before_after_equal=True,
  current_root_transport=pin(transport_raw),producer=pin(producer),new_reader_product_execution=False)
 report['fresh_preseed_calls']=seed_calls
'''
change(text[start:end],fresh,'current complete fresh61 and seven-root original bytes')
change(" report.update(original_normal_prepare_status='PASS',outer_seconds=outer['wall_seconds'],observer_seconds=r['wall_seconds'],original_372_captured_file_observations_exact=True,source_control_tests_reexecuted=False,source_commit_unchanged=True,status='DATA_READBACK_PASS')\n",
       " report.update(original_normal_prepare_status='PASS',outer_call_seconds=[x['wall_seconds'] for x in r['calls']],observer_seconds=r['wall_seconds'],original_captured_file_observations_checked=True,source_control_tests_reexecuted=False,source_commit_unchanged=True,status='DATA_READBACK_PASS')\n", 'only actual new observer and capture results')
change(" (ROOT/'READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\\n')\n",
       " report['data_readback_elapsed_ns']=time.monotonic_ns()-started_ns\n (ROOT/'READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\\n')\n", 'record actual data readback elapsed')
change(" print(json.dumps({k:v for k,v in report.items() if k not in ('members','calls')},sort_keys=True))\n",
       " print(json.dumps({k:report.get(k) for k in ('status','original_observation_status','source','run','job','artifact','archive','prepared_source','data_readback_elapsed_ns','error')},sort_keys=True))\n", 'bounded terminal output')
ast.parse(text)
restored=text
for row in reversed(edits):
    assert restored.count(row['after'])==1,row['label']
    restored=restored.replace(row['after'],row['before'],1)
assert restored==base
def functions(raw):
    lines=raw.splitlines(True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
assert functions(base)==functions(text)
assert not any((isinstance(n,ast.ImportFrom) and n.module != 'pathlib') or (isinstance(n,ast.Import) and any(a.name.split('.')[0] in ('subprocess','hepta','tools') for a in n.names)) for n in ast.walk(ast.parse(text)))
OUT.mkdir(exist_ok=True)
(OUT/'read_original.py').write_text(text)
(OUT/'SOURCE.diff').write_text(''.join(difflib.unified_diff(base.splitlines(True),text.splitlines(True),fromfile='5c69-normal-reader',tofile='fresh1919-reader')))
(OUT/'EDITS.json').write_text(json.dumps(edits,sort_keys=True,indent=2)+'\n')
result=dict(status='UNBOUND_DATA_READER_STATIC_PASS',before=pin(base),after=pin(text),complete_inverse=True,
            original_functions_unchanged=sorted(functions(base)),actual_artifact_bindings_pending=4,
            project_imports=False,product_executed=False)
(OUT/'STATIC.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result))
