from pathlib import Path
import hashlib,json,gzip,zipfile,shutil,stat
p=Path(__file__).resolve().parent;out=p/'publish';out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
report=json.loads((p/'actual-recovery-build-report.json').read_bytes())
art=out/'artifacts';art.mkdir();direct=[]
def copy_role(role,manifest):
    m=manifest.read_bytes();v=json.loads(m);raw=(manifest.parent/v['image_path']).read_bytes()
    assert sha(raw)==v['image_sha256']
    dest=art/role;dest.mkdir(parents=True,exist_ok=True)
    (dest/'manifest.json').write_bytes(m);compressed=gzip.compress(raw,compresslevel=6,mtime=0)
    image=dest/(v['image_path']+'.gz');image.write_bytes(compressed)
    assert gzip.decompress(image.read_bytes())==raw and (dest/'manifest.json').read_bytes()==m
    direct.append({'role':role,'manifest':str((dest/'manifest.json').relative_to(out)),'manifest_sha256':sha(m),
       'compressed_image':str(image.relative_to(out)),'compressed_sha256':sha(compressed),
       'original_image_name':v['image_path'],'original_image_sha256':sha(raw),'original_image_bytes':len(raw)})
for r in report['artifacts']:
    role=r['role']
    if role.startswith('cli-'):role='cli/'+role.removeprefix('cli-')
    copy_role(role,Path(r['manifest']))
cli=(p/'cli/manifest.json').read_bytes();(art/'cli/manifest.json').write_bytes(cli)
assert sha(cli)==report['cli_bundle_sha256']
for name in ('cold1953','cold1999'):
    z=(p/(name+'-original.json.gz')).read_bytes();raw=(p/(name+'.json')).read_bytes()
    assert gzip.decompress(z)==raw
    f=art/(name+'-original.json.gz');f.write_bytes(z)
    direct.append({'role':name,'compressed':str(f.relative_to(out)),'compressed_sha256':sha(z),
                   'exact_original_raw_sha256':sha(raw),'exact_original_raw_bytes':len(raw)})
display=p/'display-raw';display.mkdir()
for role,k in (('line','line_image'),('reason','reason_image')):
    raw=Path(report['mapping'][k]).read_bytes();f=display/(role+'.image.bin');f.write_bytes(raw)
    z=gzip.compress(raw,compresslevel=6,mtime=0);target=art/(role+'.image.bin.gz');target.write_bytes(z)
    assert gzip.decompress(target.read_bytes())==raw
    direct.append({'role':role,'compressed':str(target.relative_to(out)),'compressed_sha256':sha(z),
                   'original_image_sha256':sha(raw),'original_image_bytes':len(raw),'exact_original_recovered_by_line_agent':True})
(out/'direct-artifacts.json').write_text(json.dumps({'artifacts':direct,'cli_bundle_sha256':sha(cli),'all_original_static_bytes_match_prior_pins':True},sort_keys=True,indent=2)+'\n')
roots={k:p/k for k in ('canonical','cli','core','decode','diagnostic','graph','identity','old-parser','parser','positions','preflight','pretty','renderer','sha256','owner','display-raw')}
rows={};unique={}
def add(name,f):
    b=f.read_bytes();h=sha(b);rows[name]={'sha256':h,'bytes':len(b),'mode':stat.S_IMODE(f.stat().st_mode)};unique.setdefault(h,f)
for label,folder in roots.items():
    for f in sorted(folder.rglob('*')):
        if f.is_file():
            assert not f.is_symlink();add(label+'/'+str(f.relative_to(folder)),f)
for name in ('restore_helpers.py','run_owner.py','package.py','actual-recovery-build-report.json','compatibility-artifacts-recovered.json',
             'historical-cold-recovery.json','cold1953-original.json.gz','cold1999-original.json.gz','cold1953.json','cold1999.json'):
    add(name,p/name)
archive=p/'complete-recovery-content.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for h,f in sorted(unique.items()):
        info=zipfile.ZipInfo(h);info.compress_type=zipfile.ZIP_DEFLATED
        with z.open(info,'w') as w,f.open('rb') as r:shutil.copyfileobj(r,w,1<<20)
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(unique)
    for name,r in rows.items():
        f=p/name;b=f.read_bytes();assert b==z.read(r['sha256']) and sha(b)==r['sha256'] and len(b)==r['bytes'] and stat.S_IMODE(f.stat().st_mode)==r['mode']
parts=[];h=hashlib.sha256()
with archive.open('rb') as f:
    for i,b in enumerate(iter(lambda:f.read(180000),b'')):
        name=f'complete-recovery-content.zip.part{i:03d}';(out/name).write_bytes(b)
        parts.append({'path':name,'sha256':sha(b),'bytes':len(b)})
for r in parts:
    b=(out/r['path']).read_bytes();assert sha(b)==r['sha256'];h.update(b)
assert h.hexdigest()==sha(archive.read_bytes())
(out/'raw-custody.json').write_text(json.dumps({'schema':'hepta.hia.common-helper-recovery-content.v1','original_raw_files':rows,'unique_contents':len(unique),
   'original_raw_bytes':sum(r['bytes'] for r in rows.values()),'packed_bytes':archive.stat().st_size,'packed_sha256':h.hexdigest(),
   'parts':parts,'all_raw_byte_and_mode_readback_exact':True,'no_missing_old_raw_reconstructed':True,
   'recovery':'join ordered parts; ZIP members named by original raw SHA; restore paths/modes from original_raw_files'},sort_keys=True,indent=2)+'\n')
for name in ('restore_helpers.py','run_owner.py','package.py','actual-recovery-build-report.json','compatibility-artifacts-recovered.json','historical-cold-recovery.json'):
    shutil.copyfile(p/name,out/name)
shutil.copyfile(p/'owner/owner.json',out/'fresh-owner.json')
print(len(rows),sum(r['bytes'] for r in rows.values()),len(unique),archive.stat().st_size,len(parts),h.hexdigest(),len(direct))
