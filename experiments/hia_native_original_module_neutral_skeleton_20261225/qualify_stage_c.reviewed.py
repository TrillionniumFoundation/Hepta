"""Future explicit closed original HIACTP01 proof. DO NOT execute without reviewed actual bindings.
All old descriptors fresh-selected; prior canonical and tape digests only detached comparison.
"""
if not __debug__:raise SystemExit('active original qualification assertions required before any mapping')
from pathlib import Path
from contextlib import ExitStack
import argparse,gzip,hashlib,json,struct,sys
SHA=lambda b:hashlib.sha256(b).hexdigest()
P=lambda v:Path(v).resolve()
CAP=1048576;MAGIC=int.from_bytes(b'HIACTP01','little');EXT=int.from_bytes(b'HIAEXT01','little');FAIL=0xfffffffd
S='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'; L='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'; H='58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b'
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96';COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
ROOT_SRC='e327678a36e6a8bf92a974714b971d0e5feb974b9f6d352771d735edf4fe11dd'; ROOT_IMAGE='f6ff725d76aae458ecbd62ee7f4e5890d8b3fa276f7fb37c58e368600cfc5989'
W=Path(__file__).resolve().parent
def u(b,p):return struct.unpack_from('<Q',b,p)[0]
def put(b,p,v):
 x=bytearray(b);struct.pack_into('<Q',x,p,v);return bytes(x)
def packet(slot,header,stmt=b'',lex_base=0,lex=b'',source=b''):
 assert len(header)==48448 and (slot==0 or 1<=slot<=126)
 assert len(lex)%32==0 and len(lex)//32<=2304
 return struct.pack('<16Q',MAGIC,1,int(slot!=0),slot,len(header),len(stmt),lex_base,len(lex)//32,len(lex),len(source),*([0]*6))+header+stmt+lex+source
def root_packet(request,result,source):
 n=u(request,8);start=u(request,72)&0xffffffff;end=u(request,64+32*(n-1)+8)>>32
 assert 0<=start<end<=len(source)
 return struct.pack('<8Q',EXT,1,len(request),len(result),start,end-start,0,0)+request+result+source[start:end]
def decode_records(raw,role,slot):
 assert len(raw)>=64
 magic,ver,r,k,count,n,splices,z=struct.unpack_from('<8Q',raw)
 assert (magic,ver,r,k,z)==(MAGIC,1,role,slot,0) and n==len(raw)-64 and 0<count<=n//24
 rows=[];p=64;ns=0;depth=0
 for _ in range(count):
  assert p+24<=len(raw);tag,a,b=struct.unpack_from('<3Q',raw,p)
  if tag in (1,2):
   assert a==b==0;depth+=1 if tag==1 else -1;assert 0<=depth<=512 and (depth!=0 or len(rows)==count-1)
  elif tag==3:assert a<=4096 and b==0
  elif tag==4:assert a in (0,1) and (a==0 or b!=0)
  elif tag==5:assert a==0 and b in (0,1)
  elif tag==6:assert role==1 and a==slot and 1<=b<=512;ns+=1
  elif tag==7:assert role==0 and 1<=a<=126 and b==0;ns+=1
  else:raise ValueError('unexpected native topology record')
  extent=24+(a if tag==3 else 0);assert p+extent<=len(raw);rows.append((tag,a,b,raw[p:p+extent]));p+=extent
 assert p==len(raw) and ns==splices and depth==0
 return rows
def relay_skeletons(module_raw,functions,roots):
 # Pure geometry and live object-address relay only. Every refusal precedes
 # caller serializer access. No AST field/tag selection, no fallback.
 mrows=decode_records(module_raw,0,0);seenf=set();seenr=set();tokens=[]
 assert set(functions)==set(range(1,127))
 for tag,slot,b,literal in mrows:
  if tag!=7:tokens.append(literal);continue
  assert slot not in seenf and slot in functions;seenf.add(slot)
  for t,k,r,leaf in decode_records(functions[slot],1,slot):
   if t!=6:tokens.append(leaf);continue
   assert (k,r)in roots and (k,r)not in seenr;seenr.add((k,r));tokens.extend(roots[k,r][0])
 assert seenf==set(functions) and seenr==set(roots)
 return tokens
def detached_output_controls(module_raw,functions,roots,fn_packets):
 # Freeze actual malformed native-output records. The pure relay is the only
 # callable below: no serializer, old AST, native entry or fallback.
 def locate(raw,role,slot,tag):
  p=64
  for t,a,b,x in decode_records(raw,role,slot):
   if t==tag:yield p,a,b
   p+=len(x)
 mslot=list(locate(module_raw,0,0,7));assert len(mslot)==126
 mp,ma,_=mslot[0];mp2,ma2,_=mslot[1]
 first=next(k for k,f in functions.items()if list(locate(f,1,k,6)))
 fr=functions[first];fs=list(locate(fr,1,first,6));p,k,r=fs[0];p2,k2,r2=fs[1]
 er=128+48448+64
 else_slot,else_row=next((k,i)for k,pkt in fn_packets.items()for i in range(1,u(pkt,128+48448+8)+1)if u(pkt,er+128*(i-1))==6)
 ef=functions[else_slot];es=list(locate(ef,1,else_slot,6))[0][0]
 cases=[]
 def add(label,raw=module_raw,changes=None):
  fs0=dict(functions);fs0.update(changes or {});cases.append((label,raw,fs0))
 add('module-duplicate-slot',put(module_raw,mp2+8,ma))
 add('module-wrong-slot-zero',put(module_raw,mp+8,0));add('module-wrong-slot-127',put(module_raw,mp+8,127))
 add('module-missing-slot',put(put(put(module_raw,mp,4),mp+8,0),48,125))
 add('module-role-mismatch',put(module_raw,16,1));add('module-header-count',put(module_raw,32,0));add('module-header-tail',module_raw+b'\0')
 add('module-malformed-literal-tag',put(module_raw,64,9));add('module-marker-nonzero',put(module_raw,72,1))
 add('function-duplicate-root',changes={first:put(fr,p2+16,r)})
 add('function-wrong-slot',changes={first:put(fr,p+8,127)})
 add('function-missing-root',changes={first:put(put(put(fr,p,4),p+8,0),48,u(fr,48)-1)})
 add('function-else-row-root',changes={else_slot:put(ef,es+16,else_row)})
 add('function-root-ordinal-zero',changes={first:put(fr,p+16,0)})
 missing=dict(functions);missing.pop(first);cases.append(('missing-function-artifact',module_raw,missing))
 add('function-tape-truncated',changes={first:fr[:-1]});add('function-tape-tail',changes={first:fr+b'\0'})
 add('function-native-role-mismatch',changes={first:put(fr,16,0)});add('function-record-unknown-tag',changes={first:put(fr,p,8)})
 add('function-record-marker-unbalanced',changes={first:put(fr,64,2)})
 add('function-record-splice-count',changes={first:put(fr,48,u(fr,48)+1)})
 results=[]
 for label,m,fs0 in cases:
  try:relay_skeletons(m,fs0,roots)
  except (AssertionError,ValueError,struct.error) as e:
   changes={str(k):v.hex()for k,v in fs0.items()if v!=functions[k]}
   results.append(dict(label=label,status='REFUSED_BEFORE_SERIALIZER',module_override_hex=m.hex()if m!=module_raw else None,function_overrides=changes,missing_slots=sorted(set(functions)-set(fs0)),exception_type=type(e).__name__))
  else:raise AssertionError(('malformed output reference admitted',label))
 return results
def root_value(raw,nn,rt):
 magic,v,n,r,cnt,nbytes,z,z1=struct.unpack_from('<8Q',raw)
 assert (magic,v,n,r,z,z1)==(EXT,1,nn,rt,0,0) and nbytes==len(raw)-64
 out=[];p=64
 for _ in range(cnt):
  assert p+24<=len(raw);tag,a,b=struct.unpack_from('<3Q',raw,p)
  assert tag in (1,2,3,4,5);size=24+(a if tag==3 else 0);assert p+size<=len(raw);out.append(raw[p:p+size]);p+=size
 assert p==len(raw);schema=b'hepta.hia.author-ast-canonical.v1'
 assert out[0]==struct.pack('<3Q',1,0,0) and out[1]==struct.pack('<3Q',3,len(schema),0)+schema and out[-1]==struct.pack('<3Q',2,0,0)
 return tuple(out[2:-1])
def controls(module,fn_packets,prior):
 # Exact mutations frozen before first new topology entry. Source/manifest
 # custody negatives are separate in later live package qualifier.
 f=fn_packets[1];r=128+48448; row=r+64; n=u(f,r+8)
 z=fn_packets[max(prior,key=lambda k:prior[k]['predicted_output_bytes'])]
 # Derive row of an original If+Else, only to define a detached negative.
 ecase=next((p,i)for p in fn_packets.values() for i in range(1,u(p,r+8)+1)if u(p,row+128*(i-1))==6)
 ep,ei=ecase;er=row+128*(ei-1);at=u(ep,er+80)
 v=[]
 def add(name,p,cap=CAP,w=16):v.append((name,p,cap,w))
 for name,off,val in [('module-magic',0,0),('module-version',8,2),('module-role',16,2),('module-slot',24,1),('module-header-length',32,0),('module-stmt-extent',40,1),('module-lex-base',48,1),('module-lex-count',56,1),('module-source-extent',72,1),('module-reserved',80,1),('module-native-magic',128,0),('module-native-count',136,125),('module-native-source',144,0),('module-native-token-count',152,0),('module-native-stride',160,383),('module-native-reserved',168,1),('module-first-row-order',192,32495),('module-first-param-count',192+64,17),('module-first-reserved',192+104,1)]:add(name,put(module,off,val))
 add('module-short',module[:-1]);add('module-tail',module+b'\0')
 for name,off,val in [('function-slot-zero',24,0),('function-slot-large',24,127),('function-stmt-size',40,0),('function-lex-base',48,u(f,48)+1),('function-lex-count',56,2305),('function-lex-extent',64,0),('function-source-extent',72,109673),('function-native-stmt-magic',r,0),('function-native-stmt-count-zero',r+8,0),('function-native-stmt-count-large',r+8,513),('function-native-stmt-token-count',r+16,2049),('function-native-stmt-base',r+24,0),('function-native-stmt-stride',r+32,127),('function-native-stmt-reserved',r+40,1),('statement-kind-zero',row,0),('statement-kind-large',row,7),('statement-start-outside',row+8,0),('statement-end-outside',row+16,32495),('statement-expression-outside',row+24,0),('statement-target-outside',row+40,0),('statement-newline-wrong',row+48,0),('statement-parent-self',row+56,1),('statement-top-branch-wrong',row+64,1),('statement-top-depth-wrong',row+72,1),('statement-else-owner-on-regular',row+80,1),('statement-source-start-wrong',row+88,0),('statement-start-position-wrong',row+104,0),('statement-end-position-wrong',row+112,0),('statement-reserved',row+120,1)]:add(name,put(f,off,val))
 add('function-truncated',f[:-1]);add('function-tail',f+b'\0')
 add('else-owner-zero',put(ep,er+80,0));add('else-owner-forward',put(ep,er+80,ei));add('else-expression-nonzero',put(ep,er+24,1));add('else-incorrect-parent',put(ep,er+56,ei));add('else-incorrect-depth',put(ep,er+72,u(ep,er+72)+1))
 # Explicit bound controls use detached expected extent only, never selection.
 add('module-cap-short',module,3801);add('module-workspace-short',module,CAP,15)
 cap=prior[u(z,24)]['predicted_output_bytes'];add('largest-function-cap-short',z,cap-1);add('largest-function-workspace-short',z,CAP,15)
 assert len({x[0]for x in v})==len(v)
 return v,[(module,3802),(module,3803),(z,cap),(z,cap+1)]
def capture():
 a=argparse.ArgumentParser();a.add_argument('--approved-prereg',required=True);a.add_argument('--output',required=True);a=a.parse_args()
 # Source-only donor is deliberately refusal-by-absence. Future root-reviewed
 # actual bindings must name exact source/build image and historical provenance.
 declared=P(a.approved_prereg);assert declared.name=='APPROVED-ACTUAL-PREREG.json'
 approval=json.loads(declared.read_bytes());assert approval['status']=='EXACT_REVIEWED_STAGE_C_ACTUAL_NOT_STARTED' and approval['historical_B3_sha256']==B3 and approval['historical_cold_sha256']==COLD and approval['matching_current_cold'] is False
 assert SHA((W/'topology.source.dsl').read_bytes())==approval['dsl_sha256'] and SHA(Path(__file__).read_bytes())==approval['runner_sha256']
 source_root=P(approval['source_root']);assert SHA((source_root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==approval['source_support_sha256']
 expected=P(approval['detached_expected_skeletons']);assert SHA(expected.read_bytes())==approval['detached_expected_skeletons_sha256'];ref=json.loads(expected.read_bytes());assert ref['native_execution'] is False
 prior={x['slot']:x for x in ref['functions']}
 source_native=P(approval['actual_native_source']);image=P(approval['actual_native_image']).read_bytes();assert SHA(source_native.read_bytes())==approval['actual_native_source_sha256'] and SHA(image)==approval['actual_native_image_sha256']
 build=P(approval['actual_two_build_receipt']);build_raw=build.read_bytes();assert SHA(build_raw)==approval['actual_two_build_receipt_sha256']
 receipt=json.loads(build_raw)
 assert receipt['status']=='PASS_TWO_ORIGINAL_HISTORICAL_B3_DEVELOPMENT_BUILDS' and receipt['actual_matching_historical_admission'] is True and receipt['historical_source_manifest_members']==5418 and receipt['historical_2017_head']=='ce21ea3563628dc4388d56e6217e59b0d09ebbd9'
 assert receipt['historical_B3_sha256']==B3 and receipt['historical_cold_sha256']==COLD and receipt['source_sha256']==approval['actual_native_source_sha256']==SHA(source_native.read_bytes()) and receipt['actual_image_sha256']==approval['actual_native_image_sha256']==SHA(image) and receipt['actual_image_bytes']==len(image)
 assert receipt['matching_current_cold'] is False and receipt['development_only'] is True and receipt['new_source_absent_historical_cold'] is True
 assert image==(build.parent/'first.image.bin').read_bytes()==(build.parent/'repeat.image.bin').read_bytes()
 for key in ('first_receipt','repeat_receipt'):
  b=receipt[key]
  assert b['image_sha256']==B3 and b['source_sha256']==b['input_sha256']==receipt['source_sha256'] and b['produced_sha256']==receipt['actual_image_sha256'] and b['produced_bytes']==len(image)
  assert b['status']=='returned' and b['abi_status']==0 and b['source_unchanged'] is True and b['forbidden_compiler_modules_loaded']==[]

 root_source=P(approval['historical_root_native_source']);root_image=P(approval['historical_root_native_image']).read_bytes();assert SHA(root_source.read_bytes())==ROOT_SRC and SHA(root_image)==ROOT_IMAGE
 sys.path.insert(0,str(source_root))
 from hepta.hia_original_author_source_native import _Native,_parse_source
 from hepta.hia_author_cache_native import _invoke
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 from hepta import hia_original_author_expression_frame as ex,hia_original_author_statement_frame as st,hia_original_author_serializer_frame as sw
 from tools import generate_hia_selfhost as gen
 src=gen.source_program(byte_word_io=False).encode('ascii');assert SHA(src)==S and len(src)==109674
 selections=json.loads(P(approval['original_selection_map']).read_bytes());assert SHA(P(approval['original_selection_map']).read_bytes())==approval['original_selection_map_sha256']
 out=P(a.output);assert not out.exists();out.mkdir()
 caprows=[];old_replay={};roots={};fn_packets={};header_rows=[];proof=[]
 def run(owner,im,p,cap=CAP,w=16,positive=True):
  status,o,work=_invoke(owner,im,p,cap,w)
  if positive:assert 64<=status<=cap and o[status:]==b'\xa5'*(cap-status)
  else:assert status==FAIL and o==b'\xa5'*cap
  assert work==b'\x6b'*w
  return o[:status]if positive else b'',dict(status=status,input_sha256=SHA(p),full_output_sha256=SHA(o),workspace_sha256=SHA(work),cap=cap,workspace=w,input_guards_tail_exact=True)
 def serialize(native,tokens):
  state=sw.State();pieces=[];receipts=[]
  for rows,final in sw.chunks(tokens):
   p=sw.frame(state,rows,final);raw=native.call(p,min(sw.MAX_OUTPUT,sw.HEADER+6*len(p)+24));ns,payload=sw.decode(raw,state,len(rows),final);pieces.append(payload);receipts.append(dict(prior_state=[state.depth,state.top,state.root,state.sequence],packet_sha256=SHA(p),actual_receipt_sha256=SHA(raw),actual_payload_sha256=SHA(payload),next_state=[ns.depth,ns.top,ns.root,ns.sequence]));state=ns
  assert state.root==2 and state.depth==state.top==0
  return b''.join(pieces),receipts
 with ExitStack()as stack:
  native={k:stack.enter_context(_Native(k,selections[k]['manifest'],selections[k]['manifest_sha256']))for k in ('lexer','header','statement','parser','serializer')}
  # Historical fixed image loading for explicit closed compiler-author test only.
  root=NativeHiaJsonImage(root_image,ROOT_IMAGE);stack.callback(root._mapping.close);root._bind_manifest_source(ROOT_SRC)
  lex=native['lexer'].call(src,CAP);header=native['header'].call(lex,65536);assert SHA(lex)==L and SHA(header)==H
  old_replay['lexer']=[(src,lex)];old_replay['header']=[(lex,header)];old_replay['statement']=[];old_replay['parser']=[]
  for slot in range(1,127):
   m=struct.unpack_from('<48Q',header,64+384*(slot-1));base,last=m[4:6];assert m[0]<=base<=m[6]<=m[7]<last and last-m[0]+1<=2304;header_rows.append((slot,m[0],last,last-m[0]+1))
   sp=st.frame(lex[64+32*base:64+32*(last+1)],base,len(src));sr=native['statement'].call(sp,CAP);old_replay['statement'].append((sp,sr))
   magic,n,tn,base0,row,*z=struct.unpack_from('<8Q',sr);assert (magic,tn,base0,row)==(st.MAGIC,last-base+1,base,128) and not any(z) and 1<=n<=512 and len(sr)==64+n*128
   fn_packets[slot]=packet(slot,header,sr,m[0],lex[64+32*m[0]:64+32*(last+1)],src)
   for i in range(1,n+1):
    q=struct.unpack_from('<16Q',sr,64+128*(i-1))
    if q[0]==6:continue
    x,y=q[3:5];assert 1<=x<=y and y-x<128;p=ex.frame(lex[64+32*x:64+32*(y+1)],x,len(src));r=native['parser'].call(p,65536);old_replay['parser'].append((p,r))
    magic,nn,rt,tn,base,size,stride,z=struct.unpack_from('<8Q',r);assert (magic,tn,base,size,stride,z)==(ex.MAGIC,y-x+1,x,len(src),256,0) and 1<=rt<=nn<=128 and len(r)==64+256*nn
    rb,rec=run(root,root_image,root_packet(p,r,src));roots[slot,i]=(root_value(rb,nn,rt),rec,SHA(p),SHA(r),rb)
  assert len(roots)==2782 and len(fn_packets)==126
  module=packet(0,header);negative,positive=controls(module,fn_packets,prior)
  # No new topology entry before actual fixture/controls are immutably recorded.
  fr=dict(header_rows=header_rows,module_sha256=SHA(module),function_packets=[(k,SHA(v),len(v))for k,v in fn_packets.items()],negative=[dict(label=k,packet_hex=p.hex(),packet_sha256=SHA(p),cap=c,workspace=w)for k,p,c,w in negative],positive=[(SHA(p),c)for p,c in positive])
  (out/'FROZEN-FRESH-INPUTS.json.gz').write_bytes(gzip.compress(json.dumps(fr,sort_keys=True,separators=(',',':')).encode(),mtime=0))
  owner=NativeHiaJsonImage(image,SHA(image));stack.callback(owner._mapping.close);owner._bind_manifest_source(SHA(source_native.read_bytes()))
  passes=[]
  for pass_index in range(2):
   module_raw,mr=run(owner,image,module);mrows=decode_records(module_raw,0,0);function_outputs={};records=[]
   for tag,fslot,b,literal in mrows:
    if tag!=7:continue
    assert fslot not in function_outputs
    fr0,receipt=run(owner,image,fn_packets[fslot]);function_outputs[fslot]=fr0
    records.append(dict(slot=fslot,actual=receipt,actual_raw_hex=fr0.hex()))
   tokens=relay_skeletons(module_raw,function_outputs,roots)
   if pass_index==0:
    output_refusals=detached_output_controls(module_raw,function_outputs,roots,fn_packets)
    (out/'FROZEN-DETACHED-OUTPUT-REFUSALS.json.gz').write_bytes(gzip.compress(json.dumps(output_refusals,sort_keys=True,separators=(',',':')).encode(),mtime=0))
   canonical,receipts=serialize(native['serializer'],tokens)
   # All selected native module and serializer bytes exist before reference.
   assert SHA(canonical)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6' and len(canonical)==3703519 and len(receipts)==518
   assert SHA(module_raw[64:])==ref['module']['payload_sha256'] and len(module_raw)==ref['module']['predicted_output_bytes']
   for record in records:
    rb=bytes.fromhex(record['actual_raw_hex']);exp=prior[record['slot']];assert SHA(rb[64:])==exp['payload_sha256'] and len(rb)==exp['predicted_output_bytes']
   # Original host AST relay uses the fresh immutable captured bytes as
   # detached reference; every original call request is checked exactly.
   class Replay:
    def __init__(self,k):self.rows=iter(old_replay[k]);self.k=k
    def call(self,p,c):
     a,b=next(self.rows);assert p==a and len(b)<=c;return b
   replay={k:Replay(k)for k in old_replay};replay['serializer']=native['serializer']
   ast_module,old_parse=_parse_source(src,replay)
   for k in old_replay:assert next(replay[k].rows,None)is None
   assert tokens==list(sw.neutral_ast_tokens(ast_module))
   # Prior immutable reports are read only AFTER fresh selected output.
   cb=gzip.decompress(P(approval['prior_actual_common_report']).read_bytes());assert SHA(cb)=='47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e';old=json.loads(cb)['actual_parser_canonical_receipt'];assert old_parse==old['parse'] and receipts==old['canonical_module_chunks']
   wb=gzip.decompress(P(approval['prior_actual_root_report']).read_bytes());assert SHA(wb)=='7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9';wr=json.loads(wb)['actual_rows'];assert len(wr)==len(roots)
   for v,prior_root in zip(roots.values(),wr,strict=True):
    assert v[2]==prior_root['actual_original_parser_request_sha256'] and v[3]==prior_root['fresh_original_parser_result_sha256'] and v[4].hex()==prior_root['actual_tape_hex'] and v[1]['full_output_sha256']==prior_root['actual_full_output_sha256'] and v[1]['workspace_sha256']==prior_root['actual_workspace_sha256']
   passes.append(dict(pass_index=pass_index,module_raw_hex=module_raw.hex(),module_receipt=mr,functions=records,canonical_sha256=SHA(canonical),canonical_bytes=len(canonical),serializer_chunks=receipts,independent_fresh_descriptor_AST_tape_exact=True))
  assert passes[0]['serializer_chunks']==passes[1]['serializer_chunks']
  for k,p,c,w in negative:
   _,r=run(owner,image,p,c,w,False);proof.append(dict(label=k,**r))
  for p,c in positive:
   rb,r=run(owner,image,p,c);assert SHA(rb[64:])==(ref['module']['payload_sha256']if u(p,24)==0 else prior[u(p,24)]['payload_sha256']);caprows.append(r)
 report=dict(status='PASS_ACTUAL_CLOSED_ORIGINAL_MODULE_NEUTRAL_SKELETON_STANDALONE',source_sha256=S,actual_native_image_sha256=SHA(image),actual_native_source_sha256=SHA(source_native.read_bytes()),actual_root_rows=[dict(slot=k[0],statement_row=k[1],receipt=v[1],parser_request_sha256=v[2],parser_result_sha256=v[3],actual_root_tape_hex=v[4].hex())for k,v in roots.items()],passes=passes,controls=proof,detached_output_refusals=output_refusals,capacity_positives=caprows,matching_current_cold=False,default_changed=False,runtime_execution=False,full_selected_installed_proof=False,totality_mutation_live_integrated=False)
 (out/'REPORT.json.gz').write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':capture()
