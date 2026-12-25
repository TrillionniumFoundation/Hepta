"""Original selected 16-owner author structural envelope capture; no native-envelope implementation."""
if not __debug__:raise SystemExit('requires assertions')
import ast,builtins,gzip,hashlib,inspect,json,struct,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,O,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,PRIOR,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:11])
assert sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
ordered=lambda x:json.dumps(x,separators=(',',':'),ensure_ascii=True).encode('ascii')
def copy(x):return json.loads(ordered(x))
sys.path.insert(0,str(R))
import hepta,tools
if O!=R:
    hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
import hepta.hia_original_author_source_statement_residual_native as selected
from hepta.hia_author_layout_native import AuthorLayoutImage,AuthorBranchLayoutImage
from hepta.hia_author_layout_frame import frame,OUT as LAYOUT_OUT,TYPES,value_pair
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(selected.__file__).resolve()==O/'hepta/hia_original_author_source_statement_residual_native.py' and Path(gen.__file__).resolve()==O/'tools/generate_hia_selfhost.py'
assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='4f6f5e6cc7a6d69255343180db9e3d28237695e2b4ecea5aab7e077c43432aa2'
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
for k,p in [('join',JOIN),('layout',LAYOUT),('action',ACTION),('residual',RESIDUAL)]:
    pairs[k]={'manifest':str(p),'manifest_sha256':sha(p.read_bytes())}
args={}
for k,v in pairs.items():
    m=Path(v['manifest']);assert sha(m.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
assert len(pairs)==15
priorraw=gzip.decompress(PRIOR.read_bytes());prior=json.loads(priorraw);assert sha(priorraw)=='d397df52d503a83048f7d99ab3f9915bbd785eced0b0cda7ef65da3413a83361'
headers=[];layout_events=[];envelopes=[];entry=[];context=[];branch_context=[];pending={};ret_trace_code=None;ret_lines=set()
orig_project=selected.project;orig_invoke=AuthorLayoutImage._invoke_layout;orig_branch=AuthorBranchLayoutImage.plan_branch_arm
orig_layout_factory=selected.make_branch_layout_author_builder;orig_action_factory=selected.make_statement_action_author_builder

def project(source,lex,header):
    names,sigs,rows=orig_project(source,lex,header)
    headers.append({'source_sha256':sha(source),'lex_sha256':sha(lex),'header_sha256':sha(header),'header_raw_hex':header.hex(),'ordered_projection':copy(rows)})
    return names,sigs,rows

def branch_arm(self,name,source_block,cond,side,nxt,blocks,target,rows,keys):
    branch_context.append({'function':name,'source_block':source_block,'condition':cond,'side':side})
    try:return orig_branch(self,name,source_block,cond,side,nxt,blocks,target,rows,keys)
    finally:branch_context.pop()

def invoke(self,name,op,nxt,blocks,target,rows,keys=()):
    packet=frame(op,nxt,blocks,target,rows,keys);result,event=orig_invoke(self,name,op,nxt,blocks,target,rows,keys)
    next_after,count_after,target_after,outrows=result
    # Existing decoder retained all output bytes; independent exact readback
    # of raw bytes is checked against actual native image receipt hash.
    raw=struct.pack('<7Q',LAYOUT_OUT,1,op,next_after,count_after,len(outrows),target_after)+b''.join(struct.pack('<3Q',*r) for r in outrows)
    assert sha(packet)==event['frame_sha256'] and sha(raw)==event['result_sha256'] and len(raw)==event['return']
    record={'coordinate':len(layout_events),'function':name,'packet_hex':packet.hex(),'actual_output_hex':raw.hex(),'actual_receipt':copy(event),'branch_context':copy(branch_context[-1]) if branch_context else None}
    if context:record['envelope_coordinate']=context[-1]
    layout_events.append(record)
    return result,event

def layout_factory(base,owner):
    cls=orig_layout_factory(base,owner)
    class Observe(cls):
        def fresh(self,env):
            rec={'coordinate':len(envelopes),'kind':'block','function':self.node.name,'source_block':self.block['id'],'before_block_count':len(self.blocks),'ordered_source_env':copy(list(env.items()))};envelopes.append(rec);context.append(rec['coordinate'])
            try:
                b,new=super().fresh(env)
                rec['actual_block_envelope']=copy(b)
                return b,new
            finally:context.pop()
        def jump(self,b,env,keys):
            rec={'coordinate':len(envelopes),'kind':'jump','function':self.node.name,'source_block':self.block['id'],'target_before':b['id'],'ordered_source_env':copy(list(env.items())),'ordered_keys':copy(keys)};envelopes.append(rec);context.append(rec['coordinate'])
            try:
                ans=super().jump(b,env,keys);rec['actual_terminator_envelope']=copy(self.block['term']);return ans
            finally:context.pop()
        def branch_term(self,cond,then,otherwise,env):
            rec={'coordinate':len(envelopes),'kind':'branch','function':self.node.name,'source_block':self.block['id'],'condition':cond,'then_before':then['id'],'else_before':otherwise['id'],'ordered_source_env':copy(list(env.items()))};envelopes.append(rec);context.append(rec['coordinate'])
            try:
                t=super().branch_term(cond,then,otherwise,env);rec['actual_terminator_envelope']=copy(t);return t
            finally:context.pop()
    return Observe

def action_factory(base,owner):
    global ret_trace_code,ret_lines
    cls=orig_action_factory(base,owner)
    ret_trace_code=cls.statements.__code__
    # Raw source line coordinates only, no tokenization/AST reference during selected capture.
    lines=Path(ret_trace_code.co_filename).read_text().splitlines()
    ret_lines={i+1 for i,s in enumerate(lines) if i+1>=ret_trace_code.co_firstlineno and "self.block['term']={'op':'ret'" in s};assert len(ret_lines)==2
    class Observe(cls):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            entry.append({'function':self.node.name,'core_name':self.names[self.node.name],'declared_returns':self.returns,'actual_initial_typed_params':copy(self.params),'actual_initial_block':copy(self.block)})
    return Observe

def trace_local(frame,event,arg):
    if event=='line' or event=='return':
        if frame in pending:
            native=pending.pop(frame);b=frame.f_locals['self'];assert b.block['term']['op']=='ret'
            envelopes.append({'coordinate':len(envelopes),'kind':'ret','function':b.node.name,'source_block':b.block['id'],'native_statement_action':native,'actual_terminator_envelope':copy(b.block['term'])})
        if event=='line' and frame.f_lineno in ret_lines:
            native=frame.f_locals['plan'];assert native['action'] in ('RETURN','IF_RETURN_SELECT');pending[frame]=copy(native)
    return trace_local
def trace_global(frame,event,arg):
    if event=='call' and frame.f_code is ret_trace_code:return trace_local
    return None
calls=[];compile_original=builtins.compile
def forbidden(*a,**kw):calls.append('hosted decision');raise AssertionError(calls[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
    if flags & ast.PyCF_ONLY_AST:return forbidden()
    return compile_original(source,filename,mode,flags,*a,**kw)
with patch.object(selected,'project',project),patch.object(selected,'make_branch_layout_author_builder',layout_factory),patch.object(selected,'make_statement_action_author_builder',action_factory),patch.object(AuthorLayoutImage,'_invoke_layout',invoke),patch.object(AuthorBranchLayoutImage,'plan_branch_arm',branch_arm),patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,expr=forbidden,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden),patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden):
    sys.settrace(trace_global)
    try:res=gen.document_native_original_author_source_statement_residual(**args)
    finally:sys.settrace(None)
assert calls==[] and not pending and not context and not branch_context
raw,folded,names,tr,mr,er,jr,lr,fr,cr,layout,native,branch,action,residual=res
legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
for k,v in [('actual_legacy_seven',legacy),('actual_parser_canonical_receipt',native),('actual_layout_receipt',layout),('actual_branch_receipt',branch),('actual_statement_action_receipt',action),('actual_residual_receipt',residual)]:
    assert json.loads(pack(v))==prior[k],k
assert verify_program(raw).sha256==prior['original_raw_core_sha256'] and verify_program(folded).sha256==prior['original_final_core_sha256'] and sha(render_assembly(folded).encode())==prior['original_final_author_sha256']
# Independent ordinary source only after selected actual path/host sentinel restored.
assert gen.document(compact=False)==(raw,names) and gen.document()[0]==folded
assert len(headers)==1 and len(entry)==126 and len(layout_events)==21284
from collections import Counter,defaultdict
actual_native=defaultdict(list);actual_branch=[];by_context=defaultdict(list)
for e in layout_events:
    if e['branch_context'] is None:actual_native[e['function']].append(e['actual_receipt'])
    else:
        actual_branch.append((e['branch_context'],e['actual_receipt']))
    if 'envelope_coordinate' in e:by_context[e['envelope_coordinate']].append(e)
assert dict(actual_native)==layout['events'] and len(actual_branch)==len(branch['events'])==1360
for (ctx,event),orig in zip(actual_branch,branch['events'],strict=True):
    assert all(orig[k]==v for k,v in ctx.items()) and all(orig[k]==v for k,v in event.items())
entries={r['function']:r for r in entry};function_names={v:k for k,v in names.items()};by_block={};terms={}
for e in envelopes:
    if e['kind']=='block':
        b=e['actual_block_envelope'];k=(e['function'],b['id']);assert k not in by_block;by_block[k]=e
    else:
        k=(e['function'],e['source_block']);assert k not in terms;terms[k]=e
summary=[];term_counts=Counter();block_count=0;params_total=0;max_params=0;max_edge_args=0
for fn in raw['functions']:
    assert tuple(fn)==('name','params','returns','effects','entry','blocks')
    f=function_names[fn['name']];init=entries[f];assert init['core_name']==fn['name'] and init['declared_returns']==fn['returns'][0] and fn['effects']==['read','write','trap'] and fn['entry']=='b0'
    assert fn['params']==init['actual_initial_block']['params'] and [[v['name'],v['type']] for v in fn['params']]==init['actual_initial_typed_params']
    records=[]
    for i,b in enumerate(fn['blocks']):
        assert tuple(b)==('id','params','ops','term') and b['id']=='b'+str(i)
        if i==0:assert b['params']==init['actual_initial_block']['params']
        else:
            observed=by_block.pop((f,b['id']));assert observed['actual_block_envelope']=={'id':b['id'],'params':b['params'],'ops':[]}
            dep=by_context[observed['coordinate']];assert len(dep)==1 and dep[0]['actual_receipt']['op']==3
            rs=tuple(struct.iter_unpack('<3Q',bytes.fromhex(dep[0]['actual_output_hex'])[56:]));assert [{'name':value_pair(t)[0],'type':value_pair(t)[1]} for t in rs]==b['params']
        t=terms.pop((f,b['id']));assert b['term']==t['actual_terminator_envelope']
        if t['kind']=='jump':
            dep=by_context[t['coordinate']];assert len(dep)==1 and dep[0]['actual_receipt']['op']==4
            native_bytes=bytes.fromhex(dep[0]['actual_output_hex']);_,_,_,_,_,_,target=struct.unpack_from('<7Q',native_bytes);rs=tuple(struct.iter_unpack('<3Q',native_bytes[56:]));assert b['term']=={'op':'jump','target':'b'+str(target-1),'args':[value_pair(x)[0] for x in rs]}
            max_edge_args=max(max_edge_args,len(b['term']['args']))
        elif t['kind']=='branch':
            dep=by_context[t['coordinate']];assert len(dep)==2 and [z['branch_context']['side'] for z in dep]==['then','else']
            for side,z in zip(('then','else'),dep,strict=True):
                native_bytes=bytes.fromhex(z['actual_output_hex']);_,_,_,_,_,_,target=struct.unpack_from('<7Q',native_bytes);rs=tuple(struct.iter_unpack('<3Q',native_bytes[56:]));assert b['term'][side]=={'target':'b'+str(target-1),'args':[value_pair(x)[0] for x in rs]};max_edge_args=max(max_edge_args,len(b['term'][side]['args']))
            assert b['term']['cond']==t['condition']
        else:assert t['kind']=='ret' and b['term']['op']=='ret' and t['native_statement_action']['action'] in ('RETURN','IF_RETURN_SELECT')
        term_counts[t['kind']]+=1;block_count+=1;params_total+=len(b['params']);max_params=max(max_params,len(b['params']))
        records.append({'id':b['id'],'params':copy(b['params']),'ordered_term':copy(b['term']),'ordered_term_keys':list(b['term']),'operation_count':len(b['ops']),'operation_list_sha256':sha(ordered(b['ops']))})
    summary.append({'function':f,'name':fn['name'],'params':copy(fn['params']),'returns':copy(fn['returns']),'effects':copy(fn['effects']),'entry':fn['entry'],'ordered_block_envelopes':records})
assert not by_block and not terms
report={'status':'ACTUAL_ORIGINAL_NATIVE16_AUTHOR_ENVELOPE_OBSERVER_NO_NATIVE_ENVELOPE_IMPLEMENTATION','source_tree':'3017ee4ba650ec75bfebbf86da95b74998649448','support_sha256':'4f6f5e6cc7a6d69255343180db9e3d28237695e2b4ecea5aab7e077c43432aa2','source_sha256':native['source_sha256'],'prior16_raw_sha256':sha(priorraw),'header_capture':headers[0],'actual_initial_envelopes':entry,'actual_native_layout_entries':layout_events,'actual_envelope_observations':envelopes,'actual_ordered_function_block_term_envelopes':summary,'actual_raw_core_ordered_json':ordered(raw).decode('ascii'),'actual_raw_core_sha256':verify_program(raw).sha256,'actual_final_core_sha256':verify_program(folded).sha256,'actual_final_author_sha256':sha(render_assembly(folded).encode()),'actual_functions':len(summary),'actual_raw_blocks':block_count,'actual_raw_terminator_counts':dict(sorted(term_counts.items())),'actual_raw_block_parameter_count':params_total,'actual_max_block_params':max_params,'actual_max_edge_args':max_edge_args,'actual_native_layout_call_count':layout['native_calls'],'actual_native_branch_arm_call_count':branch['native_branch_arm_calls'],'all_prior16_receipts_exact':True,'hosted_fallback_sentinel_calls':calls,'native_structural_envelope_implemented':False,'runtime_execution':False,'default_changed':False}
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));small={k:v for k,v in report.items() if k.startswith('actual_') and isinstance(v,(int,str,dict)) and k not in ('actual_raw_core_ordered_json',)}
small.update(status=report['status'],raw_sha256=sha(b),gzip_sha256=sha((OUT/'REPORT.json.gz').read_bytes()),raw_bytes=len(b));(OUT/'summary.json').write_text(json.dumps(small,sort_keys=True,indent=2)+'\n');print((OUT/'summary.json').read_text())
