import gzip,hashlib,json,sys
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
dirs=[Path(p) for p in sys.argv[1:]]
rows=[]
for p in dirs:
 b=gzip.decompress((p/'REPORT.json.gz').read_bytes());r=json.loads(b);meta=json.loads((p/'runtime.json').read_text());assert sha(b)==meta['raw_sha256'] and sha((p/'REPORT.json.gz').read_bytes())==meta['compressed_sha256'];assert r['status']=='PASS_NATIVE_ORIGINAL_AUTHOR_SOURCE_API'
 assert len(r['actual_receipt']['parse']['statements'])==126 and len(r['actual_receipt']['parse']['expressions'])==2782 and len(r['actual_receipt']['canonical_expression_events'])==4068
 assert len(r['actual_synthetic_canonical_records'])==150 and len(r['actual_parser_positive_controls'])==22 and len(r['actual_parser_raw_refusals'])==40 and len(r['negative_pins'])==6 and r['sentinel_calls']==[]
 for k in ('prior_parse_exact','prior_statement_exact','prior_canonical_exact','legacy_per_runtime_exact'):assert r[k] is True
 rows.append((r,meta))
a=rows[0][0]
for r,m in rows:
 assert r['actual_receipt']==a['actual_receipt'] and r['actual_synthetic_canonical_records']==a['actual_synthetic_canonical_records'] and r['actual_parser_raw_refusals']==a['actual_parser_raw_refusals']
print(json.dumps({'status':'PASS_INDEPENDENT_NATIVE_ORIGINAL_AUTHOR_PACKAGE_READBACK','actual_rows':[m for r,m in rows],'common_selected_native_receipt_sha256':sha(pack(a['actual_receipt'])),'common_synthetic_canonical_sha256':sha(pack(a['actual_synthetic_canonical_records'])),'common_parser_refusal_sha256':sha(pack(a['actual_parser_raw_refusals'])),'all_selected_raw_native_receipts_exact':True},indent=2,sort_keys=True))
