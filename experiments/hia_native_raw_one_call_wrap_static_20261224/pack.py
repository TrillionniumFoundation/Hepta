"""Lossless exact static objects, VM source and static proof query receipt compression."""
from pathlib import Path
import json,gzip,hashlib,base64
O=Path('output');R=Path('output-repeat');D=Path('compact');D.mkdir();sha=lambda b:hashlib.sha256(b).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
a=json.loads((O/'report.json').read_bytes());q={};obj={}
for label,x in a['actual_static_objects'].items():
 b=(O/(label+'.o')).read_bytes();req=x['proof']['object_sha256'];assert sha(b)==req;obj[req]=b.hex()
 for p in x['proof']['queries']:
  b=(O/(label+'-'+p['name']+'.smt2')).read_bytes();assert sha(b)==p['query_sha256'];q[p['query_sha256']]=base64.b64encode(b).decode()
p=a['static_mutants'][0]['actual_static_proof']['queries'][0];b=(O/('mutant_helper_add_to_sub-'+p['name']+'.smt2')).read_bytes();assert sha(b)==p['query_sha256'];q[p['query_sha256']]=base64.b64encode(b).decode()
src={p.name:p.read_bytes().hex() for p in sorted(O.glob('*.hepta'))+sorted(O.glob('*.core.json'))};enc=(O/'encoder-static.o').read_bytes();assert sha(enc)==a['actual_encoder_direct_static_object_sha256']
raws={'objects.json.gz':wire(obj),'queries.json.gz':wire(q),'fixtures.json.gz':wire(src),'encoder-static.json.gz':wire({'sha256':sha(enc),'object_hex':enc.hex()}),'report.json.gz':(O/'report.json').read_bytes(),'repeat-report.json.gz':(R/'report.json').read_bytes()}
manifest={}
for n,b in raws.items():
 p=D/n;p.write_bytes(gzip.compress(b,mtime=0,compresslevel=9));assert gzip.decompress(p.read_bytes())==b;manifest[n]={'raw_sha256':sha(b),'gzip_sha256':sha(p.read_bytes()),'raw_bytes':len(b),'gzip_bytes':p.stat().st_size}
(D/'manifest.json').write_text(json.dumps({'files':manifest,'unique_static_objects':len(obj),'unique_static_queries':len(q),'source_files':len(src),'exact_reconstruction':True},sort_keys=True,indent=2)+'\n')
