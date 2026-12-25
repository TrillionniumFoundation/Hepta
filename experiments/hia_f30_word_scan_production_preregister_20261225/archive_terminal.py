"""Losslessly preserve one actual terminal or refused scope before next run."""
from pathlib import Path
import hashlib,json,zipfile,stat,shutil,sys,gzip
P=Path;home=P(__file__).resolve().parent;scope=sys.argv[1]
p=home/scope;out=home/(scope+'-publish');out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert (p/'owner.json').is_file(),'actual owner terminal required'
rows={};unique={}
for f in sorted(p.rglob('*')):
    if not f.is_file():continue
    assert not f.is_symlink();raw=f.read_bytes();h=sha(raw);rows[str(f.relative_to(p))]={'sha256':h,'bytes':len(raw),'mode':stat.S_IMODE(f.stat().st_mode)};unique.setdefault(h,f)
archive=home/(scope+'-complete-content.zip')
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for h,f in sorted(unique.items()):
        info=zipfile.ZipInfo(h);info.compress_type=zipfile.ZIP_DEFLATED
        with z.open(info,'w') as w,f.open('rb') as r:shutil.copyfileobj(r,w,1<<20)
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(unique)
    for name,r in rows.items():
        f=p/name;raw=f.read_bytes();assert raw==z.read(r['sha256']) and sha(raw)==r['sha256'] and len(raw)==r['bytes'] and stat.S_IMODE(f.stat().st_mode)==r['mode']
parts=[];h=hashlib.sha256()
with archive.open('rb') as f:
    for i,b in enumerate(iter(lambda:f.read(180000),b'')):
        name=f'{scope}-complete-content.zip.part{i:03d}';(out/name).write_bytes(b);parts.append({'path':name,'sha256':sha(b),'bytes':len(b)})
for r in parts:
    b=(out/r['path']).read_bytes();assert sha(b)==r['sha256'];h.update(b)
assert h.hexdigest()==sha(archive.read_bytes())
(out/'raw-custody.json').write_text(json.dumps({'scope':scope,'preregister_sha256':sha((home/'preregister.json').read_bytes()),
    'original_raw_files':rows,'unique_contents':len(unique),'original_raw_bytes':sum(v['bytes'] for v in rows.values()),
    'packed_bytes':archive.stat().st_size,'packed_sha256':h.hexdigest(),'parts':parts,'every_raw_byte_and_mode_independently_verified':True,
    'actual_terminal_owner_sha256':sha((p/'owner.json').read_bytes()),'recovery':'join ordered parts; each content hash named ZIP entry; restore paths/modes'},indent=2,sort_keys=True)+'\n')
for name in ('owner.json','stdout.log','stderr.log'):
    if (p/name).exists():shutil.copyfile(p/name,out/name)
for f in sorted((p/'candidate').glob('*.json')) if (p/'candidate').exists() else ():
    b=f.read_bytes()
    if len(b)>80000:
        z=gzip.compress(b,compresslevel=6,mtime=0);q=out/(f.name+'.gz');q.write_bytes(z);assert gzip.decompress(q.read_bytes())==b
    else:(out/f.name).write_bytes(b)
print(scope,len(rows),sum(v['bytes'] for v in rows.values()),len(unique),archive.stat().st_size,len(parts),h.hexdigest())
