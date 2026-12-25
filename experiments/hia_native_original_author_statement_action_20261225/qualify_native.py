"""Actual original-only HIA statement action classifier, independent observed oracle."""
if not __debug__:raise SystemExit('requires active assertions')
import gzip,hashlib,json,struct,sys
from pathlib import Path
import qualify_frames as q
from schema import receipt,frame
from controls import positives,negatives
R,IMAGE,HSOURCE,OUT=map(lambda p:Path(p).resolve(),sys.argv[6:10]);assert not OUT.exists();OUT.mkdir()
sys.path.insert(0,str(R))
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_cache_native import _invoke
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
image=IMAGE.read_bytes();src=HSOURCE.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(src))
from collections import Counter
records=[];controls=[];refusals=[];parts={};counts=Counter();queries=0
def exact_part(b):
 h=sha(b)
 if h in parts:assert parts[h]==b.hex()
 else:parts[h]=b.hex()
 return {'sha256':h,'bytes':len(b)}
def invoke(label,p,cap=145,work=16):
 status,out,w=_invoke(owner,image,p,cap,work)
 if status!=128 or out[128:]!=b'\xa5'*(cap-128) or w!=b'\x6b'*work:
  (OUT/'first-unexpected-packet.bin.gz').write_bytes(gzip.compress(p,mtime=0));(OUT/'first-unexpected.json').write_text(json.dumps({'label':label,'status':status,'packet_sha256':sha(p),'output_sha256':sha(out),'output_hex':out.hex(),'workspace_hex':w.hex(),'cap':cap,'workspace':work},sort_keys=True,indent=2)+'\n')
  raise AssertionError((label,status))
 return out[:128]
def native_event(label,p,a,qs,structure=None):
 raw=invoke(label,p);v=receipt(raw)
 if v['action']!=a or v['queries']!=qs:
  (OUT/'first-unexpected-packet.bin.gz').write_bytes(gzip.compress(p,mtime=0));(OUT/'first-unexpected.json').write_text(json.dumps({'label':label,'expected_action':a,'expected_queries':qs,'actual':v,'actual_raw_hex':raw.hex(),'packet_sha256':sha(p)},sort_keys=True,indent=2)+'\n')
  raise AssertionError((label,v,a,qs))
 h=struct.unpack_from('<16Q',p);assert v['statement']==h[3]
 # Validate raw receipt references independently against native statement graph.
 if structure is not None:
  sr=structure[3];rows=[None]+[struct.unpack_from('<16Q',sr,128*i) for i in range(len(sr)//128)]
  current=v['statement'];k=rows[current][0]
  arm=next((i for i in range(1,len(rows)) if rows[i][0]!=6 and rows[i][7:9]==(current,1)),0)
  els=next((i for i in range(1,len(rows)) if rows[i][0]!=6 and rows[i][7:9]==(current,2)),0)
  if a=='ASSIGN':assert v['target_token']==rows[current][5]
  elif a=='IF_ASSIGN_SELECT':assert v['arm']==arm and v['other']==els and v['target_token']==rows[arm][5]
  elif a=='IF_RETURN_SELECT':
   fallback=els or next(i for i in range(current+1,len(rows)) if rows[i][0]!=6 and rows[i][7:9]==rows[current][7:9])
   assert v['arm']==arm and v['other']==fallback
  elif a=='IF_GUARD_HELPER':
   assert v['arm']==arm and v['other']==0
   rec=q.graphs[label.split(':')[1]][arm];g=bytes.fromhex(rec['actual_output_hex']);root=struct.unpack_from('<Q',g,16)[0];row=struct.unpack_from('<32Q',g,64+256*(root-1));assert v['guard_children']==list(row[7:9])
  else:assert not v['arm'] and not v['other'] and not v['target_token'] and v['guard_children']==[0,0]
  # All input bytes actually passed retained as exact ordered byte parts.
  start=128;refs=[exact_part(p[:start])]
  for b in structure:
   assert p[start:start+len(b)]==b;refs.append(exact_part(p[start:start+len(b)]));start+=len(b)
  refs.append(exact_part(p[start:]));assert sum(x['bytes'] for x in refs)==len(p)
 else:refs=[exact_part(p)]
 return {'label':label,'packet_parts':refs,'packet_sha256':sha(p),'packet_bytes':len(p),'actual_output_hex':raw.hex(),'actual_output_sha256':sha(raw),'actual':v,'workspace_sha256':sha(b'\x6b'*16),'input_and_guards_unchanged':True}
try:
 for i,p in q.original_packets():
  v=q.r['actual_visits'][i];a,qs=q.independent(p);expected=[(q.r['actual_global_totality_queries'][j]['node'],q.r['actual_global_totality_queries'][j]['expression_total']) for j in v['classifier_queries']]
  assert a==v['action'] and qs==expected;f=v['function'];x=native_event('original:'+f+':'+str(i),p,a,qs,q.structs[f]);records.append(x);counts[a]+=1;queries+=len(qs)
  if (i+1)%250==0:print('original',i+1,flush=True)
 for i,p in q.while_packets():
  v=q.r['actual_visits'][i];a,qs=q.independent(p);assert a=='WHILE_BACKEDGE' and not qs;records.append(native_event('resume:'+v['function']+':'+str(i),p,a,qs,q.structs[v['function']]))
 for label,p,a,qs in positives(q):
  assert q.independent(p)==(a,qs);controls.append(native_event(label,p,a,qs))
 for label,p,cap,work in negatives(q):
  status,out,w=_invoke(owner,image,p,cap,work)
  if status!=0xfffffffd or out!=b'\xa5'*cap or w!=b'\x6b'*work:
   (OUT/'first-unexpected-packet.bin.gz').write_bytes(gzip.compress(p,mtime=0));(OUT/'first-unexpected.json').write_text(json.dumps({'label':label,'status':status,'packet_sha256':sha(p),'output_sha256':sha(out),'workspace_sha256':sha(w)},sort_keys=True,indent=2)+'\n');raise AssertionError((label,status))
  refusals.append({'label':label,'packet_parts':[exact_part(p)],'packet_sha256':sha(p),'cap':cap,'workspace':work,'return':status,'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
finally:owner._mapping.close()
assert len(records)==2768 and queries==70 and counts==q.r['action_counts']
report={'status':'SCOPED_ACTUAL_NATIVE_ORIGINAL_AUTHOR_STATEMENT_ACTION_CLASSIFIER_PASS','source_sha256':sha(src),'image_sha256':sha(image),'oracle_raw_sha256':'f5e642d4982098a4ff56c89637ee2614f944a8b8ee7e6e607627094a5f0df514','actual_original_visits':2700,'actual_original_while_continuations':68,'actual_original_direct_classifier_queries':queries,'actual_original_global_queries_not_reassigned':332,'actual_nonclassifier_queries_untouched':262,'action_counts':dict(sorted(counts.items())),'actual_records':records,'actual_positive_controls':controls,'actual_raw_refusals':refusals,'actual_packet_parts_hex_by_sha256':parts,'runtime_branch_execution':False,'default_changed':False,'matching_current_cold':False}
raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'summary.json').write_text(json.dumps({'status':report['status'],'raw_sha256':sha(raw),'gzip_sha256':sha((OUT/'REPORT.json.gz').read_bytes()),'raw_bytes':len(raw),'native_image_sha256':sha(image),'action_counts':report['action_counts'],'original_visits':2700,'original_while_continuations':68,'original_direct_queries':queries,'positive_controls':len(controls),'raw_refusals':len(refusals)},sort_keys=True,indent=2)+'\n');print((OUT/'summary.json').read_text(),flush=True)
