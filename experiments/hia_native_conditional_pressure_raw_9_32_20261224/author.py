"""Author explicit separate 9–32 row finite conditional raw grammar and native row28 stream."""
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parent
old=Path(sys.argv[1]).read_text()
s=old.replace('native_ascii_identifier_stream','native_conditional_pressure_raw_9_32').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,raw_start,raw_step,raw_event,raw_finish,lookup_start,lookup_request,lookup_step,lookup_finish,value_entry,cast_entry,compare_entry,arith_row,select_row,stream_header)')
# Exact canonical spaces/LF. All identifier roles variable. Body loop 9..32, dynamic opcode trie.
rows=[];auto=100
def fixed(start,text,end):
 global auto
 prev=start
 for i,b in enumerate(text):
  nxt=end if i==len(text)-1 else auto;auto+=1
  rows.append({'id':prev,'mode':1,'byte':b,'next':nxt,'role':0,'op':0});prev=nxt
def name(id,delimiter,nxt,role,mode=2):rows.append({'id':id,'mode':mode,'byte':delimiter,'next':nxt,'role':role,'op':0})
# Canonical LF four-u64 header, explicit v1/v2 params or v2 (*) only.
fixed(1,b'hia-asm.v',10000);rows.append({'id':10000,'mode':3,'byte':0,'next':10001,'role':0,'op':0});fixed(10001,b' hepta.hia.program.v8 ',20001)
name(20001,10,10002,1);fixed(10002,b'exports(',20002);name(20002,41,10003,2);fixed(10003,b'\nfn ',20003)
name(20003,40,20004,3)
for i in range(4):
 name(20004+i,58,10004+i,4+i);fixed(10004+i,b'u64,' if i<3 else b'u64) -> (u64) effects() entry(',20005+i if i<3 else 20008)
name(20008,41,10008,8);fixed(10008,b'\nblock ',20009);name(20009,40,20010,9)
rows.append({'id':20010,'mode':4,'byte':0,'next':20011,'role':10,'op':0})
for i in range(4):
 name(20011+i,58,10020+i,10+i);fixed(10020+i,b'u64,' if i<3 else b'u64)\n  ',20012+i if i<3 else 30000)
fixed(10009,b')\n  ',30000)
# Row start: arithmetic, unsigned compare/select, or exact signed casts/compare/select.
rows.append({'id':30000,'mode':5,'byte':0,'next':30001,'role':32,'op':0})
for ch,nxt in [(ord('u'),30002),(ord('b'),30100),(ord('i'),30200)]:rows.append({'id':30001,'mode':6,'byte':ch,'next':nxt,'role':0,'op':0})
fixed(30002,b'64 = ',30003);fixed(30100,b'ool = ',30101);fixed(30200,b'64 = ',30201)
arith=[b'int.add.wrap',b'int.sub.wrap',b'int.mul.wrap',b'bit.and',b'bit.or',b'bit.xor'];op_text=arith+[b'compare.lt',b'compare.lt',b'int.cast',b'select']
counter=40000
def opcode_trie(start,choices,end,role):
 global counter
 prefix={b'':start}
 for code,op in choices:
  for i,b in enumerate(op):
   p=op[:i];np=op[:i+1]
   if np not in prefix:prefix[np]=counter;counter+=1
   if not any(r['id']==prefix[p] and r['byte']==b for r in rows):rows.append({'id':prefix[p],'mode':6,'byte':b,'next':prefix[np],'role':0,'op':0})
  rows.append({'id':prefix[op],'mode':7,'byte':40,'next':end,'role':role,'op':code})
opcode_trie(30003,list(enumerate(arith,1)),30005,32)
name(30005,44,30006,33,8);name(30006,41,30007,34,9);fixed(30007,b'\n  ',30000)
# Unsigned compare then select, exact lexical operands; row count increments only final select.
opcode_trie(30101,[(7,b'compare.lt')],30102,32)
name(30102,44,30103,33,8);name(30103,41,30104,34,8);fixed(30104,b'\n  ',30105)
name(30105,58,30106,35,8);fixed(30106,b'u64 = ',30107);opcode_trie(30107,[(10,b'select')],30108,33)
name(30108,44,30109,36,8);name(30109,44,30110,37,8);name(30110,41,30111,38,9);fixed(30111,b'\n  ',30000)
# Signed cast A, cast B, exact compare of these typed i64 temps, then select.
opcode_trie(30201,[(9,b'int.cast')],30202,32)
name(30202,41,30203,33,8);fixed(30203,b' {"mode":"wrap"}\n  ',30204)
name(30204,58,30205,35,8);fixed(30205,b'i64 = ',30206);opcode_trie(30206,[(9,b'int.cast')],30207,33)
name(30207,41,30208,36,8);fixed(30208,b' {"mode":"wrap"}\n  ',30209)
name(30209,58,30210,39,8);fixed(30210,b'bool = ',30211);opcode_trie(30211,[(8,b'compare.lt')],30212,34)
name(30212,44,30213,40,8);name(30213,41,30214,41,8);fixed(30214,b'\n  ',30215)
name(30215,58,30216,42,8);fixed(30216,b'u64 = ',30217);opcode_trie(30217,[(10,b'select')],30218,35)
name(30218,44,30219,43,8);name(30219,44,30220,44,8);name(30220,41,30221,45,9);fixed(30221,b'\n  ',30000)
# Return only between complete semantic rows, actual native role600.
name(30004,41,10012,600);fixed(10012,b'\nend\n',61000)
meta={'schema':'hepta.experimental.conditional-pressure-v1-v2-raw-skeleton.v1','raw_cap':60000,'name_cap':128,'min_rows':9,'max_rows':32,'scope_cap':132,'rows':rows,'opcodes':[x.decode() for x in op_text],'roles':{'module':1,'export':2,'function':3,'params':[4,5,6,7],'entry':8,'block':9,'block_params':[10,11,12,13],'row_base':32,'row_stride':16,'return':600},'event_encoding':'low10 role id; kind bits10..11 name1/opcode2; start bits16..31; exclusive end bits32..47; opcode code bits48..55 on op event. zero no event, UINT64_MAX refusal.'}
(H/'grammar.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
# State fields: pos[0:16], identifier length[16:24], physical count[24:40], completed rows[40:46], flags v2, shorthand, retprefix[46:49].
PM=65535;LM=255<<16;CM=65535<<24;RM=63<<40;V2=1<<46;STAR=1<<47;RETP=1<<48;FM=V2|STAR|RETP;MAX=(1<<49)-1;CAP=60000<<24;UNIT=1<<24;LUNIT=1<<16;RUNIT=1<<40
# Lookup accepts input byte only to distinguish trie edges; regular rows match by state only.
s+='fn raw_lookup(pos:u64,byte:u64) -> (u64) effects() entry(entry)\nblock entry(pos:u64,byte:u64)\n  z:u64 = const() {"value":0}\n';prev='z'
for i,r in enumerate(rows):
 val=r['next']+(r['byte']<<16)+(r['mode']<<24)+(r['role']<<32)+(r['op']<<42);s+=f'  p{i}:u64 = const() {{"value":{r["id"]}}}\n  v{i}:u64 = const() {{"value":{val}}}\n  hitp{i}:bool = compare.eq(pos,p{i})\n'
 if r['mode'] in (6,7):
  s+=f'  b{i}:u64 = const() {{"value":{r["byte"]}}}\n  hitb{i}:bool = compare.eq(byte,b{i})\n  hit{i}:bool = bool.and(hitp{i},hitb{i})\n';h=f'hit{i}'
 else:h=f'hitp{i}'
 s+=f'  out{i}:u64 = select({h},v{i},{prev})\n';prev=f'out{i}'
s+=f'  ret({prev})\nend\n'
def extract(name,pos,width):
 global s
 s+=f'fn {name}(state:u64) -> (u64) effects() entry(entry)\nblock entry(state:u64)\n  z:u64 = const() {{"value":0}}\n';p='z'
 for i in range(width):
  s+=f'  m{i}:u64 = const() {{"value":{1<<(pos+i)}}}\n  b{i}:u64 = const() {{"value":{1<<i}}}\n  a{i}:u64 = bit.and(state,m{i})\n  ok{i}:bool = compare.ne(a{i},z)\n  v{i}:u64 = select(ok{i},b{i},z)\n  out{i}:u64 = bit.or({p},v{i})\n';p=f'out{i}'
 s+=f'  ret({p})\nend\n'
extract('raw_offset',24,16);extract('raw_len',16,8);extract('raw_rows',40,6);extract('row_role',32,10);extract('row_opcode',42,8);extract('row_mode',24,8)
s+=f'''fn raw_start(tag:u64) -> (u64) effects() entry(entry)
block entry(tag:u64)
  wanted:u64 = const() {{"value":43}}
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  ok:bool = compare.eq(tag,wanted)
  result:u64 = select(ok,one,z)
  ret(result)
end
fn raw_state(pos:u64,len:u64,count:u64,rows:u64,flags:u64) -> (u64) effects() entry(entry)
block entry(pos:u64,len:u64,count:u64,rows:u64,flags:u64)
  a:u64 = bit.or(pos,len)
  b:u64 = bit.or(a,count)
  c:u64 = bit.or(b,rows)
  d:u64 = bit.or(c,flags)
  ret(d)
end
fn raw_step(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  wanted:u64 = const() {{"value":43}}
  maxstate:u64 = const() {{"value":{MAX}}}
  mxbyte:u64 = const() {{"value":127}}
  maxcount:u64 = const() {{"value":{CAP}}}
  maxrows:u64 = const() {{"value":{32<<40}}}
  maxlen:u64 = const() {{"value":{128<<16}}}
  cm:u64 = const() {{"value":{CM}}}
  lm:u64 = const() {{"value":{LM}}}
  rm:u64 = const() {{"value":{RM}}}
  z:u64 = const() {{"value":0}}
  count:u64 = bit.and(state,cm)
  len:u64 = bit.and(state,lm)
  rows:u64 = bit.and(state,rm)
  tg:bool = compare.eq(tag,wanted)
  lo:bool = compare.gt(state,z)
  hi:bool = compare.le(state,maxstate)
  cg:bool = compare.lt(count,maxcount)
  rg:bool = compare.le(rows,maxrows)
  lg:bool = compare.le(len,maxlen)
  bg:bool = compare.le(byte,mxbyte)
  a:bool = bool.and(tg,lo)
  b:bool = bool.and(hi,cg)
  c:bool = bool.and(rg,lg)
  d:bool = bool.and(a,b)
  e:bool = bool.and(c,bg)
  ok:bool = bool.and(d,e)
  branch ok split(state,byte,count,len,rows) deny()
block deny()
  bad:u64 = const() {{"value":0}}
  ret(bad)
block split(st:u64,ch:u64,ct:u64,ln:u64,rs:u64)
  pm:u64 = const() {{"value":65535}}
  fm:u64 = const() {{"value":{FM}}}
  unit:u64 = const() {{"value":{UNIT}}}
  pos:u64 = bit.and(st,pm)
  flags:u64 = bit.and(st,fm)
  nc:u64 = int.add.wrap(ct,unit)
  row:u64 = call(pos,ch) {{"function":"raw_lookup"}}
  next:u64 = bit.and(row,pm)
  mode:u64 = call(row) {{"function":"row_mode"}}
  em:u64 = const() {{"value":16711680}}
  sc:u64 = const() {{"value":65536}}
  exp:u64 = bit.and(row,em)
  bscaled:u64 = int.mul.wrap(ch,sc)
  match:bool = compare.eq(exp,bscaled)
  m2:u64 = const() {{"value":2}}
  m8:u64 = const() {{"value":8}}
  m9:u64 = const() {{"value":9}}
  n2:bool = compare.eq(mode,m2)
  n8:bool = compare.eq(mode,m8)
  n9:bool = compare.eq(mode,m9)
  args:bool = bool.or(n8,n9)
  name:bool = bool.or(n2,args)
  branch name named(pos,ln,nc,rs,flags,ch,next,match,n9) dispatch(mode,match,pos,ln,nc,rs,flags,ch,next)
block named(np:u64,nl:u64,nc2:u64,nr:u64,nf:u64,nb:u64,nn:u64,nmatch:bool,rowend:bool)
  zero:u64 = const() {{"value":0}}
  initial:bool = compare.eq(nl,zero)
  lex:bool = call(nb,initial) {{"function":"ascii_name"}}
  branch lex addname(np,nl,nc2,nr,nf) close(nl,nc2,nr,nf,nn,nmatch,rowend)
block addname(ap:u64,al:u64,ac:u64,ar:u64,af:u64)
  limit:u64 = const() {{"value":{128<<16}}}
  inc:u64 = const() {{"value":{LUNIT}}}
  room:bool = compare.lt(al,limit)
  nlen:u64 = int.add.wrap(al,inc)
  branch room advance(ap,nlen,ac,ar,af) deny()
block close(cl:u64,cc:u64,cr:u64,cf:u64,cn:u64,cmatch:bool,crowend:bool)
  z2:u64 = const() {{"value":0}}
  ru:u64 = const() {{"value":{RUNIT}}}
  rcap:u64 = const() {{"value":{32<<40}}}
  nonempty:bool = compare.ne(cl,z2)
  room2:bool = compare.lt(cr,rcap)
  notend:bool = bool.not(crowend)
  rowok:bool = bool.or(notend,room2)
  a2:bool = bool.and(nonempty,cmatch)
  closeok:bool = bool.and(a2,rowok)
  added:u64 = int.add.wrap(cr,ru)
  newrows:u64 = select(crowend,added,cr)
  branch closeok advance(cn,z2,cc,newrows,cf) deny()
block dispatch(dm:u64,dmatch:bool,dp:u64,dl:u64,dc:u64,dr:u64,df:u64,db:u64,dn:u64)
  m5:u64 = const() {{"value":5}}
  line:bool = compare.eq(dm,m5)
  branch line line_name(dp,dl,dc,dr,df,db,dn) rest(dm,dmatch,dl,dc,dr,df,db,dn)
block line_name(lp:u64,ll:u64,lc:u64,lr:u64,lf:u64,lb:u64,ln2:u64)
  z3:u64 = const() {{"value":0}}
  first:bool = compare.eq(ll,z3)
  lex2:bool = call(lb,first) {{"function":"ascii_name"}}
  branch lex2 lineadd(lp,ll,lc,lr,lf,lb) lineclose(ll,lc,lr,lf,lb,ln2)
block lineadd(lap:u64,lal:u64,lac:u64,lar:u64,laf:u64,lab:u64)
  lim:u64 = const() {{"value":{128<<16}}}
  inc2:u64 = const() {{"value":{LUNIT}}}
  zero3:u64 = const() {{"value":0}}
  one_len:u64 = const() {{"value":{1<<16}}}
  two_len:u64 = const() {{"value":{2<<16}}}
  rbyte:u64 = const() {{"value":114}}
  ebyte:u64 = const() {{"value":101}}
  tbyte:u64 = const() {{"value":116}}
  rm2:u64 = const() {{"value":{RETP}}}
  clear_mask:u64 = const() {{"value":{FM^RETP}}}
  prefix:u64 = bit.and(laf,rm2)
  prevret:bool = compare.ne(prefix,zero3)
  firstl:bool = compare.eq(lal,zero3)
  secondl:bool = compare.eq(lal,one_len)
  thirdl:bool = compare.eq(lal,two_len)
  matchr:bool = compare.eq(lab,rbyte)
  matche:bool = compare.eq(lab,ebyte)
  matcht:bool = compare.eq(lab,tbyte)
  r0:bool = bool.and(firstl,matchr)
  r1:bool = bool.and(secondl,matche)
  r2:bool = bool.and(thirdl,matcht)
  r3:bool = bool.or(r1,r2)
  r4:bool = bool.and(prevret,r3)
  isretprefix:bool = bool.or(r0,r4)
  baseflags:u64 = bit.and(laf,clear_mask)
  retflags:u64 = bit.or(baseflags,rm2)
  nflags:u64 = select(isretprefix,retflags,baseflags)
  room3:bool = compare.lt(lal,lim)
  nlen2:u64 = int.add.wrap(lal,inc2)
  branch room3 advance(lap,nlen2,lac,lar,nflags) deny()
block lineclose(xl:u64,xc:u64,xr:u64,xf:u64,xb:u64,xn:u64)
  zero4:u64 = const() {{"value":0}}
  colon:u64 = const() {{"value":58}}
  paren:u64 = const() {{"value":40}}
  cap:u64 = const() {{"value":{32<<40}}}
  three_len:u64 = const() {{"value":{3<<16}}}
  rm3:u64 = const() {{"value":{RETP}}}
  clear2:u64 = const() {{"value":{FM^RETP}}}
  returnpos:u64 = const() {{"value":30004}}
  have:bool = compare.ne(xl,zero4)
  iscolon:bool = compare.eq(xb,colon)
  isparen:bool = compare.eq(xb,paren)
  room4:bool = compare.lt(xr,cap)
  haveops:bool = compare.ne(xr,zero4)
  retlen:bool = compare.eq(xl,three_len)
  retbits:u64 = bit.and(xf,rm3)
  retmatch:bool = compare.ne(retbits,zero4)
  a3:bool = bool.and(have,iscolon)
  destok:bool = bool.and(a3,room4)
  b3:bool = bool.and(retlen,retmatch)
  c3:bool = bool.and(isparen,haveops)
  retok:bool = bool.and(b3,c3)
  clearflags:u64 = bit.and(xf,clear2)
  ok2:bool = bool.or(destok,retok)
  next2:u64 = select(destok,xn,returnpos)
  branch ok2 advance(next2,zero4,xc,xr,clearflags) deny()
block rest(am:u64,amt:bool,alen:u64,ac2:u64,ar2:u64,af2:u64,ab:u64,an:u64)
  z5:u64 = const() {{"value":0}}
  clean:bool = compare.eq(alen,z5)
  branch clean classify(am,amt,ac2,ar2,af2,ab,an) deny()
block classify(km:u64,kmt:bool,kc:u64,kr:u64,kf:u64,kb:u64,kn:u64)
  m1:u64 = const() {{"value":1}}
  m3:u64 = const() {{"value":3}}
  m4:u64 = const() {{"value":4}}
  m6:u64 = const() {{"value":6}}
  m7:u64 = const() {{"value":7}}
  is1:bool = compare.eq(km,m1)
  is3:bool = compare.eq(km,m3)
  is4:bool = compare.eq(km,m4)
  is6:bool = compare.eq(km,m6)
  is7:bool = compare.eq(km,m7)
  trie:bool = bool.or(is6,is7)
  literal2:bool = bool.or(is1,trie)
  branch literal2 literal(kmt,kc,kr,kf,kn) special(is3,is4,kc,kr,kf,kb,kn)
block literal(lt:bool,lc2:u64,lr2:u64,lf2:u64,ln3:u64)
  z6:u64 = const() {{"value":0}}
  branch lt advance(ln3,z6,lc2,lr2,lf2) deny()
block special(sv:bool,sb:bool,sc2:u64,sr:u64,sf:u64,sch:u64,sn:u64)
  branch sv version(sc2,sr,sf,sch,sn) blocktest(sb,sc2,sr,sf,sch,sn)
block version(vc:u64,vr:u64,vf:u64,vb:u64,vn:u64)
  onechar:u64 = const() {{"value":49}}
  twochar:u64 = const() {{"value":50}}
  z7:u64 = const() {{"value":0}}
  vflag:u64 = const() {{"value":{V2}}}
  v1:bool = compare.eq(vb,onechar)
  v2:bool = compare.eq(vb,twochar)
  verok:bool = bool.or(v1,v2)
  vflags:u64 = select(v2,vflag,z7)
  actualflags:u64 = bit.or(vf,vflags)
  branch verok advance(vn,z7,vc,vr,actualflags) deny()
block blocktest(bg2:bool,bc:u64,br:u64,bf:u64,bb:u64,bn:u64)
  branch bg2 blockchoice(bc,br,bf,bb,bn) deny()
block blockchoice(bcc:u64,brr:u64,bff:u64,bch:u64,bnn:u64)
  star:u64 = const() {{"value":42}}
  vflag2:u64 = const() {{"value":{V2}}}
  sflag:u64 = const() {{"value":{STAR}}}
  starpos:u64 = const() {{"value":10009}}
  z8:u64 = const() {{"value":0}}
  lenone:u64 = const() {{"value":{LUNIT}}}
  onebool:bool = const() {{"value":true}}
  isstar:bool = compare.eq(bch,star)
  vb2:u64 = bit.and(bff,vflag2)
  v2ok:bool = compare.ne(vb2,z8)
  shorthand:bool = bool.and(isstar,v2ok)
  lexname:bool = call(bch,onebool) {{"function":"ascii_name"}}
  ok3:bool = bool.or(shorthand,lexname)
  nflags2:u64 = bit.or(bff,sflag)
  flags2:u64 = select(shorthand,nflags2,bff)
  pos2:u64 = select(shorthand,starpos,bnn)
  len2:u64 = select(shorthand,z8,lenone)
  branch ok3 advance(pos2,len2,bcc,brr,flags2) deny()
block advance(qp:u64,ql:u64,qc:u64,qr:u64,qf:u64)
  out:u64 = call(qp,ql,qc,qr,qf) {{"function":"raw_state"}}
  ret(out)
end
fn raw_finish(tag:u64,state:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64)
  wanted:u64 = const() {{"value":43}}
  maxstate:u64 = const() {{"value":{MAX}}}
  pm:u64 = const() {{"value":65535}}
  lm:u64 = const() {{"value":{LM}}}
  cm:u64 = const() {{"value":{CM}}}
  rm:u64 = const() {{"value":{RM}}}
  retmask:u64 = const() {{"value":{RETP}}}
  cap:u64 = const() {{"value":{CAP}}}
  maxrows:u64 = const() {{"value":{32<<40}}}
  minrows:u64 = const() {{"value":{9<<40}}}
  z:u64 = const() {{"value":0}}
  end:u64 = const() {{"value":61000}}
  tg:bool = compare.eq(tag,wanted)
  hi:bool = compare.le(state,maxstate)
  pos:u64 = bit.and(state,pm)
  len:u64 = bit.and(state,lm)
  count:u64 = bit.and(state,cm)
  rows:u64 = bit.and(state,rm)
  rp:u64 = bit.and(state,retmask)
  pg:bool = compare.eq(pos,end)
  lg:bool = compare.eq(len,z)
  c0:bool = compare.gt(count,z)
  c1:bool = compare.le(count,cap)
  r0:bool = compare.ge(rows,minrows)
  r1:bool = compare.le(rows,maxrows)
  clean:bool = compare.eq(rp,z)
  a:bool = bool.and(tg,hi)
  b:bool = bool.and(pg,lg)
  c:bool = bool.and(c0,c1)
  d:bool = bool.and(r0,r1)
  e:bool = bool.and(a,b)
  f:bool = bool.and(c,d)
  g:bool = bool.and(e,f)
  ok:bool = bool.and(g,clean)
  n:u64 = call(state) {{"function":"raw_rows"}}
  result:u64 = select(ok,n,z)
  ret(result)
end
fn raw_event(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  wanted:u64 = const() {{"value":44}}
  rawtag:u64 = const() {{"value":43}}
  z:u64 = const() {{"value":0}}
  tg:bool = compare.eq(tag,wanted)
  nxt:u64 = call(rawtag,state,byte) {{"function":"raw_step"}}
  sg:bool = compare.ne(nxt,z)
  ok:bool = bool.and(tg,sg)
  branch ok detect(state,byte) deny()
block deny()
  bad:u64 = const() {{"value":18446744073709551615}}
  ret(bad)
block detect(ds:u64,db:u64)
  pm:u64 = const() {{"value":65535}}
  pos:u64 = bit.and(ds,pm)
  row:u64 = call(pos,db) {{"function":"raw_lookup"}}
  mode:u64 = call(row) {{"function":"row_mode"}}
  role:u64 = call(row) {{"function":"row_role"}}
  op:u64 = call(row) {{"function":"row_opcode"}}
  m2:u64 = const() {{"value":2}}
  m5:u64 = const() {{"value":5}}
  m7:u64 = const() {{"value":7}}
  m8:u64 = const() {{"value":8}}
  m9:u64 = const() {{"value":9}}
  colon:u64 = const() {{"value":58}}
  is2:bool = compare.eq(mode,m2)
  is5:bool = compare.eq(mode,m5)
  is7:bool = compare.eq(mode,m7)
  is8:bool = compare.eq(mode,m8)
  is9:bool = compare.eq(mode,m9)
  iscolon:bool = compare.eq(db,colon)
  isdest:bool = bool.and(is5,iscolon)
  args:bool = bool.or(is8,is9)
  regular:bool = bool.or(is2,args)
  names:bool = bool.or(regular,isdest)
  branch is7 opemit(ds,op,role) namecheck(names,ds,db,role,isdest,args)
block opemit(o_state:u64,o_code:u64,o_role:u64)
  o_word:u64 = call(o_state,o_code,o_role) {{"function":"opcode_event"}}
  ret(o_word)
block namecheck(nok:bool,ns:u64,nb:u64,nr:u64,nd:bool,na:bool)
  zero:u64 = const() {{"value":0}}
  len:u64 = call(ns) {{"function":"raw_len"}}
  empty:bool = compare.eq(len,zero)
  lex:bool = call(nb,empty) {{"function":"ascii_name"}}
  nonlex:bool = bool.not(lex)
  nonempty:bool = bool.not(empty)
  a:bool = bool.and(nok,nonlex)
  good:bool = bool.and(a,nonempty)
  branch good name_event(ns,nr,nd,na,len) nomark()
block nomark()
  no:u64 = const() {{"value":0}}
  ret(no)
block name_event(es:u64,er:u64,ed:bool,ea:bool,el:u64)
  three:u64 = const() {{"value":16}}
  kname:u64 = const() {{"value":1024}}
  sscale:u64 = const() {{"value":65536}}
  escale:u64 = const() {{"value":4294967296}}
  n:u64 = call(es) {{"function":"raw_rows"}}
  offset:u64 = call(es) {{"function":"raw_offset"}}
  start:u64 = int.sub.wrap(offset,el)
  dynamic:bool = bool.or(ed,ea)
  shift:u64 = int.mul.wrap(n,three)
  roleplus:u64 = int.add.wrap(er,shift)
  roleout:u64 = select(dynamic,roleplus,er)
  a0:u64 = int.mul.wrap(start,sscale)
  a1:u64 = int.mul.wrap(offset,escale)
  h:u64 = bit.or(roleout,kname)
  x:u64 = bit.or(h,a0)
  result:u64 = bit.or(x,a1)
  ret(result)
end
fn opcode_event(os:u64,op:u64,base:u64) -> (u64) effects() entry(entry)
block entry(os:u64,op:u64,base:u64)
  one:u64 = const() {{"value":1}}
  three:u64 = const() {{"value":3}}
  five:u64 = const() {{"value":5}}
  seven:u64 = const() {{"value":7}}
  eight:u64 = const() {{"value":8}}
  nine:u64 = const() {{"value":9}}
  ten:u64 = const() {{"value":10}}
  long:u64 = const() {{"value":12}}
  shortand:u64 = const() {{"value":7}}
  shortor:u64 = const() {{"value":6}}
  stride:u64 = const() {{"value":16}}
  kind:u64 = const() {{"value":2048}}
  sscale:u64 = const() {{"value":65536}}
  escale:u64 = const() {{"value":4294967296}}
  opscale:u64 = const() {{"value":281474976710656}}
  n:u64 = call(os) {{"function":"raw_rows"}}
  shift:u64 = int.mul.wrap(n,stride)
  role:u64 = int.add.wrap(base,shift)
  off:u64 = call(os) {{"function":"raw_offset"}}
  islong:bool = compare.le(op,three)
  isor:bool = compare.eq(op,five)
  iscmp:bool = compare.eq(op,seven)
  iscmp2:bool = compare.eq(op,eight)
  cmp:bool = bool.or(iscmp,iscmp2)
  cast:bool = compare.eq(op,nine)
  sel:bool = compare.eq(op,ten)
  sh:u64 = select(isor,shortor,shortand)
  arlen:u64 = select(islong,long,sh)
  c1:u64 = select(cmp,ten,arlen)
  c2:u64 = select(cast,eight,c1)
  len:u64 = select(sel,shortor,c2)
  start:u64 = int.sub.wrap(off,len)
  a:u64 = int.mul.wrap(start,sscale)
  b:u64 = int.mul.wrap(off,escale)
  c:u64 = int.mul.wrap(op,opscale)
  h:u64 = bit.or(role,kind)
  x:u64 = bit.or(h,a)
  y:u64 = bit.or(x,b)
  result:u64 = bit.or(y,c)
  ret(result)
end
'''''''''
# Explicit new 132-name scope; same corrected prior bodies except exact field geometry.
prev=Path(sys.argv[2]).read_text()
st=prev.index('fn lookup_ok(');en=prev.index('fn value_entry(',st)
lookup=prev[st:en]
assert lookup.count('chars:u64 = const() {"value":128}')==1
extract('lookup_count',8,8);extract('lookup_progress',16,8);extract('lookup_match',24,8)
for a,b in [('wanted:u64 = const() {"value":41}','wanted:u64 = const() {"value":45}'),('max:u64 = const() {"value":36}','max:u64 = const() {"value":132}'),('k:u64 = const() {"value":36}','k:u64 = const() {"value":132}'),(str(0x4c36000000000000),str(0x4c84000000000000)),('hm:u64 = const() {"value":18446744073575333888}',f'hm:u64 = const() {{"value":{((1<<64)-1)^((1<<33)-1)}}}'),('ms:u64 = const() {"value":67108864}','ms:u64 = const() {"value":4294967296}'),('mm:u64 = const() {"value":67108864}','mm:u64 = const() {"value":4294967296}'),('pinc:u64 = const() {"value":16384}','pinc:u64 = const() {"value":65536}'),('mscale:u64 = const() {"value":1048576}','mscale:u64 = const() {"value":16777216}')]:
 assert a in lookup,a
 lookup=lookup.replace(a,b)
assert lookup.count('chars:u64 = const() {"value":128}')==1
s+=lookup
(H/'raw-prefix.hia-fragment').write_text(s)
