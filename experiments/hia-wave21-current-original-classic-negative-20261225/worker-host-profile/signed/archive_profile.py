"""Losslessly archive one actual terminal scoped profiled worker, exact original raw retained."""
import hashlib,json,sys,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent;family=sys.argv[1];raw=Path('/tmp')/f'hia-wave21-profile-{family}';p=D/f'{family}-publish';p.mkdir()
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
r=read(raw/'result.json');o=read(raw/'owner.json');assert r['status']=='COMPLETE_SCOPED_PROFILED_ORIGINAL_WORKER_DIAGNOSTIC' and o['returncode']==0 and o['cleanup']['complete'] and o['cleanup']['observed_echild']
archive=Path(read(raw/'phase.process.json')['raw_artifacts']['archive']);assert h(archive.read_bytes())==r['archive_sha256']
with zipfile.ZipFile(archive) as z:
 m=z.read('HIA_ARCHIVE_MANIFEST.json');assert h(m)==r['archive_manifest_sha256'];m=json.loads(m)
 b={k:v for k,v in m['files'].items() if k.endswith(('.bin','.o','.so','.hepta','.elf'))};assert b==read(D/'inputs'/f'{family}-expected-binary-manifest.json')
 for n,v in b.items():rawb=z.read(n);assert len(rawb)==v['bytes'] and h(rawb)==v['sha256']
zpath=D/f'{family}-actual-raw.zip';manifest={}
with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for f in sorted(raw.rglob('*')):
  if f.is_file():
   key=str(f.relative_to(raw));b=f.read_bytes();z.write(f,key);manifest[key]={'bytes':len(b),'sha256':h(b),'mode':f.stat().st_mode&0o777}
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None and set(z.namelist())==set(manifest)
 for n,v in manifest.items():b=z.read(n);assert len(b)==v['bytes'] and h(b)==v['sha256'] and z.getinfo(n).external_attr>>16&0o777==v['mode']
report={'status':'PASS_EXACT_ACTUAL_RAW_READBACK','family':family,'complete_actual_raw_files':len(manifest),'raw_bytes':sum(v['bytes'] for v in manifest.values()),'raw_archive_bytes':zpath.stat().st_size,'raw_archive_sha256':h(zpath.read_bytes()),'raw_member_manifest':manifest,'original_binary_manifest_exact':True,'scope':'instrumented diagnostic only; no current admission or performance score'}
(p/'readback.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
for n in ('result.json','owner.json','worker-usage.json','reference.json','phase.process.json','profile-ranked.json'):(p/n).write_bytes((raw/n).read_bytes())
print({k:v for k,v in report.items() if k!='raw_member_manifest'})
