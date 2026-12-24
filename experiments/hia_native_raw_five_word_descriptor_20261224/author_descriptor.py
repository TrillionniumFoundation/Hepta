"""Actual factor event and native five-word source descriptor bridge, source-only."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
old=Path(sys.argv[1]).read_text();binder=Path(sys.argv[2]).read_text()
s=old.replace('native_variable_identifier_v2','native_raw_positional_descriptor').replace('exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish,raw_start,raw_step,raw_finish,raw_name_event)','exports(lex_start,lex_step,lex_finish,pair_start,pair_step,pair_finish,fold_start,fold_request,fold_step,fold_finish,raw_start,raw_step,raw_finish,raw_name_event,raw_factor_event,helper_body,outer_body,descriptor_word)')
# Exact native record/body packers from prior #1704 source, no target planner imported.
s+=binder[binder.index('fn bound_record('):]
VM=((1<<31)-1)<<16;ALLOWED=VM|32767
s+=f'''fn raw_factor_event(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  wanted:u64 = const() {{"value":26}}
  rawtag:u64 = const() {{"value":24}}
  zero:u64 = const() {{"value":0}}
  tg:bool = compare.eq(tag,wanted)
  nxt:u64 = call(rawtag,state,byte) {{"function":"raw_step"}}
  sg:bool = compare.ne(nxt,zero)
  ok:bool = bool.and(tg,sg)
  branch ok detect(state,byte) deny()
block deny()
  bad:u64 = const() {{"value":18446744073709551615}}
  ret(bad)
block detect(ds:u64,db:u64)
  pm:u64 = const() {{"value":65535}}
  vm:u64 = const() {{"value":{VM}}}
  first:u64 = const() {{"value":60000}}
  last:u64 = const() {{"value":60010}}
  dl:u64 = const() {{"value":48}}
  dh:u64 = const() {{"value":57}}
  pos:u64 = bit.and(ds,pm)
  val:u64 = bit.and(ds,vm)
  a:bool = compare.ge(pos,first)
  b:bool = compare.le(pos,last)
  dec:bool = bool.and(a,b)
  atfirst:bool = compare.eq(pos,first)
  afterfirst:bool = compare.gt(pos,first)
  digitlo:bool = compare.ge(db,dl)
  digithi:bool = compare.le(db,dh)
  digit:bool = bool.and(digitlo,digithi)
  nd:bool = bool.not(digit)
  beg:bool = bool.and(atfirst,digit)
  end:bool = bool.and(afterfirst,nd)
  event:bool = bool.or(beg,end)
  emit:bool = bool.and(dec,event)
  branch emit pack(ds,val,beg) nomark()
block nomark()
  no:u64 = const() {{"value":0}}
  ret(no)
block pack(ps:u64,pval:u64,pbegin:bool)
  one:u64 = const() {{"value":1}}
  two:u64 = const() {{"value":2}}
  four:u64 = const() {{"value":4}}
  z:u64 = const() {{"value":0}}
  offset:u64 = call(ps) {{"function":"raw_offset"}}
  scaled:u64 = int.mul.wrap(offset,four)
  kind:u64 = select(pbegin,one,two)
  payload:u64 = select(pbegin,z,pval)
  x:u64 = bit.or(kind,scaled)
  result:u64 = bit.or(x,payload)
  ret(result)
end
fn factor_value(word:u64) -> (u64) effects() entry(entry)
block entry(word:u64)
  z:u64 = const() {{"value":0}}
'''
p='z'
for i in range(31):
 s+=f'  m{i}:u64 = const() {{"value":{1<<(16+i)}}}\n  b{i}:u64 = const() {{"value":{1<<i}}}\n  a{i}:u64 = bit.and(word,m{i})\n  hit{i}:bool = compare.ne(a{i},z)\n  c{i}:u64 = select(hit{i},b{i},z)\n  v{i}:u64 = bit.or({p},c{i})\n';p=f'v{i}'
s+=f'  ret({p})\nend\n'
s+='''fn helper_body(tag:u64,a:u64,b:u64,factor:u64,mul0:u64,mul1:u64,scaled:u64,add0:u64,add1:u64,value:u64,retarg:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,a:u64,b:u64,factor:u64,mul0:u64,mul1:u64,scaled:u64,add0:u64,add1:u64,value:u64,retarg:u64)
  wanted:u64 = const() {"value":27}
  z:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  tg:bool = compare.eq(tag,wanted)
  aok:bool = compare.eq(a,one)
  bok:bool = compare.eq(b,two)
  fok:bool = compare.eq(factor,three)
  sok:bool = compare.eq(scaled,four)
  vok:bool = compare.eq(value,five)
  m0l:bool = compare.ge(mul0,one)
  m0h:bool = compare.le(mul0,three)
  m1l:bool = compare.ge(mul1,one)
  m1h:bool = compare.le(mul1,three)
  a0l:bool = compare.ge(add0,one)
  a0h:bool = compare.le(add0,four)
  a1l:bool = compare.ge(add1,one)
  a1h:bool = compare.le(add1,four)
  rl:bool = compare.ge(retarg,one)
  rh:bool = compare.le(retarg,five)
  p0:bool = bool.and(aok,bok)
  p1:bool = bool.and(fok,sok)
  p2:bool = bool.and(vok,tg)
  p3:bool = bool.and(p0,p1)
  p4:bool = bool.and(p3,p2)
  m0:bool = bool.and(m0l,m0h)
  m1:bool = bool.and(m1l,m1h)
  mm:bool = bool.and(m0,m1)
  q0:bool = bool.and(a0l,a0h)
  q1:bool = bool.and(a1l,a1h)
  qq:bool = bool.and(q0,q1)
  rr:bool = bool.and(rl,rh)
  r0:bool = bool.and(mm,qq)
  r1:bool = bool.and(r0,rr)
  ok:bool = bool.and(p4,r1)
  branch ok records(factor,mul0,mul1,scaled,add0,add1,value,retarg) deny()
block deny()
  bad:u64 = const() {"value":0}
  ret(bad)
block records(rf:u64,rm0:u64,rm1:u64,rs:u64,ra0:u64,ra1:u64,rv:u64,rrr:u64)
  recordtag:u64 = const() {"value":19}
  bodytag:u64 = const() {"value":20}
  z2:u64 = const() {"value":0}
  op1:u64 = const() {"value":1}
  op2:u64 = const() {"value":2}
  op3:u64 = const() {"value":3}
  op4:u64 = const() {"value":4}
  b0:u64 = call(recordtag,op1,rf,z2,z2) {"function":"bound_record"}
  b1:u64 = call(recordtag,op2,rs,rm0,rm1) {"function":"bound_record"}
  b2:u64 = call(recordtag,op3,rv,ra0,ra1) {"function":"bound_record"}
  b3:u64 = call(recordtag,op4,z2,rrr,z2) {"function":"bound_record"}
  out:u64 = call(bodytag,op4,b0,b1,b2,b3) {"function":"bound_body"}
  ret(out)
end
fn outer_body(tag:u64,a:u64,b:u64,n:u64,c00:u64,c01:u64,first:u64,c10:u64,c11:u64,second:u64,retarg:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,a:u64,b:u64,n:u64,c00:u64,c01:u64,first:u64,c10:u64,c11:u64,second:u64,retarg:u64)
  wanted:u64 = const() {"value":27}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  tg:bool = compare.eq(tag,wanted)
  aok:bool = compare.eq(a,one)
  bok:bool = compare.eq(b,two)
  nok:bool = compare.eq(n,three)
  fok:bool = compare.eq(first,four)
  sok:bool = compare.eq(second,five)
  c00l:bool = compare.ge(c00,one)
  c00h:bool = compare.le(c00,three)
  c01l:bool = compare.ge(c01,one)
  c01h:bool = compare.le(c01,three)
  c10l:bool = compare.ge(c10,one)
  c10h:bool = compare.le(c10,four)
  c11l:bool = compare.ge(c11,one)
  c11h:bool = compare.le(c11,four)
  rl:bool = compare.ge(retarg,one)
  rh:bool = compare.le(retarg,five)
  a0:bool = bool.and(aok,bok)
  a1:bool = bool.and(nok,fok)
  a2:bool = bool.and(sok,tg)
  a3:bool = bool.and(a0,a1)
  a4:bool = bool.and(a3,a2)
  p0:bool = bool.and(c00l,c00h)
  p1:bool = bool.and(c01l,c01h)
  p2:bool = bool.and(c10l,c10h)
  p3:bool = bool.and(c11l,c11h)
  p4:bool = bool.and(p0,p1)
  p5:bool = bool.and(p2,p3)
  p6:bool = bool.and(p4,p5)
  r:bool = bool.and(rl,rh)
  p7:bool = bool.and(p6,r)
  ok:bool = bool.and(a4,p7)
  branch ok records(c00,c01,first,c10,c11,second,retarg) deny()
block deny()
  bad:u64 = const() {"value":0}
  ret(bad)
block records(r00:u64,r01:u64,rf:u64,r10:u64,r11:u64,rs:u64,rr:u64)
  recordtag:u64 = const() {"value":19}
  bodytag:u64 = const() {"value":20}
  z:u64 = const() {"value":0}
  callop:u64 = const() {"value":5}
  retop:u64 = const() {"value":4}
  ct:u64 = const() {"value":3}
  b0:u64 = call(recordtag,callop,rf,r00,r01) {"function":"bound_record"}
  b1:u64 = call(recordtag,callop,rs,r10,r11) {"function":"bound_record"}
  b2:u64 = call(recordtag,retop,z,rr,z) {"function":"bound_record"}
  out:u64 = call(bodytag,ct,b0,b1,b2,z) {"function":"bound_body"}
  ret(out)
end
'''
s+=f'''fn descriptor_word(tag:u64,state:u64,factor_event:u64,helper:u64,outer:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,factor_event:u64,helper:u64,outer:u64,selector:u64)
  wanted:u64 = const() {{"value":27}}
  rawtag:u64 = const() {{"value":24}}
  z:u64 = const() {{"value":0}}
  two:u64 = const() {{"value":2}}
  four:u64 = const() {{"value":4}}
  allowed:u64 = const() {{"value":{ALLOWED}}}
  km:u64 = const() {{"value":3}}
  om:u64 = const() {{"value":32764}}
  outercap:u64 = const() {{"value":{(1<<48)-1}}}
  tg:bool = compare.eq(tag,wanted)
  rawok:u64 = call(rawtag,state) {{"function":"raw_finish"}}
  finished:bool = compare.ne(rawok,z)
  eventclean:u64 = bit.and(factor_event,allowed)
  clean:bool = compare.eq(eventclean,factor_event)
  kind:u64 = bit.and(factor_event,km)
  endevent:bool = compare.eq(kind,two)
  off:u64 = bit.and(factor_event,om)
  count:u64 = call(state) {{"function":"raw_offset"}}
  limit:u64 = int.mul.wrap(count,four)
  offlo:bool = compare.ne(off,z)
  offhi:bool = compare.lt(off,limit)
  hg:bool = compare.ne(helper,z)
  og:bool = compare.ne(outer,z)
  oc:bool = compare.le(outer,outercap)
  sq:bool = compare.le(selector,four)
  a:bool = bool.and(tg,finished)
  b:bool = bool.and(clean,endevent)
  c:bool = bool.and(offlo,offhi)
  d:bool = bool.and(hg,og)
  e:bool = bool.and(oc,sq)
  f:bool = bool.and(a,b)
  g:bool = bool.and(c,d)
  hh:bool = bool.and(f,g)
  ok:bool = bool.and(hh,e)
  branch ok choose(factor_event,helper,outer,selector) deny()
block deny()
  bad:u64 = const() {{"value":18446744073709551615}}
  ret(bad)
block choose(cf:u64,ch:u64,co:u64,cq:u64)
  zero:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  two2:u64 = const() {{"value":2}}
  three:u64 = const() {{"value":3}}
  magic:u64 = const() {{"value":3544385890922025800}}
  header:u64 = const() {{"value":48038394460116904}}
  factor:u64 = call(cf) {{"function":"factor_value"}}
  q0:bool = compare.eq(cq,zero)
  q1:bool = compare.eq(cq,one)
  q2:bool = compare.eq(cq,two2)
  q3:bool = compare.eq(cq,three)
  a0:u64 = select(q3,co,factor)
  a1:u64 = select(q2,ch,a0)
  a2:u64 = select(q1,header,a1)
  outword:u64 = select(q0,magic,a2)
  ret(outword)
end
'''
(H/'descriptor.hepta').write_text(s)
print('source bytes',len(s.encode()))
