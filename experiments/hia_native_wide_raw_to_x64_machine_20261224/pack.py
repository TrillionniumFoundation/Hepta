"""Compact exact objects, SMT queries and complete raw ABI rows by original identity."""
from pathlib import Path
import hashlib,gzip,json,sys
O=Path(sys.argv[1]);D=Path(sys.argv[2]);D.mkdir();sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
p=json.loads((O/'report.json').read_bytes());rawabi=gzip.decompress((O/'abi.json.gz').read_bytes());abi=json.loads(rawabi);objs={};queries={};rows={}
for name,z in p['actual_objects'].items():
 obj=(O/(name+'.o')).read_bytes();key=sha(obj);assert key==z['object_sha256'];objs[key]=obj.hex()
 q=(O/(name+'.smt2')).read_bytes();key=sha(q);assert key==z['proof_sha256'];queries[key]=q
 r=wire(abi[name]);key=sha(r);assert key==z['actual_abi_rows_sha256'];rows[key]=r
for z in p['proof_lemmas']:
 name=f'lemma-{z["op"]}.smt2';r=(O/name).read_bytes();assert sha(r)==z['proof_sha256'];queries[z['proof_sha256']]=r
for z in p['mutants_not_executed']:
 if 'query_sha256' in z:
  r=(O/(z['label']+'.smt2')).read_bytes();assert sha(r)==z['query_sha256'];queries[z['query_sha256']]=r
objraw=wire(objs);gz=gzip.compress(objraw,mtime=0,compresslevel=9);(D/'objects.json.gz').write_bytes(gz);assert gzip.decompress(gz)==objraw
m={'object_count':len(objs),'object_raw_sha256':sha(objraw),'object_gzip_sha256':sha(gz),'queries':[],'abi':[],'original_abi_raw_sha256':sha(rawabi)}
for k,r in sorted(queries.items()):
 path='query-'+k+'.smt2';(D/path).write_bytes(r);m['queries'].append({'path':path,'sha256':k,'bytes':len(r)})
for k,r in sorted(rows.items()):
 path='abi-'+k+'.json.gz';gz=gzip.compress(r,mtime=0,compresslevel=9);(D/path).write_bytes(gz);m['abi'].append({'path':path,'raw_sha256':k,'gzip_sha256':sha(gz),'raw_bytes':len(r)});assert gzip.decompress(gz)==r
restore={name:json.loads(rows[z['actual_abi_rows_sha256']]) for name,z in p['actual_objects'].items()};assert wire(restore)==rawabi
(D/'manifest.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n');print('unique objects',len(objs),'queries',len(queries),'ABI row sets',len(rows),'bytes',sum(x.stat().st_size for x in D.iterdir()))
