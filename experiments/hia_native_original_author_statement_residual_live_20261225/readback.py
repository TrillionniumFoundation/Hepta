import gzip,hashlib,json
from pathlib import Path
d=Path(__file__).parent;w=d.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def raw(p):return gzip.decompress(p.read_bytes())
p=d/'actual-corrected-overlay312/REPORT.json.gz';b=raw(p);r=json.loads(b);rt=json.loads((d/'actual-corrected-overlay312/runtime.json').read_bytes());assert sha(b)==rt['raw_sha256'] and sha(p.read_bytes())==rt['compressed_sha256']
oldp=w/'hia-wave28-native-statement-live-compose-prep/actual-overlay312/REPORT.json.gz';rsp=w/'hia-author-residual-expression-classifier-prep/live-proof/REPORT.json.gz';op=w/'hia-wave26-original-statement-action-capture-prep/actual312/REPORT.json.gz'
o=json.loads(raw(oldp));s=json.loads(raw(rsp));q=json.loads(raw(op))
assert sha(raw(oldp))==r['prior_statement_raw_sha256'] and sha(raw(rsp))==r['prior_residual_raw_sha256']
for k in ('actual_legacy_seven','actual_parser_canonical_receipt','actual_layout_receipt','actual_branch_receipt','actual_statement_action_receipt','original_raw_core_sha256','original_final_core_sha256','original_final_author_sha256'):
    assert r[k]==o[k]
assert r['actual_residual_receipt']==s['actual_residual_receipt']
a=r['actual_statement_action_receipt'];res=r['actual_residual_receipt'];g=r['actual_legacy_seven']['totality_receipt']['selected_builder_expression_queries']
assert len(a['records'])==2768 and a['native_statement_visits']==2700 and a['native_while_resume_visits']==68 and a['native_direct_totality_queries']==70
assert res['native_visits']==9342 and res['native_totality_queries']==262 and len(g)==332
st=[(k,bool(v)) for x in a['records'] for k,v in x['native_queries']];re=[(x['totality_node'],bool(x['query_flag'])) for x in res['events'] if x['action'] in (3,4)];globalq=q['actual_global_totality_queries']
assert st==[(x['node'],x['expression_total']) for x in globalq if x['classifier_direct_statement_query']] and re==[(x['node'],x['expression_total']) for x in globalq if not x['classifier_direct_statement_query']] and g==[{'node':x['node'],'expression_total':x['expression_total']} for x in globalq]
assert len(r['negative_pins'])==15 and r['hosted_fallback_sentinel_calls']==[] and r['actual_layout_receipt']['native_calls']==19924 and r['actual_branch_receipt']['native_branch_arm_calls']==1360
report={'status':'PASS_INDEPENDENT_COMBINED16_ACTUAL_ORIGINAL_SOURCE_READBACK','raw_sha256':sha(b),'gzip_sha256':sha(p.read_bytes()),'raw_bytes':len(b),'actual_statement_receipt_sha256':sha(pack(a)),'actual_residual_receipt_sha256':sha(pack(res)),'actual_previous14_receipts_exact':True,'actual_independent_statement15_receipt_exact':True,'actual_independent_residual15_receipt_exact':True,'actual_global_query_interleave_exact':True,'statement_original_queries':70,'residual_original_queries':262,'original_global_queries':332,'actual_statement_visits':2700,'actual_statement_resume':68,'actual_residual_visits':9342,'actual_layout_entries':19924,'actual_branch_entries':1360,'actual_wrong_pin_controls':15,'current_source_tree':'e775f505b3db211c1ba75d929a3b7ac588cb14b4','support_sha256':'e98a60af12c9122d1e49559f8a34215bbde7ad144e10bad10ebef1cb5e09ae30','corrected_overlay_generator_sha256':sha((d/'overlay/tools/generate_hia_selfhost.py').read_bytes()),'first_refused_log_sha256':sha((d/'first-refused/actual-overlay312.log').read_bytes()),'current_cold_admission':False}
print(json.dumps(report,sort_keys=True,indent=2))
