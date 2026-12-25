"""Explicit original-source fourteen-owner live proof (legacy P312 only)."""
if not __debug__:raise SystemExit('qualification requires assertions')
import argparse,ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
H=lambda b:hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise AssertionError(msg)
def norm(v):return json.loads(json.dumps(v,sort_keys=True))
def load(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
    p=argparse.ArgumentParser()
    for k in ('root','package','map5','map6','join','layout','prior13','prior-eight-branch','capture','output'):
        p.add_argument('--'+k,type=lambda v:Path(v).resolve(),required=True)
    p.add_argument('--overlay',type=lambda v:Path(v).resolve())
    p.add_argument('--prior-overlay',type=lambda v:Path(v).resolve())
    a=p.parse_args()
    need(sys.version_info[:3]==(3,12,16),'exact frozen legacy CPython3.12.16')
    sys.path[:0]=[str(a.package),str(a.root)]
    if a.overlay:
        import hepta,tools
        roots=[a.overlay]+([a.prior_overlay] if a.prior_overlay else [])
        hepta.__path__[:0]=[str(r/'hepta') for r in roots];tools.__path__=[*[str(r/'tools') for r in roots],*tools.__path__]
    from hepta import hia_original_author_source_native as source_owner
    from hepta import hia_original_author_source_layout_native as compose
    from hepta.hia_author_expression_plan_native import SELECTED_AST
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    from hepta.hia_program import verify_program
    from tools import generate_hia_selfhost as gen
    need(Path(compose.__file__).resolve()==((a.overlay or a.package)/'hepta/hia_original_author_source_layout_native.py').resolve(),'exact composed module origin')
    need(Path(gen.__file__).resolve()==((a.overlay or a.root)/'tools/generate_hia_selfhost.py').resolve(),'exact generator origin')
    map5=json.loads(a.map5.read_bytes());map6=json.loads(a.map6.read_bytes())['selections']
    pairs={**map5,**map6, 'join':{'manifest':str(a.join),'manifest_sha256':H(a.join.read_bytes())},'layout':{'manifest':str(a.layout),'manifest_sha256':H(a.layout.read_bytes())}}
    need(len(pairs)==13,'exact thirteen existing native selections; branch reuses layout')
    args={}
    for k,v in pairs.items():
        m=Path(v['manifest']);need(H(m.read_bytes())==v['manifest_sha256'],'exact selected manifest')
        args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
    prior13raw=gzip.decompress(a.prior13.read_bytes())
    need(H(prior13raw)=='f069bd2b5f7bce1ee99d154c8c96e1cbdc38f5d4de1238900971fb13de68a93d','exact actual prior original-source thirteen report')
    prior13=json.loads(prior13raw)
    prior_branch_raw=gzip.decompress(a.prior_eight_branch.read_bytes());prior_branch=json.loads(prior_branch_raw)
    need(prior_branch['status']=='PASS_EXPLICIT_NATIVE_INLINE_BRANCH_AUTHOR' and prior_branch['capture_raw_sha256']=='6db4b304ab8966ebdd60b2d8af2cca2bffc297be1e1c989ef4e532be9725877f','actual qualified prior eight+branch receipt')
    capture_raw=gzip.decompress(a.capture.read_bytes());need(H(capture_raw)==prior_branch['capture_raw_sha256'],'exact independent branch frame capture')
    captured=json.loads(capture_raw)
    hosted=[];original_compile=builtins.compile;original_expr=gen.Builder.expr
    def forbidden(*a,**kw):
        hosted.append('forbidden selected hosted author owner');raise AssertionError(hosted[-1])
    def compile_guard(source,filename,mode,flags=0,*a,**kw):
        if flags & ast.PyCF_ONLY_AST:return forbidden()
        return original_compile(source,filename,mode,flags,*a,**kw)
    def original_control(self,e):
        if isinstance(e,SELECTED_AST):return forbidden()
        return original_expr(self,e)
    def selected(run,branch):
        methods={'expr':original_control,'total_scalar_expression':forbidden,'op':forbidden,'c':forbidden,
                 '_join_if_environment':forbidden,'value':forbidden,'param':forbidden,'fresh':forbidden,'jump':forbidden}
        if branch:methods['branch_term']=forbidden
        with patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,**methods),patch.multiple(gen,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden):
            return run(**args)
    old=selected(gen.document_native_original_author_source_layout,False)
    from hepta import hia_original_author_header_table as table
    original_project=table.project;actual_tables=[]
    def record_project(*a,**kw):
        result=original_project(*a,**kw);actual_tables.append(result);return result
    with patch.object(gen,'_source_function_names',forbidden),patch.object(table,'project',record_project):
        new=selected(gen.document_native_original_author_source_layout_branch_edges,True)
    need(len(actual_tables)==1 and actual_tables[0][0]==new[2] and len(actual_tables[0][2])==126,'actual selected 14 native header table call')
    need(not hosted,'no prohibited host fallback')
    need(len(old)==12 and len(new)==13 and new[:12]==old,'old thirteen full composition exact before additional branch receipt')
    raw,folded,names,tr,mr,er,jr,lr,fr,cr,lay,receipt,branch=new
    legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
    need(norm(legacy)==prior13['actual_legacy_seven'] and norm(lay)==prior13['actual_layout_receipt'] and norm(receipt)==prior13['actual_parser_canonical_receipt'],'all old13 receipt fields exact original actual')
    need(all(norm(v)==prior_branch[k] for k,v in legacy.items()) and norm(lay)==prior_branch['layout_receipt'],'actual prior eight+branch old layout/seven receipts exact')
    need(norm(branch)==prior_branch['branch_receipt'],'actual prior eight+branch arm receipt exact')
    need(lay['native_calls']==19924 and lay['counts']['jump']==693 and branch['native_branch_arm_calls']==1360 and branch['native_total_layout_and_branch_calls']==21284,'actual old/branch totals')
    expected=sorted(captured,key=lambda r:(r['outer_pair_index'],0 if r['side']=='then' else 1))
    need(len(expected)==len(branch['events'])==1360,'exact captured arm count')
    for ref,event in zip(expected,branch['events'],strict=True):
        for k in ('function','source_block','condition','side','target','frame_sha256','result_sha256'):
            need(event[k]==ref['expected_sha256' if k=='result_sha256' else k],('original arm frame/result order',k))
        state=ref['post_pair_state'];need(event['next_before']==event['next_after']==state['serial']+1 and event['block_count_before']==event['block_count_after']==state['block_count'],'unchanged exact original branch state')
    original,original_names=gen.document(compact=False)
    need(original==raw and original_names==names and gen.document()[0]==folded,'ordinary original exact raw/final')
    rendered=render_assembly(folded).encode();checked=verify_program(raw);final=verify_program(folded)
    need(checked.sha256==prior13['original_raw_core_sha256'] and final.sha256==prior13['original_final_core_sha256'] and H(rendered)==prior13['original_final_author_sha256'] and assemble_program(rendered.decode()).sha256==final.sha256,'all previous raw/final/assembly hashes exact')
    neg=[]
    with patch.object(source_owner._Native,'__enter__',forbidden):
        for k in pairs:
            try:gen.document_native_original_author_source_layout_branch_edges(**{**args,k+'_manifest_sha256':'0'*64})
            except (ValueError,TypeError,OSError) as e:neg.append({'pin':k,'error':type(e).__name__})
            else:raise AssertionError('invalid manifest admitted')
    need(neg==prior13['negative_pins'] and len(neg)==13 and not hosted,'exact original thirteen negative pins before native mapping')
    if a.overlay is None:
        for n,m in sys.modules.items():
            if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
                need(Path(m.__file__).resolve().is_relative_to(a.package/'hepta'),('package origin',n))
    report={'status':'PASS_DISTINCT_NATIVE_ORIGINAL_SOURCE_LAYOUT_BRANCH_COMPOSITION','actual_parser_canonical_receipt':receipt,'actual_layout_receipt':lay,
      'actual_legacy_seven':legacy,'actual_branch_receipt':branch,'negative_pins':neg,'hosted_fallback_sentinel_calls':hosted,
      'original_raw_core_sha256':checked.sha256,'original_final_core_sha256':final.sha256,'original_final_author_sha256':H(rendered),
      'prior13_raw_sha256':H(prior13raw),'prior_eight_branch_raw_sha256':H(prior_branch_raw),'capture_raw_sha256':H(capture_raw),
      'all_old13_exact':True,'all_prior_eight_branch_exact':True,'actual_branch_calls':1360,'actual_layout_calls':19924,'actual_total_layout_calls':21284,
      'default_changed':False,'matching_current_cold':False,'generated_program_execution':False,'condition_or_polarity_decided_by_native':False}
    a.output.mkdir();b=json.dumps(report,sort_keys=True,separators=(',',':')).encode();(a.output/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0))
    summary={k:v for k,v in report.items() if k not in ('actual_parser_canonical_receipt','actual_layout_receipt','actual_legacy_seven','actual_branch_receipt')}
    (a.output/'NATIVE-HEADER-TABLE.json').write_text(json.dumps({'status':'ACTUAL_SELECTED_14_NATIVE_HEADER_PROJECTION','native_table_rows':actual_tables[0][2],'actual_count':len(actual_tables[0][2]),'native_header_host_name_fallback_calls':0,'actual_full_exact_receipt_raw_sha256':H(b),'default_changed':False},sort_keys=True,indent=2)+'\n')
    summary['raw_sha256']=H(b);(a.output/'SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':main()
