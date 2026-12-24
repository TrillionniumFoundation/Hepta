"""Lossless exact ABI result/canary and timed-sample compact custody."""
from pathlib import Path
import gzip,json,hashlib
sha=lambda x:hashlib.sha256(x).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
D=Path('compact');D.mkdir();raw=gzip.decompress(Path('output/correctness.json.gz').read_bytes());repeat=gzip.decompress(Path('output-repeat/correctness.json.gz').read_bytes());assert raw==repeat
q=json.loads(raw);inputs=[r[:4]+[r[5]] for r in q[0]['rows']];assert all([r[:4]+[r[5]] for r in z['rows']]==inputs for z in q)
canaries=[];seen={};result=[]
for z in q:
 observed=[]
 for r in z['rows']:
  v=[r[4]]
  for a in r[6:]:
   k=wire(a[1:])
   if k not in seen:seen[k]=len(canaries);canaries.append(a[1:])
   v.append([a[0],seen[k]])
  observed.append(v)
 result.append({'name':z['name'],'observed':observed})
packed={'input_corpus':inputs,'actual_canary_dictionary':canaries,'observed_result_tuples':result}
rest=[]
for z in result:
 rows=[]
 for a,b in zip(inputs,z['observed']):rows.append(a[:4]+[b[0],a[4]]+[[v[0]]+canaries[v[1]] for v in b[1:]])
 rest.append({'name':z['name'],'rows':rows})
assert wire(rest)==raw
p=D/'correctness.json.gz';p.write_bytes(gzip.compress(wire(packed),mtime=0,compresslevel=9))
manifest={'raw_correctness_sha256':sha(raw),'raw_input_rows':len(inputs),'actual_canary_states':len(canaries),'compact_correctness_sha256':sha(p.read_bytes()),'exact_reconstruction':True,'raw_correctness_receipt_repeat_identical':True,'reports':[]}
for name in ('output','output-repeat'):
 report=Path(name)/'report.json';p=D/(name+'-report.json.gz');p.write_bytes(gzip.compress(report.read_bytes(),mtime=0,compresslevel=9));assert gzip.decompress(p.read_bytes())==report.read_bytes()
 dest=D/(name+'-samples.json.gz');dest.write_bytes((Path(name)/'samples.json.gz').read_bytes())
 manifest['reports'].append({'report_sha256':sha(report.read_bytes()),'report_gzip_sha256':sha(p.read_bytes()),'samples_gzip_sha256':sha(dest.read_bytes()),'samples_raw_sha256':sha(gzip.decompress(dest.read_bytes()))})
(D/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n');print('compact total',sum(x.stat().st_size for x in D.iterdir()))
