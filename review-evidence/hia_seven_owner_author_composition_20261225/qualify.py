"""Standalone actual seven-owner composition proof on immutable wave18 source."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import ast, gzip, hashlib, json, os, sys
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
R,STAGE,SELECTIONS,EXPRESSION,JOIN,PRIOR5,PRIOR6,PRIORJOIN,PRIORLIVE=map(lambda p:Path(p).resolve(),sys.argv[1:10])
sys.path[:0]=[str(R),str(STAGE)]
from tools import generate_hia_selfhost as gen
from hepta import hia_author_expression_plan_native as expr
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program import verify_program
from seven_owner_author import document_native_seven_owner
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(path,expected):
    raw=gzip.decompress(path.read_bytes());assert sha(raw)==expected,(path,sha(raw));return json.loads(raw)
normalize=lambda a:json.loads(json.dumps(a))
prior5=load(PRIOR5,'ef38037d16e4e855ac12891e02a41446d8f27a244702adf85126ffd60b13ada8')
prior6=load(PRIOR6,'d9c4255503e8b66b0003981de984ffefd9807acc2bf8dae2ff889a73c4b8d72b')
pj=load(PRIORJOIN,'62bce7159bc33549c66e37249819eed870d9d1188f7b659cd718cb68e26b8a08')
pl=load(PRIORLIVE,'c2e28bd244762aee4fe1b048c4e7571c90dcdb879f078d7ed1500a42a28e2f0b')
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py'
support=(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
assert sha(support)=='e3bd81493f85968d4faa53db260ff6f2f5c261efc04636ad32c28169b217499a'
assert sha(Path(gen.__file__).read_bytes())=='6e4ac298ff10dcef1be2302f3982678a0e98ffb8a0b8b914a523c551611e0510'
pins={k:SELECTIONS/k/'manifest.json' for k in ('totality','memo','liveness','forward','fold')}
pins.update(expression=EXPRESSION,join=JOIN)
args={k+'_manifest':p for k,p in pins.items()};args.update({k+'_manifest_sha256':sha(p.read_bytes()) for k,p in pins.items()})
raw,names=gen.document(compact=False)
default=gen.fold_authoring_constants(gen.compact_authoring_cfg(deepcopy(raw)))
raw_check=verify_program(raw)
original_expr=gen.Builder.expr
def forbid(*a,**k):raise AssertionError('selected hosted author decision forbidden')
def only_original_control(self,e):
    if isinstance(e,expr.SELECTED_AST):raise AssertionError('selected hosted opcode/cast expression forbidden')
    return original_expr(self,e)
with patch.multiple(gen.Builder,expr=only_original_control,total_scalar_expression=forbid,op=forbid,c=forbid,_join_if_environment=forbid),patch.multiple(gen,total_scalar_functions=forbid,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
    actual_raw,actual,actual_names,tr,mr,er,jr,lr,fr,cr=document_native_seven_owner(**args)
assert actual_raw==raw and actual==default and actual_names==names
assert verify_program(actual_raw).canonical_bytes==raw_check.canonical_bytes
assert normalize(tr)==prior5['totality_receipt'] and normalize(mr)==prior5['memo_receipt']
assert normalize(er)==prior6['expression_receipt'] and normalize(jr)==pj['receipts']
assert normalize(lr)==pl['selected_author_receipts']
assert normalize(fr)==prior5['forward_receipt'] and normalize(cr)==prior5['native_fold_receipt']
rendered=render_assembly(actual).encode()
assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes()==render_assembly(default).encode()
assert sha(rendered)==pj['final_assembly_sha256'] and len(rendered)==pj['final_assembly_bytes']
assert assemble_program(rendered.decode()).sha256==verify_program(actual).sha256
negatives=[]
with patch.object(gen,'source_program',side_effect=AssertionError('bad manifest reached authoring')):
    for k in pins:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:document_native_seven_owner(**bad)
        except (ValueError,TypeError,OSError) as e:negatives.append({'pin':k,'error_type':type(e).__name__,'message':str(e)})
        else:raise AssertionError('invalid selected digest admitted '+k)
assert len(negatives)==7 and all(sha(p.read_bytes())==args[k+'_manifest_sha256'] for k,p in pins.items())
assert all(Path(m.__file__).resolve().is_relative_to(R/'hepta') for n,m in sys.modules.items() if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'))
assert gen.document(compact=False)==(raw,names)
report={'status':'SCOPED_EXPLICIT_SEVEN_OWNER_AUTHOR_EXPERIMENT_PASS','source_tree':'5c29bacbb19c2fda4d37f92eeec6302691efc20e','source_support_sha256':sha(support),'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'experiment_sha256':sha((STAGE/'seven_owner_author.py').read_bytes()),'manifest_sha256':{k:sha(p.read_bytes()) for k,p in pins.items()},'actual_functions':len(actual['functions']),'actual_raw_core_sha256':raw_check.sha256,'actual_final_core_sha256':verify_program(actual).sha256,'actual_final_assembly_sha256':sha(rendered),'actual_final_assembly_bytes':len(rendered),'totality_receipt':tr,'memo_receipt':mr,'expression_receipt':er,'join_receipts':jr,'liveness_receipts':lr,'forward_receipt':fr,'fold_receipt':cr,'refusals':negatives,'all_seven_receipts_exact_prior_independent_scope':True,'original_raw_and_final_exact':True,'hosted_selected_decisions_forbidden_not_reached':True,'default_changed':False,'matching_current_cold':False,'runtime_effect_execution':False,'performance_evaluated':False}
out=STAGE/'actual-report.json.gz';assert not out.exists();out.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0))
print(json.dumps({k:v for k,v in report.items() if 'receipt' not in k},sort_keys=True))
