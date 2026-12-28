fn read_offset(input:readbuf,i:usize) -> (usize) effects(read,trap) entry(entry)
block entry(input:readbuf,i:usize)
  one:usize = const() {"value":1}
  two:usize = const() {"value":2}
  three:usize = const() {"value":3}
  j:usize = int.add.wrap(i,one)
  k:usize = int.add.wrap(i,two)
  l:usize = int.add.wrap(i,three)
  a:u8 = buffer.load(input,i)
  b:u8 = buffer.load(input,j)
  c:u8 = buffer.load(input,k)
  d:u8 = buffer.load(input,l)
  w:usize = int.cast(a) {"mode":"wrap"}
  x:usize = int.cast(b) {"mode":"wrap"}
  y:usize = int.cast(c) {"mode":"wrap"}
  z:usize = int.cast(d) {"mode":"wrap"}
  base:usize = const() {"value":256}
  zz:usize = int.mul.wrap(z,base)
  yz:usize = int.add.wrap(y,zz)
  yy:usize = int.mul.wrap(yz,base)
  xyz:usize = int.add.wrap(x,yy)
  xx:usize = int.mul.wrap(xyz,base)
  value:usize = int.add.wrap(w,xx)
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
  branch fits loop(cs,ci,ct,cn,start) short()
block loop(ls:readbuf,li:readbuf,lt:mutbuf,ln:usize,lp:usize)
  more:bool = compare.lt(lp,ln)
  branch more row(ls,li,lt,ln,lp) done(ln)
block row(rs:readbuf,ri:readbuf,rt:mutbuf,rn:usize,rp:usize)
  stride:usize = const() {"value":8}
  half:usize = const() {"value":4}
  pos:usize = int.mul.wrap(rp,stride)
  next:usize = int.add.wrap(pos,half)
  first:usize = call(ri,pos) {"function":"read_offset"}
  last:usize = call(ri,next) {"function":"read_offset"}
  length:usize = buffer.len(rs)
  ordered:bool = compare.le(first,last)
  inside:bool = compare.le(last,length)
  eligible:bool = bool.and(ordered,inside)
  error:bool = const() {"value":false}
  zero:u64 = const() {"value":0}
  branch eligible convert(rs,ri,rt,rn,rp,first,last) write(rs,ri,rt,rn,rp,error,zero)
block convert(ds:readbuf,di:readbuf,dt:mutbuf,dn:usize,dp:usize,da:usize,db:usize)
  ok:bool,result:u64 = call(ds,da,db) {"function":"unsigned_decimal"}
  jump write(ds,di,dt,dn,dp,ok,result)
block write(ws:readbuf,wi:readbuf,wt:mutbuf,wn:usize,wp:usize,wok:bool,wv:u64)
  yes:u32 = const() {"value":1}
  no:u32 = const() {"value":0}
  flag:u32 = select(wok,yes,no)
  step:usize = const() {"value":12}
  header:usize = const() {"value":4}
  offset:usize = int.mul.wrap(wp,step)
  slot:usize = int.add.wrap(offset,header)
  _ = call(wt,offset,flag) {"function":"write_u32"}
  _ = call(wt,slot,wv) {"function":"write_u64"}
  increment:usize = const() {"value":1}
  advance:usize = int.add.wrap(wp,increment)
  jump loop(ws,wi,wt,wn,advance)
block done(count:usize)
  total:u32 = int.cast(count) {"mode":"wrap"}
  ret(total)
block invalid()
  syntax_error:u32 = const() {"value":4294967295}
  ret(syntax_error)
block short()
  space_error:u32 = const() {"value":4294967294}
  ret(space_error)
end
