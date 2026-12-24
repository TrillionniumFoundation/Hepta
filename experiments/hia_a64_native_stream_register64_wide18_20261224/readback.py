"""Independent scalar native transcript/readback: no new native execution."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import gzip,hashlib,json,struct,sys
from custody import source_guard
C,D,RAW=map(Path,sys.argv[1:4]);identity=source_guard(C)
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1
report_raw=(D/'REPORT.json').read_bytes() if (D/'REPORT.json').exists() else gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(report_raw);assert r['source_identity']==identity
if (D/'native_queries.bin.gz').exists():
 native=gzip.decompress((D/'native_queries.bin.gz').read_bytes());assert sha((D/'native_queries.bin.gz').read_bytes())==r['native_query_gzip_sha256']
else:
 m=json.loads((D/'query-chunks/manifest.json').read_bytes());chunks=[];at=0
 for c in m['chunks']:
  z=(D/'query-chunks'/c['path']).read_bytes();b=gzip.decompress(z);assert sha(z)==c['gzip_sha256'] and sha(b)==c['raw_sha256'] and len(z)==c['gzip_bytes'] and c['first']==at and len(b)==64*(c['end']-at)
  chunks.append(b);at=c['end']
 native=b''.join(chunks);assert len(native)==m['raw_bytes'] and sha(native)==m['raw_sha256'] and m['original_gzip_sha256']==r['native_query_gzip_sha256']
assert sha(native)==r['native_query_raw_sha256']
q=iter(struct.iter_unpack('<8Q',native));cnt=0;neg=0
def ask(f,args,expected=None):
 global cnt
 row=next(q);cnt+=1
 assert row[:7]==(f,*args,*([0]*(6-len(args))))
 if expected is not None:assert row[7]==expected
 return row[7]
def refuse(f,args):
 global neg
 ask(f,args,MASK);neg+=1
def mask(a):
 return tuple(sum(v<<(7*i) for i,v in enumerate(a[j:j+9])) for j in (0,9))
def step(n,s,k,w,a,b,lo,hi,v=None):return ask(2,(n|(s<<7)|(k<<14),w,a,b,lo,hi),v)
def bad(n,s,k,w,a,b,lo,hi):refuse(2,(n|(s<<7)|(k<<14),w,a,b,lo,hi))
def split(x):return x&MASK,x>>64
w=2|(63<<3)|(64<<10)
for i,v in enumerate((0,MASK,1)):ask(0,(64,64,w,MASK,3,i),v)
refuse(1,(2,));a,b=mask([0,1]+[127]*16);ask(1,(0,),a);ask(1,(1,),b)
for k in (2,3,255,258,511):bad(33,1,k,1|(1<<10),a,b,4,0)
bad(33,1,0,1|(1<<10),a|(1<<63),b,4,0);bad(33,1,0,1|(1<<10),a,b|(1<<63),4,0)
aa,bb=mask([0,1]+[127]*7+[0]+[127]*8);bad(33,1,0,1|(1<<10),aa,bb,4,0)
aa,bb=mask([0,1]+[127]*15+[65]);ask(3,(64,65,aa,bb,0),2);ask(3,(64,65,aa,bb,1),0xaa0003e0|(17<<16));ask(3,(64,65,aa,bb,2),0xd65f03c0)
refuse(3,(63,65,aa,bb,0));refuse(3,(64,65,aa,bb,3));refuse(2,(33|(1<<7)|(1<<23),1|(1<<10),a,b,4,0))
p=C/'experiments/hia_a64_native_stream_register64_dag_20261224';g=gzip.decompress((p/'GENERATION.json.gz').read_bytes());assert sha(g)==r['historical_1740_generation_sha256'];old=json.loads(g)
fixture=json.loads((p/'SOURCE_GRAPHS.json').read_bytes());assert sha((p/'SOURCE_GRAPHS.json').read_bytes())=='2c7c815a3e9ee3ce472e1b6b4b3629dbc8791c20c777306a564ff4d54de30384'
raw=(RAW/'evidence/actual.json').read_bytes();assert sha(raw)==r['historical_1778_report_sha256'];h=json.loads(raw)
oldmap={x['name']:(x,True) for x in old['actual_cases']}|{x['name']:(x,False) for x in old['actual_refusals']}
rows=[]
for x in fixture:
 o,accepted=oldmap[x['name']];assert x['ops']==o['ops'] and x['result']==o['result'];rows.append(('1740',x['name'],o['core_sha256'],x['ops'],x['result'],[k|(a<<3)|(b<<10) for k,a,b in x['ops']],accepted))
for x in h['actual_cases']+h['pressure_refusals']:rows.append(('1778',x['case'],x['core_sha256'],x['ordinary_ops'],x['ordinary_ret'],x['native_rows'],'actual_A64_words' in x))
reports={(v['lane'],v['name']):v for v in r['actual_cases']+r['actual_refusals']};assert len(reports)==len(rows)==294
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
blob=(D/'actual_A64_words.bin').read_bytes();assert sha(blob)==r['actual_A64_generated_words_sha256'];cursor=0;accept=refuse_count=0;maxreg=0
for lane,name,core,ops,ret,desc,oldaccepted in rows:
 record=reports[(lane,name)];assert (record['core_sha256'],record['ops'],record['ret'],record['native_rows'],record['previous_nine_accepted'])==(core,ops,ret,desc,oldaccepted)
 n=len(ops);needs={ret};after={}
 for s in range(n,0,-1):
  af=sum(1<<x for x in needs);after[s]=af;lo,hi=split(af)
  if s+1 in needs:needs.remove(s+1);needs.update(ops[s-1][1:])
  bl,bh=split(sum(1<<v for v in needs))
  ask(0,(n,s,desc[s-1],lo,hi,0),0);ask(0,(n,s,desc[s-1],lo,hi,1),bl);ask(0,(n,s,desc[s-1],lo,hi,2),bh);refuse(0,(n,s,desc[s-1]|(1<<17),lo,hi,0))
 f=[0,1]+[127]*16;mlo,mhi=mask(f);ask(1,(0,),mlo);ask(1,(1,),mhi)
 words=[];trace=[];pressure=False;intern={('arg',0):0,('arg',1):1};vals=[0,1];regs={0:0,1:1}
 def node(k,a,b):
  t=(k,a,b)
  if t not in intern:intern[t]=len(intern)
  return intern[t]
 for s,(op,a,b) in enumerate(ops,1):
  vals.append(node(op,vals[a],vals[b]));af=after[s];lo,hi=split(af);w=desc[s-1]
  ln=step(n,s,0,w,mlo,mhi,lo,hi);lo2=step(n,s,256,w,mlo,mhi,lo,hi);hi2=step(n,s,257,w,mlo,mhi,lo,hi)
  for wr,aa,bb,ll,hh in ((w&~7,mlo,mhi,lo,hi),(w|(1<<17),mlo,mhi,lo,hi),(w,mlo|(1<<63),mhi,lo,hi),(w,mlo,mhi|(1<<63),lo,hi),(w,mlo,mhi,lo,hi|4)):
   bad(n,s,0,wr,aa,bb,ll,hh)
  bad(n,s,511,w,mlo,mhi,lo,hi)
  present=next((v for v in f[:9] if v!=127),None)
  if present is not None:
   fb=f[:];fb[9]=present;aa,bb=mask(fb);bad(n,s,0,w,aa,bb,lo,hi)
  if not af>>(s+1)&1:
   assert ln==0 and (lo2,hi2)==(mlo,mhi);bad(n,s,1,w,mlo,mhi,lo,hi);emitted=None
  else:
   ia=f.index(a);ib=f.index(b);d=None
   if not af>>a&1:d=ia
   elif not af>>b&1:d=ib
   else:d=next((j for j,v in enumerate(f) if j not in (ia,ib) and (v==127 or not af>>v&1)),None)
   if d is None:
    assert ln==lo2==hi2==MASK and record['actual_pressure']=={'slot':s,'before_map':f,'after_live':af,'left':a,'right':b,'partial_words_not_executed_or_serialized':len(words)}
    bad(n,s,1,w,mlo,mhi,lo,hi);pressure=True;refuse_count+=1;break
   assert ln==1;code=step(n,s,1,w,mlo,mhi,lo,hi);assert BASE[code&0xffe0fc00]==op and (code&31,(code>>5)&31,(code>>16)&31)==(d,ia,ib)
   assert ia in regs and ib in regs;regs[d]=node(op,regs[ia],regs[ib]);f[d]=s+1;assert (lo2,hi2)==mask(f);words.append(code);emitted=f'{code:08x}';maxreg=max(maxreg,d,ia,ib)
  for v in range(s+2):
   if af>>v&1:assert regs[f.index(v)]==vals[v]
  trace.append([s,af,mlo,mhi,lo2,hi2,emitted]);mlo,mhi=lo2,hi2
 if pressure:assert not oldaccepted;continue
 k=f.index(ret);ln=1 if k==0 else 2;ask(3,(n,ret,mlo,mhi,0),ln)
 if k!=0:words.append(ask(3,(n,ret,mlo,mhi,1),0xaa0003e0|(k<<16)));regs[0]=regs[k]
 words.append(ask(3,(n,ret,mlo,mhi,ln),0xd65f03c0));refuse(3,(n,ret,mlo,mhi,ln+1));assert regs[0]==vals[ret]
 assert [f'{x:08x}' for x in words]==record['actual_words'] and sha(repr(trace).encode())==record['trace_sha256'] and record['all_input_ordered_expression_identity']
 code=b''.join(struct.pack('<I',w) for w in words);assert code==blob[cursor:cursor+len(code)];cursor+=len(code);accept+=1
assert next(q,None) is None and cnt==r['actual_host_native_calls']==214774 and neg==r['actual_invalid_controls']==119677 and accept==290 and refuse_count==4 and cursor==len(blob) and maxreg==17
assert source_guard(C)==identity
out={'report_sha256':sha(report_raw),'source_identity':identity,'actual_native_query_transcript_rows_rechecked':cnt,'actual_negative_controls_rechecked':neg,'all_input_ordered_DAG_proofs_rechecked':accept,'actual_pressure_refusals_rechecked':refuse_count,'exact_actual_emitted_word_bytes_rechecked':cursor,'max_physical_register':maxreg,'A64_guest_or_target_execution':False,'physical':False,'production':False}
(D/'READBACK.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
