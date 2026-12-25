"""Independent readback of completed source-only joint actual proof, no native calls.

Run only after root-approved actual joint qualifier terminal. Input is that
actual output directory, not a target or executable. No current source edits.
"""
from pathlib import Path
import collections,gzip,hashlib,json,sys
P=Path(__file__).resolve().parent;ROOT=P.parent
H=lambda b:hashlib.sha256(b).hexdigest()
def read_gz(q,pin=None):
    b=gzip.decompress(q.read_bytes())
    if pin is not None:assert H(b)==pin,(q,H(b))
    return b
def main(actual):
    a=Path(actual).resolve()
    prior=ROOT/'hia-wave47-live-postfold-native-final-prep/actual-overlay312'
    pol=ROOT/'hia-static-branch-polarity-live-prep/actual-live-proof'
    rr=read_gz(a/'REPORT.json.gz');r=json.loads(rr)
    oldraw=read_gz(prior/'REPORT.json.gz','97fa5ee0433957b15529340585c340419644f159a8c1aa8051ac1a0e86b9381b');old=json.loads(oldraw)
    pp=read_gz(pol/'REPORT.json.gz','b4db79b79ac7f9806d24454718596b920f6bc67890beaef5c88167ed82181b9d');polarity=json.loads(pp)
    assert r['status']=='PASS_ACTUAL_JOINT_FIXED_LINK_ORIGINAL_AUTHOR_NATIVE_POLARITY_LIVE_POSTFOLD_AND_RENDERER'
    assert r['prior_2267_complete_receipt_exact_except_actual_W41_renderer_source_metadata'] is True
    assert old['prior_2256_full_author_renderer_receipt_exact'] is True and r['prior_2256_full_author_renderer_receipt_exact_except_source_metadata'] is True
    removed={'prior_2256_full_author_renderer_receipt_exact'}
    added={'prior_2256_full_author_renderer_receipt_exact_except_source_metadata','prior_2267_complete_receipt_exact_except_actual_W41_renderer_source_metadata','renderer_source_metadata_difference','actual_new_polarity_receipt','actual_original_projected_frame_output_exact_cases','actual_polarity_native_calls','actual_distinct_original_short_visits','excluded_fixed_statement_pairs','actual_prior_2264_polarity_receipt_exact','actual_frozen_corpus_sha256','new_actual_residual_payload_observed_not_projection','actual_all_manifest_pin_refusals','actual_explicit_pair_presence_refusals','old_branch_layout_receipt_unchanged','old_branch_layout_condition_or_polarity_decided_by_native'}
    assert set(old)-set(r)==removed and set(r)-set(old)==added
    for k in set(old)&set(r)-{'status','actual_selected_final_renderer_receipt'}:assert r[k]==old[k],k
    current=r['actual_selected_final_renderer_receipt'];before=old['actual_selected_final_renderer_receipt']
    changed={k for k in set(current)|set(before) if current.get(k)!=before.get(k)};assert changed=={'source_tree','source_support_sha256'}
    assert current['source_tree']=='6e8abc278df6a687f5867f3125dba4bfe66153e5' and current['source_support_sha256']=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
    assert before['source_tree']=='345e290a6a026112e7b79db9d127027f9e2756d8' and before['source_support_sha256']=='9c1baefe9a781a8dad8880bbd5140e38670d4c35a2f9576b2a4bd5ead90b6fd0'
    assert r['renderer_source_metadata_difference']=={k:{'prior_W33':before[k],'actual_W41':current[k]} for k in changed}
    assert r['actual_new_polarity_receipt']==polarity['actual_new_polarity_receipt'] and r['actual_prior_2264_polarity_receipt_exact'] is True
    assert r['actual_original_projected_frame_output_exact_cases']==polarity['actual_original_projected_frame_output_exact_cases']
    assert (r['actual_polarity_native_calls'],r['actual_distinct_original_short_visits'],r['excluded_fixed_statement_pairs'])==(111,82,569)
    assert r['old_branch_layout_receipt_unchanged'] is True and r['old_branch_layout_condition_or_polarity_decided_by_native'] is False and r['actual_branch_receipt']['condition_or_polarity_decided_by_native'] is False
    # Recompute current native role/frame bytes from actual events and original
    # independent source corpus; no native execution or prior-byte substitution.
    corpus=(ROOT/'hia-static-branch-polarity-prep/CORPUS.json').read_bytes();assert H(corpus)==r['actual_frozen_corpus_sha256']=='c92e6fa13dbd1f34e3ceb4656ad4c377ffe6f312a8a515ab99b14fcf31035233'
    expected={(x['function'],x['descriptor']['statement_row'],x['descriptor']['node'],x['descriptor']['totality_node'],x['tail_index']):x for x in json.loads(corpus)['actual_rows']}
    cases=[];seen=set()
    for e in r['actual_new_polarity_receipt']['events']:
        key=(e['function'],e['statement_row'],e['node'],e['totality_node'],e['tail_index']);assert key not in seen;seen.add(key);x=expected[key]
        residual=bytes.fromhex(e['actual_residual_output_hex']);packet=bytes.fromhex(e['frame_hex']);out=bytes.fromhex(e['actual_output_hex'])
        assert H(residual)==e['actual_residual_output_sha256']==x['native_residual_actual_output_sha256'] and packet[96:]==residual
        assert packet.hex()==x['source_frame_hex'] and H(packet)==e['frame_sha256']==x['source_frame_sha256']
        assert out.hex()==x['expected_output_hex'] and H(out)==e['actual_output_sha256']==x['expected_output_sha256']
        assert (e['condition'],e['calc_role'],e['done_role'],e['selected_then'],e['selected_else'])==(x['condition'],x['calc_role'],x['done_role'],x['expected_then'],x['expected_else']) and e['native_return']==64
        cases.append({'corpus_row':x['row'],'original_branch_pair':x['original_branch_pair'],'actual_residual_output_sha256':H(residual),'actual_frame_sha256':H(packet),'actual_output_sha256':H(out)})
    assert len(seen)==len(expected)==111 and seen==set(expected) and cases==r['actual_original_projected_frame_output_exact_cases']
    assert len(r['actual_all_manifest_pin_refusals'])==19 and r['actual_all_manifest_pin_refusals']==polarity['negative_pins']
    assert len(r['actual_explicit_pair_presence_refusals'])==6
    expected_pair_cases={(profile,tuple(keys)) for profile in ('joint','polarity-only') for keys in (('polarity_manifest',),('polarity_manifest_sha256',),('polarity_manifest','polarity_manifest_sha256'))}
    assert {(v['profile'],tuple(v['missing'])) for v in r['actual_explicit_pair_presence_refusals']}==expected_pair_cases
    assert all(v['error'] in ('ValueError','TypeError','OSError') for v in r['actual_explicit_pair_presence_refusals'])
    assert len(r['negative_pins'])==18 and len(r['fixed_link_negative_controls'])==5 and r['hosted_fallback_sentinel_calls']==[]
    # Entire current postfold rows and controls exact original actual W47.
    for name,pin in [('POSTFOLD-ROWS.json.gz','ab9eed1bbd09517c8ec750796b12f54d3e5335d2638b15a3674ffdb632a0a34b'),('POSTFOLD-CONTROLS.json.gz','531456818898329a04eba274c6e32279201c701565fcafb413ff385d148ad9ab'),('ACTUAL-FINAL-CORE.json.gz','0677d8df9cd66ad0f28b84cedc0538a3b545b52efed8a6454dce9c54e616aeb6'),('ACTUAL-FINAL-AUTHOR.hepta.gz','6c1723bfbe4696fbc55913a33de8dcf91384f29814f7fe5f4ba0bc4380a29b8b'),('ACTUAL-SELECTED-RAW-CORE.json.gz','ee17477a8c4ce670f207d626cd9be6bd369a55fa0cca7bcb7b9071bb25208349')]:
        actual_bytes=(a/name).read_bytes();assert H(actual_bytes)==pin and actual_bytes==(prior/name).read_bytes()
    # Independent actual live native byte reconstruction using current actual
    # per-row output hex, despite exact earlier receipt equality above.
    post=read_gz(a/'POSTFOLD-ROWS.json.gz');rows=json.loads(post);assert len(rows)==21033
    cursor=0;owner=collections.Counter();owner_bytes=collections.Counter();pieces=[]
    for x in rows:
        out=bytes.fromhex(x['actual_output_hex']);packet=bytes.fromhex(x['packet_hex'])
        assert H(out)==x['actual_output_sha256'] and H(packet)==x['packet_sha256'] and x['actual_status']==x['actual_output_bytes']==len(out)>0
        role=x['role'];assert x['owner_row']==owner[role] and x['raw_offset']==cursor and x['owner_concat_offset']==owner_bytes[role]
        assert x['all_guards_input_workspace_tail_exact'] is True and H(out+bytes([x['output_fill']])*(x['output_capacity']-len(out)))==x['actual_full_output_sha256'] and H(bytes([x['workspace_fill']])*x['workspace_capacity'])==x['actual_workspace_sha256']
        pieces.append(out);cursor+=len(out);owner[role]+=1;owner_bytes[role]+=len(out)
    native=b''.join(pieces);assert len(native)==1170914 and H(native)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e' and native==read_gz(a/'ACTUAL-FINAL-CORE.json.gz')
    assert owner=={'fbt':1520,'fop':8057,'fen':11456} and owner_bytes=={'fbt':380073,'fop':725603,'fen':65238}
    out={'status':'PASS_INDEPENDENT_JOINT_FIXED_LINK_POLARITY_LIVE_FINAL_BYTES_READBACK','actual_report_raw_sha256':H(rr),'actual_report_gzip_sha256':H((a/'REPORT.json.gz').read_bytes()),'actual_report_raw_bytes':len(rr),'prior_2267_report_raw_sha256':H(oldraw),'prior_2264_polarity_raw_sha256':H(pp),'all_prior_2267_non_metadata_fields_exact':True,'actual_W41_renderer_source_metadata':{k:current[k] for k in changed},'actual_111_polarity_frames_current_exact_prior_and_corpus':True,'actual_82_static_short_visits':True,'actual_21033_current_native_fragment_reconstruction_exact':True,'actual_postfold_counts':dict(owner),'actual_postfold_bytes':dict(owner_bytes),'actual_postfold_rows_controls_and_final_gzip_exact_prior_2267':True,'actual_19_manifest_pin_refusals':True,'actual_6_required_pair_refusals':True,'actual_5_fixed_resource_refusals':True,'actual_prior_40_positive_267_refusal_6_renderer_controls_exact':True,'original_full_verifier_renderer_parser_receipts_exact':True,'actual_report_has_absolute_workspace_path':b'/workspace/' in rr,'no_current_cold_or_package_default_or_graph_materialization_claim':True}
    (P/'JOINT-READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main(sys.argv[1])
