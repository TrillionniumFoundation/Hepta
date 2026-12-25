"""Actual native ordered structural envelope fragments, untouched original op rows."""
if not __debug__:raise SystemExit('requires active assertions')
import gzip,hashlib,json,struct,sys
from collections import Counter
from pathlib import Path
import frames as q
from controls import positives,negatives
R,IMAGE,SOURCE,OUT=map(lambda p:Path(p).resolve(),sys.argv[6:10]);assert not OUT.exists();OUT.mkdir()
sys.path.insert(0,str(R))
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_cache_native import _invoke
from hepta.hia_program import verify_program
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
image=IMAGE.read_bytes();source=SOURCE.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(source))
parts={};records=[];control=[];refusal=[];actual_fragments=[];counts=Counter()
def part(b):
 h=sha(b)
 if h in parts:assert parts[h]==b.hex()
 else:parts[h]=b.hex()
 return {'sha256':h,'bytes':len(b)}
def exact_parts(p):
 h=struct.unpack_from('<16Q',p);sizes=[128,h[6],h[7],40*h[8],80*h[9],h[10],h[11],h[12]]
 assert sum(sizes)==len(p)
 result=[];offset=0
 for n in sizes:result.append(part(p[offset:offset+n]));offset+=n
 return result
def save_failure(label,p,expected,status,out,w):
 (OUT/'first-unexpected-packet.bin.gz').write_bytes(gzip.compress(p,mtime=0))
 (OUT/'first-unexpected.json').write_text(json.dumps({'label':label,'packet_sha256':sha(p),'expected_hex':expected.hex(),'status':status,'actual_output_hex':out.hex(),'actual_workspace_hex':w.hex()},indent=2,sort_keys=True)+'\n')
def actual(label,p,expected,op=None):
 status,out,w=_invoke(owner,image,p,1024,16)
 if status!=len(expected) or out[:status]!=expected or out[status:]!=b'\xa5'*(1024-status) or w!=b'\x6b'*16:
  save_failure(label,p,expected,status,out,w);raise AssertionError((label,status,len(expected),out[:min(len(expected),80)]))
 raw=out[:status]
 rec={'label':label,'packet_parts':exact_parts(p),'packet_sha256':sha(p),'packet_bytes':len(p),'actual_fragment_hex':raw.hex(),'actual_fragment_sha256':sha(raw),'actual_fragment_bytes':len(raw),'native_return':status,'workspace_sha256':sha(w),'input_and_guards_unchanged':True}
 if op is not None:rec['unchanged_existing_op_rows_part']=part(op)
 return rec,raw
try:
 for i,(label,p,expected,op) in enumerate(q.actual_frames()):
  rec,raw=actual(label,p,expected,op);records.append(rec);counts[struct.unpack_from('<Q',p,8)[0]]+=1
  actual_fragments.append(raw)
  if op is not None:actual_fragments.append(op)
  if (i+1)%1000==0:print('actual native envelope fragments',i+1,flush=True)
 for label,p,expected in positives():
  rec,_=actual(label,p,expected);control.append(rec)
 for label,p,cap,work in negatives(q.actual_frames):
  status,out,w=_invoke(owner,image,p,cap,work)
  if status!=0xfffffffd or out!=b'\xa5'*cap or w!=b'\x6b'*work:
   save_failure(label,p,b'',status,out,w);raise AssertionError((label,status))
  refusal.append({'label':label,'packet_parts':[part(p)],'packet_sha256':sha(p),'cap':cap,'workspace':work,'return':status,'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
finally:owner._mapping.close()
assert len(records)==5584 and len(control)==6 and len(refusal)==37
assembled=b''.join(actual_fragments);assert assembled==q.rawcore and sha(assembled)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
assert verify_program(json.loads(assembled)).sha256=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463'
# Exact bytes actually recomposed from native fragments + untouched original op rows.
(OUT/'ACTUAL-RECOMPOSED-RAW-CORE.json.gz').write_bytes(gzip.compress(assembled,mtime=0))
report={'status':'SCOPED_ACTUAL_NATIVE_ORIGINAL_AUTHOR_ENVELOPE_BYTE_FRAGMENT_PASS','native_source_sha256':sha(source),'native_image_sha256':sha(image),'oracle_raw_sha256':'761029e571d812f239da29673f9bbb965c1d71f8b0d1705d43c09ed217646c22','actual_original_native_fragments':len(records),'frame_modes':dict(sorted(counts.items())),'actual_ordered_raw_core_bytes':len(assembled),'actual_ordered_raw_core_sha256':sha(assembled),'actual_full_core_verifier_sha256':verify_program(json.loads(assembled)).sha256,'original_unchanged_operation_rows':8227,'actual_native_records':records,'actual_positive_controls':control,'actual_raw_transactional_refusals':refusal,'actual_packet_or_untouched_op_parts_hex_by_sha256':parts,'runtime_generated_execution':False,'default_changed':False,'matching_current_cold':False}
b=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(b,mtime=0));summary={k:v for k,v in report.items() if k not in ('actual_native_records','actual_positive_controls','actual_raw_transactional_refusals','actual_packet_or_untouched_op_parts_hex_by_sha256')};summary.update(raw_sha256=sha(b),gzip_sha256=sha((OUT/'REPORT.json.gz').read_bytes()),raw_bytes=len(b),positive_controls=len(control),raw_refusals=len(refusal));(OUT/'summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print((OUT/'summary.json').read_text())
