"""Exact original-only live16 composition with distinct statement and residual owners, P312."""
if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,PRIOR15,PRIOR_RESIDUAL,ORACLE,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:13])
PRIOR_RESIDUAL_SHA=sys.argv[13];O=Path(sys.argv[14]).resolve() if len(sys.argv)==15 else None
assert sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
read=lambda p:json.loads(gzip.decompress(p.read_bytes()))
sys.path[:0]=[str(P),str(R)]
if O is not None:
    assert R==P
    import hepta,tools
    hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
import hepta.hia_original_author_source_statement_residual_native as new
from hepta import hia_original_author_source_native as source_owner
from hepta import hia_author_statement_action_native as action_owner
from hepta import hia_author_residual_expression_native as residual_owner
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_statement_residual_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
for k,p in [('join',JOIN),('layout',LAYOUT),('action',ACTION),('residual',RESIDUAL)]:
    pairs[k]={'manifest':str(p),'manifest_sha256':sha(p.read_bytes())}
args={}
for k,v in pairs.items():
    m=Path(v['manifest']);assert sha(m.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
assert len(pairs)==15
old=read(PRIOR15);residual_prior=read(PRIOR_RESIDUAL);oracle=read(ORACLE)
assert sha(gzip.decompress(PRIOR15.read_bytes()))=='114dc042143618db8de11d1296b8d704d2e158e181d0213d8b9e977d35cd6ac2' and sha(gzip.decompress(PRIOR_RESIDUAL.read_bytes()))==PRIOR_RESIDUAL_SHA and sha(gzip.decompress(ORACLE.read_bytes()))=='f5e642d4982098a4ff56c89637ee2614f944a8b8ee7e6e607627094a5f0df514'
calls=[];original_compile=builtins.compile
def forbidden(*a,**kw):
    calls.append('hosted original author decision');raise AssertionError(calls[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
    if flags & ast.PyCF_ONLY_AST:return forbidden()
    return original_compile(source,filename,mode,flags,*a,**kw)
# All original expression kinds selected: existing typed expression owner or residual owner.
with patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,expr=forbidden,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden),patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden):
    result=gen.document_native_original_author_source_statement_residual(**args)
assert calls==[]
raw,folded,names,tr,mr,er,jr,lr,fr,cr,layout,native,branch,action,residual=result
legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
assert json.loads(pack(legacy))==old['actual_legacy_seven'] and json.loads(pack(layout))==old['actual_layout_receipt'] and json.loads(pack(native))==old['actual_parser_canonical_receipt'] and json.loads(pack(branch))==old['actual_branch_receipt']
assert json.loads(pack(action))==old['actual_statement_action_receipt']
assert json.loads(pack(residual))==residual_prior['actual_residual_receipt']
assert layout['native_calls']==19924 and branch['native_branch_arm_calls']==1360 and er['actual_events']==4068
assert action['native_statement_visits']==2700 and action['native_while_resume_visits']==68 and action['native_direct_totality_queries']==70
assert residual['native_totality_queries']==262 and len(tr['selected_builder_expression_queries'])==332
# Query ownership separate and complete. Each owner independent order, global exact original interleaving.
origq=oracle['actual_global_totality_queries']
statement_q=[(v['node'],v['expression_total']) for v in origq if v['classifier_direct_statement_query']]
other_q=[(v['node'],v['expression_total']) for v in origq if not v['classifier_direct_statement_query']]
actual_statement_q=[(id,bool(flag)) for a in action['records'] for id,flag in a['native_queries']]
actual_other_q=[(a['totality_node'],bool(a['query_flag'])) for a in residual['events'] if a['action'] in (3,4)]
assert len(statement_q)==70 and len(other_q)==262 and actual_statement_q==statement_q and actual_other_q==other_q
assert tr['selected_builder_expression_queries']==[{'node':v['node'],'expression_total':v['expression_total']} for v in origq]
original_raw,original_names=gen.document(compact=False);assert original_raw==raw and names==original_names and gen.document()[0]==folded
assert verify_program(raw).sha256==old['original_raw_core_sha256'] and verify_program(folded).sha256==old['original_final_core_sha256'] and sha(render_assembly(folded).encode())==old['original_final_author_sha256']
negative=[]
with patch.object(source_owner._Native,'__enter__',forbidden),patch.object(action_owner.AuthorStatementActionImage,'__enter__',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'__enter__',forbidden):
    for k in pairs:
        try:gen.document_native_original_author_source_statement_residual(**{**args,k+'_manifest_sha256':'0'*64})
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
assert calls==[] and len(negative)==15
allow_overlay={'hepta.hia_original_author_source_statement_residual_native','hepta.hia_author_statement_action_native','hepta.hia_author_statement_action_frame','hepta.hia_original_author_header_table','hepta.hia_author_residual_expression_native','hepta.hia_original_author_source_native','hepta.hia_original_author_ast_relay'}
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        path=Path(m.__file__).resolve()
        assert path.is_relative_to(P/'hepta') or (O is not None and n in allow_overlay and path.is_relative_to(O/'hepta')),n
report={'status':'PASS_NATIVE_ORIGINAL_AUTHOR_SOURCE_STATEMENT_RESIDUAL_LIVE_COMPOSITION','actual_legacy_seven':legacy,'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':action,'actual_residual_receipt':residual,'prior_statement_raw_sha256':sha(gzip.decompress(PRIOR15.read_bytes())),'prior_residual_raw_sha256':PRIOR_RESIDUAL_SHA,'actual_original_query_ownership':{'statement_count':len(actual_statement_q),'residual_count':len(actual_other_q),'global_count':len(origq),'global_legacy_order_exact':True},'all_previous14_exact':True,'both_independent15_owner_receipts_exact':True,'hosted_fallback_sentinel_calls':calls,'negative_pins':negative,'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'default_changed':False,'matching_current_cold':False}
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':sys.version,'overlay_only':O is not None,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n')
print('PASS',sha(b),'statement',action['native_statement_visits'],'resume',action['native_while_resume_visits'],'statement queries',len(actual_statement_q),'residual queries',len(actual_other_q),'residual visits',residual['native_visits'])
