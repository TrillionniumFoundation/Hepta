"""Independent exact actual live author + final renderer raw proof readback."""
from pathlib import Path
import json,gzip,hashlib
P=Path(__file__).resolve().parent;ROOT=P.parent
p=P/'actual-overlay312';prior=ROOT/'hia-wave41-fixed-linked-author-source-prep/actual-overlay312';w42=ROOT/'hia-wave42-final-native-assembly-renderer';w37=ROOT/'hia-wave37-native-recomposed-core-downstream-proof'
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress((p/'REPORT.json.gz').read_bytes());old=gzip.decompress((prior/'REPORT.json.gz').read_bytes())
assert sha(raw)=='3b13e5a048a83bd7ecc39349ede783d2a2ede4b3a03cdbcf11cd77501f875ee9' and sha(old)=='415ca962acb8e4ca04643a5cfdca81b9c2c8ab71d98a25416596952620d879ba'
n=json.loads(raw);o=json.loads(old)
assert n['status']=='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_FIXED_LINK_FINAL_NATIVE_RENDERER' and n['prior_2250_full_fixed_link_receipt_exact'] is True
assert set(n)-set(o)=={'prior_2250_full_fixed_link_receipt_exact','actual_selected_final_renderer_receipt'} and not set(o)-set(n)
assert all(n[k]==o[k] for k in o if k!='status')
receipt=n['actual_selected_final_renderer_receipt'];assert receipt['actual_selected_folded_core_not_frozen_input'] is True
prior_renderer_raw=(w42/'REPORT.json').read_bytes();assert sha(prior_renderer_raw)=='3d65ff3fac574569c60c5cef830507b9796eba555367c1d3b92b22cf11ee592c'
pr=json.loads(prior_renderer_raw)
keys=('pinned_renderer','actual_loaded_image_bytes','actual_loaded_image_before_after_exact','actual_input_core_bytes','actual_input_core_sha256','actual_output_assembly_bytes','actual_output_assembly_sha256','two_actual_renders_byte_exact','original_full_verifier_before_and_after','original_assembly_parser_roundtrip_exact','host_renderer_sentinel_calls','native_format_refusals','default_changed','new_current_cold','runtime_execution','whole_native_delivery')
assert all(receipt[k]==pr[k] for k in keys)
assert receipt['host_renderer_sentinel_calls']==0 and len(receipt['native_format_refusals'])==6 and receipt['independent_host_assembly_exact'] is True
core=(p/'ACTUAL-FINAL-CORE.json.gz').read_bytes();author=(p/'ACTUAL-FINAL-AUTHOR.hepta.gz').read_bytes();selected=(p/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
assert core==(w37/'FINAL-CORE.json.gz').read_bytes() and author==(w42/'ACTUAL-FINAL-AUTHOR.hepta.gz').read_bytes()==(w37/'FINAL-AUTHOR.hepta.gz').read_bytes() and selected==(prior/'ACTUAL-SELECTED-RAW-CORE.json.gz').read_bytes()
assert sha(gzip.decompress(core))==receipt['actual_input_core_sha256'] and sha(gzip.decompress(author))==receipt['actual_output_assembly_sha256']
assert len(n['negative_pins'])==18 and len(n['fixed_link_negative_controls'])==5 and n['hosted_fallback_sentinel_calls']==[]
summary={'status':'PASS_INDEPENDENT_COMPLETE_FIXED_LINK_FINAL_NATIVE_RENDERER_READBACK','actual_raw_sha256':sha(raw),'actual_raw_bytes':len(raw),'actual_gzip_sha256':sha((p/'REPORT.json.gz').read_bytes()),'actual_gzip_bytes':(p/'REPORT.json.gz').stat().st_size,'prior_2250_raw_sha256':sha(old),'prior_2250_all_raw_fields_exact_except_new_status_and_added_receipt':True,'prior_2249_report_sha256':sha(prior_renderer_raw),'prior_2249_exact_renderer_receipt_fields':list(keys),'actual_selected_raw_gzip_sha256':sha(selected),'actual_selected_raw_gzip_exact_prior_2250':True,'actual_final_core_gzip_sha256':sha(core),'actual_final_core_gzip_exact_prior_2229':True,'actual_final_author_gzip_sha256':sha(author),'actual_final_author_gzip_exact_prior_2249_and_2229':True,'actual_selected_final_renderer_receipt':receipt,'actual_manifest_pin_refusals':18,'actual_fixed_resource_pin_refusals':5,'actual_original_selected_verifier':n['selected_immutable_byte_verifier'],'actual_prior_owner_receipts_unchanged':True,'actual_report_has_absolute_workspace_path':b'/workspace/' in raw,'no_current_cold_or_installed_or_default_claim':True}
(P/'readback.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps(summary,sort_keys=True,indent=2))
