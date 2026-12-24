"""Author finite native ASCII packed symbol lexer/binder and actual typed-record packer."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
prior=Path(sys.argv[1]).read_text();s=prior.replace('x64_native_packed_source_description','x64_native_symbol_binder').replace('exports(native_source_plan)','exports(native_source_plan,symbol_start,symbol_step,symbol_finish,bind_action,bound_record,bound_body)')
MARK=1<<63;LM=7<<56;PM=(1<<49)-1;ALLOWED=MARK|LM|PM
s+=f'''fn symbol_valid(state:u64) -> (bool) effects() entry(entry)
block entry(state:u64)
  zero:u64 = const() {{"value":0}}
  marker:u64 = const() {{"value":{MARK}}}
  allowed:u64 = const() {{"value":{ALLOWED}}}
  lm:u64 = const() {{"value":{LM}}}
  markerbits:u64 = bit.and(state,marker)
  whole:u64 = bit.and(state,allowed)
  hasmarker:bool = compare.eq(markerbits,marker)
  reserved:bool = compare.eq(whole,state)
  length:u64 = bit.and(state,lm)
  base:bool = bool.and(hasmarker,reserved)
'''
prev='base'
for i in range(7):
 power=1<<(i*7);bmask=127*power
 s+=f'''  mask{i}:u64 = const() {{"value":{bmask}}}
  byte{i}:u64 = bit.and(state,mask{i})
  lc{i}:u64 = const() {{"value":{(i+1)<<56}}}
  active{i}:bool = compare.ge(length,lc{i})
  first{i}:bool = compare.eq(length,lc{i})
  alo{i}:u64 = const() {{"value":{65*power}}}
  ahi{i}:u64 = const() {{"value":{90*power}}}
  blo{i}:u64 = const() {{"value":{97*power}}}
  bhi{i}:u64 = const() {{"value":{122*power}}}
  dc{i}:u64 = const() {{"value":{95*power}}}
  dlo{i}:u64 = const() {{"value":{48*power}}}
  dhi{i}:u64 = const() {{"value":{57*power}}}
  ag{i}:bool = compare.ge(byte{i},alo{i})
  al{i}:bool = compare.le(byte{i},ahi{i})
  bg{i}:bool = compare.ge(byte{i},blo{i})
  bl{i}:bool = compare.le(byte{i},bhi{i})
  underscore{i}:bool = compare.eq(byte{i},dc{i})
  dg{i}:bool = compare.ge(byte{i},dlo{i})
  dl{i}:bool = compare.le(byte{i},dhi{i})
  aa{i}:bool = bool.and(ag{i},al{i})
  bb{i}:bool = bool.and(bg{i},bl{i})
  letters{i}:bool = bool.or(aa{i},bb{i})
  initial{i}:bool = bool.or(letters{i},underscore{i})
  digits{i}:bool = bool.and(dg{i},dl{i})
  cont{i}:bool = bool.or(initial{i},digits{i})
  lexical{i}:bool = select(first{i},initial{i},cont{i})
  empty{i}:bool = compare.eq(byte{i},zero)
  valid{i}:bool = select(active{i},lexical{i},empty{i})
  check{i}:bool = bool.and({prev},valid{i})
''';prev=f'check{i}'
s+=f'  ret({prev})\nend\n'
s+=f'''fn symbol_start(tag:u64) -> (u64) effects() entry(entry)
block entry(tag:u64)
  wanted:u64 = const() {{"value":17}}
  mark:u64 = const() {{"value":{MARK}}}
  zero:u64 = const() {{"value":0}}
  ok:bool = compare.eq(tag,wanted)
  out:u64 = select(ok,mark,zero)
  ret(out)
end
fn symbol_step(tag:u64,state:u64,byte:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64,byte:u64)
  wanted:u64 = const() {{"value":17}}
  lm:u64 = const() {{"value":{LM}}}
  maxbyte:u64 = const() {{"value":127}}
  tg:bool = compare.eq(tag,wanted)
  valid:bool = call(state) {{"function":"symbol_valid"}}
  len:u64 = bit.and(state,lm)
  cap:bool = compare.lt(len,lm)
  byteok:bool = compare.le(byte,maxbyte)
  a:bool = bool.and(tg,valid)
  b:bool = bool.and(cap,byteok)
  ok:bool = bool.and(a,b)
  branch ok append(state,byte,len) deny()
block deny()
  zero:u64 = const() {{"value":0}}
  ret(zero)
block append(st:u64,ch:u64,ct:u64)
  pm:u64 = const() {{"value":{PM}}}
  mark:u64 = const() {{"value":{MARK}}}
  unit:u64 = const() {{"value":{1<<56}}}
  scale:u64 = const() {{"value":128}}
  old:u64 = bit.and(st,pm)
  shift:u64 = int.mul.wrap(old,scale)
  payload:u64 = bit.or(shift,ch)
  newlen:u64 = int.add.wrap(ct,unit)
  head:u64 = bit.or(mark,newlen)
  next:u64 = bit.or(head,payload)
  nextok:bool = call(next) {{"function":"symbol_valid"}}
  branch nextok done(next) deny()
block done(value:u64)
  ret(value)
end
fn symbol_name(state:u64) -> (bool) effects() entry(entry)
block entry(state:u64)
  lm:u64 = const() {{"value":{LM}}}
  zero:u64 = const() {{"value":0}}
  len:u64 = bit.and(state,lm)
  nonempty:bool = compare.ne(len,zero)
  shape:bool = call(state) {{"function":"symbol_valid"}}
  ok:bool = bool.and(nonempty,shape)
  ret(ok)
end
fn symbol_finish(tag:u64,state:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,state:u64)
  wanted:u64 = const() {{"value":17}}
  z:u64 = const() {{"value":0}}
  tg:bool = compare.eq(tag,wanted)
  name:bool = call(state) {{"function":"symbol_name"}}
  ok:bool = bool.and(tg,name)
  result:u64 = select(ok,state,z)
  ret(result)
end
fn scope_ok(count:u64,p0:u64,p1:u64,p2:u64,p3:u64,p4:u64) -> (bool) effects() entry(entry)
block entry(count:u64,p0:u64,p1:u64,p2:u64,p3:u64,p4:u64)
  z:u64 = const() {{"value":0}}
  mx:u64 = const() {{"value":5}}
  cap:bool = compare.le(count,mx)
'''
prev='cap'
for i in range(5):
 s+=f'''  ix{i}:u64 = const() {{"value":{i}}}
  active{i}:bool = compare.gt(count,ix{i})
  valid{i}:bool = call(p{i}) {{"function":"symbol_name"}}
  empty{i}:bool = compare.eq(p{i},z)
  ok{i}:bool = select(active{i},valid{i},empty{i})
  chk{i}:bool = bool.and({prev},ok{i})
''';prev=f'chk{i}'
for i in range(5):
 for j in range(i+1,5):
  k=f'{i}{j}';s+=f'''  neq{k}:bool = compare.ne(p{i},p{j})
  zero{k}:bool = compare.eq(p{i},z)
  distinct{k}:bool = bool.or(neq{k},zero{k})
  pair{k}:bool = bool.and({prev},distinct{k})
''';prev=f'pair{k}'
s+=f'  ret({prev})\nend\n'
s+='''fn bind_action(tag:u64,mode:u64,count:u64,p0:u64,p1:u64,p2:u64,p3:u64,p4:u64,candidate:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,mode:u64,count:u64,p0:u64,p1:u64,p2:u64,p3:u64,p4:u64,candidate:u64)
  wanted:u64 = const() {"value":18}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  cap:u64 = const() {"value":5}
  tg:bool = compare.eq(tag,wanted)
  mg:bool = compare.le(mode,one)
  scope:bool = call(count,p0,p1,p2,p3,p4) {"function":"scope_ok"}
  name:bool = call(candidate) {"function":"symbol_name"}
  a:bool = bool.and(tg,mg)
  b:bool = bool.and(scope,name)
  ok:bool = bool.and(a,b)
  branch ok action(mode,count,p0,p1,p2,p3,p4,candidate) deny()
block deny()
  no:u64 = const() {"value":0}
  ret(no)
block action(m:u64,ct:u64,a0:u64,a1:u64,a2:u64,a3:u64,a4:u64,name2:u64)
  z:u64 = const() {"value":0}
  u:u64 = const() {"value":1}
  limit:u64 = const() {"value":5}
'''
prev='z'
for i in range(5):
 s+=f'  index{i}:u64 = const() {{"value":{i+1}}}\n  hit{i}:bool = compare.eq(name2,a{i})\n  found{i}:u64 = select(hit{i},index{i},{prev})\n';prev=f'found{i}'
s+=f'''  resolve:bool = compare.eq(m,u)
  missing:bool = compare.eq({prev},z)
  space:bool = compare.lt(ct,limit)
  allowed:bool = bool.and(missing,space)
  next:u64 = int.add.wrap(ct,u)
  def:u64 = select(allowed,next,z)
  result:u64 = select(resolve,{prev},def)
  ret(result)
end
fn bound_record(tag:u64,op:u64,dest:u64,arg0:u64,arg1:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,op:u64,dest:u64,arg0:u64,arg1:u64)
  wanted:u64 = const() {{"value":19}}
  zero:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  two:u64 = const() {{"value":2}}
  three:u64 = const() {{"value":3}}
  four:u64 = const() {{"value":4}}
  five:u64 = const() {{"value":5}}
  missing:u64 = const() {{"value":15}}
  scale1:u64 = const() {{"value":16}}
  scale2:u64 = const() {{"value":256}}
  scale3:u64 = const() {{"value":4096}}
  tg:bool = compare.eq(tag,wanted)
  c:bool = compare.eq(op,one)
  m:bool = compare.eq(op,two)
  a:bool = compare.eq(op,three)
  r:bool = compare.eq(op,four)
  callop:bool = compare.eq(op,five)
  isbin1:bool = bool.or(m,a)
  isbin:bool = bool.or(isbin1,callop)
  strictdestlo:bool = compare.ge(dest,one)
  strictdesthi:bool = compare.le(dest,five)
  strictdest:bool = bool.and(strictdestlo,strictdesthi)
  hasarg0lo:bool = compare.ge(arg0,one)
  hasarg0hi:bool = compare.le(arg0,five)
  hasarg0:bool = bool.and(hasarg0lo,hasarg0hi)
  hasarg1lo:bool = compare.ge(arg1,one)
  hasarg1hi:bool = compare.le(arg1,five)
  hasarg1:bool = bool.and(hasarg1lo,hasarg1hi)
  noarg0:bool = compare.eq(arg0,zero)
  noarg1:bool = compare.eq(arg1,zero)
  nodest:bool = compare.eq(dest,zero)
  noargs:bool = bool.and(noarg0,noarg1)
  cb:bool = bool.and(c,strictdest)
  cgood:bool = bool.and(cb,noargs)
  bb:bool = bool.and(isbin,strictdest)
  args:bool = bool.and(hasarg0,hasarg1)
  bgood:bool = bool.and(bb,args)
  rb:bool = bool.and(r,nodest)
  rg:bool = bool.and(hasarg0,noarg1)
  rgood:bool = bool.and(rb,rg)
  abc:bool = bool.or(cgood,bgood)
  shape:bool = bool.or(abc,rgood)
  ok:bool = bool.and(tg,shape)
  branch ok pack(op,dest,arg0,arg1) deny()
block deny()
  no:u64 = const() {{"value":0}}
  ret(no)
block pack(po:u64,pd:u64,pa:u64,pb:u64)
  z:u64 = const() {{"value":0}}
  u:u64 = const() {{"value":1}}
  miss:u64 = const() {{"value":15}}
  s1:u64 = const() {{"value":16}}
  s2:u64 = const() {{"value":256}}
  s3:u64 = const() {{"value":4096}}
  dz:bool = compare.eq(pd,z)
  az:bool = compare.eq(pa,z)
  bz:bool = compare.eq(pb,z)
  d0:u64 = int.sub.wrap(pd,u)
  a0:u64 = int.sub.wrap(pa,u)
  b0:u64 = int.sub.wrap(pb,u)
  d:u64 = select(dz,miss,d0)
  packarg0:u64 = select(az,miss,a0)
  packarg1:u64 = select(bz,miss,b0)
  da:u64 = int.mul.wrap(d,s1)
  aa:u64 = int.mul.wrap(packarg0,s2)
  ba:u64 = int.mul.wrap(packarg1,s3)
  x:u64 = bit.or(po,da)
  y:u64 = bit.or(x,aa)
  raw:u64 = bit.or(y,ba)
  result:u64 = int.add.wrap(raw,u)
  ret(result)
end
fn bound_body(tag:u64,count:u64,r0:u64,r1:u64,r2:u64,r3:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,count:u64,r0:u64,r1:u64,r2:u64,r3:u64)
  wanted:u64 = const() {{"value":20}}
  zero:u64 = const() {{"value":0}}
  one:u64 = const() {{"value":1}}
  three:u64 = const() {{"value":3}}
  four:u64 = const() {{"value":4}}
  max:u64 = const() {{"value":65536}}
  tg:bool = compare.eq(tag,wanted)
  threeok:bool = compare.eq(count,three)
  fourok:bool = compare.eq(count,four)
  r0lo:bool = compare.ge(r0,one)
  r0hi:bool = compare.le(r0,max)
  r1lo:bool = compare.ge(r1,one)
  r1hi:bool = compare.le(r1,max)
  r2lo:bool = compare.ge(r2,one)
  r2hi:bool = compare.le(r2,max)
  r3lo:bool = compare.ge(r3,one)
  r3hi:bool = compare.le(r3,max)
  r3empty:bool = compare.eq(r3,zero)
  r0ok:bool = bool.and(r0lo,r0hi)
  r1ok:bool = bool.and(r1lo,r1hi)
  r2ok:bool = bool.and(r2lo,r2hi)
  r3ok:bool = bool.and(r3lo,r3hi)
  rthree:bool = bool.and(threeok,r3empty)
  rfour:bool = bool.and(fourok,r3ok)
  sizeok:bool = bool.or(rthree,rfour)
  ab:bool = bool.and(r0ok,r1ok)
  cd:bool = bool.and(r2ok,sizeok)
  bc:bool = bool.and(ab,cd)
  ok:bool = bool.and(tg,bc)
  branch ok pack(r0,r1,r2,r3) deny()
block deny()
  no:u64 = const() {{"value":0}}
  ret(no)
block pack(p0:u64,p1:u64,p2:u64,p3:u64)
  z:u64 = const() {{"value":0}}
  unitpack:u64 = const() {{"value":1}}
  s1:u64 = const() {{"value":65536}}
  s2:u64 = const() {{"value":4294967296}}
  s3:u64 = const() {{"value":281474976710656}}
  d0:u64 = int.sub.wrap(p0,unitpack)
  d1:u64 = int.sub.wrap(p1,unitpack)
  d2:u64 = int.sub.wrap(p2,unitpack)
  d3raw:u64 = int.sub.wrap(p3,unitpack)
  empty:bool = compare.eq(p3,z)
  d3:u64 = select(empty,z,d3raw)
  a1:u64 = int.mul.wrap(d1,s1)
  a2:u64 = int.mul.wrap(d2,s2)
  a3:u64 = int.mul.wrap(d3,s3)
  x:u64 = bit.or(d0,a1)
  y:u64 = bit.or(x,a2)
  out:u64 = bit.or(y,a3)
  ret(out)
end
'''
# Last ordinary triple-quoted block must not retain doubled braces.
s=s.replace('{{"value":','{"value":').replace('}}\n','}\n')
(H/'symbol_binder.hepta').write_text(s);print('source bytes',len(s.encode()))
