import json,zipfile,hashlib,stat
from pathlib import Path
root=Path('/workspace/scratch/38b49c2e4241/runtime-38b4/current-main-io')
raw=(root/'originals/current-main-child-io-5ba101-originals.zip').read_bytes()
def pin(b):return {'bytes':len(b),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),'sha256':hashlib.sha256(b).hexdigest()}
def tree(mapping):
 root={}
 for path,row in mapping.items():
  parts=path.split('/');node=root
  for part in parts[:-1]:node=node.setdefault(part,{})
  assert parts[-1] not in node;node[parts[-1]]=(row['mode'],row['git_blob'])
 def digest(node):
  rows=[]
  for name,value in node.items():
   directory=isinstance(value,dict);mode='40000' if directory else value[0];sha=digest(value) if directory else value[1]
   rows.append((name+('/' if directory else ''),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
  body=b''.join(b for _,b in sorted(rows))
  return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
 return digest(root)
with zipfile.ZipFile(__import__('io').BytesIO(raw)) as z:
 assert len(z.namelist())==37 and z.testzip() is None
 manifest=json.loads(z.read('MANIFEST.json'))
 assert {r['path'] for r in manifest['files']}==set(z.namelist())-{'MANIFEST.json'}
 for r in manifest['files']:assert pin(z.read(r['path']))=={k:r[k] for k in ['bytes','git_blob','sha256']}
 result=json.loads(z.read('RESULT.json'));assert result['status']=='PASS'
 maps={n:json.loads(z.read(n)) for n in z.namelist() if n.endswith('-map.json')}
 before=maps['before.source-map.json'];after=maps['after.source-map.json']
 assert len(before)==len(after)==3372 and sum(r['bytes'] for r in after.values())==91092753
 assert tree(before)=='3751574da00c50e048830878983d0c0f02e4c019'
 assert tree(after)==result['generated_source_tree']=='308d61456d9765d0cf095b9001f0f3b813edab7d'
 assert maps['before.source-map.json']==maps['after-io.source-map.json']
 assert maps['before.physical-map.json']==maps['after-io.physical-map.json']
 assert maps['prepared.source-map.json']==after
 assert maps['prepared.physical-map.json']==maps['after.physical-map.json']
 delta=[p for p in before if before[p]!=after[p]]
 pdelta=[p for p in before if maps['before.physical-map.json'][p]!=maps['prepared.physical-map.json'][p]]
 assert delta==pdelta==['docs/HIA_SELFHOST_CORE_SUPPORT.json']
 for m in ['before.physical-map.json','after-io.physical-map.json','prepared.physical-map.json','after.physical-map.json']:
  assert all(stat.S_ISREG(r['mode']) and r['nlink']==1 and r['mode']&0o777 in (0o644,0o755) for r in maps[m].values())
 for label in ['01-io','02-normal-contract','03-original-source','04-contract-check']:
  call=next(c for c in result['calls'] if c['label']==label);owner=json.loads(z.read(label+'/owner.json'))
  assert owner['returncode']==0 and owner['timed_out'] is False and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and owner['cleanup']['leader_reaped']
  assert owner['qualification_seconds']==180 and owner['cleanup_seconds']==3
  assert pin(z.read(label+'/owner.json'))['sha256']==call['owner']['receipt_sha256']
  assert pin(z.read(label+'/owner.json.request.json'))['sha256']==owner['request_sha256']
  for stream in ['stdout','stderr']:assert pin(z.read(label+'/'+stream))==call[stream]
 assert [c['tests_run'] for c in result['calls'] if 'tests_run'in c]==[5,48]
 assert all(c.get('skipped',0)==0 for c in result['calls'])
 old=json.loads(z.read('contract.before.json'));new=json.loads(z.read('contract.generated.json'))
 for p in ['tests/test_hia_selfhost.py','tools/hia_selfhost_child.py']:old['source_identity']['files'][p]=new['source_identity']['files'][p]
 assert old==new
 report={'schema':'hepta.audit.current-main-io-original-readback.v1','status':'PASS','artifact_id':16851714495,'archive':pin(raw),'members':37,'expanded_bytes':sum(x.file_size for x in z.infolist()),'manifest_items':36,'all_member_pin_match':True,'source_files':3372,'source_bytes':91092753,'before_tree':tree(before),'prepared_tree':tree(after),'io_source_and_physical_unchanged':True,'normal_writer_only_changed':delta,'original_controls_source_and_physical_unchanged':True,'normal_contract_delta_only_two_source_sha':True,'actual_tests':53,'skipped':0,'calls':4,'qualification_seconds_per_call':180,'cleanup_seconds_per_call':3,'all_actual_owner_cleanup':True,'historical_descendant_inventory_complete':False,'native_main_executed':False,'cold_executed':False,'product_reexecuted_for_readback':False,'original_result':pin(z.read('RESULT.json'))}
 out=json.dumps(report,indent=2,sort_keys=True)+'\n';(root/'READBACK-RESULT.json').write_text(out)
 print(json.dumps({'report':report,'pin':pin(out.encode())},indent=2))

