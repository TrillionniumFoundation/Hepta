hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn capacity(s:readbuf,out:mutbuf,stage:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)
block b0(s:readbuf,out:mutbuf,stage:mutbuf)
  bytes:usize = const() {"value":3145728}
  storage:buffer,ok:bool = buffer.try_new(bytes)
  branch ok b1(s,out,stage,storage) b2(storage)
block b1(source:readbuf,target:mutbuf,temp:mutbuf,owner:buffer)
  workspace:mutbuf = borrow.mut(owner)
  status:u32 = call(source,target,temp,workspace) {"function":"dispatch"}
  _ = loan.end(workspace)
  _ = owner.drop(owner)
  ret(status)
block b2(empty:buffer)
  _ = owner.drop(empty)
  failure:u32 = const() {"value":4294967294}
  ret(failure)
end
fn dispatch(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)
block b0(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf)
  n:usize = buffer.len(s)
  eight:usize = const() {"value":8}
  ready:bool = compare.ge(n,eight)
  branch ready b1(s,out,stage,work) b4()
block b1(data:readbuf,dest:mutbuf,buffered:mutbuf,state:mutbuf)
  zero:usize = const() {"value":0}
  prefix:u64 = buffer.load.u64.le(data,zero)
  mask:u64 = const() {"value":4294967295}
  first:u64 = bit.and(prefix,mask)
  tag:u64 = const() {"value":827474504}
  bounded:bool = compare.eq(first,tag)
  branch bounded b2(data,dest,state) b3(data,dest,buffered,state)
block b2(tagged:readbuf,flat:mutbuf,budget:mutbuf)
  limited:u32 = call(tagged,flat,budget) {"function":"f0"}
  ret(limited)
block b3(plain:readbuf,output:mutbuf,temp:mutbuf,workspace:mutbuf)
  ordinary:u32 = call(plain,output,temp,workspace) {"function":"frontend"}
  ret(ordinary)
block b4()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
