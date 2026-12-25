"""Detached exact common flat v2/polarity/native graph/final source and installed qualifier."""

if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize,struct
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,OPERATION,ENVELOPE,OPJSON,PRIOR16,PRIOR17,LEAF_ENV,LEAF_OP_ROWS,LEAF_OP_BYTES,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:18])
MODE=sys.argv[18];assert len(sys.argv)==67
POLARITY,CORPUS,PRIOR_DIRECT,PROOF_ROOT,FBT,FOP,FEN,RENDERER,V2,LMR,FWM,FMR=map(lambda x:Path(x).resolve(),sys.argv[19:31])
SUPPORT_SHA=sys.argv[31];assert len(SUPPORT_SHA)==64
SPAN_TAPE,W59_REPORT,W59_CORPUS,W57_PRIOR=map(lambda x:Path(x).resolve(),sys.argv[32:36])
DECODER=Path(sys.argv[37]).resolve()
MODULE_TAPE,STAGE_C_REPORT,STAGE_C_FRESH,STAGE_C_DETACHED,W60_PRIOR,OLD_ROOT_TAPE=map(lambda x:Path(x).resolve(),sys.argv[38:44])
EXPRESSION_ROUTE,W57_RESIDUAL,W64_REPORT,W61_PRIOR,W64_CORPUS=map(lambda x:Path(x).resolve(),sys.argv[44:49])
SIGNATURE_TABLE,TYPED_REQUEST,MODE0_CONTROLS,MODE0_REPORT,MODE2_CORPUS,MODE2_REPORT,W67_PRIOR=map(lambda x:Path(x).resolve(),sys.argv[49:56])
TOTALITY_PROJECTOR,TOTALITY_DETACHED,TOTALITY_CONTROLS=map(lambda x:Path(x).resolve(),sys.argv[56:59])
FORMAL_MANIFEST,FORMAL_CONTROLS,FORMAL_STANDALONE,W69_PRIOR=map(lambda x:Path(x).resolve(),sys.argv[59:63])
STATEMENT_ROUTE,STATEMENT_ROUTE_DETACHED,STATEMENT_ROUTE_CONTROLS=map(lambda x:Path(x).resolve(),sys.argv[63:66])
NE_MANIFEST=Path(sys.argv[66]).resolve()
STAGE_SCOPE=sys.argv[36];assert STAGE_SCOPE in ('source-overlay','candidate-source','candidate-installed')
O=None
assert MODE=='19' and sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
# Future insertion follows original OUT.mkdir() and uses a separate sibling ledger.
import time as diag_time,os as diag_os,gc as diag_gc
DIAG_KEYS=('name_emit_pack','name_emit_gzip_write','name_emit_gzip_flush','name_emit_file_flush','name_emit_fsync','name_capture_new_wrapper','name_capture_old_wrapper','name_capture_detached_wrapper','name_native_new','name_native_old','name_native_detached','name_project_original','name_trace_project_total','name_joint_project_total','w79_append_pack','w79_append_write','w79_append_file_flush','w79_append_file_fsync','w79_append_dir_fsync','prior_load_read','prior_load_decompress','prior_load_parse','old_compatible_pack','old_compatible_parse','compare_v2','compare_graph','compare_final_typed','old19_pack','old19_gzip','old19_write','fixed_joint_compare','common_author_pack','common_author_gzip','common_author_write','persist_source_write','persist_source_flush','persist_source_fsync','final_summary_pack','final_summary_persist','ne_abort_at_exit')
# Fixed-size counters only, exclusive single-thread selected qualifier. Durations are inclusive for nested scopes; never sum as disjoint.
diag_stats={k:[0,0,0,0]for k in DIAG_KEYS};diag_start=diag_time.monotonic_ns();diag_marks=0;diag_io_error=False;diag_bad_clock=False;diag_gc_unavailable=False
DIAG_NATIVE={'new_selector_entry':'name_native_new','old_native_entry':'name_native_old','detached_new_entry':'name_native_detached'}
DIAG_CAPTURE={'new_selector_entry':'name_capture_new_wrapper','old_native_entry':'name_capture_old_wrapper','detached_new_entry':'name_capture_detached_wrapper'}
# count, total_ns, max_ns, exceptions; timer observer never interprets a native result.
def diag_call(key,fn,*a,**kw):
    global diag_bad_clock
    t=diag_time.monotonic_ns();returned=False
    try:
        v=fn(*a,**kw);returned=True;return v
    finally:
        elapsed=diag_time.monotonic_ns()-t;row=diag_stats[key]
        if elapsed<0 or row[0]>=1000000 or row[1]+elapsed>=2**64:diag_bad_clock=True
        else:
            row[0]+=1;row[1]+=elapsed;row[2]=max(row[2],elapsed);row[3]+=not returned
# Optional observational GC counts only: never change enable state/thresholds, force collections or suppress original cleanup.
# GC callback is installed once, removed after original atexit callback; events after removal unavailable.
diag_gc_state=[[0,0,0,0,0]for _ in range(3)] # starts, stops, total_ns, open_start_ns, anomalies
DIAG_GC_MAX=1000000
def diag_gc_observer(phase,info):
    global diag_gc_unavailable
    try:
        g=info['generation']
        if type(g)is not int or not 0<=g<3:return
        q=diag_gc_state[g];now=diag_time.monotonic_ns()
        if phase=='start':
            if q[3] or q[0]>=DIAG_GC_MAX:q[4]+=1;return
            q[0]+=1;q[3]=now
        elif phase=='stop':
            if not q[3] or now<q[3] or q[2]+now-q[3]>=2**64:q[4]+=1;q[3]=0;return
            q[1]+=1;q[2]+=now-q[3];q[3]=0
    except Exception:
        # Never affect the original GC mechanism. Unknown diagnostic data remains unknown.
        diag_gc_unavailable=True
        return
DIAG_GC_ENABLED_BEFORE=diag_gc.isenabled();DIAG_GC_THRESHOLDS_BEFORE=diag_gc.get_threshold();diag_gc.callbacks.append(diag_gc_observer)
DIAG_MARKS=('start_after_original_output_mkdir','before_original_selected_call','after_original_selected_return','after_name_live_capture','after_original_precomparisons','before_old19_pack','after_old19_gzip_write','after_fixed_joint_compare','after_common_author_gzip_write','after_PASS19','after_PASS_B','after_PASS_C','after_PASS_D1','after_PASS_D2','after_PASS_TOTALITY','after_PASS_FORMAL','after_PASS_STATEMENT','after_PASS_NAME','before_final_summary_persist','after_final_summary_persist','original_atexit_enter','original_atexit_return','original_atexit_exception')
# Separate sibling file, at most 23 coarse marks, each <=16384 B and file-content fsync only at mark; directory entry is not fsynced and reboot durability is not claimed. No additional per-event write/sync.
def diag_mark(label):
    global diag_marks,diag_io_error
    if label not in DIAG_MARKS or diag_marks>=len(DIAG_MARKS):diag_io_error=True;return
    try:
        row={'scope':'qualifier-only non-disjoint monotonic aggregate; not acceptance','label':label,'ordinal':diag_marks+1,'elapsed_ns':diag_time.monotonic_ns()-diag_start,'stats':{k:list(v) for k,v in diag_stats.items()},'counter_schema':['count','inclusive_total_ns','max_ns','exceptions'],'gc_counts':[list(v) for v in diag_gc_state],'gc_counter_schema':['starts','stops','total_observed_ns','open_start_ns','anomalies'],'gc_enabled':diag_gc.isenabled(),'gc_thresholds':diag_gc.get_threshold(),'gc_same_settings':diag_gc.isenabled()==DIAG_GC_ENABLED_BEFORE and diag_gc.get_threshold()==DIAG_GC_THRESHOLDS_BEFORE,'gc_own_callback_present':diag_gc_observer in diag_gc.callbacks,'observation_unavailable_or_overflow':diag_io_error or diag_bad_clock or diag_gc_unavailable,'file_content_fsync_requested_not_process_return':True,'directory_entry_fsync_not_performed':True}
        b=json.dumps(row,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')+b'\n'
        if len(b)>16384:diag_io_error=True;return
        with (OUT.parent/'DIAGNOSTIC-PHASE-TIMING.jsonl').open('ab')as f:f.write(b);f.flush();diag_os.fsync(f.fileno())
        diag_marks+=1
    except Exception:
        diag_io_error=True
# No forced exit; final normal cleanup remains original. Only original callback is wrapped at same registration point.
def diag_original_atexit():
    diag_mark('original_atexit_enter');returned=False
    try:
        r=diag_call('ne_abort_at_exit',ne_abort);returned=True;return r
    finally:
        diag_mark('original_atexit_return' if returned else 'original_atexit_exception')
        if diag_gc_observer in diag_gc.callbacks:diag_gc.callbacks.remove(diag_gc_observer)
diag_mark('start_after_original_output_mkdir')
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,expected):
    b=diag_call('prior_load_decompress',gzip.decompress,diag_call('prior_load_read',p.read_bytes));assert sha(b)==expected;return diag_call('prior_load_parse',json.loads,b)
sys.path[:0]=[str(P),str(R)]
assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==SUPPORT_SHA
import hepta,tools
assert Path(hepta.__file__).resolve().is_relative_to(P/'hepta')
import hepta.hia_original_author_source_envelope_native as new
from hepta import hia_original_author_source_native as source_owner
from hepta import hia_original_author_span_tape_native as root_owner
from hepta import hia_original_author_module_tape_native as module_owner
from hepta import hia_original_author_expression_route_native as route_owner
from hepta import hia_original_author_typed_request_native as typed_owner
from hepta import hia_original_author_totality_projection_native as totality_owner
from hepta import hia_original_author_formal_entry_native as formal_owner
from hepta import hia_original_author_statement_route_native as statement_route_owner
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
assert sha(EXPRESSION_ROUTE.read_bytes())=='7fd187ab3882c0416c78c2abbece8d15886d5fe3e00dc34995cdc3b0b916b868'
args['expression_route_manifest']=EXPRESSION_ROUTE;args['expression_route_manifest_sha256']=sha(EXPRESSION_ROUTE.read_bytes())
assert sha(SIGNATURE_TABLE.read_bytes())=='13268cb238ea7afefa54ed9d2a062bf05ee846da8f1b792e67e0656415271c98'
assert sha(TYPED_REQUEST.read_bytes())=='70ae78611d3434f2c344bf825cb32cc2b2b387f2b04b7d9975b8fde9d17b83e4'
assert sha(MODE0_CONTROLS.read_bytes())=='6224300b012e57e668a59532c4d16313660c19fdece620967ab21f8b2d949fc4'
assert sha(MODE2_CORPUS.read_bytes())=='34d23ffb5ea57a5e128086a63caa9b051434dc2fe3443902fad5277f02d8dd43'
for k,p in [('signature_table',SIGNATURE_TABLE),('typed_request',TYPED_REQUEST)]:args[k+'_manifest']=p;args[k+'_manifest_sha256']=sha(p.read_bytes())
assert Path(totality_owner.__file__).resolve()==P/'hepta/hia_original_author_totality_projection_native.py' and totality_owner.SOURCE_PIN=='24cc37c250969090a0767a16831a45782962536c4db2c13a79d47a65f69c2e32'
assert sha(TOTALITY_PROJECTOR.read_bytes())=='acf36787aeebcba1155b1d11d18334a376065c9f346153034319c956a67e816d'
projection_args={'totality_projection_manifest':TOTALITY_PROJECTOR,'totality_projection_manifest_sha256':sha(TOTALITY_PROJECTOR.read_bytes())}
all_pair_names=tuple(old_pairs)+('lmr','fwm','fmr','fbt','fop','fen','renderer','span_tape','module_tape','expression_route','signature_table','typed_request')
assert len(all_pair_names)==31
assert sha(FORMAL_MANIFEST.read_bytes())=='2ae814ef9dc6f5c31cad6b70d7d36006288487898f66021e3952d115743b0299'
assert sha(FORMAL_CONTROLS.read_bytes())=='470b70b02afca258e6c0be74b5930decb3d7ba7802557d9dd6b4be48b7459774'
formal_args={'formal_entry_manifest':FORMAL_MANIFEST,'formal_entry_manifest_sha256':sha(FORMAL_MANIFEST.read_bytes())}
assert Path(statement_route_owner.__file__).resolve()==P/'hepta/hia_original_author_statement_route_native.py'
assert sha(STATEMENT_ROUTE.read_bytes())=='d8670891eea140845920640c08e6b1cf0e32c20a6b2ddfdb3a4930c1179fa977'
statement_route_args={'statement_route_manifest':STATEMENT_ROUTE,'statement_route_manifest_sha256':sha(STATEMENT_ROUTE.read_bytes())}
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
original_event_plan=typed_owner._OriginalExpressionV2SpanTyped.plan_projected
original_event_select=root_owner._OriginalSpanTape.selected_event
original_event_serializer=root_owner._canonical_tokens
original_semantic=root_owner.AuthorExpressionImage.plan
original_independent_tokens=root_owner.sw.neutral_ast_tokens
def trace_event_plan(owner,b,router,visit,node,args,callee,typed):
    global event_phase
    assert event_phase is None
    event_phase={'id':id(node),'order':[]}
    value=original_event_plan(owner,b,router,visit,node,args,callee,typed)
    assert event_phase['order']==['select','serializer','witness','semantic','select','serializer','witness'],event_phase
    if not event_trace:
        binding_refuses('repeated-original-object',lambda:original_event_select(owner.span_tape,node,b.node.name,owner.residual_bindings))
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
def trace_module_serializer(native,tokens,*,chunk_observer=None):
    assert module_phase is not None and module_phase['order']==['actual-root-binding'] and len(module_phase['entries'])==127
    v=original_module_serializer(native,tokens,chunk_observer=chunk_observer);module_phase['order'].append('native-serializer');return v
def trace_module_canonical(owner,native,span,module,*,totality_projection=None):
    global module_phase
    assert module_phase is None and len(module_trace)<2
    if module_trace:
        module_refuses('cross-invocation-span-identity',lambda:original_module_canonical(owner,native,object(),module))
        module_refuses('cross-invocation-module-identity',lambda:original_module_canonical(owner,native,span,object()))
    module_phase={'pass_index':len(module_trace),'order':[],'entries':[],'module_identity':id(module)};module_frames.append({})
    raw,chunks=original_module_canonical(owner,native,span,module,totality_projection=totality_projection)
    assert module_phase['order']==['actual-root-binding','native-serializer','independent-module-token-witness'] and len(chunks)==518
    module_trace.append({k:v for k,v in module_phase.items()if k!='module_identity'});module_phase=None
    if len(module_trace)==2:module_refuses('third-module-canonical-pass',lambda:original_module_canonical(owner,native,span,module))
    return raw,chunks

# Direct observation of actual live route and underlying unchanged effect methods.
from copy import deepcopy
route_obj=None;route_native_calls=0;route_controls=[];route_effects=[];route_intervals={};route_parent_control=False
old_route_begin=route_owner._OriginalExpressionRoute.begin
old_route_finish=route_owner._OriginalExpressionRoute.finish
old_route_invoke=route_owner._invoke
old_make_operation=operation_owner.make_operation_author_builder
old_make_layout=new.make_envelope_layout_builder
def independent_state(b):
    return {'block':b.block['id'],'serial':b.serial,'block_count':len(b.blocks),'ordered_env':[[k,list(v)] for k,v in b.env.items()]}
def typed(v):return None if v is None else list(v)
def observe_route_invoke(*a,**kw):
    global route_native_calls
    route_native_calls+=1
    return old_route_invoke(*a,**kw)
def route_refusal(label,owner,b,fn):
    before=(route_native_calls,len(owner.records),len(owner.seen),tuple(owner.active),len(owner.semantic_postorder),len(event_trace),len(route_effects),independent_state(b),deepcopy(owner.records[owner.active[-1]]) if owner.active else None)
    try:fn()
    except ValueError as e:message=str(e)
    else:raise AssertionError(label)
    after=(route_native_calls,len(owner.records),len(owner.seen),tuple(owner.active),len(owner.semantic_postorder),len(event_trace),len(route_effects),independent_state(b),deepcopy(owner.records[owner.active[-1]]) if owner.active else None)
    assert before==after,(label,before[:7],after[:7])
    route_controls.append({'label':label,'actual_refusal':message,'actual_native_entry_delta':0,'actual_selected_semantic_delta':0,'actual_effect_delta':0,'active_parent_and_all_state_unchanged':True})
def trace_route_begin(owner,b,e):
    global route_obj,route_parent_control
    if route_obj is None:route_obj=owner
    assert route_obj is owner
    if not owner.records:
        oid=id(e);original=owner.residual['refs'][oid];f,stmt,ordinal,n,desc,token=original
        route_refusal('unknown-original-object',owner,b,lambda:old_route_begin(owner,b,ast.Name(id='synthetic',ctx=ast.Load())))
        trials=[('post-bind-wrong-scope',(f+'-bad',stmt,ordinal,n,desc,token)),('post-bind-wrong-statement',(f,stmt+1,ordinal,n,desc,token)),('post-bind-wrong-ordinal',(f,stmt,ordinal+1,n,desc,token)),('post-bind-wrong-node-count',(f,stmt,ordinal,n+1,desc,token)),('post-bind-wrong-descriptor-bytes',(f,stmt,ordinal,n,bytes([desc[0]^1])+desc[1:],token)),('post-bind-wrong-lex-token-bytes',(f,stmt,ordinal,n,desc,bytes([token[0]^1])+token[1:])),('post-bind-bool-ordinal',(f,stmt,True,n,desc,token)),('post-bind-short-tuple',(f,stmt,ordinal,n,desc))]
        for label,value in trials:
            owner.residual['refs'][oid]=value
            try:route_refusal(label,owner,b,lambda:old_route_begin(owner,b,e))
            finally:owner.residual['refs'][oid]=original
        del owner.residual['refs'][oid]
        try:route_refusal('post-bind-missing-residual-object',owner,b,lambda:old_route_begin(owner,b,e))
        finally:owner.residual['refs'][oid]=original
    if owner.active and not route_parent_control:
        p=owner.records[owner.active[-1]]
        if len(p['native_ordered_child_ordinals'])>=2 and not p['actual_direct_child_visits']:
            wrong=owner.reverse[(*p['coordinate'][:2],p['native_ordered_child_ordinals'][1])]
            assert wrong is not e and id(wrong) not in owner.seen
            route_refusal('active-parent-out-of-order-sibling',owner,b,lambda:old_route_begin(owner,b,wrong));route_parent_control=True
    start=len(route_effects);native_before=route_native_calls
    visit,kind,children,callee=old_route_begin(owner,b,e)
    assert route_native_calls==native_before+1 and len(route_effects)==start and independent_state(b)==owner.records[visit]['before']
    assert visit==len(route_intervals) and owner.active[-1]==visit
    route_intervals[visit]={'effect_start':start,'effect_end':None,'actual_route_native_before_child':True}
    return visit,kind,children,callee
def trace_route_finish(owner,b,visit,value):
    assert owner is route_obj and owner.active[-1]==visit
    route_intervals[visit]['effect_end']=len(route_effects)
    v=old_route_finish(owner,b,visit,value)
    assert owner.records[visit]['after']==independent_state(b)
    if visit==0:
        e=owner.reverse[tuple(owner.records[visit]['coordinate'])]
        route_refusal('repeated-live-original-object',owner,b,lambda:old_route_begin(owner,b,e))
    return v
def effect_begin(kind,b,**data):
    if route_obj is None or not route_obj.active:return None
    i=len(route_effects);v={'coordinate':i,'expression_visit':route_obj.active[-1],'kind':kind,'function':b.node.name,'before':independent_state(b),'block':b.block['id'],**data}
    route_effects.append(v);return i
def effect_end(i,b,arg):
    if i is None:return
    v=route_effects[i];k=v['kind']
    if k=='memo':
        block=b.block;count=v['before_op_count'];assert block['id']==v['block'] and len(block['ops']) in (count,count+1)
        v['result']=typed(arg);v['emitted']=len(block['ops'])==count+1
        v['raw_operation_index']=count if v['emitted'] else None
        if v['emitted']:v['raw_operation']=deepcopy(block['ops'][count])
    elif k=='fresh':
        block,env=arg;v['result']={'block':block['id'],'params':deepcopy(block['params']),'ordered_env':[[k,list(x)] for k,x in env.items()]}
    elif k=='jump':v['result']=deepcopy(b.block['term'])
    else:v['result']=deepcopy(arg)
    v['after']=independent_state(b)
def observe_operation_factory(*a,**kw):
    cls=old_make_operation(*a,**kw);original=cls._memo_event
    def traced(b,op,args,t,attrs,v=None,c=False):
        i=effect_begin('memo',b,before_op_count=len(b.block['ops']),opcode=op,typed_args=[typed(x)for x in args],type=t,attrs=deepcopy(attrs),constant=v,is_constant=c) if route_obj is not None and route_obj.active else None
        value=original(b,op,args,t,attrs,v,c);effect_end(i,b,value);return value
    cls._memo_event=traced
    return cls
def observe_layout_factory(*a,**kw):
    cls=old_make_layout(*a,**kw);fresh=cls.fresh;jump=cls.jump;branch=cls.branch_term
    def tf(b,env):
        i=effect_begin('fresh',b,input_env=[[k,list(v)]for k,v in env.items()]) if route_obj is not None and route_obj.active else None
        v=fresh(b,env);effect_end(i,b,v);return v
    def tj(b,target,env,keys):
        i=effect_begin('jump',b,target=target['id'],input_env=[[k,list(v)]for k,v in env.items()],keys=list(keys)) if route_obj is not None and route_obj.active else None
        v=jump(b,target,env,keys);effect_end(i,b,v);return v
    def tb(b,cond,then,otherwise,env):
        i=effect_begin('branch',b,condition=cond,then_target=then['id'],else_target=otherwise['id'],input_env=[[k,list(v)]for k,v in env.items()]) if route_obj is not None and route_obj.active else None
        v=branch(b,cond,then,otherwise,env);effect_end(i,b,v);return v
    cls.fresh=tf;cls.jump=tj;cls.branch_term=tb;return cls

# In 19 mode prohibit the temporary host row byte encoder specifically. The
# independent host rawdoc comparison imported its own reference before patch.
"""Future live qualifier-only controls. Not executed at source-only stage."""
from copy import deepcopy
import ast

def run_first_preinvoke_controls(owner,b,router,visit,node,args,project,counters,records):
    """Use only actual completed child visits; every mutation restored, no new native call."""
    r=router.records[visit];assert r['actual_direct_child_visits'] and args and len(args)==len(r['actual_direct_child_visits'])
    child=router.records[r['actual_direct_child_visits'][0]]
    def snap():
        return (counters(),len(owner.records),set(owner.seen),deepcopy(r),deepcopy(child),b.serial,deepcopy(b.env),deepcopy(b.block),len(b.blocks),tuple(router.active))
    def refusal(label,fn):
        before=snap()
        try:fn()
        except ValueError as e:message=str(e)
        else:raise AssertionError('unexpected pre-native accept '+label)
        assert snap()==before,label
        records.append({'label':label,'actual_refusal':message,'native_mode2_delta':0,'semantic_delta':0,'effect_delta':0,'typed_and_parent_state_unchanged':True})
    invoke=lambda:project(owner,b,router,visit,node,args)
    refusal('foreign-mode1-owner',lambda:project(owner,b,object(),visit,node,args))
    refusal('bool-visit',lambda:project(owner,b,router,True,node,args))
    refusal('unknown-strong-object',lambda:project(owner,b,router,visit,ast.Name(id='other'),args))
    refusal('wrong-argument-count',lambda:project(owner,b,router,visit,node,args[:-1]))
    refusal('non-tuple-operand',lambda:project(owner,b,router,visit,node,[list(args[0]),*args[1:]]))
    refusal('wrong-returned-type',lambda:project(owner,b,router,visit,node,[(args[0][0],'unit' if args[0][1]!='unit' else 'u64'),*args[1:]]))
    def field(obj,key,value,label):
        old=obj[key];obj[key]=value
        try:refusal(label,invoke)
        finally:obj[key]=old
    field(r,'actual_direct_child_visits',[visit,*r['actual_direct_child_visits'][1:]],'wrong-child-visit')
    field(child,'parent',None,'wrong-child-parent')
    field(child,'coordinate',[*child['coordinate'][:2],0],'wrong-child-coordinate')
    old=child.pop('after')
    try:refusal('unfinished-child',invoke)
    finally:child['after']=old
    field(r,'actual_direct_child_ordinals',[0,*r['actual_direct_child_ordinals'][1:]],'wrong-returned-child-vector')
    field(r,'actual_output_hex','00'+r['actual_output_hex'][2:],'changed-retained-mode1-output')
    old=owner.table;owner.table=bytes([old[0]^1])+old[1:]
    try:refusal('changed-actual-mode0-table',invoke)
    finally:owner.table=old
    owner.seen.add(visit)
    try:refusal('repeated-selected-visit',invoke)
    finally:owner.seen.remove(visit)
    oldp=child['result'];oldr=r['actual_direct_child_results'][0];mut=('v'+str(b.serial),args[0][1])
    child['result']=list(mut);r['actual_direct_child_results'][0]=list(mut)
    try:refusal('returned-slot-not-below-current-serial',lambda:project(owner,b,router,visit,node,[mut,*args[1:]]))
    finally:child['result']=oldp;r['actual_direct_child_results'][0]=oldr
    assert len(records)==15

def run_two_child_preinvoke_control(owner,b,router,visit,node,args,project,counters,records):
    if any(x['label']=='reversed-actual-operands' for x in records):return
    if len(args)<2 or args[0]==args[1]:return
    r=router.records[visit];before=(counters(),len(owner.records),deepcopy(r),b.serial,deepcopy(b.env),deepcopy(b.block),tuple(router.active))
    try:project(owner,b,router,visit,node,[args[1],args[0],*args[2:]])
    except ValueError as e:message=str(e)
    else:raise AssertionError('reversed actual live operands accepted')
    assert before==(counters(),len(owner.records),deepcopy(r),b.serial,deepcopy(b.env),deepcopy(b.block),tuple(router.active))
    records.append({'label':'reversed-actual-operands','actual_refusal':message,'native_mode2_delta':0,'semantic_delta':0,'effect_delta':0,'typed_and_parent_state_unchanged':True})

# Fresh actual live mode0/mode2 and original semantic/host witness call order.
typed_object=None;typed_mode0_order=[];typed_order=[];typed_pending=None;typed_current=None;typed_controls=[];typed_projection_calls=0;typed_semantic_calls=0
typed_old_capture=typed_owner._OriginalTypedRequest.capture_table;typed_old_witness=typed_owner._OriginalTypedRequest.witness_table
typed_old_project=typed_owner._OriginalTypedRequest.project;typed_old_invoke=typed_owner._invoke
typed_old_semantic_invoke=typed_owner.oldsemantic._invoke;typed_old_frame=typed_owner.oldsemantic.frame
def typed_counters():return (typed_projection_calls,typed_semantic_calls,len(route_effects))
def trace_typed_invoke(owner,image,packet,cap,work):
    global typed_projection_calls
    mode=struct.unpack_from('<Q',packet,16)[0];assert mode in (0,2)
    if mode==0:
        assert not typed_mode0_order and typed_current is None
        a=typed_old_invoke(owner,image,packet,cap,work);assert a[0]==28288;typed_mode0_order.append('native_return');return a
    assert typed_current is not None and typed_pending is None
    typed_projection_calls+=1;return typed_old_invoke(owner,image,packet,cap,work)
def trace_typed_capture(owner,source,lex,head):
    global typed_object
    assert typed_object is None;typed_object=owner
    r=typed_old_capture(owner,source,lex,head);assert typed_mode0_order==['native_return']
    for name,data in [('SOURCE',source),('LEX',lex),('HEADER',head)]:
        (OUT/('MODE0-FRESH-'+name+'.bin.gz')).write_bytes(gzip.compress(data,mtime=0))
    return r
def trace_project_header(*a,**kw):
    assert formal_trace.capture_order==['capture-enter','actual-native-return','first-original-parser-object-bind'] and len(formal_trace.object.bindings)==126
    assert typed_object is not None and typed_object.table is not None and typed_mode0_order==['native_return']
    return old_project_header(*a,**kw)
def trace_typed_witness(owner,names,sigs,rows):
    assert owner is typed_object and typed_mode0_order==['native_return']
    r=typed_old_witness(owner,names,sigs,rows);typed_mode0_order.append('independent_old_header_witness');return r
def trace_typed_project(owner,b,router,visit,node,args):
    global typed_current,typed_pending
    assert owner is typed_object and router is route_obj and typed_current is None and typed_pending is None and typed_mode0_order==['native_return','independent_old_header_witness']
    if not typed_controls:run_first_preinvoke_controls(owner,b,router,visit,node,args,typed_old_project,typed_counters,typed_controls)
    run_two_child_preinvoke_control(owner,b,router,visit,node,args,typed_old_project,typed_counters,typed_controls)
    pre=typed_projection_calls;typed_current=visit
    target,frame,rec=typed_old_project(owner,b,router,visit,node,args)
    assert typed_projection_calls==pre+1 and rec['visit']==visit and bytes.fromhex(rec['actual_native_output_hex'])[64:]==frame
    typed_pending={'visit':visit,'events':['actual_mode2_return'],'selected_input_sha256':sha(frame),'selected_packet':frame}
    typed_current=None
    return target,frame,rec
def trace_typed_semantic_invoke(owner,image,packet,cap,work):
    global typed_semantic_calls
    assert typed_pending is not None and typed_pending['events']==['actual_mode2_return'] and packet==typed_pending['selected_packet'] and (cap,work)==(192,16)
    assert typed_pending['visit']==route_obj.active[-1] and sha(image)==v2_owner.IMAGE_SHA256
    assert event_phase is not None and event_phase['order']==['select','serializer','witness']
    r=typed_old_semantic_invoke(owner,image,packet,cap,work);assert r[0]==184
    typed_semantic_calls+=1;typed_pending['events'].append('actual_old_semantic_return');event_phase['order'].append('semantic')
    return r
def trace_typed_old_frame(node,args,signatures):
    global typed_pending
    assert typed_pending is not None and typed_pending['events']==['actual_mode2_return','actual_old_semantic_return'] and route_obj.active[-1]==typed_pending['visit']
    r=typed_old_frame(node,args,signatures);assert r==typed_pending['selected_packet']
    typed_pending['events'].append('independent_old_frame_witness');typed_order.append({k:v for k,v in typed_pending.items() if k!='selected_packet'});typed_pending=None
    return r
old_project_header=new.project

import runpy
totality_trace=runpy.run_path(str(Path(__file__).resolve().parent.parent/'hia-wave76-live-totality-projection-review-r2'/'live-totality-observer.py'))['TotalityTrace'](totality_owner,new,OUT,lambda:(typed_counters(),route_native_calls,len(route_intervals)))
formal_trace=runpy.run_path(str(Path(__file__).resolve().parent.parent/'hia-wave73-live-formal-entry-binding-prep'/'live-formal-observer.py'))['FormalTrace'](formal_owner,envelope_owner,gen,OUT,lambda:(typed_counters(),route_native_calls,len(route_intervals)))
statement_trace=runpy.run_path(str(Path(__file__).resolve().parent.parent/'hia-wave78-live-statement-route-prep'/'live-statement-observer.py'))['StatementTrace'](statement_route_owner,new,OUT,lambda:(typed_counters(),route_native_calls,len(route_intervals)))
# W77 source construction is the only new selected authority; all W69 R2 gates retained.
from hepta import hia_original_author_source_construction_native as construction
assert Path(construction.__file__).resolve()==P/'hepta/hia_original_author_source_construction_native.py'
W77=Path(__file__).resolve().parent.parent/'hia-wave77-live-native-fixed-source-construction-prep'
from contextlib import ExitStack
from unittest.mock import patch
import os as source_os,shutil as source_shutil
new_pins={}
for role,h in construction.EXPECTED_MANIFESTS.items():
    p=W77/'selection'/role/'manifest.json';assert sha(p.read_bytes())==h
    new_pins[role+'_manifest']=p;new_pins[role+'_manifest_sha256']=h
assert len(new_pins)==6 and len(args)==62
source_route=gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_source_construction
source_refusals=[];source_negroot=OUT/'SOURCE-CONSTRUCTION-NEGATIVE-INPUTS';source_negroot.mkdir()
native_source_mapping_attempt=[]
def forbidden_source_admission(*a,**kw):
    native_source_mapping_attempt.append('unexpected mapping/author entry');raise AssertionError('unexpected mapping/author entry')
def reject_source(label,bad):
    before=len(native_source_mapping_attempt)
    try:source_route(**bad)
    except (ValueError,TypeError,OSError)as e:source_refusals.append({'label':label,'error_type':type(e).__name__,'no_native_mapping_or_author_entry':len(native_source_mapping_attempt)==before})
    else:raise AssertionError('expected source refusal '+label)
    assert len(native_source_mapping_attempt)==before
source_args={**args,**new_pins}
with patch.object(construction,'NativeHiaJsonImage',forbidden_source_admission),patch.object(flat_final_owner,'document_original_flat_author_final_v2_graph_native_span_module_tape_expression_route_typed_request',forbidden_source_admission):
    for role,h in construction.EXPECTED_MANIFESTS.items():
        m=role+'_manifest';d=role+'_manifest_sha256'
        reject_source(role+':wrong-pin',{**source_args,d:'0'*64})
        reject_source(role+':missing-digest',{**source_args,d:None})
        reject_source(role+':missing-manifest',{**source_args,m:None})
        reject_source(role+':both-missing',{**source_args,m:None,d:None})
        bad=dict(source_args);del bad[m];reject_source(role+':omitted-manifest',bad)
        other=next(k for k in construction.EXPECTED_MANIFESTS if k!=role)
        reject_source(role+':wrong-manifest',{**source_args,m:new_pins[other+'_manifest']})
        tmp=source_negroot/role;tmp.mkdir();orig=new_pins[m];(tmp/'manifest.json').write_bytes(orig.read_bytes())
        spec=construction.SPECS[role];img=(orig.parent/spec[4]).read_bytes();(tmp/spec[4]).write_bytes(bytes([img[0]^1])+img[1:]);reject_source(role+':changed-image',{**source_args,m:tmp/'manifest.json'})
    for k in construction.OLD_AUTHOR_MANIFESTS:reject_source('old:'+k+':wrong-pin',{**source_args,k+'_manifest_sha256':'0'*64})
    bad=dict(source_args);del bad['lexer_manifest'];reject_source('old:missing-pair',bad)
    # Actual detached raw asset preinvoke refusal; only isolated copied asset data modified.
    bad_assets=source_negroot/'assets';source_shutil.copytree(construction.ASSET,bad_assets)
    q=bad_assets/'component-01.bin';b=q.read_bytes();q.write_bytes(bytes([b[0]^1])+b[1:])
    with patch.object(construction,'ASSET',bad_assets):reject_source('fixed-asset-changed',source_args)
assert len(source_refusals)==54 and not native_source_mapping_attempt
(OUT/'SOURCE-CONSTRUCTION-PREINVOKE-REFUSALS.json').write_bytes(pack(source_refusals))
source_observed=[];actual_selected_source=None;actual_source_receipt=None;actual_source_parse_calls=[]
source_old_invoke=construction._invoke;source_old_construct=construction._construct_original_source;source_old_parse=new._parse_source
def persist_source(path,b):
    with path.open('xb')as f:diag_call('persist_source_write',f.write,b);diag_call('persist_source_flush',f.flush);diag_call('persist_source_fsync',source_os.fsync,f.fileno())
def source_invoke(owner,image,packet,cap,work):
    role=next(k for k,v in construction.SPECS.items()if sha(image)==v[5])
    ordinal=len(source_observed)+1;label={'ordinal':ordinal,'role':role,'packet_bytes':len(packet),'packet_sha256':sha(packet),'capacity':cap,'workspace':work}
    with (OUT/'SOURCE-CONSTRUCTION-CURRENT.jsonl').open('ab')as f:f.write(pack(label)+b'\n');f.flush();source_os.fsync(f.fileno())
    try:status,out,w=source_old_invoke(owner,image,packet,cap,work)
    except BaseException as e:
        persist_source(OUT/'SOURCE-FIRST-EXCEPTION-PACKET.bin',packet);persist_source(OUT/'SOURCE-FIRST-EXCEPTION.json',pack(label|{'error_type':type(e).__name__,'returned_buffers':False}));raise
    prefix=out[:status]if 0<=status<=len(out)else b''
    row=label|{'native_status':status,'actual_output_hex':prefix.hex(),'actual_output_sha256':sha(prefix),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w),'actual_full_output_bytes':len(out),'actual_workspace_bytes':len(w),'actual_tail_exact':out[len(prefix):]==b'\xa5'*(len(out)-len(prefix)),'actual_workspace_exact':w==b'\x6b'*work,'original_invoke_guard_input_loaded_bytes_passed':True}
    with (OUT/'SOURCE-CONSTRUCTION-OBSERVATIONS.jsonl.gz').open('ab')as f:f.write(gzip.compress(pack(row)+b'\n',mtime=0));f.flush();source_os.fsync(f.fileno())
    source_observed.append({k:v for k,v in row.items()if k!='actual_output_hex'})
    # Retain last exact raw buffers for a subsequent source guard failure, not an inferred output.
    source_last[:]=[packet,out,w,ordinal]
    return status,out,w
source_last=[]
def source_construct(*a,**kw):
    global actual_selected_source,actual_source_receipt
    assert actual_selected_source is None and not source_observed
    try:source,receipt=source_old_construct(*a,**kw)
    except BaseException:
        if source_last:
            p,out,w,ordinal=source_last
            persist_source(OUT/'SOURCE-LAST-RETURNED-PACKET.bin',p);persist_source(OUT/'SOURCE-LAST-RETURNED-OUTPUT.bin',out);persist_source(OUT/'SOURCE-LAST-RETURNED-WORKSPACE.bin',w);persist_source(OUT/'SOURCE-LAST-RETURNED.json',pack({'ordinal':ordinal,'packet_sha256':sha(p),'output_sha256':sha(out),'workspace_sha256':sha(w)}))
        raise
    assert len(source_observed)==176 and len(receipt['actual_source_construction_calls'])==176 and sha(source)==construction.FINAL_SOURCE
    actual_selected_source=source;actual_source_receipt=receipt
    persist_source(OUT/'SELECTED-NATIVE-SOURCE.bin.gz',gzip.compress(source,mtime=0))
    persist_source(OUT/'SOURCE-CONSTRUCTION-RECEIPT.json.gz',gzip.compress(pack(receipt),mtime=0))
    return source,receipt
def observe_source_parse(source,*a,**kw):
    assert source is actual_selected_source and len(source_observed)==176 and not actual_source_parse_calls
    actual_source_parse_calls.append({'actual_source_same_object':True,'actual_source_sha256':sha(source),'all_source_calls_before_original_parser':True})
    persist_source(OUT/'SOURCE-CONSTRUCTION-PARSER-HANDOFF.json',pack(actual_source_parse_calls))
    return source_old_parse(source,*a,**kw)

# SOURCE ONLY. Proposed combined-only evidence/negative admission additions;
# no changes to original observer code/methods or their original terminal receipts.
def w79_append(name,row):
    with (OUT/name).open('ab')as f:
        diag_call('w79_append_write',f.write,diag_call('w79_append_pack',pack,row)+b'\n');diag_call('w79_append_file_flush',f.flush);diag_call('w79_append_file_fsync',source_os.fsync,f.fileno())
    fd=source_os.open(OUT,source_os.O_RDONLY|source_os.O_DIRECTORY)
    try:diag_call('w79_append_dir_fsync',source_os.fsync,fd)
    finally:source_os.close(fd)

def w79_add_current(trace,name,context_key):
    original=trace.terminal
    count=0
    def terminal(context,p,cap,work,call):
        nonlocal count
        count+=1
        w79_append(name,{'ordinal':count,context_key:context,'packet_sha256':sha(p),'packet_bytes':len(p),'capacity':cap,'workspace':work,'actual_return_available':False})
        return original(context,p,cap,work,call)
    trace.terminal=terminal
# Includes old unchanged full native totality kernel, selected calls and detached controls.
w79_add_current(totality_trace,'W79-TOTALITY-CURRENT.jsonl','context')
w79_add_current(statement_trace,'W79-STATEMENT-CURRENT.jsonl','label')

w79_combined_entry=gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_fixed_source_formal_totality_statement
w79_args={**source_args,**formal_args,**projection_args,**statement_route_args}
assert len(w79_args)==74 and len(source_args)==68
w79_refusals=[]
w79_native_mapping_attempts=[]
def w79_forbidden_mapping(*a,**kw):
    w79_native_mapping_attempts.append('unexpected native mapping/final entry')
    raise AssertionError('combined pre-admission crossed intended native mapping/final boundary')
def w79_refuse(label,kwargs):
    before=len(w79_native_mapping_attempts)
    try:w79_combined_entry(**kwargs)
    except (TypeError,ValueError,OSError)as e:
        row={'label':label,'actual_error_type':type(e).__name__,'actual_error':str(e),'native_mapping_and_final_entry_delta':len(w79_native_mapping_attempts)-before}
        w79_append('W79-PREMAPPING-CONTROLS.jsonl',row);w79_refusals.append(row)
    else:raise AssertionError(label)
    assert len(w79_native_mapping_attempts)==before
# New combined generator role omissions, digest mismatch and old31 gate. 
# These are not a repeat/credit for the 54 independent W77 individual controls.
with ExitStack() as w79_admit:
    for owner_mod in (construction,formal_owner,totality_owner,statement_route_owner,typed_owner):
        w79_admit.enter_context(patch.object(owner_mod,'NativeHiaJsonImage',w79_forbidden_mapping))
    w79_admit.enter_context(patch.object(new._Native,'__enter__',w79_forbidden_mapping))
    w79_admit.enter_context(patch.object(flat_final_owner,'document_original_flat_author_final_v2_graph_native_span_module_tape_expression_route_typed_request_formal_entry_totality_projection_statement_route',w79_forbidden_mapping))
    for role in ('producer','composer','transform','formal_entry','totality_projection','statement_route'):
        key=role+'_manifest';dig=key+'_sha256'
        for label,change in [('none-path',{key:None}),('none-digest',{dig:None}),('bad-digest',{dig:'0'*64})]:
            w79_refuse(role+':'+label,{**w79_args,**change})
        for label,omit in [('missing-path',key),('missing-digest',dig)]:
            w79_refuse(role+':'+label,{k:v for k,v in w79_args.items()if k!=omit})
    for role in ('lexer','span_tape','module_tape','expression_route','signature_table','typed_request'):
        dig=role+'_manifest_sha256'
        w79_refuse('prior-required:'+role,{**w79_args,dig:'0'*64})
    w79_refuse('old31-missing-lexer',{k:v for k,v in w79_args.items()if k!='lexer_manifest'})
assert len(w79_refusals)==37 and not w79_native_mapping_attempts

# Independent same-invocation strong relation before first Builder/effects:
# the private source union's own cross-guard has already returned true before
# this original factory is called. Never choose selected data here.
w79_original_formal_factory=formal_owner.make_native_formal_entry_builder
w79_joint_witness=[]
def w79_formal_factory(base,owner):
    assert not w79_joint_witness and owner is formal_trace.object
    st=statement_trace.owner;tp=totality_trace.owner
    assert st is not None and tp is not None and tp.phase=='witnessed' and tp.old_calls==1
    assert owner.module is st.module is tp.module
    assert owner.module_owner is st.module_owner is tp.module_owner
    assert owner.origin[0] is st.origin[0] is actual_selected_source
    assert all(a is b for a,b in zip(owner.origin,st.origin,strict=True))
    assert owner.order==st.order==tuple(range(1,127)) and owner.order_raw==st.order_raw
    assert all(owner.bindings[i][0] is st.functions[i]['function'] for i in owner.order)
    assert not owner.entries and formal_trace.all_layout_calls==0 and not st.records and statement_trace.visits==0
    row={'actual_source_sha256':sha(actual_selected_source),'actual_formal_statement_native_order':list(owner.order),'actual_native_module_order_sha256':[sha(x)for x in owner.order_raw],'actual_same_parser_objects':126,'actual_old_totality_kernel_calls':tp.old_calls,'actual_mode0_table_sha256':sha(owner.mode0),'actual_formal_entry_layout_calls_before_factory':formal_trace.all_layout_calls,'actual_statement_actions_before_factory':statement_trace.visits}
    w79_append('W79-CROSS-OWNER-BEFORE-BUILDER.jsonl',row);w79_joint_witness.append(row)
    return w79_original_formal_factory(base,owner)

# W82 explicit native Name transaction observer; original R2 gate unchanged.
import os as ne_os,atexit as ne_atexit
from hepta import hia_original_author_name_environment_native as ne_owner
assert sha(NE_MANIFEST.read_bytes())=='e375797151f4b49bb044b310c6d0b749d9adf993a1d608038075a6ec2ac0b1bf'
ne_args={**args,'name_environment_manifest':NE_MANIFEST,'name_environment_manifest_sha256':sha(NE_MANIFEST.read_bytes())}
ne_old_project=ne_owner._OriginalNameEnvironment.project
ne_old_invoke=ne_owner._invoke
ne_old_finish=ne_owner._OriginalNameEnvironment.finish
ne_old_execute=residual_owner.AuthorResidualExpressionImage._execute
ne_old_prepare=residual_owner.AuthorResidualExpressionImage._prepare
ne_active=None;ne_object=None;ne_seen=[];ne_controls=[];ne_new_calls=0;ne_old_calls=0;ne_name_prepare=0;ne_nonname_prepare=0;ne_nonname_execute=0
ne_raw_size=0;ne_digest=hashlib.sha256()
ne_file=(OUT/'NAME-LIVE-RAW.jsonl.gz').open('xb');ne_stream=gzip.GzipFile(filename='',mode='wb',fileobj=ne_file,mtime=0)
def ne_durable_json(name,value):
    with (OUT/name).open('xb') as f:f.write(pack(value)+b'\n');f.flush();ne_os.fsync(f.fileno())
    fd=ne_os.open(OUT,ne_os.O_RDONLY|ne_os.O_DIRECTORY)
    try:ne_os.fsync(fd)
    finally:ne_os.close(fd)
def ne_append_ledger(name,value):
    # Completed current controls durably preserved independently of main capture.
    path=OUT/name
    with path.open('ab')as f:f.write(pack(value)+b'\n');f.flush();ne_os.fsync(f.fileno())
    fd=ne_os.open(OUT,ne_os.O_RDONLY|ne_os.O_DIRECTORY)
    try:ne_os.fsync(fd)
    finally:ne_os.close(fd)
def ne_emit(value):
    global ne_raw_size
    raw=diag_call('name_emit_pack',pack,value)+b'\n';assert len(raw)<=8388608 and ne_raw_size+len(raw)<=134217728
    diag_call('name_emit_gzip_write',ne_stream.write,raw);diag_call('name_emit_gzip_flush',ne_stream.flush);diag_call('name_emit_file_flush',ne_file.flush);diag_call('name_emit_fsync',ne_os.fsync,ne_file.fileno())
    ne_digest.update(raw);ne_raw_size+=len(raw)
def ne_abort():
    if not ne_file.closed:ne_stream.close();ne_file.flush();ne_os.fsync(ne_file.fileno());ne_file.close()
ne_atexit.register(diag_original_atexit)
def ne_capture_entry(owner,call,stage,visit,body):
    # Narrow observation wrapper on the exact existing image instance. All
    # original six arguments forwarded exactly once. Actual before/after raw
    # result/workspace and input bytes/hashes are persisted before old checks.
    original=owner._entry;observations=[]
    def entry(*v):
        assert len(v)==6 and not observations
        a,n,z,cap,w,work=v;assert 0<n<=1048576 and 0<=cap<=1048576+1 and 0<=work<=1048576+1
        before=[ctypes.string_at(p-32,k+64)for p,k in ((a,n),(z,cap),(w,work))]
        status=None;after=None;entered=False
        pre={'stage':stage+'_before','visit':visit,'label':body,'packet_bytes':n,'capacity':cap,'workspace':work,
             'actual_status':None,'actual_input_before_sha256':sha(before[0][32:-32]),
             'actual_guarded_before_sha256':[sha(x)for x in before],
             'actual_input_before_guards':[before[0][:32].hex(),before[0][-32:].hex()]}
        if stage=='old_native_entry':pre['actual_before_input_hex']=before[0].hex()
        # Fsync exact current physical identity BEFORE native entry. A killed
        # process may leave only this row; never infer a missing return.
        ne_emit(pre)
        try:
            entered=True;status=diag_call(DIAG_NATIVE[stage],original,*v)
            after=[ctypes.string_at(p-32,k+64)for p,k in ((a,n),(z,cap),(w,work))]
            row={'stage':stage,'visit':visit,'label':body,'actual_status':int(status),'packet_bytes':n,'capacity':cap,'workspace':work,
                 'actual_input_before_sha256':sha(before[0][32:-32]),'actual_input_after_sha256':sha(after[0][32:-32]),'actual_guarded_before_sha256':[sha(x)for x in before],'actual_guarded_after_sha256':[sha(x)for x in after],
                 'actual_before_output_hex':before[1].hex(),'actual_before_workspace_hex':before[2].hex(),'actual_after_output_hex':after[1].hex(),'actual_after_workspace_hex':after[2].hex(),
                 'actual_input_before_guards':[before[0][:32].hex(),before[0][-32:].hex()],'actual_input_after_guards':[after[0][:32].hex(),after[0][-32:].hex()]}
            if stage=='old_native_entry':row.update({'actual_before_input_hex':before[0].hex(),'actual_after_input_hex':after[0].hex()})
            # Persist actual raw physical evidence before any subsequent
            # original _invoke/_execute checks or comparison assertions.
            ne_emit(row);observations.append(row);return status
        except BaseException as exc:
            ne_durable_json('NAME-ENTRY-EXCEPTION-TERMINAL.json',{'stage':stage,'visit':visit,'label':body,'entry_called':entered,'actual_status':None if status is None else int(status),'actual_before_hex':[x.hex()for x in before],'actual_after_hex':None if after is None else [x.hex()for x in after],'type':type(exc).__name__,'message':str(exc),'qualified':False})
            raise
    try:
        with patch.object(owner,'_entry',entry):result=call()
        assert owner._entry is original and len(observations)==1
    except BaseException as exc:
        if not (OUT/'NAME-ENTRY-EXCEPTION-TERMINAL.json').exists():
            ne_durable_json('NAME-ENTRY-POST-RETURN-REFUSAL.json',{'stage':stage,'visit':visit,'label':body,'actual_observations':observations,'type':type(exc).__name__,'message':str(exc),'qualified':False})
        raise
    return result,observations[0]
def ne_state(owner,residual,b):
    router=owner.router
    return (ne_new_calls,ne_old_calls,ne_name_prepare,ne_nonname_prepare,ne_nonname_execute,len(owner.records),set(owner.seen),owner.pending,len(residual.records),tuple(router.active),len(route_effects),independent_state(b))
def ne_control(owner,residual,b,label,action):
    before=ne_state(owner,residual,b)
    try:action()
    except ValueError as exc:message=str(exc)
    else:raise AssertionError(label)
    after=ne_state(owner,residual,b)
    row={'label':label,'actual_refusal':message,'actual_new_entry_delta':after[0]-before[0],'actual_old_entry_delta':after[1]-before[1],'state_unchanged':before==after}
    ne_append_ledger('NAME-LIVE-NO-ENTRY-CONTROLS.jsonl',row)
    assert before==after,label
    ne_controls.append(row)
def ne_first_controls(owner,residual,b,e):
    router=owner.router;oid=id(e);visit=router.active[-1];r=router.records[visit]
    ne_control(owner,residual,b,'wrong-residual-owner',lambda:ne_old_project(owner,object(),b,e))
    ne_control(owner,residual,b,'wrong-strong-node',lambda:ne_old_project(owner,residual,b,ast.Name(id='synthetic',ctx=ast.Load())))
    def patch_attr(obj,key,value,label):
        old=getattr(obj,key)
        try:
            setattr(obj,key,value)
            try:return ne_old_project(owner,residual,b,e)
            finally: setattr(obj,key,old)
        finally:assert getattr(obj,key) is old
    ne_control(owner,residual,b,'wrong-receiver-object',lambda:patch_attr(residual,'receiver',dict(residual.receiver),'receiver'))
    ne_control(owner,residual,b,'same-source-bytes-wrong-object',lambda:patch_attr(router,'source',bytes(bytearray(router.source)),'source'))
    ne_control(owner,residual,b,'wrong-router-owner',lambda:patch_attr(router,'owner',None,'router'))
    def changed_ref(value):
        old=router.residual['refs'][oid];router.residual['refs'][oid]=value
        try:return ne_old_project(owner,residual,b,e)
        finally:router.residual['refs'][oid]=old
    fn,stmt,node,n,desc,tok=router.residual['refs'][oid]
    ne_control(owner,residual,b,'changed-raw-descriptor',lambda:changed_ref((fn,stmt,node,n,bytes([desc[0]^1])+desc[1:],tok)))
    ne_control(owner,residual,b,'changed-raw-token',lambda:changed_ref((fn,stmt,node,n,desc,bytes([tok[0]^1])+tok[1:])))
    ne_control(owner,residual,b,'changed-current-node-coordinate',lambda:changed_ref((fn,stmt,node+1,n,desc,tok)))
    def active_wrong():
        router.active[-1]=len(router.records)
        try:return ne_old_project(owner,residual,b,e)
        finally:router.active[-1]=visit
    ne_control(owner,residual,b,'wrong-active-visit',active_wrong)
    def totality_zero():
        old=residual.totality_bindings[oid];residual.totality_bindings[oid]=0
        try:return ne_old_project(owner,residual,b,e)
        finally:residual.totality_bindings[oid]=old
    ne_control(owner,residual,b,'invalid-totality-geometry',totality_zero)
    ne_control(owner,residual,b,'changed-serial',lambda:patch_attr(b,'serial',b.serial+1,'serial'))
    ne_control(owner,residual,b,'changed-current-env-order',lambda:patch_attr(b,'env',dict(reversed(list(b.env.items()))),'env-order'))
    def bad_ssa():
        env=b.env;state=r['before'];k=next(iter(env));bad=dict(env);bad[k]=('v'+str(b.serial),env[k][1]);b.env=bad;r['before']=independent_state(b)
        try:return ne_old_project(owner,residual,b,e)
        finally:b.env=env;r['before']=state
    ne_control(owner,residual,b,'out-of-current-serial-SSA',bad_ssa)
    def duplicate():
        owner.seen.add(visit)
        try:return ne_old_project(owner,residual,b,e)
        finally:owner.seen.remove(visit)
    ne_control(owner,residual,b,'repeat-current-visit',duplicate)
    assert len(ne_controls)==14
def ne_trace_project(owner,residual,b,e):
    global ne_active,ne_object
    assert ne_active is None
    if ne_object is None:ne_object=owner
    assert ne_object is owner
    if not ne_controls:ne_first_controls(owner,residual,b,e)
    visit=owner.router.active[-1];r=owner.router.records[visit]
    ne_active={'owner':owner,'residual':residual,'b':b,'e':e,'visit':visit,'coordinate':r['coordinate'],'events':[]}
    out=diag_call('name_project_original',ne_old_project,owner,residual,b,e)
    assert ne_active['events']==['selector_entry_return']
    ne_active['prepared']=out;return out
def ne_trace_invoke(owner,image,packet,cap,workspace):
    global ne_new_calls
    a=ne_active;assert a is not None and a['events']==[] and owner is a['owner'].owner and sha(image)==ne_owner.IMAGE_SHA256 and (cap,workspace)==(81,32)
    result,row=diag_call(DIAG_CAPTURE['new_selector_entry'],ne_capture_entry,owner,lambda:ne_old_invoke(owner,image,packet,cap,workspace),'new_selector_entry',a['visit'],'actual-name')
    a['events'].append('selector_entry_return');a['new_packet_sha256']=sha(packet);a['new_raw']=result[1][:64];ne_new_calls+=1
    assert row['actual_status']==result[0] and result[0]==64
    return result
def ne_trace_execute(owner,b,e,prepared,flag):
    global ne_old_calls,ne_nonname_execute
    if type(owner)is not ne_owner._OriginalNameResidual or prepared[6]!=1:
        if type(owner)is ne_owner._OriginalNameResidual:ne_nonname_execute+=1
        return ne_old_execute(owner,b,e,prepared,flag)
    a=ne_active;assert a is not None and a['residual']is owner and a['b']is b and a['e']is e and a['prepared']is prepared and a['events']==['selector_entry_return'] and flag==2
    result,row=diag_call(DIAG_CAPTURE['old_native_entry'],ne_capture_entry,owner._owner,lambda:ne_old_execute(owner,b,e,prepared,flag),'old_native_entry',a['visit'],'actual-name')
    a['events'].append('old_native_return');a['old_result']=result;ne_old_calls+=1
    ne_emit({'stage':'old_native_return','visit':a['visit'],'actual_result':list(result[0]),'actual_output_hex':result[1].hex(),'actual_context':list(result[2]),'actual_old_receipt':owner.records[-1]})
    return result
def ne_trace_prepare(owner,b,e):
    global ne_name_prepare,ne_nonname_prepare
    if type(owner)is not ne_owner._OriginalNameResidual:return ne_old_prepare(owner,b,e)
    if ne_active is None:
        ne_nonname_prepare+=1;return ne_old_prepare(owner,b,e)
    a=ne_active;assert a['residual']is owner and a['b']is b and a['e']is e and a['events']==['selector_entry_return','old_native_return']
    witness=ne_old_prepare(owner,b,e);ne_name_prepare+=1
    fn,stmt,node,n,desc,tok,kind,total,key,env=witness
    ne_emit({'stage':'old_prepare_after_native','visit':a['visit'],'function':fn,'stmt':stmt,'node':node,'nodes':n,'desc_hex':desc.hex(),'token_hex':tok.hex(),'kind':kind,'totality':total,'key':key,'ordered_numeric_env':env})
    a['events'].append('old_prepare_after_native');assert witness==a['prepared']
    return witness
def ne_trace_finish(owner,residual,b,e,prepared,result,witness):
    global ne_active
    a=ne_active;assert a is not None and a['owner']is owner and a['residual']is residual and a['events']==['selector_entry_return','old_native_return','old_prepare_after_native']
    r=ne_old_finish(owner,residual,b,e,prepared,result,witness)
    assert r is None and owner.pending is None and owner.records[-1]['visit']==a['visit']
    ne_seen.append(a['visit'])
    ne_emit({'stage':'finish','visit':a['visit'],'events':a['events'],'actual_receipt':owner.records[-1]})
    ne_active=None;return r
def ne_finish_capture(receipt):
    assert ne_active is None and ne_object is not None and ne_new_calls==ne_old_calls==ne_name_prepare==len(ne_seen)==4827 and ne_nonname_prepare==ne_nonname_execute==4515
    assert receipt==ne_object.receipt() and receipt['actual_live_name_calls']==receipt['actual_Names_present']==4827
    ne_abort();path=OUT/'NAME-LIVE-RAW.jsonl.gz'
    h=hashlib.sha256()
    with path.open('rb')as f:
        for v in iter(lambda:f.read(1<<20),b''):h.update(v)
    info={'status':'ACTUAL_W82_NAME_LIVE_CAPTURE_BEFORE_ORIGINAL_FULL_GATE_NOT_PASS','raw_sha256':ne_digest.hexdigest(),'raw_bytes':ne_raw_size,'gzip_sha256':h.hexdigest(),'gzip_bytes':path.stat().st_size,'actual_new_calls':ne_new_calls,'actual_old_name_calls':ne_old_calls,'actual_old_prepare_name_calls':ne_name_prepare,'actual_nonname_prepare_calls':ne_nonname_prepare,'actual_nonname_execute_calls':ne_nonname_execute,'actual_receipt':receipt,'no_entry_controls':ne_controls,'no_entry_ledger_sha256':sha((OUT/'NAME-LIVE-NO-ENTRY-CONTROLS.jsonl').read_bytes()),'no_entry_ledger_bytes':(OUT/'NAME-LIVE-NO-ENTRY-CONTROLS.jsonl').stat().st_size}
    ne_durable_json('NAME-LIVE-PRECOMPARISON.json',info);return info

# Proposed additional joint independent witness, not a new semantic owner.
# Exact W82 observer/project keeps its original selected and old-kernel order.
w82_combined_entry=gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_fixed_source_formal_totality_statement_name_environment
w82_combined_args={**w79_args,'name_environment_manifest':NE_MANIFEST,'name_environment_manifest_sha256':sha(NE_MANIFEST.read_bytes())}
assert len(w82_combined_args)==76 and len(ne_args)==64
w82_join_refusals=[];w82_join_attempts=[]
def w82_no_mapping(*a,**kw):
    w82_join_attempts.append('unexpected mapping/final entry')
    raise AssertionError('five-owner preadmission crossed mapping/final boundary')
def w82_refuse(label,kw):
    before=len(w82_join_attempts)
    try:w82_combined_entry(**kw)
    except (ValueError,TypeError,OSError)as e:
        row={'label':label,'actual_error_type':type(e).__name__,'actual_error':str(e),'actual_mapping_final_entry_delta':len(w82_join_attempts)-before}
        w79_append('W82-COMBINED-PREMAPPING-CONTROLS.jsonl',row);w82_join_refusals.append(row)
    else:raise AssertionError(label)
    assert len(w82_join_attempts)==before
with ExitStack()as w82_sentinels:
    for m in (construction,formal_owner,totality_owner,statement_route_owner,typed_owner,ne_owner):
        w82_sentinels.enter_context(patch.object(m,'NativeHiaJsonImage',w82_no_mapping))
    w82_sentinels.enter_context(patch.object(new._Native,'__enter__',w82_no_mapping))
    w82_sentinels.enter_context(patch.object(flat_final_owner,'document_original_flat_author_final_v2_graph_native_span_module_tape_expression_route_typed_request_formal_entry_totality_projection_statement_route_name_environment',w82_no_mapping))
    for label,change in [('name-none-path',{'name_environment_manifest':None}),('name-none-digest',{'name_environment_manifest_sha256':None}),('name-both-none',{'name_environment_manifest':None,'name_environment_manifest_sha256':None}),('name-wrong-digest',{'name_environment_manifest_sha256':'0'*64}),('old-typed-required',{'typed_request_manifest':None}),('old-route-required',{'expression_route_manifest_sha256':'0'*64})]:
        w82_refuse(label,{**w82_combined_args,**change})
    for label,k in [('name-omitted-path','name_environment_manifest'),('name-omitted-digest','name_environment_manifest_sha256')]:
        w82_refuse(label,{a:b for a,b in w82_combined_args.items()if a!=k})
assert len(w82_join_refusals)==8 and not w82_join_attempts
w82_join_rows=[]
def w82_joint_name_project(owner,residual,b,e):
    # Independent same-owner witness before original W82 observer. This does
    # NOT select key/SSA/type; only existing physical source/owner identities,
    # actual current coordinate, formal-restored function and totality binding.
    f=formal_trace.object;s=statement_trace.owner;t=totality_trace.owner;r=owner.router
    visit=r.active[-1];coord=r.records[visit]['coordinate'];slot=coord[0]
    assert r.residual is residual.receiver and residual.totality_bindings is t.binding
    assert owner.origin[0] is f.origin[0] is s.origin[0] is t.origin[0] is actual_selected_source
    assert f.bindings[slot][0] is s.functions[slot]['function'] is b.node
    assert t.strong[id(e)][0] is e and r.reverse.get(tuple(coord))is e and s.active and s.active[-1]['slot']==slot
    assert len(w82_join_rows)==ne_new_calls==ne_old_calls==ne_name_prepare
    active=s.active[-1];z=active['z']
    assert active['mode']==1 and type(z)is tuple and len(z)==24 and z[3]==slot and z[4]==active['i'] and z[5]==1
    native_action=z[6];allowed=[active['i']]
    if native_action==5:allowed.append(z[13])
    elif native_action in (6,7):allowed.extend(x for x in (z[13],z[15]) if x)
    allowed=list(dict.fromkeys(allowed))
    assert all(type(x)is int and x>0 for x in allowed) and coord[1] in allowed, 'actual active native statement root/guard/eager arm relation'
    action_bytes=struct.pack('<24Q',*z)
    row={'actual_active_visit':visit,'actual_coordinate':coord,'actual_current_statement_slot':s.active[-1]['slot'],'actual_current_statement_ordinal':active['i'],'actual_current_statement_mode':active['mode'],'actual_active_native_action':native_action,'actual_active_native_arm_refs':[z[13],z[15]],'actual_native_allowed_statement_refs':allowed,'actual_active_native_route_output_sha256':sha(action_bytes),'actual_totality_node':t.binding[id(e)],'actual_formal_statement_function_object_equal':True,'actual_same_native_totality_mapping':True,'actual_strong_expression_object_equal':True,'actual_current_source_sha256':sha(actual_selected_source),'actual_before_name_native_entry_count':ne_new_calls}
    w79_append('W82-COMBINED-IDENTITY-CURRENT.jsonl',row)
    w82_join_rows.append(row)
    return diag_call('name_trace_project_total',ne_trace_project,owner,residual,b,e)

def diag_joint_name_project(owner,residual,b,e):
    return diag_call('name_joint_project_total',w82_joint_name_project,owner,residual,b,e)

with ExitStack() as selected_patch_stack:
    totality_trace.install(selected_patch_stack,forbidden)
    formal_trace.install(selected_patch_stack,forbidden)
    statement_trace.install(selected_patch_stack,forbidden)
    selected_patch_stack.enter_context(patch.object(formal_owner,'make_native_formal_entry_builder',w79_formal_factory))
    selected_patch_stack.enter_context(patch.object(ne_owner._OriginalNameEnvironment,'project',diag_joint_name_project))
    selected_patch_stack.enter_context(patch.object(ne_owner,'_invoke',ne_trace_invoke))
    selected_patch_stack.enter_context(patch.object(ne_owner._OriginalNameEnvironment,'finish',ne_trace_finish))
    selected_patch_stack.enter_context(patch.object(residual_owner.AuthorResidualExpressionImage,'_execute',ne_trace_execute))
    selected_patch_stack.enter_context(patch.object(residual_owner.AuthorResidualExpressionImage,'_prepare',ne_trace_prepare))
    selected_patch_stack.enter_context(patch.object(typed_owner._OriginalTypedRequest,'capture_table',trace_typed_capture))
    selected_patch_stack.enter_context(patch.object(new,'project',trace_project_header))
    selected_patch_stack.enter_context(patch.object(typed_owner._OriginalTypedRequest,'witness_table',trace_typed_witness))
    selected_patch_stack.enter_context(patch.object(typed_owner._OriginalTypedRequest,'project',trace_typed_project))
    selected_patch_stack.enter_context(patch.object(typed_owner,'_invoke',trace_typed_invoke))
    selected_patch_stack.enter_context(patch.object(typed_owner.oldsemantic,'_invoke',trace_typed_semantic_invoke))
    selected_patch_stack.enter_context(patch.object(typed_owner.oldsemantic,'frame',trace_typed_old_frame))
    selected_patch_stack.enter_context(patch.object(typed_owner.oldframe,'frame',forbidden))
    selected_patch_stack.enter_context(patch.object(route_owner._OriginalExpressionRoute,'begin',trace_route_begin))
    selected_patch_stack.enter_context(patch.object(route_owner._OriginalExpressionRoute,'finish',trace_route_finish))
    selected_patch_stack.enter_context(patch.object(route_owner,'_invoke',observe_route_invoke))
    selected_patch_stack.enter_context(patch.object(operation_owner,'make_operation_author_builder',observe_operation_factory))
    selected_patch_stack.enter_context(patch.object(new,'make_envelope_layout_builder',observe_layout_factory))
    selected_patch_stack.enter_context(patch.object(new,'make_expression_author_builder',forbidden))
    selected_patch_stack.enter_context(patch.object(polarity_owner,'make_residual_expression_polarity_author_builder',forbidden))
    selected_patch_stack.enter_context(patch.object(old_root_owner._OriginalRootTape,'__enter__',forbidden))
    selected_patch_stack.enter_context(patch.object(source_owner._Expression,'plan',forbidden))
    selected_patch_stack.enter_context(patch.object(root_owner._OriginalExpressionV2Span,'plan',forbidden))
    selected_patch_stack.enter_context(patch.object(typed_owner._OriginalExpressionV2SpanTyped,'plan_projected',trace_event_plan))
    selected_patch_stack.enter_context(patch.object(root_owner._OriginalSpanTape,'selected_event',trace_event_select))
    selected_patch_stack.enter_context(patch.object(typed_owner,'_canonical_tokens',trace_event_serializer))
    selected_patch_stack.enter_context(patch.object(root_owner.AuthorExpressionImage,'plan',forbidden))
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
    selected_patch_stack.enter_context(patch.object(construction,'_invoke',source_invoke))
    selected_patch_stack.enter_context(patch.object(construction,'_construct_original_source',source_construct))
    selected_patch_stack.enter_context(patch.object(new,'_parse_source',observe_source_parse))
    selected_patch_stack.enter_context(patch.object(gen,'source_program',forbidden))
    selected_patch_stack.enter_context(patch.object(gen,'SOURCE',None))
    selected_patch_stack.enter_context(patch.object(gen,'keyword_source',forbidden))
    selected_patch_stack.enter_context(patch.object(gen,'effect_source',forbidden))
    diag_mark('before_original_selected_call')
    result,final_core,actual_author,final_receipt=w82_combined_entry(**w82_combined_args)
    diag_mark('after_original_selected_return')
    assert final_receipt['actual_selected_fixed_source_construction_receipt']==actual_source_receipt and final_receipt['selected_fixed_original_source_construction_native'] is True
    assert len(actual_source_parse_calls)==1 and len(source_observed)==176
    assert final_receipt['selected_combined_fixed_original_author_union'] is True
    assert len(w79_joint_witness)==1
    assert host_renderer_sentinel.call_count==0
ne_live_capture=ne_finish_capture(final_receipt['actual_selected_name_environment_receipt'])
diag_mark('after_name_live_capture')
assert len(w82_join_rows)==4827
assert len(selected_verifier_calls)==1
# Durably capture actual selected typed output before any final independent comparison.
# This is not a PASS record; assertions and all gates below remain required.
import os as evidence_os
def durable_capture(name,record):
    data=pack(record);compressed=gzip.compress(data,mtime=0)
    with (OUT/name).open('xb') as evidence_file:
        evidence_file.write(compressed);evidence_file.flush();evidence_os.fsync(evidence_file.fileno())
    fd=evidence_os.open(OUT,evidence_os.O_RDONLY|evidence_os.O_DIRECTORY)
    try:evidence_os.fsync(fd)
    finally:evidence_os.close(fd)
    return {'raw_sha256':sha(data),'gzip_sha256':sha(compressed),'raw_bytes':len(data),'gzip_bytes':len(compressed)}
precomparison_capture={'status':'ACTUAL_SELECTED_TYPED_RAW_CAPTURE_BEFORE_FINAL_INDEPENDENT_COMPARISONS_NOT_PASS','actual_typed_receipt':final_receipt['actual_selected_typed_request_mode2_receipt'],'actual_mode0_order':typed_mode0_order,'actual_order_trace':typed_order,'actual_preinvoke_binding_refusals':typed_controls,'actual_mode2_native_calls':typed_projection_calls,'actual_original_semantic_calls':typed_semantic_calls,'actual_mode1_live_receipt':final_receipt['actual_selected_expression_route_mode1_receipt'],'actual_source_origin':str(Path(typed_owner.__file__).resolve()),'actual_original_semantic_origin':str(Path(typed_owner.oldsemantic.__file__).resolve()),'actual_mode1_origin':str(Path(route_owner.__file__).resolve()),'actual_generation_origin':str(Path(gen.__file__).resolve()),'typed_full_gate_pass_claimed':False,'current_cold_admission':False,'default_changed':False}
precomparison_capture_id=durable_capture('TYPED-REQUEST-RAW-PRECOMPARISON.json.gz',precomparison_capture)
projection_actual=totality_trace.report(final_receipt['actual_selected_totality_projection_receipt'])
projection_capture_id=durable_capture('LIVE-TOTALITY-RAW-PRECOMPARISON.json.gz',projection_actual)
formal_actual=formal_trace.report(final_receipt['actual_selected_formal_entry_mode3_receipt'])
formal_capture_id=durable_capture('FORMAL-ENTRY-RAW-PRECOMPARISON.json.gz',{**formal_actual,'status':'ACTUAL_FORMAL_ENTRY_CAPTURE_BEFORE_FINAL_INDEPENDENT_CHECKS_NOT_PASS'})
statement_actual=statement_trace.report(final_receipt['actual_selected_statement_route_receipt'])
statement_capture_id=durable_capture('LIVE-STATEMENT-RAW-PRECOMPARISON.json.gz',statement_actual)
diag_mark('after_original_precomparisons')
assert calls==[] and len(result)==21
# New live observations compared only after the full selected author returned.
route_receipt=final_receipt['actual_selected_expression_route_mode1_receipt']
assert route_obj.complete and route_native_calls==13410 and route_parent_control and len(route_controls)==12 and len(route_intervals)==13410
assert route_receipt['manifest_sha256']==sha(EXPRESSION_ROUTE.read_bytes()) and route_receipt['actual_live_visits']==13410 and route_receipt['actual_selected_semantic_postorder_count']==4068 and route_receipt['hosted_typed_HIAEXP01_frame_remains'] is True
assert all(r['actual_native_entry_delta']==r['actual_selected_semantic_delta']==r['actual_effect_delta']==0 and r['active_parent_and_all_state_unchanged'] for r in route_controls)
prior_routes=load(W57_RESIDUAL,'f8a61917cb8f84d035b884983a7444f1d1820c26c8fae5c25fe5ac6b57afe268')
detached_route=load(W64_REPORT,'8877cffbf521beac0b2e8a91c5f793144609959d26907e86b3ff6447d6d042a1')
assert route_receipt['actual_semantic_postorder']==prior_routes['native_plan_visit_order']
assert route_effects==prior_routes['actual_direct_effects']
assert len(route_effects)==9405 and all(r.get('after') is not None for r in route_effects)
from collections import Counter
assert Counter(r['kind'] for r in route_effects)=={'memo':8961,'fresh':222,'jump':111,'branch':111}
oldvis=prior_routes['actual_expression_visits'];selectedvis=route_receipt['actual_live_route_records'];assert len(oldvis)==len(selectedvis)==len(detached_route['actual_visits'])==13410
for i,(a,b,c) in enumerate(zip(selectedvis,oldvis,detached_route['actual_visits'],strict=True)):
    r=b['expression_ref'];assert i==a['visit']==b['coordinate']==c['visit']
    assert a['root_label']=='original:'+r['function']+':'+str(r['statement_row']) and a['coordinate'][1:]==[r['statement_row'],r['node']] and a['native_kind']==r['kind']
    assert a['parent']==b['parent'] and a['actual_direct_child_visits']==b['children'] and a['actual_direct_child_results']==[oldvis[j]['result']for j in b['children']]
    assert a['before']==b['before'] and a['after']==b['after'] and a['result']==b['result']
    assert route_intervals[i]['effect_start']==b['effect_start'] and route_intervals[i]['effect_end']==b['effect_end']
    assert a['actual_output_hex']==c['actual_output_hex'] and a['packet_sha256']==c['packet_sha256'] and a['actual_full_output_sha256']==c['actual_full_output_sha256'] and a['actual_workspace_sha256']==c['actual_workspace_sha256']
    if b['route']=='NATIVE_SELECTED':assert a['old_native_semantic_plan_index']==b['native_plan_index']
    else:assert 'old_native_semantic_plan_index' not in a
# Independent direct effect readback against current selected verified raw Core.
rawfn={f['name']:{b['id']:b for b in f['blocks']} for f in result[0]['functions']}
for e in route_effects:
    blocks=rawfn[result[2][e['function']]];b=blocks[e['block']]
    if e['kind']=='memo' and e['emitted']:assert b['ops'][e['raw_operation_index']]==e['raw_operation']
    elif e['kind']=='fresh':assert blocks[e['result']['block']]['params']==e['result']['params']
    elif e['kind'] in ('jump','branch'):assert b['term']==e['result']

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
assert source==actual_selected_source and len(actual_source_parse_calls)==1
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
v2_comparison=diag_call('compare_v2',compare_v2,PROOF_ROOT,er,return_receipt,old_expr)
graph_comparison=diag_call('compare_graph',compare_graph,PROOF_ROOT,graph_receipt,lr,fr,cr,final_core)
final_typed_comparison=diag_call('compare_final_typed',compare_final_typed_graph_output,PROOF_ROOT,final_core,actual_author,postfold)
# Old expression provenance substitution only for detached prior projection,
# after every actual v2 expression/return event was compared exactly.
legacy_compatible={**legacy,'expression_receipt':old_expr}
for k,v in [('actual_legacy_seven',legacy_compatible),('actual_layout_receipt',layout),('actual_parser_canonical_receipt',native),('actual_branch_receipt',branch),('actual_statement_action_receipt',action),('actual_residual_receipt',residual)]:assert diag_call('old_compatible_parse',json.loads,diag_call('old_compatible_pack',pack,v))==old16[k],k
assert diag_call('old_compatible_parse',json.loads,diag_call('old_compatible_pack',pack,operation))==old17['actual_operation_receipt']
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
with ExitStack() as legacy_guard_stack:
    legacy_guard_stack.enter_context(patch.object(route_owner._OriginalExpressionRoute, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(old_root_owner._OriginalRootTape, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(root_owner._OriginalSpanTape, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(root_owner, 'NativeHiaJsonImage', forbidden))
    legacy_guard_stack.enter_context(patch.object(module_owner._OriginalModuleTape, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(module_owner, 'NativeHiaJsonImage', forbidden))
    legacy_guard_stack.enter_context(patch.object(module_owner, '_admit', forbidden))
    legacy_guard_stack.enter_context(patch.object(typed_owner._OriginalTypedRequest,'__enter__',forbidden))
    legacy_guard_stack.enter_context(patch.object(typed_owner,'NativeHiaJsonImage',forbidden))
    ordinary,ordinary_names=gen.document(compact=False);assert ordinary==raw and ordinary_names==names and gen.document()[0]==folded and render_assembly(folded).encode()==actual_author
negative=[];negative_pair=[]
from hepta import hia_author_operation_json_native as json_owner
with ExitStack() as legacy_guard_stack:
    legacy_guard_stack.enter_context(patch.object(route_owner._OriginalExpressionRoute, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(old_root_owner._OriginalRootTape, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(module_owner._OriginalModuleTape, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(module_owner, 'NativeHiaJsonImage', forbidden))
    legacy_guard_stack.enter_context(patch.object(root_owner._OriginalSpanTape, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(root_owner, 'NativeHiaJsonImage', forbidden))
    legacy_guard_stack.enter_context(patch.object(source_owner._Native, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(action_owner.AuthorStatementActionImage, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(residual_owner.AuthorResidualExpressionImage, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(operation_owner.AuthorOperationRecordImage, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(envelope_owner.AuthorEnvelopeImage, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(json_owner.AuthorOperationJsonImage, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(polarity_owner.AuthorShortCircuitPolarityImage, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(format_owner._Leaf, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(graph_owner._Leaf, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(v2_owner.OriginalExpressionV2, '__enter__', forbidden))
    legacy_guard_stack.enter_context(patch.object(flat_final_owner, 'installed_renderer', forbidden))
    legacy_guard_stack.enter_context(patch.object(typed_owner._OriginalTypedRequest,'__enter__',forbidden))
    legacy_guard_stack.enter_context(patch.object(typed_owner,'NativeHiaJsonImage',forbidden))
    for k in all_pair_names:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
    for base in ('expression','polarity','lmr','fwm','fmr','fbt','fop','fen','renderer','span_tape','module_tape','expression_route','signature_table','typed_request'):
        for keys in ((base+'_manifest',),(base+'_manifest_sha256',),(base+'_manifest',base+'_manifest_sha256')):
            bad={**args,**dict.fromkeys(keys,None)}
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
            except (ValueError,TypeError,OSError) as e:negative_pair.append({'profile':base,'missing':list(keys),'error':type(e).__name__})
            else:raise AssertionError(keys)
    version_refusals=[]
    old_v1_args={**args,'expression_manifest':Path(old_v1_expression['manifest']),'expression_manifest_sha256':old_v1_expression['manifest_sha256']}
    try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**old_v1_args)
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
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
        except ValueError as e:root_admission_controls.append({'profile':'root-tape','case':'wrong-fixed-manifest-tuple','actual_error':str(e),'mutated_sha256':sha(bad_tuple.read_bytes())})
        else:raise AssertionError('wrong root manifest tuple accepted')
        bad_image=d/root_owner.IMAGE_NAME;image=bytearray((SPAN_TAPE.parent/root_owner.IMAGE_NAME).read_bytes());image[0]^=1;bad_image.write_bytes(image);same_manifest=d/'manifest.json';same_manifest.write_bytes(SPAN_TAPE.read_bytes())
        bad={**args,'span_tape_manifest':same_manifest}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
        except ValueError as e:root_admission_controls.append({'profile':'root-tape','case':'wrong-fixed-image-bytes','actual_error':str(e),'mutated_sha256':sha(bad_image.read_bytes())})
        else:raise AssertionError('wrong root image accepted')
        bad_source=d/'mutated.hepta';src=bytearray(root_owner.SOURCE.read_bytes());src[-1]^=1;bad_source.write_bytes(src)
        with patch.object(root_owner,'SOURCE',bad_source):
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**args)
            except ValueError as e:root_admission_controls.append({'profile':'root-tape','case':'wrong-fixed-source-bytes','actual_error':str(e),'mutated_sha256':sha(bad_source.read_bytes())})
            else:raise AssertionError('wrong root source accepted')
    assert len(root_admission_controls)==3
    # New fixed module manifest tuple/source/image refusals under all mapping sentinels.
    module_admission_controls=[]
    with tempfile.TemporaryDirectory(prefix='module-admission-') as td:
        d=Path(td);bad_tuple=d/'bad-tuple.json';manifest=json.loads(MODULE_TAPE.read_bytes());manifest['standalone_report_raw_sha256']='0'*64;bad_tuple.write_bytes(pack(manifest))
        bad={**args,'module_tape_manifest':bad_tuple,'module_tape_manifest_sha256':sha(bad_tuple.read_bytes())}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
        except ValueError as e:module_admission_controls.append({'profile':'module-tape','case':'wrong-fixed-manifest-tuple','actual_error':str(e),'mutated_sha256':sha(bad_tuple.read_bytes())})
        else:raise AssertionError('wrong module manifest tuple accepted')
        image_path=d/module_owner.IMAGE_NAME;image=bytearray((MODULE_TAPE.parent/module_owner.IMAGE_NAME).read_bytes());image[0]^=1;image_path.write_bytes(image);same=d/'manifest.json';same.write_bytes(MODULE_TAPE.read_bytes())
        bad={**args,'module_tape_manifest':same}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
        except ValueError as e:module_admission_controls.append({'profile':'module-tape','case':'wrong-fixed-image-bytes','actual_error':str(e),'mutated_sha256':sha(image_path.read_bytes())})
        else:raise AssertionError('wrong module image accepted')
        bad_source=d/'mutated.hepta';src=bytearray(module_owner.SOURCE.read_bytes());src[-1]^=1;bad_source.write_bytes(src)
        with patch.object(module_owner,'SOURCE',bad_source):
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**args)
            except ValueError as e:module_admission_controls.append({'profile':'module-tape','case':'wrong-fixed-source-bytes','actual_error':str(e),'mutated_sha256':sha(bad_source.read_bytes())})
            else:raise AssertionError('wrong module source accepted')
    assert len(module_admission_controls)==3
    route_admission_controls=[]
    with tempfile.TemporaryDirectory(prefix='route-admission-') as td:
        d=Path(td);bad_tuple=d/'bad-tuple.json';manifest=json.loads(EXPRESSION_ROUTE.read_bytes());manifest['standalone_report_raw_sha256']='0'*64;bad_tuple.write_bytes(pack(manifest))
        bad={**args,'expression_route_manifest':bad_tuple,'expression_route_manifest_sha256':sha(bad_tuple.read_bytes())}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
        except ValueError as e:route_admission_controls.append({'case':'wrong-fixed-manifest-tuple','actual_error':str(e),'mutated_sha256':sha(bad_tuple.read_bytes())})
        else:raise AssertionError('wrong route manifest tuple accepted')
        image_path=d/route_owner.IMAGE_NAME;image=bytearray((EXPRESSION_ROUTE.parent/route_owner.IMAGE_NAME).read_bytes());image[0]^=1;image_path.write_bytes(image);same=d/'manifest.json';same.write_bytes(EXPRESSION_ROUTE.read_bytes())
        bad={**args,'expression_route_manifest':same}
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**bad)
        except ValueError as e:route_admission_controls.append({'case':'wrong-fixed-image-bytes','actual_error':str(e),'mutated_sha256':sha(image_path.read_bytes())})
        else:raise AssertionError('wrong route image accepted')
        bad_source=d/'mutated.hepta';src=bytearray(route_owner.SOURCE.read_bytes());src[-1]^=1;bad_source.write_bytes(src)
        with patch.object(route_owner,'SOURCE',bad_source):
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**args)
            except ValueError as e:route_admission_controls.append({'case':'wrong-fixed-source-bytes','actual_error':str(e),'mutated_sha256':sha(bad_source.read_bytes())})
            else:raise AssertionError('wrong route source accepted')
    assert len(route_admission_controls)==3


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
    typed_admission_controls=[]
    for mode,role,manifest in [(0,'signature_table',SIGNATURE_TABLE),(2,'typed_request',TYPED_REQUEST)]:
        with tempfile.TemporaryDirectory(prefix='typed-admission-') as td:
            d=Path(td);badt=d/'bad-tuple.json';v=json.loads(manifest.read_bytes());v['standalone_report_raw_sha256']='0'*64;badt.write_bytes(pack(v))
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**{**args,role+'_manifest':badt,role+'_manifest_sha256':sha(badt.read_bytes())})
            except ValueError as e:typed_admission_controls.append({'mode':mode,'case':'wrong-fixed-manifest-tuple','actual_error':str(e),'mutated_sha256':sha(badt.read_bytes())})
            else:raise AssertionError('wrong native mode manifest tuple accepted')
            nm=typed_owner.SPECS[mode][4];im=bytearray((manifest.parent/nm).read_bytes());im[0]^=1;(d/nm).write_bytes(im);same=d/'manifest.json';same.write_bytes(manifest.read_bytes())
            try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**{**args,role+'_manifest':same})
            except ValueError as e:typed_admission_controls.append({'mode':mode,'case':'wrong-fixed-image-bytes','actual_error':str(e),'mutated_sha256':sha(im)})
            else:raise AssertionError('wrong native mode image accepted')
            for m in (0,2):
                p=typed_owner.SPECS[m][1];src=bytearray((typed_owner.HERE/p).read_bytes())
                if m==mode:src[-1]^=1
                (d/p).write_bytes(src)
            with patch.object(typed_owner,'HERE',d):
                try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request(**args)
                except ValueError as e:typed_admission_controls.append({'mode':mode,'case':'wrong-fixed-source-bytes','actual_error':str(e),'mutated_sha256':sha((d/typed_owner.SPECS[mode][1]).read_bytes())})
                else:raise AssertionError('wrong native mode source accepted')
    assert len(typed_admission_controls)==6
    typed_profile_refusals=[]
    for label,other in [('typed-without-mode1',{'expression_route_manifest':None,'expression_route_manifest_sha256':None}),('typed-only-mode0',{'typed_request_manifest':None,'typed_request_manifest_sha256':None}),('typed-only-mode2',{'signature_table_manifest':None,'signature_table_manifest_sha256':None})]:
        try:new._document_original_source_layout_envelope(gen,source=source,verify_selected_bytes=True,return_adaptation_v2=True,**{**inner,**other})
        except ValueError as e:typed_profile_refusals.append({'label':label,'actual_error':str(e)})
        else:raise AssertionError(label)
    assert len(typed_profile_refusals)==3

assert calls==[] and len(negative)==31 and len(negative_pair)==42 and len(version_refusals)==2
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
assert not any(n.startswith('experiments.hia_hcl2') for n in sys.modules)
report={'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_'+MODE,'actual_legacy_seven':legacy_compatible,'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':action,'actual_residual_receipt':residual,'actual_operation_receipt':operation,'actual_envelope_receipt':envelope,'actual_operation_json_receipt':json_receipt,'prior17_exact':True,'actual_native_envelope_leaf_bytes_exact':True,'actual_native_operation_json_leaf_exact':MODE=='19','selected_raw_core_bytes':len(selected),'selected_raw_core_sha256':sha(selected),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'negative_pins':[x for x in old_negative if x['pin']!='polarity'],'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
report['selected_immutable_byte_verifier']=selected_verifier_calls[0];report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES'
diag_mark('before_old19_pack')
b=diag_call('old19_pack',pack,report);assert b==prior_direct_raw,'all compatible prior selected19 immutable-byte receipt fields exact after truthful v2 provenance comparison'
diag_call('old19_write',(OUT/'INDEPENDENT-PRIOR19-PROJECTION.json.gz').write_bytes,diag_call('old19_gzip',gzip.compress,b,mtime=0))
diag_mark('after_old19_gzip_write')
fixed_joint_comparison=diag_call('fixed_joint_compare',compare_fixed_joint,PROOF_ROOT,report,polarity)
diag_mark('after_fixed_joint_compare')
actual_common_author={**report,'status':'ACTUAL_COMMON_FLAT_AUTHOR_V2_POLARITY_TYPED_GRAPH','actual_legacy_seven':legacy,'actual_return_adaptation_receipt':return_receipt,'actual_new_polarity_receipt':polarity,'actual_graph_materialization_receipt':graph_receipt,'actual_prior_projection_comparison_only':True,'actual_v2_comparison':v2_comparison,'actual_graph_comparison':graph_comparison,'actual_fixed_joint_comparison':fixed_joint_comparison}
actual_author_raw=diag_call('common_author_pack',pack,actual_common_author);diag_call('common_author_write',(OUT/'ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz').write_bytes,diag_call('common_author_gzip',gzip.compress,actual_author_raw,mtime=0))
diag_mark('after_common_author_gzip_write')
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
diag_mark('after_PASS19')

assert len(binding_controls)==6
span_report={'status':'PASS_ACTUAL_STAGE_B_LIVE_ORIGINAL_INTERIOR_SPAN_TAPE','actual_span_receipt':span_receipt,'actual_root_trace':root_trace,'actual_live_event_trace':event_trace,'actual_live_binding_refusals':binding_controls,'actual_detached_native_refusals':root_control_actual,'actual_detached_positive_controls':root_positive_actual,'actual_detached_decoder_refusals':decoder_actual,'actual_span_manifest_pin_refusals':[x for x in negative if x['pin']=='span_tape'],'actual_span_required_pair_refusals':[x for x in negative_pair if x['profile']=='span_tape'],'actual_span_tuple_source_image_refusals':root_admission_controls,'actual_original_source_raw_sha256':sha(source),'actual_W59_standalone_raw_sha256':'0571827d7b30e08e62e3545215c450df9f92cc4bd19962597bd7376843ef5693','actual_common_report_raw_sha256':sha(b),'actual_source_support_sha256':SUPPORT_SHA,'actual_package_scope':STAGE_SCOPE,'actual_original_host_root_event_fallback_calls':0,'all_original_common_qualifier_checks_executed':True,'old_full_module_tape_remains_unchanged':False,'current_cold_admission':False,'default_changed':False,'runtime_execution':False}
rr=pack(span_report);(OUT/'SPAN-TAPE-REPORT.json.gz').write_bytes(gzip.compress(rr,mtime=0))
print('PASS_STAGE_B',sha(rr),'roots',len(roots),'events',len(events))
diag_mark('after_PASS_B')

prior_W60=load(W60_PRIOR/'REPORT.json.gz','4293e31e4f8b3da880deba1a766b8f59abd04097b37d3db97c309c183e8890c2')
prior_span=load(W60_PRIOR/'SPAN-TAPE-REPORT.json.gz','50e7c142c57af3f6567f422b526da4f32e9ab32c45d530d8c808dd10b5bb31ac')
assert {k:v for k,v in report.items() if k not in ('actual_all_manifest_pin_refusals','actual_all_required_pair_refusals')}=={k:v for k,v in prior_W60.items() if k not in ('actual_all_manifest_pin_refusals','actual_all_required_pair_refusals')}
assert [x for x in report['actual_all_manifest_pin_refusals'] if x['pin'] not in ('module_tape','expression_route','signature_table','typed_request')]==prior_W60['actual_all_manifest_pin_refusals']
assert [x for x in report['actual_all_required_pair_refusals'] if x['profile'] not in ('module_tape','expression_route','signature_table','typed_request')]==prior_W60['actual_all_required_pair_refusals']
assert {k:v for k,v in span_report.items()if k not in ('actual_common_report_raw_sha256','old_full_module_tape_remains_unchanged')}=={k:v for k,v in prior_span.items()if k not in ('actual_common_report_raw_sha256','old_full_module_tape_remains_unchanged')}
module_report={'status':'PASS_ACTUAL_STAGE_C_LIVE_ORIGINAL_MODULE_NEUTRAL_SKELETON','actual_module_receipt':module_receipt,'actual_module_trace':module_trace,'actual_original_captures':module_captures,'actual_live_binding_refusals':module_binding_controls,'actual_module_manifest_pin_refusals':[x for x in negative if x['pin']=='module_tape'],'actual_module_required_pair_refusals':[x for x in negative_pair if x['profile']=='module_tape'],'actual_module_tuple_source_image_refusals':module_admission_controls,'actual_module_profile_refusals':module_profile_refusals,'actual_detached_native_refusals':mod_neg,'actual_detached_capacity_positives':mod_pos,'actual_detached_output_refusals':mod_output_controls,'actual_standalone_report_raw_sha256':'6760745ce62f60d199c0f29c51d972dfd919b4280bc486a1ae90efc18e91498f','actual_prior_W60_span_raw_sha256':'50e7c142c57af3f6567f422b526da4f32e9ab32c45d530d8c808dd10b5bb31ac','actual_current_common_raw_sha256':sha(b),'actual_current_span_raw_sha256':sha(rr),'actual_source_support_sha256':SUPPORT_SHA,'actual_package_scope':STAGE_SCOPE,'all_original_common_qualifier_checks_executed':True,'selected_module_neutral_tape_native':True,'original_AST_semantic_Builder_retained':True,'current_cold_admission':False,'default_changed':False,'runtime_execution':False}
mr=pack(module_report);(OUT/'MODULE-TAPE-REPORT.json.gz').write_bytes(gzip.compress(mr,mtime=0))
print('PASS_STAGE_C_LIVE',sha(mr),'module passes',2,'functions/root splices each',126,2782)
diag_mark('after_PASS_C')

# Prior W61 complete actual projection independent only after selected output.
prior_W61=load(W61_PRIOR/'REPORT.json.gz','0b389d2347fb2eb8f6c40c42a2918e77448f13d8712d352178e17790b64419a8')
projected=dict(report)
projected['actual_all_manifest_pin_refusals']=[x for x in projected['actual_all_manifest_pin_refusals'] if x['pin'] not in ('expression_route','signature_table','typed_request')]
projected['actual_all_required_pair_refusals']=[x for x in projected['actual_all_required_pair_refusals'] if x['profile'] not in ('expression_route','signature_table','typed_request')]
assert projected==prior_W61
prior_module_raw=gzip.decompress((W61_PRIOR/'MODULE-TAPE-REPORT.json.gz').read_bytes());assert sha(prior_module_raw)=='4bca439eceba7c225098005160ce4a72bfa4fd5fe0f856b1324939f8fd59d16b';prior_module=json.loads(prior_module_raw)
assert {k:v for k,v in module_report.items() if k not in ('actual_current_common_raw_sha256','actual_current_span_raw_sha256')}=={k:v for k,v in prior_module.items() if k not in ('actual_current_common_raw_sha256','actual_current_span_raw_sha256')}
# Native raw packet and effect attribution proof independent of host frame typing.
mode1_corpus=load(W64_CORPUS,'7af78242aa5178b64b5527306d4f3bac243c1b14f010479dbe2ca98045b9640a')
assert len(mode1_corpus['visits'])==len(selectedvis)==13410
for a,c in zip(selectedvis,mode1_corpus['visits'],strict=True):
    assert a['packet_sha256']==c['packet_sha256'] and a['actual_output_sha256']==c['independent_expected_output_sha256']
route_report={'status':'PASS_ACTUAL_STAGE_D_MODE1_LIVE_PRE_RECURSION_ORIGINAL_EXPRESSION_ROUTE','actual_route_receipt':route_receipt,'actual_direct_effects':route_effects,'actual_effect_intervals':route_intervals,'actual_preinvoke_mutation_refusals':route_controls,'actual_fixed_manifest_pin_refusals':[x for x in negative if x['pin']=='expression_route'],'actual_required_pair_refusals':[x for x in negative_pair if x['profile']=='expression_route'],'actual_fixed_tuple_source_image_refusals':route_admission_controls,'actual_prior_W64_detached_raw_sha256':'8877cffbf521beac0b2e8a91c5f793144609959d26907e86b3ff6447d6d042a1','actual_prior_W61_common_raw_sha256':sha(gzip.decompress((W61_PRIOR/'REPORT.json.gz').read_bytes())),'actual_prior_W61_module_raw_sha256':sha(prior_module_raw),'actual_common_raw_sha256':sha(b),'actual_span_raw_sha256':sha(rr),'actual_module_raw_sha256':sha(mr),'all_existing_semantic_effect_receipts_exact':True,'existing_typed_HIAEXP01_frame_hosted':False,'mode1_subreceipt_standalone_profile':True,'native_selected_pre_recursion':True,'current_cold_admission':False,'runtime_execution':False,'default_changed':False}
dr=pack(route_report);(OUT/'EXPRESSION-ROUTE-REPORT.json.gz').write_bytes(gzip.compress(dr,mtime=0))
print('PASS_STAGE_D_MODE1_LIVE',sha(dr),'visits',len(selectedvis),'effects',len(route_effects))
diag_mark('after_PASS_D1')

# Fresh explicit detached controls after complete current selected owner. Inputs
# remain original frozen control packets and actual same-invocation returned
# native table/child records, never prior expected bytes as selected input.
typed_receipt=final_receipt['actual_selected_typed_request_mode2_receipt']
assert typed_object.complete and typed_projection_calls==typed_semantic_calls==len(typed_order)==4068 and len(typed_controls)==16 and typed_pending is None
assert typed_mode0_order==['native_return','independent_old_header_witness']
mode0_frozen=json.loads(MODE0_CONTROLS.read_bytes());mode2_frozen=load(MODE2_CORPUS,'89c3d0226310df878a1ea9037bdcf94cc4d193c3ea80f113537da40318bc6581')
mode0_prior=load(MODE0_REPORT,'03a0d29808bd777e3dba28d696020a25739e091b1a626866297753feb4fe4aee');mode2_prior=load(MODE2_REPORT,'7ce347ed6e1e2d146ba8bf6e717e676e1c61695050ff240781ca3d0e3e890a23')
mode0_packet=typed_owner.sigwire.frame(*typed_object.origin);table=typed_object.table
assert sha(mode0_packet)==mode0_frozen['packet_sha256']==mode0_prior['actual_packet_sha256'] and sha(table)==mode0_prior['actual_table_sha256']
mode0_actual=[];mode2_actual=[];mode0_native=mode2_native=semantic_native=None
by_visit={r['visit']:r for r in typed_receipt['actual_mode2_records']}
assert len(by_visit)==4068
try:
    m0,i0=typed_owner._admit(0,SIGNATURE_TABLE,sha(SIGNATURE_TABLE.read_bytes()));m2,i2=typed_owner._admit(2,TYPED_REQUEST,sha(TYPED_REQUEST.read_bytes()));om,oi=v2_owner._admit(V2,sha(V2.read_bytes()))
    mode0_native=typed_owner.NativeHiaJsonImage(i0,typed_owner.SPECS[0][5]);mode0_native._bind_manifest_source(typed_owner.SPECS[0][2])
    mode2_native=typed_owner.NativeHiaJsonImage(i2,typed_owner.SPECS[2][5]);mode2_native._bind_manifest_source(typed_owner.SPECS[2][2])
    semantic_native=typed_owner.NativeHiaJsonImage(oi,v2_owner.IMAGE_SHA256);semantic_native._bind_manifest_source(v2_owner.SOURCE_SHA256)
    for c in mode0_frozen['malformed']+mode0_frozen['positives']:
        b0=bytearray(mode0_packet)
        for off,h in c['patches']:
            v=bytes.fromhex(h);b0[off:off+len(v)]=v
        if c['cut']:del b0[-c['cut']:]
        b0=bytes(b0)+bytes.fromhex(c['extra']);assert sha(b0)==c['packet_sha256'] and len(b0)==c['packet_bytes']
        status,out,w=typed_old_invoke(mode0_native,i0,b0,c['capacity'],c['workspace']);assert w==b'\x6b'*c['workspace'] and sha(b0)==c['packet_sha256']
        if c['positive']:
            want=table
            if 'synthetic_return_code' in c:want=table[:88]+struct.pack('<Q',c['synthetic_return_code'])+table[96:]
            assert status==28288 and out[:status]==want and out[status:]==b'\xa5'*(c['capacity']-status)
        else:assert status==typed_owner.wire.FAIL and out==b'\xa5'*c['capacity']
        mode0_actual.append({'label':c['label'],'packet_sha256':sha(b0),'status':status,'output_sha256':sha(out),'workspace_sha256':sha(w),'guards_input_workspace_tail_exact':True})
    for c in mode2_frozen['malformed']+mode2_frozen['positives']+mode2_frozen['old_semantic_refusals']:
        if 'visit' in c:
            r=by_visit[c['visit']];route=route_obj.records[c['visit']];q,res,_=route_obj.roots[tuple(r['coordinate'][:2])];packet=typed_owner.wire.frame(*r['coordinate'],q,res,route_obj.source,bytes.fromhex(route['actual_output_hex']),table,r['actual_returned_child_rows']);want=bytes.fromhex(r['actual_native_output_hex'])
        else:packet=bytes.fromhex(c['packet_hex']);want=bytes.fromhex(c['expected_mode2_output_hex']) if 'expected_mode2_output_hex' in c else None
        assert sha(packet)==c['packet_sha256']
        status,out,w=typed_old_invoke(mode2_native,i2,packet,c['capacity'],c['workspace']);assert w==b'\x6b'*c['workspace'] and len(out)==c['capacity']
        row={'label':c['label'],'packet_sha256':sha(packet),'actual_status':status,'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w),'guards_input_workspace_tail_exact':True,'old_semantic_invoked':False}
        if want is None:assert status==typed_owner.wire.FAIL and out==b'\xa5'*c['capacity']
        else:
            assert status==456 and out[:456]==want and out[456:]==b'\xa5'*(c['capacity']-456)
            row['actual_output_sha256']=sha(want)
            if 'expected_mode2_output_hex' in c:
                st,sem,ws=typed_old_semantic_invoke(semantic_native,oi,out[64:456],192,16);assert st==typed_owner.wire.FAIL and sem==b'\xa5'*192 and ws==b'\x6b'*16
                row.update({'old_semantic_invoked':True,'actual_semantic_status':st,'actual_semantic_output_hex':None,'actual_semantic_output_full_sha256':sha(sem),'actual_semantic_workspace_sha256':sha(ws)})
        mode2_actual.append(row)
finally:
    for owner in (mode0_native,mode2_native,semantic_native):
        if owner is not None:owner._mapping.close()
detached_capture={'status':'ACTUAL_DETACHED_MODE0_MODE2_CONTROLS_BEFORE_PRIOR_COMPARISON_NOT_PASS','actual_detached_mode0_controls':mode0_actual,'actual_detached_mode2_controls':mode2_actual,'typed_full_gate_pass_claimed':False}
detached_capture_id=durable_capture('TYPED-REQUEST-DETACHED-RAW-PRECOMPARISON.json.gz',detached_capture)
assert mode0_actual==mode0_prior['actual_controls'] and mode2_actual==mode2_prior['actual_controls'] and len(mode0_actual)==76 and len(mode2_actual)==92
assert all(typed_owner._admit(m,*typed_object.pairs[m])==typed_object.admitted[m] for m in (0,2))

# Independent exact W67 effect/visit/common corpus and W68 raw projection/semantic output.
prior67=load(W67_PRIOR/'EXPRESSION-ROUTE-REPORT.json.gz','0cf4a072de3bf9a2752abb8d43d5eabcd83200e47c8d7a4e59b14eab35b5d739')
assert json.loads(pack(route_receipt))==prior67['actual_route_receipt'] and json.loads(pack(route_effects))==prior67['actual_direct_effects'] and json.loads(pack(route_intervals))==prior67['actual_effect_intervals']
assert route_controls==prior67['actual_preinvoke_mutation_refusals']
for i,(r,q,t0) in enumerate(zip(typed_receipt['actual_mode2_records'],mode2_prior['actual_selected'],typed_order,strict=True)):
    assert r['semantic_postorder']==q['semantic_postorder']==i and r['visit']==q['visit']==t0['visit']
    for k in ('packet_bytes','packet_sha256','actual_native_output_hex','actual_native_output_sha256','actual_full_output_sha256','actual_workspace_sha256','actual_status','target_slot','actual_semantic_status','actual_semantic_output_hex','actual_semantic_output_full_sha256','actual_semantic_workspace_sha256'):assert r[k]==q[k],(i,k)
    assert r['actual_selected_frame_sha256']==q['old_frame_actual_sha256']==t0['selected_input_sha256']
    assert t0['events']==['actual_mode2_return','actual_old_semantic_return','independent_old_frame_witness']
assert len(typed_receipt['actual_mode2_records'])==4068 and len(typed_order)==4068
typed_report={'status':'PASS_ACTUAL_STAGE_D_LIVE_MODE0_MODE2_TYPED_REQUEST','actual_precomparison_capture':precomparison_capture_id,'actual_detached_precomparison_capture':detached_capture_id,'actual_typed_receipt':typed_receipt,'actual_mode0_order':typed_mode0_order,'actual_order_trace':typed_order,'actual_preinvoke_binding_refusals':typed_controls,'actual_fixed_manifest_pin_refusals':sum(x['pin'] in ('signature_table','typed_request') for x in negative),'actual_fixed_tuple_source_image_refusals':len(typed_admission_controls),'actual_new_required_pair_refusals':sum(x['profile'] in ('signature_table','typed_request') for x in negative_pair),'actual_new_profile_refusals':typed_profile_refusals,'actual_admission_refusals':typed_admission_controls,'actual_detached_mode0_controls':mode0_actual,'actual_detached_mode2_controls':mode2_actual,'actual_common_raw_sha256':sha(gzip.decompress((OUT/'REPORT.json.gz').read_bytes())),'actual_source_origin':str(Path(typed_owner.__file__).resolve()),'actual_original_semantic_origin':str(Path(typed_owner.oldsemantic.__file__).resolve()),'actual_mode1_origin':str(Path(route_owner.__file__).resolve()),'actual_generation_origin':str(Path(gen.__file__).resolve()),'actual_original_Builder_residual_owner_retained':True,'current_cold_admission':False,'runtime_execution':False,'default_changed':False}
traw=pack(typed_report);(OUT/'TYPED-REQUEST-REPORT.json.gz').write_bytes(gzip.compress(traw,mtime=0))
print('PASS_STAGE_D_MODE2_LIVE',sha(traw),'selected',len(typed_order),'preinvoke controls',len(typed_controls))
diag_mark('after_PASS_D2')

# New explicit pair admission controls, separate from unchanged original controls.
import tempfile,ctypes
admission=[]
with patch.object(totality_owner,'NativeHiaJsonImage',forbidden),patch.object(new._Native,'__enter__',forbidden):
    entry=gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_totality_projection
    def refused(label,kwargs):
        try:entry(**kwargs)
        except ValueError as e:admission.append({'label':label,'actual_refusal':str(e)})
        else:raise AssertionError(label)
    for label,v in [('missing-projector-manifest',{'totality_projection_manifest':None}),('missing-projector-digest',{'totality_projection_manifest_sha256':None}),('wrong-projector-digest',{'totality_projection_manifest_sha256':'0'*64}),('missing-typed-member',{'typed_request_manifest':None})]:
        refused(label,{**args,**projection_args,**v})
    with tempfile.TemporaryDirectory(prefix='projector-admission-')as td:
        d=Path(td);m=d/'manifest.json';image=d/totality_owner.IMAGE_NAME;orig=TOTALITY_PROJECTOR.read_bytes();t=json.loads(orig);t['core_sha256']='0'*64
        m.write_bytes(pack(t));image.write_bytes((TOTALITY_PROJECTOR.parent/totality_owner.IMAGE_NAME).read_bytes())
        refused('wrong-projector-tuple',{**args,'totality_projection_manifest':m,'totality_projection_manifest_sha256':sha(m.read_bytes())})
        m.write_bytes(orig);b=image.read_bytes();image.write_bytes(bytes([b[0]^1])+b[1:])
        refused('wrong-projector-image',{**args,'totality_projection_manifest':m,'totality_projection_manifest_sha256':sha(orig)})
        real=totality_owner.regular_bytes
        def changed_source(p,cap):
            b=real(p,cap)
            return bytes([b[0]^1])+b[1:] if Path(p)==totality_owner.SOURCE else b
        with patch.object(totality_owner,'regular_bytes',changed_source):refused('wrong-projector-source',{**args,**projection_args})
assert len(admission)==7 and calls==[]
# Detached prior exact controls only after selected original author returned.
detached_raw=gzip.decompress(TOTALITY_DETACHED.read_bytes());assert sha(detached_raw)==totality_owner.REPORT;detached=json.loads(detached_raw)
frozen_raw=gzip.decompress(TOTALITY_CONTROLS.read_bytes());assert sha(frozen_raw)=='ea1e6912770f3a37b252d5a039415659d822a09fabae18e07d201d0e78a21fe2';frozen=json.loads(frozen_raw)
raw,image=totality_owner._admit(TOTALITY_PROJECTOR,sha(TOTALITY_PROJECTOR.read_bytes()));fixed=totality_owner.NativeHiaJsonImage(image,totality_owner.IMAGE_PIN);fixed._bind_manifest_source(totality_owner.SOURCE_PIN)
def bad_scratch(p,cap,work,offset):
    assert offset==work-1 and work==totality_owner.SCRATCH
    guard=bytes(range(32));initial=(p,b'\xa5'*cap,b'\x6b'*offset+b'\0');buf=[ctypes.create_string_buffer(guard+x+guard)for x in initial];addr=[ctypes.addressof(x)+32 for x in buf]
    assert ctypes.string_at(fixed._image_address,len(image))==image
    status=int(fixed._entry(addr[0],len(p),addr[1],cap,addr[2],work))
    assert ctypes.string_at(fixed._image_address,len(image))==image
    actual=[bytes(x.raw[:-1])for x in buf];assert all(x[:32]==guard and x[-32:]==guard for x in actual);inp,out,scratch=[x[32:-32]for x in actual];assert inp==p
    return status,out,scratch
controls=[];startstate=None
try:
    for x,q in zip(frozen['concrete_synthetic_nonterminal_positives']+frozen['concrete_malformed'],detached['actual_controls'],strict=True):
        p=bytes.fromhex(x['packet_hex']);cap=x['capacity'];work=x['workspace'];mutation=x.get('initial_scratch_mutation_offset')
        if x['label']=='synthetic_continue_schema':
            assert startstate is not None and sha(startstate)==frozen['synthetic_expected_prior_START_state_sha256'] and p[128:128+totality_owner.STATE]==startstate
            p=totality_owner.outer(p[128+totality_owner.STATE:],startstate,1)
        assert sha(p)==x['packet_sha256']
        try:
            st,buf,w=totality_trace.terminal({'control':x['label']},p,cap,work,lambda:totality_owner._invoke(fixed,image,p,cap,work) if mutation is None else bad_scratch(p,cap,work,mutation))
            assert st==q['status'] and len(buf)==cap and len(w)==work and sha(buf)==q['actual_full_output_sha256'] and sha(w)==q['actual_workspace_sha256']
            if st!=totality_owner.FAIL:
                h,parts=totality_owner.split_response(buf[:st]);assert sha(buf[:st])==q['actual_output_sha256'] and sha(parts[0])==q['actual_state_sha256']
                if x['label'].startswith('synthetic_start_'):startstate=parts[0]
            else:assert not q['old_kernel_invoked']
            row={'label':x['label'],'packet_sha256':sha(p),'status':st,'actual_full_output_sha256':sha(buf),'actual_workspace_sha256':sha(w),'actual_output_sha256':sha(buf[:st])if st!=totality_owner.FAIL else None,'old_kernel_invoked':False}
            totality_trace.persist('TOTALITY-DETACHED-CONTROL-PREFIX.jsonl',row);controls.append(row);totality_trace.pending=None
        except BaseException:totality_trace.preserve_pending();raise
finally:fixed._mapping.close()
assert len(controls)==78 and totality_owner._admit(TOTALITY_PROJECTOR,sha(TOTALITY_PROJECTOR.read_bytes()))==(raw,image)
projection_actual.update(status='PASS_ACTUAL_LIVE_ORIGINAL_TOTALITY_PROJECTION',actual_fixed_pair_refusals=admission,actual_detached_controls=controls,actual_precomparison_capture=projection_capture_id,actual_common_raw_sha256=sha(gzip.decompress((OUT/'REPORT.json.gz').read_bytes())),actual_typed_raw_sha256=sha(gzip.decompress((OUT/'TYPED-REQUEST-REPORT.json.gz').read_bytes())))
projection_raw=pack(projection_actual);(OUT/'LIVE-TOTALITY-REPORT.json.gz').write_bytes(gzip.compress(projection_raw,mtime=0))
print('PASS_LIVE_ORIGINAL_TOTALITY_PROJECTION',sha(projection_raw),'518 batches, 15575 bindings, 17 live, 78 detached controls')
diag_mark('after_PASS_TOTALITY')

# Additional mode3 tuple and exact standalone controls, not selected input.
formal_refusals=[]
with patch.object(formal_owner,'NativeHiaJsonImage',forbidden),patch.object(new._Native,'__enter__',forbidden):
    for label,kw in [('missing-manifest',{'formal_entry_manifest':None}),('missing-digest',{'formal_entry_manifest_sha256':None}),('wrong-digest',{'formal_entry_manifest_sha256':'0'*64})]:
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_formal_entry(**args,**{**formal_args,**kw})
        except ValueError as e:formal_refusals.append({'label':label,'error':str(e)})
        else:raise AssertionError(label)
    # The new profile cannot independently select without old mode2 pair.
    try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_formal_entry(**{**args,'typed_request_manifest':None},**formal_args)
    except ValueError as e:formal_refusals.append({'label':'formal-without-mode2','error':str(e)})
    else:raise AssertionError('formal without mode2')
    # Separate fixed tuple/image/source mutations. No original source writes.
    import tempfile
    with tempfile.TemporaryDirectory(prefix='formal-entry-admit-') as tmp:
        d=Path(tmp);good_manifest=FORMAL_MANIFEST.read_bytes()
        bad_tuple=d/'bad-tuple.json';mv=json.loads(good_manifest);mv['matching_current_cold']=True
        bad_tuple.write_text(json.dumps(mv,sort_keys=True)+'\n')
        (d/formal_owner.IMAGE).write_bytes((FORMAL_MANIFEST.parent/formal_owner.IMAGE).read_bytes())
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_formal_entry(**args,formal_entry_manifest=bad_tuple,formal_entry_manifest_sha256=sha(bad_tuple.read_bytes()))
        except ValueError as e:formal_refusals.append({'label':'wrong-fixed-mode3-manifest-tuple','error':str(e),'mutated_sha256':sha(bad_tuple.read_bytes())})
        else:raise AssertionError('wrong mode3 tuple')
        m=d/'manifest.json';m.write_bytes(good_manifest)
        im=(d/formal_owner.IMAGE).read_bytes();(d/formal_owner.IMAGE).write_bytes(bytes([im[0]^1])+im[1:])
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_formal_entry(**args,formal_entry_manifest=m,formal_entry_manifest_sha256=sha(m.read_bytes()))
        except ValueError as e:formal_refusals.append({'label':'wrong-fixed-mode3-image','error':str(e),'mutated_sha256':sha((d/formal_owner.IMAGE).read_bytes())})
        else:raise AssertionError('wrong mode3 image')
    old_regular=formal_owner.regular_bytes
    exact_source=Path(formal_owner.__file__).parent/formal_owner.SOURCE
    real_source=exact_source.read_bytes();mutated=bytes([real_source[0]^1])+real_source[1:]
    def mutate_source(p,n):
        b=old_regular(p,n)
        if Path(p)==exact_source:
            assert b==real_source
            return mutated
        return b
    with patch.object(formal_owner,'regular_bytes',mutate_source):
        try:gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_formal_entry(**args,**formal_args)
        except ValueError as e:formal_refusals.append({'label':'wrong-fixed-mode3-source','error':str(e),'mutated_sha256':sha(mutated)})
        else:raise AssertionError('wrong mode3 source')
    assert exact_source.read_bytes()==real_source
assert len(formal_refusals)==7 and calls==[]
controls=json.loads(FORMAL_CONTROLS.read_bytes());standalone=load(FORMAL_STANDALONE,'0c1fe84d5f274f3f18189fe3df3e7cfa04768f9e40c306609482a0737be28aa4')
native_formal=bytes.fromhex(formal_actual['actual_formal_entry_receipt']['actual_mode3_table']['actual_output_hex'])
packet=formal_owner.frame(*formal_trace.object.origin)
assert sha(packet)==controls['input_sha256'] and sha(native_formal)==standalone['actual_native_output_sha256']
raw,im=formal_owner._admit(FORMAL_MANIFEST,sha(FORMAL_MANIFEST.read_bytes()))
fixed=formal_owner.NativeHiaJsonImage(im,formal_owner.IMAGE_PIN);fixed._bind_manifest_source(formal_owner.SOURCE_PIN)
actual_controls=[]
try:
    for c in controls['controls']:
        buf=bytearray(packet)
        for off,he in c['patches']:
            x=bytes.fromhex(he);buf[off:off+len(x)]=x
        if c['cut']:del buf[-c['cut']:]
        buf=bytes(buf)+bytes(c.get('extra_zero_bytes',0))+bytes.fromhex(c.get('extra',''))
        assert sha(buf)==c['packet_sha256'] and len(buf)==c['packet_bytes']
        current={'label':c['label'],'packet_sha256':sha(buf),'packet_bytes':len(buf),'capacity':c['capacity'],'workspace':c['workspace']}
        formal_trace.persist('FORMAL-DETACHED-CURRENT.jsonl',current)
        try:status,out,w=formal_owner._invoke(fixed,im,buf,c['capacity'],c['workspace'])
        except BaseException as e:
            (OUT/'FORMAL-DETACHED-EXCEPTION-CURRENT-PACKET.bin').write_bytes(buf)
            formal_trace.persist('FORMAL-DETACHED-EXCEPTION.jsonl',{**current,'exception_type':type(e).__name__,'actual_returned_buffers_available':False})
            raise
        prefix=out[:status] if 0<=status<=len(out) else b''
        terminal={**current,'actual_status':status,'actual_output_bytes':len(out),'actual_workspace_bytes':len(w),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w),'actual_first64_hex':out[:64].hex(),'actual_result_prefix_bytes':len(prefix),'actual_result_prefix_sha256':sha(prefix),'actual_result_prefix_gzip_hex':gzip.compress(prefix,mtime=0).hex()}
        formal_trace.persist('FORMAL-DETACHED-TERMINAL.jsonl',terminal)
        ok=len(out)==c['capacity'] and w==b'\x6b'*c['workspace']
        ok=ok and ((status==274240 and sha(out[:status])==c['independent_expected_output_sha256'] and out[status:]==b'\xa5'*(c['capacity']-status)) if c['positive'] else (status==0xfffffffd and out==b'\xa5'*c['capacity']))
        if not ok:
            (OUT/'FORMAL-DETACHED-FIRST-MISMATCH-PACKET.bin').write_bytes(buf)
            (OUT/'FORMAL-DETACHED-FIRST-MISMATCH-OUTPUT.bin').write_bytes(out)
            (OUT/'FORMAL-DETACHED-FIRST-MISMATCH-WORKSPACE.bin').write_bytes(w)
        assert ok
        actual_controls.append({'label':c['label'],'packet_sha256':sha(buf),'status':status,'actual_output_sha256':sha(out[:status]) if c['positive'] else None,'actual_full_output_sha256':sha(out),'workspace_sha256':sha(w),'guards_input_workspace_tail_exact':True})
finally:fixed._mapping.close()
assert actual_controls==standalone['actual_controls'] and len(actual_controls)==94
formal_actual.update(actual_fixed_pair_refusals=formal_refusals,actual_detached_mode3_controls=actual_controls,actual_precomparison_capture=formal_capture_id,actual_common_raw_sha256=sha(gzip.decompress((OUT/'REPORT.json.gz').read_bytes())),actual_typed_receipt_raw_sha256=sha(gzip.decompress((OUT/'TYPED-REQUEST-REPORT.json.gz').read_bytes())))
formal_raw=pack(formal_actual);(OUT/'FORMAL-ENTRY-REPORT.json.gz').write_bytes(gzip.compress(formal_raw,mtime=0))
print('PASS_STAGE_D_LIVE_FORMAL_ENTRY_MODE3',sha(formal_raw),'functions',126,'formals',400,'layout',800,'controls',14)
diag_mark('after_PASS_FORMAL')

# Explicit native statement-route pair admission controls separate from unchanged earlier gates.
import tempfile
admission=[]
with patch.object(statement_route_owner,'NativeHiaJsonImage',forbidden),patch.object(new._Native,'__enter__',forbidden):
    entry=gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_statement_route
    def refused(label,kwargs):
        try:entry(**kwargs)
        except ValueError as e:admission.append({'label':label,'actual_refusal':str(e)})
        else:raise AssertionError(label)
    for label,v in [('missing-statement-route-manifest',{'statement_route_manifest':None}),('missing-statement-route-digest',{'statement_route_manifest_sha256':None}),('wrong-statement-route-digest',{'statement_route_manifest_sha256':'0'*64}),('missing-typed-member',{'typed_request_manifest':None})]:
        refused(label,{**args,**statement_route_args,**v})
    with tempfile.TemporaryDirectory(prefix='statement-route-admission-')as td:
        d=Path(td);m=d/'manifest.json';im=d/statement_route_owner.IMAGE;orig=STATEMENT_ROUTE.read_bytes();t=json.loads(orig);t['core_sha256']='0'*64
        m.write_bytes(pack(t));im.write_bytes((STATEMENT_ROUTE.parent/statement_route_owner.IMAGE).read_bytes())
        refused('wrong-statement-route-tuple',{**args,'statement_route_manifest':m,'statement_route_manifest_sha256':sha(m.read_bytes())})
        m.write_bytes(orig);b=im.read_bytes();im.write_bytes(bytes([b[0]^1])+b[1:])
        refused('wrong-statement-route-image',{**args,'statement_route_manifest':m,'statement_route_manifest_sha256':sha(orig)})
        real=statement_route_owner.regular_bytes
        def changed_source(p,cap):
            b=real(p,cap)
            return bytes([b[0]^1])+b[1:] if Path(p)==Path(statement_route_owner.__file__).parent/statement_route_owner.SOURCE else b
        with patch.object(statement_route_owner,'regular_bytes',changed_source):refused('wrong-statement-route-source',{**args,**statement_route_args})
assert len(admission)==7 and calls==[]
prior_statement=load(STATEMENT_ROUTE_DETACHED,statement_route_owner.REPORT)
controlraw=gzip.decompress(STATEMENT_ROUTE_CONTROLS.read_bytes());assert sha(controlraw)=='b27bcfe8a3319c093f28229506bb49faf5e16552530fc83a3a16725ff43a62d0';frozen=json.loads(controlraw)
raw,im=statement_route_owner._admit(STATEMENT_ROUTE,sha(STATEMENT_ROUTE.read_bytes()));fixed=statement_route_owner.NativeHiaJsonImage(im,statement_route_owner.IMAGE_PIN);fixed._bind_manifest_source(statement_route_owner.SOURCE_PIN)
detached=[]
try:
    for e,q in zip(frozen['malformed']+frozen['positives'],prior_statement['actual_controls'],strict=True):
        p=bytes.fromhex(e['packet_hex']);cap=e['capacity'];work=e['workspace'];assert sha(p)==e['packet_sha256'] and len(p)==e['packet_bytes']
        try:
            status,out,w=statement_trace.terminal('control:'+e['label'],p,cap,work,lambda:statement_route_owner._invoke(fixed,im,p,cap,work))
            assert status==q['native_status'] and len(out)==cap and len(w)==work and sha(out)==q['actual_full_output_sha256'] and sha(w)==q['actual_workspace_sha256']
            row={'label':e['label'],'packet_bytes':len(p),'packet_sha256':sha(p),'output_capacity':cap,'workspace_capacity':work,'native_status':status,'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w),'guards_input_tail_workspace_exact':True}
            if status!=statement_route_owner.FAIL:row.update(actual_output_hex=out[:status].hex(),actual_output_sha256=sha(out[:status]))
            assert row==q
            statement_trace.persist('STATEMENT-DETACHED-CONTROL-PREFIX.jsonl',row);detached.append(row);statement_trace.pending=None
        except BaseException:statement_trace.preserve();raise
finally:fixed._mapping.close()
assert len(detached)==115 and statement_trace.calls==3009 and statement_route_owner._admit(STATEMENT_ROUTE,sha(STATEMENT_ROUTE.read_bytes()))==(raw,im)
statement_actual.update(status='PASS_ACTUAL_LIVE_ORIGINAL_STATEMENT_ROUTE',actual_fixed_pair_refusals=admission,actual_detached_controls=detached,actual_precomparison_capture=statement_capture_id,actual_common_raw_sha256=sha(gzip.decompress((OUT/'REPORT.json.gz').read_bytes())),actual_typed_raw_sha256=sha(gzip.decompress((OUT/'TYPED-REQUEST-REPORT.json.gz').read_bytes())))
sraw=pack(statement_actual);(OUT/'LIVE-STATEMENT-ROUTE-REPORT.json.gz').write_bytes(gzip.compress(sraw,mtime=0))
print('PASS_LIVE_ORIGINAL_STATEMENT_ROUTE',sha(sraw),'126 topologies,2768 actions,18 live,115 detached controls')
diag_mark('after_PASS_STATEMENT')

# Combined-only final actual metadata, not independent qualification.
assert len(w79_joint_witness)==1 and len(w79_refusals)==37
w79_names=['W79-PREMAPPING-CONTROLS.jsonl','W79-CROSS-OWNER-BEFORE-BUILDER.jsonl','W79-TOTALITY-CURRENT.jsonl','W79-STATEMENT-CURRENT.jsonl','SOURCE-CONSTRUCTION-CURRENT.jsonl']
w79_outputs=['REPORT.json.gz','TYPED-REQUEST-REPORT.json.gz','FORMAL-ENTRY-REPORT.json.gz','LIVE-TOTALITY-REPORT.json.gz','LIVE-STATEMENT-ROUTE-REPORT.json.gz','SOURCE-CONSTRUCTION-RECEIPT.json.gz']
w79_actual={'status':'ACTUAL_W79_COMBINED_SELECTED_ALL_ORIGINAL_LOCAL_CHECKS_RETURNED_NOT_INDEPENDENT_PASS','actual_controls':w79_refusals,'actual_joint_witness':w79_joint_witness,'actual_current_ledgers':{n:{'sha256':sha((OUT/n).read_bytes()),'bytes':(OUT/n).stat().st_size}for n in w79_names},'actual_reports':{n:{'sha256':sha((OUT/n).read_bytes()),'bytes':(OUT/n).stat().st_size}for n in w79_outputs},'default_changed':False,'matching_current_cold':False}
persist_source(OUT/'W79-FOUR-OWNER-PROJECTION-IN-FIVE-ACTUAL.json',pack(w79_actual))

# W82 new explicit admission controls after original R2 selected gate; the
# unchanged R2 original negative controls above still used only old args.
ne_admission=[]
ne_selected_function=gen.document_native_original_flat_author_final_v2_graph_span_module_tape_expression_route_typed_request_name_environment
def ne_refuse(label,call):
    try:call()
    except (ValueError,TypeError,OSError)as e:
        row={'label':label,'actual_type':type(e).__name__,'actual_refusal':str(e),'native_mapping_calls':0}
        ne_append_ledger('NAME-ADMISSION-CONTROLS.jsonl',row);ne_admission.append(row)
    else:raise AssertionError(label)
with ExitStack()as ne_sentinels:
    # No mapping or owner entry allowed; old original admission remains intact.
    ne_sentinels.enter_context(patch.object(new._Native,'__enter__',forbidden))
    ne_sentinels.enter_context(patch.object(ne_owner,'NativeHiaJsonImage',forbidden))
    ne_sentinels.enter_context(patch.object(typed_owner,'NativeHiaJsonImage',forbidden))
    ne_sentinels.enter_context(patch.object(residual_owner.AuthorResidualExpressionImage,'__enter__',forbidden))
    ne_sentinels.enter_context(patch.object(ne_owner._OriginalNameEnvironment,'__enter__',forbidden))
    for label,patches in [('wrong-digest',{'name_environment_manifest_sha256':'0'*64}),('missing-manifest-None',{'name_environment_manifest':None}),('missing-digest-None',{'name_environment_manifest_sha256':None}),('both-None',{'name_environment_manifest':None,'name_environment_manifest_sha256':None})]:
        ne_refuse(label,lambda patches=patches:ne_selected_function(**{**ne_args,**patches}))
    for label,keys in [('missing-keyword-manifest',('name_environment_manifest',)),('missing-keyword-digest',('name_environment_manifest_sha256',)),('both-keywords-missing',('name_environment_manifest','name_environment_manifest_sha256'))]:
        ne_refuse(label,lambda keys=keys:ne_selected_function(**{k:v for k,v in ne_args.items()if k not in keys}))
    import tempfile
    with tempfile.TemporaryDirectory(prefix='w82-name-admission-')as td:
        d=Path(td);bad_tuple=d/'bad.json';v=json.loads(NE_MANIFEST.read_bytes());v['standalone_report_sha256']='0'*64;bad_tuple.write_bytes(pack(v))
        ne_refuse('wrong-fixed-tuple',lambda:ne_selected_function(**{**ne_args,'name_environment_manifest':bad_tuple,'name_environment_manifest_sha256':sha(bad_tuple.read_bytes())}))
        bad_image=d/ne_owner.IMAGE_NAME;image=bytearray((NE_MANIFEST.parent/ne_owner.IMAGE_NAME).read_bytes());image[0]^=1;bad_image.write_bytes(image);same=d/'manifest.json';same.write_bytes(NE_MANIFEST.read_bytes())
        ne_refuse('wrong-fixed-image',lambda:ne_selected_function(**{**ne_args,'name_environment_manifest':same}))
        bad_source=d/'mutated.hepta';v=bytearray(ne_owner.SOURCE.read_bytes());v[-1]^=1;bad_source.write_bytes(v)
        with patch.object(ne_owner,'SOURCE',bad_source):
            ne_refuse('wrong-fixed-source',lambda:ne_selected_function(**ne_args))
    inner={k:v for k,v in ne_args.items()if k.split('_manifest')[0]not in ('fbt','fop','fen','renderer')}
    for k in ('signature_table_manifest','signature_table_manifest_sha256','typed_request_manifest','typed_request_manifest_sha256'):inner[k]=None
    ne_refuse('name-without-mode0-mode2',lambda:new._document_original_source_layout_envelope(gen,source=source,verify_selected_bytes=True,return_adaptation_v2=True,**inner))
assert len(ne_admission)==11 and calls==[]
# Separate current replay of the prior actual detached W81 controls. This
# happens after full original R2 comparisons and is never counted as live Names.
import runpy
ne_w81=Path(__file__).resolve().parent.parent/'hia-wave81-native-name-environment-identity-prep'
assert sha((ne_w81/'FROZEN-CONTROL-REFERENCE-REVISED.json.gz').read_bytes())=='d0588874d6cfe93e7f3c0ec68bbf9c89d70e6e3279e4056352c2aefba0fcd52c'
assert sha((ne_w81/'corpus.py').read_bytes())=='680a020fd3af65d659ac550cea754288c008a9a26ad48e6ec18582527e23c93e'
sys.path.insert(0,str(ne_w81))
try:
    import corpus as ne_data
    assert Path(ne_data.__file__).resolve()==ne_w81/'corpus.py'
    ne_replay=runpy.run_path(str(ne_w81/'wire-replay.py'))['replay']
finally:assert sys.path.pop(0)==str(ne_w81)
ne_ref=load(ne_w81/'FROZEN-ACTUAL-INPUT-REFERENCE.json.gz','f78e098f0692f88d52e8f1ce23e9048c5d14d36f55850f234db7e715fe0c86ca')
ne_ctl=load(ne_w81/'FROZEN-CONTROL-REFERENCE-REVISED.json.gz','f0238e992d20f3117da8ac76410cacccc4906a811f8dbc8a599a2240898d3b92')
ne_anchors={};ne_anchor_ids=set(ne_ref['anchors'].values())
for n,b in ne_data.capture():
    if n['ordinal']in ne_anchor_ids:ne_anchors[n['ordinal']]=n
assert set(ne_anchors)==ne_anchor_ids
ne_source=ne_data.source()
ne_file=(OUT/'NAME-DETACHED-RAW.jsonl.gz').open('xb');ne_stream=gzip.GzipFile(filename='',mode='wb',fileobj=ne_file,mtime=0);ne_digest=hashlib.sha256();ne_raw_size=0;ne_detached=[]
raw,img=ne_owner._admit(NE_MANIFEST,sha(NE_MANIFEST.read_bytes()));nowner=ne_owner.NativeHiaJsonImage(img,ne_owner.IMAGE_SHA256)
nowner._bind_manifest_source(ne_owner.SOURCE_SHA256)
try:
    for i,c in enumerate(ne_ctl['controls']):
        p=ne_replay(c,ne_anchors,ne_source);assert sha(p)==c['packet_sha256'] and len(p)==c['packet_bytes']
        cap,work=c['output_capacity'],c['workspace_capacity'];actual,row=diag_call(DIAG_CAPTURE['detached_new_entry'],ne_capture_entry,nowner,lambda:ne_old_invoke(nowner,img,p,cap,work),'detached_new_entry',i,c['label'])
        status,out,w=actual;want=None if c['expected_output_hex']is None else bytes.fromhex(c['expected_output_hex'])
        assert status=={'OK':64,'INVALID':0xffffffff,'LIMIT':0xfffffffe}[c['expected_status']] and w==b'\x6b'*work
        if want is None:assert out==b'\xa5'*cap
        else:assert len(want)==64 and out[:64]==want and out[64:]==b'\xa5'*(cap-64)
        ne_detached.append({'label':c['label'],'packet_sha256':sha(p),'actual_status':status,'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w)})
finally:nowner._mapping.close();ne_abort()
assert len(ne_detached)==68 and ne_owner._admit(NE_MANIFEST,sha(NE_MANIFEST.read_bytes()))==(raw,img)
ne_durable_json('NAME-DETACHED-PRECOMPARISON.json',{'status':'ACTUAL_W82_DETACHED_REPLAY_NOT_INDEPENDENT_PASS','raw_sha256':ne_digest.hexdigest(),'raw_bytes':ne_raw_size,'gzip_sha256':sha((OUT/'NAME-DETACHED-RAW.jsonl.gz').read_bytes()),'gzip_bytes':(OUT/'NAME-DETACHED-RAW.jsonl.gz').stat().st_size,'actual_controls':ne_detached,'actual_refusals':52,'actual_positives':16,'actual_original_old_native_calls_added':0})
# Prior W69 R2 raw semantic, route, Core and final comparisons were all
# performed by unchanged original qualifier; separate independent W82 reader.
ne_report={'status':'PASS_ACTUAL_W82_EXPLICIT_LIVE_NAME_ENVIRONMENT','actual_precomparison':ne_live_capture,'actual_admission_refusals':ne_admission,'actual_admission_ledger_sha256':sha((OUT/'NAME-ADMISSION-CONTROLS.jsonl').read_bytes()),'actual_admission_ledger_bytes':(OUT/'NAME-ADMISSION-CONTROLS.jsonl').stat().st_size,'actual_detached_count':len(ne_detached),'actual_detached_precomparison_sha256':sha((OUT/'NAME-DETACHED-PRECOMPARISON.json').read_bytes()),'actual_name_manifest_sha256':sha(NE_MANIFEST.read_bytes()),'actual_original_R2_report_raw_sha256':sha(gzip.decompress((OUT/'REPORT.json.gz').read_bytes())),'actual_current_typed_report_raw_sha256':sha(gzip.decompress((OUT/'TYPED-REQUEST-REPORT.json.gz').read_bytes())),'actual_live_module_origin':str(Path(ne_owner.__file__).resolve()),'actual_original_residual_origin':str(Path(residual_owner.__file__).resolve()),'actual_selector_calls':4827,'actual_original_name_native_calls':4827,'actual_old_nonname_calls':4515,'actual_original_old_native_calls_added':0,'actual_original_full_gate_preserved':True,'hosted_mutable_env_state_remains':True,'default_changed':False,'matching_current_cold':False}
ne_durable_json('NAME-LIVE-REPORT.json',ne_report);print('PASS_W82_LIVE_NAME',sha((OUT/'NAME-LIVE-REPORT.json').read_bytes()),'actual live',4827,'detached',68)
diag_mark('after_PASS_NAME')

# Separate actual local summary, not independent PASS or whole closure.
assert len(w82_join_rows)==4827 and len(w82_join_refusals)==8
w82_joint_files=['W79-FOUR-OWNER-PROJECTION-IN-FIVE-ACTUAL.json','W82-COMBINED-IDENTITY-CURRENT.jsonl','W82-COMBINED-PREMAPPING-CONTROLS.jsonl','NAME-LIVE-REPORT.json','NAME-LIVE-PRECOMPARISON.json','NAME-DETACHED-PRECOMPARISON.json','NAME-LIVE-RAW.jsonl.gz','NAME-DETACHED-RAW.jsonl.gz']
w82_joint_summary={'status':'ACTUAL_W79_PLUS_W82_FIVE_OWNER_LOCAL_CHECKS_RETURNED_NOT_INDEPENDENT_PASS','new_Name_actual_count':len(w82_join_rows),'new_joint_premapping_refusals':w82_join_refusals,'actual_files':{n:{'bytes':(OUT/n).stat().st_size,'sha256':sha((OUT/n).read_bytes())}for n in w82_joint_files},'default_changed':False,'matching_current_cold':False}
diag_mark('before_final_summary_persist')
diag_call('final_summary_persist',persist_source,OUT/'W79-W82-FIVE-OWNER-ACTUAL.json',diag_call('final_summary_pack',pack,w82_joint_summary))
diag_mark('after_final_summary_persist')
