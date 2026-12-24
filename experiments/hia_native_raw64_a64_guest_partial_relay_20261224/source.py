"""Exact historical #1778 source, native rows and produced word custody."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import hashlib,json,re,struct
from hepta.hia_agent_assembly import assemble_program_with_map,assemble_program
sha=lambda b:hashlib.sha256(b).hexdigest()
wire=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
MASK=(1<<64)-1
REGS=(0,1,9,10,11,12,13,14,15)
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
PINS={'evidence/actual.json':('827d6c0a78fea803727109ec84b92a11696cac3b455fe6238eb53652cbf4b37e','3a6744c53c77f819831c3972058de49657ec6fa8'),'evidence/actual_A64_words.bin':('0e23b4497378df600612597387e5713c533ee6a6256bcb478931a15f4388803d','9b8e73e925e7036cff099925daf3596c3b1f079c'),'evidence/controls.json':('cf6a80c9fdefef5431fe524b8ff324158012028b0848d5feb190b90cb5aee737','54eaca1608a130bcf0e98327d99944b7fbd30d01')}
def load(d):
 for k,(s,g) in PINS.items():
  b=(d/k).read_bytes();assert sha(b)==s and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==g
 r=json.loads((d/'evidence/actual.json').read_bytes());blob=(d/'evidence/actual_A64_words.bin').read_bytes()
 assert len(r['actual_cases'])==33 and len(r['pressure_refusals'])==35 and len(r['controls'])==38 and r['actual_native_descriptors']==68 and not r['actual_A64_execution']
 assert all(sha((d/k).read_bytes())==v for k,v in r['source_pins'].items()) and r['source_pins']['stream_register_a64_64.hepta']=='11768ea760ead83ac5d1603207ff01213209e8a926381b2b631fb16a5014e874'
 assert len(blob)==r['exact_native_A64_word_bytes']==1344 and sha(blob)==r['actual_A64_word_stream_sha256']
 rows=[];offset=0;countmap=0
 for q in r['actual_cases']+r['pressure_refusals']:
  s=bytes.fromhex(q['source_hex']);assert sha(s)==q['source_sha256'] and 0<len(s)<=8192
  native=q['native_rows'];header=q['native_header'];n=header&127;ret=header>>7;assert 33<=n<=64 and n==len(native) and ret==q['ordinary_ret'] and ret<n+2
  # Native row bits and original actual byte spans are the incoming record.
  ops=[(w&7,(w>>3)&127,(w>>10)&127) for w in native];assert [list(x) for x in ops]==q['ordinary_ops'] and all(0<w<1<<17 and 1<=op<=6 and a<i+2 and b<i+2 for i,(w,(op,a,b)) in enumerate(zip(native,ops)))
  ne={int(k):tuple(v) for k,v in q['native_name_spans'].items()}
  assert all(0<=a<b<=len(s) and 1<=b-a<=128 and re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',s[a:b]) for a,b in ne.values())
  export=s[slice(*ne[2])].decode();assert export==s[slice(*ne[3])].decode()
  # Ordinary source is independently checked only after actual native receipt.
  c,mp=assemble_program_with_map(s);assert c.sha256==q['core_sha256'];p=c.as_dict();assert p['schema']=='hepta.hia.program.v8' and p['exports']==[export] and len(p['functions'])==1
  f=p['functions'][0];assert f['name']==export and not f['effects'] and f['returns']==['u64'] and len(f['params'])==2 and len(f['blocks'])==1;block=f['blocks'][0]
  assert block['params']==f['params'] and block['id']==f['entry']==s[slice(*ne[6])].decode()==s[slice(*ne[7])].decode() and len(block['ops'])==n and block['term']['op']=='ret'
  ids=[x['name'] for x in f['params']]
  for i,(op,a,b) in enumerate(ops):
   v=block['ops'][i];assert v['op']==OP[op] and not v['attrs'] and v['args']==[ids[a],ids[b]] and len(v['out'])==1 and v['out'][0]['type']=='u64';ids.append(v['out'][0]['name'])
  assert block['term']['values']==[ids[ret]]
  prefix='/functions/0';blk=prefix+'/blocks/0';m={x['path']:x for x in mp['nodes']}
  mapping={1:'/module',4:prefix+'/params/0',5:prefix+'/params/1',202:blk+'/term/values/0'}
  if 8 in ne or 9 in ne:mapping.update({8:blk+'/params/0',9:blk+'/params/1'})
  for i in range(n):mapping.update({10+3*i:blk+f'/ops/{i}/out/0',11+3*i:blk+f'/ops/{i}/args/0',12+3*i:blk+f'/ops/{i}/args/1'})
  assert all(ne[k]==(m[path]['byte_start'],m[path]['byte_end']) for k,path in mapping.items());countmap+=len(mapping)
  words=q.get('actual_A64_words')
  if words is not None:
   code=b''.join(struct.pack('<I',w) for w in words);assert code==blob[offset:offset+len(code)] and sha(code)==q['plan']['native_A64_words_sha256'];offset+=len(code)
  rows.append({'case':q['case'],'export':export,'source_sha256':q['source_sha256'],'core_sha256':q['core_sha256'],'native_header':header,'native_rows':native,'ops':[list(x) for x in ops],'ret':ret,'plan':q['plan'],'actual_words':words})
 assert countmap==r['actual_counts']['ordinary_map_spans']==10275 and offset==len(blob)
 # Preserve source refusals and forged caller control results; do not plan.
 for q in r['controls']:
  if 'source_hex' in q:
   assert not q['native_descriptor']
   try:assemble_program(bytes.fromhex(q['source_hex']));accepted=True
   except ValueError:accepted=False
   assert accepted==q['ordinary_accepted']
  else:assert q['result'] in (0,MASK)
 return rows,r
def expected(row,a,b):
 v=[a,b]
 for k,x,y in row['ops']:
  l,r=v[x],v[y];v.append((l+r,l-r,l*r,l&r,l|r,l^r)[k-1]&MASK)
 return v[row['ret']]
def plan_queries(rows):
 # Independent backward and allocation oracle. Accepted instruction values
 # are only read from the historical actual array, never synthesized. For
 # refused graphs no absent partial machine word is reconstructed or asked.
 queries=[];neg=0;proofs=0;refuses=0;actual_word_queries=0
 def ask(fn,args,want):
  assert len(args)<7;queries.append((fn,*args,*([0]*(6-len(args))),want))
 def mask(f):return sum(v<<(7*i) for i,v in enumerate(f))
 def decode(w,regs,intern,move=False):
  assert 0<=w<1<<32
  if move:
   assert w&0xffe0ffff==0xaa0003e0 and ((w>>16)&31) in regs
   regs[0]=regs[(w>>16)&31];return
  op=BASE[w&0xffe0fc00];d=w&31;a=(w>>5)&31;b=(w>>16)&31
  assert d in REGS and a in REGS and b in REGS and a in regs and b in regs
  regs[d]=intern(op,regs[a],regs[b]);return op,d,a,b
 for q in rows:
  n=q['native_header']&127;ret=q['native_header']>>7;needed={ret};afters={}
  for slot in range(n,0,-1):
   a=sum(1<<v for v in needed);afters[slot]=a;lo=a&MASK;hi=a>>64;row=q['native_rows'][slot-1]
   if slot+1 in needed:needed.remove(slot+1);needed.update(q['ops'][slot-1][1:])
   before=sum(1<<v for v in needed)
   ask(0,(n,slot,row,lo,hi,0),0);ask(0,(n,slot,row,lo,hi,1),before&MASK);ask(0,(n,slot,row,lo,hi,2),before>>64)
   ask(0,(n,slot,row|(1<<17),lo,hi,0),MASK);neg+=1
  f=[0,1]+[127]*7;ask(1,(),mask(f));past=0;failed=False;historical=q['actual_words'];ids={('arg',0):0,('arg',1):1};vals=[0,1];regs={0:0,1:1};trace=[]
  def intern(k,a,b):
   t=(k,a,b)
   if t not in ids:ids[t]=len(ids)
   return ids[t]
  for slot,(op,a,b) in enumerate(q['ops'],1):
   vals.append(intern(op,vals[a],vals[b]));after=afters[slot];lo=after&MASK;hi=after>>64;ctrl=n|(slot<<7);word=q['native_rows'][slot-1];m=mask(f);old=f[:]
   for w,bm,bl,bh in ((word&~7,m,lo,hi),(word|(1<<17),m,lo,hi),(word,m|(1<<63),lo,hi),(word,m,lo,hi|4)):
    ask(2,(ctrl,w,bm,bl,bh,0),MASK);neg+=1
   if not after>>(slot+1)&1:
    ask(2,(ctrl,word,m,lo,hi,0),0);ask(2,(ctrl,word,m,lo,hi,256),m);ask(2,(ctrl,word,m,lo,hi,1),MASK);neg+=1;emitted=[]
   else:
    ia=f.index(a);ib=f.index(b);dst=None
    if not after>>a&1:dst=ia
    elif not after>>b&1:dst=ib
    else:
     free=[i for i,v in enumerate(f) if i not in (ia,ib) and (v==127 or not after>>v&1)]
     if free:dst=free[0]
    if dst is None:
     assert historical is None and q['plan']=={'slot':slot,'map':f,'after':after,'partial_words_not_executed':past}
     ask(2,(ctrl,word,m,lo,hi,0),MASK);ask(2,(ctrl,word,m,lo,hi,256),MASK);failed=True;refuses+=1;break
    f[dst]=slot+1
    ask(2,(ctrl,word,m,lo,hi,0),1);ask(2,(ctrl,word,m,lo,hi,256),mask(f));ask(2,(ctrl,word,m,lo,hi,2),MASK);neg+=1
    emitted=[]
    if historical is not None:
     w=historical[past];assert decode(w,regs,intern)==(op,REGS[dst],REGS[ia],REGS[ib]);ask(2,(ctrl,word,m,lo,hi,1),w);actual_word_queries+=1;emitted=[w]
    past+=1
   if historical is not None:
    for v in range(slot+2):
     if after>>v&1:assert v in f and regs[REGS[f.index(v)]]==vals[v]
    trace.append((slot,m,after,mask(f),emitted))
  if failed:continue
  assert historical is not None and sha(wire(trace))==q['plan']['trace_sha256']
  tail=historical[past:];assert len(tail) in (1,2) and tail[-1]==0xd65f03c0
  fin=f.index(ret)
  if fin==0:assert tail==[0xd65f03c0]
  else:assert len(tail)==2 and tail[0]&0xffe0ffff==0xaa0003e0 and ((tail[0]>>16)&31)==REGS[fin];decode(tail[0],regs,intern,True)
  assert regs[0]==vals[ret]
  ask(3,(n,ret,mask(f),0),len(tail))
  for i,w in enumerate(tail,1):ask(3,(n,ret,mask(f),i),w);actual_word_queries+=1
  ask(3,(n,ret,mask(f),len(tail)+1),MASK);neg+=1;proofs+=1
 # explicit valid low all-ones status; identical original #1778 boundary.
 w=2|(63<<3)|(64<<10)
 for i,b in enumerate((0,MASK,1)):ask(0,(64,64,w,MASK,3,i),b)
 assert proofs==33 and refuses==35 and actual_word_queries==1344//4
 return queries,{'accepted_exact_words':proofs,'actual_pressure_refusal_cases':refuses,'historical_word_queries':actual_word_queries,'invalid_queries':neg,'total_queries':len(queries)}
