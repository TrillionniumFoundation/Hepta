fn read_pair(input:readbuf,i:usize) -> (usize) effects(read,trap) entry(entry)
block entry(input:readbuf,i:usize)
  one:usize = const() {"value":1}
  two:usize = const() {"value":2}
  three:usize = const() {"value":3}
  four:usize = const() {"value":4}
  five:usize = const() {"value":5}
  six:usize = const() {"value":6}
  seven:usize = const() {"value":7}
  j:usize = int.add.wrap(i,one)
  k:usize = int.add.wrap(i,two)
  l:usize = int.add.wrap(i,three)
  m:usize = int.add.wrap(i,four)
  n:usize = int.add.wrap(i,five)
  o:usize = int.add.wrap(i,six)
  p:usize = int.add.wrap(i,seven)
  a:u8 = buffer.load(input,i)
  b:u8 = buffer.load(input,j)
  c:u8 = buffer.load(input,k)
  d:u8 = buffer.load(input,l)
  e:u8 = buffer.load(input,m)
  f:u8 = buffer.load(input,n)
  g:u8 = buffer.load(input,o)
  h:u8 = buffer.load(input,p)
  av:usize = int.cast(a) {"mode":"wrap"}
  bv:usize = int.cast(b) {"mode":"wrap"}
  cv:usize = int.cast(c) {"mode":"wrap"}
  dv:usize = int.cast(d) {"mode":"wrap"}
  ev:usize = int.cast(e) {"mode":"wrap"}
  fv:usize = int.cast(f) {"mode":"wrap"}
  gv:usize = int.cast(g) {"mode":"wrap"}
  hv:usize = int.cast(h) {"mode":"wrap"}
  radix:usize = const() {"value":256}
  h0:usize = int.mul.wrap(hv,radix)
  g1:usize = int.add.wrap(gv,h0)
  g0:usize = int.mul.wrap(g1,radix)
  f1:usize = int.add.wrap(fv,g0)
  f0:usize = int.mul.wrap(f1,radix)
  e1:usize = int.add.wrap(ev,f0)
  e0:usize = int.mul.wrap(e1,radix)
  d1:usize = int.add.wrap(dv,e0)
  d0:usize = int.mul.wrap(d1,radix)
  c1:usize = int.add.wrap(cv,d0)
  c0:usize = int.mul.wrap(c1,radix)
  b1:usize = int.add.wrap(bv,c0)
  b0:usize = int.mul.wrap(b1,radix)
  value:usize = int.add.wrap(av,b0)
  ret(value)
end
fn decimal_batch(source:readbuf,spans:readbuf,target:mutbuf) -> (u32) effects(read,write,trap) entry(entry)
block entry(source:readbuf,spans:readbuf,target:mutbuf)
  size:usize = buffer.len(spans)
  eight:usize = const() {"value":8}
  shift:usize = const() {"value":3}
  rows:usize = int.shr.checked(size,shift)
  bytes:usize = int.mul.wrap(rows,eight)
  valid:bool = compare.eq(size,bytes)
  branch valid capacity(source,spans,target,rows) invalid()
block capacity(cs:readbuf,ci:readbuf,ct:mutbuf,cn:usize)
  room:usize = buffer.len(ct)
  twelve:usize = const() {"value":12}
  required:usize = int.mul.wrap(cn,twelve)
  fits:bool = compare.le(required,room)
  start:usize = const() {"value":0}
  branch fits loop(cs,ci,ct,start,start) short()
block loop(ls:readbuf,li:readbuf,lt:mutbuf,lp:usize,lo:usize)
  llen:usize = buffer.len(li)
  more:bool = compare.lt(lp,llen)
  branch more row(ls,li,lt,lp,lo) done(lp)
block row(rs:readbuf,ri:readbuf,rt:mutbuf,rp:usize,ro:usize)
  pair:usize = call(ri,rp) {"function":"read_pair"}
  low:u32 = int.cast(pair) {"mode":"wrap"}
  first:usize = int.cast(low) {"mode":"wrap"}
  bits:usize = const() {"value":32}
  end:usize = int.shr.checked(pair,bits)
  length:usize = buffer.len(rs)
  n:usize = int.sub.wrap(end,first)
  one:usize = const() {"value":1}
  left:usize = int.sub.wrap(n,one)
  limit:usize = const() {"value":19}
  valid_size:bool = compare.le(left,limit)
  inside:bool = compare.le(end,length)
  eligible:bool = bool.and(valid_size,inside)
  branch eligible head(rs,ri,rt,rp,ro,first,left) bad(rs,ri,rt,rp,ro)
block head(hs:readbuf,hi:readbuf,ht:mutbuf,hp:usize,ho:usize,ha:usize,hk:usize)
  hb:u8 = buffer.load(hs,ha)
  hzero:u8 = const() {"value":48}
  hnine:u8 = const() {"value":9}
  hd:u8 = int.sub.wrap(hb,hzero)
  ok:bool = compare.le(hd,hnine)
  hv:u64 = int.cast(hd) {"mode":"wrap"}
  branch ok length(hs,hi,ht,hp,ho,ha,hk,hv) bad(hs,hi,ht,hp,ho)
block length(fs:readbuf,fi:readbuf,ft:mutbuf,fp:usize,fo:usize,fa:usize,fk:usize,fv:u64)
  fzero:usize = const() {"value":0}
  single:bool = compare.eq(fk,fzero)
  branch single good(fs,fi,ft,fp,fo,fv) leading(fs,fi,ft,fp,fo,fa,fk,fv)
block leading(gs:readbuf,gi:readbuf,gt:mutbuf,gp:usize,go:usize,ga:usize,gk:usize,gv:u64)
  zero:u64 = const() {"value":0}
  positive:bool = compare.gt(gv,zero)
  branch positive choose(gs,gi,gt,gp,go,ga,gk,gv) bad(gs,gi,gt,gp,go)
block choose(xs:readbuf,xi:readbuf,xt:mutbuf,xp:usize,xo:usize,xa:usize,xk:usize,xv:u64)
  xlimit:usize = const() {"value":19}
  twenty:bool = compare.eq(xk,xlimit)
  prefix:usize = const() {"value":18}
  branch twenty digit(xs,xi,xt,xp,xo,xa,prefix,xv,twenty) digit(xs,xi,xt,xp,xo,xa,xk,xv,twenty)
block digit(ds:readbuf,di:readbuf,dt:mutbuf,dp:usize,do:usize,da:usize,dk:usize,dv:u64,df:bool)
  done:usize = const() {"value":1}
  next:usize = int.add.wrap(da,done)
  db:u8 = buffer.load(ds,next)
  dzero:u8 = const() {"value":48}
  dnine:u8 = const() {"value":9}
  dd:u8 = int.sub.wrap(db,dzero)
  dok:bool = compare.le(dd,dnine)
  dec:u64 = int.cast(dd) {"mode":"wrap"}
  dten:u64 = const() {"value":10}
  dx:u64 = int.mul.wrap(dv,dten)
  value:u64 = int.add.wrap(dx,dec)
  rem:usize = int.sub.wrap(dk,done)
  branch dok step(ds,di,dt,dp,do,next,rem,value,df) bad(ds,di,dt,dp,do)
block step(ss:readbuf,si:readbuf,st:mutbuf,sp:usize,so:usize,sa:usize,sk:usize,sv:u64,sf:bool)
  none:usize = const() {"value":0}
  again:bool = compare.gt(sk,none)
  branch again digit(ss,si,st,sp,so,sa,sk,sv,sf) check(ss,si,st,sp,so,sa,sv,sf)
block check(os:readbuf,oi:readbuf,ot:mutbuf,op:usize,oo:usize,oa:usize,ov:u64,of:bool)
  branch of tail(os,oi,ot,op,oo,oa,ov) good(os,oi,ot,op,oo,ov)
block tail(ts:readbuf,ti:readbuf,tt:mutbuf,tp:usize,to:usize,ta:usize,tv:u64)
  tone:usize = const() {"value":1}
  position:usize = int.add.wrap(ta,tone)
  tb:u8 = buffer.load(ts,position)
  tzero:u8 = const() {"value":48}
  tnine:u8 = const() {"value":9}
  td:u8 = int.sub.wrap(tb,tzero)
  tok:bool = compare.le(td,tnine)
  tq:u64 = const() {"value":1844674407370955161}
  tfive:u8 = const() {"value":5}
  below:bool = compare.lt(tv,tq)
  equal:bool = compare.eq(tv,tq)
  small:bool = compare.le(td,tfive)
  safe:bool = bool.and(equal,small)
  allowed:bool = bool.or(below,safe)
  exact:bool = bool.and(tok,allowed)
  ten:u64 = const() {"value":10}
  tx:u64 = int.mul.wrap(tv,ten)
  tvd:u64 = int.cast(td) {"mode":"wrap"}
  answer:u64 = int.add.wrap(tx,tvd)
  branch exact good(ts,ti,tt,tp,to,answer) bad(ts,ti,tt,tp,to)
block bad(bs:readbuf,bi:readbuf,bt:mutbuf,bp:usize,bo:usize)
  no:u32 = const() {"value":0}
  error:u64 = const() {"value":0}
  jump write(bs,bi,bt,bp,bo,no,error)
block good(ys:readbuf,yi:readbuf,yt:mutbuf,yp:usize,yo:usize,yv:u64)
  yes:u32 = const() {"value":1}
  jump write(ys,yi,yt,yp,yo,yes,yv)
block write(ws:readbuf,wi:readbuf,wt:mutbuf,wp:usize,wo:usize,wok:u32,wv:u64)
  step:usize = const() {"value":12}
  header:usize = const() {"value":4}
  stride:usize = const() {"value":8}
  slot:usize = int.add.wrap(wo,header)
  _ = call(wt,wo,wok) {"function":"write_u32"}
  _ = call(wt,slot,wv) {"function":"write_u64"}
  offset:usize = int.add.wrap(wo,step)
  advance:usize = int.add.wrap(wp,stride)
  jump loop(ws,wi,wt,advance,offset)
block done(count:usize)
  div:usize = const() {"value":3}
  nrows:usize = int.shr.checked(count,div)
  total:u32 = int.cast(nrows) {"mode":"wrap"}
  ret(total)
block invalid()
  syntax_error:u32 = const() {"value":4294967295}
  ret(syntax_error)
block short()
  space_error:u32 = const() {"value":4294967294}
  ret(space_error)
end
