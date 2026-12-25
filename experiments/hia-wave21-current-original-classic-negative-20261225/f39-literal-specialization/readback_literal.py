"""Independent exact raw response and complete archive readback; no execution."""
import hashlib,json,struct,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent;D=Path('/tmp/hia-f39-literal-quality')
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def raw(label):
 r=read(D/(label+'.receipt.json'));b=(D/(label+'.response.bin')).read_bytes();e=(D/(label+'.stderr.bin')).read_bytes();assert h(b)==r['response_sha256'] and h(e)==r['stderr_sha256']
 if r['returncode']==0:
  assert b[:8]==b'HIAOBR02'
  end=len(b)-r['capacity']-r['workspace_size'];out=b[end:end+r['capacity']];work=b[end+r['capacity']:]
  assert h(b[24:end])==r['source_sha256'] and h(out)==r['output_sha256']==r['shared_sha256'] and h(work)==r['workspace_sha256'] and struct.unpack_from('<Q',b,8)[0]==r['status']
  return r['status'],out,work
 assert r['returncode']==-4 and not b and r['shared_sha256']==h(b'\xa5'*r['capacity'])
 return None,b'\xa5'*r['capacity'],None
owner=read(D/'owner.json');assert owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
res=read(D/'result.json');matrix=read(D/'helper-matrix.json')
for i,row in enumerate(matrix):
 a=raw(f'helper-{i:04d}-old');b=raw(f'helper-{i:04d}-new');assert a==b
 if row['native_return']:assert a==(0,struct.pack('<Q',int.from_bytes(bytes([row['fill']])*4,'little')),bytes([row['fill']])*row['n'])
 else:assert a==(None,b'\xa5'*8,None)
for i,row in enumerate(read(D/'dynamic-matrix.json')):assert raw(f'dynamic-{i:02d}-old')==raw(f'dynamic-{i:02d}-new')
assert raw('C1')==raw('C2')==raw('C3')
assert all(h((D/(k+'.image.bin')).read_bytes())==res['candidate_image_sha256'] for k in ('C1','C2','C3'))
corp=R.parent/'timing-corpus'
for row in res['comparisons']:
 label=row['label'];a=raw('original-'+label);b=raw('candidate-'+label);prior=(corp/(label+'.output.bin')).read_bytes();receipt=read(corp/(label+'.receipt.json'))
 assert a==b and a[1]==prior and h(prior)==receipt['output_sha256'] and a[0]==receipt['result_u64']
 assert {k:int.from_bytes(a[2][int(k):int(k)+8],'little') for k in receipt['workspace_header']}==receipt['workspace_header']
files={p.name:{'bytes':p.stat().st_size,'sha256':h(p.read_bytes())} for p in sorted(D.iterdir()) if p.is_file()}
z=R/'quality-raw.zip'
with zipfile.ZipFile(z,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as f:
 for p in sorted(D.iterdir()):
  if p.is_file():f.write(p,p.name)
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None and len(f.namelist())==len(files)
 for p,rec in files.items():
  b=f.read(p);assert len(b)==rec['bytes'] and h(b)==rec['sha256']
v={'status':'PASS','raw_files':len(files),'uncompressed_bytes':sum(x['bytes'] for x in files.values()),'archive_bytes':z.stat().st_size,'archive_sha256':h(z.read_bytes()),'raw_manifest':files,'literal_pairs':len(matrix),'dynamic_pairs':res['dynamic_original_helper_pairs'],'compiler_pairs':len(res['comparisons']),'original_refusals_exact':res['prior_refusals_exact'],'native_trap_workspace_not_observed':True,'actual_owner_exit0_echild':True}
(R/'quality-readback.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if k!='raw_manifest'})
