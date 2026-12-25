"""Independent exact actual parser/refusal/failed baseline raw archive; no execution/retry."""
import collections,hashlib,json,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent;P=D/'quality-first-publish';P.mkdir()
def h(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
f=read(D/'prereg.json');wanted={x['file']:x['sha256'] for x in f['source_roster']};actual={};counts=collections.Counter();direct=Path('/tmp/hia-lexical-quality-direct');dirs=[direct];owners=[]
for i in range(13):
 d=Path('/tmp')/f'hia-lexical-quality-shard{i:02d}';dirs.append(d);r=read(d/'result.json');o=read(d/'owner.json');assert r['status']=='PASS_EXACT_FROZEN_LEXICAL_PARITY' and o['returncode']==0 and o['cleanup']['complete'] and o['cleanup']['observed_echild']
 assert len(r['rows'])==len(f['source_shards'][i]['files'])
 for row in r['rows']:
  name=row['file'];p=d/(name+'.json');raw=p.read_bytes();v=json.loads(raw);assert v['source_sha256']==wanted[name] and h(raw)==row['exact_raw_result_sha256'] and name not in actual
  actual[name]=h(raw)
  for key in ('syntax_status','semantic_status','source_map_status'):counts[key+':'+row[key]]+=1
 owners.append({'scope':f'shard{i:02d}','owner_sha256':h((d/'owner.json').read_bytes()),'result_sha256':h((d/'result.json').read_bytes())})
assert set(actual)==set(wanted) and len(actual)==375
d=direct;dr=read(d/'result.json');o=read(d/'owner.json');assert dr['status']=='PASS_EXACT_FROZEN_LEXICAL_PARITY' and len(dr['rows'])==47 and o['returncode']==0 and o['cleanup']['observed_echild'];owners.append({'scope':'direct','owner_sha256':h((d/'owner.json').read_bytes()),'result_sha256':h((d/'result.json').read_bytes())})
d=Path('/tmp/hia-lexical-quality-unit-A');dirs.append(d);u=read(d/'result.json');o=read(d/'owner.json');assert u['status']=='FAIL' and u['tests_run']==44 and u['errors']==2 and u['failures']==0 and o['returncode']==1 and o['cleanup']['observed_echild'] and o['cleanup']['complete']
log=(d/'unit.log').read_text();assert log.count("ModuleNotFoundError: No module named 'jsonschema'")==2
assert not Path('/tmp/hia-lexical-quality-unit-B').exists()
owners.append({'scope':'unit-A-actual-refusal','owner_sha256':h((d/'owner.json').read_bytes()),'result_sha256':h((d/'result.json').read_bytes())})
zpath=D/'quality-first-actual-raw.zip';manifest={}
with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for d in dirs:
  for p in sorted(d.rglob('*')):
   if p.is_file():
    key=d.name+'/'+str(p.relative_to(d));b=p.read_bytes();manifest[key]={'bytes':len(b),'sha256':h(b),'mode':p.stat().st_mode&0o777};z.write(p,key)
with zipfile.ZipFile(zpath) as z:
 assert z.testzip() is None and set(z.namelist())==set(manifest)
 for n,v in manifest.items():
  b=z.read(n);assert len(b)==v['bytes'] and h(b)==v['sha256'] and z.getinfo(n).external_attr>>16&0o777==v['mode']
result={'status':'PARTIAL_EXACT_PARSER_PARITY_ORIGINAL_UNIT_ENVIRONMENT_REFUSAL_NO_ADOPTION','prereg_sha256':h((D/'prereg.json').read_bytes()),'exact_source_cases':len(actual),'exact_direct_lexical_controls':47,'counts':dict(counts),'all_13_parser_shards_exact':True,'original_baseline_unit_actual':u,'first_refusal_no_retry':True,'unit_B_not_started':True,'reference_pairs_not_started':True,'full_quality_gate_pass':False,'timing_not_started':True,'owner_records':owners,'raw_archive_bytes':zpath.stat().st_size,'raw_archive_sha256':h(zpath.read_bytes()),'raw_members':len(manifest),'raw_uncompressed_bytes':sum(v['bytes'] for v in manifest.values()),'raw_manifest':manifest,'default_unchanged':True}
(P/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print({k:v for k,v in result.items() if k not in ('owner_records','raw_manifest')})
