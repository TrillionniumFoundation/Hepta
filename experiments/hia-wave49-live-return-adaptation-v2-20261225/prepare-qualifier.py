"""Derive isolated explicit v2 qualifier from the exact original W41 qualifier."""
from pathlib import Path
import ast,hashlib
W=Path(__file__).resolve().parent;R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')
p=R/'tools/qualify_hia_original_author_source_envelope_verify_bytes.py';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='7222ab71949aa8c04e5dd436ec4a72d54fd21abaf33b7d367f0fe92986472e27'
s=raw.decode()
def one(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
one('"""Actual live18 or live19 original closed source, independent old17 and leaf byte comparison."""','"""Explicit isolated selected19 existing expression owner v2 live return adaptation."""')
one("assert MODE=='19' and sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()","assert MODE=='19' and O is not None and sys.version_info[:3]==(3,12,16) and not OUT.exists();OUT.mkdir()\nW=Path(__file__).resolve().parent;ROOT=W.parent;assert O==W/'overlay' and R==P==Path('/tmp/hia-wave41-extracted/hia_core-0.3.0')")
one('sys.path[:0]=[str(P),str(R)]',"""delta=json.loads((W/'DELTA-PINS.json').read_bytes());assert sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==delta['w41_base_support_sha256']=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
for row in delta['overlay_rows']:
    src=R/row['path'];assert (None if not src.exists() else sha(src.read_bytes()))==row['base_sha256'] and sha((O/row['path']).read_bytes())==row['overlay_sha256']
V2=W/'selection/manifest.json';assert sha(V2.read_bytes())==delta['existing_owner_v2_selection_manifest_sha256']=='1a282a4238f5a1e806c87f92aee682a2e79b3042fa9342b06adc488886b69132'
sys.path[:0]=[str(P),str(R)]""")
one('from hepta import hia_author_statement_action_native as action_owner','from hepta import hia_author_statement_action_native as action_owner\nfrom hepta import hia_author_expression_plan_v2_native as v2_owner')
one('args={}','$args={}') # exact one anchor below replaces temporary marker
one('$args={}',"""pairs['expression']={'manifest':str(V2),'manifest_sha256':sha(V2.read_bytes())}
args={}""")
one('patch.multiple(gen.Builder,expr=forbidden,statements=forbidden,','patch.multiple(gen.Builder,cast=forbidden,expr=forbidden,statements=forbidden,')
oldcall="gen.document_native_original_author_source_envelope_operation_json_verify_bytes(**args) if MODE=='19' else gen.document_native_original_author_source_envelope(**args)"
one(oldcall,'gen.document_native_original_author_source_envelope_operation_json_verify_bytes_return_v2(**args)')
one("assert calls==[] and len(result)==(18 if MODE=='19' else 17)","assert calls==[] and len(result)==19")
one("for k,v in [('actual_legacy_seven',legacy),('actual_layout_receipt',layout),('actual_parser_canonical_receipt',native),('actual_branch_receipt',branch),('actual_statement_action_receipt',action),('actual_residual_receipt',residual)]:assert json.loads(pack(v))==old16[k],k",'''old_expr=old16['actual_legacy_seven']['expression_receipt'];new_expr=json.loads(pack(er))
metadata={'schema':'hepta.hia.author-expression-plan.v2','status':'SCOPED_NATIVE_AUTHOR_EXPRESSION_PLAN_RETURN_V2','manifest_sha256':sha(V2.read_bytes()),'source_sha256':v2_owner.SOURCE_SHA256,'image_sha256':v2_owner.IMAGE_SHA256,'core_sha256':v2_owner.CORE_SHA256}
assert set(new_expr)==set(old_expr) and all(new_expr[k]==v for k,v in metadata.items()) and all(new_expr[k]==old_expr[k] for k in old_expr if k not in metadata)
assert all(json.loads(pack(v))==old16['actual_legacy_seven'][k] for k,v in legacy.items() if k!='expression_receipt')
for k,v in [('actual_layout_receipt',layout),('actual_parser_canonical_receipt',native),('actual_branch_receipt',branch),('actual_statement_action_receipt',action),('actual_residual_receipt',residual)]:assert json.loads(pack(v))==old16[k],k''')
one('# Independent ordinary source only after selected host fallback sentinels restored.','''# Additional live same-owner v2 evidence, compared against independent actual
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
# Independent ordinary source only after selected host fallback sentinels restored.''')
one("patch.object(json_owner.AuthorOperationJsonImage,'__enter__',forbidden):","patch.object(json_owner.AuthorOperationJsonImage,'__enter__',forbidden),patch.object(v2_owner.OriginalExpressionV2,'__enter__',forbidden):")
one("gen.document_native_original_author_source_envelope_operation_json_verify_bytes(**bad) if MODE=='19' else gen.document_native_original_author_source_envelope(**bad)","gen.document_native_original_author_source_envelope_operation_json_verify_bytes_return_v2(**bad)")
one("'hepta.hia_author_operation_record_native','hepta.hia_author_operation_json_native'}","'hepta.hia_author_operation_record_native','hepta.hia_author_operation_json_native','hepta.hia_author_expression_plan_v2_native'}")
one("report['selected_immutable_byte_verifier']=selected_verifier_calls[0];report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES'","""report['selected_immutable_byte_verifier']=selected_verifier_calls[0]
report['status']='PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES_RETURN_V2'
report['actual_return_adaptation_receipt']=return_receipt;report['actual_return_v2_readback']=readback
# Exact complete old report projection is a comparison only, never a new
# claimed old report. Only the explicit v2 owner provenance and new proof
# fields are projected away, after checking every expression event above.
prior_raw=gzip.decompress((ROOT/'hia-wave47-selected-return-cast-observation-prep/actual-observation/unchanged-qualifier-output/REPORT.json.gz').read_bytes());assert sha(prior_raw)=='58acc11109d214b82ab4565898cd206d1a2c891dd7666e01bcbcd1a1edd961f3'
projected={**report,'status':'PASS_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_LIVE_19_VERIFY_BYTES','actual_legacy_seven':{**legacy,'expression_receipt':old_expr}};projected.pop('actual_return_adaptation_receipt');projected.pop('actual_return_v2_readback')
assert pack(projected)==prior_raw
readback['complete_prior_report_projection_byte_exact']=True;readback['prior_report_raw_sha256']=sha(prior_raw)
(OUT/'ACTUAL-LIVE-RETURN-RECEIPTS.bin.gz').write_bytes(gzip.compress(b''.join(live_return),mtime=0));(OUT/'ACTUAL-LIVE-LEGACY-EXPRESSION-RECEIPTS.bin.gz').write_bytes(gzip.compress(b''.join(live_expression),mtime=0));(OUT/'RETURN-V2-READBACK.json').write_text(json.dumps(readback,sort_keys=True,indent=2)+'\\n')""")
one("'actual_generator_origin':str(Path(gen.__file__).resolve()),'runtime':","'actual_generator_origin':str(Path(gen.__file__).resolve()),'actual_expression_v2_origin':str(Path(v2_owner.__file__).resolve()),'actual_statement_action_origin':str(Path(action_owner.__file__).resolve()),'runtime':")
ast.parse(s);out=W/'qualify-live-v2.py';out.write_text(s);print(hashlib.sha256(out.read_bytes()).hexdigest())
