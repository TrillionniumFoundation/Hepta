"""Explicit developer eight-owner proof; exact prior seven-owner bytes/receipts."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import argparse,gzip,hashlib,importlib.util,json,sys
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
H=lambda b:hashlib.sha256(b).hexdigest()

class Trace:
    def __init__(self):self.events=[];self.stack=[]
    @staticmethod
    def state(owner):
        return {'serial':owner.serial,'block_count':len(owner.blocks),'current_block':None if owner.block is None else owner.block['id']}
    def wrap(self,name,original):
        def traced(owner,*args,**kwargs):
            assert not kwargs
            if name=='value':inp=list(args)
            elif name=='param':inp=list(args[0])
            elif name=='fresh':inp=list(args[0].items())
            else:inp={'target':args[0]['id'],'env':list(args[1].items()),'keys':list(args[2])}
            record={'op':name,'function':owner.node.name,'depth':len(self.stack),'parent':self.stack[-1] if self.stack else None,
                    'before':self.state(owner),'input':deepcopy(inp)}
            self.events.append(record);self.stack.append(len(self.events)-1)
            try:
                ans=original(owner,*args)
                if name=='fresh':result={'block':deepcopy(ans[0]),'env':list(ans[1].items())}
                elif name=='jump':result=deepcopy(owner.block['term'])
                else:result=deepcopy(ans)
                record['result']=result;record['after']=self.state(owner)
                return ans
            finally:self.stack.pop()
        return traced
    def outer(self):
        return [{k:v for k,v in r.items() if k not in ('depth','parent')} for r in self.events if r['depth']==0]

def main():
    p=argparse.ArgumentParser()
    for x in ('root','package','selections','expression','join','layout','prior','output'):p.add_argument('--'+x,type=lambda v:Path(v).resolve(),required=True)
    p.add_argument('--overlay',type=lambda v:Path(v).resolve())
    a=p.parse_args();sys.path[:0]=[str(a.package),str(a.root)]
    if a.overlay is not None:
        # Isolated source-only donor preview, without copying or editing the
        # root original. Installed/full convergence invocation has no overlay.
        import hepta,tools
        hepta.__path__.insert(0,str(a.overlay/'hepta'))
        tools.__path__=[str(a.overlay/'tools'),*tools.__path__]
    from hepta import hia_author_expression_plan_native as expr
    from hepta import hia_author_layout_native as native
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    from hepta.hia_program import verify_program
    from tools import generate_hia_selfhost as gen
    prior_raw=gzip.decompress(a.prior.read_bytes())
    prior=json.loads(prior_raw)
    assert prior['author_api_sha256']=='17473729914cbfce4a1776c533c3f5dbcd773a361685d8bc79d78cf5c62e95e4'
    assert prior['actual_raw_core_sha256']=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463'
    assert prior['actual_final_core_sha256']=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
    assert H((a.root/'examples/hia_bootstrap/selfhost.hepta').read_bytes())==prior['actual_final_assembly_sha256']
    owner_root=(a.overlay or a.root)/'tools/generate_hia_selfhost.py'
    assert Path(gen.__file__).resolve()==owner_root.resolve()
    assert native.SOURCE.resolve()==((a.overlay or a.package)/'hepta/hia_author_layout.hepta').resolve()
    pins={k:a.selections/k/'manifest.json' for k in ('totality','memo','liveness','forward','fold')}
    pins.update(expression=a.expression,join=a.join,layout=a.layout)
    args={k+'_manifest':p for k,p in pins.items()};args.update({k+'_manifest_sha256':H(p.read_bytes()) for k,p in pins.items()})
    assert {k:H(p.read_bytes()) for k,p in pins.items() if k!='layout'}==prior['manifest_sha256']
    raw,names=gen.document(compact=False);ordinary=gen.fold_authoring_constants(gen.compact_authoring_cfg(deepcopy(raw)))
    raw_check=verify_program(raw);original_expr=gen.Builder.expr
    original_trace=Trace();selected_trace=Trace();method_names=('value','param','fresh','jump')
    baseline_args={k:v for k,v in args.items() if not k.startswith('layout_')}
    with patch.multiple(gen.Builder,**{k:original_trace.wrap(k,getattr(gen.Builder,k)) for k in method_names}):
        baseline=gen.document_native_seven_owner(**baseline_args)
    baseline_receipts=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),baseline[3:],strict=True))
    assert baseline[:3]==(raw,ordinary,names)
    assert all(json.loads(json.dumps(v))==prior[k] for k,v in baseline_receipts.items())
    original_factory=native.make_layout_author_builder
    def selected_factory(base,owner):
        cls=original_factory(base,owner)
        for name in method_names:setattr(cls,name,selected_trace.wrap(name,getattr(cls,name)))
        return cls
    def forbid(*a,**k):raise AssertionError('selected hosted author decision forbidden')
    def only_original_control(self,e):
        if isinstance(e,expr.SELECTED_AST):raise AssertionError('selected hosted expression forbidden')
        return original_expr(self,e)
    with patch.multiple(gen.Builder,expr=only_original_control,total_scalar_expression=forbid,op=forbid,c=forbid,
            _join_if_environment=forbid,value=forbid,param=forbid,fresh=forbid,jump=forbid),patch.multiple(gen,
            total_scalar_functions=forbid,compact_authoring_cfg=forbid,fold_authoring_constants=forbid),patch.object(native,'make_layout_author_builder',selected_factory):
        actual_raw,actual,actual_names,tr,mr,er,jr,lr,fr,cr,lay=gen.document_native_eight_owner(**args)
    assert actual_raw==raw and actual==ordinary and actual_names==names
    assert verify_program(actual_raw).canonical_bytes==raw_check.canonical_bytes
    normalized=lambda x:json.loads(json.dumps(x))
    receipts={'totality_receipt':tr,'memo_receipt':mr,'expression_receipt':er,'join_receipts':jr,'liveness_receipts':lr,'forward_receipt':fr,'fold_receipt':cr}
    differences={}
    for k,v in receipts.items():
        if normalized(v)!=prior[k]:
            actual_receipt=normalized(v);old=prior[k]
            def first_diff(a,b,path=''):
                if type(a) is not type(b):return path,type(a).__name__,type(b).__name__
                if isinstance(a,dict):
                    if a.keys()!=b.keys():return path,sorted(a.keys()),sorted(b.keys())
                    for kk in a:
                        x=first_diff(a[kk],b[kk],path+'/'+kk)
                        if x:return x
                elif isinstance(a,list):
                    if len(a)!=len(b):return path,len(a),len(b)
                    for i,(aa,bb) in enumerate(zip(a,b)):
                        x=first_diff(aa,bb,path+'/'+str(i))
                        if x:return x
                elif a!=b:return path,a,b
                return None
            differences[k]=first_diff(actual_receipt,old)
    if differences:
        print(json.dumps({'actual_receipt_differences':differences,'actual_raw_core_sha256':verify_program(actual_raw).sha256,'actual_final_core_sha256':verify_program(actual).sha256,'layout_counts':lay['counts']},sort_keys=True),flush=True)
        raise AssertionError('prior seven receipt mismatch')
    assert lay['counts']=={'value':8590,'param':8990,'fresh':1651,'jump':693},lay['counts']
    assert lay['native_calls']==19924 and lay['actual_functions']==126
    assert len(original_trace.events)==45110 and len(selected_trace.events)==19924
    assert not original_trace.stack and not selected_trace.stack and all(r['depth']==0 for r in selected_trace.events)
    nested=[r for r in original_trace.events if r['depth']]
    assert len(nested)==2*12593 and all(r['depth']==1 and r['op'] in ('value','param') and original_trace.events[r['parent']]['op']=='fresh' for r in nested)
    assert sum(r['op']=='value' for r in nested)==sum(r['op']=='param' for r in nested)==12593
    outer=original_trace.outer();selected_outer=selected_trace.outer()
    assert outer==selected_outer and len(outer)==19924
    alias=sum(len({v[0] for k,v in r['input']})!=len(r['input']) for r in outer if r['op']=='fresh')
    subset=sum(len(r['input']['keys'])!=len(r['input']['env']) for r in outer if r['op']=='jump')
    empty=sum(not r['input'] for r in outer if r['op']=='fresh')
    repeat=sum(len(set(r['input']['keys']))!=len(r['input']['keys']) for r in outer if r['op']=='jump')
    assert (alias,subset,empty,repeat)==(52,12,0,0)
    rendered=render_assembly(actual).encode()
    assert rendered==(a.root/'examples/hia_bootstrap/selfhost.hepta').read_bytes()==render_assembly(ordinary).encode()
    assert H(rendered)==prior['actual_final_assembly_sha256'] and len(rendered)==prior['actual_final_assembly_bytes']
    assert assemble_program(rendered.decode()).sha256==verify_program(actual).sha256==prior['actual_final_core_sha256']
    assert raw_check.sha256==prior['actual_raw_core_sha256']
    negatives=[]
    with patch.object(gen,'source_program',side_effect=AssertionError('bad manifest reached authoring')):
        for k in pins:
            try:gen.document_native_eight_owner(**{**args,k+'_manifest_sha256':'0'*64})
            except (ValueError,TypeError,OSError) as e:negatives.append({'pin':k,'error_type':type(e).__name__,'message':str(e)})
            else:raise AssertionError('wrong manifest admitted '+k)
    assert [x for x in negatives if x['pin']!='layout']==prior['refusals']
    assert all(H(p.read_bytes())==args[k+'_manifest_sha256'] for k,p in pins.items())
    assert gen.document(compact=False)==(raw,names)
    if a.overlay is None:
        for n,m in sys.modules.items():
            if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
                assert Path(m.__file__).resolve().is_relative_to(a.package/'hepta'),n
    report={'status':'PASS_EXPLICIT_EIGHT_OWNER_LIVE_LAYOUT','actual_package_origin':'source-overlay' if a.overlay else 'source' if a.root==a.package else 'isolated-installed',
        'source_support_sha256':H((a.root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),
        'author_api_sha256':H(Path(gen.__file__).read_bytes()),'prior_seven_raw_sha256':H(prior_raw),
        'manifest_sha256':{k:H(p.read_bytes()) for k,p in pins.items()},'actual_functions':len(actual['functions']),
        'actual_raw_core_sha256':raw_check.sha256,'actual_final_core_sha256':verify_program(actual).sha256,
        'actual_final_assembly_sha256':H(rendered),'actual_final_assembly_bytes':len(rendered),**receipts,
        'layout_receipt':lay,'refusals':negatives,'all_seven_receipts_exact':True,'original_raw_final_exact':True,
        'hosted_selected_decisions_forbidden_not_reached':True,'ordinary_author_unchanged':True,'default_changed':False,
        'generated_program_execution':False,'current_cold_admission':False}
    a.output.mkdir()
    trace_raw=json.dumps({'original':original_trace.events,'selected':selected_trace.events},sort_keys=True,separators=(',',':')).encode()
    (a.output/'INTERLEAVED-TRACE.json.gz').write_bytes(gzip.compress(trace_raw,mtime=0))
    report['interleaved_trace']={'raw_sha256':H(trace_raw),'original_events':len(original_trace.events),'selected_events':len(selected_trace.events),'normalized_outer_events':len(outer),'aggregate_nested_value':12593,'aggregate_nested_param':12593,'alias_fresh':alias,'subset_jump':subset,'empty_fresh':empty,'repeated_jump':repeat,'outer_before_after_and_results_exact':True}
    b=json.dumps(report,sort_keys=True,separators=(',',':')).encode();(a.output/'eight.json.gz').write_bytes(gzip.compress(b,mtime=0))
    summary={k:v for k,v in report.items() if not k.endswith('_receipt') and k not in ('join_receipts','liveness_receipts')}
    summary.update({'raw_report_sha256':H(b),'actual_live_layout_counts':lay['counts'],'actual_live_layout_calls':lay['native_calls']})
    (a.output/'SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True))
if __name__=='__main__':main()
