hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn observation(s:readbuf,dest:mutbuf,scratch:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)
block b0(s:readbuf,dest:mutbuf,scratch:mutbuf)
  size:usize = const() {"value":3145728}
  owner:buffer,ok:bool = buffer.try_new(size)
  branch ok b1(s,dest,owner) b2(owner)
block b1(src:readbuf,target:mutbuf,memory:buffer)
  state:mutbuf = borrow.mut(memory)
  value:u32 = call(src,target,state) {"function":"f0"}
  _ = loan.end(state)
  header:readbuf = borrow.read(memory)
  length:usize = const() {"value":96}
  _ = buffer.copy(target,header,length)
  _ = loan.end(header)
  _ = owner.drop(memory)
  code:u64 = int.cast(value) {"mode":"wrap"}
  _ = buffer.store.u64.le(target,length,code)
  count:u32 = const() {"value":104}
  ret(count)
block b2(empty:buffer)
  _ = owner.drop(empty)
  failure:u32 = const() {"value":4294967294}
  ret(failure)
end
