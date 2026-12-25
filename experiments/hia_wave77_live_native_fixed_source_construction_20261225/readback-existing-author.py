"""Future independent actual live mode0/mode2 packet/readback, no HIA imports or execution."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import gzip,hashlib,json,struct,sys
W=Path(__file__).resolve().parent;R=W.parent;D=Path(sys.argv[1]).resolve();H=lambda b:hashlib.sha256(b).hexdigest()
def load(p,pin=None):
 b=gzip.decompress(p.read_bytes());assert pin is None or H(b)==pin,(p,H(b),pin);return json.loads(b)
def raw(p,pin=None):
 b=gzip.decompress(p.read_bytes());assert pin is None or H(b)==pin;return b
def pack(n,*v):return struct.pack('<'+str(n)+'Q',*v)
magic=int.from_bytes(b'HIAEXI01','little');types=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
T=load(D/'TYPED-REQUEST-REPORT.json.gz');assert T['status']=='PASS_ACTUAL_STAGE_D_LIVE_MODE0_MODE2_TYPED_REQUEST' and not T['current_cold_admission'] and not T['default_changed']
def exact_capture(name,identity,status):
 z=(D/name).read_bytes();r=gzip.decompress(z)
 assert identity=={'raw_sha256':H(r),'gzip_sha256':H(z),'raw_bytes':len(r),'gzip_bytes':len(z)}
 doc=json.loads(r);assert doc['status']==status and not doc['typed_full_gate_pass_claimed'];return doc
pre=exact_capture('TYPED-REQUEST-RAW-PRECOMPARISON.json.gz',T['actual_precomparison_capture'],'ACTUAL_SELECTED_TYPED_RAW_CAPTURE_BEFORE_FINAL_INDEPENDENT_COMPARISONS_NOT_PASS')
detached_pre=exact_capture('TYPED-REQUEST-DETACHED-RAW-PRECOMPARISON.json.gz',T['actual_detached_precomparison_capture'],'ACTUAL_DETACHED_MODE0_MODE2_CONTROLS_BEFORE_PRIOR_COMPARISON_NOT_PASS')
for k in ('actual_typed_receipt','actual_mode0_order','actual_order_trace','actual_preinvoke_binding_refusals','actual_source_origin','actual_original_semantic_origin','actual_mode1_origin','actual_generation_origin'):assert pre[k]==T[k]
for k in ('actual_detached_mode0_controls','actual_detached_mode2_controls'):assert detached_pre[k]==T[k]
assert pre['actual_mode2_native_calls']==pre['actual_original_semantic_calls']==4068
actual_overlay=Path('<current-exact-source-overlay>')
assert Path(T['actual_source_origin'])==actual_overlay/'hepta/hia_original_author_typed_request_native.py' and Path(T['actual_original_semantic_origin'])==actual_overlay/'hepta/hia_author_expression_plan_native.py' and Path(T['actual_mode1_origin'])==actual_overlay/'hepta/hia_original_author_expression_route_native.py' and Path(T['actual_generation_origin'])==actual_overlay/'tools/generate_hia_selfhost.py'
receipt=T['actual_typed_receipt'];assert receipt['actual_live_selected_semantic_count']==4068 and receipt['actual_formal_calls']==1772 and receipt['actual_builtin_calls']==307 and not receipt['hosted_typed_HIAEXP01_selected_frame_remains']
old67=R/'hia-wave67-live-expression-route-mode1-prep/actual-live/output';live=load(D/'EXPRESSION-ROUTE-REPORT.json.gz');prior=load(old67/'EXPRESSION-ROUTE-REPORT.json.gz','0cf4a072de3bf9a2752abb8d43d5eabcd83200e47c8d7a4e59b14eab35b5d739')
common=load(D/'REPORT.json.gz');prior_common=load(old67/'REPORT.json.gz','4f14882aebb67c66eb23d6ea79f87648a23ff4b79e1cd3c549716c4f6c8ab0e2')
projection=dict(common);projection['actual_all_manifest_pin_refusals']=[r for r in common['actual_all_manifest_pin_refusals'] if r['pin'] not in ('signature_table','typed_request')];projection['actual_all_required_pair_refusals']=[r for r in common['actual_all_required_pair_refusals'] if r['profile'] not in ('signature_table','typed_request')];assert projection==prior_common
span=load(D/'SPAN-TAPE-REPORT.json.gz');ps=load(old67/'SPAN-TAPE-REPORT.json.gz','29187472a246f7bcd4727dc5092f0fc0f828cb8352d29008d13ba0cbc88ddb20');module=load(D/'MODULE-TAPE-REPORT.json.gz');pm=load(old67/'MODULE-TAPE-REPORT.json.gz','f1a425e4f3902bf9892ccd94201b6c33792977e2674586de0d4fc8c6e8ff31c6')
assert {k:v for k,v in span.items() if k!='actual_common_report_raw_sha256'}=={k:v for k,v in ps.items() if k!='actual_common_report_raw_sha256'}
assert {k:v for k,v in module.items() if k not in ('actual_current_common_raw_sha256','actual_current_span_raw_sha256')}=={k:v for k,v in pm.items() if k not in ('actual_current_common_raw_sha256','actual_current_span_raw_sha256')}
assert T['actual_common_raw_sha256']==H(gzip.decompress((D/'REPORT.json.gz').read_bytes()))
prior_aux=R/'hia-wave57-residual-plan-compatibility-joint/module-proof-prep/actual-source-first'
aux=[p for p in prior_aux.glob('*.gz') if p.name!='REPORT.json.gz'];assert len(aux)==7
assert all((D/p.name).read_bytes()==p.read_bytes() for p in aux)

assert pre['actual_mode1_live_receipt']==live['actual_route_receipt']
assert live['actual_route_receipt']==prior['actual_route_receipt'] and live['actual_direct_effects']==prior['actual_direct_effects'] and live['actual_effect_intervals']==prior['actual_effect_intervals']
assert live['actual_preinvoke_mutation_refusals']==prior['actual_preinvoke_mutation_refusals'] and len(live['actual_direct_effects'])==9405
oldmode0=load(R/'hia-wave65-native-signature-table-plan/actual-first/REPORT.json.gz','03a0d29808bd777e3dba28d696020a25739e091b1a626866297753feb4fe4aee')
oldmode2=load(R/'hia-wave68-native-expression-typed-request-mode2-plan/actual-first/REPORT.json.gz','7ce347ed6e1e2d146ba8bf6e717e676e1c61695050ff240781ca3d0e3e890a23')
s=raw(D/'MODE0-FRESH-SOURCE.bin.gz','42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71')
lex=raw(D/'MODE0-FRESH-LEX.bin.gz','66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e')
header=raw(D/'MODE0-FRESH-HEADER.bin.gz','58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b')
occ=[]
for i in range(126):
 row=struct.unpack_from('<48Q',header,64+384*i);n=row[8];assert 0<=n<=16
 for k in (row[1],row[2],*row[16:16+2*n]):
  assert 0<=k<32495;occ.append(pack(1,k)+lex[64+32*k:96+32*k])
p=pack(16,magic,1,0,48448,109674,32495,len(occ),40*len(occ),*([0]*8))+header+s+b''.join(occ)
t=receipt['actual_mode0_table'];table=bytes.fromhex(t['actual_output_hex'])
assert len(p)==t['packet_bytes']==oldmode0['actual_packet_bytes']==200330 and H(p)==t['packet_sha256']==oldmode0['actual_packet_sha256'] and t['status']==len(table)==28288 and H(table)==t['actual_output_sha256']==oldmode0['actual_table_sha256']
assert H(table+b'\xa5'*17)==t['actual_full_output_sha256'] and H(b'\x6b'*16)==t['actual_workspace_sha256'] and t['output_capacity']==28305 and t['workspace_capacity']==16
assert table==(R/'hia-wave65-native-signature-table-plan/actual-first/ACTUAL-TABLE.bin').read_bytes()
actual=load(D/'ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz','47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e')
roots={p['label']:p for p in actual['actual_parser_canonical_receipt']['parse']['expressions']};assert len(roots)==2782
vr=live['actual_route_receipt'];vis=vr['actual_live_route_records'];events=vr['actual_semantic_postorder'];assert len(vis)==13410 and len(events)==4068
# Exact mode0 native before independent full table witness; individual live
# projection outputs reach old semantic before old frame witness, traced as
# actual call order by the qualifier, not inferred from a pass boolean.
assert T['actual_mode0_order']==['native_return','independent_old_header_witness']
trace=T['actual_order_trace'];assert len(trace)==4068
assert len(receipt['actual_mode2_records'])==len(oldmode2['actual_selected'])==4068
child_count=alias_count=formal=builtin=0
for i,(r,q,v,trace_row) in enumerate(zip(receipt['actual_mode2_records'],oldmode2['actual_selected'],events,trace,strict=True)):
 a=vis[v];assert r['visit']==q['visit']==v and r['semantic_postorder']==q['semantic_postorder']==i and r['coordinate']==a['coordinate'] and trace_row['visit']==v
 assert trace_row['events']==['actual_mode2_return','actual_old_semantic_return','independent_old_frame_witness'] and trace_row['selected_input_sha256']==r['actual_selected_frame_sha256']
 root=roots[a['root_label']];req=bytes.fromhex(root['packet_hex']);res=bytes.fromhex(root['actual_output_hex']);mode1=bytes.fromhex(a['actual_output_hex'])
 tcount=struct.unpack_from('<Q',req,8)[0];start=struct.unpack_from('<Q',req,72)[0]&0xffffffff;end=struct.unpack_from('<Q',req,64+32*(tcount-1)+8)[0]>>32
 children=[];values=[]
 for ordinal,j,typed in zip(a['native_ordered_child_ordinals'],a['actual_direct_child_visits'],a['actual_direct_child_results'],strict=True):
  ch=vis[j];assert ch['parent']==v and ch['coordinate']==[*a['coordinate'][:2],ordinal] and typed==ch['result'] and int(typed[0][1:])<ch['after']['serial']<=r['actual_builder_serial'];children.extend([ordinal,int(typed[0][1:])+1,types.index(typed[1])+1]);values.append([ordinal,*typed])
 nc=len(children)//3;assert r['actual_returned_child_rows']==values
 if len({x[1] for x in values})<len(values):alias_count+=1
 child_count+=nc;cp=pack(len(children),*children);slot,stmt,ordinal=a['coordinate']
 packet=pack(16,magic,1,2,slot,stmt,ordinal,len(req),len(res),start,end-start,192,len(table),nc,len(cp),0,0)+req+res+s[start:end]+mode1+table+cp
 assert len(packet)==r['packet_bytes']==q['packet_bytes'] and H(packet)==r['packet_sha256']==q['packet_sha256'] and H(mode1)==r['actual_mode1_sha256'] and H(table)==r['actual_mode0_table_sha256']
 native=bytes.fromhex(r['actual_native_output_hex']);assert native.hex()==q['actual_native_output_hex'] and len(native)==r['actual_status']==456 and H(native)==r['actual_native_output_sha256']==q['actual_native_output_sha256']
 assert H(native+b'\xa5'*17)==r['actual_full_output_sha256']==q['actual_full_output_sha256'] and H(b'\x6b'*16)==r['actual_workspace_sha256']==q['actual_workspace_sha256']
 assert struct.unpack_from('<8Q',native)==(magic,1,slot,stmt,ordinal,r['target_slot'],392,0) and H(native[64:])==r['actual_selected_frame_sha256']==q['old_frame_actual_sha256']
 sem=bytes.fromhex(r['actual_semantic_output_hex']);assert r['actual_semantic_status']==q['actual_semantic_status']==len(sem)==184 and sem.hex()==q['actual_semantic_output_hex'] and H(sem+b'\xa5'*8)==r['actual_semantic_output_full_sha256']==q['actual_semantic_output_full_sha256'] and H(b'\x6b'*16)==r['actual_semantic_workspace_sha256']==q['actual_semantic_workspace_sha256']
 assert r['native_projected_frame_direct_semantic_input'] and r['independent_original_frame_exact_after_native']
 formal+=r['target_slot']>0;builtin+=r['actual_frame_kind']==3 and r['target_slot']==0
assert (child_count,alias_count,formal,builtin)==(9969,64,1772,307)
controls=T['actual_preinvoke_binding_refusals'];assert len(controls)==16 and len({r['label']for r in controls})==16 and all(r['native_mode2_delta']==r['semantic_delta']==r['effect_delta']==0 and r['typed_and_parent_state_unchanged'] for r in controls)
assert T['actual_fixed_manifest_pin_refusals']==2 and T['actual_fixed_tuple_source_image_refusals']==6 and T['actual_new_required_pair_refusals']==6 and len(T['actual_new_profile_refusals'])==3
# Standalone malformed/positive and unchanged semantic refusal controls must be
# replayed in this live qualifier separately, never substituted for selected.
assert T['actual_detached_mode0_controls']==oldmode0['actual_controls'] and T['actual_detached_mode2_controls']==oldmode2['actual_controls']
summary={'status':'PASS_INDEPENDENT_ACTUAL_LIVE_MODE0_MODE2_TYPED_REQUEST','actual_mode0_output_sha256':H(table),'actual_selected_semantic_events':4068,'actual_mode1_visits':13410,'actual_direct_effects':9405,'actual_child_rows':child_count,'actual_SSA_alias_events':alias_count,'actual_formal_calls':formal,'actual_builtin_calls':builtin,'actual_preinvoke_refusals':len(controls),'strict_actual_projection_to_original_semantic_before_host_frame_witness':True,'all_actual_input/output_buffers_reconstructed':True,'actual_precomparison_capture_exact':T['actual_precomparison_capture'],'actual_detached_precomparison_capture_exact':T['actual_detached_precomparison_capture'],'default_changed':False,'current_cold_admission':False}
(D/'INDEPENDENT-LIVE-TYPED-READBACK.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
print(json.dumps(summary,sort_keys=True))
