"""Exact same-root actual source and installed memo author receipt reconciliation."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,json,hashlib,sys
from pathlib import Path
D,R=map(Path,sys.argv[1:3]);sha=lambda b:hashlib.sha256(b).hexdigest()
files=[D/'wave16-source-api.json.gz',D/'wave16-installed-api.json.gz'];raw=[gzip.decompress(p.read_bytes()) for p in files];x,y=map(json.loads,raw)
assert x.pop('actual_package_origin')=='source' and y.pop('actual_package_origin')=='isolated-installed' and x==y
assert x['status']=='SCOPED_EXPLICIT_DEVELOPER_NATIVE_AUTHOR_CACHE_API_PASS' and x['current_source_support_sha256']==sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='abfe86567f53e36e5d272146bd4f09cf0024654b4d845ee5e9c2e5cfe2e3ef8a'
assert x['actual_author_events']==9052 and x['actual_synthetic_events']==99 and x['actual_author_reuses']==825 and x['actual_synthetic_reuses']==38 and x['selected_expression_queries']==332 and x['actual_liveness_receipts']==126 and x['actual_forward_receipts']==126 and x['actual_fold_blocks']==1520 and len(x['actual_raw_transactional_refusals'])==36 and len(x['refusals'])==20
assert x['default_and_prior_routes_equal'] and x['prior_full_native_raw_result_equivalence'] and x['selected_hosted_cache_totality_compaction_fold_forbidden'] and x['author_sha256']=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
prior_path=Path('/tmp/hia-author-cache-native-prep/REPORT.json.gz');prior_raw=gzip.decompress(prior_path.read_bytes());p=json.loads(prior_raw);assert sha(prior_raw)=='44df87ff8c0d337db58b8c4d6fcc4380719dbfe536459ffba738f4cc8ab51beb'
assert {**x['memo_receipt']['events'],**x['synthetic_receipt']['events']}==p['actual_event_rows'] and x['totality_receipt']['selected_builder_expression_queries']==p['native_totality_queries'] and x['forward_receipt']==p['native_forwarding_receipt'] and x['native_fold_receipt']==p['native_fold_receipt']
report={'status':'WAVE16_EXACT_SOURCE_INSTALLED_NATIVE_AUTHOR_CACHE_PASS','support_sha256':x['current_source_support_sha256'],'source_raw_sha256':sha(raw[0]),'installed_raw_sha256':sha(raw[1]),'source_gzip_sha256':sha(files[0].read_bytes()),'installed_gzip_sha256':sha(files[1].read_bytes()),'normalized_source_installed_exact_only_origin':True,'prior_2024_event_receipts_exact':True,'actual_author_events':9052,'actual_synthetic_events':99,'actual_author_reuses':825,'actual_synthetic_reuses':38,'selected_expression_queries':332,'actual_liveness_receipts':126,'actual_forward_receipts':126,'actual_fold_blocks':1520,'raw_transactional_refusals':36,'api_refusals':20,'default_and_prior_routes_equal':True,'author_sha256':x['author_sha256'],'current_cold_admission_inherited':False}
print(json.dumps(report,sort_keys=True))
