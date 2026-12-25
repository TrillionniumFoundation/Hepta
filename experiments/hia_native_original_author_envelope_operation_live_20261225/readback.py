"""Independent original live18/19 actual receipt and raw byte comparison."""
import gzip,hashlib,json,struct
from pathlib import Path
from collections import defaultdict
d=Path(__file__).parent;w=d.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def raw(p):return gzip.decompress(p.read_bytes())
results=[]
for mode in (18,19):
    out=d/f'actual-overlay{mode}';p=out/'REPORT.json.gz';b=raw(p);r=json.loads(b);m=json.loads((out/'runtime.json').read_bytes());assert sha(b)==m['raw_sha256'] and sha(p.read_bytes())==m['compressed_sha256']
    selected=raw(out/'ACTUAL-SELECTED-RAW-CORE.json.gz');assert selected==bytes.fromhex(r['actual_envelope_receipt']['selected_raw_core_hex']) and sha(selected)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
    assert len(r['negative_pins'])==mode-1 and r['hosted_fallback_sentinel_calls']==[] and r['prior17_exact']
    results.append((r,m,selected,len(b),sha((out/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes())))
a,b=results[0][0],results[1][0]
for k in ('actual_legacy_seven','actual_parser_canonical_receipt','actual_layout_receipt','actual_branch_receipt','actual_statement_action_receipt','actual_residual_receipt','actual_operation_receipt','actual_envelope_receipt','original_raw_core_sha256','original_final_core_sha256','original_final_author_sha256'):assert a[k]==b[k]
assert a['actual_operation_json_receipt'] is None
prior16=json.loads(raw(w/'hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz'));prior17=json.loads(raw(w/'hia-author-memo-operation-materializer-prep/live-proof/REPORT.json.gz'));leaf=json.loads(raw(w/'hia-wave32-native-author-envelope-writer-prep/actual312/REPORT.json.gz'))
for k in ('actual_legacy_seven','actual_parser_canonical_receipt','actual_layout_receipt','actual_branch_receipt','actual_statement_action_receipt','actual_residual_receipt'):assert b[k]==prior16[k]
assert b['actual_operation_receipt']==prior17['actual_operation_receipt']
env=b['actual_envelope_receipt'];assert env['records']==leaf['actual_native_records'];parts={h:bytes.fromhex(v) for h,v in env['actual_packet_or_untouched_op_parts_hex_by_sha256'].items()}
for h,value in parts.items():assert sha(value)==h and value.hex()==leaf['actual_packet_or_untouched_op_parts_hex_by_sha256'][h]
oprows=json.loads(raw(w/'hia-author-operation-json-fragment-prep/proof/ROWS.json.gz'));opbytes=raw(w/'hia-author-operation-json-fragment-prep/proof/OP-ROWS.bin.gz')
op=b['actual_operation_json_receipt'];assert op['records']==oprows and op['actual_events']==9052 and op['actual_emitted_fragments']==8227 and op['actual_reuse_no_row']==825
groups=defaultdict(list);offset=0
for x in oprows:
    n=x['output_bytes'];frag=opbytes[offset:offset+n];offset+=n;assert sha(frag)==x['actual_output_sha256']
    if n:groups[(x['function'],x['block'])].append(frag)
assert offset==len(opbytes)
comma=bytes.fromhex(next(x['actual_fragment_hex'] for x in env['records'] if x['label'].endswith('-comma')));assert comma==b','
assembled=[];count=0;seps=0
for x in env['records']:
    frag=bytes.fromhex(x['actual_fragment_hex']);assert sha(frag)==x['actual_fragment_sha256'];assembled.append(frag)
    if 'unchanged_existing_op_rows_part' in x:
        f,bid,_=x['label'].split(':');v=groups.pop((f,bid),[]);count+=len(v);seps+=max(0,len(v)-1);body=comma.join(v);p=x['unchanged_existing_op_rows_part'];assert sha(body)==p['sha256'] and body==parts[p['sha256']];assembled.append(body)
assert count==8227 and seps==6812 and not groups and b''.join(assembled)==results[0][2]==results[1][2]
assert b['hosted_fallback_sentinel_calls']==[] and b['actual_native_operation_json_leaf_exact'] is True
source=w/'hia-wave29-header-statement-live-joint/source';support=sha((source/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes());assert support=='4f6f5e6cc7a6d69255343180db9e3d28237695e2b4ecea5aab7e077c43432aa2'
report={'status':'PASS_INDEPENDENT_ACTUAL_LIVE18_LIVE19_SELECTED_NATIVE_BYTES_AND_PREVIOUS_RECEIPTS','source_tree':'3017ee4ba650ec75bfebbf86da95b74998649448','source_support_sha256':support,'actual_runtime_scopes':[m for _,m,_,_,_ in results],'actual_report_raw_bytes':[n for _,_,_,n,_ in results],'actual_selected_core_gzip_sha256':[v for _,_,_,_,v in results],'actual_selected_core_bytes':len(results[0][2]),'actual_selected_core_sha256':sha(results[0][2]),'actual_native_envelope_receipt_sha256':sha(pack(env)),'actual_native_op_json_receipt_sha256':sha(pack(op)),'actual_native_envelope_fragments':5584,'actual_native_operation_records':9052,'actual_native_operation_json_rows':8227,'actual_native_operation_no_row':825,'actual_reused_native_commas':6812,'actual_prior17_and_independent_leaf_exact':True,'actual_mode18_mode19_envelope_exact':True,'actual_no_hosted_row_serialization_in_selected19':True,'current_cold_admission':False,'default_changed':False}
print(json.dumps(report,sort_keys=True,indent=2))
