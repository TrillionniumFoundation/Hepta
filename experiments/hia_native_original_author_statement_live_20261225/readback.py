import gzip,hashlib,json
from pathlib import Path
d=Path(__file__).parent;w=d.parent;sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def raw(p):return gzip.decompress(p.read_bytes())
p=d/'actual-overlay312/REPORT.json.gz';rr=raw(p);r=json.loads(rr);m=json.loads((d/'actual-overlay312/runtime.json').read_bytes());assert sha(rr)==m['raw_sha256'] and sha(p.read_bytes())==m['compressed_sha256']
old=json.loads(raw(w/'hia-author-inline-branch-prep/compose14-proof/REPORT.json.gz'));leaf=json.loads(raw(w/'hia-wave27-native-statement-action-prep/actual312/REPORT.json.gz'))
for k in ('actual_legacy_seven','actual_parser_canonical_receipt','actual_layout_receipt','actual_branch_receipt','original_raw_core_sha256','original_final_core_sha256','original_final_author_sha256'):assert r[k]==old[k]
a=r['actual_statement_action_receipt'];parts={h:bytes.fromhex(s) for h,s in a['actual_packet_parts_hex_by_sha256'].items()}
for h,v in parts.items():assert sha(v)==h and v.hex()==leaf['actual_packet_parts_hex_by_sha256'][h]
old1=[];old2={}
for x in leaf['actual_records']:
 t,f,i=x['label'].split(':')
 if t=='original':old1.append((f,x))
 else:old2[(f,x['actual']['statement'])]=x
j=0
for x in a['records']:
 pbytes=b''.join(parts[y['sha256']] for y in x['packet_parts']);assert sha(pbytes)==x['packet_sha256'] and sum(y['bytes'] for y in x['packet_parts'])==len(pbytes)
 assert sha(bytes.fromhex(x['actual_output_hex']))==x['actual_output_sha256'] and x['input_and_guards_unchanged']
 if x['mode']==1:
  f,b=old1[j];j+=1;assert f==x['function'] and b['actual']['statement']==x['statement']
 else:b=old2.pop((x['function'],x['statement']))
 for k in ('packet_sha256','packet_parts','actual_output_hex','actual_output_sha256','input_and_guards_unchanged','workspace_sha256'):assert x[k]==b[k]
assert j==2700 and not old2 and len(a['records'])==2768 and a['native_direct_totality_queries']==70
assert len(r['actual_legacy_seven']['totality_receipt']['selected_builder_expression_queries'])==332 and len(r['negative_pins'])==14 and r['hosted_fallback_sentinel_calls']==[]
report={'status':'PASS_INDEPENDENT_ACTUAL_LIVE15_NATIVE_ACTION_AND_OLD14_EXACT_READBACK','actual_live_native_packet_parts':len(parts),'actual_native_original_actions':2700,'actual_native_continuations':68,'actual_direct_queries':70,'actual_original_global_queries':332,'other_expression_queries_unchanged':262,'actual_layout_calls':r['actual_layout_receipt']['native_calls'],'actual_branch_calls':r['actual_branch_receipt']['native_branch_arm_calls'],'old14_exact':True,'raw_action_packet_parts_and_outputs_exact_vs_2199':True,'raw_sha256':sha(rr),'gzip_sha256':sha(p.read_bytes()),'raw_bytes':len(rr),'negative_pins':14,'source_tree':'e775f505b3db211c1ba75d929a3b7ac588cb14b4','support_sha256':'e98a60af12c9122d1e49559f8a34215bbde7ad144e10bad10ebef1cb5e09ae30','overlay_generator_sha256':sha((d/'overlay/tools/generate_hia_selfhost.py').read_bytes()),'header_projection_sha256':sha((d/'overlay/hepta/hia_original_author_header_table.py').read_bytes()),'actual_native_action_receipt_sha256':sha(pack(a)),'native_action_image_sha256':a['image_sha256'],'current_cold_admission':False}
print(json.dumps(report,sort_keys=True,indent=2))
