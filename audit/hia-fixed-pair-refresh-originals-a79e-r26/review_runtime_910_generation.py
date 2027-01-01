import base64, hashlib, io, json, re, stat, zipfile
from pathlib import Path
ROOT=Path('/tmp/hia-root-recovered-a79e-r23')
ZIP=ROOT/'HIA_Runtime_Core_b9319740_Refresh_910d94e0_Run_53141247348_Original.zip'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def checkpin(raw,expected):assert all(pin(raw)[k]==v for k,v in expected.items()),expected
z=zipfile.ZipFile(ZIP)
def read(name):return z.read('source-pair-generation/'+name)
def doc(name):return json.loads(read(name))
report=doc('REPORT.json');pub=doc('PUBLICATION.json');controls=doc('CONTROLS.json');source_controls=doc('SOURCE_CONTROLS.json');gen=doc('GENERATION.json')
assert report['status']=='PASS_PROSPECTIVE_PUBLIC_SOURCE_GENERATION' and report['closure']==[] and report['error'] is None
assert report['input_runtime']==pub['generation_parent']=='910d94e0dadfadb4b00a41984e6a3345dd9a9c97'
assert report['base_runtime']==pub['runtime_base']=='a568484798b8236f026b3cb557c928326d7aef75'
assert report['core_commit']==pub['core_commit']=='b9319740f37d115735655490a5f3a89a5132cd19'
assert report['core_tree']==pub['core_tree']=='a12e52ce85da0ad483b8fc8b68351335323bb7b7'
assert report['owner_seconds']==180 and report['cleanup_seconds']==3 and report['whole_seconds']==570 and report['elapsed_seconds']<570
assert report['native_or_mcp_qualified'] is False and report['ordinary_source19_qualified'] is False and report['final_tuple'] is None
assert doc('PIN_PROJECTIONS.json')==[] and pub['source_generation_only'] is True and len(report['owners'])==3
for owner in report['owners']:
 assert owner['returncode']==0 and owner['error'] is None and not owner['interrupted'] and owner['leader_reaped'] and owner['observed_echild'] and owner['group_remaining'] is False and owner['elapsed_seconds']<=183
 r=owner['owner'];q=read(r['request']);s=read(r['receipt']);checkpin(q,r['request_pin']);checkpin(s,r['receipt_pin']);request=json.loads(q);receipt=json.loads(s)
 assert request['cleanup_seconds']==receipt['cleanup_seconds']==3 and 0<request['deadline_ns']-request['started_ns']<=180_000_000_000
 assert receipt['deadline_ns']==request['deadline_ns'] and receipt['request_sha256']==hashlib.sha256(q).hexdigest()
 assert receipt['returncode']==0 and receipt['status']=='OWNED_FORMAL_STEP_COMPLETED' and not receipt['timed_out'] and receipt['owner_error'] is None
 assert receipt['exit_observed_before_deadline'] and not receipt['event_overflow'] and receipt['interrupted_signals']==[]
 c=receipt['cleanup'];assert c['complete'] and c['leader_reaped'] and c['observed_echild'] and not c['deadline_exceeded'] and c['errors']==c['remaining_direct_children']==[] and c['elapsed_ns']<=3_000_000_000
before_raw=read('RUNTIME_BEFORE.json');generated_raw=read('RUNTIME_GENERATED.json');after_raw=read('RUNTIME_AFTER.json')
assert generated_raw==after_raw;checkpin(before_raw,pub['before_rows']);checkpin(generated_raw,pub['after_rows'])
before=json.loads(before_raw);after=json.loads(after_raw);assert before.keys()==after.keys() and len(before)==12526
assert read('CORE_BEFORE.json')==read('CORE_AFTER.json');core=doc('CORE_BEFORE.json');assert len(core)==7452
for rows in (before,after,core):
 for name,row in rows.items():
  assert not name.startswith('/') and '..' not in name.split('/') and row['mode'] in ('100644','100755')
  assert len(row['native9'])==9 and all(type(v) is int for v in row['native9']) and row['native9'][6]==row['bytes'] and stat.S_ISREG(row['native9'][2]) and row['native9'][3]==1
for rows in (before,core):assert all(x['actual_git_blob']==x['git_blob'] for x in rows.values())
tree_count=0
def tree(rows):
 nested={}
 for name,row in rows.items():
  parts=name.split('/');cursor=nested
  for part in parts[:-1]:cursor=cursor.setdefault(part,{})
  assert parts[-1] not in cursor;cursor[parts[-1]]=(row['mode'],row['actual_git_blob'])
 def walk(node):
  global tree_count
  entries=[]
  for name,value in node.items():
   if isinstance(value,dict):mode,oid='40000',walk(value);key=name+'/'
   else:mode,oid=value;key=name
   entries.append((key.encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(oid)))
  raw=b''.join(v for _,v in sorted(entries));tree_count+=1;return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 return walk(nested)
assert tree(before)=='2e64329314f043114d59ebf094a324b5d719d6e6' and tree(core)==report['core_tree'];after_tree=tree(after)
physical_changed=sorted(name for name in before if before[name]!=after[name]);content_changed=sorted(name for name in before if before[name]['actual_git_blob']!=after[name]['actual_git_blob'])
assert physical_changed==[x['path'] for x in pub['files']] and len(physical_changed)==report['publication_file_count']==7
assert content_changed==['config/hia-product-ancestry.json'] and set(physical_changed)<=set(gen['allowed_output_paths'])
seed_review=json.loads((ROOT/'same-core-seed-root-review.json').read_bytes());assert all(before[name]==after[name] for name in seed_review['same_core_fixed_inputs'])
payload=read('PUBLICATION_PAYLOAD.zip');checkpin(payload,{k:report['publication_payload'][k] for k in ('bytes','sha256')});nested=zipfile.ZipFile(io.BytesIO(payload))
assert set(nested.namelist())=={'PUBLICATION.json'}|{'payload/'+name for name in physical_changed} and nested.read('PUBLICATION.json')==read('PUBLICATION.json')
elements=[];destination=ROOT/'runtime-910-generated-leaves';destination.mkdir(exist_ok=True)
for i,row in enumerate(pub['files']):
 name=row['path'];raw=nested.read('payload/'+name);checkpin(raw,row['after'])
 assert row['before']=={k:before[name][k] for k in ('bytes','sha256','git_blob')}
 assert row['after']=={'bytes':after[name]['bytes'],'sha256':after[name]['sha256'],'git_blob':after[name]['actual_git_blob']}
 assert row['mode']==before[name]['mode']==after[name]['mode'];(destination/f'{i:02d}-after.txt').write_bytes(raw)
 elements.append({'path':name,'mode':row['mode'],'type':'blob','sha':row['after']['git_blob']})
commands={}
for name in z.namelist():
 if name.startswith('source-pair-generation/commands/') and name.endswith('/COMMAND.json'):
  label=name.split('/')[-2];record=json.loads(z.read(name));assert record['returncode']==0 and not record['timed_out'] and record['elapsed_seconds']<=record['maximum_seconds']
  for stream in ('stdout','stderr'):checkpin(read('commands/'+label+'/'+stream),record[stream])
  commands[label]=record
expected={'source-pair-controls':[8],'catalog-controls':[29],'module-registry-controls':[28],'explicit-product-controls':[53],'formal-pair-controls':[1],'source-import-controls':[141],'current-registration-controls':[20],'reviewed-source-refusal-controls':[16,18],'arm-source-qualification-controls':[55],'arm-exporter-controls':[117]}
for label,counts in expected.items():
 text=read('commands/'+label+'/stderr').decode();observed=[int(x) for x in re.findall(r'(?m)^Ran ([0-9]+) tests? in ',text)]
 assert observed==counts,(label,observed);assert re.search(r'(?m)^OK\s*$',text) and 'skipped=' not in text
assert controls['commands']==['source-pair-controls','catalog-controls','module-registry-controls','explicit-product-controls','formal-pair-controls','source-import-controls']
assert commands['source-import-controls']['argv'][1:]==['-I','-B','tests/test_hia_native_helper_mcp_integration.py','-v']
assert source_controls['historical_predecessor_controls']==16 and len(commands)==27
ancestry=json.loads(nested.read('payload/config/hia-product-ancestry.json'));assert ancestry['anchor_commit']==report['input_runtime']
for row in ancestry['commits']:
 raw=base64.b64decode(row['raw_commit_base64'],validate=True);assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
 oid=hashlib.sha1(b'commit '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert oid==row.get('sha',row.get('commit',row.get('oid')))
review={'schema':'hepta.runtime.same-core-generated-child-root-review.v1','status':'PASS_SOURCE_GENERATION_ONLY','generation_run':53141247348,'attempt':1,'generation_parent':report['input_runtime'],'runtime_base':report['base_runtime'],'base_tree':'2e64329314f043114d59ebf094a324b5d719d6e6','tree':after_tree,'tree_elements':elements,'core':report['core_commit'],'core_tree':report['core_tree'],
 'archive':pin(ZIP.read_bytes()),'original_members':122,'original_expanded_bytes':32960850,'source_files':len(after),'source_bytes':sum(x['bytes'] for x in after.values()),'core_source_files':len(core),'complete_core_before_after_bytes_equal':True,'runtime_generated_and_final_bytes_equal':True,'fixed_inputs_unchanged':13,
 'generated_leaves':7,'changed_content_leaves':content_changed,'public_controls':260,'test_counts':expected,'generation_prechecks':[7,3],'commands':sorted(commands),'owner_seconds':180,'cleanup_seconds':3,'whole_seconds':570,'elapsed_seconds':report['elapsed_seconds'],'raw_native9_preserved':True,'native_or_release_qualified':False}
(ROOT/'runtime-910-generated-root-review.json').write_text(json.dumps(review,indent=2)+'\n');print(json.dumps(review,indent=2))
