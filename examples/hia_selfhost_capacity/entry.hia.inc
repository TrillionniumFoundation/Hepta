hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn capacity(s:readbuf,out:mutbuf,stage:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)
block b0(s:readbuf,out:mutbuf,stage:mutbuf)
  bytes:usize = const() {"value":1703936}
  storage:buffer,ok:bool = buffer.try_new(bytes)
  branch ok b1(s,out,stage,storage) b2(storage)
block b1(source:readbuf,target:mutbuf,temp:mutbuf,owner:buffer)
  workspace:mutbuf = borrow.mut(owner)
  status:u32 = call(source,target,temp,workspace) {"function":"frontend"}
  _ = loan.end(workspace)
  _ = owner.drop(owner)
  ret(status)
block b2(empty:buffer)
  _ = owner.drop(empty)
  failure:u32 = const() {"value":4294967294}
  ret(failure)
end
