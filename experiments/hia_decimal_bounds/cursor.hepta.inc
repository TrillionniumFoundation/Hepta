block row(rs:readbuf,ri:readbuf,rt:mutbuf,rp:usize,ro:usize)
  pair:usize = call(ri,rp) {"function":"read_pair"}
  low:u32 = int.cast(pair) {"mode":"wrap"}
  first:usize = int.cast(low) {"mode":"wrap"}
  bits:usize = const() {"value":32}
  end:usize = int.shr.checked(pair,bits)
  length:usize = buffer.len(rs)
  inside:bool = compare.le(end,length)
  branch inside range(rs,ri,rt,rp,ro,end,first) bad(rs,ri,rt,rp,ro)
block range(ns:readbuf,ni:readbuf,nt:mutbuf,np:usize,no:usize,ne:usize,na:usize)
  n:usize = int.sub.wrap(ne,na)
  one:usize = const() {"value":1}
  left:usize = int.sub.wrap(n,one)
  limit:usize = const() {"value":19}
  possible:bool = compare.le(left,limit)
  branch possible head(ns,ni,nt,np,no,left,na) bad(ns,ni,nt,np,no)
block head(hs:readbuf,hi:readbuf,ht:mutbuf,hp:usize,ho:usize,hk:usize,ha:usize)
  hb:u8 = buffer.load(hs,ha)
  hbyte:u64 = int.cast(hb) {"mode":"wrap"}
  hzero:u64 = const() {"value":48}
  hnine:u64 = const() {"value":9}
  hv:u64 = int.sub.wrap(hbyte,hzero)
  ok:bool = compare.le(hv,hnine)
  branch ok length(hs,hi,ht,hp,ho,hk,ha,hv) bad(hs,hi,ht,hp,ho)
block length(fs:readbuf,fi:readbuf,ft:mutbuf,fp:usize,fo:usize,fk:usize,fa:usize,fv:u64)
  fzero:usize = const() {"value":0}
  single:bool = compare.eq(fk,fzero)
  branch single good(fs,fi,ft,fp,fo,fv) leading(fs,fi,ft,fp,fo,fk,fa,fv)
block leading(gs:readbuf,gi:readbuf,gt:mutbuf,gp:usize,go:usize,gk:usize,ga:usize,gv:u64)
  zero:u64 = const() {"value":0}
  positive:bool = compare.gt(gv,zero)
  branch positive choose(gs,gi,gt,gp,go,gk,ga,gv) bad(gs,gi,gt,gp,go)
block choose(xs:readbuf,xi:readbuf,xt:mutbuf,xp:usize,xo:usize,xk:usize,xa:usize,xv:u64)
  xlimit:usize = const() {"value":19}
  twenty:bool = compare.eq(xk,xlimit)
  prefix:usize = const() {"value":18}
  branch twenty extra(xs,xi,xt,xp,xo,prefix,xa,xv) digit(xs,xi,xt,xp,xo,xk,xa,xv)
block digit(ds:readbuf,di:readbuf,dt:mutbuf,dp:usize,do:usize,dk:usize,da:usize,dv:u64)
  done:usize = const() {"value":1}
  next:usize = int.add.wrap(da,done)
  db:u8 = buffer.load(ds,next)
  dbyte:u64 = int.cast(db) {"mode":"wrap"}
  dzero:u64 = const() {"value":48}
  dnine:u64 = const() {"value":9}
  dec:u64 = int.sub.wrap(dbyte,dzero)
  dok:bool = compare.le(dec,dnine)
  dten:u64 = const() {"value":10}
  dx:u64 = int.mul.wrap(dv,dten)
  value:u64 = int.add.wrap(dx,dec)
  rem:usize = int.sub.wrap(dk,done)
  branch dok step(ds,di,dt,dp,do,rem,next,value) bad(ds,di,dt,dp,do)
block step(ss:readbuf,si:readbuf,st:mutbuf,sp:usize,so:usize,sk:usize,sa:usize,sv:u64)
  none:usize = const() {"value":0}
  again:bool = compare.gt(sk,none)
  branch again digit(ss,si,st,sp,so,sk,sa,sv) good(ss,si,st,sp,so,sv)
block good(ys:readbuf,yi:readbuf,yt:mutbuf,yp:usize,yo:usize,yv:u64)
  yes:u32 = const() {"value":1}
  jump write(ys,yi,yt,yp,yo,yv,yes)
block write(ws:readbuf,wi:readbuf,wt:mutbuf,wp:usize,wo:usize,wv:u64,wok:u32)
  step:usize = const() {"value":12}
  header:usize = const() {"value":4}
  stride:usize = const() {"value":8}
  slot:usize = int.add.wrap(wo,header)
  _ = call(wt,wo,wok) {"function":"write_u32"}
  _ = call(wt,slot,wv) {"function":"write_u64"}
  offset:usize = int.add.wrap(wo,step)
  advance:usize = int.add.wrap(wp,stride)
  available:usize = buffer.len(wi)
  extra:bool = compare.lt(advance,available)
  branch extra row(ws,wi,wt,advance,offset) done(advance)
block done(count:usize)
  div:usize = const() {"value":3}
  nrows:usize = int.shr.checked(count,div)
  total:u32 = int.cast(nrows) {"mode":"wrap"}
  ret(total)
block bad(bs:readbuf,bi:readbuf,bt:mutbuf,bp:usize,bo:usize)
  fail:u32 = const() {"value":0}
  error:u64 = const() {"value":0}
  jump write(bs,bi,bt,bp,bo,error,fail)
block extra(es:readbuf,ei:readbuf,et:mutbuf,ep:usize,eo:usize,ek:usize,ea:usize,ev:u64)
  eone:usize = const() {"value":1}
  enext:usize = int.add.wrap(ea,eone)
  eb:u8 = buffer.load(es,enext)
  ebyte:u64 = int.cast(eb) {"mode":"wrap"}
  ezero:u64 = const() {"value":48}
  enine:u64 = const() {"value":9}
  edec:u64 = int.sub.wrap(ebyte,ezero)
  eok:bool = compare.le(edec,enine)
  eten:u64 = const() {"value":10}
  ex:u64 = int.mul.wrap(ev,eten)
  evalue:u64 = int.add.wrap(ex,edec)
  erem:usize = int.sub.wrap(ek,eone)
  branch eok advance(es,ei,et,ep,eo,erem,enext,evalue) bad(es,ei,et,ep,eo)
block advance(as:readbuf,ai:readbuf,at:mutbuf,ap:usize,ao:usize,ak:usize,aa:usize,av:u64)
  anone:usize = const() {"value":0}
  aagain:bool = compare.gt(ak,anone)
  branch aagain extra(as,ai,at,ap,ao,ak,aa,av) tail(as,ai,at,ap,ao,aa,av)
