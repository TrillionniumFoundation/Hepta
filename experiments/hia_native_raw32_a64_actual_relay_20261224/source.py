"""Pinned native historical descriptor rows; ordinary source checks after native custody."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import base64,gzip,hashlib,json,re,struct
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program_with_map
sha=lambda b:hashlib.sha256(b).hexdigest()
MASK=(1<<64)-1
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
PINS={'fixture-manifest.json':'931aa0d033cefbae60eba956284410b698f34b6f0f1732d80126c2b590468b00','fixtures.json.gz':'daceb599355a9a19deafb7950c7a4c0583935a59ddc5b9eae99cc30bfa863dca','report.json':'a7cd027672b1ea8060faf6b010db71c8ca4c5057a7adacf544924849b901cb7b','readback.json':'bd7a692cdb632f77b981e2640f2756e725ddb0144c367b5c8fb6eede143c19e1','trace-chunks/manifest.json':'3959b9a4f73d13216c0a9533092f1bfbc9834c6c010b444a7a8da0bc77d2d561'}
def load_rows(d):
 assert all(sha((d/k).read_bytes())==v for k,v in PINS.items())
 m=json.loads((d/'fixture-manifest.json').read_bytes());raw=gzip.decompress((d/'fixtures.json.gz').read_bytes());assert sha(raw)==m['raw_sha256']=='4e0cbe53ac329c9f8214d2219b6f7f446b672f20a53e1655d74d53c320848ade'
 fixtures={k:base64.b64decode(v,validate=True) for k,v in json.loads(raw).items()};assert set(fixtures)=={x['path'] for x in m['files']}
 for x in m['files']:assert len(fixtures[x['path']])==x['bytes'] and sha(fixtures[x['path']])==x['sha256']
 ctrl=json.loads(fixtures['controls.json']);report=json.loads((d/'report.json').read_bytes());readback=json.loads((d/'readback.json').read_bytes())
 assert sha(fixtures['controls.json'])==report['controls_sha256']=='4519054acd9501959de117a7b07ba045b8b2a3a9a6a1dcc4405d254233245f44'
 assert len(ctrl['sources'])==41 and len(ctrl['negative_raw'])==13 and len(ctrl['semantic_controls'])==8 and len(ctrl['explicit_invalid'])==25
 assert len(readback['runs'])==2 and all(x['actual_descriptors']==41 and x['report_sha256']==PINS['report.json'] and x['raw_trace_sha256']==report['raw_trace_sha256']=='d9df002b9656c066f5ecc8ce78af75004b7ac5b96b2bb7c9594daba2400d2734' for x in readback['runs'])
 # Only raw trace family used for actual native source span/name custody.
 # Whole earlier lexical/pair/bindings independent replay is historical,
 # not re-claimed by this new target qualification.
 tm=json.loads((d/'trace-chunks/manifest.json').read_bytes());assert tm['original_raw_sha256']==report['raw_trace_sha256'];rr=[]
 for x in tm['chunks']:
  if x['key']!='raw':continue
  z=(d/'trace-chunks'/x['path']).read_bytes();b=gzip.decompress(z);assert len(z)==x['gzip_bytes'] and sha(z)==x['gzip_sha256'] and len(b)==x['raw_bytes'] and sha(b)==x['raw_sha256'] and x['first']==len(rr);rr+=json.loads(b);assert len(rr)==x['end']
 assert len(rr)==62
 rows=[]
 for c in ctrl['sources']:
  s=fixtures[c['name']+'.hepta'];trace=rr[c['raw_id']];assert bytes.fromhex(trace['raw_hex'])==s and trace['source_sha256']==sha(s)==c['source_sha256'] and not trace['partial_discarded']
  native=c['native_descriptor'];header=native['native_header'];words=native['native_rows'];count=header&63;ret=header>>6
  assert 1<=count<=32 and count==len(words)==native['actual_row_count']==trace['actual_rows'] and ret+1==native['actual_return_slot'] and native['actual_words']==[header]+words
  names=[]
  for role in ('2','3'):
   e=trace['name_events'][role];name=s[e['start']:e['end']];assert 1<=len(name)<=128 and re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]{0,127}',name);names.append(name.decode())
  assert names[0]==names[1]
  ops=[(w&7,(w>>3)&63,(w>>9)&63) for w in words]
  assert all(0<w<1<<15 and 1<=op<=6 and a<i+2 and b<i+2 for i,(w,(op,a,b)) in enumerate(zip(words,ops))) and 0<=ret<count+2
  # Actual native row words and source identities set above, then ordinary oracle.
  core,mp=assemble_program_with_map(s);assert core.canonical_bytes==fixtures[c['name']+'.core.json'] and core.sha256==c['core_sha256']
  # Source-map source-name may be a display path only; original exact bytes,
  # source offsets, columns and nodes are independently matched.
  assert all(mp[k]==v for k,v in c['ordinary_source_map'].items() if k!='source_name')
  q=core.as_dict();assert q['schema']=='hepta.hia.program.v8' and q['exports']==[names[0]] and len(q['functions'])==1
  f=q['functions'][0];assert f['name']==names[0] and not f['effects'] and f['returns']==['u64'] and len(f['params'])==2 and len(f['blocks'])==1
  block=f['blocks'][0];assert block['params']==f['params'] and block['id']==f['entry'] and block['term']['op']=='ret' and len(block['ops'])==count
  ids=[p['name'] for p in f['params']]
  for i,(op,a,b) in enumerate(ops):
   v=block['ops'][i];assert v['op']==OP[op] and not v['attrs'] and v['args']==[ids[a],ids[b]] and len(v['out'])==1 and v['out'][0]['type']=='u64';ids.append(v['out'][0]['name'])
  assert block['term']['values']==[ids[ret]] and c['ordinary_descriptor_oracle']==native['actual_words']
  # Independently bind original actual register+stack backward receipts.
  st=rt={ret};st=set(st);rt=set(rt);after={};before={};back=c['actual_stack_register_backwards'];assert len(back)==count
  def mask(x):return sum(1<<i for i in x)
  for k,w,si,so,ri,ro in back:
   assert k in range(1,count+1) and w==words[k-1] and si==mask(st) and ri==mask(rt)
   after[k]=ri;dst=k+1
   if dst in st:st.update(ops[k-1][1:])
   if dst in rt:rt.remove(dst);rt.update(ops[k-1][1:])
   assert so==mask(st) and ro==mask(rt);before[k]=ro
  assert set(after)==set(before)==set(range(1,count+1))
  rows.append({'name':c['name'],'export_name':names[0],'source_sha256':sha(s),'core_sha256':core.sha256,'native_header':header,'native_rows':words,'ops':[list(x) for x in ops],'result':ret,'before':before,'after':after,'raw_id':c['raw_id'],'old_8_row_result':c['original_8_row_actual_result']})
 denied=ctrl['negative_raw']+ctrl['semantic_controls'];assert all(x['no_descriptor'] for x in denied) and {x['raw_id'] for x in denied}|{x['raw_id'] for x in rows}==set(range(62))
 assert all(x['actual_native_finish']==0 for x in ctrl['negative_raw'])
 assert all(x['actual_result'] in (0,MASK) for x in ctrl['explicit_invalid'])
 return rows,{'historical_raw_refusals':13,'historical_semantic_refusals':8,'historical_malformed_refusals':25,'historical_valid_descriptors':41,'historical_correction':'#1775 restored caller-relayed lookup chars<=128; raw trace identical; this historical descriptor custody restricted to independently ordinary-valid <=128 names, not corrected source admission'}
def planner_input(rows):
 # Actual native header and rows only. Ordinary oracle supplies no operand/row.
 return b'HIAASIN1'+struct.pack('<2Q',len(rows),1)+b''.join(struct.pack('<34Q',x['native_header']&63,x['native_header']>>6,*x['native_rows'],*([0]*(32-len(x['native_rows'])))) for x in rows)
def parse_guest(body,rows):
 assert body[:8]==b'HIAASO01' and struct.unpack_from('<2Q',body,8)==(len(rows),1);at=24;negative=0
 def take(n):
  nonlocal at
  x=struct.unpack_from('<'+'Q'*n,body,at);at+=8*n;return x
 def fields(lo,hi):
  assert lo>>54==hi>>54==0;return [(m>>(6*i))&63 for m in (lo,hi) for i in range(9)]
 def pack(f):return tuple(sum(v<<(6*i) for i,v in enumerate(f[j:j+9])) for j in (0,9))
 out=[]
 for row in rows:
  n=len(row['native_rows']);ret=row['result'];assert take(4)==(n,ret,18014398509477952,18014398509481983)
  f=[0,1]+[63]*16;ids={('arg',0):0,('arg',1):1};regs={0:0,1:1};vals=[0,1];words=[];trace=[]
  def node(k,a,b):
   t=(k,a,b)
   if t not in ids:ids[t]=len(ids)
   return ids[t]
  for slot,(op,a,b) in enumerate(row['ops'],1):
   before,after,word,lo,hi,*bad=take(11);assert before==row['before'][slot] and after==row['after'][slot] and bad==[MASK]*6;negative+=6
   assert all(v in f for v in range(slot+1) if before>>v&1)
   vals.append(node(op,vals[a],vals[b]));new=fields(lo,hi);old=f[:];dest=slot+1
   assert len(set(v for v in new if v!=63))==len([v for v in new if v!=63])
   if not after>>dest&1:assert word==0 and new==f
   else:
    ia=f.index(a);ib=f.index(b)
    if not after>>a&1:dst=ia
    elif not after>>b&1:dst=ib
    else:
     free=[i for i,v in enumerate(f) if i not in (ia,ib) and (v==63 or not after>>v&1)]
     assert free,('genuine pressure',row['name'],slot);dst=free[0]
    assert word and BASE[word&0xffe0fc00]==op and (word&31,(word>>5)&31,(word>>16)&31)==(dst,ia,ib)
    assert ia in regs and ib in regs;regs[dst]=node(op,regs[ia],regs[ib]);words.append(word);old[dst]=dest;assert new==old
   for v in range(slot+2):
    if after>>v&1:assert v in new and regs[new.index(v)]==vals[v]
   trace.append([slot,before,after,word,lo,hi]);f=new
  ln,w1,w2,bad=take(4);assert bad==MASK;negative+=1;fin=f.index(ret)
  if fin==0:assert ln==1 and w1==0xd65f03c0 and w2==MASK;negative+=1;words.append(w1)
  else:
   assert ln==2 and w2==0xd65f03c0 and w1&0xffe0ffff==0xaa0003e0 and ((w1>>16)&31)==fin;regs[0]=regs[fin];words.extend([w1,w2])
  assert regs[0]==vals[ret]
  # Independently decode only the ACTUAL output machine sequence from scratch.
  rr={0:0,1:1};assert words[-1]==0xd65f03c0
  for i,w in enumerate(words[:-1]):
   if (w&0xffe0ffff)==0xaa0003e0:assert i==len(words)-2;rr[0]=rr[(w>>16)&31]
   else:
    op=BASE[w&0xffe0fc00];d=w&31;a=(w>>5)&31;b=(w>>16)&31;assert d<18 and a in rr and b in rr;rr[d]=node(op,rr[a],rr[b])
  assert rr[0]==vals[ret]
  out.append({**row,'actual_words':[f'{w:08x}' for w in words],'actual_trace_sha256':sha(repr(trace).encode()),'all_input_ordered_expression_identity':True})
 assert take(15)==(MASK,)*15;negative+=15;assert body[at:]==b'TEXTOK01'
 return out,negative
def expected(row,a,b):
 v=[a,b]
 for k,x,y in row['ops']:
  l,r=v[x],v[y];v.append((l+r,l-r,l*r,l&r,l|r,l^r)[k-1]&MASK)
 return v[row['result']]
