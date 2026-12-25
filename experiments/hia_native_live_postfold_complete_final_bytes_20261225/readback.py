"""Independent reconstruction from fresh actual live fragment records only."""
from pathlib import Path
import collections,gzip,hashlib,json
P=Path(__file__).resolve().parent;ROOT=P.parent;A=P/'actual-overlay312';PR=ROOT/'hia-wave43-fixed-link-final-native-renderer-prep/actual-overlay312'
H=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress((A/'REPORT.json.gz').read_bytes());oldraw=gzip.decompress((PR/'REPORT.json.gz').read_bytes())
assert H(raw)=='97fa5ee0433957b15529340585c340419644f159a8c1aa8051ac1a0e86b9381b' and H(oldraw)=='3b13e5a048a83bd7ecc39349ede783d2a2ede4b3a03cdbcf11cd77501f875ee9'
r=json.loads(raw);old=json.loads(oldraw)
assert r['prior_2256_full_author_renderer_receipt_exact'] is True and set(r)-set(old)=={'prior_2256_full_author_renderer_receipt_exact','actual_live_postfold_native_byte_receipt'} and not set(old)-set(r)
assert all(r[k]==old[k] for k in old if k!='status')
receipt=r['actual_live_postfold_native_byte_receipt'];assert receipt['prior_packets_or_output_bytes_used_to_construct_selected_output'] is False and receipt['postfold_graph_materialization_removed'] is False
rr=gzip.decompress((A/'POSTFOLD-ROWS.json.gz').read_bytes());cc=gzip.decompress((A/'POSTFOLD-CONTROLS.json.gz').read_bytes())
assert H(rr)==receipt['actual_rows_raw_sha256'] and H(cc)==receipt['actual_controls_raw_sha256'] and H((A/'POSTFOLD-ROWS.json.gz').read_bytes())==receipt['actual_rows_gzip_sha256'] and H((A/'POSTFOLD-CONTROLS.json.gz').read_bytes())==receipt['actual_controls_gzip_sha256']
rows=json.loads(rr);controls=json.loads(cc);assert len(rows)==21033 and len(controls)==307
spec={'fbt':('hia-wave43-postfold-final-fragment-prep','e4abef21b023cd8690610eb0340670286d7fe4acbc787e8edd45ba18a8dc2cc0','eaf5ef293a5db87fdc4e76636cd8857ee1b0d02e4d85160d4541c4f5e102a347','8c642d9b4fbd7b4260f9cb85ad80d7710bb56bffccf05387f2893c127662f773'),'fop':('hia-wave44-postfold-final-operation-prep','87cc1f0578769eaa32353097e98cfffa29b531d5a1e843db2db0acfcfaf714c5','01b4b994637d17c3ee066e5c437513941ba1b8af2b445dc2ae8bf64f51918463','1fa48a33c170faec7ed9b78a31fb3d2efe0e3a592a4321a5bc8450a182991e64'),'fen':('hia-wave44-postfold-envelope-fragment-prep','a05e988a4858c7fc132c4c9171fcf9041f732f91a2f77b0471d447b6adea56bc','1996113b755a5556b6c50161d3483ba53372dc4aabcab73bef972aadf2c0e395','79a540ecb6db5383858bfffe22b05e396e8bc32e2313792c859ad69e870f8833')}
def check_record(x):
    packet=bytes.fromhex(x['packet_hex']);out=bytes.fromhex(x['actual_output_hex']);n=len(out);cap=x['output_capacity'];wc=x['workspace_capacity']
    assert H(packet)==x['packet_sha256'] and H(out)==x['actual_output_sha256'] and n==x['actual_output_bytes']
    assert x['all_guards_input_workspace_tail_exact'] is True and H(out+bytes([x['output_fill']])*(cap-n))==x['actual_full_output_sha256'] and H(bytes([x['workspace_fill']])*wc)==x['actual_workspace_sha256']
    if x['actual_status'] in (0xffffffff,0xfffffffe):assert n==0
    else:assert x['actual_status']==n>0
    return out
cnt=collections.Counter();off=collections.Counter();by={k:[] for k in spec};total=[];cursor=0
for x in rows:
    out=check_record(x);k=x['role'];assert x['owner_row']==cnt[k] and x['raw_offset']==cursor and x['owner_concat_offset']==off[k] and x['output_capacity']==4096 and x['workspace_capacity'] in (0,32,4096)
    cnt[k]+=1;off[k]+=len(out);cursor+=len(out);by[k].append(out);total.append(out)
new=b''.join(total);assert len(new)==1170914 and H(new)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
assert cnt=={'fbt':1520,'fop':8057,'fen':11456} and off=={'fbt':380073,'fop':725603,'fen':65238}
actual_core=(A/'ACTUAL-FINAL-CORE.json.gz').read_bytes();actual_author=(A/'ACTUAL-FINAL-AUTHOR.hepta.gz').read_bytes();selected=(A/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
assert gzip.decompress(actual_core)==new and actual_core==(PR/'ACTUAL-FINAL-CORE.json.gz').read_bytes() and actual_author==(PR/'ACTUAL-FINAL-AUTHOR.hepta.gz').read_bytes() and selected==(PR/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
part=gzip.decompress((ROOT/spec['fen'][0]/'DISJOINT-PARTITION.json.gz').read_bytes());assert H(part)=='e618f7bfa2d947587bb70acfec7267e6964f3d7644c586dedcf8bd6f06d6f534'
for x,o in zip(rows,json.loads(part)['sequence'],strict=True):
    assert (x['role'],x['partition_label'],x['owner_row'],x['raw_offset'],x['owner_concat_offset'],x['actual_output_bytes'],x['actual_output_sha256'])==(o['owner'],o['label'],o['owner_row'],o['raw_offset'],o['owner_concat_offset'],o['bytes'],o['sha256'])
for role,(d,rsha,csha,nsha) in spec.items():
    proof=ROOT/d/'actual-proof';rawrows=gzip.decompress((proof/'ROWS.json.gz').read_bytes());assert H(rawrows)==rsha and H(b''.join(by[role]))==csha
    hist=json.loads(rawrows);histrows=[x for x in hist if x.get('owner')=='fen'] if role=='fen' else [x for x in hist if x['kind']=='actual']
    for n,o in zip((x for x in rows if x['role']==role),histrows,strict=True):
        assert (n['label'],n['packet_sha256'],n['actual_status'],n['actual_output_sha256'],n['actual_output_bytes'],n['raw_offset'])==(o['label'],o['packet_sha256'],o['actual_status'],o['actual_output_sha256'],o['actual_output_bytes'],o['raw_fragment_offset'])
    if role=='fen':hp=json.loads(gzip.decompress((proof/'FORMAT-POSITIVES.json.gz').read_bytes()))
    else:hp=[x for x in hist if x['kind']=='format-boundary']
    for n,o in zip((x for x in controls if x['role']==role and x['kind']=='format-boundary'),hp,strict=True):
        check_record(n);assert (n['label'],n['packet_sha256'],n['actual_status'],n['actual_output_sha256'],n['actual_output_bytes'])==(o['label'],o['packet_sha256'],o['actual_status'],o['actual_output_sha256'],o['actual_output_bytes'])
    cr=gzip.decompress((proof/'CONTROLS.json.gz').read_bytes());assert H(cr)==nsha
    for n,o in zip((x for x in controls if x['role']==role and x['kind']=='refusal'),json.loads(cr),strict=True):
        check_record(n);assert all(n[k]==o[k] for k in ('label','packet_sha256','actual_status','actual_output_sha256','actual_full_output_sha256','actual_workspace_sha256','output_capacity','workspace_capacity','output_fill','workspace_fill','actual_output_bytes'))
assert sum(x['kind']=='format-boundary' for x in controls)==40 and sum(x['kind']=='refusal' for x in controls)==267
assert len(r['negative_pins'])==18 and len(r['fixed_link_negative_controls'])==5 and r['actual_selected_final_renderer_receipt']['host_renderer_sentinel_calls']==0
summary={'status':'PASS_INDEPENDENT_ALL_LIVE_FINAL_BYTES_AND_PRIOR_FULL_RECEIPT_READBACK','actual_raw_sha256':H(raw),'actual_raw_bytes':len(raw),'actual_report_gzip_sha256':H((A/'REPORT.json.gz').read_bytes()),'actual_report_gzip_bytes':(A/'REPORT.json.gz').stat().st_size,'actual_postfold_rows_raw_sha256':H(rr),'actual_postfold_rows_gzip_sha256':H((A/'POSTFOLD-ROWS.json.gz').read_bytes()),'actual_postfold_rows_gzip_bytes':(A/'POSTFOLD-ROWS.json.gz').stat().st_size,'actual_postfold_controls_raw_sha256':H(cc),'actual_postfold_controls_gzip_sha256':H((A/'POSTFOLD-CONTROLS.json.gz').read_bytes()),'actual_postfold_controls_gzip_bytes':(A/'POSTFOLD-CONTROLS.json.gz').stat().st_size,'prior_2256_full_fields_exact_except_new_status_and_receipt':True,'all_21033_actual_packet_output_guard_tail_workspace_sha_reconstructed_exact':True,'all_21033_historical_packet_output_and_partition_receipts_exact':True,'actual_native_row_counts':dict(cnt),'actual_native_row_bytes':dict(off),'actual_format_boundary_positives':40,'actual_format_refusals':267,'actual_selected_final_renderer_receipt':r['actual_selected_final_renderer_receipt'],'actual_final_core_gzip_sha256':H(actual_core),'actual_final_author_gzip_sha256':H(actual_author),'actual_selected_raw_gzip_sha256':H(selected),'actual_final_and_selected_gzip_exact_prior_2256':True,'actual_report_or_rows_or_controls_have_absolute_workspace_path':any(b'/workspace/' in x for x in (raw,rr,cc)),'postfold_graph_materialization_removed':False}
(P/'readback.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps(summary,sort_keys=True,indent=2))
