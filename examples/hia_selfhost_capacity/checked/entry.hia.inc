hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn compile_core(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  size:usize = const() {"value":268435456}
  cells:buffer,ok:bool = buffer.try_new(size)
  branch ok arena(s,o,w,cells) refuse(cells)
block arena(s1:readbuf,o1:mutbuf,w1:mutbuf,cells1:buffer)
  scratch:usize = const() {"value":67112960}
  nodes:buffer,ready:bool = buffer.try_new(scratch)
  branch ready run(s1,o1,w1,cells1,nodes) release(cells1,nodes)
block release(cells2:buffer,nodes2:buffer)
  _ = owner.drop(nodes2)
  jump refuse(cells2)
block refuse(empty:buffer)
  _ = owner.drop(empty)
  limit:u32 = const() {"value":4294967294}
  ret(limit)
block run(s3:readbuf,o3:mutbuf,w3:mutbuf,cells3:buffer,nodes3:buffer)
  state:mutbuf = borrow.mut(cells3)
  json:mutbuf = borrow.mut(nodes3)
  status:u32 = call(s3,o3,w3,state,json) {"function":"pipeline"}
  _ = loan.end(json)
  _ = loan.end(state)
  _ = owner.drop(nodes3)
  _ = owner.drop(cells3)
  ret(status)
end
fn pipeline(s:readbuf,o:mutbuf,w:mutbuf,c:mutbuf,d:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,c:mutbuf,d:mutbuf)
  status:u32 = call(s,c,d) {"function":"a0"}
  zero:u32 = const() {"value":0}
  admitted:bool = compare.eq(status,zero)
  branch admitted render(s,o,w,c,d) reject(status)
block render(s1:readbuf,o1:mutbuf,w1:mutbuf,c1:mutbuf,d1:mutbuf)
  mode_at:usize = const() {"value":40}
  nodes_at:usize = const() {"value":48}
  depth_at:usize = const() {"value":56}
  flat:u64 = const() {"value":0}
  nodes:u64 = const() {"value":1048576}
  depth:u64 = const() {"value":64}
  _ = buffer.store.u64.le(d1,mode_at,flat)
  _ = buffer.store.u64.le(d1,nodes_at,nodes)
  _ = buffer.store.u64.le(d1,depth_at,depth)
  bytes:u32 = call(s1,c1,d1) {"function":"r0"}
  length:usize = int.cast(bytes) {"mode":"wrap"}
  ceiling:usize = const() {"value":8388608}
  fits:bool = compare.le(length,ceiling)
  branch fits allocate(o1,w1,c1,length) reject(bytes)
block allocate(o2:mutbuf,w2:mutbuf,c2:mutbuf,n2:usize)
  exact:buffer,ok:bool = buffer.try_new(n2)
  branch ok compile(o2,w2,c2,n2,exact) release(exact)
block compile(o3:mutbuf,w3:mutbuf,c3:mutbuf,n3:usize,b3:buffer)
  original:readbuf = borrow.read(c3)
  target:mutbuf = borrow.mut(b3)
  _ = buffer.copy(target,original,n3)
  _ = loan.end(target)
  _ = loan.end(original)
  source:readbuf = borrow.read(b3)
  result:u32 = call(source,o3,w3) {"function":"m0"}
  _ = loan.end(source)
  _ = owner.drop(b3)
  ret(result)
block release(empty:buffer)
  _ = owner.drop(empty)
  full:u32 = const() {"value":4294967294}
  ret(full)
block reject(code:u32)
  budget:u32 = const() {"value":4294967294}
  invalid:u32 = const() {"value":4294967295}
  exceeded:bool = compare.eq(code,budget)
  denied:u32 = select(exceeded,budget,invalid)
  ret(denied)
end
