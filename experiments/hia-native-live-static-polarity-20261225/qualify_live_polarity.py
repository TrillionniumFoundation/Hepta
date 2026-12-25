"""Actual explicit selected19 immutable bytes + new short-circuit polarity, closed original source only."""
if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,OPERATION,ENVELOPE,OPJSON,PRIOR16,PRIOR17,LEAF_ENV,LEAF_OP_ROWS,LEAF_OP_BYTES,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:18])
MODE=sys.argv[18];assert len(sys.argv)==23;O,POLARITY,CORPUS,PRIOR_DIRECT=map(lambda x:Path(x).resolve(),sys.argv[19:23])
assert MODE=='19' and sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,expected):
    b=gzip.decompress(p.read_bytes());assert sha(b)==expected;return json.loads(b)
sys.path[:0]=[str(P),str(R)]
if O is not None:
    assert R==P
    import hepta,tools
    hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
import hepta.hia_original_author_source_envelope_native as new
from hepta import hia_original_author_source_native as source_owner
from hepta import hia_author_statement_action_native as action_owner
from hepta import hia_author_residual_expression_native as residual_owner
from hepta import hia_author_operation_record_native as operation_owner
from hepta import hia_author_envelope_native as envelope_owner
from hepta import hia_author_short_circuit_polarity_native as polarity_owner
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_envelope_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
for k,p in [('join',JOIN),('layout',LAYOUT),('action',ACTION),('residual',RESIDUAL),('operation',OPERATION),('envelope',ENVELOPE),('polarity',POLARITY)]+([('operation_json',OPJSON)] if MODE=='19' else []):
    pairs[k]={'manifest':str(p),'manifest_sha256':sha(p.read_bytes())}
args={}
for k,v in pairs.items():
    m=Path(v['manifest']);assert sha(m.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
assert len(pairs)==19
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
# In 19 mode prohibit the temporary host row byte encoder specifically. The
# independent host rawdoc comparison imported its own reference before patch.
with patch.object(new,'make_residual_expression_author_builder',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'plan',forbidden),patch.object(new,'verify_program',observing_verify),patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,expr=forbidden,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden),patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden),(patch.object(envelope_owner,'ordered',forbidden) if MODE=='19' else nullcontext()):
    result=gen.document_native_original_author_source_envelope_operation_json_verify_bytes_polarity(**args)
assert len(selected_verifier_calls)==1
assert calls==[] and len(result)==19
polarity=result[18];assert polarity['native_calls']==111 and polarity['static_polarity_decided_by_native'] is True and polarity['condition_identity_relayed'] is True and polarity['runtime_condition_evaluated'] is False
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
for k,v in [('actual_legacy_seven',legacy),('actual_layout_receipt',layout),('actual_parser_canonical_receipt',native),('actual_branch_receipt',branch),('actual_statement_action_receipt',action),('actual_residual_receipt',residual)]:assert json.loads(pack(v))==old16[k],k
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
ordinary,ordinary_names=gen.document(compact=False);assert ordinary==raw and ordinary_names==names and gen.document()[0]==folded
negative=[];negative_pair=[]
from hepta import hia_author_operation_json_native as json_owner
with patch.object(source_owner._Native,'__enter__',forbidden),patch.object(action_owner.AuthorStatementActionImage,'__enter__',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'__enter__',forbidden),patch.object(operation_owner.AuthorOperationRecordImage,'__enter__',forbidden),patch.object(envelope_owner.AuthorEnvelopeImage,'__enter__',forbidden),patch.object(json_owner.AuthorOperationJsonImage,'__enter__',forbidden),patch.object(polarity_owner.AuthorShortCircuitPolarityImage,'__enter__',forbidden):
    for k in pairs:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_polarity(**bad)
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
    for key in ('polarity_manifest','polarity_manifest_sha256'):
        bad={**args,key:None}
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_polarity(**bad)
        except (ValueError,TypeError,OSError) as e:negative_pair.append({'missing':key,'error':type(e).__name__})
        else:raise AssertionError(key)
assert calls==[] and len(negative)==len(pairs)==19 and len(negative_pair)==2
allow_overlay={'hepta.hia_original_author_source_envelope_native','hepta.hia_author_envelope_native','hepta.hia_author_envelope_frame','hepta.hia_author_statement_action_native','hepta.hia_author_operation_record_native','hepta.hia_author_operation_json_native','hepta.hia_author_residual_expression_native','hepta.hia_author_short_circuit_polarity_native'}
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        path=Path(m.__file__).resolve();assert path.is_relative_to(P/'hepta') or (O is not None and n in allow_overlay and path.is_relative_to(O/'hepta')),n
report={'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_'+MODE,'actual_legacy_seven':legacy,'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':action,'actual_residual_receipt':residual,'actual_operation_receipt':operation,'actual_envelope_receipt':envelope,'actual_operation_json_receipt':json_receipt,'prior17_exact':True,'actual_native_envelope_leaf_bytes_exact':True,'actual_native_operation_json_leaf_exact':MODE=='19','selected_raw_core_bytes':len(selected),'selected_raw_core_sha256':sha(selected),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'negative_pins':[x for x in negative if x['pin']!='polarity'],'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
report['selected_immutable_byte_verifier']=selected_verifier_calls[0];report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES'
b=pack(report);assert b==prior_direct_raw,'all actual prior selected19 immutable-byte receipt fields exact';(OUT/'ACTUAL-PRIOR19-EXACT.json.gz').write_bytes(gzip.compress(b,mtime=0))
assert branch['condition_or_polarity_decided_by_native'] is False
report={'status':'ACTUAL_SELECTED19_IMMUTABLE_BYTES_AND_NATIVE_SHORT_CIRCUIT_POLARITY_PASS','actual_old19_report_raw_sha256':sha(b),'actual_old19_report_exact':True,'old_branch_layout_condition_or_polarity_decided_by_native':False,'old_branch_layout_receipt_unchanged':True,'actual_new_polarity_receipt':polarity,'actual_original_projected_frame_output_exact_cases':exact_cases,'actual_polarity_native_calls':111,'actual_distinct_original_short_visits':82,'excluded_fixed_statement_pairs':569,'actual_frozen_corpus_sha256':sha(corpus_bytes),'new_actual_residual_payload_observed_not_projection':True,'selected_immutable_byte_verifier':selected_verifier_calls[0],'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'selected_raw_core_sha256':sha(selected),'negative_pins':negative,'new_pair_presence_refusals':negative_pair,'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(gzip.compress(selected,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':sys.version,'overlay_only':O is not None,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n')
print('PASS',MODE,sha(b),'envelope',envelope['actual_native_fragments'],'native operation records',operation['actual_events'],'native op JSON',json_receipt['actual_emitted_fragments'] if json_receipt else 0)
