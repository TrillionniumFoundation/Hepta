"""Author finite pure HIA ASCII template DFA table + parser source, not target machine bytes."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
prior=Path(sys.argv[1]).read_text();raw=(H/'internal.hepta').read_bytes();at=raw.index(b'17}');prefix=raw[:at];suffix=raw[at+2:];assert len(prefix)==186 and len(suffix)==300 and suffix[:1]==b'}'
s=prior.replace('x64_native_packed_source_description','x64_native_text_skeleton_ascii').replace('exports(native_source_plan)','exports(text_start,text_step,text_finish)')
# Finite exact source-character transition table; one distinct position per immutable ASCII source byte.
# Generated HIA source is the program actually executed. No native code is authored in Python.
rows=[(i+1,b) for i,b in enumerate(prefix)]+[(256+i,b) for i,b in enumerate(suffix) if i>0]
s+='fn text_lookup(pos:u64) -> (u64) effects() entry(entry)\nblock entry(pos:u64)\n  missing:u64 = const() {"value":0}\n'
prev='missing'
for i,(position,char) in enumerate(rows):
 s+=f'  p{i}:u64 = const() {{"value":{position}}}\n  b{i}:u64 = const() {{"value":{char}}}\n  c{i}:bool = compare.eq(pos,p{i})\n  a{i}:u64 = select(c{i},b{i},{prev})\n';prev=f'a{i}'
s+=f'  ret({prev})\nend\n'
# Factor represented in state as exact scaled integer (factor <<16). Decode in pure HIA using bit tests.
s+='fn text_factor(state:u64) -> (u64) effects() entry(entry)\nblock entry(state:u64)\n  z:u64 = const() {"value":0}\n';prev='z'
for i in range(31):
 s+=f'  m{i}:u64 = const() {{"value":{1<<(16+i)}}}\n  w{i}:u64 = const() {{"value":{1<<i}}}\n  masked{i}:u64 = bit.and(state,m{i})\n  yes{i}:bool = compare.ne(masked{i},z)\n  bit{i}:u64 = select(yes{i},w{i},z)\n  value{i}:u64 = bit.or({prev},bit{i})\n';prev=f'value{i}'
s+=f'  ret({prev})\nend\n'
s+=f'''fn text_start(tag:u64) -> (u64) effects() entry(entry)
block entry(tag:u64)
  expected:u64 = const() {{"value":7}}
  zero:u64 = const() {{"value":0}}
  initial:u64 = const() {{"value":1}}
  good:bool = compare.eq(tag,expected)
  result:u64 = select(good,initial,zero)
  ret(result)
end
fn text_step(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  expected:u64 = const() {{"value":7}}
  maxstate:u64 = const() {{"value":{((1<<31)-1)*65536+65535}}}
  maxascii:u64 = const() {{"value":127}}
  zero:u64 = const() {{"value":0}}
  t:bool = compare.eq(tag,expected)
  smin:bool = compare.gt(state,zero)
  smax:bool = compare.le(state,maxstate)
  bascii:bool = compare.le(byte,maxascii)
  tok:bool = bool.and(t,bascii)
  sok:bool = bool.and(smin,smax)
  valid:bool = bool.and(tok,sok)
  branch valid split(state,byte) deny()
block deny()
  refused:u64 = const() {{"value":0}}
  ret(refused)
block split(st:u64,b:u64)
  pmask:u64 = const() {{"value":65535}}
  fmask:u64 = const() {{"value":{((1<<31)-1)*65536}}}
  pos:u64 = bit.and(st,pmask)
  factor:u64 = bit.and(st,fmask)
  minprefix:u64 = const() {{"value":1}}
  maxprefix:u64 = const() {{"value":186}}
  pmin:bool = compare.ge(pos,minprefix)
  pmax:bool = compare.le(pos,maxprefix)
  isprefix:bool = bool.and(pmin,pmax)
  branch isprefix prefixcheck(pos,factor,b) decimalcheck(pos,factor,b)
block prefixcheck(pp:u64,pf:u64,pb:u64)
  pzero:u64 = const() {{"value":0}}
  pgood:bool = compare.eq(pf,pzero)
  expectedbyte:u64 = call(pp) {{"function":"text_lookup"}}
  match:bool = compare.eq(pb,expectedbyte)
  pok:bool = bool.and(pgood,match)
  branch pok prefixnext(pp) deny()
block prefixnext(pn:u64)
  pone:u64 = const() {{"value":1}}
  nextp:u64 = int.add.wrap(pn,pone)
  ret(nextp)
block decimalcheck(dp:u64,df:u64,db:u64)
  firstpos:u64 = const() {{"value":187}}
  lastpos:u64 = const() {{"value":197}}
  dmin:bool = compare.ge(dp,firstpos)
  dmax:bool = compare.le(dp,lastpos)
  isdecimal:bool = bool.and(dmin,dmax)
  branch isdecimal decdispatch(dp,df,db) suffixcheck(dp,df,db)
block decdispatch(cp:u64,cf:u64,cb:u64)
  delim:u64 = const() {{"value":125}}
  closed:bool = compare.eq(cb,delim)
  branch closed delimiter(cp,cf) digitcheck(cp,cf,cb)
block delimiter(xp:u64,xf:u64)
  start:u64 = const() {{"value":187}}
  zero2:u64 = const() {{"value":0}}
  firstdone:u64 = const() {{"value":188}}
  hasdigit:bool = compare.gt(xp,start)
  nz:bool = compare.ne(xf,zero2)
  onezero:bool = compare.eq(xp,firstdone)
  leadingok:bool = bool.or(nz,onezero)
  delimok:bool = bool.and(hasdigit,leadingok)
  branch delimok suffixstart(xf) deny()
block suffixstart(sfactor:u64)
  suffixcode:u64 = const() {{"value":257}}
  v:u64 = bit.or(sfactor,suffixcode)
  ret(v)
block digitcheck(dpos:u64,dfac:u64,dbyte:u64)
  minchar:u64 = const() {{"value":48}}
  maxchar:u64 = const() {{"value":57}}
  limitpos:u64 = const() {{"value":197}}
  startpos:u64 = const() {{"value":187}}
  dzero:u64 = const() {{"value":0}}
  digitmin:bool = compare.ge(dbyte,minchar)
  digitmax:bool = compare.le(dbyte,maxchar)
  digitok:bool = bool.and(digitmin,digitmax)
  countok:bool = compare.lt(dpos,limitpos)
  firstdigit:bool = compare.eq(dpos,startpos)
  factorzero:bool = compare.eq(dfac,dzero)
  firstempty:bool = bool.and(firstdigit,factorzero)
  later:bool = compare.gt(dpos,startpos)
  notzero:bool = compare.ne(dfac,dzero)
  laterok:bool = bool.and(later,notzero)
  leading:bool = bool.or(firstempty,laterok)
  countdigit:bool = bool.and(digitok,countok)
  accept:bool = bool.and(countdigit,leading)
  branch accept digitadd(dpos,dfac,dbyte) deny()
block digitadd(ap:u64,af:u64,ab:u64)
  digitbase:u64 = const() {{"value":48}}
  scale:u64 = const() {{"value":65536}}
  ten:u64 = const() {{"value":10}}
  maxscaled:u64 = const() {{"value":{((1<<31)-1)*65536}}}
  digit:u64 = int.sub.wrap(ab,digitbase)
  sdigit:u64 = int.mul.wrap(digit,scale)
  scaledten:u64 = int.mul.wrap(af,ten)
  newfactor:u64 = int.add.wrap(scaledten,sdigit)
  bounded:bool = compare.le(newfactor,maxscaled)
  branch bounded digitnext(ap,newfactor) deny()
block digitnext(np:u64,nf:u64)
  inc:u64 = const() {{"value":1}}
  npos:u64 = int.add.wrap(np,inc)
  nextstate:u64 = bit.or(nf,npos)
  ret(nextstate)
block suffixcheck(sp:u64,sf:u64,sb:u64)
  sfirst:u64 = const() {{"value":257}}
  slast:u64 = const() {{"value":555}}
  smin2:bool = compare.ge(sp,sfirst)
  smax2:bool = compare.le(sp,slast)
  inrange:bool = bool.and(smin2,smax2)
  branch inrange suffixmatch(sp,sf,sb) deny()
block suffixmatch(mp:u64,mf:u64,mb:u64)
  exp:u64 = call(mp) {{"function":"text_lookup"}}
  good:bool = compare.eq(mb,exp)
  branch good suffixnext(mp,mf) deny()
block suffixnext(sn:u64,sv:u64)
  sone:u64 = const() {{"value":1}}
  su:u64 = int.add.wrap(sn,sone)
  stateout:u64 = bit.or(sv,su)
  ret(stateout)
end
fn text_finish(tag:u64,state:u64,query:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,query:u64)
  wanted:u64 = const() {{"value":7}}
  maxstate:u64 = const() {{"value":{((1<<31)-1)*65536+65535}}}
  pmask:u64 = const() {{"value":65535}}
  endpos:u64 = const() {{"value":556}}
  tgood:bool = compare.eq(tag,wanted)
  sgood:bool = compare.le(state,maxstate)
  pos:u64 = bit.and(state,pmask)
  at_end:bool = compare.eq(pos,endpos)
  a:bool = bool.and(tgood,sgood)
  ok:bool = bool.and(a,at_end)
  branch ok parsed(state,query) deny()
block deny()
  refusal:u64 = const() {{"value":0}}
  ret(refusal)
block parsed(ps:u64,pq:u64)
  magic:u64 = const() {{"value":{int.from_bytes(b'HSPW0001','little')}}}
  header:u64 = const() {{"value":{int('aaaaaa4d6017a8',16)}}}
  helper:u64 = const() {{"value":{int('f4f413432032ff21',16)}}}
  outer:u64 = const() {{"value":{int('f4f423451035',16)}}}
  factor:u64 = call(ps) {{"function":"text_factor"}}
  result:u64 = call(magic,header,helper,outer,factor,pq) {{"function":"native_source_plan"}}
  ret(result)
end
''';(H/'text_skeleton.hepta').write_text(s);print('native table positions',len(rows),'source bytes',len(s.encode()))
