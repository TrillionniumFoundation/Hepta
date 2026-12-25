"""Detached exact comparisons of fresh common flat author receipts to separately actual prior scopes."""
from pathlib import Path
import gzip,hashlib,json,base64
H=lambda b:hashlib.sha256(b).hexdigest()
def norm(v):return json.loads(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True))
def load(q,pin):
    b=gzip.decompress(q.read_bytes());assert H(b)==pin,(q,H(b));return json.loads(b)
def compare_v2(root,expr,ret,old_expr):
    root=Path(root);old=load(root/'hia-wave49-live-return-adaptation-v2-prep/actual-live/output/REPORT.json.gz','5084a7b2f5fec62365dcb69dcd51ded0f54a1452841f3d0faacf1e913a087bb2')
    new=norm(expr);assert new==old['actual_legacy_seven']['expression_receipt'] and norm(ret)==old['actual_return_adaptation_receipt']
    metadata={'schema','status','manifest_sha256','source_sha256','image_sha256','core_sha256'}
    assert set(new)==set(old_expr) and {k for k in new if new[k]!=old_expr[k]}==metadata
    assert all(new[k]==old_expr[k] for k in new if k not in metadata)
    assert ret['actual_rows']==412 and ret['actual_identity_relays']==403 and ret['actual_wrap_cast_requests']==9 and ret['same_existing_expression_owner'] is True and ret['new_owner_count']==0 and ret['hosted_return_cast_choice'] is False
    exp=b''.join(bytes.fromhex(x['receipt_hex'])for x in new['events']);returns=b''.join(bytes.fromhex(x['actual_receipt_hex'])for x in ret['records'])
    for x in new['events']:assert H(bytes.fromhex(x['frame_hex']))==x['frame_sha256'] if 'frame_sha256' in x else True
    assert len(new['events'])==4068 and len(ret['records'])==412
    assert H(exp)=='67060b89f569482e83efbc5ca5c4fc0bc4014416cdf7640310fc1a7e4fa1834b' and H(returns)=='f403875d388d9c2f644bd42fffdb3642d6830cbaa2d206baad86f20ec9397039'
    assert gzip.decompress((root/'hia-wave49-live-return-adaptation-v2-prep/actual-live/output/ACTUAL-LIVE-LEGACY-EXPRESSION-RECEIPTS.bin.gz').read_bytes())==exp
    assert gzip.decompress((root/'hia-wave49-live-return-adaptation-v2-prep/actual-live/output/ACTUAL-LIVE-RETURN-RECEIPTS.bin.gz').read_bytes())==returns
    return {'actual_prior_2275_expression_and_return_receipts_exact':True,'actual_expression_rows':4068,'actual_return_rows':412,'actual_legacy_expression_bytes_sha256':H(exp),'actual_return_bytes_sha256':H(returns),'truthful_changed_old_expression_provenance_keys':sorted(metadata),'same_existing_expression_owner':True,'new_owner_count':0}
def compare_fixed_joint(root,compatible_flat_report,polarity):
    # Only compatible semantic and byte-record fields compared. Never carry
    # old actual linked image attribution into this flat selected receipt.
    compatible_flat_report=norm(compatible_flat_report)
    prior=load(Path(root)/'hia-static-polarity-fixed-link-joint-prep/actual-joint-proof/REPORT.json.gz','48e08d11ac0b12d58082d66157facd36845ef0642aa34fbfcdf9eada768395e0')
    for k in ('actual_legacy_seven','actual_parser_canonical_receipt','actual_layout_receipt','actual_branch_receipt','actual_statement_action_receipt','actual_residual_receipt','actual_operation_receipt','selected_raw_core_bytes','selected_raw_core_sha256','original_raw_core_sha256','original_final_core_sha256','original_final_author_sha256','selected_immutable_byte_verifier'):
        assert compatible_flat_report[k]==prior[k],k
    for k in ('actual_envelope_receipt','actual_operation_json_receipt'):
        flat=compatible_flat_report[k];linked=prior[k]
        assert linked['schema']==flat['schema']+'.fixed-linked-experimental'
        assert linked['reference_flat_manifest_sha256']==flat['manifest_sha256'] and linked['reference_flat_image_sha256']==flat['image_sha256']
        assert set(linked)==set(flat)|{'reference_flat_manifest_sha256','reference_flat_image_sha256','actual_fixed_linked_owner','actual_fixed_linked_context'}
        assert all(flat[x]==linked[x] for x in flat if x not in ('schema','manifest_sha256','image_sha256')),k
    assert norm(polarity)==prior['actual_new_polarity_receipt']
    return {'prior_2274_compatible_flat_author_semantic_and_byte_record_fields_exact':True,'prior_2274_static_polarity_receipt_exact':True,'prior_fixed_linked_image_provenance_not_transferred':True,'actual_flat_selected':True}
def compare_graph(root,receipt,lr,fr,cr,final_core):
    root=Path(root);prior=load(root/'hia-wave51-live-transform-materialization-joint-prep/actual-live-proof/ACTUAL-LIVE-CAPTURE.json.gz','b44db97c4da14b273f33b11e9e615a655e9981a443745dc1996f46a53c7ae193')
    assert receipt['actual_graphs']==prior['graphs'] and norm(receipt['counts'])==prior['counts']
    def obj(row):
        d=base64.b64decode(prior['actual_byte_objects'][row['sha256']]['base64'],validate=True);assert len(d)==row['bytes'] and H(d)==row['sha256'];return d
    assert final_core==obj(prior['graphs']['after_fold'])
    for role in ('liveness','forward','fold'):
        old=prior['semantic_records'][role];new=receipt['actual_semantic_rows'][role];assert len(old)==len(new)
        for a,n in zip(old,new,strict=True):
            for k in ('ordinal','function','native_return','frame','native_result','full_result_buffer','workspace'):assert a[k]==n[k],(role,k)
            assert a.get('block')==n.get('block')
    for newrole,oldrole in [('lmr','liveness'),('fwm','forward'),('fmr','fold')]:
        old=prior['materialization_records'][oldrole];new=receipt['actual_materializer_rows'][newrole];assert len(old)==len(new)
        for a,n in zip(old,new,strict=True):
            assert (a['packet']['sha256'],a['packet']['bytes'],a['actual_result']['sha256'],a['actual_result']['bytes'])==(n['packet_sha256'],n['packet_bytes'],n['actual_result_sha256'],n['actual_result_bytes'])
            for k in ('ordinal','label','actual_status','full_output_sha256','workspace_sha256','output_capacity','workspace_capacity','output_fill','workspace_fill','guards_exact','input_unchanged','workspace_unchanged','output_tail_exact'):assert a[k]==n[k],(newrole,k)
    old=json.loads(gzip.decompress((root/'hia-wave37-native-recomposed-core-downstream-proof/REPORT.json.gz').read_bytes()))
    assert norm(lr)==old['actual_liveness_receipt'] and norm(fr)==old['actual_forward_receipt'] and norm(cr)==old['actual_fold_receipt']
    assert receipt['original_full_verifier_before_after_each_stage'] is True and receipt['original_native_witness_and_structural_checks_retained'] is True and receipt['hosted_graph_relay_independent_reference_only'] is True and receipt['selected_records_actual_native_only'] is True and receipt['prior_corpus_or_expected_output_replayed'] is False
    return {'actual_W51_semantic_and_materializer_receipt_hashes_lengths_status_and_guards_exact':True,'actual_original_old_liveness_forward_fold_receipts_exact':True,'actual_original_stage_graphs_exact':True,'actual_semantic_counts':{k:len(v)for k,v in receipt['actual_semantic_rows'].items()},'actual_materializer_counts':{k:len(v)for k,v in receipt['actual_materializer_rows'].items()}}
def compare_final_typed_graph_output(root,final_core,actual_author,postfold):
    prior_raw=(Path(root)/'hia-wave52-native-typed-graph-to-final-output/REPORT.json').read_bytes();assert H(prior_raw)=='40996b1f9f772d29162dbd75d56eded79c0c0ac12100b9043622ce25bc4ac1a7'
    # W52 exact observed fresh typed result -> final byte path report; its
    # local report digest is checked by caller's source-only custody record.
    prior=json.loads(prior_raw)
    assert H(final_core)==prior['actual_final_native_core_sha256'] and len(final_core)==prior['actual_final_native_core_bytes']
    assert H(actual_author)==prior['actual_assembly_sha256'] and len(actual_author)==prior['actual_assembly_bytes']
    old=prior['actual_native_formatter_receipt']
    for k in ('actual_complete_native_core_bytes','actual_complete_native_core_sha256','actual_native_fragment_bytes','actual_native_fragment_counts','actual_native_fragment_kind_counts','actual_total_fragments','actual_rows_raw_sha256','production_output_capacity','production_workspace_capacities'):
        assert postfold[k]==old[k],k
    return {'actual_W52_typed_graph_to_final_core_and_assembly_bytes_exact':True,'actual_W52_native_final_output_receipt_counts_and_hashes_exact':True}
