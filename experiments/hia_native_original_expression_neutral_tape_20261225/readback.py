"""Offline byte readback; no native import/mapping or repeated runs."""
import gzip,hashlib,json,struct,sys,pathlib,collections
p=pathlib.Path(sys.argv[1])
sha=lambda b:hashlib.sha256(b).hexdigest()
def artifact(name):
 b=(p/'actual-first'/name).read_bytes();raw=gzip.decompress(b);return json.loads(raw),{'gzip_sha256':sha(b),'gzip_bytes':len(b),'raw_sha256':sha(raw),'raw_bytes':len(raw)}
r,ri=artifact('REPORT.json.gz');f,fi=artifact('FROZEN-CORPUS.json.gz')
assert ri['raw_sha256']=='7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9' and fi['raw_sha256']==r['frozen_corpus_raw_sha256']
assert r['status']=='PASS_ACTUAL_NATIVE_CLOSED_ORIGINAL_EXPRESSION_NEUTRAL_TAPE'
rows=r['actual_rows'];assert len(rows)==len(f['corpus'])==2782 and sum(x['actual_native_nodes'] for x in rows)==15575
total=0;token_total=0;max_tape=0;max_depth=0;serializer_chunks=0
for i,(x,(label,framehash)) in enumerate(zip(rows,f['corpus'],strict=True)):
 assert x['ordinal']==i and (x['label'],x['actual_tape_frame_sha256'])==(label,framehash) and x['guards_input_workspace_tail_exact'] is True
 b=bytes.fromhex(x['actual_tape_hex']);assert len(b)==x['actual_tape_bytes']==x['status'] and sha(b)==x['actual_tape_sha256']
 assert sha(b+b'\xa5'*(x['output_capacity']-len(b)))==x['actual_full_output_sha256'] and sha(b'\x6b'*x['workspace_capacity'])==x['actual_workspace_sha256']
 magic,version,n,rt,count,size,z,z1=struct.unpack_from('<8Q',b);assert magic==int.from_bytes(b'HIAEXT01','little') and version==1 and n==x['actual_native_nodes'] and 1<=rt<=n and count==x['actual_token_count'] and size==len(b)-64 and z==z1==0
 cursor=64;depth=0
 for j in range(count):
  tag,a,val=struct.unpack_from('<3Q',b,cursor);cursor+=24
  if tag==1:assert a==val==0;depth+=1;assert depth<=512
  elif tag==2:assert a==val==0 and depth>0;depth-=1
  elif tag==3:assert a<=4096 and val==0;cursor+=a
  elif tag==4:assert a in (0,1) and (a==0 or val!=0)
  elif tag==5:assert a==0 and val in (0,1)
  else:raise AssertionError(tag)
  assert cursor<=len(b) and (depth or j==count-1);max_depth=max(max_depth,depth)
 assert cursor==len(b) and depth==0 and x['independent_old_neutral_tape_exact'] is True
 total+=size;token_total+=count;max_tape=max(max_tape,len(b));serializer_chunks+=len(x['actual_serializer_chunks'])
negative=r['actual_refusal_controls'];assert len(negative)==len(f['controls'])==40
for x,c in zip(negative,f['controls'],strict=True):
 assert (x['label'],x['packet_sha256'])==(c['label'],c['packet_sha256']) and sha(bytes.fromhex(c['packet_hex']))==x['packet_sha256']
 assert x['status']==0xfffffffd and x['guards_input_workspace_tail_exact'] is True
 assert sha(b'\xa5'*x['output_capacity'])==x['actual_full_output_sha256'] and sha(b'\x6b'*x['workspace_capacity'])==x['actual_workspace_sha256']
positive=r['actual_positive_capacity_controls'];assert len(positive)==2
first=bytes.fromhex(rows[0]['actual_tape_hex'])
for x,c in zip(positive,f['positive_first_exact_and_plus_one_cap'],strict=True):
 assert x['status']==len(first) and x['output_capacity']==c and x['guards_input_workspace_tail_exact'] is True
 assert sha(first+b'\xa5'*(c-len(first)))==x['actual_full_output_sha256'] and sha(b'\x6b'*x['workspace_capacity'])==x['actual_workspace_sha256']
built=json.loads((p/'built/BUILD.json').read_bytes());images=[(p/'built'/k).read_bytes() for k in ('first.image.bin','repeat.image.bin')];assert images[0]==images[1] and sha(images[0])==built['actual_image_sha256']==r['native_image_sha256'] and sha((p/'expression-tape.hepta').read_bytes())==r['native_source_sha256']
out={'status':'PASS_INDEPENDENT_ACTUAL_CLOSED_EXPRESSION_TAPE_READBACK','report':ri,'frozen_corpus':fi,'native_source_sha256':r['native_source_sha256'],'native_image_sha256':r['native_image_sha256'],'actual_native_tape_payload_bytes':total,'actual_native_tape_records':token_total,'max_native_tape_bytes':max_tape,'max_actual_token_marker_depth':max_depth,'actual_unchanged_serializer_chunks':serializer_chunks,'actual_original_expressions':len(rows),'actual_native_nodes':15575,'actual_refusal_controls':40,'actual_positive_controls':2,'all_native_tape_and_refusal_full_buffer_hashes_reconstructed':True,'two_actual_historical_images_equal':True,'no_current_cold_or_runtime_default_claim':True}
print(json.dumps(out,sort_keys=True,indent=2))
