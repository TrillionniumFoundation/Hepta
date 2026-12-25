"""Independent complete actual native chunk ledger and neutral token-to-JSON oracle readback."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,struct,sys
from pathlib import Path
D=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest();ps=[D/'actual312',D/'actual314'];raw=[gzip.decompress((p/'REPORT.json.gz').read_bytes()) for p in ps];assert raw[0]==raw[1] and sha(raw[0])=='1ec986c490892b93afc2c9dc95c828b6df6706624f4b816b047a329e8a9b1f11';data=json.loads(raw[0]);magic=int.from_bytes(b'HIAJSN01','little');total_chunks=0;total_tokens=0;input_bytes=0;out_bytes=0;max_packet=0;max_receipt=0;max_depth=0;max_tokens=0;module=None;module_chunks=0
for record in data['actual_records']:
 stack=[];root=None;finished=False;payloads=[];seq=0
 for chunk in record['native_chunks']:
  p=bytes.fromhex(chunk['packet_hex']);out=bytes.fromhex(chunk['actual_receipt_hex']);m,n,d,t,r,final,s,z=struct.unpack_from('<8Q',p);m2,n2,d2,t2,r2,f2,s2,size=struct.unpack_from('<8Q',out)
  expected_root=0 if root is None else 2 if finished else 1;expected_top=int(bool(stack[-1])) if stack else 0;assert m==m2==magic and z==0 and n==n2 and s==seq and s2==seq+1 and f2==final and [d,t,r,s]==[len(stack),expected_top,expected_root,seq]==chunk['prior_state'];assert len(p)<=65536 and 1<=n<=2048 and len(out)==size+64<=chunk['capacity']<=1048576 and sha(out)==chunk['actual_output_sha256'] and sha(out[64:])==chunk['actual_payload_sha256'] and sha(b'\x6b'*16)==chunk['workspace_sha256'] and chunk['input_and_guards_unchanged'];pos=64
  for j in range(n):
   k,v,a=struct.unpack_from('<3Q',p,pos);pos+=24
   if k==1:
    assert v==a==0 and not finished;node=[]
    if stack:stack[-1].append(node)
    else:assert root is None;root=node
    stack.append(node);max_depth=max(max_depth,len(stack))
   elif k==2:
    assert v==a==0 and stack;stack.pop();finished=not stack
   elif k==3:
    assert stack and a==0 and v<=4096 and pos+v<=len(p);node=p[pos:pos+v].decode('utf-8',errors='strict');pos+=v;stack[-1].append(node)
   elif k==4:
    assert stack and v<=1 and (v==0 or a!=0);stack[-1].append(str(-a if v else a))
   elif k==5:
    assert stack and v==0 and a<=1;stack[-1].append(a)
   else:raise AssertionError('unknown raw native token')
  assert pos==len(p);expected_root=2 if finished else 1;expected_top=int(bool(stack[-1])) if stack else 0;assert [d2,t2,r2,s2]==[len(stack),expected_top,expected_root,seq+1]==chunk['next_state'] and bool(final)==finished;seq+=1;payloads.append(out[64:]);total_chunks+=1;total_tokens+=n;input_bytes+=len(p);out_bytes+=len(out);max_packet=max(max_packet,len(p));max_receipt=max(max_receipt,len(out));max_tokens=max(max_tokens,n)
 assert finished and not stack;actual=b''.join(payloads);expected=json.dumps(root,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii');assert actual==expected and sha(actual)==record['canonical_sha256'] and len(actual)==record['canonical_bytes']
 if record['scope']=='module':assert module is None;module=actual;module_chunks=seq
assert module==gzip.decompress((ps[0]/'canonical-module.json.gz').read_bytes())==gzip.decompress((ps[1]/'canonical-module.json.gz').read_bytes());assert sha(module)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6' and len(module)==3703519;assert total_chunks==data['actual_native_chunks']==5018 and len(data['actual_records'])==1+4218+22 and len(data['actual_raw_refusals'])==46
for x in data['actual_raw_refusals']:assert x['status']==0xfffffffd and x['output_sha256']==sha(b'\xa5'*x['capacity']) and x['work_sha256']==sha(b'\x6b'*x['workspace']) and x['input_and_guards_unchanged']
legacy=[json.loads((p/'legacy-profile.json').read_bytes()) for p in ps];assert [x['actual_legacy_expression_ast_text_differing_events'] for x in legacy]==[0,2630];assert legacy[0]['actual_legacy_totality_module_ast_sha256']!=legacy[1]['actual_legacy_totality_module_ast_sha256'];assert all(x['old_profile_not_retagged'] for x in legacy)
b=(D/'built/first.image.bin').read_bytes();assert b==(D/'built/repeat.image.bin').read_bytes() and sha(b)==data['image_sha256'];build=json.loads((D/'built/BUILD.json').read_bytes());assert build['first_receipt']['produced_sha256']==build['repeat_receipt']['produced_sha256']==sha(b);assert sha((D/'serializer.hepta').read_bytes())==data['source_sha256']==build['source_sha256']
r={'status':'INDEPENDENT_FULL_NATIVE_CANONICAL_TOKEN_STREAM_READBACK_PASS','identical_actual_runtime_raw_report_sha256':sha(raw[0]),'raw_report_bytes':len(raw[0]),'native_chunks':total_chunks,'native_tokens':total_tokens,'native_input_bytes':input_bytes,'native_receipt_bytes':out_bytes,'largest_native_packet_bytes':max_packet,'largest_native_receipt_bytes':max_receipt,'largest_native_packet_tokens':max_tokens,'deepest_observed_json_array_stack':max_depth,'module_chunks':module_chunks,'module_sha256':sha(module),'module_bytes':len(module),'actual_expression_events':4218,'serializer_positive_controls':22,'native_raw_no_write_refusals':46,'independent_raw_token_tree_json_oracle_exact':True,'actual_historical_image_sha256':sha(b),'legacy_314_original_profile_not_retagged':True};out=D/'readback.json';out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True));print('receipt_sha256',sha(out.read_bytes()))
