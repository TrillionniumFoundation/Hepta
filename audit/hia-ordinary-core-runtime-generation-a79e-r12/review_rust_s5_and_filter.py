import ast,hashlib,json,re
from pathlib import Path
P=Path('/tmp/hepta-product-closure-a79e-r11')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def check(r):
 b=r['utf8'].encode();actual=pin(b);assert all(actual[k]==r[k] for k in actual);return b
f=json.loads((P/'rust62b1_filter_failure.json').read_bytes())
assert pin((P/'rust62b1_filter_failure.json').read_bytes())['git_blob']=='1a526cbfaa341344f44f025bc149bd3d7738d086'
for r in f['originals']:check(r)
old=check(f['filter_repair']['before']).decode();new=check(f['filter_repair']['after']).decode()
sp=f['filter_repair']['spans'];assert len(sp)==1 and old.count(sp[0]['before'])==1 and old.replace(sp[0]['before'],sp[0]['after'],1)==new and new.replace(sp[0]['after'],sp[0]['before'],1)==old
raw=(P/'RUST62B1_DISCOVERY.json').read_bytes();assert pin(raw)=={k:f['discovery'][k] for k in ('bytes','sha256','git_blob')}
d=json.loads(raw);prefixes=tuple(f['preserved_boundaries']['prefixes']);inside=[];outside=[];all_count=0
for binary,suite in d['rust-suites'].items():
 for name,test in suite['testcases'].items():
  all_count+=1
  if test['filter-match']['status']=='matches':(inside if name.startswith(prefixes) else outside).append(name)
assert all_count==3623 and len(inside)==447 and len(outside)==10
assert all(x.startswith('mcp::weight_native::tests::') for x in outside)
assert len(f['preserved_boundaries']['new_test_methods'])==15
assert all(sum(x.endswith('::'+method) for x in inside)==1 for method in f['preserved_boundaries']['new_test_methods'])
for attempt in f['metadata_attempts']:
 if 'PASS' in attempt['classification']:
  report=json.loads(attempt['files']['REPORT.json'])
  assert report['status']=='PASS' and report['checks_run']==len(report['checks'])==10
  assert all(x['status']=='PASS' for x in report['checks']) and report['product_commands']==report['natural_tests_executed']==0
s=json.loads((P/'RUST_S5_CALLER.json').read_bytes())
assert pin((P/'RUST_S5_CALLER.json').read_bytes())['git_blob']=='df024447488a28469c44cbb734644d30b171d309'
for r in s['complete_files'].values():check(r)
before=check(s['observer_change']['before']).decode();after=check(s['observer_change']['after']).decode();assert before==new
rebuilt=before
for span in s['observer_change']['spans']:
 assert rebuilt.count(span['before'])==1;rebuilt=rebuilt.replace(span['before'],span['after'],1)
assert rebuilt==after and len(s['observer_change']['spans'])==15
for span in reversed(s['observer_change']['spans']):
 assert rebuilt.count(span['after'])==1;rebuilt=rebuilt.replace(span['after'],span['before'],1)
assert rebuilt==before
functions=lambda text:{n.name:ast.dump(n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
a,b=functions(before),functions(after)
assert [n for n in a if a[n]!=b[n]]==['main'] and set(b)-set(a)=={'cache_snapshot'}
assert s['ordinary_source']['commit']=='f869c3e7aa496af683b6d7ab12fb750eb87ba559' and s['ordinary_source']['tree']=='da14f417dd0795edaddcf74cad91df72b13e64d9'
for name,r in s['complete_files'].items():
 if name.endswith('.py'):compile(r['utf8'],name,'exec')
report={'schema':'hepta.runtime.s5-rust-root-static-review.v1','status':'STATIC_REVIEW_COMPLETE_ACTUAL_PREPARATION_PENDING','filter_packet':pin((P/'rust62b1_filter_failure.json').read_bytes()),'ordinary_s5_packet':pin((P/'RUST_S5_CALLER.json').read_bytes()),'failed_originals_verified':len(f['originals']),'complete_discovery_records':all_count,'intended_tests':len(inside),'outside_matches':len(outside),'new_test_methods':15,'filter_single_span_full_inverse':True,'ordinary_s5_15_spans_full_inverse':True,'unchanged_original_helper_functions':len(a)-1,'strict_discovery_and_junit_parsers_unchanged':True,'original_nine_prefixes_two_feature_modes_9000_plus3_unchanged':True,'build_cache_only_no_old_test_result_inherited':True,'new_project_test_results':0,'actual_preparation_job':'1a2cf3e1e65-13a23-6491','actual_preparation_terminal':'not retrieved at this review','runtime_qualified':False}
(P/'RUST_S5_ROOT_REVIEW.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
