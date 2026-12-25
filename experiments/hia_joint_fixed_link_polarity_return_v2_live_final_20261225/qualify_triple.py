"""One original closed selected author: fixed linked byte producers, live native static polarity, postfold native bytes, existing native renderer."""
if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,OPERATION,ENVELOPE,OPJSON,PRIOR16,PRIOR17,LEAF_ENV,LEAF_OP_ROWS,LEAF_OP_BYTES,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:18])
MODE=sys.argv[18];assert len(sys.argv)==25;O,PRIOR_FIXED_REFERENCE,POLARITY,CORPUS,PRIOR_POLARITY,PRIOR2267=map(lambda x:Path(x).resolve(),sys.argv[19:25])
ROOT=Path(__file__).resolve().parent.parent
assert MODE=='19' and sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,expected):
    b=gzip.decompress(p.read_bytes());assert sha(b)==expected;return json.loads(b)
assert R==P==Path('/tmp/hia-wave41-immutable-byte-author-joint/source').resolve()
here=Path(__file__).resolve().parent
assert O==here/'overlay' and sha((here/'live_postfold.py').read_bytes())=='2c8dfd6ad960f7ae399afd0cb149e47e166751452ee94775d524443500c7ef7c'
custody_raw=(here/'TRIPLE-OVERLAY-CUSTODY.json').read_bytes();assert sha(custody_raw)=='8af688d8e8f16b2c10fec336c30e25ed8e81e1dbcd27efb97ce976c1090be800'
custody=json.loads(custody_raw);assert len(custody['all_overlay_files'])==18
assert {f.relative_to(O).as_posix() for f in O.rglob('*') if f.is_file()}=={x['path'] for x in custody['all_overlay_files']}
for row in custody['all_overlay_files']:
    f=O/row['path'];assert not f.is_symlink() and len(f.read_bytes())==row['bytes'] and sha(f.read_bytes())==row['sha256']
assert sha(POLARITY.read_bytes())=='90d66e428314633a7b88fb2ecd92a2b75d3127ce2a0755e472292aa5d332afed'
sys.path[:0]=[str(P),str(R),str(Path(__file__).resolve().parent)]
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
from hepta import hia_original_author_fixed_link as fixed_owner
from hepta import hia_author_short_circuit_polarity_native as polarity_owner
from hepta import hia_author_operation_json_native as op_json_owner
from hepta.hia_agent_assembly import render_assembly
from hepta import hia_agent_assembly as assembly
from hepta.hia_assembly_renderer_native import installed_renderer,SOURCE as RENDERER_SOURCE
from live_postfold import _emit_live as emit_live_postfold
assert Path(sys.modules[emit_live_postfold.__module__].__file__).resolve()==Path(__file__).resolve().with_name('live_postfold.py')
import ctypes
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_envelope_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
assert R==P and (R/'experiments/hia_hcl2_finite_self_emission_20261224/self_emit.py').is_file()
assert RENDERER_SOURCE.resolve()==(R/'examples/hia_bootstrap/assembly_renderer.hepta').resolve()
renderer_base=ROOT/'hia-recovered-common-cli-1225/renderer'
renderer_manifest=renderer_base/'manifest.json';renderer_image=renderer_base/'assembly-renderer.image.bin'
renderer_pins={'manifest_sha256':'15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9','image_sha256':'dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90','source_sha256':'53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e','historical_build_report_sha256':'8a5b91fbeb54b16b297ffa0fbfe3743d890c61d50235eb4b21eca112affeefd8'}
def renderer_pin_check():
    assert sha(renderer_manifest.read_bytes())==renderer_pins['manifest_sha256'] and sha(renderer_image.read_bytes())==renderer_pins['image_sha256'] and sha(RENDERER_SOURCE.read_bytes())==renderer_pins['source_sha256'] and sha((renderer_base/'build.json').read_bytes())==renderer_pins['historical_build_report_sha256']
renderer_pin_check()
assert sha((R/'hepta/hia_assembly_renderer_native.py').read_bytes())=='6b4597dfc1285e295532751462a43d7fcf8d8f259601931be58b76b7f902fd38'

pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
for k,p in [('join',JOIN),('layout',LAYOUT),('action',ACTION),('residual',RESIDUAL),('operation',OPERATION),('envelope',ENVELOPE),('polarity',POLARITY)]+([('operation_json',OPJSON)] if MODE=='19' else []):
    pairs[k]={'manifest':str(p),'manifest_sha256':sha(p.read_bytes())}
V2=ROOT/'hia-wave49-live-return-adaptation-v2-prep/selection/manifest.json';assert sha(V2.read_bytes())=='1a282a4238f5a1e806c87f92aee682a2e79b3042fa9342b06adc488886b69132'
old_expression_pair=pairs['expression'].copy()
pairs['expression']={'manifest':str(V2),'manifest_sha256':sha(V2.read_bytes())}
args={}
for k,v in pairs.items():
    m=Path(v['manifest']);assert sha(m.read_bytes())==v['manifest_sha256'];args[k+'_manifest']=m;args[k+'_manifest_sha256']=v['manifest_sha256']
assert len(pairs)==19
corpus_bytes=CORPUS.read_bytes();assert sha(corpus_bytes)=='c92e6fa13dbd1f34e3ceb4656ad4c377ffe6f312a8a515ab99b14fcf31035233';corpus=json.loads(corpus_bytes)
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
# The selected fixed author chain and its actual final presentation may not
# invoke the host renderer. Independent host reference/parser run only after
# this scope exits.
with patch.object(assembly,'_render_assembly_document',side_effect=AssertionError('host renderer entered selected final output')) as host_renderer_sentinel:
    with patch.object(new,'make_residual_expression_author_builder',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'plan',forbidden),patch.object(new,'verify_program',observing_verify),patch.object(envelope_owner.AuthorEnvelopeImage,'__enter__',forbidden),patch.object(op_json_owner.AuthorOperationJsonImage,'__enter__',forbidden),patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,cast=forbidden,expr=forbidden,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden),patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden),(patch.object(envelope_owner,'ordered',forbidden) if MODE=='19' else nullcontext()):
        result=gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link_polarity_return_v2(**args)

    actual_folded=result[1]
    final_checked=verify_program(actual_folded)
    actual_native_final,postfold_receipt=emit_live_postfold(actual_folded,OUT)
    actual_native_checked=verify_program(actual_native_final)
    assert actual_native_checked.canonical_bytes==actual_native_final==final_checked.canonical_bytes
    final_core=actual_native_checked.canonical_bytes
    assert len(final_core)==1170914 and sha(final_core)=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
    assert verify_program(final_core).canonical_bytes==final_core
    renderer_pin_check()
    renderer=installed_renderer(str(renderer_manifest))
    format_controls=[]
    def refuse(name,wire,kwargs):
        try:renderer.render(wire,**kwargs)
        except (ValueError,OverflowError) as e:format_controls.append({'name':name,'input_sha256':sha(wire),'input_bytes':len(wire),'limits':kwargs,'type':type(e).__name__,'message':str(e)})
        else:raise AssertionError('unexpected native formatting success: '+name)
    try:
        assert renderer.image_sha256==renderer_pins['image_sha256'] and renderer.admitted_source_sha256==renderer_pins['source_sha256'] and renderer._image_size==221255
        assert sha(ctypes.string_at(renderer._image_address,renderer._image_size))==renderer_pins['image_sha256']
        # Actual input is selected live result, not earlier frozen Core bytes.
        actual_author=renderer.render(final_core)
        actual_author_again=renderer.render(final_core)
        assert actual_author_again==actual_author
        refuse('truncated-final-wire',final_core[:-1],{})
        refuse('invalid-utf8',b'\xff',{})
        refuse('duplicate-key',b'{"schema":"hepta.hia.program.v9","schema":"hepta.hia.program.v9"}',{})
        refuse('node-budget-one',final_core,{'max_nodes':1})
        refuse('depth-budget-zero',final_core,{'max_depth':0})
        refuse('unknown-format-root',b'{}',{})
        assert sha(ctypes.string_at(renderer._image_address,renderer._image_size))==renderer_pins['image_sha256']
        renderer_pin_check()
    finally:
        renderer._mapping.close()
    assert host_renderer_sentinel.call_count==0
# Actual bytes first; independent original parser and hosted reference only
# now. Earlier frozen output is never fed into selected native renderer.
assert len(actual_author)==468872 and sha(actual_author)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
assert assembly.assemble_program(actual_author).canonical_bytes==final_core
assert verify_program(assembly.assemble_program(actual_author).canonical_bytes).canonical_bytes==final_core
assert render_assembly(actual_folded).encode()==actual_author
w42=ROOT/'hia-wave42-final-native-assembly-renderer'
w42raw=(w42/'REPORT.json').read_bytes();assert sha(w42raw)=='3d65ff3fac574569c60c5cef830507b9796eba555367c1d3b92b22cf11ee592c'
w42prior=json.loads(w42raw)
assert w42prior['pinned_renderer']==renderer_pins and w42prior['actual_input_core_sha256']==sha(final_core) and w42prior['actual_output_assembly_sha256']==sha(actual_author) and w42prior['native_format_refusals']==format_controls
frozen_assembly=(w42/'ACTUAL-FINAL-AUTHOR.hepta.gz').read_bytes();assert sha(frozen_assembly)=='6c1723bfbe4696fbc55913a33de8dcf91384f29814f7fe5f4ba0bc4380a29b8b' and gzip.decompress(frozen_assembly)==actual_author
frozen_core=(ROOT/'hia-wave37-native-recomposed-core-downstream-proof/FINAL-CORE.json.gz').read_bytes();assert sha(frozen_core)=='0677d8df9cd66ad0f28b84cedc0538a3b545b52efed8a6454dce9c54e616aeb6' and gzip.decompress(frozen_core)==final_core
renderer_receipt={'status':'ACTUAL_LIVE_FIXED_LINK_FINAL_NATIVE_ASSEMBLY_BYTES_EXACT','actual_selected_folded_core_not_frozen_input':True,'source_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','source_support_sha256':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb','pinned_renderer':renderer_pins,'actual_loaded_image_bytes':221255,'actual_loaded_image_before_after_exact':True,'actual_input_core_bytes':len(final_core),'actual_input_core_sha256':sha(final_core),'actual_output_assembly_bytes':len(actual_author),'actual_output_assembly_sha256':sha(actual_author),'two_actual_renders_byte_exact':True,'original_full_verifier_before_and_after':True,'original_assembly_parser_roundtrip_exact':True,'independent_host_assembly_exact':True,'host_renderer_sentinel_calls':host_renderer_sentinel.call_count,'native_format_refusals':format_controls,'independent_prior_2249_renderer_receipt_fields_exact':True,'default_changed':False,'new_current_cold':False,'runtime_execution':False,'whole_native_delivery':False}
assert len(selected_verifier_calls)==1
assert calls==[] and len(result)==20
polarity=result[18];assert polarity['native_calls']==111 and polarity['static_polarity_decided_by_native'] is True and polarity['condition_identity_relayed'] is True and polarity['runtime_condition_evaluated'] is False
assert polarity['actual_residual_output_bytes_relayed'] is True and len(polarity['events'])==111 and sha(POLARITY.read_bytes())==polarity['manifest_sha256']
prior_polarity=load(PRIOR_POLARITY,'b4db79b79ac7f9806d24454718596b920f6bc67890beaef5c88167ed82181b9d')
assert polarity==prior_polarity['actual_new_polarity_receipt'],'actual prior live polarity receipt exact'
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
assert exact_cases==prior_polarity['actual_original_projected_frame_output_exact_cases']
del prior_polarity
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
return_receipt=result[19];assert return_receipt['actual_rows']==412 and return_receipt['actual_identity_relays']==403 and return_receipt['actual_wrap_cast_requests']==9 and return_receipt['same_existing_expression_owner'] is True and return_receipt['new_owner_count']==0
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

prior_v2=load(ROOT/'hia-wave49-live-return-adaptation-v2-prep/actual-live/output/REPORT.json.gz','5084a7b2f5fec62365dcb69dcd51ded0f54a1452841f3d0faacf1e913a087bb2')
assert new_expr==prior_v2['actual_legacy_seven']['expression_receipt'] and return_receipt==prior_v2['actual_return_adaptation_receipt']
readback['prior_2275_live_exact']=True
del prior_v2
# Independent ordinary source only after selected host fallback sentinels restored.
ordinary,ordinary_names=gen.document(compact=False);assert ordinary==raw and ordinary_names==names and gen.document()[0]==folded
negative=[];negative_pair=[];negative_version=[]
from hepta import hia_author_operation_json_native as json_owner
with patch.object(source_owner._Native,'__enter__',forbidden),patch.object(action_owner.AuthorStatementActionImage,'__enter__',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'__enter__',forbidden),patch.object(operation_owner.AuthorOperationRecordImage,'__enter__',forbidden),patch.object(envelope_owner.AuthorEnvelopeImage,'__enter__',forbidden),patch.object(json_owner.AuthorOperationJsonImage,'__enter__',forbidden),patch.object(polarity_owner.AuthorShortCircuitPolarityImage,'__enter__',forbidden),patch.object(fixed_owner._FixedAuthorLink,'__enter__',forbidden),patch.object(v2_owner.OriginalExpressionV2,'__enter__',forbidden):
    for k in pairs:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link_polarity_return_v2(**bad)
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
    for keys in (('polarity_manifest',),('polarity_manifest_sha256',),('polarity_manifest','polarity_manifest_sha256')):
        bad={**args,**dict.fromkeys(keys,None)}
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link_polarity_return_v2(**bad)
        except (ValueError,TypeError,OSError) as e:negative_pair.append({'profile':'joint','missing':list(keys),'error':type(e).__name__})
        else:raise AssertionError(keys)
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_polarity(**{**bad,'expression_manifest':Path(old_expression_pair['manifest']),'expression_manifest_sha256':old_expression_pair['manifest_sha256']})
        except (ValueError,TypeError,OSError) as e:negative_pair.append({'profile':'polarity-only','missing':list(keys),'error':type(e).__name__})
        else:raise AssertionError(('standalone',keys))
    old_args={**args,'expression_manifest':Path(old_expression_pair['manifest']),'expression_manifest_sha256':old_expression_pair['manifest_sha256']}
    for name,fn,pins in (
        ('v1-pin-in-explicit-v2',gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link_polarity_return_v2,old_args),
        ('v2-pin-in-explicit-v1',gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link_polarity,args)):
        try:fn(**pins)
        except (ValueError,TypeError,OSError) as e:negative_version.append({'profile':name,'error':type(e).__name__,'message':str(e)})
        else:raise AssertionError(name)
assert calls==[] and len(negative)==len(pairs)==19 and len(negative_pair)==6 and len(negative_version)==2
# Fixed sibling resources and exact helper identity must fail before *any*
# actual owner starts. Read substitution only; never write or execute a
# changed executable. This tests the separately pinned selected route.
fixed_negatives=[]
original_read=fixed_owner.regular_bytes
for fixed_name in ('FIXED-LINK-MANIFEST.json','FIXED-ENTRY.hepta','LINKED.payload','self_emit.py','linker-derivation.json'):
    def altered(path,cap,*,name=fixed_name):
        raw=original_read(path,cap)
        if Path(path).name==name:
            assert raw
            return raw[:-1]+bytes((raw[-1]^1,))
        return raw
    with patch.object(fixed_owner,'regular_bytes',altered),patch.object(source_owner._Native,'__enter__',forbidden),patch.object(fixed_owner._FixedAuthorLink,'__enter__',forbidden):
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link_polarity_return_v2(**args)
        except ValueError as exc:fixed_negatives.append({'fixed_resource':fixed_name,'error':str(exc)})
        else:raise AssertionError(fixed_name)
assert len(fixed_negatives)==5 and calls==[]
allow_overlay={'hepta.hia_original_author_source_envelope_native','hepta.hia_author_envelope_native','hepta.hia_author_envelope_frame','hepta.hia_author_statement_action_native','hepta.hia_author_operation_record_native','hepta.hia_author_operation_json_native','hepta.hia_original_author_fixed_link','hepta.hia_author_residual_expression_native','hepta.hia_author_short_circuit_polarity_native','hepta.hia_author_expression_plan_v2_native'}
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        path=Path(m.__file__).resolve();assert path.is_relative_to(P/'hepta') or (O is not None and n in allow_overlay and path.is_relative_to(O/'hepta')),n
report={'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_'+MODE,'actual_legacy_seven':{**legacy,'expression_receipt':old_expr},'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':action,'actual_residual_receipt':residual,'actual_operation_receipt':operation,'actual_envelope_receipt':envelope,'actual_operation_json_receipt':json_receipt,'prior17_exact':True,'actual_native_envelope_leaf_bytes_exact':True,'actual_native_operation_json_leaf_exact':MODE=='19','selected_raw_core_bytes':len(selected),'selected_raw_core_sha256':sha(selected),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'negative_pins':[x for x in negative if x['pin']!='polarity'],'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
report['selected_immutable_byte_verifier']=selected_verifier_calls[0]
reference=load(PRIOR_FIXED_REFERENCE,'58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3')
# Compare all original non-provenance fields; validate actual new provenance
# explicitly and retain the complete actual new receipt untouched.
for key in ('actual_envelope_receipt','actual_operation_json_receipt'):
    current=report[key];prior=reference[key]
    assert current['schema']==prior['schema']+'.fixed-linked-experimental'
    assert current['reference_flat_manifest_sha256']==prior['manifest_sha256'] and current['reference_flat_image_sha256']==prior['image_sha256']
    assert current['manifest_sha256']==fixed_owner._MANIFEST_SHA and current['image_sha256']==fixed_owner._ELF_SHA
    assert current['actual_fixed_linked_owner']==('envelope' if key=='actual_envelope_receipt' else 'operation_json')
    shared=current['actual_fixed_linked_context']
    assert shared['linked_payload_sha256']==fixed_owner._PAYLOAD_SHA and shared['linked_elf_sha256']==fixed_owner._ELF_SHA and shared['descriptor']==fixed_owner._DESC
    assert (shared['actual_envelope_calls'],shared['actual_operation_json_calls'],shared['shared_link_context_count'])==(5584,9052,1)
    unchanged=set(prior)-{'schema','manifest_sha256','image_sha256'}
    assert all(current[k]==prior[k] for k in unchanged),key
    assert set(current)==set(prior)|{'reference_flat_manifest_sha256','reference_flat_image_sha256','actual_fixed_linked_owner','actual_fixed_linked_context'}
for key in set(reference)-{'status','actual_envelope_receipt','actual_operation_json_receipt'}:
    assert json.loads(pack(report[key]))==reference[key],key
report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES_FIXED_LINK'
report['fixed_link_negative_controls']=fixed_negatives
report['prior_2242_non_provenance_fields_exact']=True
# Complete original linked author receipt must match actual #2250, with no
# normalization or provenance substitution.
del reference
prior2250=load(ROOT/'hia-wave41-fixed-linked-author-source-prep/actual-overlay312/REPORT.json.gz','415ca962acb8e4ca04643a5cfdca81b9c2c8ab71d98a25416596952620d879ba')
assert json.loads(pack(report))==prior2250 and branch['condition_or_polarity_decided_by_native'] is False
del prior2250
report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_FIXED_LINK_FINAL_NATIVE_RENDERER'
report['prior_2250_full_fixed_link_receipt_exact']=True
report['actual_selected_final_renderer_receipt']=renderer_receipt
prior2256=load(ROOT/'hia-wave43-fixed-link-final-native-renderer-prep/actual-overlay312/REPORT.json.gz','3b13e5a048a83bd7ecc39349ede783d2a2ede4b3a03cdbcf11cd77501f875ee9')
old_renderer=prior2256['actual_selected_final_renderer_receipt']
changed={k for k in set(old_renderer)|set(renderer_receipt) if old_renderer.get(k)!=renderer_receipt.get(k)}
assert changed=={'source_tree','source_support_sha256'}
assert old_renderer['source_tree']=='345e290a6a026112e7b79db9d127027f9e2756d8' and old_renderer['source_support_sha256']=='9c1baefe9a781a8dad8880bbd5140e38670d4c35a2f9576b2a4bd5ead90b6fd0'
# Compare only via an explicit old-source metadata projection. Actual W41
# renderer receipt remains untouched and records its observed source.
comparison_renderer={**renderer_receipt,**{k:old_renderer[k] for k in changed}}
comparison={**report,'actual_selected_final_renderer_receipt':comparison_renderer}
assert json.loads(pack(comparison))==prior2256
del prior2256,comparison
report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_LIVE_POSTFOLD_COMPLETE_NATIVE_BYTES_AND_RENDERER'
report['prior_2256_full_author_renderer_receipt_exact_except_source_metadata']=True
report['actual_live_postfold_native_byte_receipt']=postfold_receipt
assert postfold_receipt['actual_total_fragments']==21033 and postfold_receipt['actual_positive_controls']==40 and postfold_receipt['actual_refusal_controls']==267
assert sha((OUT/'POSTFOLD-ROWS.json.gz').read_bytes())=='ab9eed1bbd09517c8ec750796b12f54d3e5335d2638b15a3674ffdb632a0a34b'
assert sha((OUT/'POSTFOLD-CONTROLS.json.gz').read_bytes())=='531456818898329a04eba274c6e32279201c701565fcafb413ff385d148ad9ab'
prior2267_raw=gzip.decompress(PRIOR2267.read_bytes());assert sha(prior2267_raw)=='97fa5ee0433957b15529340585c340419644f159a8c1aa8051ac1a0e86b9381b'
comparison={**report,'actual_selected_final_renderer_receipt':comparison_renderer}
del comparison['prior_2256_full_author_renderer_receipt_exact_except_source_metadata'];comparison['prior_2256_full_author_renderer_receipt_exact']=True
assert pack(comparison)==prior2267_raw,'all prior fixed linked, live postfold and final renderer fields exact except actual W41 source metadata'
del comparison,prior2267_raw
report['status']='PASS_ACTUAL_JOINT_FIXED_LINK_ORIGINAL_AUTHOR_NATIVE_POLARITY_LIVE_POSTFOLD_AND_RENDERER'
report['prior_2267_complete_receipt_exact_except_actual_W41_renderer_source_metadata']=True
report['renderer_source_metadata_difference']={k:{'prior_W33':comparison_renderer[k],'actual_W41':renderer_receipt[k]} for k in changed}
report['actual_new_polarity_receipt']=polarity
report['actual_original_projected_frame_output_exact_cases']=exact_cases
report['actual_polarity_native_calls']=111;report['actual_distinct_original_short_visits']=82;report['excluded_fixed_statement_pairs']=569
report['actual_prior_2264_polarity_receipt_exact']=True
report['actual_frozen_corpus_sha256']=sha(corpus_bytes)
report['new_actual_residual_payload_observed_not_projection']=True
report['actual_all_manifest_pin_refusals']=negative;report['actual_explicit_pair_presence_refusals']=negative_pair
report['old_branch_layout_receipt_unchanged']=True;report['old_branch_layout_condition_or_polarity_decided_by_native']=False
prior2274_raw=gzip.decompress((ROOT/'hia-static-polarity-fixed-link-joint-prep/actual-joint-proof/REPORT.json.gz').read_bytes());assert sha(prior2274_raw)=='48e08d11ac0b12d58082d66157facd36845ef0642aa34fbfcdf9eada768395e0'
assert pack(report)==prior2274_raw
del prior2274_raw
# The above report is only a comparison projection; publish true v2 receipts.
report['actual_legacy_seven']=legacy
report['status']='PASS_ACTUAL_JOINT_FIXED_LINK_ORIGINAL_AUTHOR_NATIVE_POLARITY_RETURN_V2_LIVE_POSTFOLD_AND_RENDERER'
for k in ('prior_2250_full_fixed_link_receipt_exact','prior_2256_full_author_renderer_receipt_exact_except_source_metadata','prior_2267_complete_receipt_exact_except_actual_W41_renderer_source_metadata'):
    report.pop(k)
report['prior_2274_complete_receipt_exact_except_validated_expression_v2_provenance_and_additive_controls']=True
report['actual_return_adaptation_receipt']=return_receipt;report['actual_return_v2_readback']=readback;report['actual_expression_version_refusals']=negative_version
(OUT/'ACTUAL-LIVE-RETURN-RECEIPTS.bin.gz').write_bytes(gzip.compress(b''.join(live_return),mtime=0));(OUT/'ACTUAL-LIVE-LEGACY-EXPRESSION-RECEIPTS.bin.gz').write_bytes(gzip.compress(b''.join(live_expression),mtime=0))
(OUT/'RETURN-V2-READBACK.json').write_text(json.dumps(readback,sort_keys=True,indent=2)+'\n')
(OUT/'ACTUAL-FINAL-CORE.json.gz').write_bytes(gzip.compress(final_core,compresslevel=9,mtime=0))
(OUT/'ACTUAL-FINAL-AUTHOR.hepta.gz').write_bytes(gzip.compress(actual_author,compresslevel=9,mtime=0))
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(gzip.compress(selected,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':sys.version,'overlay_only':O is not None,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n')
print('PASS',MODE,sha(b),'envelope',envelope['actual_native_fragments'],'native operation records',operation['actual_events'],'native op JSON',json_receipt['actual_emitted_fragments'] if json_receipt else 0)
