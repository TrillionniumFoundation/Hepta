hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn canonical(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  scratch:usize = buffer.len(w)
  minimum:usize = const() {"value":16777216}
  room:bool = compare.ge(scratch,minimum)
  branch room allocate(s,o,w) reject()
block allocate(source:readbuf,image:mutbuf,keys:mutbuf)
  extent:usize = const() {"value":67108928}
  arena:buffer,ok:bool = buffer.try_new(extent)
  branch ok run(source,image,keys,arena) drop(arena)
block drop(empty:buffer)
  _ = owner.drop(empty)
  jump reject()
block reject()
  failure:u32 = const() {"value":4294967294}
  ret(failure)
block run(input:readbuf,output:mutbuf,stage:mutbuf,owner:buffer)
  workspace:mutbuf = borrow.mut(owner)
  nodes_at:usize = const() {"value":48}
  depth_at:usize = const() {"value":56}
  nodes:u64 = const() {"value":1048576}
  depth:u64 = const() {"value":64}
  _ = buffer.store.u64.le(workspace,nodes_at,nodes)
  _ = buffer.store.u64.le(workspace,depth_at,depth)
  status:u32 = call(input,stage,workspace) {"function":"f0"}
  _ = loan.end(workspace)
  _ = owner.drop(owner)
  bytes:usize = int.cast(status) {"mode":"wrap"}
  capacity:usize = buffer.len(output)
  fits:bool = compare.le(bytes,capacity)
  branch fits write(output,stage,bytes,status) failed(status)
block failed(error:u32)
  ret(error)
block write(target:mutbuf,temporary:mutbuf,length:usize,count:u32)
  payload:readbuf = borrow.read(temporary)
  _ = buffer.copy(target,payload,length)
  _ = loan.end(payload)
  ret(count)
end
