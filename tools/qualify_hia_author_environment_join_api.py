"""Actual explicit native author environment join source/isolated package proof."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from unittest.mock import patch
import gzip,json,os,sys,tempfile,unittest
R,PACKAGE,MANIFEST,OUTPUT=map(lambda x:Path(x).resolve(),sys.argv[1:5]);sys.path[:0]=[str(PACKAGE),str(R)]
from hepta import hia_author_environment_join_native as native
from hepta import hia_author_environment_join_frame as frame
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools import generate_hia_selfhost as gen
os.environ['HEPTA_HIA_AUTHOR_JOIN_TEST_PIN']=str(MANIFEST)
from tests import test_hia_author_environment_join_native as tests
sha=lambda b:sha256(b).hexdigest();raw_manifest=MANIFEST.read_bytes();md=sha(raw_manifest);raw,image=native._admit(MANIFEST,md);assert raw==raw_manifest
assert Path(native.__file__).resolve().parent==PACKAGE/'hepta' and Path(frame.__file__).resolve().parent==PACKAGE/'hepta'
assert native.SOURCE.resolve()==PACKAGE/'hepta/hia_author_environment_join.hepta' and Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py' and not OUTPUT.exists()
# Test fixture source imports are explicit; every hepta module must resolve
# under the selected package. No helper selector or runtime dispatch is used.
suite=unittest.TestSuite();suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(tests.AuthorEnvironmentJoinFrameTests))
for name in ('test_exhaustive_ordered_small_opaque_domain_and_all_live_masks','test_exact_cap_empty_disjoint_reversed_and_capacity_refusals','test_malformed_duplicate_dead_edge_invalid_before_capacity','test_selected_environment_uses_actual_native_order_and_manifest_custody','test_mixed_type_order_distinct_predecessor_and_parallel_arguments','test_actual_synthetic_swap_parallel_values_and_original_type_refusal'):
    suite.addTest(tests.ActualNativeEnvironmentJoinTests(name))
r=unittest.TextTestRunner(verbosity=2).run(suite);assert r.testsRun==8 and not r.skipped and r.wasSuccessful()
ordinary,names=gen.document(compact=False);expected=gen.fold_authoring_constants(gen.compact_authoring_cfg(deepcopy(ordinary)));rendered=render_assembly(expected).encode();assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
with patch.object(gen.Builder,'_join_if_environment',side_effect=AssertionError('hosted join fallback reached selected path')):
    selected,selected_names,receipts=gen.document_native_environment_join(manifest=MANIFEST,manifest_sha256=md,compact=False)
assert ordinary==selected and names==selected_names and len(receipts)==501
raw_old=verify_program(ordinary);raw_new=verify_program(selected);assert raw_old.canonical_bytes==raw_new.canonical_bytes
actual=gen.fold_authoring_constants(gen.compact_authoring_cfg(deepcopy(selected)));assert actual==expected and render_assembly(actual).encode()==rendered
assert assemble_program(render_assembly(actual)).sha256==assemble_program(rendered).sha256
negatives=[]
def refusal(name,action):
    try:action()
    except (ValueError,TypeError,OSError) as exc:negatives.append({'name':name,'error_type':type(exc).__name__,'message':str(exc)})
    else:raise AssertionError('unexpected selected join acceptance '+name)
def invoke(path=MANIFEST,digest=md):return native.plan_author_environment_join({'x':('v0','u64')},{'x':('v1','u64')},yes_live=True,no_live=True,manifest=path,manifest_sha256=digest)
with tempfile.TemporaryDirectory() as temp:
    path=Path(temp);pin=path/'manifest.json';pin.write_bytes(raw);(path/native.IMAGE_NAME).write_bytes(image);expected_manifest=json.loads(raw)
    with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission reached executable mapping')):
        for key,val in expected_manifest.items():
            bad=path/('bad-'+key+'.json');m=dict(expected_manifest);m[key]=str(val)+'x';bad.write_text(json.dumps(m));refusal('manifest-'+key,lambda:invoke(bad,sha(bad.read_bytes())))
        refusal('wrong-manifest-digest',lambda:invoke(MANIFEST,'0'*64))
        dup=path/'duplicate.json';dup.write_text(raw.decode().replace('{','{"schema":"duplicate",',1));refusal('duplicate-manifest-field',lambda:invoke(dup,sha(dup.read_bytes())))
        badsrc=path/'bad.hepta';badsrc.write_bytes(b'wrong');
        with patch.object(native,'SOURCE',badsrc):refusal('changed-package-source',invoke)
        (path/native.IMAGE_NAME).write_bytes(image[:-1]+bytes([image[-1]^1]));refusal('changed-image',lambda:invoke(pin,md))
assert all(Path(m.__file__).resolve().is_relative_to(PACKAGE/'hepta') for n,m in sys.modules.items() if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'))
assert native._admit(MANIFEST,md)==(raw,image)
from collections import Counter
report={'schema':'hepta.hia.author-environment-join-package-proof.v1','status':'SCOPED_EXPLICIT_NATIVE_AUTHOR_ENVIRONMENT_JOIN_PACKAGE_PASS','actual_package_origin':'source' if PACKAGE==R else 'isolated-installed','source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'package_source_sha256':sha(native.SOURCE.read_bytes()),'package_api_sha256':sha(Path(native.__file__).read_bytes()),'package_frame_sha256':sha(Path(frame.__file__).read_bytes()),'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'historical_manifest_sha256':md,'native_image_sha256':sha(image),'raw_author_core_sha256':raw_new.sha256,'final_assembly_sha256':sha(rendered),'final_assembly_bytes':len(rendered),'actual_author_functions':len(selected['functions']),'actual_native_author_joins':len(receipts),'actual_native_actions':dict(Counter(str(x['action']) for x in receipts)),'targeted_methods':r.testsRun,'manifest_refusals':negatives,'hosted_join_fallback_forbidden_and_not_reached':True,'ordinary_author_exact':True,'source_package_fallback':False,'current_matching_cold':False,'runtime_authority':False,'performance_evaluated':False,'receipts':receipts}
OUTPUT.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k!='receipts'},sort_keys=True))
