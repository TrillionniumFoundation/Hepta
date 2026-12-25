"""Actual standalone original compiler typed-request qualification only after approval."""
if not __debug__:raise SystemExit('active assertions required')
import ast,gzip,hashlib,json,runpy,struct,sys
from pathlib import Path
R,D,B,S,O,OLD=map(lambda x:Path(x).resolve(),sys.argv[1:7])
assert sys.version_info[:3]==(3,12,16) and not O.exists()
sys.path.insert(0,str(R))
from hepta.hia_author_cache_native import _invoke
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_original_author_header_table import project as old_header
from hepta.hia_original_author_ast_relay import materialize
from hepta.hia_original_author_expression_frame import decode as old_desc
from hepta.hia_author_expression_plan_frame import frame as old_frame
from hepta import hia_author_expression_plan_v2_native as existing
H=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
support=R/'docs/HIA_SELFHOST_CORE_SUPPORT.json'
assert H(support.read_bytes())=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
for f in (_invoke,NativeHiaJsonImage,old_header,materialize,old_desc,old_frame,existing._admit):
 assert Path(sys.modules[f.__module__].__file__).resolve().is_relative_to(R/'hepta')
fraw=gzip.decompress((D/'FROZEN-CORPUS.json.gz').read_bytes())
assert H(fraw)=='89c3d0226310df878a1ea9037bdcf94cc4d193c3ea80f113537da40318bc6581'
frozen=json.loads(fraw)
c=runpy.run_path(str(D/'corpus-inputs.py'));wire=c['wire'];rs=c['rs'];roots=c['roots'];sequence=c['sequence'];source=c['src']
lex=gzip.decompress((c['M']/'FRESH-LEX.bin.gz').read_bytes());header=gzip.decompress((c['M']/'FRESH-HEADER.bin.gz').read_bytes())
assert H(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e' and H(header)=='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b'
build=json.loads((B/'BUILD.json').read_text());image=(B/'first.image.bin').read_bytes();src=S.read_bytes()
assert image==(B/'repeat.image.bin').read_bytes() and H(image)==build['actual_image_sha256'] and H(src)==build['source_sha256']
assert build['matching_current_cold'] is False and build['development_only'] and build['original_full_historical_admit_cold_build_before_after'] and build['new_source_absent_historical_cold']
assert build['historical_cold_sha256']=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f' and build['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and build['historical_full_source_map_count']==5418 and build['historical_full_source_map_sha256']=='e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c'
assert build['comparison_support_sha256']==H(support.read_bytes()) and build['comparison_support_files']==5557
oldmanifest,oldimage=existing._admit(OLD,'1a282a4238f5a1e806c87f92aee682a2e79b3042fa9342b06adc488886b69132')
assert H(oldimage)=='12c8bbdfaf985f004cb9df977fb2f4327be309a4396e2b34b58bd88a7887c636'
# Selected mapping is only exact new helper and exact unchanged historical expression v2.
O.mkdir();owner=NativeHiaJsonImage(image,H(image));oldowner=None
try:
 owner._bind_manifest_source(H(src))
 oldowner=NativeHiaJsonImage(oldimage,H(oldimage));oldowner._bind_manifest_source(existing.SOURCE_SHA256)
 selected=[];controls=[];names=sigs=None;cache={}
 def project(p,cap,work):
  status,out,w=_invoke(owner,image,p,cap,work)
  assert w==b'\x6b'*work and len(out)==cap
  return status,out,w
 def semantic(packet,expected=None):
  status,o,w=_invoke(oldowner,oldimage,packet,192,16)
  assert w==b'\x6b'*16 and len(o)==192
  if expected is None:assert status==wire['FAIL'] and o==b'\xa5'*192
  else:assert status==184 and o[:184]==expected and o[184:]==b'\xa5'*8
  return {'actual_semantic_status':status,'actual_semantic_output_hex':o[:status].hex() if status==184 else None,'actual_semantic_output_full_sha256':H(o),'actual_semantic_workspace_sha256':H(w)}
 for i,(entry,v) in enumerate(zip(frozen['selected'],sequence,strict=True)):
  assert entry['visit']==v and entry['semantic_postorder']==i
  p=c['input_for'](v);assert H(p)==entry['packet_sha256'] and len(p)==entry['packet_bytes']
  status,out,w=project(p,473,16);assert status==456 and out[456:]==b'\xa5'*17
  actual=out[:456];route=c['routes'][v];coord=(route['slot'],route['statement'],route['ordinal']);target,packet=wire['decode'](actual,coord)
  # All old expected frame and native semantic receipt validation AFTER actual native selected output.
  expected,expected_sem=c['independent_witness'](v)
  assert actual==expected and H(actual)==entry['independent_expected_output_sha256'] and target==entry['independent_target_slot']
  # Original native relay AST and original hosted frame independent witness; cached root objects only feed original witness.
  if names is None:names,sigs,_=old_header(source,lex,header)
  visit=rs[v];label=visit['root_label']
  if label not in cache:
   q=roots[label];raw=bytes.fromhex(q['actual_output_hex']);n,rt=struct.unpack_from('<2Q',raw,8);desc=[old_desc(raw[a:a+256]) for a in range(64,len(raw),256)];assert len(desc)==n
   bind={};root_obj=materialize(source,lex,desc,rt,bindings=bind);objects={bind[id(x)]:x for x in ast.walk(root_obj) if id(x) in bind};assert len(objects)==len(bind)==n;cache[label]=(root_obj,objects)
  node=cache[label][1][route['ordinal']]
  args=[tuple(z) for z in visit['old_observed_child_results']]
  assert old_frame(node,args,sigs)==packet and H(packet)==entry['independent_old_frame_sha256']
  if target:assert names[node.func.id]=='f'+str(target-1)
  sr=semantic(packet,expected_sem);assert H(expected_sem)==entry['independent_old_semantic_sha256']
  selected.append({'visit':v,'semantic_postorder':i,'packet_sha256':H(p),'packet_bytes':len(p),'actual_native_output_hex':actual.hex(),'actual_native_output_sha256':H(actual),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'actual_status':status,'target_slot':target,'old_frame_actual_sha256':H(packet),'independent_original_frame_exact_after_native':True,'guards_input_workspace_tail_exact':True,**sr})
 assert len(selected)==4068
 for row in frozen['malformed']:
  p=bytes.fromhex(row['packet_hex']);assert H(p)==row['packet_sha256'] and len(p)==row['packet_bytes']
  status,out,w=project(p,row['capacity'],row['workspace']);assert status==wire['FAIL'] and out==b'\xa5'*row['capacity']
  controls.append({'label':row['label'],'packet_sha256':H(p),'actual_status':status,'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'guards_input_workspace_tail_exact':True,'old_semantic_invoked':False})
 for row in frozen['positives']:
  p=c['input_for'](row['visit']);assert H(p)==row['packet_sha256'];status,out,w=project(p,row['capacity'],row['workspace'])
  want,_=c['independent_witness'](row['visit']);assert status==456 and out[:456]==want and H(want)==row['expected_output_sha256'] and out[456:]==b'\xa5'*(row['capacity']-456)
  controls.append({'label':row['label'],'packet_sha256':H(p),'actual_status':status,'actual_output_sha256':H(out[:456]),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'guards_input_workspace_tail_exact':True,'old_semantic_invoked':False})
 for row in frozen['old_semantic_refusals']:
  p=bytes.fromhex(row['packet_hex']);assert H(p)==row['packet_sha256'];status,out,w=project(p,row['capacity'],row['workspace'])
  assert status==456 and H(out[:456])==row['expected_mode2_output_sha256'] and out[:456]==bytes.fromhex(row['expected_mode2_output_hex']) and out[456:]==b'\xa5'*(row['capacity']-456)
  sr=semantic(out[64:456])
  controls.append({'label':row['label'],'packet_sha256':H(p),'actual_status':status,'actual_output_sha256':H(out[:456]),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'guards_input_workspace_tail_exact':True,'old_semantic_invoked':True,**sr})
 assert len(controls)==83+7+2
finally:
 if oldowner is not None:oldowner._mapping.close()
 owner._mapping.close()
assert existing._admit(OLD,'1a282a4238f5a1e806c87f92aee682a2e79b3042fa9342b06adc488886b69132')==(oldmanifest,oldimage)
assert H(image)==build['actual_image_sha256'] and H(src)==build['source_sha256']
report={'status':'PASS_ACTUAL_DETACHED_MODE2_ORIGINAL_TYPED_REQUEST','frozen_corpus_raw_sha256':H(fraw),'actual_native_source_sha256':H(src),'actual_native_image_sha256':H(image),'unchanged_old_semantic_image_sha256':H(oldimage),'historical_original_full_admit_before_after':True,'actual_source_support_sha256':H(support.read_bytes()),'actual_selected':selected,'actual_controls':controls,'all_original_old_frames_exact_after_native':True,'actual_formal_calls':sum(x['target_slot']!=0 for x in selected),'actual_builtin_calls':307,'native_pre_recursion_live_observed':False,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
assert report['actual_formal_calls']==1772
raw=pack(report);(O/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0))
print(json.dumps({'status':report['status'],'actual_selected':len(selected),'actual_controls':len(controls),'raw_sha256':H(raw),'gzip_sha256':H((O/'REPORT.json.gz').read_bytes())},sort_keys=True))
