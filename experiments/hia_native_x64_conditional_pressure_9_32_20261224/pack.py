"""Compact exact actual machine objects, proof queries and raw ABI rows by original identities."""
from pathlib import Path
import hashlib,gzip,json,sys,base64
O=Path(sys.argv[1]);D=Path(sys.argv[2]);D.mkdir();sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
rep=(O/'report.json').read_bytes();p=json.loads(rep);rawabi=gzip.decompress((O/'abi.json.gz').read_bytes());abi=json.loads(rawabi);objs={};queries={};rows={}
for name,z in p['actual_profile_objects'].items():
 obj=(O/(name+'.o')).read_bytes();key=sha(obj);assert key==z['object_sha256'];objs[key]=obj.hex()
 q=(O/(name+'.smt2')).read_bytes();key=sha(q);assert key==z['proof_sha256'];queries[key]=base64.b64encode(q).decode()
 r=wire(abi[name]);key=sha(r);assert key==z['actual_abi_rows_sha256'];rows[key]=abi[name]
for z in p['mutants_not_executed']:
 if 'proof_sha256' in z:
  r=(O/(z['name']+'.smt2')).read_bytes();assert sha(r)==z['proof_sha256'];queries[z['proof_sha256']]=base64.b64encode(r).decode()
repeat=json.loads((O.parent/'output-repeat/report.json').read_bytes())
for z in repeat['mutants_not_executed']:
 if 'proof_sha256' in z:
  r=(O.parent/'output-repeat'/(z['name']+'.smt2')).read_bytes();assert sha(r)==z['proof_sha256'];queries[z['proof_sha256']]=base64.b64encode(r).decode()
for folder,report in [(O,p),(O.parent/'output-repeat',repeat)]:
 for z in report.get('actual_target_unproved_not_executed',[]):
  r=(folder/(z['label']+'.smt2')).read_bytes();assert sha(r)==z['proof_sha256'];queries[z['proof_sha256']]=base64.b64encode(r).decode()
  for x in z['partial_live_unknowns']:
   r=(folder/(x['query_name']+'.smt2')).read_bytes();assert sha(r)==x['query_sha256'];queries[x['query_sha256']]=base64.b64encode(r).decode()
 for z in report.get('actual_pressure_refusals',[]):
  for x in z.get('partial_live_unknowns',[]):
   r=(folder/(x['query_name']+'.smt2')).read_bytes();assert sha(r)==x['query_sha256'];queries[x['query_sha256']]=base64.b64encode(r).decode()
def put(name,raw):
 g=gzip.compress(raw,mtime=0,compresslevel=9);(D/name).write_bytes(g);assert gzip.decompress(g)==raw
 return {'path':name,'raw_sha256':sha(raw),'gzip_sha256':sha(g),'raw_bytes':len(raw),'gzip_bytes':len(g)}
fixtures={f.name:base64.b64encode(f.read_bytes()).decode() for f in sorted(list(O.glob('*.hepta'))+list(O.glob('*.core.json')))}
manifest={'fixtures':put('fixtures.json.gz',wire(fixtures)),'report':put('report.json.gz',rep),'repeat_report':put('repeat-report.json.gz',(O.parent/'output-repeat/report.json').read_bytes()),'objects':put('objects.json.gz',wire(objs)),'queries':put('queries.json.gz',wire(queries)),'abi_groups':[],'original_abi_raw_sha256':sha(rawabi),'unique_objects':len(objs),'unique_queries':len(queries),'unique_abi_sets':len(rows)}
rs=list(sorted(rows.items()))
for i in range(0,len(rs),5):manifest['abi_groups'].append(put(f'abi-group-{i//5:02}.json.gz',wire(dict(rs[i:i+5]))))
restore={name:rows[z['actual_abi_rows_sha256']] for name,z in p['actual_profile_objects'].items()};assert wire(restore)==rawabi
(D/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n');print('unique objects',len(objs),'proof queries',len(queries),'ABI sets',len(rows),'compact bytes',sum(f.stat().st_size for f in D.iterdir()))
