"""Detached exact common flat v2/polarity/native graph/final source and installed qualifier."""
if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,OPERATION,ENVELOPE,OPJSON,PRIOR16,PRIOR17,LEAF_ENV,LEAF_OP_ROWS,LEAF_OP_BYTES,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:18])
MODE=sys.argv[18];assert len(sys.argv)==44
POLARITY,CORPUS,PRIOR_DIRECT,PROOF_ROOT,FBT,FOP,FEN,RENDERER,V2,LMR,FWM,FMR=map(lambda x:Path(x).resolve(),sys.argv[19:31])
SUPPORT_SHA=sys.argv[31];assert len(SUPPORT_SHA)==64
SPAN_TAPE,W59_REPORT,W59_CORPUS,W57_PRIOR=map(lambda x:Path(x).resolve(),sys.argv[32:36])
DECODER=Path(sys.argv[37]).resolve()
MODULE_TAPE,STAGE_C_REPORT,STAGE_C_FRESH,STAGE_C_DETACHED,W60_PRIOR,OLD_ROOT_TAPE=map(lambda x:Path(x).resolve(),sys.argv[38:44])
STAGE_SCOPE=sys.argv[36];assert STAGE_SCOPE in ('source-overlay','candidate-source','candidate-installed')
O=None
assert (STAGE_SCOPE!='candidate-source' or P==R) and (STAGE_SCOPE!='candidate-installed' or P!=R)
assert MODE=='19' and sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,expected):
    b=gzip.decompress(p.read_bytes());assert sha(b)==expected;return json.loads(b)
sys.path[:0]=[str(P),str(R)]
assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==SUPPORT_SHA
import hepta,tools
assert Path(hepta.__file__).resolve().is_relative_to(P/'hepta')
import hepta.hia_original_author_source_envelope_native as new
from hepta import hia_original_author_source_native as source_owner
from hepta import hia_original_author_span_tape_native as root_owner
from hepta import hia_original_author_module_tape_native as module_owner
from hepta import hia_original_author_root_tape_native as old_root_owner
from hepta import hia_author_statement_action_native as action_owner
from hepta import hia_author_residual_expression_native as residual_owner
from hepta import hia_author_operation_record_native as operation_owner
from hepta import hia_author_envelope_native as envelope_owner
from hepta import hia_author_short_circuit_polarity_native as polarity_owner
from hepta import hia_original_author_flat_final_native as flat_final_owner

from hepta import hia_author_final_bytes_native as format_owner
from hepta import hia_author_expression_plan_v2_native as v2_owner
from hepta import hia_author_graph_materialization_native as graph_owner
from hepta import hia_author_liveness_native as live_owner
from hepta import hia_author_forwarding_native as forward_owner
from hepta import hia_author_constant_fold_native as fold_owner
from tools.qualify_hia_common_original_author_receipts import compare_v2,compare_fixed_joint,compare_graph,compare_final_typed_graph_output

from hepta import hia_agent_assembly as assembly
from hepta.hia_assembly_renderer_native import installed_renderer
from tools.qualify_hia_original_author_flat_final_controls import actual_controls
import ctypes

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_envelope_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
old_v1_expression=pairs['expression']
assert sha(V2.read_bytes())=='1a282a4238f5a1e806c87f92aee682a2e79b3042fa9342b06adc488886b69132'
pairs['expression']={'manifest':str(V2),'manifest_sha256':sha(V2.read_bytes())}

for k,p in [('join',JOIN),('layout',LAYOUT),('action',ACTION),('residual',RESIDUAL),('operation',OPERATION),('envelope',ENVELOPE),('polarity',POLARITY)]+([('operation_json',OPJSON)] if MODE=='19' else []):
    pairs[k]={'manifest':str(p),'manifest_sha256':sha(p.read_bytes())}
args={}
for k,v in pairs.items():
    m=Path(v['manifest']);assert sha(m.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
assert len(pairs)==19
old_pairs=dict(pairs)
final_pairs={k:(v,sha(v.read_bytes())) for k,v in [('fbt',FBT),('fop',FOP),('fen',FEN)]}
for k,(m,h) in final_pairs.items():assert h==format_owner._SPECS[k]['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=h
assert sha(RENDERER.read_bytes())==flat_final_owner._RENDER_MANIFEST
args['renderer_manifest']=RENDERER;args['renderer_manifest_sha256']=flat_final_owner._RENDER_MANIFEST
graph_pairs={k:(v,sha(v.read_bytes())) for k,v in [('lmr',LMR),('fwm',FWM),('fmr',FMR)]}
for k,(v,h) in graph_pairs.items():assert h==graph_owner._SPECS[k]['manifest_sha256'];args[k+'_manifest']=v;args[k+'_manifest_sha256']=h
assert sha(SPAN_TAPE.read_bytes())=='cc18af0aa138fc6e2107af14f008857113c886eaa9bb6c3361eb34b5872c15e0'
args['span_tape_manifest']=SPAN_TAPE;args['span_tape_manifest_sha256']=sha(SPAN_TAPE.read_bytes())
assert sha(MODULE_TAPE.read_bytes())=='a622c3b702ac3a2f0d3837fb874bc1d221de2bda6a806f0bcaa3c7fbacf53294'
args['module_tape_manifest']=MODULE_TAPE;args['module_tape_manifest_sha256']=sha(MODULE_TAPE.read_bytes())
assert sha(OLD_ROOT_TAPE.read_bytes())=='f30a415c49ba48c0fe22e2761009632d9a9adad1c89d1a704821b00cecbf8bea'
all_pair_names=tuple(old_pairs)+('lmr','fwm','fmr','fbt','fop','fen','renderer','span_tape','module_tape')
assert len(all_pair_names)==28
corpus_bytes=CORPUS.read_bytes();assert sha(corpus_bytes)=='c92e6fa13dbd1f34e3ceb4656ad4c377ffe6f312a8a515ab99b14fcf31035233';corpus=json.loads(corpus_bytes)
prior_direct_raw=gzip.decompress(PRIOR_DIRECT.read_bytes());assert sha(prior_direct_raw)=='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3'
old16=load(PRIOR16,'d397df52d503a83048f7d99ab3f9915bbd785eced0b0cda7ef65da3413a83361')
old17=load(PRIOR17,'79fdfa682dd5af2a4099adbdb2b2ff4bfeb5545c12264682c9be36974fb9a7a7')
leaf=load(LEAF_ENV,'07ae55ad5944987c51ab35ffce3b0b356afe816bb8109b1ddd8b6739b5c52f62')
oprows=load(LEAF_OP_ROWS,'ccf5b64b20d6a6deee8c2217be776ee8f7da4439d46cd3bbef2c2c462155532c')
opbytes=gzip.decompress(LEAF_OP_BYTES.read_bytes());assert sha(opbytes)=='3a0388ee0eceb2b6dcb33dfd4a944642876a29dd0454d890b676ee612f252541'
calls=[];original_compile=builtins.compile
def forbidden(*a,**kw):
    calls.append('hosted original author decision');raise AssertionError(calls[-1])
def compile_guard(source,filename,mode,flags=0,*a,**kw):
    if flags & ast.PyCF_ONLY_AST:return forbidden()
    return original_compile(source,filename,mode,flags,*a,**kw)
from contextlib import nullcontext, ExitStack
from hepta import hia_program as verifier
selected_verifier_calls=[]
def observing_verify(value):
    if selected_verifier_calls:
        return verify_program(value)
    assert type(value) is bytes and sha(value)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
    watched=('_bounded_detached_snapshot','_structure','_primitive_structure','_verify_function')
    counts=dict.fromkeys(watched,0)
    def wrap(key,original):
        def observe(*a,**kw):
            counts[key]+=1
            return original(*a,**kw)
        return observe
    with ExitStack() as stack:
        for key in watched:
            stack.enter_context(patch.object(verifier,key,wrap(key,getattr(verifier,key))))
        checked=verify_program(value)
    assert counts==dict(zip(watched,(0,1,1,126),strict=True)),counts
    selected_verifier_calls.append({'type':'bytes','raw_sha256':sha(value),'canonical_sha256':checked.sha256,'original_calls':counts})
    return checked
# Stage A independent actual root-call order. Only selected original parsing
# is observed; module and later event canonicalization remain original.
root_phase=None;root_trace=[]
original_root_call=root_owner._OriginalSpanTape.from_parser
original_root_witness=root_owner._OriginalSpanTape.witness
original_canonical=source_owner._canonical
original_canonical_tokens=source_owner._canonical_tokens
original_materialize=source_owner.materialize
parse_code=source_owner._parse_source.__code__
def trace_root_call(owner,source,request,result,function_slot,statement_row,label):
    global root_phase
    assert sys._getframe(1).f_code is parse_code and root_phase is None
    tokens=original_root_call(owner,source,request,result,function_slot,statement_row,label)
    root_phase={'label':label,'packet_sha256':sha(request),'result_sha256':sha(result),'tokens':tokens,'order':['native-tape']}
    return tokens
def trace_canonical(native,node):
    assert sys._getframe(1).f_code is not parse_code,'host root canonical selection entered'
    return original_canonical(native,node)
def trace_canonical_tokens(native,tokens):
    if sys._getframe(1).f_code is not parse_code:return original_canonical_tokens(native,tokens)
    assert root_phase is not None and tokens is root_phase['tokens'] and root_phase['order']==['native-tape']
    result=original_canonical_tokens(native,tokens);root_phase['order'].append('native-serializer');return result
def trace_materialize(*a,**kw):
    if sys._getframe(1).f_code is not parse_code:return original_materialize(*a,**kw)
    assert root_phase is not None and root_phase['order']==['native-tape','native-serializer']
    result=original_materialize(*a,**kw);root_phase['node']=result;root_phase['order'].append('independent-AST');return result
def trace_root_witness(owner,tokens,node,canon,chunks,bindings):
    global root_phase
    assert sys._getframe(1).f_code is parse_code and root_phase is not None and tokens is root_phase['tokens'] and node is root_phase['node'] and root_phase['order']==['native-tape','native-serializer','independent-AST']
    original_root_witness(owner,tokens,node,canon,chunks,bindings)
    root_phase['order'].append('independent-token-comparison')
    root_trace.append({k:v for k,v in root_phase.items() if k not in ('tokens','node')});root_phase=None

# Independent live order sentinel. Existing module and root witnesses are retained.
event_phase=None;event_trace=[];binding_controls=[]
def binding_refuses(label,fn):
    try:fn()
    except ValueError as e:binding_controls.append({'label':label,'actual_refusal':str(e)})
    else:raise AssertionError(label)
original_event_plan=root_owner._OriginalExpressionV2Span.plan
original_event_select=root_owner._OriginalSpanTape.selected_event
original_event_serializer=root_owner._canonical_tokens
original_semantic=root_owner.AuthorExpressionImage.plan
original_independent_tokens=root_owner.sw.neutral_ast_tokens
def trace_event_plan(owner,node,*args,**kw):
    global event_phase
    assert event_phase is None
    event_phase={'id':id(node),'order':[]}
    value=original_event_plan(owner,node,*args,**kw)
    assert event_phase['order']==['select','serializer','witness','semantic','select','serializer','witness'],event_phase
    if not event_trace:
        binding_refuses('repeated-original-object',lambda:original_event_select(owner.span_tape,node,args[-1],owner.residual_bindings))
    event_trace.append({k:v for k,v in event_phase.items() if k!='id'});event_phase=None
    return value
def trace_event_select(owner,node,*args,**kw):
    assert event_phase is not None and event_phase['id']==id(node)
    if not event_trace and not event_phase['order']:
        scope,binding=args
        f,stmt,ordinal,n,desc,tag=binding['refs'][id(node)]
        binding_refuses('unknown-synthetic-object',lambda:original_event_select(owner,ast.Name(id='synthetic',ctx=ast.Load()),scope,binding))
        binding_refuses('wrong-original-function-scope',lambda:original_event_select(owner,node,scope+'-wrong',binding))
        binding_refuses('wrong-original-statement-coordinate',lambda:original_event_select(owner,node,scope,{'refs':{id(node):(f,stmt+1,ordinal,n,desc,tag)}}))
        binding_refuses('wrong-original-descriptor-ordinal',lambda:original_event_select(owner,node,scope,{'refs':{id(node):(f,stmt,ordinal+1,n,desc,tag)}}))
        binding_refuses('wrong-original-descriptor-bytes',lambda:original_event_select(owner,node,scope,{'refs':{id(node):(f,stmt,ordinal,n,bytes([desc[0]^1])+desc[1:],tag)}}))
    tokens,row=original_event_select(owner,node,*args,**kw)
    assert event_phase['order'] in ([],['select','serializer','witness','semantic'])
    if 'row' in event_phase:assert event_phase['row']==row
    event_phase['row']=row;event_phase['order'].append('select')
    return tokens,row
def trace_event_serializer(native,tokens):
    assert event_phase is not None and event_phase['order'][-1]=='select'
    r=original_event_serializer(native,tokens);event_phase['order'].append('serializer');return r
def trace_semantic(owner,node,*args,**kw):
    assert event_phase is not None and event_phase['id']==id(node) and event_phase['order']==['select','serializer','witness']
    v=original_semantic(owner,node,*args,**kw);event_phase['order'].append('semantic');return v
def trace_independent_tokens(node):
    if module_phase is not None:
        assert sys._getframe(1).f_code is original_module_canonical.__code__ and module_phase['module_identity']==id(node)
        assert event_phase is None and module_phase['order']==['actual-root-binding','native-serializer']
        module_phase['order'].append('independent-module-token-witness')
    if event_phase is not None:
        # Only the top-level event witness counts; recursive token generation
        # remains the same original independent witness.
        assert sys._getframe(1).f_code is original_event_plan.__code__,'unexpected hosted neutral-token caller during selected event'
        assert event_phase['id']==id(node) and event_phase['order'][-1]=='serializer'
        event_phase['order'].append('witness')
    return original_independent_tokens(node)

# New module selection trace: explicit current immutable captures and exact
# selected serializer before independent old AST token witness.
module_phase=None;module_trace=[];module_captures=[];module_frames=[];module_root_values=[];module_binding_controls=[]
original_module_capture=module_owner._OriginalModuleTape.capture_source
original_module_statement=module_owner._OriginalModuleTape.observe_statement
original_module_canonical=module_owner._OriginalModuleTape.canonicalize
original_module_entry=module_owner._OriginalModuleTape._entry
original_module_roots=module_owner._OriginalModuleTape._root_values
original_module_serializer=module_owner._canonical_tokens
def module_refuses(label,fn):
    try:fn()
    except ValueError as e:module_binding_controls.append({'label':label,'actual_refusal':str(e)})
    else:raise AssertionError(label)
def trace_module_capture(owner,source,lex,header):
    assert sys._getframe(1).f_code is parse_code and not module_captures
    module_refuses('wrong-original-source',lambda:original_module_capture(owner,bytes([source[0]^1])+source[1:],lex,header))
    original_module_capture(owner,source,lex,header)
    module_refuses('duplicate-source-capture',lambda:original_module_capture(owner,source,lex,header))
    module_captures.append({'source_sha256':sha(source),'lex_sha256':sha(lex),'header_sha256':sha(header),'statements':[]})
def trace_module_statement(owner,slot,request,result):
    assert sys._getframe(1).f_code is parse_code and slot==len(module_captures[0]['statements'])+1
    if slot==1:
        module_refuses('wrong-first-statement-slot',lambda:original_module_statement(owner,slot+1,request,result))
        module_refuses('wrong-statement-request',lambda:original_module_statement(owner,slot,bytes([request[0]^1])+request[1:],result))
        module_refuses('wrong-statement-result-geometry',lambda:original_module_statement(owner,slot,request,result[:-1]))
    original_module_statement(owner,slot,request,result)
    if slot==1:module_refuses('duplicate-statement-slot',lambda:original_module_statement(owner,slot,request,result))
    module_captures[0]['statements'].append({'slot':slot,'request_sha256':sha(request),'result_sha256':sha(result)})
def trace_module_roots(owner,span):
    assert module_phase is not None and module_phase['order']==[]
    # Detached copies of the invocation-local native table are refused;
    # original unmodified span object remains the only selected input.
    if not module_trace:
        import copy
        b=copy.copy(span);b.tables=dict(span.tables);k=next(iter(b.tables));b.tables.pop(k)
        module_refuses('missing-native-root-table',lambda:original_module_roots(owner,b))
        b=copy.copy(span);b.tables=dict(span.tables);k=next(iter(b.tables));d,r,rt,h=b.tables[k];b.tables[k]=(d,r,rt,'0'*64)
        module_refuses('wrong-native-root-tape-hash',lambda:original_module_roots(owner,b))
        b=copy.copy(span);b.tables=dict(span.tables);k=next(iter(b.tables));d,r,rt,h=b.tables[k];b.tables[k]=(d,bytes([r[0]^1])+r[1:],rt,h)
        module_refuses('wrong-native-parser-result-hash',lambda:original_module_roots(owner,b))
    roots=original_module_roots(owner,span);assert len(roots)==2782
    module_root_values.append(roots);module_phase['order'].append('actual-root-binding');return roots
def trace_module_entry(owner,p,role,slot):
    assert module_phase is not None and module_phase['order']==['actual-root-binding'] and type(p)is bytes
    calls0=module_phase['entries'];assert (role,slot)==((0,0)if not calls0 else (1,len(calls0)))
    raw,rows,receipt=original_module_entry(owner,p,role,slot);assert receipt['input_sha256']==sha(p)
    calls0.append({'role':role,'slot':slot,'input_sha256':sha(p),'actual_raw_sha256':sha(raw)})
    module_frames[-1][slot]=p
    return raw,rows,receipt
def trace_module_serializer(native,tokens):
    assert module_phase is not None and module_phase['order']==['actual-root-binding'] and len(module_phase['entries'])==127
    v=original_module_serializer(native,tokens);module_phase['order'].append('native-serializer');return v
def trace_module_canonical(owner,native,span,module):
    global module_phase
    assert module_phase is None and len(module_trace)<2
    if module_trace:
        module_refuses('cross-invocation-span-identity',lambda:original_module_canonical(owner,native,object(),module))
        module_refuses('cross-invocation-module-identity',lambda:original_module_canonical(owner,native,span,object()))
    module_phase={'pass_index':len(module_trace),'order':[],'entries':[],'module_identity':id(module)};module_frames.append({})
    raw,chunks=original_module_canonical(owner,native,span,module)
    assert module_phase['order']==['actual-root-binding','native-serializer','independent-module-token-witness'] and len(chunks)==518
    module_trace.append({k:v for k,v in module_phase.items()if k!='module_identity'});module_phase=None
    if len(module_trace)==2:module_refuses('third-module-canonical-pass',lambda:original_module_canonical(owner,native,span,module))
    return raw,chunks

# In 19 mode prohibit the temporary host row byte encoder specifically. The
# independent host rawdoc comparison imported its own reference before patch.
with ExitStack() as selected_patch_stack:
    selected_patch_stack.enter_context(patch.object(old_root_owner._OriginalRootTape,'__enter__',forbidden))
    selected_patch_stack.enter_context(patch.object(source_owner._Expression,'plan',forbidden))
    selected_patch_stack.enter_context(patch.object(root_owner._OriginalExpressionV2Span,'plan',trace_event_plan))
    selected_patch_stack.enter_context(patch.object(root_owner._OriginalSpanTape,'selected_event',trace_event_select))
    selected_patch_stack.enter_context(patch.object(root_owner,'_canonical_tokens',trace_event_serializer))
    selected_patch_stack.enter_context(patch.object(root_owner.AuthorExpressionImage,'plan',trace_semantic))
    selected_patch_stack.enter_context(patch.object(root_owner.sw,'neutral_ast_tokens',trace_independent_tokens))
    selected_patch_stack.enter_context(patch.object(root_owner._OriginalSpanTape,'from_parser',trace_root_call))
    selected_patch_stack.enter_context(patch.object(root_owner._OriginalSpanTape,'witness',trace_root_witness))
    selected_patch_stack.enter_context(patch.object(source_owner,'_canonical',forbidden))
    selected_patch_stack.enter_context(patch.object(new,'_canonical',forbidden))
    selected_patch_stack.enter_context(patch.object(module_owner._OriginalModuleTape,'capture_source',trace_module_capture))
    selected_patch_stack.enter_context(patch.object(module_owner._OriginalModuleTape,'observe_statement',trace_module_statement))
    selected_patch_stack.enter_context(patch.object(module_owner._OriginalModuleTape,'_root_values',trace_module_roots))
    selected_patch_stack.enter_context(patch.object(module_owner._OriginalModuleTape,'_entry',trace_module_entry))
    selected_patch_stack.enter_context(patch.object(module_owner._OriginalModuleTape,'canonicalize',trace_module_canonical))
    selected_patch_stack.enter_context(patch.object(module_owner,'_canonical_tokens',trace_module_serializer))
    selected_patch_stack.enter_context(patch.object(source_owner,'_canonical_tokens',trace_canonical_tokens))
    selected_patch_stack.enter_context(patch.object(source_owner,'materialize',trace_materialize))
    host_renderer_sentinel = selected_patch_stack.enter_context(patch.object(assembly,'_render_assembly_document',side_effect=AssertionError('host renderer entered selected output')))
    selected_patch_stack.enter_context(patch.object(new,'make_residual_expression_author_builder',forbidden))
    selected_patch_stack.enter_context(patch.object(residual_owner.AuthorResidualExpressionImage,'plan',forbidden))
    selected_patch_stack.enter_context(patch.object(new,'verify_program',observing_verify))
    selected_patch_stack.enter_context(patch.object(ast,'parse',forbidden))
    selected_patch_stack.enter_context(patch.object(tokenize,'tokenize',forbidden))
    selected_patch_stack.enter_context(patch.object(tokenize,'generate_tokens',forbidden))
    selected_patch_stack.enter_context(patch.object(builtins,'compile',compile_guard))
    selected_patch_stack.enter_context(patch('hepta.hia_author_canonical_ast.canonical',forbidden))
    selected_patch_stack.enter_context(patch.object(new,'compact_authoring_cfg_native_forwarding',forbidden))
    selected_patch_stack.enter_context(patch.object(new,'fold_authoring_constants_native',forbidden))
    selected_patch_stack.enter_context(patch.multiple(gen.Builder,cast=forbidden,expr=forbidden,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden))
    selected_patch_stack.enter_context(patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden))
    selected_patch_stack.enter_context(patch.object(envelope_owner,'ordered',forbidden) if MODE=='19' else nullcontext())
    result,final_core,actual_author,final_receipt=gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**args)
    assert host_renderer_sentinel.call_count==0
assert len(selected_verifier_calls)==1
assert calls==[] and len(result)==21
# Prior actual results loaded only after the live selected owners completed.
assert root_phase is None and len(root_trace)==2782 and event_phase is None and len(event_trace)==4068
span_receipt=final_receipt['actual_selected_expression_span_tape_receipt']
assert span_receipt['manifest_sha256']==sha(SPAN_TAPE.read_bytes())
w59=load(W59_REPORT,'0571827d7b30e08e62e3545215c450df9f92cc4bd19962597bd7376843ef5693')
frozen=load(W59_CORPUS,w59['frozen_corpus_raw_sha256']);decoder=load(DECODER,w59['frozen_decoder_controls_raw_sha256'])
roots=span_receipt['actual_rows'];events=span_receipt['actual_live_events']
assert len(roots)==2782 and len(events)==4068 and span_receipt['actual_native_expression_node_count']==15575
prior57=load(W57_PRIOR/'ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz','47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e')
parse=result[11]['parse'];assert result[11]==prior57['actual_parser_canonical_receipt'];del prior57
assert len(parse['expressions'])==2782 and len(result[11]['canonical_expression_events'])==4068
pairs=(('actual_tape_sha256','actual_native_span_tape_sha256'),('actual_tape_hex','actual_native_span_tape_hex'),('actual_tape_bytes','actual_native_span_tape_bytes'),('fresh_original_parser_result_sha256','fresh_parser_result_sha256'),('actual_native_nodes','actual_descriptor_nodes'),('actual_token_count','actual_native_tokens'),('actual_serializer_chunks','actual_root_serializer_chunks'),('actual_serializer_canonical_sha256','actual_root_canonical_sha256'))
for i,(a,b,p,t) in enumerate(zip(roots,w59['actual_roots'],parse['expressions'],root_trace,strict=True)):
    assert all(a[k]==b[l] for k,l in pairs),(i,a['label'])
    for k in ('label','ordinal','actual_tape_frame_sha256','actual_native_table_bytes','actual_full_output_sha256','actual_workspace_sha256','guards_input_workspace_tail_exact','output_capacity','workspace_capacity','status'):assert a[k]==b[k],(i,k)
    assert a['label']==p['label']==t['label'] and a['actual_original_parser_request_sha256']==p['packet_sha256']==t['packet_sha256'] and a['fresh_original_parser_result_sha256']==p['actual_output_sha256']==t['result_sha256']
    assert t['order']==['native-tape','native-serializer','independent-AST','independent-token-comparison'] and frozen['root_entries'][i]==[a['label'],a['actual_tape_frame_sha256']]
    assert a['independent_all_descriptor_span_tapes_exact'] and a['independent_old_neutral_tape_exact']
by_coord={tuple(r['coordinate']):r for r in roots}
for i,(a,b,t,e) in enumerate(zip(events,w59['actual_detached_events'],event_trace,result[11]['canonical_expression_events'],strict=True)):
    for k in ('event_index','descriptor_ordinal','root_ordinal','native_span_tape_sha256','actual_selected_native_tape_token_count','actual_canonical_sha256','actual_canonical_bytes'):assert a[k]==b[k],(i,k)
    assert a['before_serializer_chunks']==b['actual_before_serializer_chunks']==e['native_serializer_chunks'] and a['after_serializer_chunks']==b['actual_after_serializer_chunks']
    assert a['actual_canonical_sha256']==e['canonical_ast_sha256'] and a['actual_canonical_bytes']==e['canonical_ast_bytes']
    assert by_coord[(a['function_slot'],a['statement_row'])]['label']==b['root_label'] and t['row']['descriptor_ordinal']==a['descriptor_ordinal']
assert sum(len(x['actual_serializer_chunks']) for x in roots)==2784
assert [(x['label'],len(x['actual_serializer_chunks'])) for x in roots if len(x['actual_serializer_chunks'])!=1]==[('original:next_token:19',2),('original:loan_live:1',2)]
assert sum(len(x['before_serializer_chunks'])+len(x['after_serializer_chunks']) for x in events)==8136
assert sum(x['descriptor_ordinal']==x['root_ordinal'] for x in events)==2097
from hepta.hia_author_cache_native import _invoke as root_invoke
raw_manifest,root_image=root_owner._admit(SPAN_TAPE,sha(SPAN_TAPE.read_bytes()))
owner=root_owner.NativeHiaJsonImage(root_image,root_owner.IMAGE_PIN)
root_control_actual=[];root_positive_actual=[];decoder_actual=[]
source=gen.source_program(byte_word_io=False).encode('ascii')
assert sha(source)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
(OUT/'SPAN-TAPE-ORIGINAL-SOURCE.bin.gz').write_bytes(gzip.compress(source,mtime=0))
def root_packet(i):
    p=parse['expressions'][i]
    return root_owner.wire.frame(bytes.fromhex(p['packet_hex']),bytes.fromhex(p['actual_output_hex']),source)
def checked(packet,cap,wc,positive):
    status,out,work=root_invoke(owner,root_image,packet,cap,wc)
    assert work==b'\x6b'*wc
    if positive:assert 64<=status<=cap and out[status:]==b'\xa5'*(cap-status)
    else:assert status==0xfffffffd and out==b'\xa5'*cap
    return out[:status] if positive else b'',{'status':status,'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(work),'guards_input_workspace_tail_exact':True,'output_capacity':cap,'workspace_capacity':wc}
try:
    owner._bind_manifest_source(root_owner.SOURCE_PIN);owner.admitted_manifest_sha256=sha(raw_manifest)
    for q in frozen['controls']:
        p=bytes.fromhex(q['packet_hex']);assert sha(p)==q['packet_sha256']
        _,receipt=checked(p,q['capacity'],q['workspace'],False);root_control_actual.append({'label':q['label'],'packet_sha256':sha(p),**receipt})
    for q in w59['actual_positive_controls']:
        i=q['root_ordinal_index'];raw,receipt=checked(root_packet(i),q['output_capacity'],q['workspace_capacity'],True)
        assert raw==bytes.fromhex(roots[i]['actual_tape_hex'])
        root_positive_actual.append({'label':q['label'],'root_ordinal_index':i,**receipt})
finally:owner._mapping.close()
assert root_control_actual==w59['actual_native_refusals'] and len(root_control_actual)==44
assert root_positive_actual==w59['actual_positive_controls'] and len(root_positive_actual)==4
i=frozen['detached_decoder_original_root_index'];r=roots[i];assert r['label']==decoder['root_label']
raw=bytes.fromhex(r['actual_tape_hex']);fresh=bytes.fromhex(parse['expressions'][i]['actual_output_hex']);assert sha(raw)==decoder['actual_native_span_tape_sha256']
d=root_owner.wire.decode(raw,fresh)
def refused(label,packet,fn):
    import struct
    try:fn()
    except (ValueError,struct.error) as e:decoder_actual.append({'label':label,'input_sha256':sha(packet),'refused':True,'error':str(e)})
    else:raise AssertionError(label)
for q in decoder['cases']:
    p=bytes.fromhex(q['raw_hex']);assert sha(p)==q['sha256'];refused(q['label'],p,lambda:root_owner.wire.decode(p,fresh))
for label,ordinal in decoder['ordinal_cases']:refused(label,pack(ordinal),lambda:root_owner.wire.relay(d,ordinal))
for q in decoder['descriptor_cases']:
    p=bytes.fromhex(q['raw_result_hex']);assert sha(p)==q['sha256'];refused(q['label'],p,lambda:root_owner.wire.decode(raw,p))
assert decoder_actual==w59['actual_detached_decoder_refusals'] and len(decoder_actual)==22
assert root_owner._admit(SPAN_TAPE,sha(SPAN_TAPE.read_bytes()))==(raw_manifest,root_image)

# Actual first selected module output/old witness complete before historical
# detached expected tape/negative controls are read.
assert module_phase is None and len(module_trace)==2 and len(module_captures)==1 and len(module_frames)==len(module_root_values)==2
assert len(module_captures[0]['statements'])==126 and len(module_binding_controls)==12
module_receipt=final_receipt['actual_selected_module_tape_receipt']
assert module_receipt['manifest_sha256']==sha(MODULE_TAPE.read_bytes()) and module_receipt['actual_native_module_passes']==2 and module_receipt['actual_native_function_splices_each']==126 and module_receipt['actual_native_root_splices_each']==2782
assert module_receipt['actual_original_statement_records']==module_captures[0]['statements']
assert module_receipt['actual_original_source_sha256']==module_captures[0]['source_sha256'] and module_receipt['actual_original_lex_sha256']==module_captures[0]['lex_sha256'] and module_receipt['actual_original_header_sha256']==module_captures[0]['header_sha256']
standalone=load(STAGE_C_REPORT,'6760745ce62f60d199c0f29c51d972dfd919b4280bc486a1ae90efc18e91498f')
mod_frozen=load(STAGE_C_FRESH,'4027708d9236612c9047f49204bf49f613431ff2d8101fa000b751117f36a991')
mod_detached=load(STAGE_C_DETACHED,'0131f4c74c17200974a76fdcfac913b560494ebba12f6951ac84ad7ce9d2493e')
assert module_receipt['passes']==standalone['passes'] and all(len(p['serializer_chunks'])==518 for p in module_receipt['passes'])
assert all(t['order']==['actual-root-binding','native-serializer','independent-module-token-witness'] and len(t['entries'])==127 for t in module_trace)
assert sum(len(p['serializer_chunks'])for p in module_receipt['passes'])==1036
assert sum(len(x['actual_serializer_chunks'])for x in roots)+sum(len(x['before_serializer_chunks'])+len(x['after_serializer_chunks'])for x in events)+1036==11956
for i,frames in enumerate(module_frames):
    assert sha(frames[0])==mod_frozen['module_sha256']
    assert [[k,sha(frames[k]),len(frames[k])]for k in range(1,127)]==mod_frozen['function_packets']
    assert frames==module_frames[0] and module_root_values[i]==module_root_values[0]
# Exact frozen current original module packet mutation roster. Native leaf
# standalone controls are actual new calls on the same explicitly fixed image;
# production output cap unchanged, no earlier fixture outputs selected.
mod_manifest,mod_image=module_owner._admit(MODULE_TAPE,sha(MODULE_TAPE.read_bytes()))
mod_owner=module_owner.NativeHiaJsonImage(mod_image,module_owner.IMAGE_PIN)
mod_neg=[];mod_pos=[]
def checked_module(packet,cap,wc,positive):
    status,out,work=root_invoke(mod_owner,mod_image,packet,cap,wc);assert work==b'\x6b'*wc
    if positive:assert 64<=status<=cap and out[status:]==b'\xa5'*(cap-status)
    else:assert status==0xfffffffd and out==b'\xa5'*cap
    return out[:status]if positive else b'',dict(status=status,input_sha256=sha(packet),full_output_sha256=sha(out),workspace_sha256=sha(work),cap=cap,workspace=wc,input_guards_tail_exact=True)
first_module=module_receipt['passes'][0];module_raw=bytes.fromhex(first_module['module_raw_hex']);function_raw={r['slot']:bytes.fromhex(r['actual_raw_hex'])for r in first_module['functions']}
by_module_packet_sha={sha(p):p for p in module_frames[0].values()}
assert len(by_module_packet_sha)==127
try:
    mod_owner._bind_manifest_source(module_owner.SOURCE_PIN);mod_owner.admitted_manifest_sha256=sha(mod_manifest)
    for q in mod_frozen['negative']:
        p=bytes.fromhex(q['packet_hex']);assert sha(p)==q['packet_sha256'];_,receipt=checked_module(p,q['cap'],q['workspace'],False);mod_neg.append({'label':q['label'],**receipt})
    for digest,cap in mod_frozen['positive']:
        p=by_module_packet_sha[digest];raw,receipt=checked_module(p,cap,16,True)
        import struct
        slot=struct.unpack_from('<Q',p,24)[0];assert raw==(module_raw if slot==0 else function_raw[slot]);mod_pos.append(receipt)
finally:mod_owner._mapping.close()
assert mod_neg==standalone['controls'] and len(mod_neg)==61 and mod_pos==standalone['capacity_positives'] and len(mod_pos)==4
mod_output_controls=[]
# No serializer/native entry, only mechanical decode/validate_refs on
# detached exact original raw override bytes. Exception wording may differ
# from standalone assert-based implementation; refusal set must be exact.
with ExitStack() as detached_stack:
    detached_stack.enter_context(patch.object(module_owner,'_canonical_tokens',forbidden))
    detached_stack.enter_context(patch.object(module_owner,'_invoke',forbidden))
    for q in mod_detached:
        raw=module_raw if q['module_override_hex'] is None else bytes.fromhex(q['module_override_hex'])
        funcs=dict(function_raw);funcs.update({int(k):bytes.fromhex(v)for k,v in q['function_overrides'].items()})
        for k in q['missing_slots']:funcs.pop(k)
        try:
            mr=module_owner.wire.decode(raw,0,0)
            fr={k:module_owner.wire.decode(v,1,k)for k,v in funcs.items()}
            module_owner.wire.validate_refs(mr,fr,module_root_values[0])
        except (ValueError,struct.error) as e:mod_output_controls.append({'label':q['label'],'status':'REFUSED_BEFORE_SERIALIZER','actual_refusal':str(e)})
        else:raise AssertionError(('detached malformed output admitted',q['label']))
assert len(mod_output_controls)==21 and [r['label']for r in mod_output_controls]==[r['label']for r in standalone['detached_output_refusals']]
assert module_owner._admit(MODULE_TAPE,sha(MODULE_TAPE.read_bytes()))==(mod_manifest,mod_image)

# Fresh selected native byte receipts exist before detached historical controls.
postfold=final_receipt['actual_live_postfold_native_byte_receipt'];rows=postfold['actual_rows'];rows_raw=pack(rows)
assert len(rows)==postfold['actual_total_fragments']==21033 and sha(rows_raw)==postfold['actual_rows_raw_sha256']=='4333dbd29207ec7441ec478cb00ee57e27713de03ebe230f638c2c64cc8524e4'
assert postfold['actual_native_fragment_counts']=={'fbt':1520,'fop':8057,'fen':11456} and postfold['actual_native_fragment_bytes']=={'fbt':380073,'fop':725603,'fen':65238}
assert postfold['prior_packets_or_output_bytes_used_to_construct_selected_output'] is False and postfold['postfold_graph_materialization_removed'] is False
pieces=[];cursor=0
for n in rows:
    out=bytes.fromhex(n['actual_output_hex']);packet=bytes.fromhex(n['packet_hex'])
    assert sha(out)==n['actual_output_sha256'] and sha(packet)==n['packet_sha256'] and n['actual_status']==n['actual_output_bytes']==len(out)>0 and n['raw_offset']==cursor
    assert n['all_guards_input_workspace_tail_exact'] is True and sha(out+bytes([n['output_fill']])*(n['output_capacity']-len(out)))==n['actual_full_output_sha256'] and sha(bytes([n['workspace_fill']])*n['workspace_capacity'])==n['actual_workspace_sha256']
    pieces.append(out);cursor+=len(out)
assert b''.join(pieces)==final_core and len(final_core)==1170914 and verify_program(final_core).canonical_bytes==final_core and sha(final_core)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
assert len(actual_author)==468872 and sha(actual_author)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35' and assembly.assemble_program(actual_author).canonical_bytes==final_core and verify_program(assembly.assemble_program(actual_author).canonical_bytes).canonical_bytes==final_core
# Detached prior bytes and controls ONLY after selected actual output.
prior_postfold=PROOF_ROOT/'hia-wave47-live-postfold-native-final-prep/actual-overlay312'
prior_rows=(prior_postfold/'POSTFOLD-ROWS.json.gz').read_bytes();assert sha(prior_rows)=='ab9eed1bbd09517c8ec750796b12f54d3e5335d2638b15a3674ffdb632a0a34b' and gzip.decompress(prior_rows)==rows_raw
control_rows=actual_controls(PROOF_ROOT,final_pairs);control_raw=pack(control_rows)
prior_controls=(prior_postfold/'POSTFOLD-CONTROLS.json.gz').read_bytes();assert sha(prior_controls)=='531456818898329a04eba274c6e32279201c701565fcafb413ff385d148ad9ab' and gzip.decompress(prior_controls)==control_raw
assert sha(control_raw)=='7850c179590461b165b44e61623253d3c4319cb73714d23fc69d65901c68ab18'
assert gzip.decompress((prior_postfold/'ACTUAL-FINAL-CORE.json.gz').read_bytes())==final_core and gzip.decompress((prior_postfold/'ACTUAL-FINAL-AUTHOR.hepta.gz').read_bytes())==actual_author
assert final_receipt['fixed_link_selected'] is False and final_receipt['runtime_execution'] is False and final_receipt['matching_current_cold'] is False
renderer_controls=[]
renderer_admitted=flat_final_owner._admit_renderer(RENDERER,flat_final_owner._RENDER_MANIFEST);renderer=installed_renderer(str(RENDERER))
# Existing installed_renderer mapping is cache-owned; detached scope must not close it.
assert ctypes.string_at(renderer._image_address,renderer._image_size)==renderer_admitted[1]
with patch.object(assembly,'_render_assembly_document',side_effect=AssertionError('host renderer entered detached native formatting control')) as control_sentinel:
    for name,wire,kw in [('truncated-final-wire',final_core[:-1],{}),('invalid-utf8',b'\xff',{}),('duplicate-key',b'{"schema":"hepta.hia.program.v9","schema":"hepta.hia.program.v9"}',{}),('node-budget-one',final_core,{'max_nodes':1}),('depth-budget-zero',final_core,{'max_depth':0}),('unknown-format-root',b'{}',{})]:
        try:renderer.render(wire,**kw)
        except (ValueError,OverflowError) as e:renderer_controls.append({'name':name,'input_sha256':sha(wire),'input_bytes':len(wire),'limits':kw,'type':type(e).__name__,'message':str(e)})
        else:raise AssertionError(name)
    assert control_sentinel.call_count==0
assert ctypes.string_at(renderer._image_address,renderer._image_size)==renderer_admitted[1] and flat_final_owner._admit_renderer(RENDERER,flat_final_owner._RENDER_MANIFEST)==renderer_admitted
w42raw=(PROOF_ROOT/'hia-wave42-final-native-assembly-renderer/REPORT.json').read_bytes();assert sha(w42raw)=='3d65ff3fac574569c60c5cef830507b9796eba555367c1d3b92b22cf11ee592c'
assert len(renderer_controls)==6 and renderer_controls==json.loads(w42raw)['native_format_refusals']

polarity=result[19];assert polarity['native_calls']==111 and polarity['static_polarity_decided_by_native'] is True and polarity['condition_identity_relayed'] is True and polarity['runtime_condition_evaluated'] is False
assert polarity['actual_residual_output_bytes_relayed'] is True and len(polarity['events'])==111
assert sha(POLARITY.read_bytes())==polarity['manifest_sha256']
expected={(r['function'],r['descriptor']['statement_row'],r['descriptor']['node'],r['descriptor']['totality_node'],r['tail_index']):r for r in corpus['actual_rows']}
seen=[];exact_cases=[]
for event in polarity['events']:
    key=(event['function'],event['statement_row'],event['node'],event['totality_node'],event['tail_index']);r=expected[key];assert key not in seen;seen.append(key)
    actual=bytes.fromhex(event['actual_residual_output_hex']);frame=bytes.fromhex(event['frame_hex']);value=bytes.fromhex(event['actual_output_hex'])
    assert sha(actual)==event['actual_residual_output_sha256']==r['native_residual_actual_output_sha256'] and frame[96:]==actual
    assert frame.hex()==r['source_frame_hex'] and sha(frame)==event['frame_sha256']==r['source_frame_sha256']
    assert value.hex()==r['expected_output_hex'] and sha(value)==event['actual_output_sha256']==r['expected_output_sha256']
    assert (event['condition'],event['calc_role'],event['done_role'],event['selected_then'],event['selected_else'])==(r['condition'],r['calc_role'],r['done_role'],r['expected_then'],r['expected_else'])
    assert event['native_return']==64;exact_cases.append({'corpus_row':r['row'],'original_branch_pair':r['original_branch_pair'],'actual_residual_output_sha256':sha(actual),'actual_frame_sha256':sha(frame),'actual_output_sha256':sha(value)})
assert len(seen)==len(expected)==111 and set(seen)==set(expected)
assert [x['original_branch_pair'] for x in exact_cases]==sorted(x['original_branch_pair'] for x in exact_cases)
raw,folded,names,tr,mr,er,jr,lr,fr,cr,layout,native,branch,action,residual,operation,envelope=result[:17]
legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
old_expr=old16['actual_legacy_seven']['expression_receipt']
return_receipt=result[18];graph_receipt=result[20]
v2_comparison=compare_v2(PROOF_ROOT,er,return_receipt,old_expr)
graph_comparison=compare_graph(PROOF_ROOT,graph_receipt,lr,fr,cr,final_core)
final_typed_comparison=compare_final_typed_graph_output(PROOF_ROOT,final_core,actual_author,postfold)
# Old expression provenance substitution only for detached prior projection,
# after every actual v2 expression/return event was compared exactly.
legacy_compatible={**legacy,'expression_receipt':old_expr}
for k,v in [('actual_legacy_seven',legacy_compatible),('actual_layout_receipt',layout),('actual_parser_canonical_receipt',native),('actual_branch_receipt',branch),('actual_statement_action_receipt',action),('actual_residual_receipt',residual)]:assert json.loads(pack(v))==old16[k],k
assert json.loads(pack(operation))==old17['actual_operation_receipt']
assert envelope['records']==leaf['actual_native_records'] and envelope['actual_native_fragments']==5584
for h,b in envelope['actual_packet_or_untouched_op_parts_hex_by_sha256'].items():
    assert b==leaf['actual_packet_or_untouched_op_parts_hex_by_sha256'][h]
selected=bytes.fromhex(envelope['selected_raw_core_hex'])
assert len(selected)==1434188 and sha(selected)==envelope['selected_raw_core_sha256']=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95' and json.loads(selected)==raw
assert verify_program(raw).sha256==old17['original_raw_core_sha256'] and verify_program(folded).sha256==old17['original_final_core_sha256'] and sha(render_assembly(folded).encode())==old17['original_final_author_sha256']
json_receipt=None
if MODE=='19':
    json_receipt=result[17];assert json_receipt['records']==oprows and json_receipt['actual_events']==9052 and json_receipt['actual_emitted_fragments']==8227 and json_receipt['actual_reuse_no_row']==825
    # Exact actual op native fragments independently regrouped by function/block
    # using immutable leaf bytes and native output extents, no JSON row encoding.
    from collections import defaultdict
    groups=defaultdict(list);off=0
    for row in oprows:
        n=row['output_bytes'];b=opbytes[off:off+n];assert sha(b)==row['actual_output_sha256'];off+=n
        if n:groups[(row['function'],row['block'])].append(b)
    assert off==len(opbytes)
    comma=bytes.fromhex(next(x['actual_fragment_hex'] for x in envelope['records'] if x['label'].endswith('-comma')));assert comma==b','
    totalrows=0
    for x in envelope['records']:
        if 'unchanged_existing_op_rows_part' not in x:continue
        f,bid,_=x['label'].split(':');rs=groups.pop((f,bid),[]);totalrows+=len(rs);body=comma.join(rs);p=x['unchanged_existing_op_rows_part'];assert sha(body)==p['sha256'] and len(body)==p['bytes'] and body.hex()==envelope['actual_packet_or_untouched_op_parts_hex_by_sha256'][p['sha256']]
    assert totalrows==8227 and not groups
# Independent ordinary source only after selected host fallback sentinels restored.
with patch.object(old_root_owner._OriginalRootTape,'__enter__',forbidden),patch.object(root_owner._OriginalSpanTape,'__enter__',forbidden),patch.object(root_owner,'NativeHiaJsonImage',forbidden),patch.object(module_owner._OriginalModuleTape,'__enter__',forbidden),patch.object(module_owner,'NativeHiaJsonImage',forbidden),patch.object(module_owner,'_admit',forbidden):
    ordinary,ordinary_names=gen.document(compact=False);assert ordinary==raw and ordinary_names==names and gen.document()[0]==folded and render_assembly(folded).encode()==actual_author
negative=[];negative_pair=[]
from hepta import hia_author_operation_json_native as json_owner
with patch.object(old_root_owner._OriginalRootTape,'__enter__',forbidden),patch.object(module_owner._OriginalModuleTape,'__enter__',forbidden),patch.object(module_owner,'NativeHiaJsonImage',forbidden),patch.object(root_owner._OriginalSpanTape,'__enter__',forbidden),patch.object(root_owner,'NativeHiaJsonImage',forbidden),patch.object(source_owner._Native,'__enter__',forbidden),patch.object(action_owner.AuthorStatementActionImage,'__enter__',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'__enter__',forbidden),patch.object(operation_owner.AuthorOperationRecordImage,'__enter__',forbidden),patch.object(envelope_owner.AuthorEnvelopeImage,'__enter__',forbidden),patch.object(json_owner.AuthorOperationJsonImage,'__enter__',forbidden),patch.object(polarity_owner.AuthorShortCircuitPolarityImage,'__enter__',forbidden),patch.object(format_owner._Leaf,'__enter__',forbidden),patch.object(graph_owner._Leaf,'__enter__',forbidden),patch.object(v2_owner.OriginalExpressionV2,'__enter__',forbidden),patch.object(flat_final_owner,'installed_renderer',forbidden):
    for k in all_pair_names:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**bad)
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
    for base in ('expression','polarity','lmr','fwm','fmr','fbt','fop','fen','renderer','span_tape','module_tape'):
        for keys in ((base+'_manifest',),(base+'_manifest_sha256',),(base+'_manifest',base+'_manifest_sha256')):
            bad={**args,**dict.fromkeys(keys,None)}
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**bad)
            except (ValueError,TypeError,OSError) as e:negative_pair.append({'profile':base,'missing':list(keys),'error':type(e).__name__})
            else:raise AssertionError(keys)
    version_refusals=[]
    old_v1_args={**args,'expression_manifest':Path(old_v1_expression['manifest']),'expression_manifest_sha256':old_v1_expression['manifest_sha256']}
    try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**old_v1_args)
    except (ValueError,TypeError,OSError) as e:version_refusals.append({'profile':'common-v2','wrong_version':'v1','error':type(e).__name__})
    else:raise AssertionError('wrong v1 expression accepted by v2')
    old_direct_args={k+'_manifest':args[k+'_manifest'] for k in old_pairs if k!='polarity'}
    old_direct_args.update({k+'_manifest_sha256':args[k+'_manifest_sha256'] for k in old_pairs if k!='polarity'})
    try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes(**old_direct_args)
    except (ValueError,TypeError,OSError) as e:version_refusals.append({'profile':'old-v1','wrong_version':'v2','error':type(e).__name__})
    else:raise AssertionError('wrong v2 expression accepted by old v1')
    # Additional fixed root manifest tuple/source/image refusals. Temporary
    # mutated bytes are never mapped. The existing common mapping sentinels
    # (plus the new root owner) remain active throughout.
    import tempfile
    root_admission_controls=[]
    with tempfile.TemporaryDirectory(prefix='root-admission-') as td:
        d=Path(td);bad_tuple=d/'bad-tuple.json';manifest=json.loads(SPAN_TAPE.read_bytes());manifest['standalone_report_raw_sha256']='0'*64;bad_tuple.write_bytes(pack(manifest))
        bad={**args,'span_tape_manifest':bad_tuple,'span_tape_manifest_sha256':sha(bad_tuple.read_bytes())}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**bad)
        except ValueError as e:root_admission_controls.append({'profile':'root-tape','case':'wrong-fixed-manifest-tuple','actual_error':str(e),'mutated_sha256':sha(bad_tuple.read_bytes())})
        else:raise AssertionError('wrong root manifest tuple accepted')
        bad_image=d/root_owner.IMAGE_NAME;image=bytearray((SPAN_TAPE.parent/root_owner.IMAGE_NAME).read_bytes());image[0]^=1;bad_image.write_bytes(image);same_manifest=d/'manifest.json';same_manifest.write_bytes(SPAN_TAPE.read_bytes())
        bad={**args,'span_tape_manifest':same_manifest}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**bad)
        except ValueError as e:root_admission_controls.append({'profile':'root-tape','case':'wrong-fixed-image-bytes','actual_error':str(e),'mutated_sha256':sha(bad_image.read_bytes())})
        else:raise AssertionError('wrong root image accepted')
        bad_source=d/'mutated.hepta';src=bytearray(root_owner.SOURCE.read_bytes());src[-1]^=1;bad_source.write_bytes(src)
        with patch.object(root_owner,'SOURCE',bad_source):
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**args)
            except ValueError as e:root_admission_controls.append({'profile':'root-tape','case':'wrong-fixed-source-bytes','actual_error':str(e),'mutated_sha256':sha(bad_source.read_bytes())})
            else:raise AssertionError('wrong root source accepted')
    assert len(root_admission_controls)==3
    # New fixed module manifest tuple/source/image refusals under all mapping sentinels.
    module_admission_controls=[]
    with tempfile.TemporaryDirectory(prefix='module-admission-') as td:
        d=Path(td);bad_tuple=d/'bad-tuple.json';manifest=json.loads(MODULE_TAPE.read_bytes());manifest['standalone_report_raw_sha256']='0'*64;bad_tuple.write_bytes(pack(manifest))
        bad={**args,'module_tape_manifest':bad_tuple,'module_tape_manifest_sha256':sha(bad_tuple.read_bytes())}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**bad)
        except ValueError as e:module_admission_controls.append({'profile':'module-tape','case':'wrong-fixed-manifest-tuple','actual_error':str(e),'mutated_sha256':sha(bad_tuple.read_bytes())})
        else:raise AssertionError('wrong module manifest tuple accepted')
        image_path=d/module_owner.IMAGE_NAME;image=bytearray((MODULE_TAPE.parent/module_owner.IMAGE_NAME).read_bytes());image[0]^=1;image_path.write_bytes(image);same=d/'manifest.json';same.write_bytes(MODULE_TAPE.read_bytes())
        bad={**args,'module_tape_manifest':same}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**bad)
        except ValueError as e:module_admission_controls.append({'profile':'module-tape','case':'wrong-fixed-image-bytes','actual_error':str(e),'mutated_sha256':sha(image_path.read_bytes())})
        else:raise AssertionError('wrong module image accepted')
        bad_source=d/'mutated.hepta';src=bytearray(module_owner.SOURCE.read_bytes());src[-1]^=1;bad_source.write_bytes(src)
        with patch.object(module_owner,'SOURCE',bad_source):
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape(**args)
            except ValueError as e:module_admission_controls.append({'profile':'module-tape','case':'wrong-fixed-source-bytes','actual_error':str(e),'mutated_sha256':sha(bad_source.read_bytes())})
            else:raise AssertionError('wrong module source accepted')
    assert len(module_admission_controls)==3

    module_profile_refusals=[]
    inner={k:v for k,v in args.items() if k.split('_manifest')[0] not in ('fbt','fop','fen','renderer')}
    for label,other in (
        ('module-without-span',{'span_tape_manifest':None,'span_tape_manifest_sha256':None}),
        ('module-conflicts-root-only',{'root_tape_manifest':OLD_ROOT_TAPE,'root_tape_manifest_sha256':sha(OLD_ROOT_TAPE.read_bytes())}),
    ):
        try:new._document_original_source_layout_envelope(gen,source=source,verify_selected_bytes=True,return_adaptation_v2=True,**{**inner,**other})
        except ValueError as e:module_profile_refusals.append({'label':label,'actual_refusal':str(e)})
        else:raise AssertionError(label)
    assert len(module_profile_refusals)==2
assert calls==[] and len(negative)==28 and len(negative_pair)==33 and len(version_refusals)==2
# Detached wrong closed graph refusal before any semantic or materializer mapping.
wrong_graph_failures=[]
with patch.multiple(graph_owner,NativeHiaJsonImage=forbidden),patch.multiple(live_owner,NativeHiaJsonImage=forbidden),patch.multiple(forward_owner,NativeHiaJsonImage=forbidden),patch.multiple(fold_owner,NativeHiaJsonImage=forbidden):
    # Final folded graph is verified but outside the fixed original precompact input.
    graph_args={k:args[k] for role in ('liveness','forward','fold','lmr','fwm','fmr') for k in (role+'_manifest',role+'_manifest_sha256')}
    try:graph_owner._materialize_closed_original_graph(final_core,**graph_args)
    except ValueError as e:wrong_graph_failures.append({'profile':'graph-materialization','wrong_closed_graph':True,'error':str(e)})
    else:raise AssertionError('wrong graph accepted')
assert len(wrong_graph_failures)==1 and not calls
old_negative=[x for x in negative if x['pin'] in old_pairs]
old_negative_pair=[{'missing':x['missing'][0],'error':x['error']} for x in negative_pair if x['profile']=='polarity' and len(x['missing'])==1]
assert len(old_negative)==19 and len(old_negative_pair)==2
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        path=Path(m.__file__).resolve();assert path.is_relative_to(P/'hepta'),(n,path)
for n,m in sys.modules.items():
    if (n=='tools' or n.startswith('tools.')) and getattr(m,'__file__',None):
        assert Path(m.__file__).resolve().is_relative_to(R/'tools'),(n,m.__file__)
assert not any(n.startswith('experiments.hia_hcl2') for n in sys.modules)
report={'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_'+MODE,'actual_legacy_seven':legacy_compatible,'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':action,'actual_residual_receipt':residual,'actual_operation_receipt':operation,'actual_envelope_receipt':envelope,'actual_operation_json_receipt':json_receipt,'prior17_exact':True,'actual_native_envelope_leaf_bytes_exact':True,'actual_native_operation_json_leaf_exact':MODE=='19','selected_raw_core_bytes':len(selected),'selected_raw_core_sha256':sha(selected),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'negative_pins':[x for x in old_negative if x['pin']!='polarity'],'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
report['selected_immutable_byte_verifier']=selected_verifier_calls[0];report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES'
b=pack(report);assert b==prior_direct_raw,'all compatible prior selected19 immutable-byte receipt fields exact after truthful v2 provenance comparison'
(OUT/'INDEPENDENT-PRIOR19-PROJECTION.json.gz').write_bytes(gzip.compress(b,mtime=0))
fixed_joint_comparison=compare_fixed_joint(PROOF_ROOT,report,polarity)
actual_common_author={**report,'status':'ACTUAL_COMMON_FLAT_AUTHOR_V2_POLARITY_TYPED_GRAPH','actual_legacy_seven':legacy,'actual_return_adaptation_receipt':return_receipt,'actual_new_polarity_receipt':polarity,'actual_graph_materialization_receipt':graph_receipt,'actual_prior_projection_comparison_only':True,'actual_v2_comparison':v2_comparison,'actual_graph_comparison':graph_comparison,'actual_fixed_joint_comparison':fixed_joint_comparison}
actual_author_raw=pack(actual_common_author);(OUT/'ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz').write_bytes(gzip.compress(actual_author_raw,mtime=0))
assert branch['condition_or_polarity_decided_by_native'] is False
report={'status':'ACTUAL_SELECTED19_IMMUTABLE_BYTES_AND_NATIVE_SHORT_CIRCUIT_POLARITY_PASS','actual_old19_report_raw_sha256':sha(b),'actual_old19_report_exact':True,'old_branch_layout_condition_or_polarity_decided_by_native':False,'old_branch_layout_receipt_unchanged':True,'actual_new_polarity_receipt':polarity,'actual_original_projected_frame_output_exact_cases':exact_cases,'actual_polarity_native_calls':111,'actual_distinct_original_short_visits':82,'excluded_fixed_statement_pairs':569,'actual_frozen_corpus_sha256':sha(corpus_bytes),'new_actual_residual_payload_observed_not_projection':True,'selected_immutable_byte_verifier':selected_verifier_calls[0],'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'selected_raw_core_sha256':sha(selected),'negative_pins':old_negative,'new_pair_presence_refusals':old_negative_pair,'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
b=pack(report)
prior2264=gzip.decompress((PROOF_ROOT/'hia-static-branch-polarity-live-prep/actual-live-proof/REPORT.json.gz').read_bytes());assert sha(prior2264)=='b4db79b79ac7f9806d24454718596b920f6bc67890beaef5c88167ed82181b9d' and b==prior2264
report['status']='PASS_ACTUAL_EXPLICIT_COMMON_FLAT_ORIGINAL_AUTHOR_V2_POLARITY_GRAPH_LIVE_FINAL_NATIVE_BYTES'
# Old v1 expression receipt appears only in the explicit prior comparison,
# never misattributed as actual v2 output provenance.
del report['actual_old19_report_exact'];report['independent_old19_projection_exact']=True
report['actual_prior_2264_compatible_projection_exact_after_v2_comparison']=True
report['actual_common_author_receipts_raw_sha256']=sha(actual_author_raw)
report['actual_common_author_receipts_gzip_sha256']=sha((OUT/'ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz').read_bytes())
report['actual_v2_comparison']=v2_comparison
report['actual_graph_comparison']=graph_comparison
report['actual_fixed_joint_comparison']=fixed_joint_comparison
report['actual_typed_final_comparison']=final_typed_comparison
report['actual_expression_version_refusals']=version_refusals
report['actual_wrong_closed_graph_refusals']=wrong_graph_failures
report['actual_live_postfold_receipt']={k:v for k,v in postfold.items() if k!='actual_rows'}
report['actual_final_renderer_receipt']=final_receipt['actual_renderer_receipt']
report['actual_detached_renderer_controls']=renderer_controls
report['actual_all_manifest_pin_refusals']=negative
report['actual_all_required_pair_refusals']=negative_pair
report['actual_postfold_rows_raw_sha256']=sha(rows_raw)
report['actual_postfold_controls_raw_sha256']=sha(control_raw)
report['actual_host_renderer_sentinel_calls']=host_renderer_sentinel.call_count
report['independent_prior_2267_rows_controls_final_outputs_exact']=True
report['fixed_link_selected']=False
report['actual_source_support_sha256']=SUPPORT_SHA
report['actual_package_scope']=STAGE_SCOPE
(OUT/'POSTFOLD-ROWS.json.gz').write_bytes(gzip.compress(rows_raw,mtime=0))
(OUT/'POSTFOLD-CONTROLS.json.gz').write_bytes(gzip.compress(control_raw,mtime=0))
(OUT/'ACTUAL-FINAL-CORE.json.gz').write_bytes(gzip.compress(final_core,mtime=0))
(OUT/'ACTUAL-FINAL-AUTHOR.hepta.gz').write_bytes(gzip.compress(actual_author,mtime=0))
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(gzip.compress(selected,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':sys.version,'overlay_only':STAGE_SCOPE=='source-overlay','actual_package_scope':STAGE_SCOPE,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n')
print('PASS',MODE,sha(b),'envelope',envelope['actual_native_fragments'],'native operation records',operation['actual_events'],'native op JSON',json_receipt['actual_emitted_fragments'] if json_receipt else 0)

assert len(binding_controls)==6
span_report={'status':'PASS_ACTUAL_STAGE_B_LIVE_ORIGINAL_INTERIOR_SPAN_TAPE','actual_span_receipt':span_receipt,'actual_root_trace':root_trace,'actual_live_event_trace':event_trace,'actual_live_binding_refusals':binding_controls,'actual_detached_native_refusals':root_control_actual,'actual_detached_positive_controls':root_positive_actual,'actual_detached_decoder_refusals':decoder_actual,'actual_span_manifest_pin_refusals':[x for x in negative if x['pin']=='span_tape'],'actual_span_required_pair_refusals':[x for x in negative_pair if x['profile']=='span_tape'],'actual_span_tuple_source_image_refusals':root_admission_controls,'actual_original_source_raw_sha256':sha(source),'actual_W59_standalone_raw_sha256':'0571827d7b30e08e62e3545215c450df9f92cc4bd19962597bd7376843ef5693','actual_common_report_raw_sha256':sha(b),'actual_source_support_sha256':SUPPORT_SHA,'actual_package_scope':STAGE_SCOPE,'actual_original_host_root_event_fallback_calls':0,'all_original_common_qualifier_checks_executed':True,'old_full_module_tape_remains_unchanged':False,'current_cold_admission':False,'default_changed':False,'runtime_execution':False}
rr=pack(span_report);(OUT/'SPAN-TAPE-REPORT.json.gz').write_bytes(gzip.compress(rr,mtime=0))
print('PASS_STAGE_B',sha(rr),'roots',len(roots),'events',len(events))

prior_W60=load(W60_PRIOR/'REPORT.json.gz','4293e31e4f8b3da880deba1a766b8f59abd04097b37d3db97c309c183e8890c2')
prior_span=load(W60_PRIOR/'SPAN-TAPE-REPORT.json.gz','50e7c142c57af3f6567f422b526da4f32e9ab32c45d530d8c808dd10b5bb31ac')
for current,prior in ((report,prior_W60),(span_report,prior_span)):
    assert prior['actual_source_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380' and prior['actual_package_scope']=='source-overlay'
    assert current['actual_source_support_sha256']==SUPPORT_SHA and current['actual_package_scope']==STAGE_SCOPE
provenance_keys=('actual_source_support_sha256','actual_package_scope')
assert {k:v for k,v in report.items() if k not in ('actual_all_manifest_pin_refusals','actual_all_required_pair_refusals',*provenance_keys)}=={k:v for k,v in prior_W60.items() if k not in ('actual_all_manifest_pin_refusals','actual_all_required_pair_refusals',*provenance_keys)}
assert [x for x in report['actual_all_manifest_pin_refusals'] if x['pin']!='module_tape']==prior_W60['actual_all_manifest_pin_refusals']
assert [x for x in report['actual_all_required_pair_refusals'] if x['profile']!='module_tape']==prior_W60['actual_all_required_pair_refusals']
assert {k:v for k,v in span_report.items()if k not in ('actual_common_report_raw_sha256','old_full_module_tape_remains_unchanged',*provenance_keys)}=={k:v for k,v in prior_span.items()if k not in ('actual_common_report_raw_sha256','old_full_module_tape_remains_unchanged',*provenance_keys)}
module_report={'status':'PASS_ACTUAL_STAGE_C_LIVE_ORIGINAL_MODULE_NEUTRAL_SKELETON','actual_module_receipt':module_receipt,'actual_module_trace':module_trace,'actual_original_captures':module_captures,'actual_live_binding_refusals':module_binding_controls,'actual_module_manifest_pin_refusals':[x for x in negative if x['pin']=='module_tape'],'actual_module_required_pair_refusals':[x for x in negative_pair if x['profile']=='module_tape'],'actual_module_tuple_source_image_refusals':module_admission_controls,'actual_module_profile_refusals':module_profile_refusals,'actual_detached_native_refusals':mod_neg,'actual_detached_capacity_positives':mod_pos,'actual_detached_output_refusals':mod_output_controls,'actual_standalone_report_raw_sha256':'6760745ce62f60d199c0f29c51d972dfd919b4280bc486a1ae90efc18e91498f','actual_prior_W60_span_raw_sha256':'50e7c142c57af3f6567f422b526da4f32e9ab32c45d530d8c808dd10b5bb31ac','actual_current_common_raw_sha256':sha(b),'actual_current_span_raw_sha256':sha(rr),'actual_source_support_sha256':SUPPORT_SHA,'actual_package_scope':STAGE_SCOPE,'all_original_common_qualifier_checks_executed':True,'selected_module_neutral_tape_native':True,'original_AST_semantic_Builder_retained':True,'current_cold_admission':False,'default_changed':False,'runtime_execution':False}
mr=pack(module_report);(OUT/'MODULE-TAPE-REPORT.json.gz').write_bytes(gzip.compress(mr,mtime=0))
print('PASS_STAGE_C_LIVE',sha(mr),'module passes',2,'functions/root splices each',126,2782)
