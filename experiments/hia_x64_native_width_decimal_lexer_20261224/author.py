"""Author exact pure HIA width-aware canonical unsigned decimal lexer; no target-byte production."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent;old=Path(sys.argv[1]).read_text();s=old.replace('x64_native_packed_source_description','x64_native_unsigned_decimal_lexer').replace('exports(native_source_plan)','exports(literal_start,literal_step,literal_finish,literal_plan)')
# Actual HIA source contains integer width bounds, not machine instruction bytes.
for name,vals in [('literal_max',[(1<<8)-1,(1<<32)-1,(1<<64)-1]),('literal_q',[((1<<k)-1)//10 for k in (8,32,64)]),('literal_r',[((1<<k)-1)%10 for k in (8,32,64)]),('literal_digits',[3,10,20])]:
 s+=f'fn {name}(base:u64) -> (u64) effects() entry(entry)\nblock entry(base:u64)\n  z:u64 = const() {{"value":0}}\n';prev='z'
 for i,(k,v) in enumerate(zip((8,32,64),vals)):
  s+=f'  b{i}:u64 = const() {{"value":{k*256}}}\n  v{i}:u64 = const() {{"value":{v}}}\n  c{i}:bool = compare.eq(base,b{i})\n  a{i}:u64 = select(c{i},v{i},{prev})\n';prev=f'a{i}'
 s+=f'  ret({prev})\nend\n'
for name,vs in [('literal_floor',[(0 if n<=2 else 10**(n-2)) for n in range(1,22)]),('literal_ceil',[(0 if n==1 else min((1<<64)-1,10**(n-1)-1)) for n in range(1,22)])]:
 s+=f'fn {name}(count:u64) -> (u64) effects() entry(entry)\nblock entry(count:u64)\n  missing:u64 = const() {{"value":0}}\n';prev='missing'
 for i,v in enumerate(vs,1):
  s+=f'  k{i}:u64 = const() {{"value":{i}}}\n  v{i}:u64 = const() {{"value":{v}}}\n  c{i}:bool = compare.eq(count,k{i})\n  a{i}:u64 = select(c{i},v{i},{prev})\n';prev=f'a{i}'
 s+=f'  ret({prev})\nend\n'
s+='''fn literal_valid(meta:u64,acc:u64) -> (bool) effects() entry(entry)
block entry(meta:u64,acc:u64)
  mmask:u64 = const() {"value":65280}
  cmask:u64 = const() {"value":255}
  mmax:u64 = const() {"value":65535}
  one:u64 = const() {"value":1}
  z:u64 = const() {"value":0}
  base:u64 = bit.and(meta,mmask)
  count:u64 = bit.and(meta,cmask)
  max:u64 = call(base) {"function":"literal_max"}
  digits:u64 = call(base) {"function":"literal_digits"}
  cmax:u64 = int.add.wrap(digits,one)
  floor:u64 = call(count) {"function":"literal_floor"}
  ceil:u64 = call(count) {"function":"literal_ceil"}
  metaok:bool = compare.le(meta,mmax)
  widthok:bool = compare.ne(digits,z)
  cminok:bool = compare.ge(count,one)
  cmaxok:bool = compare.le(count,cmax)
  maxok:bool = compare.le(acc,max)
  floorok:bool = compare.ge(acc,floor)
  ceilok:bool = compare.le(acc,ceil)
  mw:bool = bool.and(metaok,widthok)
  counts:bool = bool.and(cminok,cmaxok)
  finite:bool = bool.and(mw,counts)
  accrange:bool = bool.and(floorok,ceilok)
  bounded:bool = bool.and(accrange,maxok)
  valid:bool = bool.and(finite,bounded)
  ret(valid)
end
fn literal_start(tag:u64,width:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,width:u64)
  wanted:u64 = const() {"value":9}
  k8:u64 = const() {"value":8}
  k32:u64 = const() {"value":32}
  k64:u64 = const() {"value":64}
  scale:u64 = const() {"value":256}
  one:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  tagok:bool = compare.eq(tag,wanted)
  a:bool = compare.eq(width,k8)
  b:bool = compare.eq(width,k32)
  c:bool = compare.eq(width,k64)
  ab:bool = bool.or(a,b)
  wc:bool = bool.or(ab,c)
  ok:bool = bool.and(tagok,wc)
  base:u64 = int.mul.wrap(width,scale)
  init:u64 = int.add.wrap(base,one)
  result:u64 = select(ok,init,zero)
  ret(result)
end
fn literal_step(tag:u64,meta:u64,acc:u64,byte:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,meta:u64,acc:u64,byte:u64,selector:u64)
  wanted:u64 = const() {"value":9}
  one:u64 = const() {"value":1}
  minchar:u64 = const() {"value":48}
  maxchar:u64 = const() {"value":57}
  t:bool = compare.eq(tag,wanted)
  sel:bool = compare.le(selector,one)
  st:bool = call(meta,acc) {"function":"literal_valid"}
  lo:bool = compare.ge(byte,minchar)
  hi:bool = compare.le(byte,maxchar)
  digit:bool = bool.and(lo,hi)
  ts:bool = bool.and(t,sel)
  sd:bool = bool.and(st,digit)
  ok:bool = bool.and(ts,sd)
  branch ok digitcheck(meta,acc,byte,selector) deny()
block deny()
  refused:u64 = const() {"value":0}
  ret(refused)
block digitcheck(dm:u64,da:u64,db:u64,ds:u64)
  mmask:u64 = const() {"value":65280}
  cmask:u64 = const() {"value":255}
  one2:u64 = const() {"value":1}
  zero2:u64 = const() {"value":0}
  digitbase:u64 = const() {"value":48}
  base:u64 = bit.and(dm,mmask)
  count:u64 = bit.and(dm,cmask)
  maxdigits:u64 = call(base) {"function":"literal_digits"}
  maxcount:u64 = int.add.wrap(maxdigits,one2)
  countok:bool = compare.lt(count,maxcount)
  first:bool = compare.eq(count,one2)
  nonzero:bool = compare.ne(da,zero2)
  leading:bool = bool.or(first,nonzero)
  digitvalue:u64 = int.sub.wrap(db,digitbase)
  quotient:u64 = call(base) {"function":"literal_q"}
  remainder:u64 = call(base) {"function":"literal_r"}
  ltq:bool = compare.lt(da,quotient)
  eqq:bool = compare.eq(da,quotient)
  ler:bool = compare.le(digitvalue,remainder)
  atlimit:bool = bool.and(eqq,ler)
  bounded:bool = bool.or(ltq,atlimit)
  cl:bool = bool.and(countok,leading)
  good:bool = bool.and(cl,bounded)
  branch good adddigit(dm,da,digitvalue,ds) deny()
block adddigit(am:u64,aa:u64,av:u64,as:u64)
  ten:u64 = const() {"value":10}
  one3:u64 = const() {"value":1}
  zeroselect:u64 = const() {"value":0}
  multiplied:u64 = int.mul.wrap(aa,ten)
  newvalue:u64 = int.add.wrap(multiplied,av)
  newmeta:u64 = int.add.wrap(am,one3)
  metaquery:bool = compare.eq(as,zeroselect)
  result:u64 = select(metaquery,newmeta,newvalue)
  ret(result)
end
fn literal_finish(tag:u64,meta:u64,acc:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,meta:u64,acc:u64,selector:u64)
  wanted:u64 = const() {"value":9}
  one:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  cmask:u64 = const() {"value":255}
  t:bool = compare.eq(tag,wanted)
  sel:bool = compare.le(selector,one)
  okstate:bool = call(meta,acc) {"function":"literal_valid"}
  count:u64 = bit.and(meta,cmask)
  complete:bool = compare.gt(count,one)
  a:bool = bool.and(t,sel)
  b:bool = bool.and(okstate,complete)
  valid:bool = bool.and(a,b)
  metaquery:bool = compare.eq(selector,zero)
  data:u64 = select(metaquery,meta,acc)
  result:u64 = select(valid,data,zero)
  ret(result)
end
fn literal_plan(tag:u64,meta:u64,acc:u64,query:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,meta:u64,acc:u64,query:u64)
  wanted:u64 = const() {"value":9}
  mmask:u64 = const() {"value":65280}
  cmask:u64 = const() {"value":255}
  u64base:u64 = const() {"value":16384}
  one:u64 = const() {"value":1}
  maximum:u64 = const() {"value":2147483647}
  tg:bool = compare.eq(tag,wanted)
  st:bool = call(meta,acc) {"function":"literal_valid"}
  base:u64 = bit.and(meta,mmask)
  count:u64 = bit.and(meta,cmask)
  widthok:bool = compare.eq(base,u64base)
  complete:bool = compare.gt(count,one)
  factorok:bool = compare.le(acc,maximum)
  ts:bool = bool.and(tg,st)
  wc:bool = bool.and(widthok,complete)
  t1:bool = bool.and(ts,wc)
  good:bool = bool.and(t1,factorok)
  branch good parsed(acc,query) deny()
block deny()
  refused:u64 = const() {"value":0}
  ret(refused)
block parsed(f:u64,q:u64)
  magic:u64 = const() {"value":3544668463340245832}
  header:u64 = const() {"value":48038328932714408}
  helper:u64 = const() {"value":17650947944370126625}
  outer:u64 = const() {"value":269272193765429}
  result:u64 = call(magic,header,helper,outer,f,q) {"function":"native_source_plan"}
  ret(result)
end
'''
# Pin exact packed-source constants from ordinary prior source profile: no new source descriptor grammar.
repl={'3544668463340245832':str(int.from_bytes(b'HSPW0001','little')),'48038328932714408':str(int('aaaaaa4d6017a8',16)),'17650947944370126625':str(int('f4f413432032ff21',16)),'269272193765429':str(int('f4f423451035',16))}
for a,b in repl.items():s=s.replace('"value":'+a+'}', '"value":'+b+'}')
(H/'numeric_lexer.hepta').write_text(s)
