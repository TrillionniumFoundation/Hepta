"""Actual native x64-host HIA execution, pure A64 result words only."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from pathlib import Path
import ctypes,gzip,hashlib,json,os,struct,subprocess,sys
from custody import source_guard,owner_guard
CORE,D,RAW=map(lambda x:Path(x).resolve(),sys.argv[1:4]);identity=source_guard(CORE)
sha=lambda b:hashlib.sha256(b).hexdigest()
from hepta.hia_agent_assembly import assemble_program,assemble_program_with_map
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_selfhost import _sealed_executable
from hepta.native_mapping_identity import verify_loaded_symbols
p=assemble_program((D/'stream_register_a64_long18.hepta').read_bytes());assert p.sha256=='ea2ec2ba663fae231b796279843cef91af091207f4b1f3913f3bef77a0b5e8dd';owner_guard()
x=emit_program_machine(p);assert x.object_bytes==emit_program_machine(p).object_bytes
a=emit_program_aarch64_direct(p);assert a.object_bytes==emit_program_aarch64_direct(p).object_bytes
(D/'planner.x64.o').write_bytes(x.object_bytes);(D/'planner.a64.o').write_bytes(a.object_bytes)
subprocess.run(['cc','-shared','-Wl,-z,noexecstack,-z,relro,-z,now','-o',str(D/'planner.so'),str(D/'planner.x64.o')],check=True,timeout=20)
raw=(D/'planner.so').read_bytes();fd,_=_sealed_executable(raw);assert os.pread(fd,len(raw)+1,0)==raw;dll=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
names=['frontier','initial','step','finish'];native_funcs={n:getattr(dll,n) for n in names};mapped=verify_loaded_symbols(fd,native_funcs)
arities=[6,1,6,5]
for name,arity in zip(names,arities):native_funcs[name].argtypes=[ctypes.c_uint64]*arity;native_funcs[name].restype=ctypes.c_uint64
queries=[];counts={k:0 for k in names}
def ask(name,*args):
 assert len(args)==arities[names.index(name)]
 result=native_funcs[name](*args);counts[name]+=1;queries.append((names.index(name),*args,*([0]*(6-len(args))),result));return result
MASK=(1<<64)-1;REGS=tuple(range(18))
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
def core_source(name,ops,ret):
 params=[{'name':'a','type':'u64'},{'name':'b','type':'u64'}];ns=['a','b']+['v'+str(i) for i in range(len(ops))]
 return verify_program({'schema':'hepta.hia.program.v8','module':'dag_fixture','exports':[name],'functions':[{'name':name,'params':params,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':params,'ops':[{'op':OP[op],'args':[ns[a],ns[b]],'out':[{'name':ns[i+2],'type':'u64'}],'attrs':{}} for i,(op,a,b) in enumerate(ops)],'term':{'op':'ret','values':[ns[ret]]}}]}]})
prior=CORE/'experiments/hia_a64_native_stream_register64_dag_20261224'
fixture=(prior/'SOURCE_GRAPHS.json').read_bytes();assert sha(fixture)=='2c7c815a3e9ee3ce472e1b6b4b3629dbc8791c20c777306a564ff4d54de30384'
historical=gzip.decompress((prior/'GENERATION.json.gz').read_bytes());assert sha(historical)=='2bd3875109d9ebbf46bc4ca85b7e76506527b5190b48bffb91ee8eac333718ba'
h=json.loads(historical);old={x['name']:True for x in h['actual_cases']}|{x['name']:False for x in h['actual_refusals']};assert len(old)==226
cases=[]
for r in json.loads(fixture):
 c=next(x for x in h['actual_cases']+h['actual_refusals'] if x['name']==r['name'])
 assert r['ops']==c['ops'] and r['result']==c['result'] and c['core_sha256']==core_source(r['name'],r['ops'],r['result']).sha256
 cases.append({'lane':'1740','name':r['name'],'core_sha256':c['core_sha256'],'ops':r['ops'],'ret':r['result'],'native_rows':[op|(a<<3)|(b<<10) for op,a,b in r['ops']],'previous_nine_accepted':old[r['name']]})
# Exact historical frontend source and native descriptors, not new host row selection.
z=(RAW/'evidence/actual.json').read_bytes();assert sha(z)=='827d6c0a78fea803727109ec84b92a11696cac3b455fe6238eb53652cbf4b37e'
q=json.loads(z);assert len(q['actual_cases'])==33 and len(q['pressure_refusals'])==35
for r in q['actual_cases']+q['pressure_refusals']:
 s=bytes.fromhex(r['source_hex']);assert sha(s)==r['source_sha256'];c,_=assemble_program_with_map(s);assert c.sha256==r['core_sha256']
 f=c.as_dict()['functions'][0];b=f['blocks'][0];assert len(b['ops'])==len(r['native_rows']) and len(f['blocks'])==1 and not f['effects'] and f['returns']==['u64']
 ids=[x['name'] for x in f['params']];ops=[];n=r['native_header']&127;ret=r['native_header']>>7
 for i,w in enumerate(r['native_rows']):
  op=w&7;a=(w>>3)&127;bb=(w>>10)&127;row=b['ops'][i];assert row['op']==OP[op] and row['args']==[ids[a],ids[bb]] and not row['attrs'];ids.append(row['out'][0]['name']);ops.append([op,a,bb])
 assert len(ops)==n and b['term']['values']==[ids[ret]] and ops==r['ordinary_ops'] and ret==r['ordinary_ret']
 cases.append({'lane':'1778','name':r['case'],'core_sha256':r['core_sha256'],'ops':ops,'ret':ret,'native_rows':r['native_rows'],'previous_nine_accepted':'actual_A64_words' in r})
assert len(cases)==294
def mask(f):
 return (sum(v<<(7*i) for i,v in enumerate(f[:9])),sum(v<<(7*i) for i,v in enumerate(f[9:])))
def fields(a,b):
 assert a>>63==b>>63==0
 return [(w>>(7*i))&127 for w in (a,b) for i in range(9)]
def split(v):return v&MASK,v>>64
def decoded(w,regs,intern,move=False):
 assert 0<=w<1<<32
 if move:
  assert (w&0xffe0ffff)==0xaa0003e0 and ((w>>16)&31) in regs
  regs[0]=regs[(w>>16)&31];return
 op=BASE[w&0xffe0fc00];d=w&31;a=(w>>5)&31;b=(w>>16)&31
 assert d in REGS and a in REGS and b in REGS and a in regs and b in regs
 regs[d]=intern(op,regs[a],regs[b]);return op,d,a,b
def step(n,slot,q,row,a,b,lo,hi):
 return ask('step',n|(slot<<7)|(q<<14),row,a,b,lo,hi)
neg=0
def refuse(name,*args):
 global neg
 assert ask(name,*args)==MASK;neg+=1
def badstep(n,s,q,row,a,b,lo,hi):
 global neg
 assert step(n,s,q,row,a,b,lo,hi)==MASK;neg+=1
# Original two-word frontier all-ones value/status distinction and new
# map-word canonical padding/duplicate/slot-64/65 checks.
w=2|(63<<3)|(64<<10)
assert ask('frontier',64,64,w,MASK,3,0)==0 and ask('frontier',64,64,w,MASK,3,1)==MASK and ask('frontier',64,64,w,MASK,3,2)==1
refuse('initial',2)
a,b=mask([0,1]+[127]*16);assert ask('initial',0)==a and ask('initial',1)==b
for q in (2,3,255,258,511):badstep(33,1,q,1|(1<<10),a,b,4,0)
for v in (a|(1<<63),):badstep(33,1,0,1|(1<<10),v,b,4,0)
badstep(33,1,0,1|(1<<10),a,b|(1<<63),4,0)
ad,bd=mask([0,1]+[127]*7+[0]+[127]*8);badstep(33,1,0,1|(1<<10),ad,bd,4,0)
hi0,hi1=mask([0,1]+[127]*15+[65])
assert ask('finish',64,65,hi0,hi1,0)==2 and ask('finish',64,65,hi0,hi1,1)&0xffe0ffff==0xaa0003e0 and ask('finish',64,65,hi0,hi1,2)==0xd65f03c0
refuse('finish',63,65,hi0,hi1,0);refuse('finish',64,65,hi0,hi1,3)
refuse('step',33|(1<<7)|(1<<23),1|(1<<10),a,b,4,0)
accepted=[];refused=[];highvalues=0;highmap=0;dead_right_sub=0;words_blob=bytearray();maxreg=0;highfront=0;upper_slot_queries=0
for r in cases:
 ops=r['ops'];n=len(ops);ret=r['ret'];desc=r['native_rows'];assert 33<=n<=64
 need={ret};after={}
 for s in range(n,0,-1):
  old=sum(1<<i for i in need);after[s]=old;lo,hi=split(old);row=desc[s-1]
  if s+1 in need:need.remove(s+1);need.update(ops[s-1][1:])
  before=sum(1<<i for i in need);bl,bh=split(before);highfront+=bool(hi or bh)
  assert ask('frontier',n,s,row,lo,hi,0)==0 and ask('frontier',n,s,row,lo,hi,1)==bl and ask('frontier',n,s,row,lo,hi,2)==bh
  refuse('frontier',n,s,row|(1<<17),lo,hi,0)
 mlo=ask('initial',0);mhi=ask('initial',1);assert fields(mlo,mhi)==[0,1]+[127]*16
 ids={('arg',0):0,('arg',1):1};vals=[0,1];regs={0:0,1:1};words=[];trace=[];pressure=None
 def intern(k,a,b):
  t=(k,a,b)
  if t not in ids:ids[t]=len(ids)
  return ids[t]
 for s,(op,a,b) in enumerate(ops,1):
  vals.append(intern(op,vals[a],vals[b]));af=after[s];lo,hi=split(af);row=desc[s-1];old=fields(mlo,mhi)
  ln=step(n,s,0,row,mlo,mhi,lo,hi);new0=step(n,s,256,row,mlo,mhi,lo,hi);new1=step(n,s,257,row,mlo,mhi,lo,hi)
  badstep(n,s,0,row&~7,mlo,mhi,lo,hi);badstep(n,s,0,row|(1<<17),mlo,mhi,lo,hi)
  badstep(n,s,0,row,mlo|(1<<63),mhi,lo,hi);badstep(n,s,0,row,mlo,mhi|(1<<63),lo,hi);badstep(n,s,0,row,mlo,mhi,lo,hi|4)
  badstep(n,s,511,row,mlo,mhi,lo,hi)
  # Duplicate across distinct map words: always invalid if any live slot.
  fbad=old[:];present=next((v for v in old[:9] if v!=127),None)
  if present is not None:
   fbad[9]=present;aa,bb=mask(fbad);badstep(n,s,0,row,aa,bb,lo,hi)
  if not (af>>(s+1)&1):
   assert ln==0 and (new0,new1)==(mlo,mhi);badstep(n,s,1,row,mlo,mhi,lo,hi);emitted=None;dst=None
  else:
   ia=old.index(a);ib=old.index(b);dst=None
   if not af>>a&1:dst=ia
   elif not af>>b&1:dst=ib
   else:
    free=[i for i,v in enumerate(old) if i not in (ia,ib) and (v==127 or not af>>v&1)]
    if free:dst=free[0]
   if dst is None:
    assert ln==new0==new1==MASK;badstep(n,s,1,row,mlo,mhi,lo,hi);pressure={'slot':s,'before_map':old,'after_live':af,'left':a,'right':b,'partial_words_not_executed_or_serialized':len(words)};break
   assert ln==1
   w=step(n,s,1,row,mlo,mhi,lo,hi);assert decoded(w,regs,intern)==(op,dst,ia,ib)
   maxreg=max(maxreg,dst,ia,ib);upper_slot_queries+=int(max(dst,ia,ib)>=9);highmap+=int(dst>=9)
   if op==2 and dst==ib and dst!=ia:dead_right_sub+=1
   words.append(w);old[dst]=s+1;assert (new0,new1)==mask(old);emitted=f'{w:08x}'
  fm=fields(new0,new1)
  assert len(set(v for v in fm if v!=127))==len([v for v in fm if v!=127])
  for v in range(s+2):
   if af>>v&1:assert v in fm and regs[fm.index(v)]==vals[v]
  highvalues+=sum(v in (64,65) for v in fm);trace.append([s,af,mlo,mhi,new0,new1,emitted]);mlo,mhi=new0,new1
 if pressure is not None:
  assert not r['previous_nine_accepted'];refused.append({**r,'actual_pressure':pressure});continue
 t=ask('finish',n,ret,mlo,mhi,0);assert t in (1,2);tail=[ask('finish',n,ret,mlo,mhi,i) for i in range(1,t+1)]
 refuse('finish',n,ret,mlo,mhi,t+1);words+=tail
 assert words[-1]==0xd65f03c0 and 0xd65f03c0 not in words[:-1]
 rr={0:0,1:1}
 for i,w in enumerate(words[:-1]):
  move=(w&0xffe0ffff)==0xaa0003e0;assert not move or i==len(words)-2;decoded(w,rr,intern,move)
 assert rr[0]==vals[ret]
 code=b''.join(struct.pack('<I',w) for w in words);words_blob.extend(code)
 accepted.append({**r,'actual_words':[f'{w:08x}' for w in words],'all_input_ordered_expression_identity':True,'trace_sha256':sha(repr(trace).encode())})
assert len(accepted)+len(refused)==294 and len(refused)>0 and all(not x['previous_nine_accepted'] for x in refused) and maxreg==17 and highvalues>0 and highmap>0 and highfront>0 and dead_right_sub>0
assert {len(x['ops']) for x in accepted}==set(range(33,65))
assert verify_loaded_symbols(fd,native_funcs)==mapped and os.pread(fd,len(raw)+1,0)==raw;owner_guard();assert source_guard(CORE)==identity
(D/'actual_A64_words.bin').write_bytes(words_blob)
qraw=b''.join(struct.pack('<8Q',*q) for q in queries);(D/'native_queries.bin.gz').write_bytes(gzip.compress(qraw,mtime=0))
report={'source_identity':identity,'source_sha256':sha((D/'stream_register_a64_long18.hepta').read_bytes()),'core_sha256':p.sha256,'native_x64_object_sha256':sha((D/'planner.x64.o').read_bytes()),'native_x64_linked_sha256':sha(raw),'static_only_A64_planner_object_sha256':sha((D/'planner.a64.o').read_bytes()),'actual_host_native_calls':len(queries),'actual_counts_by_export':counts,'actual_invalid_controls':neg,'native_query_raw_sha256':sha(qraw),'native_query_gzip_sha256':sha((D/'native_queries.bin.gz').read_bytes()),'previous_nine_accepted':sum(r['previous_nine_accepted'] for r in cases),'actual_accepted':len(accepted),'actual_pressure_refused':len(refused),'newly_admitted':sum(not r['previous_nine_accepted'] for r in accepted),'max_physical_register':maxreg,'high_map_writes':highmap,'high_register_observations':upper_slot_queries,'high_value_map_observations':highvalues,'high_frontier_steps':highfront,'dead_right_sub_reuse':dead_right_sub,'actual_A64_generated_words_sha256':sha(words_blob),'actual_word_bytes':len(words_blob),'actual_cases':accepted,'actual_refusals':refused,'historical_1740_generation_sha256':sha(historical),'historical_1778_report_sha256':sha(z),'actual_A64_guest_executed':False,'actual_target_executed':False,'production':False}
(D/'REPORT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_cases','actual_refusals')},sort_keys=True))
