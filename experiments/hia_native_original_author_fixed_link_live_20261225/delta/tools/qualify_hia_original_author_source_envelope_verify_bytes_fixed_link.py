"""Actual live18 or live19 original closed source, independent old17 and leaf byte comparison."""
if not __debug__:raise SystemExit('qualification requires assertions')
import ast,builtins,gzip,hashlib,json,sys,tokenize
from pathlib import Path
from unittest.mock import patch
R,P,MAP5,MAP6,JOIN,LAYOUT,ACTION,RESIDUAL,OPERATION,ENVELOPE,OPJSON,PRIOR16,PRIOR17,LEAF_ENV,LEAF_OP_ROWS,LEAF_OP_BYTES,OUT=map(lambda x:Path(x).resolve(),sys.argv[1:18])
MODE=sys.argv[18];assert len(sys.argv)==21;O=Path(sys.argv[19]).resolve();PRIOR_FIXED_REFERENCE=Path(sys.argv[20]).resolve()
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
from hepta import hia_original_author_fixed_link as fixed_owner
from hepta import hia_author_operation_json_native as op_json_owner
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
assert Path(new.__file__).resolve()==((O or P)/'hepta/hia_original_author_source_envelope_native.py').resolve() and Path(gen.__file__).resolve()==((O or R)/'tools/generate_hia_selfhost.py').resolve()
pairs={**json.loads(MAP5.read_bytes()),**json.loads(MAP6.read_bytes())['selections']}
for k,p in [('join',JOIN),('layout',LAYOUT),('action',ACTION),('residual',RESIDUAL),('operation',OPERATION),('envelope',ENVELOPE)]+([('operation_json',OPJSON)] if MODE=='19' else []):
    pairs[k]={'manifest':str(p),'manifest_sha256':sha(p.read_bytes())}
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
with patch.object(new,'verify_program',observing_verify),patch.object(envelope_owner.AuthorEnvelopeImage,'__enter__',forbidden),patch.object(op_json_owner.AuthorOperationJsonImage,'__enter__',forbidden),patch.object(ast,'parse',forbidden),patch.object(tokenize,'tokenize',forbidden),patch.object(tokenize,'generate_tokens',forbidden),patch.object(builtins,'compile',compile_guard),patch('hepta.hia_author_canonical_ast.canonical',forbidden),patch.multiple(gen.Builder,expr=forbidden,statements=forbidden,total_scalar_expression=forbidden,op=forbidden,c=forbidden,_join_if_environment=forbidden,value=forbidden,param=forbidden,fresh=forbidden,jump=forbidden,branch_term=forbidden),patch.multiple(gen,_source_function_names=forbidden,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden),(patch.object(envelope_owner,'ordered',forbidden) if MODE=='19' else nullcontext()):
    result=gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link(**args) if MODE=='19' else gen.document_native_original_author_source_envelope(**args)
assert len(selected_verifier_calls)==1
assert calls==[] and len(result)==(18 if MODE=='19' else 17)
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
negative=[]
from hepta import hia_author_operation_json_native as json_owner
with patch.object(source_owner._Native,'__enter__',forbidden),patch.object(action_owner.AuthorStatementActionImage,'__enter__',forbidden),patch.object(residual_owner.AuthorResidualExpressionImage,'__enter__',forbidden),patch.object(operation_owner.AuthorOperationRecordImage,'__enter__',forbidden),patch.object(envelope_owner.AuthorEnvelopeImage,'__enter__',forbidden),patch.object(json_owner.AuthorOperationJsonImage,'__enter__',forbidden):
    for k in pairs:
        bad={**args,k+'_manifest_sha256':'0'*64}
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link(**bad) if MODE=='19' else gen.document_native_original_author_source_envelope(**bad)
        except (ValueError,TypeError,OSError) as e:negative.append({'pin':k,'error':type(e).__name__})
        else:raise AssertionError(k)
assert calls==[] and len(negative)==len(pairs)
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
        try:gen.document_native_original_author_source_envelope_operation_json_verify_bytes_fixed_link(**args)
        except ValueError as exc:fixed_negatives.append({'fixed_resource':fixed_name,'error':str(exc)})
        else:raise AssertionError(fixed_name)
assert len(fixed_negatives)==5 and calls==[]
allow_overlay={'hepta.hia_original_author_source_envelope_native','hepta.hia_author_envelope_native','hepta.hia_author_envelope_frame','hepta.hia_author_statement_action_native','hepta.hia_author_operation_record_native','hepta.hia_author_operation_json_native','hepta.hia_original_author_fixed_link'}
for n,m in sys.modules.items():
    if (n=='hepta' or n.startswith('hepta.')) and hasattr(m,'__file__'):
        path=Path(m.__file__).resolve();assert path.is_relative_to(P/'hepta') or (O is not None and n in allow_overlay and path.is_relative_to(O/'hepta')),n
report={'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_'+MODE,'actual_legacy_seven':legacy,'actual_parser_canonical_receipt':native,'actual_layout_receipt':layout,'actual_branch_receipt':branch,'actual_statement_action_receipt':action,'actual_residual_receipt':residual,'actual_operation_receipt':operation,'actual_envelope_receipt':envelope,'actual_operation_json_receipt':json_receipt,'prior17_exact':True,'actual_native_envelope_leaf_bytes_exact':True,'actual_native_operation_json_leaf_exact':MODE=='19','selected_raw_core_bytes':len(selected),'selected_raw_core_sha256':sha(selected),'original_raw_core_sha256':verify_program(raw).sha256,'original_final_core_sha256':verify_program(folded).sha256,'original_final_author_sha256':sha(render_assembly(folded).encode()),'negative_pins':negative,'hosted_fallback_sentinel_calls':calls,'runtime_execution':False,'default_changed':False,'matching_current_cold':False}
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

b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));(OUT/'ACTUAL-SELECTED-RAW-CORE.json.gz').write_bytes(gzip.compress(selected,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'actual_package_origin':str(Path(new.__file__).resolve()),'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':sys.version,'overlay_only':O is not None,'raw_sha256':sha(b),'compressed_sha256':sha((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n')
print('PASS',MODE,sha(b),'envelope',envelope['actual_native_fragments'],'native operation records',operation['actual_events'],'native op JSON',json_receipt['actual_emitted_fragments'] if json_receipt else 0)
