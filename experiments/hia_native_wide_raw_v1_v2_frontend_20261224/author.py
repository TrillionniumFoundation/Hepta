"""Author explicit finite canonical one-function v1/v2 raw grammar and native descriptor pipeline."""
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parent
old=Path(sys.argv[1]).read_text()
s=old.replace('native_ascii_identifier_stream','native_wide_raw_frontend').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,raw_start,raw_step,raw_event,raw_finish,lookup_start,lookup_request,lookup_step,lookup_finish,row_word,descriptor_word)')
# Exact canonical spaces/LF. All identifier roles variable. Body loop 1..8, dynamic opcode trie.
rows=[];auto=100
def fixed(start,text,end):
 global auto
 prev=start
 for i,b in enumerate(text):
  nxt=end if i==len(text)-1 else auto;auto+=1
  rows.append({'id':prev,'mode':1,'byte':b,'next':nxt,'role':0,'op':0});prev=nxt
def name(id,delimiter,nxt,role,mode=2):rows.append({'id':id,'mode':mode,'byte':delimiter,'next':nxt,'role':role,'op':0})
# Header version special mode3 ('1' or '2').
fixed(1,b'hia-asm.v',10000);rows.append({'id':10000,'mode':3,'byte':0,'next':10001,'role':0,'op':0});fixed(10001,b' hepta.hia.program.v8 ',20001)
name(20001,10,10002,1);fixed(10002,b'exports(',20002);name(20002,41,10003,2);fixed(10003,b'\nfn ',20003)
name(20003,40,20004,3);name(20004,58,10004,4);fixed(10004,b'u64,',20005);name(20005,58,10005,5);fixed(10005,b'u64) -> (u64) effects() entry(',20006)
name(20006,41,10006,6);fixed(10006,b'\nblock ',20007);name(20007,40,20008,7)
# Block start choice mode4, '*' allowed only v2, otherwise first char of explicit param0.
rows.append({'id':20008,'mode':4,'byte':0,'next':20009,'role':8,'op':0})
name(20009,58,10007,8);fixed(10007,b'u64,',20010);name(20010,58,10008,9);fixed(10008,b'u64)\n  ',30000)
fixed(10009,b')\n  ',30000)
# Line name special (dest ':', literal ret '(') mode5; op trie after destination.
rows.append({'id':30000,'mode':5,'byte':0,'next':10010,'role':10,'op':0});fixed(10010,b'u64 = ',30001)
# Dynamic op trie edge only valid literal byte. Mode6 nonterminal, mode7 terminal '(' (native opcode event).
ops=[b'int.add.wrap',b'int.sub.wrap',b'int.mul.wrap',b'bit.and',b'bit.or',b'bit.xor'];prefix={b'':30001};nextid=31000
for code,op in enumerate(ops,1):
 for i,b in enumerate(op):
  p=op[:i];np=op[:i+1]
  if np not in prefix:prefix[np]=nextid;nextid+=1
  if not any(r['id']==prefix[p] and r['byte']==b for r in rows):rows.append({'id':prefix[p],'mode':6,'byte':b,'next':prefix[np],'role':0,'op':0})
 rows.append({'id':prefix[op],'mode':7,'byte':40,'next':30002,'role':0,'op':code})
name(30002,44,30003,11,mode=8);name(30003,41,10011,12,mode=9);fixed(10011,b'\n  ',30000)
name(30004,41,10012,34);fixed(10012,b'\nend\n',61000)
meta={'schema':'hepta.experimental.wide-v1-v2-raw-skeleton.v1','raw_cap':8192,'name_cap':128,'max_ops':8,'rows':rows,'opcodes':[x.decode() for x in ops],'roles':{'module':1,'export':2,'function':3,'param0':4,'param1':5,'entry':6,'block':7,'block_param0':8,'block_param1':9,'row0_dest':10,'row0_arg0':11,'row0_arg1':12,'return':34},'event_encoding':'low8 role id; kind bits8..15 name1/opcode2; start bits16..29; exclusive end bits32..45; opcode code bits48..55 on op event. zero no event, UINT64_MAX refusal.'}
(H/'grammar.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
# State fields: pos[0:16], identifier length[16:24], physical count[24:38], completed rows[38:42], flags v2, shorthand, retprefix[42:45].
PM=65535;LM=255<<16;CM=16383<<24;RM=15<<38;V2=1<<42;STAR=1<<43;RETP=1<<44;FM=V2|STAR|RETP;MAX=(1<<45)-1;CAP=8192<<24;UNIT=1<<24;LUNIT=1<<16;RUNIT=1<<38
# Lookup accepts input byte only to distinguish trie edges; regular rows match by state only.
s+='fn raw_lookup(pos:u64,byte:u64) -> (u64) effects() entry(entry)\nblock entry(pos:u64,byte:u64)\n  z:u64 = const() {"value":0}\n';prev='z'
for i,r in enumerate(rows):
 val=r['next']+(r['byte']<<16)+(r['mode']<<24)+(r['role']<<32)+(r['op']<<40);s+=f'  p{i}:u64 = const() {{"value":{r["id"]}}}\n  v{i}:u64 = const() {{"value":{val}}}\n  hitp{i}:bool = compare.eq(pos,p{i})\n'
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
extract('raw_offset',24,14);extract('raw_len',16,8);extract('raw_rows',38,4);extract('row_role',32,8);extract('row_opcode',40,8);extract('row_mode',24,8)
s+=f'''fn raw_start(tag:u64) -> (u64) effects() entry(entry)
block entry(tag:u64)
  wanted:u64 = const() {{"value":28}}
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
  wanted:u64 = const() {{"value":28}}
  maxstate:u64 = const() {{"value":{MAX}}}
  mxbyte:u64 = const() {{"value":127}}
  maxcount:u64 = const() {{"value":{CAP}}}
  maxrows:u64 = const() {{"value":{8<<38}}}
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
  rcap:u64 = const() {{"value":{8<<38}}}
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
  cap:u64 = const() {{"value":{8<<38}}}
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
  wanted:u64 = const() {{"value":28}}
  maxstate:u64 = const() {{"value":{MAX}}}
  pm:u64 = const() {{"value":65535}}
  lm:u64 = const() {{"value":{LM}}}
  cm:u64 = const() {{"value":{CM}}}
  rm:u64 = const() {{"value":{RM}}}
  retmask:u64 = const() {{"value":{RETP}}}
  cap:u64 = const() {{"value":{CAP}}}
  maxrows:u64 = const() {{"value":{8<<38}}}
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
  r0:bool = compare.gt(rows,z)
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
  wanted:u64 = const() {{"value":29}}
  rawtag:u64 = const() {{"value":28}}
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
  branch is7 opemit(ds,op) namecheck(names,ds,db,role,isdest,args)
block opemit(o_state:u64,o_code:u64)
  o_word:u64 = call(o_state,o_code) {{"function":"opcode_event"}}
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
  three:u64 = const() {{"value":3}}
  kname:u64 = const() {{"value":256}}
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
fn opcode_event(os:u64,op:u64) -> (u64) effects() entry(entry)
block entry(os:u64,op:u64)
  one:u64 = const() {{"value":1}}
  three:u64 = const() {{"value":3}}
  long:u64 = const() {{"value":12}}
  shortand:u64 = const() {{"value":7}}
  shortxor:u64 = const() {{"value":7}}
  shortor:u64 = const() {{"value":6}}
  five:u64 = const() {{"value":5}}
  kind:u64 = const() {{"value":512}}
  sscale:u64 = const() {{"value":65536}}
  escale:u64 = const() {{"value":4294967296}}
  opscale:u64 = const() {{"value":281474976710656}}
  n:u64 = call(os) {{"function":"raw_rows"}}
  role:u64 = int.add.wrap(n,one)
  off:u64 = call(os) {{"function":"raw_offset"}}
  islong:bool = compare.le(op,three)
  isor:bool = compare.eq(op,five)
  sh:u64 = select(isor,shortor,shortand)
  len:u64 = select(islong,long,sh)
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
'''
# Note int.add.wrap, int.sub.wrap, int.mul.wrap all 12 bytes. bit.and/xor7, bit.or6.

# Ten visible slots, caller-relayed exact raw pairs. Separate from original #1713 five-scope all-pair profile.
LMARK=0x4c4b000000000000;LIM=10;LCM=15<<8;LPM=15<<12;LMM=15<<16;LMD=1<<20
extract('lookup_count',8,4);extract('lookup_progress',12,4);extract('lookup_match',16,4)
s+=f'''fn lookup_ok(state:u64) -> (bool) effects() entry(entry)
block entry(state:u64)
  mark:u64 = const() {{"value":{LMARK}}}
  hm:u64 = const() {{"value":{((1<<64)-1)^((1<<21)-1)}}}
  cm:u64 = const() {{"value":255}}
  zero:u64 = const() {{"value":0}}
  max:u64 = const() {{"value":10}}
  chars:u64 = const() {{"value":128}}
  high:u64 = bit.and(state,hm)
  fixed:bool = compare.eq(high,mark)
  count:u64 = call(state) {{"function":"lookup_count"}}
  progress:u64 = call(state) {{"function":"lookup_progress"}}
  match:u64 = call(state) {{"function":"lookup_match"}}
  cand:u64 = bit.and(state,cm)
  cg:bool = compare.le(count,max)
  pg:bool = compare.le(progress,count)
  mg:bool = compare.le(match,progress)
  cl:bool = compare.gt(cand,zero)
  ch:bool = compare.le(cand,chars)
  a:bool = bool.and(cg,pg)
  b:bool = bool.and(cl,ch)
  c:bool = bool.and(mg,fixed)
  d:bool = bool.and(a,b)
  ok:bool = bool.and(c,d)
  ret(ok)
end
fn lookup_start(tag:u64,mode:u64,count:u64,candidate:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,mode:u64,count:u64,candidate:u64)
  wanted:u64 = const() {{"value":30}}
  oldtag:u64 = const() {{"value":21}}
  one:u64 = const() {{"value":1}}
  z:u64 = const() {{"value":0}}
  k:u64 = const() {{"value":10}}
  mark:u64 = const() {{"value":{LMARK}}}
  cs:u64 = const() {{"value":256}}
  ms:u64 = const() {{"value":1048576}}
  tg:bool = compare.eq(tag,wanted)
  mg:bool = compare.le(mode,one)
  cg:bool = compare.le(count,k)
  len:u64 = call(oldtag,candidate) {{"function":"lex_finish"}}
  lg:bool = compare.ne(len,z)
  a:bool = bool.and(tg,mg)
  b:bool = bool.and(cg,lg)
  ok:bool = bool.and(a,b)
  cscaled:u64 = int.mul.wrap(count,cs)
  mscaled:u64 = int.mul.wrap(mode,ms)
  x:u64 = bit.or(mark,cscaled)
  y:u64 = bit.or(x,mscaled)
  result:u64 = bit.or(y,len)
  out:u64 = select(ok,result,z)
  ret(out)
end
fn lookup_request(tag:u64,state:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64)
  wanted:u64 = const() {{"value":30}}
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  tg:bool = compare.eq(tag,wanted)
  sg:bool = call(state) {{"function":"lookup_ok"}}
  count:u64 = call(state) {{"function":"lookup_count"}}
  progress:u64 = call(state) {{"function":"lookup_progress"}}
  more:bool = compare.lt(progress,count)
  a:bool = bool.and(tg,sg)
  ok:bool = bool.and(a,more)
  next:u64 = int.add.wrap(progress,one)
  result:u64 = select(ok,next,z)
  ret(result)
end
fn lookup_step(tag:u64,state:u64,slot_lex:u64,pair:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,slot_lex:u64,pair:u64)
  ptag:u64 = const() {{"value":22}}
  ltag:u64 = const() {{"value":21}}
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  two:u64 = const() {{"value":2}}
  lm:u64 = const() {{"value":255}}
  rm:u64 = const() {{"value":65280}}
  scale:u64 = const() {{"value":256}}
  req:u64 = call(tag,state) {{"function":"lookup_request"}}
  eqres:u64 = call(ptag,pair) {{"function":"pair_finish"}}
  slen:u64 = call(ltag,slot_lex) {{"function":"lex_finish"}}
  left:u64 = bit.and(pair,lm)
  right:u64 = bit.and(pair,rm)
  cand:u64 = bit.and(state,lm)
  cscaled:u64 = int.mul.wrap(cand,scale)
  a:bool = compare.ne(req,z)
  validleft:bool = compare.ne(slen,z)
  lg:bool = compare.eq(left,slen)
  rg:bool = compare.eq(right,cscaled)
  e:bool = compare.eq(eqres,one)
  ne:bool = compare.eq(eqres,two)
  match:u64 = call(state) {{"function":"lookup_match"}}
  empty:bool = compare.eq(match,z)
  ematch:bool = bool.and(e,empty)
  outcome:bool = bool.or(ematch,ne)
  b:bool = bool.and(validleft,lg)
  c:bool = bool.and(rg,outcome)
  d:bool = bool.and(a,b)
  ok:bool = bool.and(c,d)
  branch ok advance(state,req,ematch) deny()
block deny()
  bad:u64 = const() {{"value":0}}
  ret(bad)
block advance(st:u64,slot:u64,found:bool)
  z2:u64 = const() {{"value":0}}
  pinc:u64 = const() {{"value":4096}}
  mscale:u64 = const() {{"value":65536}}
  chosen:u64 = select(found,slot,z2)
  added:u64 = int.mul.wrap(chosen,mscale)
  next:u64 = int.add.wrap(st,pinc)
  result:u64 = bit.or(next,added)
  ret(result)
end
fn lookup_finish(tag:u64,state:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64)
  wanted:u64 = const() {{"value":30}}
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  max:u64 = const() {{"value":10}}
  mm:u64 = const() {{"value":1048576}}
  tg:bool = compare.eq(tag,wanted)
  shape:bool = call(state) {{"function":"lookup_ok"}}
  count:u64 = call(state) {{"function":"lookup_count"}}
  progress:u64 = call(state) {{"function":"lookup_progress"}}
  match:u64 = call(state) {{"function":"lookup_match"}}
  mode:u64 = bit.and(state,mm)
  resolve:bool = compare.ne(mode,z)
  complete:bool = compare.eq(count,progress)
  absent:bool = compare.eq(match,z)
  room:bool = compare.lt(count,max)
  fresh:bool = bool.and(absent,room)
  next:u64 = int.add.wrap(count,one)
  def:u64 = select(fresh,next,z)
  val:u64 = select(resolve,match,def)
  a:bool = bool.and(tg,shape)
  ok:bool = bool.and(a,complete)
  result:u64 = select(ok,val,z)
  ret(result)
end
fn row_word(tag:u64,index:u64,opcode:u64,lhs:u64,rhs:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,index:u64,opcode:u64,lhs:u64,rhs:u64)
  wanted:u64 = const() {{"value":31}}
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  two:u64 = const() {{"value":2}}
  six:u64 = const() {{"value":6}}
  seven:u64 = const() {{"value":7}}
  eight:u64 = const() {{"value":8}}
  rs:u64 = const() {{"value":128}}
  tg:bool = compare.eq(tag,wanted)
  ix:bool = compare.le(index,seven)
  olo:bool = compare.ge(opcode,one)
  ohi:bool = compare.le(opcode,six)
  visible:u64 = int.add.wrap(index,two)
  ll:bool = compare.ge(lhs,one)
  lh:bool = compare.le(lhs,visible)
  rl:bool = compare.ge(rhs,one)
  rh:bool = compare.le(rhs,visible)
  lgood:bool = bool.and(ll,lh)
  rgood:bool = bool.and(rl,rh)
  ab:bool = bool.and(tg,ix)
  cd:bool = bool.and(olo,ohi)
  ef:bool = bool.and(lgood,rgood)
  ac:bool = bool.and(ab,cd)
  ok:bool = bool.and(ac,ef)
  l0:u64 = int.sub.wrap(lhs,one)
  r0:u64 = int.sub.wrap(rhs,one)
  ls:u64 = int.mul.wrap(l0,eight)
  rr:u64 = int.mul.wrap(r0,rs)
  x:u64 = bit.or(opcode,ls)
  y:u64 = bit.or(x,rr)
  wp:u64 = int.add.wrap(y,one)
  result:u64 = select(ok,wp,z)
  ret(result)
end
fn row_valid(index:u64,count:u64,word:u64) -> (bool) effects() entry(entry)
block entry(index:u64,count:u64,word:u64)
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  two:u64 = const() {{"value":2}}
  six:u64 = const() {{"value":6}}
  max:u64 = const() {{"value":2048}}
  opm:u64 = const() {{"value":7}}
  lm:u64 = const() {{"value":120}}
  rm:u64 = const() {{"value":1920}}
  ls:u64 = const() {{"value":8}}
  rs:u64 = const() {{"value":128}}
  active:bool = compare.lt(index,count)
  empty:bool = compare.eq(word,z)
  lo:bool = compare.ge(word,one)
  hi:bool = compare.le(word,max)
  row:u64 = int.sub.wrap(word,one)
  op:u64 = bit.and(row,opm)
  left:u64 = bit.and(row,lm)
  right:u64 = bit.and(row,rm)
  visible:u64 = int.add.wrap(index,two)
  lmax:u64 = int.mul.wrap(visible,ls)
  rmax:u64 = int.mul.wrap(visible,rs)
  op_lo:bool = compare.ge(op,one)
  op_hi:bool = compare.le(op,six)
  lg:bool = compare.lt(left,lmax)
  rg:bool = compare.lt(right,rmax)
  a:bool = bool.and(lo,hi)
  b:bool = bool.and(op_lo,op_hi)
  c:bool = bool.and(lg,rg)
  d:bool = bool.and(a,b)
  valid:bool = bool.and(c,d)
  result:bool = select(active,valid,empty)
  ret(result)
end
fn descriptor_word(tag:u64,count:u64,retarg:u64,r0:u64,r1:u64,r2:u64,r3:u64,r4:u64,r5:u64,r6:u64,r7:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,count:u64,retarg:u64,r0:u64,r1:u64,r2:u64,r3:u64,r4:u64,r5:u64,r6:u64,r7:u64,selector:u64)
  wanted:u64 = const() {{"value":31}}
  z:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  two:u64 = const() {{"value":2}}
  eight:u64 = const() {{"value":8}}
  tg:bool = compare.eq(tag,wanted)
  clo:bool = compare.ge(count,one)
  chi:bool = compare.le(count,eight)
  mxret:u64 = int.add.wrap(count,two)
  rlo:bool = compare.ge(retarg,one)
  rhi:bool = compare.le(retarg,mxret)
  sg:bool = compare.le(selector,one)
  a:bool = bool.and(tg,sg)
  b:bool = bool.and(clo,chi)
  c:bool = bool.and(rlo,rhi)
  d:bool = bool.and(a,b)
  base:bool = bool.and(c,d)
'''
p='base'
for i in range(8):
 s+=f'  ix{i}:u64 = const() {{"value":{i}}}\n  ok{i}:bool = call(ix{i},count,r{i}) {{"function":"row_valid"}}\n  chk{i}:bool = bool.and({p},ok{i})\n';p=f'chk{i}'
s+=f'  branch {p} pack(count,retarg,r0,r1,r2,r3,r4,r5,r6,r7,selector) deny()\nblock deny()\n  bad:u64 = const() {{"value":18446744073709551615}}\n  ret(bad)\nblock pack(n:u64,retv:u64,p0:u64,p1:u64,p2:u64,p3:u64,p4:u64,p5:u64,p6:u64,p7:u64,q:u64)\n  zero:u64 = const() {{"value":0}}\n  unit:u64 = const() {{"value":1}}\n  ret_scale:u64 = const() {{"value":16}}\n  rv:u64 = int.sub.wrap(retv,unit)\n  rt:u64 = int.mul.wrap(rv,ret_scale)\n  header:u64 = bit.or(n,rt)\n'
lo='header';hi='zero'
for i in range(8):
 scale=1<<(8+11*i if i<5 else 11*(i-5))
 s+=f'  sc{i}:u64 = const() {{"value":{scale}}}\n  empty{i}:bool = compare.eq(p{i},zero)\n  raw{i}:u64 = int.sub.wrap(p{i},unit)\n  valid{i}:u64 = select(empty{i},zero,raw{i})\n  scaled{i}:u64 = int.mul.wrap(valid{i},sc{i})\n'
 if i<5:s+=f'  lo{i}:u64 = bit.or({lo},scaled{i})\n';lo=f'lo{i}'
 else:s+=f'  hi{i}:u64 = bit.or({hi},scaled{i})\n';hi=f'hi{i}'
s+=f'  low:bool = compare.eq(q,zero)\n  result:u64 = select(low,{lo},{hi})\n  ret(result)\nend\n'
(H/'front.hepta').write_text(s);print('raw rows',len(rows),'bytes',len(s.encode()))
