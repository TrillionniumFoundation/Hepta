fn unsigned_decimal(source:readbuf,begin:usize,end:usize) -> (bool,u64) effects(read,trap) entry(entry)
block entry(source:readbuf,begin:usize,end:usize)
  n:usize = int.sub.wrap(end,begin)
  limit:usize = const() {"value":20}
  nonempty:bool = compare.lt(begin,end)
  fits:bool = compare.le(n,limit)
  possible:bool = bool.and(nonempty,fits)
  full:bool = compare.eq(n,limit)
  one:usize = const() {"value":1}
  last:usize = int.sub.wrap(end,one)
  stop:usize = select(full,last,end)
  branch possible first(source,begin,stop,end) bad()
block first(fs:readbuf,fa:usize,fu:usize,fe:usize)
  fb:u8 = buffer.load(fs,fa)
  fzero:u8 = const() {"value":48}
  fnine:u8 = const() {"value":9}
  fd:u8 = int.sub.wrap(fb,fzero)
  fok:bool = compare.le(fd,fnine)
  fv:u64 = int.cast(fd) {"mode":"wrap"}
  fone:usize = const() {"value":1}
  fnext:usize = int.add.wrap(fa,fone)
  single:bool = compare.eq(fnext,fe)
  fmin:u8 = const() {"value":0}
  positive:bool = compare.gt(fd,fmin)
  canonical:bool = bool.or(single,positive)
  valid:bool = bool.and(fok,canonical)
  branch valid loop(fs,fnext,fu,fe,fv) bad()
block loop(ls:readbuf,li:usize,lu:usize,le:usize,lv:u64)
  more:bool = compare.lt(li,lu)
  branch more digit(ls,li,lu,le,lv) check(ls,li,le,lv)
block digit(ds:readbuf,di:usize,du:usize,de:usize,dv:u64)
  db:u8 = buffer.load(ds,di)
  dzero:u8 = const() {"value":48}
  dnine:u8 = const() {"value":9}
  dd:u8 = int.sub.wrap(db,dzero)
  dok:bool = compare.le(dd,dnine)
  dt:u64 = int.cast(dd) {"mode":"wrap"}
  dten:u64 = const() {"value":10}
  dx:u64 = int.mul.wrap(dv,dten)
  value:u64 = int.add.wrap(dx,dt)
  done:usize = const() {"value":1}
  next:usize = int.add.wrap(di,done)
  branch dok loop(ds,next,du,de,value) bad()
block check(cs:readbuf,ci:usize,ce:usize,cv:u64)
  complete:bool = compare.eq(ci,ce)
  branch complete finish(cv) tail(cs,ci,cv)
block tail(ts:readbuf,ti:usize,tv:u64)
  tb:u8 = buffer.load(ts,ti)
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
  tt:u64 = int.cast(td) {"mode":"wrap"}
  answer:u64 = int.add.wrap(tx,tt)
  branch exact finish(answer) bad()
block finish(result:u64)
  good:bool = const() {"value":true}
  ret(good,result)
block bad()
  no:bool = const() {"value":false}
  zero:u64 = const() {"value":0}
  ret(no,zero)
end
