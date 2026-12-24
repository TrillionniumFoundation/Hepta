"""Author finite token-level pure HIA ASCII source transition table; no target instructions."""
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parent;prior=Path(sys.argv[1]).read_text();raw=(H/'internal-v2.hepta').read_bytes();at=raw.index(b'17\n');assert at==165
pattern=raw[:at]+b'\0'+raw[at+2:];rows=[];i=0;line_start=True;need_hany=True;token=-1;last_sep=True
# Modes: 1 literal,2 mandatory horizontal,3 optional horizontal then match first token byte,
# 4 line boundary (optional trailing HWS, LF or CRLF),5 pending CR requires LF.
while i<len(pattern):
 b=pattern[i]
 if b in (32,9):
  j=i
  while j<len(pattern) and pattern[j] in (32,9):j+=1
  if not line_start and j<len(pattern) and pattern[j]!=10:rows.append({'mode':2,'expected':0,'source_position':i,'token':None});need_hany=True;last_sep=True
  i=j;continue
 if b==10:
  rows.append({'mode':4,'expected':10,'source_position':i,'token':None});rows.append({'mode':5,'expected':10,'source_position':i,'token':None});line_start=True;need_hany=True;last_sep=True;i+=1;continue
 if last_sep:token+=1;last_sep=False
 if b==0:
  rows.append({'mode':6,'expected':0,'source_position':i,'token':token,'id':60000});need_hany=False;line_start=False;i+=1;continue
 rows.append({'mode':3 if need_hany else 1,'expected':b,'source_position':i,'token':token});need_hany=False;line_start=False;i+=1
j=1
for r in rows:
 if 'id' not in r:r['id']=j;j+=1
for k,r in enumerate(rows):
 nxt=rows[k+1]['id'] if k+1<len(rows) else 61000
 if r['mode']==4:
  assert rows[k+1]['mode']==5 and rows[k+1]['id']==r['id']+1;nxt=rows[k+2]['id'] if k+2<len(rows) else 61000
 r['next']=nxt
 assert r['id']<60000 or r['id']==60000
metadata={'schema':'hia.experimental.exact-two-function-v2-convenience-ascii-table.v1','source_bytes':len(raw),'pattern_bytes':len(pattern),'modes':{'literal':1,'required_hspace':2,'optional_hspace_then_literal':3,'line_end_LF_or_CRLF':4,'CR_pending_LF':5,'decimal_entry':6},'state_rows':rows,'token_count':token+1,'decimal_entry':60000,'decimal_last':60010,'decimal_next':next(r['next'] for r in rows if r['mode']==6),'final_state':61000,'max_physical_bytes':1024}
(H/'grammar.json').write_text(json.dumps(metadata,sort_keys=True,separators=(',',':')))
s=prior.replace('x64_native_packed_source_description','x64_native_v2_convenience_skeleton').replace('exports(native_source_plan)','exports(token_start,token_step,token_finish)')
s+='fn token_lookup(pos:u64) -> (u64) effects() entry(entry)\nblock entry(pos:u64)\n  missing:u64 = const() {"value":0}\n';prev='missing'
for k,r in enumerate(x for x in rows if x['mode']!=6):
 v=r['next']+(r['expected']<<16)+(r['mode']<<24);s+=f'  p{k}:u64 = const() {{"value":{r["id"]}}}\n  b{k}:u64 = const() {{"value":{v}}}\n  c{k}:bool = compare.eq(pos,p{k})\n  a{k}:u64 = select(c{k},b{k},{prev})\n';prev=f'a{k}'
s+=f'  ret({prev})\nend\n'
s+='fn token_factor(state:u64) -> (u64) effects() entry(entry)\nblock entry(state:u64)\n  z:u64 = const() {"value":0}\n';prev='z'
for k in range(31):
 s+=f'  m{k}:u64 = const() {{"value":{1<<(16+k)}}}\n  w{k}:u64 = const() {{"value":{1<<k}}}\n  masked{k}:u64 = bit.and(state,m{k})\n  yes{k}:bool = compare.ne(masked{k},z)\n  bit{k}:u64 = select(yes{k},w{k},z)\n  value{k}:u64 = bit.or({prev},bit{k})\n';prev=f'value{k}'
s+=f'  ret({prev})\nend\n'
# Packed state: low16 progress, bits16..46 scaled factor, bits47..57 actual consumed byte count;
# remaining bits reserved zero. Count advances in HIA per accepted input byte, cap1024.
maxstate=(1<<58)-1;countmask=((1<<11)-1)<<47;fmask=((1<<31)-1)<<16;limit=1024<<47;inc=1<<47;decimal_next=metadata['decimal_next']
s+=f'''fn token_start(tag:u64) -> (u64) effects() entry(entry)
block entry(tag:u64)
  expected:u64 = const() {{"value":11}}
  zero:u64 = const() {{"value":0}}
  initial:u64 = const() {{"value":1}}
  good:bool = compare.eq(tag,expected)
  result:u64 = select(good,initial,zero)
  ret(result)
end
fn token_state(progress:u64,factor:u64,count:u64) -> (u64) effects() entry(entry)
block entry(progress:u64,factor:u64,count:u64)
  a:u64 = bit.or(progress,factor)
  b:u64 = bit.or(a,count)
  ret(b)
end
fn token_step(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  expected:u64 = const() {{"value":11}}
  maxstate:u64 = const() {{"value":{maxstate}}}
  maxascii:u64 = const() {{"value":127}}
  zero:u64 = const() {{"value":0}}
  cmask:u64 = const() {{"value":{countmask}}}
  lim:u64 = const() {{"value":{limit}}}
  count:u64 = bit.and(state,cmask)
  cb:bool = compare.lt(count,lim)
  t:bool = compare.eq(tag,expected)
  smin:bool = compare.gt(state,zero)
  smax:bool = compare.le(state,maxstate)
  ba:bool = compare.le(byte,maxascii)
  ta:bool = bool.and(t,ba)
  ss:bool = bool.and(smin,smax)
  ok1:bool = bool.and(ta,ss)
  ok:bool = bool.and(ok1,cb)
  branch ok split(state,byte,count) deny()
block deny()
  refused:u64 = const() {{"value":0}}
  ret(refused)
block split(st:u64,b:u64,ct:u64)
  pmask:u64 = const() {{"value":65535}}
  fmask:u64 = const() {{"value":{fmask}}}
  unit:u64 = const() {{"value":{inc}}}
  pos:u64 = bit.and(st,pmask)
  factor:u64 = bit.and(st,fmask)
  newcount:u64 = int.add.wrap(ct,unit)
  dfirst:u64 = const() {{"value":60000}}
  dlast:u64 = const() {{"value":60010}}
  dmin:bool = compare.ge(pos,dfirst)
  dmax:bool = compare.le(pos,dlast)
  dec:bool = bool.and(dmin,dmax)
  branch dec decimal(pos,factor,newcount,b) table(pos,factor,newcount,b)
block table(tp:u64,tf:u64,tc:u64,tb:u64)
  value:u64 = call(tp) {{"function":"token_lookup"}}
  nmask:u64 = const() {{"value":65535}}
  emask:u64 = const() {{"value":16711680}}
  mmask:u64 = const() {{"value":4278190080}}
  scale:u64 = const() {{"value":65536}}
  next:u64 = bit.and(value,nmask)
  expect:u64 = bit.and(value,emask)
  mode:u64 = bit.and(value,mmask)
  bscaled:u64 = int.mul.wrap(tb,scale)
  match:bool = compare.eq(expect,bscaled)
  space:u64 = const() {{"value":32}}
  tab:u64 = const() {{"value":9}}
  isspace:bool = compare.eq(tb,space)
  istab:bool = compare.eq(tb,tab)
  hspace:bool = bool.or(isspace,istab)
  literal_mode:u64 = const() {{"value":{1<<24}}}
  literal:bool = compare.eq(mode,literal_mode)
  branch literal lit(match,next,tf,tc) dispatch2(mode,match,hspace,next,tp,tf,tc,tb)
block lit(lmatch:bool,lnext:u64,lf:u64,lc:u64)
  branch lmatch advance(lnext,lf,lc) deny()
block dispatch2(m2:u64,match2:bool,h2:bool,n2:u64,p2:u64,f2:u64,c2:u64,b2:u64)
  reqmode:u64 = const() {{"value":{2<<24}}}
  isreq:bool = compare.eq(m2,reqmode)
  branch isreq required(h2,n2,f2,c2) dispatch3(m2,match2,h2,n2,p2,f2,c2,b2)
block required(rh:bool,rn:u64,rf:u64,rc:u64)
  branch rh advance(rn,rf,rc) deny()
block dispatch3(m3:u64,match3:bool,h3:bool,n3:u64,p3:u64,f3:u64,c3:u64,b3:u64)
  anymode:u64 = const() {{"value":{3<<24}}}
  isany:bool = compare.eq(m3,anymode)
  branch isany anygap(match3,h3,n3,p3,f3,c3) dispatch4(m3,h3,n3,p3,f3,c3,b3)
block anygap(am:bool,ah:bool,an:u64,ap:u64,af:u64,ac:u64)
  branch ah advance(ap,af,ac) lit(am,an,af,ac)
block dispatch4(m4:u64,h4:bool,n4:u64,p4:u64,f4:u64,c4:u64,b4:u64)
  eolmode:u64 = const() {{"value":{4<<24}}}
  iseol:bool = compare.eq(m4,eolmode)
  branch iseol eol(h4,n4,p4,f4,c4,b4) dispatch5(m4,n4,f4,c4,b4)
block eol(eh:bool,en:u64,ep:u64,ef:u64,ec:u64,eb:u64)
  branch eh advance(ep,ef,ec) eolchar(en,ep,ef,ec,eb)
block eolchar(e2n:u64,e2p:u64,e2f:u64,e2c:u64,e2b:u64)
  lfbyte:u64 = const() {{"value":10}}
  crbyte:u64 = const() {{"value":13}}
  islf:bool = compare.eq(e2b,lfbyte)
  iscr:bool = compare.eq(e2b,crbyte)
  branch islf advance(e2n,e2f,e2c) crcheck(iscr,e2p,e2f,e2c)
block crcheck(crgood:bool,crp:u64,crf:u64,crc:u64)
  branch crgood crpending(crp,crf,crc) deny()
block crpending(cpp:u64,cpf:u64,cpc:u64)
  one:u64 = const() {{"value":1}}
  crnext:u64 = int.add.wrap(cpp,one)
  jump advance(crnext,cpf,cpc)
block dispatch5(m5:u64,n5:u64,f5:u64,c5:u64,b5:u64)
  pendingmode:u64 = const() {{"value":{5<<24}}}
  lf5:u64 = const() {{"value":10}}
  isp:bool = compare.eq(m5,pendingmode)
  islf5:bool = compare.eq(b5,lf5)
  crlf:bool = bool.and(isp,islf5)
  branch crlf advance(n5,f5,c5) deny()
block advance(pr:u64,fa:u64,co:u64)
  stateout:u64 = call(pr,fa,co) {{"function":"token_state"}}
  ret(stateout)
block decimal(dp:u64,df:u64,dc:u64,db:u64)
  space_d:u64 = const() {{"value":32}}
  tab_d:u64 = const() {{"value":9}}
  lf_d:u64 = const() {{"value":10}}
  cr_d:u64 = const() {{"value":13}}
  sd:bool = compare.eq(db,space_d)
  td:bool = compare.eq(db,tab_d)
  ld:bool = compare.eq(db,lf_d)
  rd:bool = compare.eq(db,cr_d)
  hd:bool = bool.or(sd,td)
  ed:bool = bool.or(ld,rd)
  closed:bool = bool.or(hd,ed)
  start_d:u64 = const() {{"value":60000}}
  initial_d:bool = compare.eq(dp,start_d)
  leading_d:bool = bool.and(initial_d,hd)
  branch leading_d advance(dp,df,dc) decimal_dispatch(closed,dp,df,dc,db,hd)
block decimal_dispatch(dclosed:bool,dpp:u64,dff:u64,dcc:u64,dbb:u64,dhh:bool)
  branch dclosed delimiter(dpp,dff,dcc,dbb,dhh) digitcheck(dpp,dff,dcc,dbb)
block delimiter(xp:u64,xf:u64,xc:u64,xb:u64,xh:bool)
  start:u64 = const() {{"value":60000}}
  zero2:u64 = const() {{"value":0}}
  firstdone:u64 = const() {{"value":60001}}
  dnext:u64 = const() {{"value":{decimal_next}}}
  hasdigit:bool = compare.gt(xp,start)
  nz:bool = compare.ne(xf,zero2)
  onezero:bool = compare.eq(xp,firstdone)
  leadingok:bool = bool.or(nz,onezero)
  delimok:bool = bool.and(hasdigit,leadingok)
  branch delimok decimal_eol(dnext,xf,xc,xb,xh) deny()
block decimal_eol(dep:u64,defa:u64,decnt:u64,deb:u64,deh:bool)
  derow:u64 = call(dep) {{"function":"token_lookup"}}
  demask:u64 = const() {{"value":65535}}
  denext:u64 = bit.and(derow,demask)
  jump eol(deh,denext,dep,defa,decnt,deb)
block digitcheck(dpos:u64,dfac:u64,dcount:u64,dbyte:u64)
  minchar:u64 = const() {{"value":48}}
  maxchar:u64 = const() {{"value":57}}
  limitpos:u64 = const() {{"value":60010}}
  startpos:u64 = const() {{"value":60000}}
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
  branch accept digitadd(dpos,dfac,dcount,dbyte) deny()
block digitadd(ap2:u64,af2:u64,ac2:u64,ab:u64)
  digitbase:u64 = const() {{"value":48}}
  dscale:u64 = const() {{"value":65536}}
  ten:u64 = const() {{"value":10}}
  maxscaled:u64 = const() {{"value":{fmask}}}
  digit:u64 = int.sub.wrap(ab,digitbase)
  sdigit:u64 = int.mul.wrap(digit,dscale)
  scaledten:u64 = int.mul.wrap(af2,ten)
  newfactor:u64 = int.add.wrap(scaledten,sdigit)
  bounded:bool = compare.le(newfactor,maxscaled)
  branch bounded digitnext(ap2,newfactor,ac2) deny()
block digitnext(np:u64,nf:u64,nc:u64)
  inc:u64 = const() {{"value":1}}
  npos:u64 = int.add.wrap(np,inc)
  jump advance(npos,nf,nc)
end
fn token_finish(tag:u64,state:u64,query:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,query:u64)
  wanted:u64 = const() {{"value":11}}
  mx:u64 = const() {{"value":{maxstate}}}
  pmask:u64 = const() {{"value":65535}}
  cmask:u64 = const() {{"value":{countmask}}}
  lim:u64 = const() {{"value":{limit}}}
  zero:u64 = const() {{"value":0}}
  endpos:u64 = const() {{"value":61000}}
  tgood:bool = compare.eq(tag,wanted)
  sgood:bool = compare.le(state,mx)
  pos:u64 = bit.and(state,pmask)
  count:u64 = bit.and(state,cmask)
  countmin:bool = compare.gt(count,zero)
  countmax:bool = compare.le(count,lim)
  countok:bool = bool.and(countmin,countmax)
  at_end:bool = compare.eq(pos,endpos)
  a:bool = bool.and(tgood,sgood)
  b:bool = bool.and(a,countok)
  ok:bool = bool.and(b,at_end)
  branch ok parsed(state,query) deny()
block deny()
  refusal:u64 = const() {{"value":0}}
  ret(refusal)
block parsed(ps:u64,pq:u64)
  magic:u64 = const() {{"value":{int.from_bytes(b'HSPW0001','little')}}}
  header:u64 = const() {{"value":{int('aaaaaa4d6017a8',16)}}}
  helper:u64 = const() {{"value":{int('f4f413432032ff21',16)}}}
  outer:u64 = const() {{"value":{int('f4f423451035',16)}}}
  factor:u64 = call(ps) {{"function":"token_factor"}}
  result:u64 = call(magic,header,helper,outer,factor,pq) {{"function":"native_source_plan"}}
  ret(result)
end
'''
(H/'token_text.hepta').write_text(s);print('token rows',len(rows),'tokens',token+1,'decimal next',decimal_next,'HIA source bytes',len(s.encode()))
