"""Read-only actual compiler-author postfold transformation byte custody.
Uses the exact existing closed original native precompact Core, liveness, forwarding,
folding and original full verifier. Wrappers only retain exact arguments/results and
canonical intermediate graph references. No semantics, source, default or runtime changes.
"""
from pathlib import Path
import base64,gzip,hashlib,json,sys
from unittest.mock import patch
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave41-immutable-byte-author-joint/source');sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
from hepta import hia_author_liveness_native as live
from hepta import hia_author_forwarding_native as forward
from hepta import hia_author_constant_fold_native as fold
from hepta import hia_agent_assembly as assembly
from tools import generate_hia_selfhost as gen
h=lambda b:hashlib.sha256(b).hexdigest()
norm=lambda x:json.loads(json.dumps(x,sort_keys=True))
raw=gzip.decompress((ROOT/'hia-wave35-independent-native-core-byte-recomposition/ACTUAL-NATIVE-FRAGMENTS-RECOMPOSED-CORE.json.gz').read_bytes());assert h(raw)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
checked=verify_program(raw);assert checked.sha256=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463'
assert h((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb'
oldraw=gzip.decompress((ROOT/'hia-wave37-native-recomposed-core-downstream-proof/REPORT.json.gz').read_bytes());old=json.loads(oldraw);assert old['actual_raw_input_sha256']==h(raw) and old['all_original_selected_downstream_receipts_exact'] is True
m=json.loads((ROOT/'hia-wave17-author-helper-selections/selection-map.json').read_bytes())['selections'];pins={}
for k in ('liveness','forward','fold'):
 p=Path(m[k]['manifest']);assert h(p.read_bytes())==m[k]['manifest_sha256'];pins[k+'_manifest']=p;pins[k+'_manifest_sha256']=m[k]['manifest_sha256']
records={k:[] for k in ('liveness','forward','fold')};objects={};graphs={}
def keep(b):
 assert type(b) is bytes
 d=h(b)
 if d not in objects:objects[d]=b
 else:assert objects[d]==b
 return {'sha256':d,'bytes':len(b)}
def invocation(role,original,frame_index):
 def observe(*args,**kwargs):
  packet=args[frame_index];assert type(packet) is bytes
  result=original(*args,**kwargs);status,out,work=result;assert type(status) is int and type(out) is bytes and type(work) is bytes and 0<status<=len(out)
  records[role].append({'ordinal':len(records[role]),'native_return':status,'frame':keep(packet),'native_result':keep(out[:status]),'full_result_buffer':keep(out),'workspace':keep(work)})
  return result
 return observe
original_forward=forward.forward_authoring_cfg_native
def observed_forward(document,**kwargs):
 # Exact intermediate author liveness graph, independently verified as before.
 before=verify_program(document).canonical_bytes;graphs['after_liveness']=keep(before)
 out,receipt=original_forward(document,**kwargs);graphs['after_forwarding']=keep(verify_program(out).canonical_bytes)
 return out,receipt
sent=[]
def forbid(*args,**kwargs):sent.append('hosted transformation');raise AssertionError(sent[-1])
try:
 with patch.object(live,'_invoke',invocation('liveness',live._invoke,1)),patch.object(forward,'_invoke',invocation('forward',forward._invoke,2)),patch.object(fold,'_invoke',invocation('fold',fold._invoke,2)),patch.object(forward,'forward_authoring_cfg_native',observed_forward),patch.multiple(gen,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
  compact,lr,fr=forward.compact_authoring_cfg_native_forwarding(json.loads(raw),**{k:v for k,v in pins.items() if not k.startswith('fold')})
  folded,cr=fold.fold_authoring_constants_native(compact,manifest=pins['fold_manifest'],manifest_sha256=pins['fold_manifest_sha256'])
 assert sent==[] and norm(lr)==old['actual_liveness_receipt'] and norm(fr)==old['actual_forward_receipt'] and norm(cr)==old['actual_fold_receipt']
 groups={'liveness':list(lr),'forward':fr['functions'],'fold':cr['blocks']}
 for role,rows in groups.items():
  assert len(rows)==len(records[role])
  for r,o in zip(rows,records[role],strict=True):
   assert r['frame_sha256']==o['frame']['sha256'] and r['result_sha256']==o['native_result']['sha256'] and r['workspace_sha256']==o['workspace']['sha256']
   o['function']=r['function']
   if 'block' in r:o['block']=r['block']
   o['original_receipt_native_return']=r.get('native_return',o['native_return'])
 graphs['input_verified']=keep(checked.canonical_bytes);graphs['after_fold']=keep(verify_program(folded).canonical_bytes)
 final=verify_program(folded);assert final.sha256=='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
 text=assembly.render_assembly(folded).encode();assert h(text)=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
 assert len(records['liveness'])==126 and len(records['forward'])==126 and len(records['fold'])==1520
 # Actual stored byte objects only, independently pinned by exact prior actual per-call receipt digests.
 obj={k:{'bytes':len(v),'base64':base64.b64encode(v).decode('ascii')} for k,v in objects.items()}
 capture={'schema':'hepta.hia.closed-original-author-native-transform-byte-capture.v1','records':records,'graphs':graphs,'actual_byte_objects':obj}
 b=json.dumps(capture,sort_keys=True,separators=(',',':')).encode();(W/'ACTUAL-CAPTURE.json.gz').write_bytes(gzip.compress(b,compresslevel=6,mtime=0))
 report={'status':'ACTUAL_NATIVE_LIVENESS_FORWARD_FOLD_BYTE_CUSTODY_EXACT','source_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','source_support_sha256':'dfe477303f0021393d5593e73414b2bc0f0b7652d3490b65738fff1c643ab4bb','prior_actual_pr':2229,'prior_actual_report_raw_sha256':h(oldraw),'actual_original_receipts_exact':True,'actual_liveness_functions':len(records['liveness']),'actual_forwarding_functions':len(records['forward']),'actual_fold_blocks':len(records['fold']),'actual_unique_byte_objects':len(objects),'unique_byte_payload_total':sum(map(len,objects.values())),'actual_capture_raw_bytes':len(b),'actual_capture_raw_sha256':h(b),'actual_capture_gzip_sha256':h((W/'ACTUAL-CAPTURE.json.gz').read_bytes()),'actual_intermediate_graphs':graphs,'actual_final_core_sha256':final.sha256,'actual_final_assembly_sha256':h(text),'hosted_optimizer_fallback_calls':sent,'native_graph_materialization_removed':False,'runtime_execution':False,'current_cold_admission':False,'default_changed':False}
 (W/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True))
except BaseException:
 # Retain any partial actual native observations, never pretend they were accepted.
 (W/'PARTIAL-OBSERVATIONS.json.gz').write_bytes(gzip.compress(json.dumps({'records':records,'objects':{k:base64.b64encode(v).decode('ascii') for k,v in objects.items()},'graphs':graphs},sort_keys=True,separators=(',',':')).encode(),compresslevel=6,mtime=0))
 raise
