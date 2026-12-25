"""Actual explicit developer seven-owner source/installed author proof."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
R,PACKAGE,SELECTIONS,EXPRESSION,JOIN,PRIOR,OUTPUT=map(lambda p:Path(p).resolve(),sys.argv[1:8])
sys.path[:0]=[str(PACKAGE),str(R)]
from hepta import hia_author_expression_plan_native as expr
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
from tests import test_hia_author_seven_owner_api as tests
sha=lambda b:hashlib.sha256(b).hexdigest()
normalize=lambda a:json.loads(json.dumps(a))
prior_raw=gzip.decompress(PRIOR.read_bytes())
assert sha(prior_raw)=='5ad8ee4563fbb4b1ba42081171f6aceb8a98d01a8053b19ba4843b1a9e4fe0a1'
prior=json.loads(prior_raw)
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py'
assert not OUTPUT.exists()
pins={k:SELECTIONS/k/'manifest.json' for k in ('totality','memo','liveness','forward','fold')}
pins.update(expression=EXPRESSION,join=JOIN)
args={k+'_manifest':p for k,p in pins.items()}
args.update({k+'_manifest_sha256':sha(p.read_bytes()) for k,p in pins.items()})
assert {k:sha(p.read_bytes()) for k,p in pins.items()}==prior['manifest_sha256']
suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.SevenOwnerAuthorAPITests)
result=unittest.TextTestRunner(verbosity=2).run(suite)
assert result.wasSuccessful() and result.testsRun==3 and not result.skipped
raw,names=gen.document(compact=False)
default=gen.fold_authoring_constants(gen.compact_authoring_cfg(deepcopy(raw)))
raw_check=verify_program(raw)
original_expr=gen.Builder.expr
def forbid(*a,**k):raise AssertionError('selected hosted author decision forbidden')
def only_original_control(self,e):
    if isinstance(e,expr.SELECTED_AST):raise AssertionError('selected hosted opcode/cast expression forbidden')
    return original_expr(self,e)
with patch.multiple(gen.Builder,expr=only_original_control,total_scalar_expression=forbid,op=forbid,c=forbid,_join_if_environment=forbid),patch.multiple(gen,total_scalar_functions=forbid,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
    actual_raw,actual,actual_names,tr,mr,er,jr,lr,fr,cr=gen.document_native_seven_owner(**args)
assert actual_raw==raw and actual==default and actual_names==names
assert verify_program(actual_raw).canonical_bytes==raw_check.canonical_bytes
receipts={'totality_receipt':tr,'memo_receipt':mr,'expression_receipt':er,'join_receipts':jr,'liveness_receipts':lr,'forward_receipt':fr,'fold_receipt':cr}
assert all(normalize(v)==prior[k] for k,v in receipts.items())
rendered=render_assembly(actual).encode()
assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes()==render_assembly(default).encode()
assert sha(rendered)==prior['actual_final_assembly_sha256'] and len(rendered)==prior['actual_final_assembly_bytes']
assert assemble_program(rendered.decode()).sha256==verify_program(actual).sha256==prior['actual_final_core_sha256']
assert raw_check.sha256==prior['actual_raw_core_sha256']
negatives=[]
with patch.object(gen,'source_program',side_effect=AssertionError('bad manifest reached authoring')):
    for k in pins:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:gen.document_native_seven_owner(**bad)
        except (ValueError,TypeError,OSError) as e:negatives.append({'pin':k,'error_type':type(e).__name__,'message':str(e)})
        else:raise AssertionError('invalid selected digest admitted '+k)
assert negatives==prior['refusals'] and all(sha(p.read_bytes())==args[k+'_manifest_sha256'] for k,p in pins.items())
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        assert Path(m.__file__).resolve().is_relative_to(PACKAGE/'hepta'),n
assert gen.document(compact=False)==(raw,names)
report={'schema':'hepta.hia.author-seven-owner-package-proof.v1','status':'SCOPED_EXPLICIT_SEVEN_OWNER_AUTHOR_API_PASS',
    'actual_package_origin':'source' if R==PACKAGE else 'isolated-installed',
    'source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),
    'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'prior_2063_raw_sha256':sha(prior_raw),
    'manifest_sha256':{k:sha(p.read_bytes()) for k,p in pins.items()},
    'actual_functions':len(actual['functions']),'actual_raw_core_sha256':raw_check.sha256,
    'actual_final_core_sha256':verify_program(actual).sha256,
    'actual_final_assembly_sha256':sha(rendered),'actual_final_assembly_bytes':len(rendered),
    **receipts,'refusals':negatives,'targeted_methods':result.testsRun,
    'all_seven_receipts_exact_prior_2063':True,'original_raw_and_final_exact':True,
    'hosted_selected_decisions_forbidden_not_reached':True,'default_changed':False,
    'source_package_fallback':False,'matching_current_cold':False,'runtime_effect_execution':False,'performance_evaluated':False}
OUTPUT.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0))
print(json.dumps({k:v for k,v in report.items() if k not in receipts},sort_keys=True))
