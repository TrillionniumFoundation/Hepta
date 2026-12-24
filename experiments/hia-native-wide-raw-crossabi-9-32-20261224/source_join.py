"""Exact prior actual wide raw source descriptor and trace reconstruction."""
from pathlib import Path
import base64,gzip,json,hashlib
sha=lambda b:hashlib.sha256(b).hexdigest()
def join(source):
 source=Path(source);sr=(source/'output/report.json').read_bytes();assert sha(sr)=='6e6215bd9576684dcd7f3e91497c7d3092ba08e5e52855a1e1698ff2dfb9a509';s=json.loads(sr)
 fixtures=json.loads(gzip.decompress((source/'publish/fixtures.json.gz').read_bytes()));controlraw=gzip.decompress((source/'publish/controls.json.gz').read_bytes());assert sha(controlraw)==s['controls_sha256'];controls=json.loads(controlraw)
 md=json.loads((source/'trace-chunks/manifest.json').read_bytes());parts=[]
 for c in md['chunks']:
  b=(source/'trace-chunks'/c['path']).read_bytes();assert sha(b)==c['gzip_sha256'];raw=gzip.decompress(b);assert sha(raw)==c['raw_sha256'];parts.append(raw)
 packed=b''.join(parts);assert sha(packed)==md['compact_raw_sha256'];restored=json.loads(packed);pairs=restored['pairs'];assert len(pairs['invocation_ordinals'])==md['pair_invocations'];restored['pairs']=[pairs['dictionary'][i] for i in pairs['invocation_ordinals']]
 raw=json.dumps(restored,sort_keys=False,separators=(',',':')).encode();assert len(raw)==md['original_raw_bytes'] and sha(raw)==md['original_raw_sha256']==s['raw_trace_sha256']
 actual={};refusals=[]
 for c in controls['sources']:
  n=c['name'];d=c['native_descriptor'];native=d['native_rows'];header=d['actual_header'];r=restored['raw'][c['raw_id']];b=bytes.fromhex(fixtures[n+'.hepta'])
  assert b==bytes.fromhex(r['raw_hex']) and sha(b)==c['source_sha256'] and header&63==len(native)==d['actual_row_count'] and r['actual_rows']==len(native) and c['ordinary_descriptor_oracle']==[header]+native
  actual[n]={'native_rows':native,'header':header,'raw_id':c['raw_id'],'actual_backward_trace':c['actual_native_planner_backward'],'core_sha256':c['core_sha256'],'source_sha256':c['source_sha256'],'historical_1841_exact':c['historical_1841_exact']}
  for choice in c['actual_native_planner_metadata_choices']:
   if choice['actual_refusal'] is not None:
    entry=choice['actual_refusal'];refusals.append({'source':n,'budget':choice['budget'],'slot':entry['slot']})
 assert len(actual)==57 and sum(r['historical_1841_exact'] for r in actual.values())==55 and len(refusals)==15
 return actual,fixtures,refusals,{'source_report_sha256':sha(sr),'source_controls_sha256':sha(controlraw),'source_raw_trace_sha256':sha(raw),'exact_native_source_descriptors':len(actual),'native_source_reexecuted_here':False}
