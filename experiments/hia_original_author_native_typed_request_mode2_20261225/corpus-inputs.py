"""Read only frozen actual input custody and separate witness functions."""
from pathlib import Path
import json,gzip,hashlib,struct,runpy,collections
D=Path(__file__).resolve().parent;W=D.parent/'hia-wave64-native-expression-routing-plan';M=W/'actual-statement-pin-corrected-second';T=D.parent/'hia-wave65-native-signature-table-plan/actual-first'
H=lambda b:hashlib.sha256(b).hexdigest();pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def load(p,d=None):
 b=gzip.decompress(p.read_bytes());assert d is None or H(b)==d;return json.loads(b)
wire=runpy.run_path(str(D/'wire-proposed.py'))
def raw(p,d):
 b=gzip.decompress(p.read_bytes());assert H(b)==d;return b
src=raw(M/'FRESH-SOURCE.bin.gz','42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71')
table=(T/'ACTUAL-TABLE.bin').read_bytes();assert H(table)=='9e3c3b29dbd6182d437b4dd85f337908bbbc97d716b0a08103ba661ffdaa8065'
vis=load(W/'FROZEN-EXISTING-VISITS.json.gz','c1901efeed05c93f8a4065ae7ca70c644dd908f67465932581fe659f323ff135')
roots={r['label']:r for r in load(M/'FRESH-PARSER.json.gz','d47d9148ee1aa2f39f7f59d0f1dcb0458e6e43e5b3e5f9365ae4e88eff6de954')}
routes={r['visit']:r for r in load(M/'REPORT.json.gz','8877cffbf521beac0b2e8a91c5f793144609959d26907e86b3ff6447d6d042a1')['actual_visits']}
witness={r['visit']:r for r in load(T/'REPORT.json.gz','03a0d29808bd777e3dba28d696020a25739e091b1a626866297753feb4fe4aee')['actual_call_witnesses']}
rs=vis['original_visit_order'];sequence=vis['old_selected_native_plan_visit_order']
def input_for(v):
 x=rs[v];assert x['visit']==v
 root=roots[x['root_label']];r=routes[v]
 request=bytes.fromhex(root['actual_request_hex']);result=bytes.fromhex(root['actual_output_hex']);route=bytes.fromhex(r['actual_output_hex'])
 assert H(request)==x['actual_parser_request_sha256']==root['packet_sha256'] and H(result)==x['actual_parser_result_sha256']==root['actual_output_sha256'] and H(route)==r['actual_output_sha256']
 children=[]
 for c,typed in zip(x['old_observed_direct_child_visit_ids'],x['old_observed_child_results'],strict=True):
  ch=rs[c];assert ch['visit']==c and ch['old_observed_result']==typed and ch['parent']==v and ch['root_label']==x['root_label']
  children.append([ch['descriptor_ordinal'],*typed])
 return wire['frame'](r['slot'],r['statement'],r['ordinal'],request,result,src,route,table,children)
def independent_witness(v):
 x=rs[v];r=routes[v]
 frame=bytes.fromhex(x['old_actual_input_frame_hex']);semantic=bytes.fromhex(x['old_actual_semantic_receipt_hex'])
 assert H(frame)==x['old_actual_HIAEXP01_frame_sha256'] and H(semantic)==x['old_actual_HIAEXP01_receipt_sha256'] and len(frame)==392 and len(semantic)==184
 target=witness[v]['native_table_slot'] if x['kind']==6 else 0
 if x['kind']==6:assert witness[v]['old_actual_frame_sha256']==H(frame)
 expected=struct.pack('<8Q',wire['MAGIC'],1,r['slot'],r['statement'],r['ordinal'],target,392,0)+frame
 return expected,semantic
