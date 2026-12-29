fn assemble_set(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  width:usize = const() {"value":8}
  ready:bool = compare.ge(n,width)
  branch ready route(s,o,w) raw(s,o,w)
block route(rs:readbuf,ro:mutbuf,rw:mutbuf)
  z:usize = const() {"value":0}
  prefix:u64 = buffer.load.u64.le(rs,z)
  key:u64 = const() {"value":3544425563466844488}
  bundle:bool = compare.eq(prefix,key)
  branch bundle select(rs,ro,rw) raw(rs,ro,rw)
block raw(xs:readbuf,xo:mutbuf,xw:mutbuf)
  direct:u32 = call(xs,xo,xw) {"function":"full_profile"}
  ret(direct)
block select(a:readbuf,b:mutbuf,c:mutbuf)
  count:u32 = call(a,b,c) {"function":"material"}
  bytes:usize = int.cast(count) {"mode":"wrap"}
  minimum:usize = const() {"value":0}
  cap:usize = buffer.len(b)
  positive:bool = compare.gt(bytes,minimum)
  fits:bool = compare.le(bytes,cap)
  ok:bool = bool.and(positive,fits)
  branch ok allocate(b,c,bytes) reject(count)
block allocate(out:mutbuf,arena:mutbuf,k:usize)
  x:buffer,live:bool = buffer.try_new(k)
  branch live load(out,arena,k,x) release(x)
block load(text:mutbuf,temp:mutbuf,len:usize,owner:buffer)
  view:readbuf = borrow.read(text)
  target:mutbuf = borrow.mut(owner)
  _ = buffer.copy(target,view,len)
  _ = loan.end(target)
  _ = loan.end(view)
  start_at:usize = const() {"value":0}
  used:usize = const() {"value":168}
  clear:u8 = const() {"value":0}
  _ = buffer.fill_range(text,start_at,len,clear)
  _ = buffer.fill_range(temp,start_at,used,clear)
  source:readbuf = borrow.read(owner)
  result:u32 = call(source,text,temp) {"function":"full_profile"}
  _ = loan.end(source)
  _ = owner.drop(owner)
  ret(result)
block release(drop:buffer)
  _ = owner.drop(drop)
  failed:u32 = const() {"value":4294967294}
  ret(failed)
block reject(code:u32)
  ret(code)
end
