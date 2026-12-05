from pathlib import Path
import ast,base64,collections,hashlib,json,struct

ROOT=Path(__file__).resolve().parent
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

all_chunks=json.loads((ROOT/'policy-v1-readbacks.json').read_bytes())
output=ROOT/'actual-policy-v1';output.mkdir(exist_ok=True)
names={'report':'report.json','stderr':'controls.stderr','cases':'cases.json','owner':'controls.owner.json','before':'source-before.json','after':'source-after.json'}
files={}
for key,chunks in all_chunks.items():
 offset=0;result=bytearray();version=chunks[0]['version']
 for index,chunk in enumerate(chunks):
  assert chunk['version']==version and chunk['offset']==offset
  data=base64.b64decode(chunk['data_base64'],validate=True)
  assert hashlib.sha256(data).hexdigest()==chunk['chunk_sha256']
  offset+=len(data);assert offset==chunk['next_offset']
  assert chunk['eof']==(index==len(chunks)-1)
  result.extend(data)
 assert offset==chunks[-1]['size']
 raw=bytes(result);files[key]=raw
 path=output/names[key]
 if path.exists():assert path.read_bytes()==raw
 else:
  with path.open('xb') as stream:stream.write(raw)
report=json.loads(files['report']);owner=json.loads(files['owner']);cases=json.loads(files['cases'])
assert pin(files['report'])=={'bytes':4746,'sha256':'4ba25853f3cad421fd19d529e3df9b901b69bc3382a070a6a8dedb91298168b9','git_blob':'141a828891d20297584138b035a48112bdfaf115'}
assert report['passed'] and report['owner']['returncode']==0 and not report['owner']['timed_out']
for key in ('stderr','cases','owner','before','after'):
 assert pin(files[key])==report['artifacts'][names[key]]
assert files['before']==files['after']
assert report['source_before_after_equal'] and report['owner_before_after_equal']
assert set(report['owner'])-set(owner)=={'receipt_sha256','supervisor_returncode'}
assert {key:value for key,value in report['owner'].items() if key in owner}==owner
assert report['owner']['receipt_sha256']==hashlib.sha256(files['owner']).hexdigest()
assert report['owner']['supervisor_returncode']==0
assert owner['qualification_seconds']==60 and owner['cleanup_seconds']==3
assert owner['cleanup']['complete'] and owner['cleanup']['leader_reaped'] and owner['cleanup']['observed_echild']
assert not owner['cleanup']['deadline_exceeded'] and not owner['cleanup']['remaining_direct_children'] and not owner['cleanup']['errors']
observed={(r['pid'],r['start_ticks']) for r in owner['direct_and_adopted_children']}
reaped={(r['pid'],r['start_ticks']) for r in owner['events'] if r['kind']=='owned_child_reaped'}
assert observed==reaped and len(observed)==1
expected=sorted(node.name for node in ast.walk(ast.parse((ROOT/'source/tests/test_hia_resolution_kernel_policy.py').read_bytes())) if isinstance(node,ast.FunctionDef) and node.name.startswith('test_'))
stderr=files['stderr'].decode();assert len(expected)==9
for name in expected:
 assert sum(line.startswith(name+' ') and line.endswith(' ... ok') for line in stderr.splitlines())==1
assert '\nRan 9 tests in ' in stderr and stderr.endswith('\n\nOK\n')
assert cases['tests']==9 and cases['errors']==cases['failures']==cases['skipped']==0
assert len(cases['cases'])==report['case_count']==1062
per_test=collections.Counter();statuses=collections.Counter()
for ordinal,row in enumerate(cases['cases']):
 assert ordinal==row['ordinal']
 request=base64.b64decode(row['request_base64'],validate=True)
 reply=base64.b64decode(row['reply_base64'],validate=True)
 assert len(request)==row['request_bytes'] and hashlib.sha256(request).hexdigest()==row['request_sha256']
 assert len(reply)==row['output_bytes'] and hashlib.sha256(reply).hexdigest()==row['reply_sha256']
 per_test[row['test'].split('.')[-1]]+=1
 if len(reply)<128:
  assert row['return']==4294967295 and reply==b'\xa5'*len(reply);statuses['short-output']+=1
 else:
  assert row['return']==128 and reply[:8]==b'HIARKR01'
  status=struct.unpack_from('<Q',reply,8)[0];assert status in (0,1,2);statuses[str(status)]+=1
  if status==1:
   assert request[:8]==b'HIARKQ01'
   formula_bytes,proof_bytes,budget=struct.unpack_from('<3Q',request,8)
   assert len(request)==32+formula_bytes+proof_bytes
   assert hashlib.sha256(request[32:32+formula_bytes]).digest()==reply[64:96]
   assert hashlib.sha256(request[32+formula_bytes:]).digest()==reply[96:128]
assert sorted(per_test)==expected
review={'schema':'hepta.root.resolution-kernel.source-policy-independent-read.v1','report':pin(files['report']),'case_artifact':pin(files['cases']),'case_count':1062,'test_count':9,'per_test':dict(per_test),'statuses':dict(statuses),'every_chunk_and_packet_reply_sha_verified':True,'nine_original_source_attributes_equal':True,'source_count':4,'original_owner_pid_start_cleanup_checked':True,'owner_seconds':report['elapsed_ns']/1e9,'cleanup_seconds':owner['cleanup']['elapsed_ns']/1e9,'python':report['python'],'policy_sha256':report['policy_sha256'],'native_executed':False,'installed_qualified':False}
(ROOT/'policy-v1-independent-read.json').write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
print(json.dumps(review,sort_keys=True))
