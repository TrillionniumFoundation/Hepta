hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn pipeline(s:readbuf,o:mutbuf,t:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,t:mutbuf)
  count:u32 = call(s,t,o) {"function":"m0"}
  size:usize = int.cast(count) {"mode":"wrap"}
  limit:usize = buffer.len(t)
  fits:bool = compare.le(size,limit)
  branch fits prepare(o,t,size) fail(count)
block prepare(out:mutbuf,stage:mutbuf,length:usize)
  copy:buffer,ok:bool = buffer.try_new(length)
  branch ok run(out,stage,length,copy) reject(copy)
block run(dest:mutbuf,data:mutbuf,n:usize,owner:buffer)
  source:readbuf = borrow.read(data)
  exact:mutbuf = borrow.mut(owner)
  _ = buffer.copy(exact,source,n)
  _ = loan.end(exact)
  _ = loan.end(source)
  zero:u8 = const() {"value":0}
  start_at:usize = const() {"value":0}
  dst_size:usize = buffer.len(dest)
  tmp_size:usize = buffer.len(data)
  _ = buffer.fill_range(dest,start_at,dst_size,zero)
  _ = buffer.fill_range(data,start_at,tmp_size,zero)
  view:readbuf = borrow.read(owner)
  result:u32 = call(view,dest,data) {"function":"m1"}
  _ = loan.end(view)
  _ = owner.drop(owner)
  ret(result)
block reject(empty:buffer)
  _ = owner.drop(empty)
  invalid:u32 = const() {"value":4294967294}
  ret(invalid)
block fail(code:u32)
  ret(code)
end
fn m0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(alloc,read,write,trap) 880007
fn m1(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(alloc,read,write,trap) 406576
