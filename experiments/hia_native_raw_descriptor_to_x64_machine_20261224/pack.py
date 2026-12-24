"""Compact exact actual machine objects, query bodies and ABI rows, preserving full original receipt."""
from pathlib import Path
import gzip,hashlib,json,sys
H=Path(sys.argv[1]);D=Path(sys.argv[2]);D.mkdir();sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
q=json.loads((H/'generate.json').read_bytes());p=json.loads((H/'qualification.json').read_bytes());rawabi=gzip.decompress((H/'actual-abi.json.gz').read_bytes());abi=json.loads(rawabi)
objects={};queries={};rows={}
for name,z in q['source_objects'].items():
 b=(H/(name+'.o')).read_bytes();digest=sha(b);assert digest==z['object_sha256'];objects.setdefault(digest,b.hex());assert objects[digest]==b.hex()
 r=p['actual_native_objects'][name]
 for x in r['proof']['queries']:
  body=(H/(name+'-'+x['name']+'.smt2')).read_bytes();key=sha(body);assert key==x['sha256'];queries.setdefault(key,body);assert queries[key]==body
 data=wire(abi[name]);key=sha(data);assert key==r['actual_abi_rows_sha256'];rows.setdefault(key,data);assert rows[key]==data
for m in p['negative_machine_controls']:
 if 'proof' not in m:continue
 for x in m['proof']['queries']:
  b=(H/('mut-'+m['case']+'-'+x['name']+'.smt2')).read_bytes();key=sha(b);assert key==x['sha256'];queries.setdefault(key,b)
objraw=wire(objects);objgz=gzip.compress(objraw,mtime=0,compresslevel=9);(D/'actual-objects.json.gz').write_bytes(objgz);assert gzip.decompress(objgz)==objraw
manifest={'object_count':len(objects),'object_raw_sha256':sha(objraw),'object_gzip_sha256':sha(objgz),'unique_query_count':len(queries),'unique_abi_count':len(rows),'original_abi_raw_sha256':sha(rawabi),'queries':[],'abi':[]}
for key,data in sorted(queries.items()):
 name='query-'+key+'.smt2';(D/name).write_bytes(data);manifest['queries'].append({'sha256':key,'path':name,'bytes':len(data)})
for key,data in sorted(rows.items()):
 name='abi-'+key+'.json.gz';gz=gzip.compress(data,mtime=0,compresslevel=9);(D/name).write_bytes(gz);manifest['abi'].append({'raw_sha256':key,'gzip_sha256':sha(gz),'path':name,'raw_bytes':len(data)});assert gzip.decompress(gz)==data
restored={name:json.loads(rows[p['actual_native_objects'][name]['actual_abi_rows_sha256']]) for name in q['source_objects']};assert wire(restored)==rawabi
(D/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
print('unique objects',len(objects),'unique queries',len(queries),'unique ABI rows',len(rows),'bytes',sum(x.stat().st_size for x in D.iterdir()))
