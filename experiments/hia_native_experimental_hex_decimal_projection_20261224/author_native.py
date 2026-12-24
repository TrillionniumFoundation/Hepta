"""Author isolated pure HIA experimental hex lexeme -> decimal digit projection helpers.
Not ordinary HIA source syntax, not a machine-code backend.
"""
from pathlib import Path
H=Path(__file__).resolve().parent;s='hia-asm.v1 hepta.hia.program.v8 experimental_hex_decimal_projection\nexports(hex_start,hex_step,hex_finish,decimal_render)\n'
for name,vals in [('hex_max',[(1<<8)-1,(1<<32)-1,(1<<64)-1]),('hex_q',[((1<<k)-1)//16 for k in (8,32,64)]),('hex_digits',[2,8,16])]:
 s+=f'fn {name}(base:u64) -> (u64) effects() entry(entry)\nblock entry(base:u64)\n  z:u64 = const() {{"value":0}}\n';prev='z'
 for i,(k,v) in enumerate(zip((8,32,64),vals)):
  s+=f'  b{i}:u64 = const() {{"value":{k*256}}}\n  v{i}:u64 = const() {{"value":{v}}}\n  c{i}:bool = compare.eq(base,b{i})\n  a{i}:u64 = select(c{i},v{i},{prev})\n';prev=f'a{i}'
 s+=f'  ret({prev})\nend\n'
for name,vs in [('hex_floor',[(0 if n<=4 else 16**(n-4)) for n in range(1,20)]),('hex_ceil',[(0 if n<=3 else min((1<<64)-1,16**(n-3)-1)) for n in range(1,20)])]:
 s+=f'fn {name}(count:u64) -> (u64) effects() entry(entry)\nblock entry(count:u64)\n  missing:u64 = const() {{"value":0}}\n';prev='missing'
 for i,v in enumerate(vs,1):s+=f'  k{i}:u64 = const() {{"value":{i}}}\n  v{i}:u64 = const() {{"value":{v}}}\n  c{i}:bool = compare.eq(count,k{i})\n  a{i}:u64 = select(c{i},v{i},{prev})\n';prev=f'a{i}'
 s+=f'  ret({prev})\nend\n'
s+='''fn hex_valid(meta:u64,acc:u64) -> (bool) effects() entry(entry)
block entry(meta:u64,acc:u64)
  mmask:u64 = const() {"value":65280}
  cmask:u64 = const() {"value":255}
  mmax:u64 = const() {"value":65535}
  one:u64 = const() {"value":1}
  three:u64 = const() {"value":3}
  z:u64 = const() {"value":0}
  base:u64 = bit.and(meta,mmask)
  count:u64 = bit.and(meta,cmask)
  max:u64 = call(base) {"function":"hex_max"}
  digits:u64 = call(base) {"function":"hex_digits"}
  cmax:u64 = int.add.wrap(digits,three)
  floor:u64 = call(count) {"function":"hex_floor"}
  ceil:u64 = call(count) {"function":"hex_ceil"}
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
fn hex_start(tag:u64,width:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,width:u64)
  wanted:u64 = const() {"value":10}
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
fn hex_step(tag:u64,meta:u64,acc:u64,byte:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,meta:u64,acc:u64,byte:u64,selector:u64)
  wanted:u64 = const() {"value":10}
  one:u64 = const() {"value":1}
  t:bool = compare.eq(tag,wanted)
  sel:bool = compare.le(selector,one)
  st:bool = call(meta,acc) {"function":"hex_valid"}
  ts:bool = bool.and(t,sel)
  ok:bool = bool.and(ts,st)
  branch ok phase(meta,acc,byte,selector) deny()
block deny()
  refused:u64 = const() {"value":0}
  ret(refused)
block phase(pm:u64,pa:u64,pb:u64,ps:u64)
  mask:u64 = const() {"value":255}
  first:u64 = const() {"value":1}
  second:u64 = const() {"value":2}
  c:u64 = bit.and(pm,mask)
  isfirst:bool = compare.eq(c,first)
  branch isfirst prefix0(pm,pb,ps) phase2(pm,pa,pb,ps,c)
block prefix0(zm:u64,zb:u64,zs:u64)
  zchar:u64 = const() {"value":48}
  zgood:bool = compare.eq(zb,zchar)
  branch zgood prefixnext(zm,zs) deny()
block phase2(xm:u64,xa:u64,xb:u64,xs:u64,xc:u64)
  at2:u64 = const() {"value":2}
  is2:bool = compare.eq(xc,at2)
  branch is2 prefixx(xm,xb,xs) digitcheck(xm,xa,xb,xs)
block prefixx(ym:u64,yb:u64,ys:u64)
  xchar:u64 = const() {"value":120}
  xgood:bool = compare.eq(yb,xchar)
  branch xgood prefixnext(ym,ys) deny()
block prefixnext(nm:u64,ns:u64)
  inc:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  next:u64 = int.add.wrap(nm,inc)
  choose:bool = compare.eq(ns,zero)
  pw:u64 = select(choose,next,zero)
  ret(pw)
block digitcheck(dm:u64,da:u64,db:u64,ds:u64)
  mmask:u64 = const() {"value":65280}
  cmask:u64 = const() {"value":255}
  three:u64 = const() {"value":3}
  dzero:u64 = const() {"value":0}
  d0:u64 = const() {"value":48}
  d9:u64 = const() {"value":57}
  a0:u64 = const() {"value":65}
  a5:u64 = const() {"value":70}
  l0:u64 = const() {"value":97}
  l5:u64 = const() {"value":102}
  upperbase:u64 = const() {"value":55}
  lowerbase:u64 = const() {"value":87}
  dmin:bool = compare.ge(db,d0)
  dmax:bool = compare.le(db,d9)
  decimal:bool = bool.and(dmin,dmax)
  amin:bool = compare.ge(db,a0)
  amax:bool = compare.le(db,a5)
  upper:bool = bool.and(amin,amax)
  lmin:bool = compare.ge(db,l0)
  lmax:bool = compare.le(db,l5)
  lower:bool = bool.and(lmin,lmax)
  letter:bool = bool.or(upper,lower)
  digitok:bool = bool.or(decimal,letter)
  dv:u64 = int.sub.wrap(db,d0)
  uv:u64 = int.sub.wrap(db,upperbase)
  lv:u64 = int.sub.wrap(db,lowerbase)
  lettervalue:u64 = select(upper,uv,lv)
  digitvalue:u64 = select(decimal,dv,lettervalue)
  base:u64 = bit.and(dm,mmask)
  count:u64 = bit.and(dm,cmask)
  maxdigits:u64 = call(base) {"function":"hex_digits"}
  maxcount:u64 = int.add.wrap(maxdigits,three)
  countok:bool = compare.lt(count,maxcount)
  firstdigit:bool = compare.eq(count,three)
  nonzero:bool = compare.ne(da,dzero)
  leading:bool = bool.or(firstdigit,nonzero)
  q:u64 = call(base) {"function":"hex_q"}
  fifteen:u64 = const() {"value":15}
  ltq:bool = compare.lt(da,q)
  eqq:bool = compare.eq(da,q)
  ler:bool = compare.le(digitvalue,fifteen)
  atlimit:bool = bool.and(eqq,ler)
  bounded:bool = bool.or(ltq,atlimit)
  cl:bool = bool.and(countok,leading)
  dbound:bool = bool.and(digitok,bounded)
  good:bool = bool.and(cl,dbound)
  branch good adddigit(dm,da,digitvalue,ds) deny()
block adddigit(am:u64,aa:u64,av:u64,as:u64)
  sixteen:u64 = const() {"value":16}
  inc2:u64 = const() {"value":1}
  zeroselect:u64 = const() {"value":0}
  multiplied:u64 = int.mul.wrap(aa,sixteen)
  newvalue:u64 = int.add.wrap(multiplied,av)
  newmeta:u64 = int.add.wrap(am,inc2)
  metaquery:bool = compare.eq(as,zeroselect)
  result:u64 = select(metaquery,newmeta,newvalue)
  ret(result)
end
fn hex_finish(tag:u64,meta:u64,acc:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,meta:u64,acc:u64,selector:u64)
  wanted:u64 = const() {"value":10}
  one:u64 = const() {"value":1}
  three:u64 = const() {"value":3}
  zero:u64 = const() {"value":0}
  cmask:u64 = const() {"value":255}
  t:bool = compare.eq(tag,wanted)
  sel:bool = compare.le(selector,one)
  okstate:bool = call(meta,acc) {"function":"hex_valid"}
  count:u64 = bit.and(meta,cmask)
  complete:bool = compare.gt(count,three)
  a:bool = bool.and(t,sel)
  b:bool = bool.and(okstate,complete)
  valid:bool = bool.and(a,b)
  metaquery:bool = compare.eq(selector,zero)
  data:u64 = select(metaquery,meta,acc)
  result:u64 = select(valid,data,zero)
  ret(result)
end
'''
# Decimal renderer by bounded repeated subtraction. No float, divide trap, or host formatting.
s+='fn decimal_take(value:u64,power:u64) -> (u64) effects() entry(entry)\nblock entry(value:u64,power:u64)\n  z:u64 = const() {"value":0}\n  one:u64 = const() {"value":1}\n';r='value';c='z'
for k in range(9):
 s+=f'  ge{k}:bool = compare.ge({r},power)\n  sub{k}:u64 = int.sub.wrap({r},power)\n  rem{k}:u64 = select(ge{k},sub{k},{r})\n  inc{k}:u64 = select(ge{k},one,z)\n  count{k}:u64 = int.add.wrap({c},inc{k})\n';r=f'rem{k}';c=f'count{k}'
s+=f'  ret({c})\nend\n'
s+='fn decimal_count(value:u64) -> (u64) effects() entry(entry)\nblock entry(value:u64)\n  one:u64 = const() {"value":1}\n';prev='one'
for k in range(1,20):
 s+=f'  power{k}:u64 = const() {{"value":{10**k}}}\n  length{k}:u64 = const() {{"value":{k+1}}}\n  ge{k}:bool = compare.ge(value,power{k})\n  count{k}:u64 = select(ge{k},length{k},{prev})\n';prev=f'count{k}'
s+=f'  ret({prev})\nend\n'
s+='fn decimal_ascii(value:u64,count:u64,index:u64) -> (u64) effects() entry(entry)\nblock entry(value:u64,count:u64,index:u64)\n  tw:u64 = const() {"value":20}\n  zero:u64 = const() {"value":0}\n  ascii_base:u64 = const() {"value":48}\n  skip:u64 = int.sub.wrap(tw,count)\n  wanted:u64 = int.add.wrap(skip,index)\n';rem='value';prev='zero'
for j,k in enumerate(range(19,-1,-1)):
 s+=f'  p{j}:u64 = const() {{"value":{10**k}}}\n  idx{j}:u64 = const() {{"value":{j}}}\n  d{j}:u64 = call({rem},p{j}) {{"function":"decimal_take"}}\n  product{j}:u64 = int.mul.wrap(d{j},p{j})\n  r{j}:u64 = int.sub.wrap({rem},product{j})\n  ascii{j}:u64 = int.add.wrap(d{j},ascii_base)\n  hit{j}:bool = compare.eq(wanted,idx{j})\n  result{j}:u64 = select(hit{j},ascii{j},{prev})\n';rem=f'r{j}';prev=f'result{j}'
s+=f'  ret({prev})\nend\n'
s+='''fn decimal_render(tag:u64,width:u64,value:u64,selector:u64) -> (u64) effects() entry(entry)
block entry(tag:u64,width:u64,value:u64,selector:u64)
  wanted:u64 = const() {"value":10}
  k8:u64 = const() {"value":8}
  k32:u64 = const() {"value":32}
  k64:u64 = const() {"value":64}
  scale:u64 = const() {"value":256}
  tg:bool = compare.eq(tag,wanted)
  a:bool = compare.eq(width,k8)
  b:bool = compare.eq(width,k32)
  c:bool = compare.eq(width,k64)
  ab:bool = bool.or(a,b)
  wc:bool = bool.or(ab,c)
  base:u64 = int.mul.wrap(width,scale)
  max:u64 = call(base) {"function":"hex_max"}
  bound:bool = compare.le(value,max)
  tw:bool = bool.and(tg,wc)
  ok:bool = bool.and(tw,bound)
  branch ok render(value,selector) deny()
block deny()
  refused:u64 = const() {"value":0}
  ret(refused)
block render(rv:u64,rs:u64)
  meta:u64 = const() {"value":32}
  one:u64 = const() {"value":1}
  count:u64 = call(rv) {"function":"decimal_count"}
  ismeta:bool = compare.eq(rs,meta)
  plus:u64 = int.add.wrap(count,one)
  branch ismeta metaret(plus) digit(rv,rs,count)
block metaret(m:u64)
  ret(m)
block digit(dv:u64,ds:u64,dc:u64)
  valid:bool = compare.lt(ds,dc)
  branch valid digitret(dv,dc,ds) deny()
block digitret(v:u64,cnt:u64,ix:u64)
  w:u64 = call(v,cnt,ix) {"function":"decimal_ascii"}
  ret(w)
end
''';(H/'hex_projection.hepta').write_text(s)
