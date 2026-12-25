"""Independent actual fixed-link vs historical linked leaf and current direct-byte receipts."""
from pathlib import Path
import gzip,json,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parent
p=P/'actual-overlay312';a=ROOT/'hia-author-static-leaf-link-prep/proof';prior=ROOT/'hia-wave36-direct-native-core-verification-prep/actual-overlay312'
sha=lambda x:hashlib.sha256(x).hexdigest()
rraw=gzip.decompress((p/'REPORT.json.gz').read_bytes());r=json.loads(rraw);oldraw=gzip.decompress((prior/'REPORT.json.gz').read_bytes());old=json.loads(oldraw);rowsraw=gzip.decompress((a/'ROWS.json.gz').read_bytes());rows=json.loads(rowsraw)
assert sha(rraw)=='415ca962acb8e4ca04643a5cfdca81b9c2c8ab71d98a25416596952620d879ba' and sha(oldraw)=='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3' and sha(rowsraw)=='2a8e49333161cfccc981c51dc38b8deae7740ad95f45ab20aaea01b222d23a06'
assert set(r)-set(old)=={'fixed_link_negative_controls','prior_2242_non_provenance_fields_exact'} and not set(old)-set(r)
for k in set(old)-{'status','actual_envelope_receipt','actual_operation_json_receipt'}:assert r[k]==old[k],k
env=r['actual_envelope_receipt'];op=r['actual_operation_json_receipt'];assert env['actual_fixed_linked_context']==op['actual_fixed_linked_context']
for key in ('actual_envelope_receipt','actual_operation_json_receipt'):
 n=r[key];o=old[key]
 for k in set(o)-{'schema','manifest_sha256','image_sha256'}:assert n[k]==o[k],(key,k)
 assert n['reference_flat_image_sha256']==o['image_sha256'] and n['reference_flat_manifest_sha256']==o['manifest_sha256']
 assert n['image_sha256']=='988266bbf3f846610d9bd57e67a594e19b44c16d618382ef29865d78bdcef207'
assert len(rows)==14636 and len(env['records'])==5584 and len(op['records'])==9052
for n,o in zip(env['records'],rows[:5584],strict=True):
 assert ('env:'+n['label'],n['packet_sha256'],n['native_return'],n['actual_fragment_sha256'],n['actual_fragment_bytes'])==(o['label'],o['packet_sha256'],o['native_return'],o['actual_output_sha256'],o['output_bytes'])
 assert o['output_cap']==1024 and o['workspace_bytes']==16
for n,o in zip(op['records'],rows[5584:],strict=True):
 assert ('op:'+str(n['coordinate']),n['packet_sha256'],n['native_return'],n['actual_output_sha256'],n['output_bytes'])==(o['label'],o['packet_sha256'],o['native_return'],o['actual_output_sha256'],o['output_bytes'])
 assert o['output_cap']==513 and o['workspace_bytes']==32
assert len(r['fixed_link_negative_controls'])==5 and len(r['negative_pins'])==18 and r['hosted_fallback_sentinel_calls']==[]
x=(p/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes();assert x==(prior/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
out={'status':'PASS_INDEPENDENT_COMPLETE_ACTUAL_FIXED_LINK_READBACK','actual_status':r['status'],'exact_source_tree':'345e290a6a026112e7b79db9d127027f9e2756d8','actual_raw_sha256':sha(rraw),'actual_raw_bytes':len(rraw),'actual_gzip_sha256':sha((p/'REPORT.json.gz').read_bytes()),'actual_gzip_bytes':(p/'REPORT.json.gz').stat().st_size,'actual_selected_raw_gzip_sha256':sha(x),'actual_selected_raw_gzip_exact_prior_2242':True,'prior_2242_raw_sha256':sha(oldraw),'prior_2243_historical_linked_rows_sha256':sha(rowsraw),'all_prior_2242_non_provenance_fields_exact':True,'all_14636_historical_linked_leaf_rows_exact_packet_status_extent_digest_order_and_caps':True,'actual_fixed_linked_context':env['actual_fixed_linked_context'],'actual_selected_immutable_byte_verifier':r['selected_immutable_byte_verifier'],'actual_fixed_resource_negative_controls':r['fixed_link_negative_controls'],'actual_existing_manifest_pin_refusals':len(r['negative_pins']),'actual_no_hosted_fallback':True,'actual_final_core_sha256':r['original_final_core_sha256'],'actual_final_author_sha256':r['original_final_author_sha256'],'actual_raw_has_absolute_workspace_path':b'/workspace/' in rraw,'no_matching_current_cold':True}
(P/'readback.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True,indent=2))
