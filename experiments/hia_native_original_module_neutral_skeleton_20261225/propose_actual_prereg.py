"""Prepare proposed actual bindings only after reviewed historical build; no native run."""
import hashlib,json,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
W=Path(__file__).resolve().parent
ROOT=W.parent
LOWER,BUILD,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:4])
assert not OUT.exists() and OUT.name=='PROPOSED-ACTUAL-PREREG.json'
l=json.loads((LOWER/'LOWERING.json').read_bytes());bpath=BUILD/'BUILD.json';br=json.loads(bpath.read_bytes())
src=LOWER/'topology.hepta';im=BUILD/'first.image.bin'
assert l['status']=='ACTUAL_HOSTED_LOWERING_IN_ORIGINAL_STATIC_CAPS' and l['source_sha256']==br['source_sha256']==H(src.read_bytes())
assert br['status']=='PASS_TWO_ORIGINAL_HISTORICAL_B3_DEVELOPMENT_BUILDS' and br['actual_matching_historical_admission'] is True and br['new_source_absent_historical_cold'] is True and br['development_only'] is True and br['matching_current_cold'] is False and br['historical_source_manifest_members']==5418
assert br['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and br['historical_cold_sha256']=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
assert im.read_bytes()==(BUILD/'repeat.image.bin').read_bytes() and H(im.read_bytes())==br['actual_image_sha256'] and br['actual_image_bytes']==len(im.read_bytes())
r=Path('/tmp/hia-wave57-extracted/hia_core-0.3.0');s=H((r/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes());assert s=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
runner=W/'qualify_stage_c.reviewed.py';dsl=W/'topology.source.dsl';skel=W/'EXPECTED-SKELETONS-REFERENCE-ONLY.json';sel=ROOT/'hia-wave24-original-author-package-prep/selection-map.json';w56=ROOT/'hia-wave56-native-expression-neutral-tape-prep'
p={'status':'PROPOSED_STAGE_C_ACTUAL_NOT_STARTED_REQUIRES_PARENT_CLEARANCE','historical_B3_sha256':br['historical_B3_sha256'],'historical_cold_sha256':br['historical_cold_sha256'],'matching_current_cold':False,'dsl_sha256':H(dsl.read_bytes()),'runner_sha256':H(runner.read_bytes()),'source_root':str(r),'source_support_sha256':s,'detached_expected_skeletons':str(skel),'detached_expected_skeletons_sha256':H(skel.read_bytes()),'actual_native_source':str(src),'actual_native_source_sha256':H(src.read_bytes()),'actual_native_image':str(im),'actual_native_image_sha256':H(im.read_bytes()),'actual_two_build_receipt':str(bpath),'actual_two_build_receipt_sha256':H(bpath.read_bytes()),'historical_root_native_source':str(w56/'expression-tape.hepta'),'historical_root_native_image':str(w56/'built/first.image.bin'),'original_selection_map':str(sel),'original_selection_map_sha256':H(sel.read_bytes()),'prior_actual_common_report':str(ROOT/'hia-wave57-residual-plan-compatibility-joint/module-proof-prep/actual-source-first/ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz'),'prior_actual_root_report':str(w56/'actual-first/REPORT.json.gz')}
assert all(Path(p[k]).is_file()for k in ('historical_root_native_source','historical_root_native_image','prior_actual_common_report','prior_actual_root_report'))
OUT.write_text(json.dumps(p,sort_keys=True,indent=2)+'\n');print(H(OUT.read_bytes()))
