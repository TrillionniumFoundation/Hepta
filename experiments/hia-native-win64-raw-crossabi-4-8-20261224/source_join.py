"""Exact prior actual native raw source receipt reconstruction and source-row join."""
from pathlib import Path
import base64,gzip,json,hashlib
sha=lambda b:hashlib.sha256(b).hexdigest()
def join(source,target):
 source=Path(source);target=Path(target)
 sr=(source/'output/report.json').read_bytes();assert sha(sr)=='d230a8a81def901caa52028f386228fb677fe3473542dc14e6ef0817c38339c9';s=json.loads(sr)
 fixtures=json.loads(gzip.decompress((source/'publish/fixtures.json.gz').read_bytes()));controlsraw=base64.b64decode(fixtures['controls.json']);assert sha(controlsraw)==s['controls_sha256'];controls=json.loads(controlsraw)
 md=json.loads((source/'trace-chunks/manifest.json').read_bytes());restored={}
 for c in md['chunks']:
  b=(source/'trace-chunks'/c['path']).read_bytes();assert sha(b)==c['gzip_sha256'];raw=gzip.decompress(b);assert sha(raw)==c['raw_sha256']
  rows=restored.setdefault(c['key'],[]);assert len(rows)==c['first'];rows.extend(json.loads(raw));assert len(rows)==c['end']
 raw=json.dumps(restored,sort_keys=False,separators=(',',':')).encode();assert sha(raw)==md['original_raw_sha256']==s['raw_trace_sha256']=='2fc896de8b10bf37b17016b229a1af7584e8625017d8d761864659d31d7cb49c'
 tr=json.loads(gzip.decompress((target/'report.json.gz').read_bytes()));assert tr['source_receipt_sha256']==sha(sr) and tr['source_trace_sha256']==sha(raw) and tr['source_native_descriptor_only_inputs']
 tf=json.loads(gzip.decompress((target/'fixtures.json.gz').read_bytes()));actual={}
 for c in controls['sources']:
  n=c['name'];d=c['native_descriptor'];native=d['native_rows'];header=d['actual_header'];r=tr['actual_sources'][n];row=restored['raw'][c['raw_id']];b=base64.b64decode(fixtures[n+'.hepta'])
  assert b==base64.b64decode(tf[n+'.hepta'])==bytes.fromhex(row['raw_hex']) and sha(b)==c['source_sha256']==r['source_sha256'] and b and native==r['native_rows'] and header==r['native_header'] and header&15==len(native)==d['actual_row_count'] and header>>4==r['ordinary_return'] and row['actual_rows']==len(native)
  assert r['actual_backward_trace']==c['actual_native_planner_backward'] and fixtures[n+'.core.json']==tf[n+'.core.json']
  actual[n]={'native_rows':native,'header':header,'native_raw_source_id':c['raw_id'],'actual_backward_trace':r['actual_backward_trace'],'core_sha256':r['core_sha256'],'source_sha256':r['source_sha256'],'ordinary_ops':r['ordinary_ops'],'ordinary_return':r['ordinary_return'],'historical_1804_exact':r['historical_1804_exact']}
 assert len(actual)==61 and sum(r['historical_1804_exact'] for r in actual.values())==59
 return actual,tf,{'source_report_sha256':sha(sr),'source_controls_sha256':sha(controlsraw),'source_raw_trace_sha256':sha(raw),'target_report_gzip_sha256':sha((target/'report.json.gz').read_bytes()),'exact_native_source_descriptors':len(actual),'native_source_reexecuted_here':False}
