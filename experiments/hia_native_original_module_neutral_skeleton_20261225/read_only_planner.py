"""Independent descriptor-only preorder verifier and detached old tape expectations.
No native/Builder/author execution; old report and module data only.
"""
import gzip,json,struct,hashlib,collections,sys
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p,d):
 b=gzip.decompress(Path(p).read_bytes());assert sha(b)==d;return json.loads(b)
H='47aa31c788b6ca5d0228b5b3bafea500a731e176752aff8770c233db9a89bc3e'
M='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6'
E='7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9'
pack=lambda *a:struct.pack('<3Q',*a)
def encode(v,splices):
 if id(v) in splices:
  yield pack(*splices[id(v)]);return
 if type(v) is list:
  yield pack(1,0,0)
  if len(v)==2 and v[0]=='int':
   yield from encode('int',splices);n=int(v[1]);yield pack(4,int(n<0),abs(n))
  elif len(v)==2 and v[0]=='bool':
   yield from encode('bool',splices);yield pack(5,0,int(v[1]))
  else:
   for x in v:yield from encode(x,splices)
  yield pack(2,0,0)
 elif type(v) is str:
  b=v.encode();yield pack(3,len(b),0)+b
 else:raise AssertionError('unknown prior literal')
def model(rs):
 # Independently simulate proposed index-only native traversal, not AST fields.
 n=len(rs);r={i+1:x for i,x in enumerate(rs)}
 def child(p,b,after):
  return next((i for i in range(after+1,n+1)if r[i][0]!=6 and r[i][7:9]==(p,b)),0)
 def last(p,b):
  return next((i for i in range(n,p,-1)if r[i][0]!=6 and r[i][7:9]==(p,b)),0)
 def els(p):
  a=[i for i in range(p+1,n+1)if r[i][0]==6 and r[i][10]==p];assert len(a)<=1;return a[0]if a else 0
 def end(i):
  for _ in range(n):
   if r[i][0]<4:return r[i][2],r[i][14]
   q=last(i,2)or last(i,1 if r[i][0]==4 else 3);assert q>i;i=q
  raise AssertionError('nonterminating')
 i=child(0,0,0);expect=1;phase=0;events=[];steps=0
 while steps<3*n+1:
  if phase==0:
   assert i==expect and r[i][0]!=6;expect+=1;events.append(('enter',i))
   if r[i][0]>=4:i=child(i,1 if r[i][0]==4 else 3,i);assert i
   else:events.append(('finish',i,end(i)));phase=1
  else:
   p,b=r[i][7:9];q=child(p,b,i)
   if q:i=q;phase=0
   elif p==0:
    assert expect==n+1;return events
   elif r[p][0]==4 and b==1:
    e=els(p);events.append(('else',p,e))
    if e:
     assert e==expect;expect+=1;i=child(p,2,p);assert i;phase=0
    else:events.append(('finish',p,end(p)));i=p
   else:events.append(('finish',p,end(p)));i=p
  steps+=1
 raise AssertionError('transition bound')
def check():
 common,canonical,roots=map(Path,sys.argv[1:4]);j=read(common,H)['actual_parser_canonical_receipt']['parse'];doc=read(canonical,M);w=read(roots,E);rr={x['label']:x for x in w['actual_rows']};fs=dict(doc[1][2])['body'][1];out=[];allseen=set();allroot=0
 pos=lambda v:(v&65535,v>>16)
 oldpos=lambda a:tuple(int(dict(a[3])[k][1])for k in ('lineno','col_offset','end_lineno','end_col_offset'))
 for slot,(f,s) in enumerate(zip(fs,j['statements'],strict=True),1):
  name=dict(f[2])['name'][1];raw=bytes.fromhex(s['actual_output_hex']);assert sha(raw)==s['actual_output_sha256'];hdr=struct.unpack_from('<8Q',raw);rs=[struct.unpack_from('<16Q',raw,64+i*128)for i in range(hdr[1])];children=collections.defaultdict(list);els={};rootslots={};expected=[]
  for i,q in enumerate(rs,1):
   k,a,z,x,y,t,nl,p,b,d,owner,ss,se,sp,ep,res=q;assert res==0 and nl==z+1 and p<i
   if k==6:assert owner<i and rs[owner-1][0]==4 and owner not in els and q[7:10]==rs[owner-1][7:10] and x==y==t==0;els[owner]=i;continue
   if p:assert d==rs[p-1][9]+1 and (rs[p-1][0],b)in ((4,1),(4,2),(5,3))
   else:assert d==b==0
   children[p,b].append(i)
  def rec(ids,ns):
   assert len(ids)==len(ns)
   for i,n in zip(ids,ns,strict=True):
    q=rs[i-1];k=q[0];fields=dict(n[2]);assert n[1]==('','Assign','Return','Expr','If','While')[k] and oldpos(n)[:2]==pos(q[13]);expected.append(('enter',i))
    if k>=4:
     body=children[i,1 if k==4 else 3];otherwise=children[i,2];assert body and bool(otherwise)==(i in els)
     rec(body,fields['body'][1])
     if k==4:expected.append(('else',i,els.get(i,0)))
     rec(otherwise,fields['orelse'][1]);assert oldpos(n)[2:]==oldpos((fields['orelse'][1]or fields['body'][1])[-1])[2:]
    else:assert oldpos(n)[2:]==pos(q[14])
    end=oldpos(n)[2]|oldpos(n)[3]<<16;expected.append(('finish',i,(None,end)))
    value=fields['test'if k>=4 else 'value'];label=f'original:{name}:{i}';old=b''.join(encode(value,{}));native=bytes.fromhex(rr[label]['actual_tape_hex']);assert native[64:]==pack(1,0,0)+b''.join(encode(doc[0],{}))+old+pack(2,0,0)
    rootslots[id(value)]=(6,slot,i);allseen.add(label)
  rec(children[0,0],dict(f[2])['body'][1]);events=model(rs)
  projected=[(x[0],x[1],(None,x[2][1]))if x[0]=='finish'else x for x in events]
  assert projected==expected,(name,projected[:8],expected[:8])
  tape=list(encode(f,rootslots));payload=b''.join(tape);splices=[struct.unpack('<3Q',t)for t in tape if len(t)==24 and struct.unpack_from('<Q',t)[0]==6];assert len(splices)==len(rootslots)
  allroot+=len(splices);out.append(dict(slot=slot,name=name,statement_result_sha256=sha(raw),statement_rows=len(rs),root_splices=len(splices),literal_records=len(tape)-len(splices),payload_bytes=len(payload),payload_sha256=sha(payload),ordered_splice_row_ordinals=[x[2]for x in splices],predicted_output_bytes=64+len(payload)))
 assert allroot==len(allseen)==len(rr)==2782
 p=list(encode(doc,{id(f):(7,i+1,0)for i,f in enumerate(fs)}));b=b''.join(p)
 result=dict(status='READ_ONLY_ACTUAL_DESCRIPTOR_TOPOLOGY_AND_EXPECTED_SKELETON_REFERENCE_PASS_NOT_NATIVE',actual_source_common_raw_sha256=H,actual_module_raw_sha256=M,actual_w56_raw_sha256=E,functions=out,module=dict(records=len(p),payload_bytes=len(b),payload_sha256=sha(b),predicted_output_bytes=64+len(b),splices=126),root_splices=allroot,native_compile=False,native_execution=False,selected_input=False)
 if len(sys.argv)>4:
  with Path(sys.argv[4]).open('x')as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
 print('PASS',len(out),allroot,max(x['predicted_output_bytes']for x in out),sha(b))
if __name__=='__main__':check()
