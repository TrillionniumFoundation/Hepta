"""Independent actual stream raw state/event, lookup and descriptor receipt re-read."""
from pathlib import Path
import hashlib,json,gzip,re,sys
from hepta.hia_agent_assembly import assemble_program_with_map
from qualify import ordinary_descriptor
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000;LOOK=0x4c34000000000000
def req(x,m):
 if not x:raise ValueError(m)
def lexical(x):return bool(re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',x))
def alpha(ch,first):return 65<=ch<=90 or 97<=ch<=122 or ch==95 or not first and 48<=ch<=57
g=json.loads((H/'grammar.json').read_bytes());rows=g['rows'];table={}
for r in rows:table.setdefault(r['id'],[]).append(r)
def lookup(pos,byte):return next((r for r in table.get(pos,[]) if r['mode'] not in (6,7) or r['byte']==byte),None)
def fields(st):return st&65535,(st>>16)&255,(st>>24)&32767,(st>>39)&63,(st>>45)&7
def model(st,b):
 pos,n,c,ops,flags=fields(st)
 if not st or st>>48 or c>=16384 or n>128 or ops>32 or b>127:return 0
 def pack(p,l=0,r=ops,f=flags):return p|(l<<16)|((c+1)<<24)|(r<<39)|(f<<45)
 row=lookup(pos,b)
 if not row:return 0
 mode=row['mode'];nx=row['next'];expected=row['byte']
 if mode in (2,8,9):
  if alpha(b,n==0):return pack(pos,n+1) if n<128 else 0
  return pack(nx,0,ops+(mode==9)) if n>0 and b==expected and (mode!=9 or ops<32) else 0
 if mode==5:
  if alpha(b,n==0):
   retprefix=(n==0 and b==114) or (bool(flags&4) and ((n==1 and b==101) or (n==2 and b==116)))
   return pack(pos,n+1,ops,(flags&3)|(4 if retprefix else 0)) if n<128 else 0
  if n>0 and b==58 and ops<32:return pack(nx,0,ops,flags&3)
  if n==3 and b==40 and flags&4 and ops>0:return pack(30004,0,ops,flags&3)
  return 0
 if n:return 0
 if mode in (1,6,7):return pack(nx) if b==expected else 0
 if mode==3:return pack(nx,0,ops,flags|(1 if b==50 else 0)) if b in (49,50) else 0
 if mode==4:
  if b==42 and flags&1:return pack(10009,0,ops,flags|2)
  return pack(nx,1) if alpha(b,True) else 0
 return 0
def event(st,b,nxt):
 if not nxt:return MASK
 pos,n,c,ops,flags=fields(st);row=lookup(pos,b);mode=row['mode']
 if mode==7:
  op=row['op'];length=len(g['opcodes'][op-1]);return (ops+1)|512|((c-length)<<16)|(c<<32)|(op<<48)
 if (mode in (2,8,9) or mode==5 and b==58) and n>0 and not alpha(b,False):
  role=row['role']+(3*ops if mode in (5,8,9) else 0);return role|256|((c-n)<<16)|(c<<32)
 return 0
old=Path(sys.argv[1]).read_text();new=(H/'front.hepta').read_text();req(new.split('fn raw_lookup(',1)[0]==old.replace('native_ascii_identifier_stream','native_stream_raw_frontend').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,raw_start,raw_step,raw_event,raw_finish,lookup_start,lookup_request,lookup_step,lookup_finish,row_word,stream_header)'),'exact #1707 original full lexical/pair source bodies unchanged')
checks=1;step_rows=0;results=[]
for o in (H/'output',H/'output-repeat'):
 q=json.loads((o/'report.json').read_bytes());ctrl=json.loads((o/'controls.json').read_bytes());raw=gzip.decompress((o/'all-traces.json.gz').read_bytes());tr=json.loads(raw)
 req(q['native_source_sha256']==h(H/'front.hepta') and q['native_object_sha256']==h(o/'front.o') and q['native_linked_sha256']==h(o/'front.so') and q['grammar_sha256']==h(H/'grammar.json') and q['controls_sha256']==h(o/'controls.json') and q['raw_trace_sha256']==sha(raw) and q['raw_trace_gzip_sha256']==h(o/'all-traces.json.gz'),'exact actual source/object/linked/grammar/control/raw trace identities');checks+=7
 for x in tr['raw']:
  src=bytes.fromhex(x['raw_hex']);trace=x['trace'];req(sha(src)==x['source_sha256'] and bytes(z[1] for z in trace)==src[:len(trace)] and (not trace or trace[0][2]==1) and all(a[3]==b[2] for a,b in zip(trace,trace[1:])),'actual native raw source continuity');checks+=1
  names={};ops={}
  for i,b,st,nxt,ev in trace:
   req(nxt==model(st,b) and ev==event(st,b,nxt),'independent native raw grammar and token/op event state');step_rows+=1
   if ev not in (0,MASK):
    role=ev&255;kind=(ev>>8)&255;a=(ev>>16)&65535;e=(ev>>32)&65535;op=(ev>>48)&255
    if kind==1:names[str(role)]={'start':a,'end':e,'word':ev}
    else:ops[str(role)]={'start':a,'end':e,'opcode':op,'word':ev}
  st=trace[-1][3] if trace else 1;p,n,c,r,f=fields(st);done=r if p==61000 and n==0 and c>0 and c<=16384 and 1<=r<=32 and not f&4 else 0
  req(st==x['actual_terminal'] and done==x['actual_rows'] and names==x['name_events'] and ops==x['opcode_events'],'actual exact terminal/role/op token intervals');checks+=1
 for x in tr['lexical']:
  name=bytes.fromhex(x['raw_hex']);t=x['trace'];req(bytes(v[1] for v in t)==name[:len(t)] and (not t or t[0][2]==LEX) and all(a[3]==b[2] for a,b in zip(t,t[1:])),'actual raw name lexical continuity');checks+=1
  for i,b,st,nxt in t:req(nxt==(LEX+i+1 if lexical(name[:i+1]) else 0),'independent lexical prefix state');step_rows+=1
  req(x['actual_result']==(len(name) if lexical(name) else 0),'actual lexical result');checks+=1
 for x in tr['pairs']:
  a=bytes.fromhex(x['left_hex']);b=bytes.fromhex(x['right_hex']);t=x['trace'];req(t[0][3]==PAIR and all(v[4]==w[3] for v,w in zip(t,t[1:])),'actual no-hash equality raw state continuity');checks+=1
  for i,aa,bb,st,nxt in t:
   req(aa==(a[i] if i<len(a) else 256) and bb==(b[i] if i<len(b) else 256),'actual complete raw pair bytes');lp=a[:i+1];rp=b[:i+1];want=PAIR|len(lp)|(len(rp)<<8)|(int(i>=len(a))<<16)|(int(i>=len(b))<<17)|(int(lp!=rp)<<18) if lexical(lp) and lexical(rp) else 0;req(nxt==want,'independent exact prefix equality oracle');step_rows+=1
  req(x['actual_result']==((1 if a==b else 2) if lexical(a) and lexical(b) else 0),'actual complete exact lexical equality');checks+=1
 for x in tr['bindings']:
  scope=[bytes.fromhex(tr['lexical'][i]['raw_hex']) for i in x['scope_lex_ids']];cand=bytes.fromhex(tr['lexical'][x['candidate_lex_id']]['raw_hex']);n=len(scope);mode=x['mode'];st=LOOK|len(cand)|(n<<8)|(mode<<26);req(st==x['initial'],'actual native visible scope framing');match=0;checks+=1
  for i,z in enumerate(x['trace']):
   req(z['request']==i+1 and z['before']==st and z['slot_lex_id']==x['scope_lex_ids'][i],'actual native requested visible slot order');p=tr['pairs'][z['pair_id']];req(bytes.fromhex(p['left_hex'])==scope[i] and bytes.fromhex(p['right_hex'])==cand,'actual no-hash pair request exact raw names')
   if scope[i]==cand and match:want=0
   else:
    want=st+16384
    if scope[i]==cand:match=i+1;want|=match<<20
   req(z['after']==want,'actual native unique match/slot state');st=want;checks+=1
  want=(scope.index(cand)+1 if cand in scope else 0) if mode else (n+1 if cand not in scope and n<34 else 0)
  req(x['final']==st and x['result']==want,'actual scope lookup/define exact independent visible raw identities');checks+=1
 for z in ctrl['sources']:
  src=(o/(z['name']+'.hepta')).read_bytes();c,mp=assemble_program_with_map(src);rr=tr['raw'][z['raw_id']];desc=z['native_descriptor'];words,ops,ret=ordinary_descriptor(c)
  req(sha(src)==z['source_sha256'] and c.sha256==z['core_sha256']==h(o/(z['name']+'.core.json')) and mp==z['ordinary_source_map'] and bytes.fromhex(rr['raw_hex'])==src,'actual raw source/Core and independent ordinary full source map identity');checks+=1
  req(desc['actual_words']==words==z['ordinary_descriptor_oracle'] and desc['actual_row_count']==len(ops) and desc['actual_return_slot']==ret+1 and desc['native_rows']==[(op|(a<<3)|(b<<9)) for op,a,b in ops] and desc['native_header']==len(ops)|(ret<<6) and z['original_8_row_actual_result']==(len(ops) if len(ops)<=8 else 0),'actual native stream header/row descriptors exact independent ordinary source role graph');checks+=1
  slive={ret};rlive={ret};trace=z['actual_stack_register_backwards'];req(len(trace)==len(ops),'exact original two planner backward stage row count')
  for slot,r,sb,sa,rb,ra in trace:
   req(slot==len(ops)-trace.index([slot,r,sb,sa,rb,ra]) and r==desc['native_rows'][slot-1] and sb==sum(1<<i for i in slive) and rb==sum(1<<i for i in rlive),'exact native source row and both original backwards input states')
   if slot+1 in slive:slive.update(ops[slot-1][1:])
   if slot+1 in rlive:rlive.remove(slot+1);rlive.update(ops[slot-1][1:])
   req(sa==sum(1<<i for i in slive) and ra==sum(1<<i for i in rlive),'both actual original native backwards live sets');checks+=2
  for x in z['actual_bindings']:
   rawname=src[rr['name_events'][str(x['role'])]['start']:rr['name_events'][str(x['role'])]['end']];binding=tr['bindings'][x['lookup_id']];req(rawname==bytes.fromhex(x['raw_hex'])==bytes.fromhex(tr['lexical'][binding['candidate_lex_id']]['raw_hex']) and binding['result']==x['actual_slot'],'actual native role slice -> native scope lookup slot');checks+=1
  for x in z['actual_header_equality']:
   p=tr['pairs'][x['pair_id']];req(p['actual_result']==1 and x['actual_equal'],'actual native header name equality');checks+=1
 req(len(ctrl['sources'])==41 and len(ctrl['negative_raw'])==13 and all(x['actual_native_finish']==0 for x in ctrl['negative_raw']) and len(ctrl['semantic_controls'])==8 and all(x['no_descriptor'] for x in ctrl['semantic_controls']) and len(ctrl['explicit_invalid'])==29 and all(x['actual_result']==(MASK if x['kind']=='event' else 0) for x in ctrl['explicit_invalid']),'actual raw/semantic/invalid transport refusals');checks+=1
 req(ctrl['forged_lookup_length_regression']==[{'caller_relayed_length':k,'request_state':LOOK|k|(1<<8),'finish_state':LOOK|k,'actual_old':[1,1],'actual_corrected':[1,1] if k==128 else [0,0],'not_admission_authority':True} for k in (128,129,255)],'exact prior/current actual forged-length boundary counterexample');checks+=1
 results.append({'report_sha256':h(o/'report.json'),'controls_sha256':h(o/'controls.json'),'raw_trace_sha256':sha(raw),'actual_native_calls':q['actual_native_calls'],'actual_descriptors':q['actual_ordinary_matching_descriptors']})
req(results[0]==results[1],'exact two complete repeated actual source reports')
D=H/'trace-chunks';m=json.loads((D/'manifest.json').read_bytes());restored={}
for z in m['chunks']:
 f=D/z['path'];plain=gzip.decompress(f.read_bytes());part=json.loads(plain);lst=restored.setdefault(z['key'],[]);req(h(f)==z['gzip_sha256'] and sha(plain)==z['raw_sha256'] and len(lst)==z['first'] and len(part)==z['end']-z['first'],'exact split trace bytes/range');lst.extend(part);checks+=1
whole=json.dumps(restored,sort_keys=False,separators=(',',':')).encode();req(sha(whole)==m['original_raw_sha256'] and whole==gzip.decompress((H/'output/all-traces.json.gz').read_bytes()),'exact complete original raw trace bytes reconstructed');checks+=1
print(json.dumps({'status':'INDEPENDENT_STREAM_RAW_V1_V2_SOURCE_DESCRIPTOR_REPEAT_READBACK_PASS','identity_checks':checks,'actual_raw_step_rows_independently_checked':step_rows,'runs':results,'ordinary_validation_required':True,'no_target_codegen':True,'production':False},sort_keys=True,indent=2))
