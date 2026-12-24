"""Exact corrected #1775 actual source receipt equality, NOT a new frontend run."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import base64,gzip,hashlib,json,sys,struct
sha=lambda b:hashlib.sha256(b).hexdigest()
D=Path(sys.argv[1]);old=D/'input';new=D/'corrected'
pins={'fixtures.json.gz':'ca55284d2f2db0861d916480d883ba61451cf1d3438a08afbe71a2b842a128f6','fixture-manifest.json':'cc500299da14c8e2179a6c360817d26e310a014f8bbbfc5b293dd5c2c52c7a7d','report.json':'83ba86ed42c0dc29ca9be8869e10b7ebf072d97f2dac6b72b31192c361f7ef0c','readback.json':'8ab884bef8a8dc380c753acfe600f81fecad1351153b6959f686afe8f2c43748'}
oldpins={'fixtures.json.gz':'daceb599355a9a19deafb7950c7a4c0583935a59ddc5b9eae99cc30bfa863dca','fixture-manifest.json':'931aa0d033cefbae60eba956284410b698f34b6f0f1732d80126c2b590468b00','report.json':'a7cd027672b1ea8060faf6b010db71c8ca4c5057a7adacf544924849b901cb7b','readback.json':'bd7a692cdb632f77b981e2640f2756e725ddb0144c367b5c8fb6eede143c19e1'}
def load(d,pins):
 assert all(sha((d/k).read_bytes())==v for k,v in pins.items())
 m=json.loads((d/'fixture-manifest.json').read_bytes());raw=gzip.decompress((d/'fixtures.json.gz').read_bytes());assert sha(raw)==m['raw_sha256'] and m['gzip_sha256']==pins['fixtures.json.gz']
 data={k:base64.b64decode(v,validate=True) for k,v in json.loads(raw).items()};assert set(data)=={x['path'] for x in m['files']}
 for x in m['files']:assert len(data[x['path']])==x['bytes'] and sha(data[x['path']])==x['sha256']
 ctrl=json.loads(data.pop('controls.json'));rep=json.loads((d/'report.json').read_bytes());rb=json.loads((d/'readback.json').read_bytes())
 assert rep['controls_sha256']==next(x['sha256'] for x in m['files'] if x['path']=='controls.json')
 assert len(rb['runs'])==2 and all(x['actual_descriptors']==41 and x['report_sha256']==pins['report.json'] and x['controls_sha256']==rep['controls_sha256'] and x['raw_trace_sha256']==rep['raw_trace_sha256']=='d9df002b9656c066f5ecc8ce78af75004b7ac5b96b2bb7c9594daba2400d2734' for x in rb['runs'])
 return data,ctrl,rep
a,x,ar=load(old,oldpins);b,y,br=load(new,pins);assert a==b and len(a)==82
assert x['sources']==y['sources'] and len(x['sources'])==41 and x['negative_raw']==y['negative_raw'] and x['semantic_controls']==y['semantic_controls']
assert br['native_core_sha256']=='761a34d26c4c872fb69dc7e477360df3a45d1569375c341f6ba79f8381f04dc3' and len(y['explicit_invalid'])==len(x['explicit_invalid'])+4
# Exact downstream input bytes derived separately from corrected actual header and
# rows; comparison to the prior actual guest fixture is byte-for-byte.
payload=b'HIAASIN1'+struct.pack('<2Q',len(y['sources']),1)
for source in y['sources']:
 z=source['native_descriptor'];n=z['native_header']&63;ret=z['native_header']>>6;rows=z['native_rows'];assert len(rows)==n and z['actual_words']==[z['native_header']]+rows
 payload+=struct.pack('<34Q',n,ret,*rows,*([0]*(32-n)))
assert payload==(D/'planner.fixture').read_bytes()
rep=json.loads((D/'REPORT.json').read_bytes());assert sha(payload)==rep['planner_fixture_sha256']
for x,y in zip(y['sources'],rep['actual_rows_and_machine_words']):
 assert x['name']==y['name'] and x['source_sha256']==y['source_sha256'] and x['core_sha256']==y['core_sha256'] and x['native_descriptor']['native_header']==y['native_header'] and x['native_descriptor']['native_rows']==y['native_rows']
out={'corrected_frontend_commit':'3d2f5ae757b59b3dc2d5cc8408801efbae0adb76','corrected_actual_receipt_pins':pins,'historical_frontend_commit':'8425eec9f2869aa432d49ae4d8c35878233c7765','historical_actual_receipt_pins':oldpins,'exact_82_source_core_files':82,'exact_41_complete_actual_native_descriptor_records':41,'corrected_actual_repeat_count':2,'corrected_malformed_controls':29,'original_malformed_controls':25,'corrected_first_class_caller_length_regression_preserved':True,'identical_actual_guest_downstream_payload_sha256':sha(payload),'identical_historical_raw_trace_sha256':br['raw_trace_sha256'],'new_frontend_execution':False,'target_run_relabelled':False,'scope':'exact corrected actual valid-descriptor equivalence to historical actual target input; not arbitrary caller-state safety or fresh corrected frontend execution'}
(D/'CORRECTION_EQUIVALENCE.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out))
