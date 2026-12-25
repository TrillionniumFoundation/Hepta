"""Source/installed explicit branch-vector author proof against exact Wave21 and #2176."""
if not __debug__:raise SystemExit('qualification requires assertions')
import argparse,gzip,hashlib,json,sys
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
H=lambda b:hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
def normal(x):return json.loads(json.dumps(x))
def main():
    p=argparse.ArgumentParser()
    for k in ('root','package','selections','expression','join','layout','prior-eight','capture','output'):
        p.add_argument('--'+k,type=lambda v:Path(v).resolve(),required=True)
    p.add_argument('--overlay',type=lambda v:Path(v).resolve())
    a=p.parse_args();sys.path[:0]=[str(a.package),str(a.root)]
    if a.overlay:
        import hepta,tools
        hepta.__path__.insert(0,str(a.overlay/'hepta'));tools.__path__=[str(a.overlay/'tools'),*tools.__path__]
    from tools import generate_hia_selfhost as gen
    from hepta import hia_author_expression_plan_native as expr
    from hepta import hia_author_layout_native as native
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    prior_raw=gzip.decompress(a.prior_eight.read_bytes());capture_raw=gzip.decompress(a.capture.read_bytes())
    need(H(prior_raw)=='8acbcd8d32d4d3a75ad06b28cffaecb70bded237c82a2386edb32519a99dec0e','exact Wave21 original eight source report')
    need(H(capture_raw)=='6db4b304ab8966ebdd60b2d8af2cca2bffc297be1e1c989ef4e532be9725877f','exact #2176 independent branch capture')
    prior=json.loads(prior_raw);capture=json.loads(capture_raw)
    need(Path(gen.__file__).resolve()==((a.overlay or a.root)/'tools/generate_hia_selfhost.py').resolve(),'exact source tool origin')
    need(Path(native.__file__).resolve()==((a.overlay or a.package)/'hepta/hia_author_layout_native.py').resolve(),'exact native layout module origin')
    pins={k:a.selections/k/'manifest.json' for k in ('totality','memo','liveness','forward','fold')}
    pins.update(expression=a.expression,join=a.join,layout=a.layout)
    opts={k+'_manifest':v for k,v in pins.items()};opts.update({k+'_manifest_sha256':H(v.read_bytes()) for k,v in pins.items()})
    need({k:H(v.read_bytes()) for k,v in pins.items()}==prior['manifest_sha256'],'exact existing manifest pins')
    receipt_names=('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt')
    old_branch=gen.Builder.branch_term
    def observe(records):
        def branch(self,cond,then,otherwise,env):
            b={'serial':self.serial,'blocks':len(self.blocks),'source':self.block['id']}
            result=old_branch(self,cond,then,otherwise,env)
            records.append({'function':self.node.name,'before':b,'after':{'serial':self.serial,'blocks':len(self.blocks),'source':self.block['id']},
                'env':list(env.items()),'condition':cond,'term':deepcopy(result)})
            return result
        return branch
    ordinary_branches=[];seven_branches=[];eight_branches=[]
    with patch.object(gen.Builder,'branch_term',observe(ordinary_branches)):
        original,names=gen.document(compact=False)
    ordinary=gen.fold_authoring_constants(gen.compact_authoring_cfg(deepcopy(original)))
    raw_check=verify_program(original)
    need(raw_check.sha256==prior['actual_raw_core_sha256'],'original raw Core')
    with patch.object(gen.Builder,'branch_term',observe(seven_branches)):
        seven=gen.document_native_seven_owner(**{k:v for k,v in opts.items() if not k.startswith('layout_')})
    with patch.object(gen.Builder,'branch_term',observe(eight_branches)):
        eight=gen.document_native_eight_owner(**opts)
    need(seven[:3]==eight[:3]==(original,ordinary,names),'prior explicit/default raw/final parity')
    need(ordinary_branches==seven_branches==eight_branches and len(ordinary_branches)==680,'all original branch invocations exact')
    need(all(normal(v)==prior[k] for k,v in zip(receipt_names,seven[3:],strict=True)),'old seven receipts')
    need(all(normal(v)==prior[k] for k,v in zip(receipt_names,eight[3:-1],strict=True)) and normal(eight[-1])==prior['layout_receipt'],'old eight receipts')
    original_expr=gen.Builder.expr
    def forbid(*a,**k):raise AssertionError('selected hosted author decision forbidden')
    def only_original_control(self,e):
        if isinstance(e,expr.SELECTED_AST):raise AssertionError('selected hosted expression forbidden')
        return original_expr(self,e)
    with patch.multiple(gen.Builder,expr=only_original_control,total_scalar_expression=forbid,op=forbid,c=forbid,
            _join_if_environment=forbid,value=forbid,param=forbid,fresh=forbid,jump=forbid,branch_term=forbid),patch.multiple(gen,
            total_scalar_functions=forbid,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
        selected=gen.document_native_eight_owner_branch_edges(**opts)
    need(selected[:3]==(original,ordinary,names),'selected original complete raw/final parity')
    new_raw,new_final,_=selected[:3];lay=selected[-2];branch=selected[-1]
    receipts=dict(zip(receipt_names,selected[3:-2],strict=True))
    need(all(normal(v)==prior[k] for k,v in receipts.items()),'selected original seven exact receipts')
    need(normal(lay)==prior['layout_receipt'] and lay['native_calls']==19924 and lay['counts']['jump']==693,'original layout receipt exact')
    need(branch['native_branch_arm_calls']==1360 and branch['native_total_layout_and_branch_calls']==21284 and branch['original_layout_calls']==19924,'selected branch counts')
    expected=sorted(capture,key=lambda r:(r['outer_pair_index'],0 if r['side']=='then' else 1))
    need(len(expected)==len(branch['events'])==1360,'all original ordered branch frames')
    for ref,event in zip(expected,branch['events'],strict=True):
        for k in ('function','source_block','condition','side','target','frame_sha256','result_sha256'):
            rk='expected_sha256' if k=='result_sha256' else k
            need(event[k]==ref[rk],('observed native frame/result exact',k,event[k],ref[rk]))
        st=ref['post_pair_state']
        need(event['next_before']==event['next_after']==st['serial']+1 and event['block_count_before']==event['block_count_after']==st['block_count'],'observed branch state unchanged')
    for base,then,otherwise in zip(ordinary_branches,expected[::2],expected[1::2],strict=True):
        need(base['before']==base['after'],'old helper no state mutation')
        need((base['function'],base['before']['source'],base['condition'])==(then['function'],then['source_block'],then['condition']),'exact old branch coordinate')
        for k,row in (('then',then),('else',otherwise)):
            need(base['term'][k]=={'target':row['target'],'args':row['args']},'old branch vectors exact')
    checked=verify_program(new_raw);rendered=render_assembly(new_final).encode()
    need(checked.canonical_bytes==raw_check.canonical_bytes and checked.sha256==prior['actual_raw_core_sha256'],'raw exact')
    need(rendered==(a.root/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and H(rendered)==prior['actual_final_assembly_sha256'],'assembly exact')
    need(verify_program(new_final).sha256==assemble_program(rendered.decode()).sha256==prior['actual_final_core_sha256'],'final exact')
    negatives=[]
    with patch.object(gen,'source_program',side_effect=AssertionError('bad manifest reached authoring')):
        for k in pins:
            try:gen.document_native_eight_owner_branch_edges(**{**opts,k+'_manifest_sha256':'0'*64})
            except (ValueError,TypeError,OSError) as e:negatives.append({'pin':k,'error_type':type(e).__name__,'message':str(e)})
            else:raise AssertionError('wrong manifest admitted')
    need(negatives==prior['refusals'],'exact original wrong pin refusals')
    need(gen.document(compact=False)==(original,names),'ordinary after selected unchanged')
    if not a.overlay:
        for n,m in sys.modules.items():
            if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
                need(Path(m.__file__).resolve().is_relative_to(a.package/'hepta'),('package origin',n))
    report={'status':'PASS_EXPLICIT_NATIVE_INLINE_BRANCH_AUTHOR','actual_package_origin':'source-overlay' if a.overlay else 'source' if a.package==a.root else 'isolated-installed',
      'prior_source_report_sha256':H(prior_raw),'capture_raw_sha256':H(capture_raw),'source_support_sha256':H((a.root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),
      'author_api_sha256':H(Path(gen.__file__).read_bytes()),'layout_native_source_sha256':H(Path(native.__file__).read_bytes()),
      'actual_raw_core_sha256':checked.sha256,'actual_final_core_sha256':verify_program(new_final).sha256,'actual_final_assembly_sha256':H(rendered),
      'actual_final_assembly_bytes':len(rendered),'all_seven_receipts_exact':True,'old_eight_layout_receipt_exact':True,
      'ordinary_and_prior_selected_routes_exact':True,'old_branch_helper_sentinel_not_reached':True,
      'condition_or_polarity_decided_by_native':False,'branch_frame_hashes_exact_original_capture':True,
      'actual_branch_count':680,'actual_native_branch_arm_calls':1360,'actual_prior_layout_calls':19924,'actual_total_layout_calls':21284,
      'default_changed':False,'current_cold_admission':False,'generated_program_execution':False,**receipts,'layout_receipt':lay,
      'branch_receipt':branch,'original_branch_trace':ordinary_branches,'refusals':negatives}
    a.output.mkdir();raw=json.dumps(report,sort_keys=True,separators=(',',':')).encode()
    (a.output/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    summary={k:v for k,v in report.items() if k not in (*receipt_names,'layout_receipt','branch_receipt','original_branch_trace')}
    summary['raw_report_sha256']=H(raw);(a.output/'SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':main()
