"""Detached actual closed-original compiler AST span/tape proof, not live Builder."""
if not __debug__:raise SystemExit('active checks required')
import ast,gzip,hashlib,json,struct,sys
from pathlib import Path
from contextlib import ExitStack
import wire
from generate import MAGIC,FAIL
R,COMMON,PREV,PREVFREEZE,COORDS,SELECTION,BUILD,HEPTA,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:10])
sys.path.insert(0,str(R))
from hepta.hia_original_author_source_native import _Native
from hepta.hia_author_cache_native import _invoke
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_original_author_ast_relay import materialize
from hepta import hia_original_author_expression_frame as ex,hia_original_author_serializer_frame as sw
from tools import generate_hia_selfhost as gen
H=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
CAP=wire.CAP
def u(x,p):return struct.unpack_from('<Q',x,p)[0]
def put(x,p,v):
 b=bytearray(x);struct.pack_into('<Q',b,p,v);return bytes(b)
def read_gz(p,sha):
 b=gzip.decompress(p.read_bytes());assert H(b)==sha;return json.loads(b)
def serialize(native,tokens):
 state=sw.State();pieces=[];receipts=[]
 for rows,final in sw.chunks(tokens):
  frame=sw.frame(state,rows,final);raw=native.call(frame,min(sw.MAX_OUTPUT,sw.HEADER+6*len(frame)+24));ns,payload=sw.decode(raw,state,len(rows),final)
  pieces.append(payload);receipts.append({'prior_state':[state.depth,state.top,state.root,state.sequence],'packet_sha256':H(frame),'actual_receipt_sha256':H(raw),'actual_payload_sha256':H(payload),'next_state':[ns.depth,ns.top,ns.root,ns.sequence]});state=ns
 assert state.root==2 and state.depth==state.top==0
 return b''.join(pieces),receipts
def checked(owner,image,packet,cap,workspace,positive):
 status,out,w=_invoke(owner,image,packet,cap,workspace)
 if positive:assert 64<=status<=cap and out[status:]==b'\xa5'*(cap-status)
 else:assert status==FAIL and out==b'\xa5'*cap
 assert w==b'\x6b'*workspace
 return (out[:status] if positive else b''),{'status':status,'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(w),'guards_input_workspace_tail_exact':True,'output_capacity':cap,'workspace_capacity':workspace}
def freeze_controls(oldfreeze,packets,previous):
 rows=[]
 for c in oldfreeze['controls']:
  b=bytes.fromhex(c['packet_hex']);assert H(b)==c['packet_sha256'];label=c['label'];idx=c['corpus_ordinal']
  # Preserve old malformed mutation; only the known protocol version changes.
  if label!='01-magic':b=put(b,0,MAGIC)
  if label=='02-version':b=put(b,8,1)
  else:b=put(b,8,2)
  cap=c['capacity']
  if label=='39-short-cap':cap+=32*previous[idx]['actual_native_nodes']
  rows.append({'label':label,'corpus_ordinal':idx,'packet':b,'capacity':cap,'workspace':c['workspace']})
 n=previous[0]['actual_native_nodes'];v1=previous[0]['actual_tape_bytes'];required=v1+32*n
 assert rows[38]['capacity']==required-1
 for label,c in [('41-v1-tape-cap-no-table',v1),('42-header-only-cap',64),('43-header-span-table-only-cap',64+32*n),('44-over-original-cap',CAP+1)]:
  rows.append({'label':label,'corpus_ordinal':0,'packet':packets[0],'capacity':c,'workspace':16})
 assert len(rows)==44 and len({r['label'] for r in rows})==44
 maxidx=max(range(len(previous)),key=lambda i:previous[i]['actual_tape_bytes']+32*previous[i]['actual_native_nodes'])
 # Mixed ordinals Call/BoolOp positive case chosen from exact parser result before native mapping.
 return rows,required,maxidx
def decoder_cases(raw,result,decoded):
 n=u(result,8);root=u(result,16);stride=32;start=u(raw,56);count=u(raw,32);tokens,spans=decoded
 # Caller preselects a root with >=2 children and at least one full sibling pair.
 row=struct.unpack_from('<32Q',result,64+256*(root-1));assert row[5]>=2
 c1,c2=row[6:8];lo1,hi1=spans[c1-1];lo2,hi2=spans[c2-1];r1=64+stride*(c1-1);r2=64+stride*(c2-1)
 offsets=[0]
 for t in tokens:offsets.append(offsets[-1]+len(t))
 def span(x,i,lo,hi): 
  y=bytearray(x);struct.pack_into('<4Q',y,64+stride*(i-1),offsets[lo],offsets[hi],lo,hi);return bytes(y)
 wrap=bytearray(raw);wrap[start+48]^=1
 out=[
 ('01-version',put(raw,8,1)),('02-node-count',put(raw,16,n+1)),('03-root',put(raw,24,0)),('04-span-stride',put(raw,48,31)),('05-tape-start',put(raw,56,start+1)),
 ('06-truncated-table',raw[:start-1]),('07-truncated-tape',raw[:-1]),('08-extra-tail',raw+b'\0'),('09-token-count',put(raw,32,count+1)),
 ('10-byte-offset',put(raw,r1,u(raw,r1)+1)),('11-span-token-out-of-range',put(raw,r1+24,count+1)),('12-empty-span',span(raw,c1,lo1,lo1)),
 ('13-duplicate-span',span(raw,c2,lo1,hi1)),('14-crossing-siblings',span(raw,c2,lo1,hi2)),('15-child-outside-parent',span(raw,c1,2,count-1)),
 ('16-incomplete-value',span(raw,c1,lo1,hi1-1)),('17-native-wrapper',bytes(wrap))]
 # A Name's nested scalar string and pseudo-AST Load are both balanced
 # single neutral values; neither is this original descriptor's own AST value.
 nameidx=next(i for i in range(1,n+1)if u(result,64+256*(i-1))==1)
 a,b=spans[nameidx-1]
 def text(v):return struct.pack('<3Q',3,len(v),0)+v
 def nested(tag,kind=None):
  j=next(i for i in range(a+1,b-2)if tokens[i]==tokens[0] and tokens[i+1]==text(tag) and (kind is None or tokens[i+2]==text(kind)))
  depth=1;k=j+1
  while depth:
   if tokens[k]==tokens[0]:depth+=1
   if tokens[k]==tokens[-1]:depth-=1
   k+=1
  assert a<j<k<b
  return j,k
 lo,hi=nested(b'str');out.append(('18-balanced-nested-scalar-not-AST',span(raw,nameidx,lo,hi)))
 lo,hi=nested(b'ast',b'Load');out.append(('19-balanced-pseudo-AST-wrong-kind',span(raw,nameidx,lo,hi)))
 assert len(out)==19
 return out,[('20-unknown-ordinal',n+1),('21-bool-ordinal',True)]
def decode_report(case,packet,fn):
 try:fn()
 except (ValueError,struct.error) as e:return {'label':case,'input_sha256':H(packet),'refused':True,'error':str(e)}
 raise AssertionError('unexpected decoder acceptance '+case)
assert sys.version_info[:2]==(3,12) and not OUT.exists();OUT.mkdir()
assert H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
source=gen.source_program(byte_word_io=False).encode('ascii');assert H(source)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
current=read_gz(COMMON,'47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e')['actual_parser_canonical_receipt']
roots=current['parse']['expressions'];assert len(roots)==2782 and sum(x['native_nodes']for x in roots)==15575
old=read_gz(PREV,'7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9');previous=old['actual_rows'];assert len(previous)==2782
oldfreeze=read_gz(PREVFREEZE,'71499a4ce4715d7adb685696b549e028bab7984a57687332febdff66347f7629')
cb=COORDS.read_bytes();assert H(cb)=='d97c7d03f4e64b1c366f27f558543b8f6dc92084d5f2d897245f23beb2a08a9b';coordinate=json.loads(cb);coords=coordinate['coords'];assert H(pack(coords))=='f62ff8c948f8ca130c84527b9337912c638f237b767ea458c6b077c8ca82dc83' and len(coords)==4068
events=current['canonical_expression_events'];assert len(events)==4068
requests=[bytes.fromhex(x['packet_hex'])for x in roots];results=[bytes.fromhex(x['actual_output_hex'])for x in roots]
for p,r,x,y in zip(requests,results,roots,previous,strict=True):
 assert x['label']==y['label'] and H(p)==x['packet_sha256']==y['actual_original_parser_request_sha256'] and H(r)==x['actual_output_sha256']==y['fresh_original_parser_result_sha256'] and x['native_nodes']==y['actual_native_nodes']
packets=[wire.frame(p,r,source)for p,r in zip(requests,results,strict=True)]
controls,required,maxidx=freeze_controls(oldfreeze,packets,previous)
mixedidx=next(i for i,r in enumerate(results) if any(row[0] in(5,6) and any(q>=j for q in row[6:6+row[5]]) for j,row in enumerate((struct.unpack_from('<32Q',r,64+256*k)for k in range(u(r,8))),1)))
decoderidx=next(i for i,r in enumerate(results) if struct.unpack_from('<Q',r,64+256*(u(r,16)-1)+40)[0]>=2 and any(u(r,64+256*k)==1 for k in range(u(r,8))))
freeze={'root_entries':[(x['label'],H(p))for x,p in zip(roots,packets,strict=True)],'event_coordinate_reference_sha256':H(cb),'all_events_detached_reference_only':True,'controls':[dict((k,v)for k,v in x.items()if k!='packet')|{'packet_hex':x['packet'].hex(),'packet_sha256':H(x['packet'])}for x in controls],'exact_first_cap':required,'max_original_tape_plus_table_index':maxidx,'mixed_parent_ordinal_index':mixedidx,'detached_decoder_original_root_index':decoderidx}
fr=pack(freeze);(OUT/'FROZEN-CORPUS.json.gz').write_bytes(gzip.compress(fr,mtime=0))
selections=json.loads(SELECTION.read_bytes());pins={'lexer':'c22eff8a058bf9ca06306e3cb69e6cee3c279b56f7a891f0bdcef177b45d094b','parser':'0c32efa45e2a5baa4d82de0d2ce16c1193e265ab8d089617ac1fbd9e07ed1d78','serializer':'83bf76d991d2c1c68e931980cc41aaf5f12969e17662946753495a402974b8ca'}
for k,v in pins.items():assert selections[k]['manifest_sha256']==v
built=json.loads((BUILD/'BUILD.json').read_bytes());image=(BUILD/'first.image.bin').read_bytes();src=HEPTA.read_bytes()
assert image==(BUILD/'repeat.image.bin').read_bytes() and H(image)==built['actual_image_sha256'] and H(src)==built['source_sha256'] and built['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and built['matching_current_cold'] is False
def openprior(stack,k):return stack.enter_context(_Native(k,selections[k]['manifest'],pins[k]))
rows=[];negative=[];positive=[];output_negative=[];event_rows=[];actual={}
with ExitStack()as stack:
 lexer=openprior(stack,'lexer');parser=openprior(stack,'parser');serializer=openprior(stack,'serializer')
 lex=lexer.call(source,CAP);assert H(lex)=='66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e'
 owner=NativeHiaJsonImage(image,H(image));stack.callback(owner._mapping.close);owner._bind_manifest_source(H(src))
 for i,(x,p,r,request,v1)in enumerate(zip(roots,packets,results,requests,previous,strict=True)):
  base=u(request,16);t=u(request,8);assert ex.frame(lex[64+32*base:64+32*(base+t)],base,len(source))==request
  fresh=parser.call(request,65536);assert fresh==r
  raw,receipt=checked(owner,image,p,CAP,16,True);d=wire.decode(raw,fresh)
  oldraw=bytes.fromhex(v1['actual_tape_hex']);assert H(oldraw)==v1['actual_tape_sha256'] and raw[u(raw,56):]==oldraw[64:]
  root=u(r,16);canonical,root_ser=serialize(serializer,wire.relay(d,root))
  assert H(canonical)==x['actual_canonical_ast_sha256'] and len(canonical)==x['actual_canonical_ast_bytes'] and root_ser==x['actual_canonical_serializer_chunks']
  # Native actual tape/table/root serializer output precede old AST object witness.
  desc=[ex.decode(fresh[k:k+256])for k in range(64,len(fresh),256)]
  bindings={};node=materialize(source,lex,desc,root,bindings=bindings)
  byord={bindings[id(n)]:n for n in ast.walk(node)if id(n)in bindings}
  assert len(byord)==len(bindings)==len(desc) and set(byord)==set(range(1,len(desc)+1))
  for ordinal,n in byord.items():assert wire.relay(d,ordinal)==tuple(sw.neutral_ast_tokens(n))
  actual[x['label']]=(d,fresh,raw)
  rows.append({'ordinal':i,'label':x['label'],'actual_tape_frame_sha256':H(p),'fresh_parser_result_sha256':H(fresh),'actual_descriptor_nodes':len(desc),'actual_native_span_tape_hex':raw.hex(),'actual_native_span_tape_sha256':H(raw),'actual_native_span_tape_bytes':len(raw),'actual_native_table_bytes':32*len(desc),'actual_native_tokens':len(d[0]),'actual_all_descriptor_span_tapes_exact_independent_original':True,'actual_root_tape_byte_exact_W56':True,'actual_root_serializer_chunks':root_ser,'actual_root_canonical_sha256':H(canonical),**receipt})
  if i%128==0:print('root',i,x['label'],flush=True)
 # Detached replay of actual existing Builder coordinates; no Builder execution or
 # caller AST kind/tag selection. Reference values checked only after new output.
 for i,(c,e)in enumerate(zip(coords,events,strict=True)):
  assert c['event_index']==i==e['coordinate']
  d,r,raw=actual[c['root_label']];ordinal=c['descriptor_ordinal'];token=wire.relay(d,ordinal)
  descriptor=r[64+256*(ordinal-1):64+256*ordinal];assert H(descriptor)==c['raw_descriptor_sha256']
  before,a=serialize(serializer,token);after,b=serialize(serializer,token)
  assert before==after and a==b and H(before)==e['canonical_ast_sha256']==c['original_canonical_sha256'] and len(before)==e['canonical_ast_bytes']==c['original_canonical_bytes'] and a==e['native_serializer_chunks']==c['original_serializer_chunks']
  event_rows.append({'event_index':i,'root_label':c['root_label'],'descriptor_ordinal':ordinal,'root_ordinal':c['root_ordinal'],'native_span_tape_sha256':H(raw),'actual_selected_native_tape_token_count':len(token),'actual_canonical_sha256':H(before),'actual_canonical_bytes':len(before),'actual_before_serializer_chunks':a,'actual_after_serializer_chunks':b,'independent_existing_event_receipt_exact':True})
  if i%256==0:print('event',i,flush=True)
 # Positive capacities frozen as original actual v1 size + bounded table bytes.
 for label,idx,cap in [('first-exact',0,required),('first-plus-one',0,required+1),('largest-exact',maxidx,previous[maxidx]['actual_tape_bytes']+32*previous[maxidx]['actual_native_nodes']),('mixed-order',mixedidx,CAP)]:
  raw,rec=checked(owner,image,packets[idx],cap,16,True);assert raw==actual[roots[idx]['label']][2];positive.append({'label':label,'root_ordinal_index':idx,**rec})
 for c in controls:
  _,receipt=checked(owner,image,c['packet'],c['capacity'],c['workspace'],False);negative.append({'label':c['label'],'packet_sha256':H(c['packet']),**receipt})
 d,fresh,raw=actual[roots[decoderidx]['label']];mut,ordinal=decoder_cases(raw,fresh,d)
 # Explicit detached self-child trial: mutate the original result root's
 # first child ordinal to the root's own 1-based ordinal. Actual native span
 # result is retained verbatim, only independent descriptor readback is invalid.
 rord=u(fresh,16);self_child=put(fresh,64+256*(rord-1)+48,rord)
 dec_freeze=pack({'root_label':roots[decoderidx]['label'],'actual_native_span_tape_sha256':H(raw),'cases':[{'label':label,'raw_hex':p.hex(),'sha256':H(p)}for label,p in mut],'ordinal_cases':ordinal,'descriptor_cases':[{'label':'22-detached-self-child-original-ordinal','raw_result_hex':self_child.hex(),'sha256':H(self_child)}]})
 (OUT/'FROZEN-DECODER-CONTROLS.json.gz').write_bytes(gzip.compress(dec_freeze,mtime=0))
 for label,packet in mut:output_negative.append(decode_report(label,packet,lambda:wire.decode(packet,fresh)))
 for label,idx in ordinal:output_negative.append(decode_report(label,pack(idx),lambda:wire.relay(d,idx)))
 output_negative.append(decode_report('22-detached-self-child-original-ordinal',self_child,lambda:wire.decode(raw,self_child)))
 assert lexer.calls==1 and parser.calls==2782 and serializer.calls==2784+2*4068
assert len(rows)==2782 and sum(x['actual_descriptor_nodes']for x in rows)==15575 and len(event_rows)==4068 and len(negative)==44 and len(output_negative)==22 and len(positive)==4
assert sum(x['descriptor_ordinal']==x['root_ordinal']for x in event_rows)==2097
report={'status':'PASS_ACTUAL_NATIVE_ORIGINAL_EXPRESSION_DESCRIPTOR_INTERIOR_SPAN_TAPE_DETACHED_EVENT_REPLAY','source_support_sha256':H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'source_sha256':H(source),'compiler_sha256':built['historical_B3_sha256'],'native_source_sha256':H(src),'native_image_sha256':H(image),'actual_original_expression_roots':2782,'actual_original_descriptor_nodes':15575,'actual_original_existing_builder_event_coords':4068,'actual_detached_root_events':2097,'actual_detached_interior_events':1971,'actual_unchanged_serializer_root_chunks':2784,'actual_unchanged_serializer_detached_event_chunks':8136,'actual_fresh_original_lexer_parser_replay':True,'actual_every_native_span_independent_AST_tape_exact':True,'actual_every_original_root_tape_W56_exact':True,'actual_every_detached_original_event_before_after_receipt_exact':True,'live_Builder_selection':False,'actual_legacy_AST_witness_retained':True,'matching_current_cold':False,'default_changed':False,'runtime_execution':False,'frozen_corpus_raw_sha256':H(fr),'frozen_decoder_controls_raw_sha256':H(dec_freeze),'actual_roots':rows,'actual_detached_events':event_rows,'actual_native_refusals':negative,'actual_positive_controls':positive,'actual_detached_decoder_refusals':output_negative}
raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'runtime.json').write_text(json.dumps({'runtime':sys.version,'raw_sha256':H(raw),'gzip_sha256':H((OUT/'REPORT.json.gz').read_bytes())},sort_keys=True,indent=2)+'\n');print('PASS',len(rows),len(event_rows),len(negative),len(output_negative),H(raw))
