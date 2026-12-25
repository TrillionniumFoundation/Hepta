"""Independent raw response and prior native pin readback (no execution)."""
import hashlib,json,struct,sys,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent
D=R/'quality-run'
def h(b):return hashlib.sha256(b).hexdigest()
def read(path):return json.loads(path.read_bytes())
def raw(label):
 p=D/(label+'.response.bin');r=read(D/(label+'.receipt.json'));b=p.read_bytes()
 assert h(b)==r['response_sha256'] and h((D/(label+'.stderr.bin')).read_bytes())==r['stderr_sha256']
 if r['returncode']==0:
  assert b[:8]==b'HIAOBR02'
  end=len(b)-r['capacity']-r['workspace_size'];out=b[end:end+r['capacity']];work=b[end+r['capacity']:]
  assert h(b[24:end])==r['source_sha256'] and h(out)==r['output_sha256']==r['shared_sha256'] and h(work)==r['workspace_sha256']
  assert struct.unpack_from('<Q',b,8)[0]==r['status']
  return r['status'],out,work
 assert r['returncode']==-4 and not b and r['shared_sha256']==h(b'\xa5'*r['capacity'])
 return None,b'\xa5'*r['capacity'],None
owner=read(D/'owner.json');assert owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild']
matrix=read(D/'helper-matrix.json')
for i,row in enumerate(matrix):
 a=raw(f'helper-{i:04d}-old');b=raw(f'helper-{i:04d}-new');assert a==b
 if row['native_return']:
  assert a==(0,struct.pack('<Q',int.from_bytes(bytes([row['fill']])*4,'little')),bytes([row['fill']])*row['n'])
 else:assert a==(None,b'\xa5'*8,None)
r=read(D/'result.json')
assert raw('C1')==raw('C2')==raw('C3')
for name in r['comparisons']:
 a=raw('original-'+name);b=raw('candidate-'+name);assert a==b
 if name!='original-selfhost':
  inp=R/'inputs'/name
  prior=read(inp/'receipt.json');expected=(inp/'output.bin').read_bytes()
  assert a[0]==prior['core_u32'] and a[1]==expected and h(expected)==prior['output_sha256']
  assert {k:int.from_bytes(a[2][int(k):int(k)+8],'little') for k in prior['workspace_header']}==prior['workspace_header']
 paths=[p for p in sorted(D.iterdir()) if p.is_file()]
files={p.name:{'bytes':p.stat().st_size,'sha256':h(p.read_bytes())} for p in paths}
z=R/'quality-raw.zip'
with zipfile.ZipFile(z,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as f:
 for p in paths:f.write(p,p.name)
with zipfile.ZipFile(z) as f:
 assert f.testzip() is None and len(f.namelist())==len(files)
 for p,rec in files.items():
  b=f.read(p);assert len(b)==rec['bytes'] and h(b)==rec['sha256']
result={'status':'PASS','actual_raw_files':len(files),'uncompressed_bytes':sum(x['bytes'] for x in files.values()),'archive_bytes':z.stat().st_size,'archive_sha256':h(z.read_bytes()),'raw_manifest':files,'helper_pairs':len(matrix),'prior_native_output_and_header_pairs_exact':4,'candidate_recurrence_exact':True,'native_trap_workspace_not_observed':True,'owner_exit0_echild':True}
(R/'quality-readback.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print({k:v for k,v in result.items() if k!='raw_manifest'})
