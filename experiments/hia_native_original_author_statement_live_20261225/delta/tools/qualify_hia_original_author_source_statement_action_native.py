"""Exact original-only live 15-owner native statement action proof, P312."""
if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,PRIOR14,LEAF,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:11]);O=Path(sys.argv[11]).resolve() if len(sys.argv)==12 else None
assert sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
read=lambda p:json.loads(gzip.decompress(p.read_bytes()))
sys.path[:0]=[str(P),str(R)]
if O is not None:
    assert R==P
    import hepta,tools
    hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
import hepta.hia_original_author_source_statement_action_native as new
from hepta import hia_original_author_source_native as source_owner
from hepta import hia_author_statement_action_native as action_owner
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_author_expression_plan_native import SELECTED_AST
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_statement_action_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
pairs.update(join={'manifest':str(JOIN),'manifest_sha256':sha(JOIN.read_bytes())},layout={'manifest':str(LAYOUT),'manifest_sha256':sha(LAYOUT.read_bytes())},action={'manifest':str(ACTION),'manifest_sha256':sha(ACTION.read_bytes())})
args={}
for k,v in pairs.items():
    m=Path(v['manifest']);assert sha(m.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
assert len(pairs)==14
old=read(PRIOR14);leaf=read(LEAF);assert sha(gzip.decompress(PRIOR14.read_bytes()))=='7debf2c71f45adbb698188cb0302b927be7aae547ec30abed155696389dc67cd' and sha(gzip.decompress(LEAF.read_bytes()))=='5f7e0d74d5b904ee981045a38bfe29ee4d6bfe1e24a37dacd41fcae3c9d2df98'
calls=[];original_compile=builtins.compile;original_expr=gen.Builder.expr
def forbidden(*a,**kw):
    calls.append('hosted original author decision');raise AssertionError(calls[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
    if flags & ast.PyCF_ONLY_AST:return forbidden()
    return original_compile(source,filename,mode,flags,*a,**kw)
def control(self,e):
    if isinstance(e,SELECTED_AST):return forbidden()
    return original_expr(self,e)
with patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,expr=control,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden),patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden):
    result=gen.document_native_original_author_source_statement_action(**args)
assert calls==[]
raw,folded,names,tr,mr,er,jr,lr,fr,cr,layout,native,branch,act=result
legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
assert json.loads(pack(legacy))==old['actual_legacy_seven'] and json.loads(pack(layout))==old['actual_layout_receipt'] and json.loads(pack(native))==old['actual_parser_canonical_receipt'] and json.loads(pack(branch))==old['actual_branch_receipt']
assert layout['native_calls']==19924 and branch['native_branch_arm_calls']==1360
assert len(tr['selected_builder_expression_queries'])==332 and act['native_statement_visits']==2700 and act['native_while_resume_visits']==68 and act['native_direct_totality_queries']==70
from hepta.hia_author_statement_action_frame import receipt
original=[];resume={}
for x in leaf['actual_records']:
    tag,f,i=x['label'].split(':')
    if tag=='original':original.append((f,x))
    else:resume[(f,x['actual']['statement'])]=x
live=[x for x in act['records'] if x['mode']==1];continuations=[x for x in act['records'] if x['mode']==2]
assert len(live)==len(original)==2700 and len(continuations)==len(resume)==68
for a,(f,b) in zip(live,original,strict=True):
    assert a['function']==f and a['statement']==b['actual']['statement']
    for k in ('packet_sha256','actual_output_hex','actual_output_sha256','packet_parts','workspace_sha256','input_and_guards_unchanged'):assert a[k]==b[k],(a['function'],a['statement'],k)
for a in continuations:
    b=resume.pop((a['function'],a['statement']))
    for k in ('packet_sha256','actual_output_hex','actual_output_sha256','packet_parts','workspace_sha256','input_and_guards_unchanged'):assert a[k]==b[k],(a['function'],a['statement'],k)
assert not resume
for k,v in act['actual_packet_parts_hex_by_sha256'].items():assert v==leaf['actual_packet_parts_hex_by_sha256'][k]
# Independent ordinary source author replay after original host owner sentinels restored.
original_raw,original_names=gen.document(compact=False);assert original_raw==raw and names==original_names and gen.document()[0]==folded
assert verify_program(raw).sha256==old['original_raw_core_sha256'] and verify_program(folded).sha256==old['original_final_core_sha256'] and sha(render_assembly(folded).encode())==old['original_final_author_sha256']
negative=[]
with patch.object(source_owner._Native,'__enter__',forbidden),patch.object(action_owner.AuthorStatementActionImage,'__enter__',forbidden):
    for k in pairs:
        try:gen.document_native_original_author_source_statement_action(**{**args,k+'_manifest_sha256':'0'*64})
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
assert calls==[] and len(negative)==14
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        path=Path(m.__file__).resolve()
        assert path.is_relative_to(P/'hepta') or (O is not None and n in ('hepta.hia_original_author_source_statement_action_native','hepta.hia_author_statement_action_native','hepta.hia_author_statement_action_frame','hepta.hia_original_author_header_table') and path.is_relative_to(O/'hepta')),n
report={'status':'PASS_NATIVE_ORIGINAL_AUTHOR_SOURCE_STATEMENT_LIVE_COMPOSITION','actual_legacy_seven':legacy,'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':act,'actual_source_leaf_raw_sha256':sha(gzip.decompress(LEAF.read_bytes())),'all_previous14_exact':True,'native_original_action_raw_exact':True,'hosted_fallback_sentinel_calls':calls,'negative_pins':negative,'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'default_changed':False,'matching_current_cold':False}
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':sys.version,'overlay_only':O is not None,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n');print('PASS',sha(b),'layout',layout['native_calls'],'branch',branch['native_branch_arm_calls'],'statement',act['native_statement_visits'],'resume',act['native_while_resume_visits'],'direct totality',act['native_direct_totality_queries'])
