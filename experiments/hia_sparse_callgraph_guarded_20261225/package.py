from pathlib import Path
import hashlib,json,zipfile,shutil,stat
p=Path(__file__).resolve().parent;d=p/'publish';d.mkdir()
old=Path('/tmp/hia-keyword-pack-intervals-1224/timing-prep/campaign-inputs-corrected/old/inputs')
old_harness=Path('/tmp/hia-lookup-hash-prefilter-1702-1224/qualify_lookup.py')
deps=p/'actual-inputs';deps.mkdir()
for name in ('B3-initializer.image.bin','B3-semantic.image.bin','B3-packer.image.bin','B3-bundle.image.bin','independent-keyword-names-reference.json'):
    shutil.copy2(old/name,deps/name)
shutil.copy2(old_harness,deps/'historical-native-vm-observer.py')
roots={'actual':p/'actual','generated':p/'generated','actual-inputs':deps};rows={};unique={}
def fsha(f):
    h=hashlib.sha256()
    with f.open('rb') as r:
        for b in iter(lambda:r.read(1<<20),b''):h.update(b)
    return h.hexdigest()
for label,root in roots.items():
    for f in sorted(root.rglob('*')):
        if not f.is_file():continue
        assert not f.is_symlink()
        h=fsha(f);name=label+'/'+str(f.relative_to(root))
        rows[name]={'sha256':h,'bytes':f.stat().st_size,'mode':stat.S_IMODE(f.stat().st_mode)};unique.setdefault(h,f)
for name in ('candidate.py','reference.py','proof.md','actual.py','run_owner.py','package.py'):
    f=p/name;h=fsha(f);rows['author-harness/'+name]={'sha256':h,'bytes':f.stat().st_size,'mode':stat.S_IMODE(f.stat().st_mode)};unique.setdefault(h,f)
roots['author-harness']=p
q=p/'raw-content.zip'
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
persist=Path('/workspace/scratch/686d2b155c4e/hia-1702-cold-raw/2029-sparse-callgraph-correctness-content.zip')
assert not persist.exists();shutil.copyfile(q,persist);assert fsha(persist)==packed
(d/'raw-custody.json').write_text(json.dumps({'schema':'dot.hia.sparse-callgraph.native-proof-content.v1','original_raw_files':rows,'unique_blobs':len(unique),'raw_bytes':sum(r['bytes'] for r in rows.values()),'packed_bytes':size,'packed_sha256':packed,'parts':parts,'every_original_file_exact_byte_mode_readback':True,'recovery':'concatenate ordered raw-content.zip parts; each archive entry named by exact raw SHA; restore original paths/modes from inventory'},sort_keys=True,indent=2)+'\n')
for name in ('candidate.py','reference.py','proof.md','actual.py','run_owner.py','package.py'):
    shutil.copyfile(p/name,d/name)
for name in ('qualification.json','helper-builds.json','full-builds.json'):
    shutil.copyfile(p/'actual/candidate'/name,d/name)
for name in ('owner.json','stdout.log','stderr.log'):
    shutil.copyfile(p/'actual'/name,d/name)
shutil.copyfile(p/'generated/generation.json',d/'generation.json')
print(len(rows),len(unique),sum(r['bytes'] for r in rows.values()),size,len(parts),packed)
