"""Lossless compact actual timing/correctness receipts for both runs."""
from pathlib import Path
import gzip,json,hashlib
sha=lambda x:hashlib.sha256(x).hexdigest();wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
D=Path('compact');D.mkdir();raw=gzip.decompress(Path('output/correctness.json.gz').read_bytes());repeat=gzip.decompress(Path('output-repeat/correctness.json.gz').read_bytes());assert raw==repeat
q=json.loads(raw);inputs=[r[:4] for r in q[0]['rows']];assert all([r[:4] for r in z['rows']]==inputs for z in q)
compact={'input_corpus':inputs,'observed_result_tuples':[{'name':z['name'],'results':[r[4:] for r in z['rows']]} for z in q]}
rest=[{'name':z['name'],'rows':[a+b for a,b in zip(inputs,z['results'])]} for z in compact['observed_result_tuples']];assert wire(rest)==raw
p=D/'correctness.json.gz';p.write_bytes(gzip.compress(wire(compact),mtime=0,compresslevel=9))
manifest={'raw_correctness_sha256':sha(raw),'raw_input_rows':len(inputs),'compact_correctness_sha256':sha(p.read_bytes()),'exact_reconstruction':True,'raw_correctness_receipt_repeat_identical':True,'reports':[]}
for name in ('output','output-repeat'):
 report=Path(name)/'report.json';p=D/(name+'-report.json.gz');p.write_bytes(gzip.compress(report.read_bytes(),mtime=0,compresslevel=9));assert gzip.decompress(p.read_bytes())==report.read_bytes()
 dest=D/(name+'-samples.json.gz');dest.write_bytes((Path(name)/'samples.json.gz').read_bytes())
 manifest['reports'].append({'report_sha256':sha(report.read_bytes()),'report_gzip_sha256':sha(p.read_bytes()),'samples_gzip_sha256':sha(dest.read_bytes()),'samples_raw_sha256':sha(gzip.decompress(dest.read_bytes()))})
(D/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
