from pathlib import Path
import hashlib,json,zipfile,shutil,stat,gzip
p=Path(__file__).resolve().parent;out=p/'publish';out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
roots={k:p/k for k in ('generated-corrected','actual-helpers','actual-full')}
rows={};unique={}
def add(name,f):
    raw=f.read_bytes();h=sha(raw);rows[name]={'sha256':h,'bytes':len(raw),'mode':stat.S_IMODE(f.stat().st_mode)};unique.setdefault(h,f)
for label,root in roots.items():
    for f in sorted(root.rglob('*')):
        if f.is_file():
            assert not f.is_symlink();add(label+'/'+str(f.relative_to(root)),f)
for name in ('candidate.py','first-author-harness.py','first-author-refusal.json','author.stdout.log','author.stderr.log','reference.py','proof.md','actual.py','run_owner.py','package.py'):
    add(name,p/name)
archive=p/'complete-correctness-content.zip'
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
        name=f'complete-correctness-content.zip.part{i:03d}';(out/name).write_bytes(b)
        parts.append({'path':name,'sha256':sha(b),'bytes':len(b)})
for r in parts:
    b=(out/r['path']).read_bytes();assert sha(b)==r['sha256'];h.update(b)
assert h.hexdigest()==sha(archive.read_bytes())
(out/'raw-custody.json').write_text(json.dumps({'schema':'hepta.hia.f30-scan-inline-native-correctness-content.v1','original_raw_files':rows,'unique_contents':len(unique),
   'original_raw_bytes':sum(r['bytes'] for r in rows.values()),'packed_bytes':archive.stat().st_size,'packed_sha256':h.hexdigest(),
   'parts':parts,'all_raw_byte_and_mode_readback_exact':True,'recovery':'join ordered parts; ZIP members named by original raw SHA; restore paths/modes from original_raw_files'},sort_keys=True,indent=2)+'\n')
for name in ('candidate.py','first-author-harness.py','first-author-refusal.json','reference.py','proof.md','actual.py','run_owner.py','package.py'):
    shutil.copyfile(p/name,out/name)
for sub,name,target in (('generated-corrected','generation.json','generation.json'),
 ('actual-helpers/candidate','independent-membership-trace-proof.json','independent-membership-trace-proof.json'),
 ('actual-helpers/candidate','helper-qualification.json','helper-qualification.json'),
 ('actual-full/candidate','qualification.json','qualification.json'),
 ('actual-full/candidate','full-builds.json','full-builds.json'),
 ('actual-helpers','owner.json','helper-owner.json'),('actual-full','owner.json','full-owner.json')):
    # Large records gzip for transport; exact original raw in content archive.
    b=(p/sub/name).read_bytes()
    if len(b)>80000:
        z=gzip.compress(b,compresslevel=6,mtime=0);f=out/(target+'.gz');f.write_bytes(z);assert gzip.decompress(f.read_bytes())==b
    else:(out/target).write_bytes(b)
for profile in ('classic','keyword'):
    raw=(p/'generated-corrected'/(profile+'-candidate.hepta')).read_bytes()
    z=gzip.compress(raw,compresslevel=6,mtime=0);f=out/(profile+'-candidate.hepta.gz');f.write_bytes(z);assert gzip.decompress(f.read_bytes())==raw
inputs=Path('/workspace/scratch/686d2b155c4e/hia-recovered-2036-1225/recovered-raw/actual-inputs')
custody={'historical_original_B3_sha256':'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96',
         'historical_original_cold_report_sha256':'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f',
         'historical_original_nested_report_sha256':'2c7ca72d49a10559785a2a97aa948ac0ed079eda624a0a248690e15f79b12010',
         'source_artifacts':{'#2019':'published exact historical original outer and nested receipt gzip',
          '#2039':'historical B3 exact recovered actual artifact and matching source tree identity',
          '#2036':'actual previous immutable keyword component/image/reference and native complete buffer observer source, published raw ZIP'},
         'exact_2036_input_bytes':[{'path':f.name,'sha256':sha(f.read_bytes()),'bytes':f.stat().st_size}
             for f in sorted(inputs.iterdir()) if f.is_file()]}
(out/'input-custody.json').write_text(json.dumps(custody,sort_keys=True,indent=2)+'\n')
print(len(rows),sum(r['bytes'] for r in rows.values()),len(unique),archive.stat().st_size,len(parts),h.hexdigest())
