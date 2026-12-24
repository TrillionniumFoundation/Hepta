from pathlib import Path
import hashlib,json,zipfile,shutil,stat
p=Path(__file__).resolve().parent;d=p/'publish';d.mkdir();roots={'actual-run':p/'actual-run','preflight-fixed':p/'preflight-fixed'};rows={};unique={}
def fsha(f):
 h=hashlib.sha256()
 with f.open('rb') as r:
  for b in iter(lambda:r.read(1<<20),b''):h.update(b)
 return h.hexdigest()
for label,root in roots.items():
 for f in sorted(root.rglob('*')):
  if not f.is_file():continue
  assert not f.is_symlink();h=fsha(f);name=label+'/'+str(f.relative_to(root));rows[name]={'sha256':h,'bytes':f.stat().st_size,'mode':stat.S_IMODE(f.stat().st_mode)};unique.setdefault(h,f)
q=d/'raw-content.zip'
with zipfile.ZipFile(q,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for h,f in sorted(unique.items()):
  info=zipfile.ZipInfo(h);info.compress_type=zipfile.ZIP_DEFLATED
  with z.open(info,'w') as w,f.open('rb') as r:shutil.copyfileobj(r,w,1<<20)
with zipfile.ZipFile(q) as z:
 assert set(z.namelist())==set(unique)
 for name,r in rows.items():
  label,path=name.split('/',1);f=roots[label]/path;h=hashlib.sha256();n=0
  with f.open('rb') as a,z.open(r['sha256']) as b:
   while True:
    x=a.read(1<<20);y=b.read(1<<20);assert x==y
    if not x:break
    h.update(x);n+=len(x)
  assert h.hexdigest()==r['sha256'] and n==r['bytes'] and stat.S_IMODE(f.stat().st_mode)==r['mode']
packed=fsha(q);size=q.stat().st_size;parts=[];check=hashlib.sha256()
with q.open('rb') as r:
 for i,b in enumerate(iter(lambda:r.read(180000),b'')):
  name=f'raw-content.zip.part{i:03d}';(d/name).write_bytes(b);h=hashlib.sha256(b).hexdigest();parts.append({'path':name,'sha256':h,'bytes':len(b)})
for row in parts:
 b=(d/row['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==row['sha256'];check.update(b)
assert check.hexdigest()==packed
# Additional durable exact same compact evidence container; raw expanded retained until root release.
persist=Path('/workspace/scratch/686d2b155c4e/hia-1702-cold-raw/2017-keyword-interval-correctness-content.zip');assert not persist.exists();shutil.copyfile(q,persist);assert fsha(persist)==packed;q.unlink()
(d/'raw-custody.json').write_text(json.dumps({'schema':'dot.hia.keyword-interval.native-proof-content.v1','original_raw_files':rows,'unique_blobs':len(unique),'raw_bytes':sum(r['bytes'] for r in rows.values()),'packed_bytes':size,'packed_sha256':packed,'parts':parts,'every_original_file_exact_byte_mode_readback':True,'recovery':'concatenate ordered raw-content.zip parts; each archive entry named by exact raw SHA; restore original paths/modes from inventory'},sort_keys=True,indent=2)+'\n')
for name in ('candidate.py','old-pack-loop.txt','candidate-pack-loop.txt','prove.py','prove-independent.py','symbolic-proof.json','scope-proof.md','actual-plan.md','preflight.py','preflight-first.py','preflight-first-refusal.json','actual.py','run_owner.py','package.py'):
 shutil.copyfile(p/name,d/name)
for name in ('qualification.json','helper-builds.json','historical-observer-comparison.json','explicit-comparison.json','independent-vm.json','actual-traps.json','compiler-builds.json','candidate-own-recurrence.json','input-custody.json','complete-snapshot-observer.py'):
 shutil.copyfile(p/'actual-run/candidate'/name,d/name)
for name in ('owner.json','owner.json.request.json','stdout.log','stderr.log'):
 shutil.copyfile(p/'actual-run'/name,d/name)
shutil.copyfile(p/'preflight-fixed/report.json',d/'source-preflight.json')
print(len(rows),len(unique),sum(r['bytes'] for r in rows.values()),size,len(parts),packed)
