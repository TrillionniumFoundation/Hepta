"""Independent offline verification of actual mode2 native/old semantic buffers; no HIA imports."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import gzip,json,hashlib,struct,sys
D,O=map(lambda x:Path(x).resolve(),sys.argv[1:3]);H=lambda b:hashlib.sha256(b).hexdigest()
fraw=gzip.decompress((D/'FROZEN-CORPUS.json.gz').read_bytes());assert H(fraw)=='89c3d0226310df878a1ea9037bdcf94cc4d193c3ea80f113537da40318bc6581';f=json.loads(fraw)
w=D.parent/'hia-wave64-native-expression-routing-plan';m=w/'actual-statement-pin-corrected-second';t=D.parent/'hia-wave65-native-signature-table-plan/actual-first'
def load(p,h):
 raw=gzip.decompress(p.read_bytes());assert H(raw)==h;return json.loads(raw)
ledger=load(w/'FROZEN-EXISTING-VISITS.json.gz','c1901efeed05c93f8a4065ae7ca70c644dd908f67465932581fe659f323ff135');vis=ledger['original_visit_order']
roots={r['label']:r for r in load(m/'FRESH-PARSER.json.gz','d47d9148ee1aa2f39f7f59d0f1dcb0458e6e43e5b3e5f9365ae4e88eff6de954')};routes={r['visit']:r for r in load(m/'REPORT.json.gz','8877cffbf521beac0b2e8a91c5f793144609959d26907e86b3ff6447d6d042a1')['actual_visits']}
witness={r['visit']:r for r in load(t/'REPORT.json.gz','03a0d29808bd777e3dba28d696020a25739e091b1a626866297753feb4fe4aee')['actual_call_witnesses']}
table=(t/'ACTUAL-TABLE.bin').read_bytes();assert H(table)=='9e3c3b29dbd6182d437b4dd85f337908bbbc97d716b0a08103ba661ffdaa8065'
src=gzip.decompress((m/'FRESH-SOURCE.bin.gz').read_bytes());assert H(src)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
types=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
magic=int.from_bytes(b'HIAEXI01','little');FAIL=0xfffffffd
def rebuild(v):
 x=vis[v];r=routes[v];q=roots[x['root_label']]
 request=bytes.fromhex(q['actual_request_hex']);result=bytes.fromhex(q['actual_output_hex']);route=bytes.fromhex(r['actual_output_hex'])
 assert H(request)==x['actual_parser_request_sha256'] and H(result)==x['actual_parser_result_sha256'] and H(route)==r['actual_output_sha256']
 n=struct.unpack_from('<Q',request,8)[0];start=struct.unpack_from('<Q',request,72)[0]&0xffffffff;end=struct.unpack_from('<Q',request,64+32*(n-1)+8)[0]>>32
 child=[]
 for k,z in zip(x['old_observed_direct_child_visit_ids'],x['old_observed_child_results'],strict=True):
  row=vis[k];assert row['old_observed_result']==z and row['parent']==v and row['root_label']==x['root_label']
  child.extend((row['descriptor_ordinal'],int(z[0][1:])+1,types.index(z[1])+1))
 nc=len(child)//3;args=struct.pack('<'+str(len(child))+'Q',*child)
 packet=struct.pack('<16Q',magic,1,2,r['slot'],r['statement'],r['ordinal'],len(request),len(result),start,end-start,len(route),len(table),nc,len(args),0,0)+request+result+src[start:end]+route+table+args
 target=witness[v]['native_table_slot'] if x['kind']==6 else 0
 oldframe=bytes.fromhex(x['old_actual_input_frame_hex']);oldsem=bytes.fromhex(x['old_actual_semantic_receipt_hex']);assert H(oldframe)==x['old_actual_HIAEXP01_frame_sha256'] and H(oldsem)==x['old_actual_HIAEXP01_receipt_sha256']
 expect=struct.pack('<8Q',magic,1,r['slot'],r['statement'],r['ordinal'],target,392,0)+oldframe
 return packet,expect,oldsem
p=O/'REPORT.json.gz';z=p.read_bytes();raw=gzip.decompress(z);a=json.loads(raw)
assert a['status']=='PASS_ACTUAL_DETACHED_MODE2_ORIGINAL_TYPED_REQUEST' and a['frozen_corpus_raw_sha256']==H(fraw) and a['unchanged_old_semantic_image_sha256']=='12c8bbdfaf985f004cb9df977fb2f4327be309a4396e2b34b58bd88a7887c636'
assert len(a['actual_selected'])==4068 and a['actual_formal_calls']==1772 and a['actual_builtin_calls']==307
for i,(r,q,v) in enumerate(zip(a['actual_selected'],f['selected'],ledger['old_selected_native_plan_visit_order'],strict=True)):
 assert r['visit']==q['visit']==v and r['semantic_postorder']==q['semantic_postorder']==i
 packet,expect,oldsem=rebuild(v)
 assert len(packet)==r['packet_bytes']==q['packet_bytes'] and H(packet)==r['packet_sha256']==q['packet_sha256']
 native=bytes.fromhex(r['actual_native_output_hex']);assert native==expect and H(native)==r['actual_native_output_sha256']==q['independent_expected_output_sha256']
 assert r['actual_status']==456 and r['target_slot']==struct.unpack_from('<Q',native,40)[0]==q['independent_target_slot'] and H(native[64:])==r['old_frame_actual_sha256']==q['independent_old_frame_sha256']
 assert H(native+b'\xa5'*17)==r['actual_full_output_sha256'] and H(b'\x6b'*16)==r['actual_workspace_sha256']
 assert bytes.fromhex(r['actual_semantic_output_hex'])==oldsem and H(oldsem)==q['independent_old_semantic_sha256'] and r['actual_semantic_status']==184
 assert H(oldsem+b'\xa5'*8)==r['actual_semantic_output_full_sha256'] and H(b'\x6b'*16)==r['actual_semantic_workspace_sha256'] and r['independent_original_frame_exact_after_native'] and r['guards_input_workspace_tail_exact']
for r,q in zip(a['actual_controls'],f['malformed']+f['positives']+f['old_semantic_refusals'],strict=True):
 assert r['label']==q['label'] and r['packet_sha256']==q['packet_sha256'] and H(b'\x6b'*q['workspace'])==r['actual_workspace_sha256'] and r['guards_input_workspace_tail_exact']
 if 'expected' in q:
  pp=bytes.fromhex(q['packet_hex']);assert H(pp)==q['packet_sha256'] and r['actual_status']==FAIL and H(b'\xa5'*q['capacity'])==r['actual_full_output_sha256'] and not r['old_semantic_invoked']
 elif 'visit' in q:
  pp,expect,_=rebuild(q['visit']);assert H(pp)==q['packet_sha256'] and H(expect)==q['expected_output_sha256']==r['actual_output_sha256'] and r['actual_status']==456 and H(expect+b'\xa5'*(q['capacity']-456))==r['actual_full_output_sha256'] and not r['old_semantic_invoked']
 else:
  pp=bytes.fromhex(q['packet_hex']);expect=bytes.fromhex(q['expected_mode2_output_hex']);assert H(pp)==q['packet_sha256'] and H(expect)==q['expected_mode2_output_sha256']==r['actual_output_sha256'] and r['actual_status']==456 and H(expect+b'\xa5'*(q['capacity']-456))==r['actual_full_output_sha256'] and r['old_semantic_invoked']
  assert r['actual_semantic_status']==FAIL and r['actual_semantic_output_hex'] is None and H(b'\xa5'*192)==r['actual_semantic_output_full_sha256'] and H(b'\x6b'*16)==r['actual_semantic_workspace_sha256']
assert len(a['actual_controls'])==92
result={'status':'PASS_INDEPENDENT_MODE2_ACTUAL_NATIVE_TYPED_REQUESTS_AND_OLD_KERNEL','actual_report_raw_sha256':H(raw),'actual_report_gzip_sha256':H(z),'actual_complete_selected':4068,'actual_formal_calls':1772,'actual_builtin_calls':307,'actual_mode2_refusals':83,'actual_mode2_positives':7,'actual_old_semantic_refusals':2,'all_actual_input_hashes_and_output_buffers_reconstructed':True,'original_frame_independent_after_native':True,'native_pre_recursion_live_observed':False,'matching_current_cold':False,'default_changed':False}
(O/'INDEPENDENT-READBACK.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True))
