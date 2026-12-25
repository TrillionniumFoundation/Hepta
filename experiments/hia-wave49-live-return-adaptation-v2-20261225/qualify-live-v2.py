"""Explicit isolated selected19 existing expression owner v2 live return adaptation."""
if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,OPERATION,ENVELOPE,OPJSON,PRIOR16,PRIOR17,LEAF_ENV,LEAF_OP_ROWS,LEAF_OP_BYTES,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:18])
MODE=sys.argv[18];O=Path(sys.argv[19]).resolve() if len(sys.argv)==20 else None
assert MODE=='19' and O is not None and sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
W=Path(__file__).resolve().parent;ROOT=W.parent;assert O==W/'overlay' and R==P==Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,expected):
    b=gzip.decompress(p.read_bytes());assert sha(b)==expected;return json.loads(b)
delta=json.loads((W/'DELTA-PINS.json').read_bytes());assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==delta['w41_base_support_sha256']=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
for row in delta['overlay_rows']:
    src=R/row['path'];assert (None if not src.exists() else sha(src.read_bytes()))==row['base_sha256'] and sha((O/row['path']).read_bytes())==row['overlay_sha256']
V2=W/'selection/manifest.json';assert sha(V2.read_bytes())==delta['existing_owner_v2_selection_manifest_sha256']=='1a282a4238f5a1e806c87f92aee682a2e79b3042fa9342b06adc488886b69132'
sys.path[:0]=[str(P),str(R)]
if O is not None:
    assert R==P
    import hepta,tools
    hepta.__path__.insert(0,str(O/'hepta'));tools.__path__=[str(O/'tools'),*tools.__path__]
import hepta.hia_original_author_source_envelope_native as new
from hepta import hia_original_author_source_native as source_owner
from hepta import hia_author_statement_action_native as action_owner
from hepta import hia_author_expression_plan_v2_native as v2_owner
from hepta import hia_author_residual_expression_native as residual_owner
from hepta import hia_author_operation_record_native as operation_owner
from hepta import hia_author_envelope_native as envelope_owner
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_envelope_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
for k,p in [('join',JOIN),('layout',LAYOUT),('action',ACTION),('residual',RESIDUAL),('operation',OPERATION),('envelope',ENVELOPE)]+([('operation_json',OPJSON)] if MODE=='19' else []):
    pairs[k]={'manifest':str(p),'manifest_sha256':sha(p.read_bytes())}
pairs['expression']={'manifest':str(V2),'manifest_sha256':sha(V2.read_bytes())}
args={}
for k,v in pairs.items():
    m=Path(v['manifest']);assert sha(m.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
assert len(pairs)==(18 if MODE=='19' else 17)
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
with patch.object(new,'verify_program',observing_verify),patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,cast=forbidden,expr=forbidden,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden),patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden),(patch.object(envelope_owner,'ordered',forbidden) if MODE=='19' else nullcontext()):
    result=gen.document_native_original_author_source_envelope_operation_json_verify_bytes_return_v2(**args)
assert len(selected_verifier_calls)==1
assert calls==[] and len(result)==19
raw,folded,names,tr,mr,er,jr,lr,fr,cr,layout,native,branch,action,residual,operation,envelope=result[:17]
legacy=dict(zip(('totality_receipt','memo_receipt','expression_receipt','join_receipts','liveness_receipts','forward_receipt','fold_receipt'),(tr,mr,er,jr,lr,fr,cr),strict=True))
old_expr=old16['actual_legacy_seven']['expression_receipt'];new_expr=json.loads(pack(er))
metadata={'schema':'hepta.hia.author-expression-plan.v2','status':'SCOPED_NATIVE_AUTHOR_EXPRESSION_PLAN_RETURN_V2','manifest_sha256':sha(V2.read_bytes()),'source_sha256':v2_owner.SOURCE_SHA256,'image_sha256':v2_owner.IMAGE_SHA256,'core_sha256':v2_owner.CORE_SHA256}
assert set(new_expr)==set(old_expr) and all(new_expr[k]==v for k,v in metadata.items()) and all(new_expr[k]==old_expr[k] for k in old_expr if k not in metadata)
assert all(json.loads(pack(v))==old16['actual_legacy_seven'][k] for k,v in legacy.items() if k!='expression_receipt')
for k,v in [('actual_layout_receipt',layout),('actual_parser_canonical_receipt',native),('actual_branch_receipt',branch),('actual_statement_action_receipt',action),('actual_residual_receipt',residual)]:assert json.loads(pack(v))==old16[k],k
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
# Additional live same-owner v2 evidence, compared against independent actual
# #2263 observation and #2270 standalone current-source-qualified historical image.
return_receipt=result[18];assert return_receipt['actual_rows']==412 and return_receipt['actual_identity_relays']==403 and return_receipt['actual_wrap_cast_requests']==9 and return_receipt['same_existing_expression_owner'] is True and return_receipt['new_owner_count']==0
assert return_receipt['hosted_return_cast_choice'] is False and return_receipt['existing_self_op_memo_materialization'] is True and return_receipt['image_sha256']==v2_owner.IMAGE_SHA256
observations=load(ROOT/'hia-wave47-selected-return-cast-observation-prep/actual-observation/CAPTURE.json.gz','02359cb7f8086568494a8b4de54fb827ebe95a359da862f9a0906e38adc0040e')
L=ROOT/'hia-wave48-native-return-adaptation-v2-prep'
return_corpus=load(L/'RETURN-CORPUS.json.gz','961c338430c786f4d689ad5a575abe085adaa7a6f00b0cdd9cbbcd6e8a6bbbce')['rows']
legacy_corpus=load(L/'LEGACY-EXPRESSION-CORPUS.json.gz','74de31eda438b13a5f8c578c1fc13b87cea7732179aa53fdca15a9868627ecd6')['rows']
leaf_return=load(L/'actual-proof/RETURN-ROWS.json.gz','7ce2a789cf6251eba165c556cf78b092f1b37fdd8143319ed502e6717d44fccb')
leaf_return_bytes=gzip.decompress((L/'actual-proof/RETURN-ACTUAL-RECEIPTS.bin.gz').read_bytes());assert sha(leaf_return_bytes)=='f403875d388d9c2f644bd42fffdb3642d6830cbaa2d206baad86f20ec9397039'
leaf_expression_bytes=gzip.decompress((L/'actual-proof/LEGACY-ACTUAL-RECEIPTS.bin.gz').read_bytes());assert sha(leaf_expression_bytes)=='67060b89f569482e83efbc5ca5c4fc0bc4014416cdf7640310fc1a7e4fa1834b'
live_expression=[];live_return=[]
assert len(new_expr['events'])==len(legacy_corpus)==4068
for j,(e,c) in enumerate(zip(new_expr['events'],legacy_corpus,strict=True)):
    actual_frame=bytes.fromhex(e['frame_hex']);actual_receipt=bytes.fromhex(e['receipt_hex'])
    assert actual_frame==bytes.fromhex(c['packet_hex']) and actual_receipt==bytes.fromhex(c['expected_hex'])==leaf_expression_bytes[j*184:(j+1)*184]
    assert sha(actual_frame)==c['packet_sha256'] and sha(actual_receipt)==c['expected_sha256'] and e['scope']==c['actual_scope'] and e['plan']==c['actual_plan']
    live_expression.append(actual_receipt)
assert b''.join(live_expression)==leaf_expression_bytes
for j,(r,o,c,l) in enumerate(zip(return_receipt['records'],observations,return_corpus,leaf_return,strict=True)):
    assert {k:v for k,v in o.items() if k!='caller_bytecode_offset'}=={k:r[k] for k in o if k!='caller_bytecode_offset'},(j,'old actual typed pre/post/action/row delta identity')
    frame=bytes.fromhex(r['actual_packet_hex']);actual=bytes.fromhex(r['actual_receipt_hex'])
    assert frame==bytes.fromhex(c['packet_hex']) and actual==bytes.fromhex(c['expected_hex'])==bytes.fromhex(l['actual_return_adaptation_receipt_hex'])==leaf_return_bytes[j*112:(j+1)*112]
    assert sha(frame)==r['actual_packet_sha256']==c['packet_sha256']==l['packet_sha256'] and sha(actual)==r['actual_receipt_sha256']==c['expected_sha256']==l['actual_output_sha256']
    assert (r['native_choice'],r['native_opcode'],r['native_mode'])==(l['decision'],l['opcode'],l['mode']) and r['actual_native_status']==112
    live_return.append(actual)
assert len(live_return)==412 and b''.join(live_return)==leaf_return_bytes
readback={'actual_live_expression_rows':len(live_expression),'actual_live_expression_receipts_sha256':sha(b''.join(live_expression)),'actual_live_return_rows':len(live_return),'actual_live_return_receipts_sha256':sha(b''.join(live_return)),'all_live_v2_native_packets_receipts_exact_standalone':True,'all_live_return_typed_pre_post_action_delta_exact_original_observation':True,'truthful_changed_expression_provenance_keys':sorted(metadata),'same_existing_expression_owner':True,'new_owner_count':0,'hosted_cast_sentinel_calls':0}
# Independent ordinary source only after selected host fallback sentinels restored.
ordinary,ordinary_names=gen.document(compact=False);assert ordinary==raw and ordinary_names==names and gen.document()[0]==folded
negative=[]
from hepta import hia_author_operation_json_native as json_owner
with patch.object(source_owner._Native,'__enter__',forbidden),patch.object(action_owner.AuthorStatementActionImage,'__enter__',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'__enter__',forbidden),patch.object(operation_owner.AuthorOperationRecordImage,'__enter__',forbidden),patch.object(envelope_owner.AuthorEnvelopeImage,'__enter__',forbidden),patch.object(json_owner.AuthorOperationJsonImage,'__enter__',forbidden),patch.object(v2_owner.OriginalExpressionV2,'__enter__',forbidden):
    for k in pairs:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_return_v2(**bad)
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
assert calls==[] and len(negative)==len(pairs)
allow_overlay={'hepta.hia_original_author_source_envelope_native','hepta.hia_author_envelope_native','hepta.hia_author_envelope_frame','hepta.hia_author_statement_action_native','hepta.hia_author_operation_record_native','hepta.hia_author_operation_json_native','hepta.hia_author_expression_plan_v2_native'}
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        path=Path(m.__file__).resolve();assert path.is_relative_to(P/'hepta') or (O is not None and n in allow_overlay and path.is_relative_to(O/'hepta')),n
report={'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_'+MODE,'actual_legacy_seven':legacy,'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':action,'actual_residual_receipt':residual,'actual_operation_receipt':operation,'actual_envelope_receipt':envelope,'actual_operation_json_receipt':json_receipt,'prior17_exact':True,'actual_native_envelope_leaf_bytes_exact':True,'actual_native_operation_json_leaf_exact':MODE=='19','selected_raw_core_bytes':len(selected),'selected_raw_core_sha256':sha(selected),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'negative_pins':negative,'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
report['selected_immutable_byte_verifier']=selected_verifier_calls[0]
report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES_RETURN_V2'
report['actual_return_adaptation_receipt']=return_receipt;report['actual_return_v2_readback']=readback
# Exact complete old report projection is a comparison only, never a new
# claimed old report. Only the explicit v2 owner provenance and new proof
# fields are projected away, after checking every expression event above.
prior_raw=gzip.decompress((ROOT/'hia-wave47-selected-return-cast-observation-prep/actual-observation/unchanged-qualifier-output/REPORT.json.gz').read_bytes());assert sha(prior_raw)=='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3'
projected={**report,'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES','actual_legacy_seven':{**legacy,'expression_receipt':old_expr}};projected.pop('actual_return_adaptation_receipt');projected.pop('actual_return_v2_readback')
assert pack(projected)==prior_raw
readback['complete_prior_report_projection_byte_exact']=True;readback['prior_report_raw_sha256']=sha(prior_raw)
(OUT/'ACTUAL-LIVE-RETURN-RECEIPTS.bin.gz').write_bytes(gzip.compress(b''.join(live_return),mtime=0));(OUT/'ACTUAL-LIVE-LEGACY-EXPRESSION-RECEIPTS.bin.gz').write_bytes(gzip.compress(b''.join(live_expression),mtime=0));(OUT/'RETURN-V2-READBACK.json').write_text(json.dumps(readback,sort_keys=True,indent=2)+'\n')
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(gzip.compress(selected,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'actual_expression_v2_origin':str(Path(v2_owner.__file__).resolve()),'actual_statement_action_origin':str(Path(action_owner.__file__).resolve()),'runtime':sys.version,'overlay_only':O is not None,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n')
print('PASS',MODE,sha(b),'envelope',envelope['actual_native_fragments'],'native operation records',operation['actual_events'],'native op JSON',json_receipt['actual_emitted_fragments'] if json_receipt else 0)
