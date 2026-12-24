"""Exact #1804 ordinary typed source rows; independent rounded word semantics."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import base64,gzip,hashlib,json,struct
from hepta.hia_agent_assembly import assemble_program
sha=lambda b:hashlib.sha256(b).hexdigest();MASK=(1<<64)-1;SIGN=1<<63
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
PINS={'manifest.json':'8cbfb378027764c5cb15b5cb19958df85d07590f1e3a2099982c8fe48c6209ce','fixtures.json.gz':'b5a0c1f8b7678466af8f11e0baf9b4830a8581092252fa3a6009bbf0ae299a0b','report.json.gz':'83535924147e0edcae16e060c06da81e3f7084794c9a76f1ffb4c13d23801805'}
def load(d):
 assert all(sha((d/k).read_bytes())==v for k,v in PINS.items())
 m=json.loads((d/'manifest.json').read_bytes());raw=gzip.decompress((d/'fixtures.json.gz').read_bytes());assert sha(raw)==m['fixtures']['raw_sha256']=='ab3da5875b4034afbaab94591b86ade5870459622d4d99d883c2b57e3e721956'
 data={k:base64.b64decode(v,validate=True) for k,v in json.loads(raw).items()};assert len(data)==118
 report_raw=gzip.decompress((d/'report.json.gz').read_bytes());assert sha(report_raw)==m['report']['raw_sha256']=='09a4ff65f5b2232b134369482a67679f47124853ea73ffa4e89be5ba09ac7e0d'
 report=json.loads(report_raw);assert len(report['actual_sources'])==59 and len(report['actual_pressure_refusals'])==6 and report['actual_machine_objects']==112
 cases=[]
 for name,s in report['actual_sources'].items():
  raw=data[name+'.hepta'];assert sha(raw)==s['source_sha256'];co=assemble_program(raw);assert co.canonical_bytes==data[name+'.core.json'] and co.sha256==s['core_sha256']
  p=co.as_dict();assert p['schema']=='hepta.hia.program.v8' and p['exports']==[name.replace('-','_')] and len(p['functions'])==1
  f=p['functions'][0];assert f['name']==name.replace('-','_') and not f['effects'] and f['returns']==['u64'] and len(f['params'])==4 and all(v['type']=='u64' for v in f['params']) and len(f['blocks'])==1
  block=f['blocks'][0];assert block['params']==f['params'] and block['id']==f['entry'] and block['term']['op']=='ret'
  ids=[x['name'] for x in f['params']];rows=[];z=block['ops'];i=0
  def check(v,k,t,argc,attrs={}):assert v['op']==k and v['attrs']==attrs and len(v['args'])==argc and len(v['out'])==1 and v['out'][0]['type']==t
  while i<len(z):
   x=z[i]
   if x['op'] in OP.values():
    k=next(k for k,v in OP.items() if x['op']==v);check(x,x['op'],'u64',2);a,b=map(ids.index,x['args']);rows.append([k,a,b,0,0]);ids.append(x['out'][0]['name']);i+=1;continue
   if x['op']=='int.cast':
    ca,cb,cmp,sel=z[i:i+4];check(ca,'int.cast','i64',1,{'mode':'wrap'});check(cb,'int.cast','i64',1,{'mode':'wrap'});check(cmp,'compare.lt','bool',2);check(sel,'select','u64',3)
    assert cmp['args']==[ca['out'][0]['name'],cb['out'][0]['name']] and sel['args'][0]==cmp['out'][0]['name'];a,b=ids.index(ca['args'][0]),ids.index(cb['args'][0]);k=8;i+=4
   else:
    cmp,sel=z[i:i+2];check(cmp,'compare.lt','bool',2);check(sel,'select','u64',3);assert sel['args'][0]==cmp['out'][0]['name'];a,b=map(ids.index,cmp['args']);k=7;i+=2
   c,dv=map(ids.index,sel['args'][1:]);rows.append([k,a,b,c,dv]);ids.append(sel['out'][0]['name'])
  ret=ids.index(block['term']['values'][0]);assert 4<=len(rows)<=8 and rows==s['ordinary_ops'] and ret==s['ordinary_return']
  expected_rows=[k|(a<<4)|(b<<8)|(c<<12)|(d<<16) for k,a,b,c,d in rows];assert expected_rows==s['native_rows']
  # Original actual backward trace independently check exact source liveness.
  live={ret};trace=[]
  for slot in range(len(rows),0,-1):
   after=sum(1<<v for v in live);out=slot+3
   if out in live:live.remove(out);k,a,b,c,dv=rows[slot-1];live.update((a,b) if k<=6 else (a,b,c,dv))
   trace.append({'after':after,'before':sum(1<<v for v in live),'row':expected_rows[slot-1],'slot':slot})
  assert trace==s['actual_backward_trace']
  cases.append({'name':name,'source_sha256':s['source_sha256'],'core_sha256':s['core_sha256'],'ops':rows,'ret':ret,'original_native_rows':expected_rows,'original_backward':trace})
 return cases,report
def signed(v):return (v^SIGN)-SIGN
def guard(a,b,k):return a<b if k==7 else signed(a)<signed(b)
def flags(a,b):
 r=(a-b)&MASK;N=(r>>63)&1;V=(((a^b)&(a^r))>>63)&1;C=int(a>=b);return (not C,bool(N^V))
def calc(k,a,b,c=0,d=0):
 if k<=6:return (a+b,a-b,a*b,a&b,a|b,a^b)[k-1]&MASK
 return c if guard(a,b,k) else d
def expected(case,args):
 vals=list(args)
 for k,a,b,c,d in case['ops']:vals.append(calc(k,vals[a],vals[b],vals[c],vals[d]))
 return vals[case['ret']]
def decode(words,regs,combine,select,compare):
 # Exactly the three allowed instruction forms and optional final MOV then RET.
 assert words and words[-1]==0xd65f03c0
 pending=None
 for idx,w in enumerate(words[:-1]):
  assert 0<=w<1<<32
  if w&0xffe0fc1f==0xeb00001f:
   assert pending is None and idx<len(words)-2;aa=(w>>5)&31;bb=(w>>16)&31;pending=compare(regs[aa],regs[bb]);continue
  if w&0xffe00c00==0x9a800000:
   assert pending is not None;k={3:7,11:8}[(w>>12)&15];dst=w&31;c=(w>>5)&31;d=(w>>16)&31;regs[dst]=select(k,pending,regs[c],regs[d]);pending=None;continue
  assert pending is None
  if w&0xffe0ffff==0xaa0003e0:
   assert idx==len(words)-2;regs[0]=regs[(w>>16)&31];continue
  k=BASE[w&0xffe0fc00];dst=w&31;a=(w>>5)&31;b=(w>>16)&31;regs[dst]=combine(k,regs[a],regs[b])
 assert pending is None
 return regs[0]
def structural(case,words):
 nodes={('arg',i):i for i in range(4)}
 def intern(k,*args):
  t=(k,*args)
  if t not in nodes:nodes[t]=len(nodes)
  return nodes[t]
 vals=list(range(4))
 for k,a,b,c,d in case['ops']:
  vals.append(intern(k,vals[a],vals[b]) if k<=6 else intern(k,vals[a],vals[b],vals[c],vals[d]))
 result=decode(words,{i:i for i in range(4)},lambda k,a,b:intern(k,a,b),lambda k,ab,c,d:intern(k,*ab,c,d),lambda a,b:(a,b))
 assert result==vals[case['ret']]
def numeric(words,args):
 return decode(words,{i:v for i,v in enumerate(args)},lambda k,a,b:calc(k,a,b),lambda k,ab,c,d:c if ab[k-7] else d,lambda a,b:flags(a,b))
