import base64,hashlib,io,json,lzma,zipfile
from pathlib import Path
root=Path('/tmp/hia-root-r50-formal-capsule-r1')
raw=(root/'CAPSULE.original.json').read_bytes()
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
assert len(raw)==631971 and hashlib.sha256(raw).hexdigest()=='5fa9f9b2de8afd83a609ec93a52e6e1ec7b5894b3b4060f59f8238f96df65669'
c=json.loads(raw)
xz=base64.b64decode(c['payload_xz_base64'],validate=True)
assert pin(xz)==c['payload_xz']
zraw=lzma.decompress(xz)
assert pin(zraw)==c['payload_zip']
wanted={r['path']:r for r in c['files']}
actual=[]
selected=[]
with zipfile.ZipFile(io.BytesIO(zraw)) as z:
 assert len(z.infolist())==len(wanted)==73
 for i in z.infolist():
  assert i.filename in wanted and not i.is_dir()
  b=z.read(i); p=pin(b)
  assert p=={k:wanted[i.filename][k] for k in p}
  actual.append({'path':i.filename,**p})
  if i.filename.endswith('PUBLIC_COMPLETION.json'):
   completion=json.loads(b)
  if i.filename.endswith('.json') and (i.filename.endswith('REVIEW.json') or 'RELATION' in i.filename or 'SUMMARY' in i.filename):
   j=json.loads(b)
   selected.append({'path':i.filename,'keys':list(j)[:25] if isinstance(j,dict) else None,'status':j.get('status') if isinstance(j,dict) else None})
assert sum(r['bytes'] for r in actual)==6174616
assert completion['total_zip_bytes']==106722719 and completion['total_member_count']==6072 and completion['total_expanded_bytes']==567509015
assert completion['head']=='bc2d5b987a10075e98cf156ad229f16d6574cf72' and completion['run']==53254953517 and completion['attempt']==1
assert completion['new_project_or_proof_executions']==0
report={'schema':'hia.root.bc2d.formal-public-capsule-review.v1','status':'PASS','capsule':pin(raw),'payload_xz':pin(xz),'payload_zip':pin(zraw),'complete_files':73,'complete_bytes':6174616,'original_zip_count':6,'original_zip_bytes':106722719,'original_members':6072,'original_expanded_bytes':567509015,'completion':completion,'member_integrity_verified':True,'metadata_scope':'Full compressed public original bundle validation. Original proof/model scopes and historical incomplete delivery observations are preserved. No Lean, project or native execution.','selected_reader_reports':selected}
r=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
with (root/'ROOT_FORMAL_CAPSULE_REVIEW.json').open('xb') as f:f.write(r)
print(json.dumps({'review':str(root/'ROOT_FORMAL_CAPSULE_REVIEW.json'),**pin(r),'reader_reports':selected}))
