import pathlib,zipfile,hashlib,json,shutil,os
p=pathlib.Path(__file__).parent;o=p/'observed';dst=p/'publish';dst.mkdir();sha=lambda b:hashlib.sha256(b).hexdigest();enc=lambda x:json.dumps(x,sort_keys=True,indent=2).encode()+b'\n'
def file_sha(f):
 h=hashlib.sha256()
 with f.open('rb') as i:
  for b in iter(lambda:i.read(1<<20),b''):h.update(b)
 return h.hexdigest()
rows={};names={}
for f in sorted(o.rglob('*')):
 if not f.is_file():continue
 h=file_sha(f);rows[str(f.relative_to(o))]={'sha256':h,'size':f.stat().st_size,'mode':f.stat().st_mode&511};names.setdefault(h,f)
q=dst/'raw-content.zip'
with zipfile.ZipFile(q,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for h,f in sorted(names.items()):
  i=zipfile.ZipInfo(h);i.compress_type=zipfile.ZIP_DEFLATED
  with z.open(i,'w') as w,f.open('rb') as r:shutil.copyfileobj(r,w,1<<20)
with zipfile.ZipFile(q) as z:
 assert set(z.namelist())==set(names)
 for rel,r in rows.items():
  h=hashlib.sha256();count=0
  with (o/rel).open('rb') as source,z.open(r['sha256']) as compressed:
   while True:
    b=source.read(1<<20);c=compressed.read(1<<20);assert b==c
    if not b:break
    h.update(b);count+=len(b)
  assert h.hexdigest()==r['sha256'] and count==r['size']
raw_sha=file_sha(q);size=q.stat().st_size;parts=[];h=hashlib.sha256()
with q.open('rb') as r:
 for j,b in enumerate(iter(lambda:r.read(180000),b'')):
  name=f'raw-content.zip.part{j:03d}';(dst/name).write_bytes(b);parts.append({'path':name,'sha256':sha(b),'size':len(b)})
for r in parts:
 b=(dst/r['path']).read_bytes();assert sha(b)==r['sha256'];h.update(b)
assert h.hexdigest()==raw_sha;q.unlink()
(dst/'raw-custody.json').write_bytes(enc({'schema':'dot.hia.keyword.initializer.observer.raw-custody.v1','raw_files':rows,'unique_contents':len(names),'raw_bytes':sum(x['size'] for x in rows.values()),'packed_bytes':size,'packed_sha256':raw_sha,'parts':parts,'all_raw_file_bytes_verified':True,'recovery':'concatenate parts, validate packed SHA; ZIP entries named by raw SHA; restore per raw_files path/mode after exact content readback'}))
for f in ('observer_benchmark.py','scope-proof.md','candidate.patch','package.py','original/hia_selfhost_keyword_child.py','candidate/hia_selfhost_keyword_child.py'):
 out=dst/f;out.parent.mkdir(exist_ok=True);shutil.copyfile(p/f,out)
for f in ('result.json','qualification.json','owner.json','actual-buffer-controls.json','inputs/input-custody.json'):
 out=dst/f.replace('/','-');shutil.copyfile(o/f,out)
print(len(rows),len(names),sum(x['size'] for x in rows.values()),size,len(parts))
