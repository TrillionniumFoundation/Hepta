"""Independently rehash every actual captured byte object and original per-call receipts."""
from pathlib import Path
import base64,gzip,hashlib,json,sys
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave41-immutable-byte-author-joint/source');sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
h=lambda b:hashlib.sha256(b).hexdigest()
z=(W/'ACTUAL-CAPTURE.json.gz').read_bytes();raw=gzip.decompress(z);assert h(z)=='0f6f31e41778d2734960b01334087c0c8238d49a89f11d819a18143cae59cad1' and h(raw)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f'
x=json.loads(raw);o={}
for d,v in x['actual_byte_objects'].items():
 b=base64.b64decode(v['base64'],validate=True);assert len(b)==v['bytes'] and h(b)==d and d not in o;o[d]=b
assert len(o)==5132 and sum(map(len,o.values()))==8633062
def data(ref):
 b=o[ref['sha256']];assert len(b)==ref['bytes'];return b
prior=gzip.decompress((ROOT/'hia-wave37-native-recomposed-core-downstream-proof/REPORT.json.gz').read_bytes());assert h(prior)=='9bedaf96c4e7fc85cd4b779e5c349263e2ce0cab27cd3c786d7c6412b1e61211'
old=json.loads(prior);groups={'liveness':old['actual_liveness_receipt'],'forward':old['actual_forward_receipt']['functions'],'fold':old['actual_fold_receipt']['blocks']}
count=0;refset=set()
for role,p in groups.items():
 rows=x['records'][role];assert len(rows)==len(p)
 for i,(r,s) in enumerate(zip(rows,p,strict=True)):
  assert r['ordinal']==i and r['function']==s['function']
  if 'block' in s:assert r['block']==s['block']
  f,v,full,w=[data(r[k]) for k in ('frame','native_result','full_result_buffer','workspace')]
  assert (h(f),h(v),h(w))==(s['frame_sha256'],s['result_sha256'],s['workspace_sha256'])
  assert len(v)==r['native_return'] and full[:len(v)]==v and full[len(v):]==b'\xa5'*(len(full)-len(v))
  for k in ('frame','native_result','full_result_buffer','workspace'):refset.add(r[k]['sha256'])
  count+=1
assert count==1772
for role,r in x['graphs'].items():
 b=data(r);assert verify_program(b).canonical_bytes==b;refset.add(r['sha256'])
assert refset==set(o)
report={'status':'INDEPENDENT_ACTUAL_TRANSFORMATION_CUSTODY_1772_NATIVE_CALLS_EXACT','capture_gzip_sha256':h(z),'capture_raw_sha256':h(raw),'prior_actual_report_sha256':h(prior),'all_prior_actual_native_frame_result_workspace_receipt_hashes_exact':True,'all_actual_result_buffer_tail_canaries_exact':True,'actual_calls':count,'actual_roles':{k:len(v) for k,v in groups.items()},'all_unique_objects_exact':len(o),'all_unique_objects_referenced':True,'unique_bytes':sum(map(len,o.values())),'all_four_actual_intermediate_graphs_original_full_verifier_exact':True,'graphs':x['graphs'],'native_graph_materialization_removed':False,'default_changed':False,'current_cold_admission':False}
(W/'INDEPENDENT-READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
