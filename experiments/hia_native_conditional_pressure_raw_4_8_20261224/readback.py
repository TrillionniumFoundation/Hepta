"""Independent actual 4–8 conditional raw state/event, lookup and descriptor receipt re-read."""
from pathlib import Path
import hashlib,json,gzip,re,sys
from hepta.hia_agent_assembly import assemble_program_with_map
from qualify import ordinary_descriptor
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes());wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1;LEX=0x4c45580000000000;PAIR=0x4551000000000000;LOOK=0x4c36000000000000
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
 if not st or st>>48 or c>=16384 or n>128 or ops>8 or b>127:return 0
 def pack(p,l=0,r=ops,f=flags):return p|(l<<16)|((c+1)<<24)|(r<<39)|(f<<45)
 row=lookup(pos,b)
 if not row:return 0
 mode=row['mode'];nx=row['next'];expected=row['byte']
 if mode in (2,8,9):
  if alpha(b,n==0):return pack(pos,n+1) if n<128 else 0
  return pack(nx,0,ops+(mode==9)) if n>0 and b==expected and (mode!=9 or ops<8) else 0
 if mode==5:
  if alpha(b,n==0):
   retprefix=(n==0 and b==114) or (bool(flags&4) and ((n==1 and b==101) or (n==2 and b==116)))
   return pack(pos,n+1,ops,(flags&3)|(4 if retprefix else 0)) if n<128 else 0
  if n>0 and b==58 and ops<8:return pack(nx,0,ops,flags&3)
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
  op=row['op'];length=len(g['opcodes'][op-1]);return (row["role"]+16*ops)|512|((c-length)<<16)|(c<<32)|(op<<48)
 if (mode in (2,8,9) or mode==5 and b==58) and n>0 and not alpha(b,False):
  role=row['role']+(16*ops if mode in (5,8,9) else 0);return role|256|((c-n)<<16)|(c<<32)
 return 0
old=Path(sys.argv[1]).read_text();corr=Path(sys.argv[2]).read_text();new=(H/'front.hepta').read_text();req(new.split('fn raw_lookup(',1)[0]==old.replace('native_ascii_identifier_stream','native_conditional_pressure_raw_frontend').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,raw_start,raw_step,raw_event,raw_finish,lookup_start,lookup_request,lookup_step,lookup_finish,value_entry,cast_entry,compare_entry,arith_row,select_row,stream_header)'),'exact original full lexical/pair function bodies unchanged')
a0=corr.index('fn lookup_count(');a1=corr.index('fn row_word(',a0);b0=new.index('fn lookup_count(');b1=new.index('fn value_entry(',b0)
oldlookup=corr[a0:a1];expected=oldlookup.replace('wanted:u64 = const() {"value":34}','wanted:u64 = const() {"value":41}').replace('max:u64 = const() {"value":34}','max:u64 = const() {"value":36}').replace('k:u64 = const() {"value":34}','k:u64 = const() {"value":36}').replace(str(0x4c34000000000000),str(0x4c36000000000000))
req(expected==new[b0:b1] and expected.count('chars:u64 = const() {"value":128}')==1,'exact corrected lookup source body except explicit tag/marker/scope36; lexical128 unchanged')
historical_path=Path(sys.argv[3]);historical=json.loads((historical_path/'report.json').read_bytes());req(h(historical_path/'report.json')=='09a4ff65f5b2232b134369482a67679f47124853ea73ffa4e89be5ba09ac7e0d','exact original pressure target report')
def uvalid(v,row):return 0<=row<=8 and v&7==1 and v>>7==0 and (v>>3)&15<row+4
def castvalid(v,row,side):return 0<=row<=7 and 0<=side<=1 and v&7==2 and v>>11==0 and (v>>7)&7==row and (v>>10)&1==side and (v>>3)&15<row+4
def typed(query,args):
 tag,*v=args
 if tag!=42:return 0
 if query=='value_entry':return 1|(v[0]<<3) if v[0]<=11 else 0
 if query=='cast_entry':
  r,side,x=v;return 2|(((x>>3)&15)<<3)|(r<<7)|(side<<10) if r<=7 and side<=1 and uvalid(x,r) else 0
 if query=='compare_entry':
  r,op,a,b=v
  if r>7 or op not in (7,8):return 0
  if op==7 and not (uvalid(a,r) and uvalid(b,r)):return 0
  if op==8 and not (castvalid(a,r,0) and castvalid(b,r,1)):return 0
  return 3|(((a>>3)&15)<<3)|(((b>>3)&15)<<7)|(r<<11)|((op-7)<<14)
 if query=='arith_row':
  r,op,a,b=v;return op|(((a>>3)&15)<<4)|(((b>>3)&15)<<8) if r<=7 and 1<=op<=6 and uvalid(a,r) and uvalid(b,r) else 0
 if query=='select_row':
  r,c,a,b=v
  if r>7 or c&7!=3 or c>>15!=0 or (c>>11)&7!=r or (c>>3)&15>=r+4 or (c>>7)&15>=r+4 or not uvalid(a,r) or not uvalid(b,r):return 0
  return 7+((c>>14)&1)|(((c>>3)&15)<<4)|(((c>>7)&15)<<8)|(((a>>3)&15)<<12)|(((b>>3)&15)<<16)
 if query=='stream_header':
  n,ret=v;return n|(((ret>>3)&15)<<4) if 4<=n<=8 and uvalid(ret,n) else 0
 raise ValueError('unknown typed native query '+query)
def plan_metadata(ops,rows,ret,backward,choices):
 global checks
 needed={ret};afters={}
 for ix,step in enumerate(backward):
  slot=len(ops)-ix;afters[slot]=step['after'];op,a,b,c,d=ops[slot-1];out=slot+3
  req(step['slot']==slot and step['row']==rows[slot-1] and step['after']==sum(1<<v for v in needed),'actual native source row and backwards before state')
  if out in needed:needed.remove(out);needed.update((a,b));needed.update((c,d) if op>=7 else ())
  req(step['before']==sum(1<<v for v in needed),'independent original native backwards live frontier actual metadata');checks+=1
 req(len(backward)==len(ops),'actual complete backward source stream')
 for cse in choices:
  budget=cse['budget'];req(budget in (7,9) and cse['no_target_bytes_queried'],'separate explicit budget actual metadata only')
  m=[63,3,2,1,0,63,63,63,63];steps=cse['actual_steps'];refusal=cse['actual_refusal']
  for slot in range(1,len(ops)+1):
   op,a,b,c,d=ops[slot-1];mask=afters[slot];out=slot+3;needed=(mask>>out)&1
   dest=None;strategy=0;size=0;nextmap=m.copy()
   if needed:
    ia=m.index(a);ib=m.index(b)
    if op<=6:
     if not (mask>>a)&1:dest=ia;strategy=1
     elif op!=2 and not (mask>>b)&1:dest=ib;strategy=2
     else:
      available=[i for i,v in enumerate(m[:budget]) if i not in (ia,ib) and (v==63 or not (mask>>v)&1)]
      if available:dest=available[0];strategy=3
     if dest is not None:size=(3 if op!=3 else 4)+(3 if strategy==3 else 0)
    else:
     ic=m.index(c);id=m.index(d)
     if not (mask>>d)&1:dest=id;strategy=4
     elif not (mask>>c)&1:dest=ic;strategy=5
     else:
      available=[i for i,v in enumerate(m[:budget]) if i not in (ic,id) and (v==63 or not (mask>>v)&1)]
      if available:dest=available[0];strategy=6
     if dest is not None:size=10 if strategy==6 else 7
    if dest is None:
     req(refusal is not None and budget==7 and len(steps)==slot-1 and refusal['slot']==slot and refusal['row']==rows[slot-1] and refusal['before_map']==m and refusal['after_live']==mask and refusal['actual_refusal']==MASK and refusal['independent_legal_destinations']==[] and cse['return_metadata'] is None,'actual pressure metadata refusal and no legal register independently calculated');checks+=1;break
    nextmap[dest]=out
   req(len(steps)>=slot,'actual native segment metadata exists for every admitted row')
   st=steps[slot-1];req(st=={'slot':slot,'row':rows[slot-1],'after_live':mask,'before_map':m,'after_map':nextmap,'native_strategy':strategy,'native_length_metadata':size},'actual native metadata exact independent register-domain/strategy/size policy');m=nextmap;checks+=1
  else:
   req(refusal is None and len(steps)==len(ops) and cse['return_metadata']==(1 if m.index(ret)==0 else 4),'actual original native complete return length metadata');checks+=1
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
    if kind==1:req(str(role) not in names,'exact unique native name role');names[str(role)]={'start':a,'end':e,'word':ev}
    else:req(str(role) not in ops,'exact unique native opcode role');ops[str(role)]={'start':a,'end':e,'opcode':op,'word':ev}
  st=trace[-1][3] if trace else 1;p,n,c,r,f=fields(st);done=r if p==61000 and n==0 and c>0 and c<=16384 and 4<=r<=8 and not f&4 else 0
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
  want=(scope.index(cand)+1 if cand in scope else 0) if mode else (n+1 if cand not in scope and n<36 else 0)
  req(x['final']==st and x['result']==want,'actual scope lookup/define exact independent visible raw identities');checks+=1
 for z in ctrl['sources']:
  src=(o/(z['name']+'.hepta')).read_bytes();c,mp=assemble_program_with_map(src);rr=tr['raw'][z['raw_id']];desc=z['native_descriptor'];words,ops,ret=ordinary_descriptor(c)
  req(sha(src)==z['source_sha256'] and c.sha256==z['core_sha256']==h(o/(z['name']+'.core.json')) and mp==z['ordinary_source_map'] and bytes.fromhex(rr['raw_hex'])==src,'actual raw source/Core and independent ordinary full source map identity');checks+=1
  req([desc['actual_header']]+desc['native_rows']==words==z['ordinary_descriptor_oracle'] and desc['actual_row_count']==len(ops) and desc['typed_return']==1|(ret<<3) and desc['native_rows']==[(op|(a<<4)|(b<<8)|(c<<12)|(d<<16)) for op,a,b,c,d in ops] and z['prior_native_3row_result']==0,'exact independent ordinary typed row20/header stream and original width refusal');checks+=1
  plan_metadata(ops,desc['native_rows'],ret,z['actual_native_planner_backward'],z['actual_native_planner_metadata_choices'])
  if z['historical_1804_exact']:
   hst=historical['actual_sources'][z['name']];req(hst['source_sha256']==z['source_sha256'] and hst['core_sha256']==z['core_sha256'] and hst['native_rows']==desc['native_rows'] and hst['actual_backward_trace']==z['actual_native_planner_backward'],'actual exact historical pressure source and row/frontier receipt');checks+=1
  actual_entries=[]
  for obs in z['actual_bindings']:
   v=obs['actual_slot'];entry=obs['typed_entry'];req(v>0,'complete native typed lexical slot')
   if obs['mode']==0:req(v==len(actual_entries)+1,'native typed definition position');actual_entries.append(entry)
   else:req(entry==actual_entries[v-1],'actual native exact typed reference entry by lexical ordinal')
   checks+=1
  for call in z['actual_typed_queries']:
   req(call['actual_result']==typed(call['query'],call['args']),'independent complete typed native query arithmetic');checks+=1
  for x in z['actual_bindings']:
   rawname=src[rr['name_events'][str(x['role'])]['start']:rr['name_events'][str(x['role'])]['end']];binding=tr['bindings'][x['lookup_id']];req(rawname==bytes.fromhex(x['hex'])==bytes.fromhex(tr['lexical'][binding['candidate_lex_id']]['raw_hex']) and binding['result']==x['actual_slot'],'actual native role slice -> native scope lookup slot');checks+=1
  for x in z['actual_header_equality']:
   p=tr['pairs'][x['pair_id']];req(p['actual_result']==1 and x['actual_equal'],'actual native header name equality');checks+=1
 req(len(ctrl['prior_width_controls'])==3 and [x['actual_old_finish'] for x in ctrl['prior_width_controls']]==[1,2,3] and all(x['actual_new_finish']==0 and tr['raw'][x['raw_id']]['actual_rows']==0 for x in ctrl['prior_width_controls']),'actual preserved old widths and new refusal');checks+=1
 for x in ctrl['scope_boundary_controls']:
  k=x['count'];req(x['actual_lexical_length']==128 and x['actual_new']==(LOOK|128|(k<<8)|(1<<26) if k<=36 else 0) and x['actual_old']==(0x4c34000000000000|128|(k<<8)|(1<<26) if k<=34 else 0),'actual old/new explicit scope boundary exact corrected128 cap');checks+=1
 req(len(ctrl['sources'])==61 and len(ctrl['negative_raw'])==13 and all(x['actual_native_finish']==0 for x in ctrl['negative_raw']) and len(ctrl['semantic_controls'])==13 and all(x['no_descriptor'] for x in ctrl['semantic_controls']) and len(ctrl['explicit_invalid'])==35 and all(x['actual_result']==(MASK if x['kind']=='raw_event' else 0) for x in ctrl['explicit_invalid']),'exact native raw, semantic and typed malformed refusals');checks+=1
 for z in ctrl['semantic_controls']:
  for call in z['actual_typed_queries']:
   req(call['actual_result']==typed(call['query'],call['args']),'actual typed negative query exact independent oracle');checks+=1
 for x in ctrl['explicit_invalid']:
  if x['kind'] in ('value_entry','cast_entry','compare_entry','arith_row','select_row','stream_header'):
   req(typed(x['kind'],x['args'])==0,'actual native malformed typed fields independently refused');checks+=1
 results.append({'report_sha256':h(o/'report.json'),'controls_sha256':h(o/'controls.json'),'raw_trace_sha256':sha(raw),'actual_native_calls':q['actual_native_calls'],'actual_descriptors':q['actual_ordinary_matching_descriptors']})
req(results[0]==results[1],'exact two complete repeated actual source reports')
D=H/'trace-chunks';m=json.loads((D/'manifest.json').read_bytes());restored={}
for z in m['chunks']:
 f=D/z['path'];plain=gzip.decompress(f.read_bytes());part=json.loads(plain);lst=restored.setdefault(z['key'],[]);req(h(f)==z['gzip_sha256'] and sha(plain)==z['raw_sha256'] and len(lst)==z['first'] and len(part)==z['end']-z['first'],'exact split trace bytes/range');lst.extend(part);checks+=1
whole=json.dumps(restored,sort_keys=False,separators=(',',':')).encode();req(sha(whole)==m['original_raw_sha256'] and whole==gzip.decompress((H/'output/all-traces.json.gz').read_bytes()),'exact complete original raw trace bytes reconstructed');checks+=1
print(json.dumps({'status':'INDEPENDENT_CONDITIONAL_PRESSURE_RAW_4_8_ROW20_REPEAT_READBACK_PASS','identity_checks':checks,'actual_raw_step_rows_independently_checked':step_rows,'runs':results,'ordinary_validation_required':True,'no_target_codegen':True,'production':False},sort_keys=True,indent=2))
