hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn versions(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  minimum:usize = const() {"value":19}
  ready:bool = compare.ge(n,minimum)
  branch ready inspect(s,o,w,n) ordinary(s,o,w)
block inspect(s1:readbuf,o1:mutbuf,w1:mutbuf,n1:usize)
  zero:usize = const() {"value":0}
  offset:usize = const() {"value":3}
  left:u64 = buffer.load.u64.le(s1,zero)
  right:u64 = buffer.load.u64.le(s1,offset)
  head:u64 = const() {"value":3271131074048520309}
  tail:u64 = const() {"value":735905526468338034}
  first:bool = compare.eq(left,head)
  last:bool = compare.eq(right,tail)
  upgrade:bool = bool.and(first,last)
  branch upgrade check(s1,o1,w1,n1) ordinary(s1,o1,w1)
block ordinary(s2:readbuf,o2:mutbuf,w2:mutbuf)
  direct:u32 = call(s2,o2,w2) {"function":"cli"}
  ret(direct)
block check(s3:readbuf,o3:mutbuf,w3:mutbuf,n3:usize)
  skip:usize = const() {"value":11}
  count:usize = int.sub.wrap(n3,skip)
  maximum:usize = const() {"value":1048576}
  fits:bool = compare.le(count,maximum)
  branch fits prepare(s3,o3,w3,skip,count) refuse()
block prepare(s4:readbuf,o4:mutbuf,w4:mutbuf,k4:usize,n4:usize)
  payload:buffer,ok:bool = buffer.try_new(n4)
  branch ok run(s4,o4,w4,k4,n4,payload) drop(payload)
block run(s5:readbuf,o5:mutbuf,w5:mutbuf,k5:usize,n5:usize,b5:buffer)
  start:usize = const() {"value":0}
  temp:mutbuf = borrow.mut(b5)
  _ = buffer.copy_range(temp,s5,start,k5,n5)
  _ = loan.end(temp)
  input:readbuf = borrow.read(b5)
  result:u32 = call(input,o5,w5) {"function":"prior_module"}
  _ = loan.end(input)
  _ = owner.drop(b5)
  ret(result)
block drop(blank:buffer)
  _ = owner.drop(blank)
  jump refuse()
block refuse()
  budget:u32 = const() {"value":4294967294}
  ret(budget)
end
fn prior_module(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  pos:u64 = call(s) {"function":"module_start"}
  k:usize = int.cast(pos) {"mode":"wrap"}
  zero:usize = const() {"value":0}
  head:u64 = buffer.load.u64.le(s,zero)
  exports_head:u64 = const() {"value":2914801418683578469}
  plain:bool = compare.eq(k,zero)
  explicit:bool = compare.eq(head,exports_head)
  known:bool = bool.or(plain,explicit)
  count:usize = int.sub.wrap(n,k)
  upper:usize = const() {"value":147456}
  fits:bool = compare.le(count,upper)
  nonempty:bool = compare.lt(k,n)
  bounds:bool = bool.and(fits,nonempty)
  valid:bool = bool.and(bounds,known)
  branch valid allocate(s,o,w,k,count) refuse()
block allocate(s1:readbuf,o1:mutbuf,w1:mutbuf,k1:usize,n1:usize)
  exact:buffer,ok:bool = buffer.try_new(n1)
  branch ok process(s1,o1,w1,k1,n1,exact) drop(exact)
block process(s2:readbuf,o2:mutbuf,w2:mutbuf,k2:usize,n2:usize,b2:buffer)
  origin:usize = const() {"value":0}
  target:mutbuf = borrow.mut(b2)
  _ = buffer.copy_range(target,s2,origin,k2,n2)
  _ = loan.end(target)
  raw:readbuf = borrow.read(b2)
  prior:u32 = call(raw) {"function":"prior_admission"}
  _ = loan.end(raw)
  pass:u32 = const() {"value":0}
  admitted:bool = compare.eq(prior,pass)
  branch admitted render_old(s2,o2,w2,k2,b2) drop(b2)
block render_old(s3:readbuf,o3:mutbuf,w3:mutbuf,k3:usize,b3:buffer)
  capacity:usize = const() {"value":1048576}
  text:buffer,ready:bool = buffer.try_new(capacity)
  branch ready translate(s3,o3,w3,k3,b3,text,capacity) failed(b3,text)
block failed(a:buffer,b:buffer)
  _ = owner.drop(b)
  jump drop(a)
block translate(s4:readbuf,o4:mutbuf,w4:mutbuf,k4:usize,b4:buffer,t4:buffer,max4:usize)
  input:readbuf = borrow.read(b4)
  output:mutbuf = borrow.mut(t4)
  size:u32 = call(input,output,o4) {"function":"render"}
  _ = loan.end(output)
  _ = loan.end(input)
  _ = owner.drop(b4)
  bytes:usize = int.cast(size) {"mode":"wrap"}
  total:usize = int.add.checked(k4,bytes)
  permitted:bool = compare.le(total,max4)
  branch permitted frame(s4,o4,w4,k4,bytes,total,t4) drop(t4)
block frame(s5:readbuf,o5:mutbuf,w5:mutbuf,k5:usize,n5:usize,x5:usize,t5:buffer)
  request_bytes:buffer,made:bool = buffer.try_new(x5)
  branch made compile(s5,o5,w5,k5,n5,t5,request_bytes) failed(t5,request_bytes)
block compile(s6:readbuf,o6:mutbuf,w6:mutbuf,k6:usize,n6:usize,t6:buffer,r6:buffer)
  base:usize = const() {"value":0}
  source:readbuf = borrow.read(t6)
  wire:mutbuf = borrow.mut(r6)
  _ = buffer.copy_range(wire,s6,base,base,k6)
  _ = buffer.copy_range(wire,source,k6,base,n6)
  _ = loan.end(wire)
  _ = loan.end(source)
  _ = owner.drop(t6)
  selected:readbuf = borrow.read(r6)
  result:u32 = call(selected,o6,w6) {"function":"request"}
  _ = loan.end(selected)
  _ = owner.drop(r6)
  ret(result)
block drop(empty:buffer)
  _ = owner.drop(empty)
  jump refuse()
block refuse()
  denied:u32 = const() {"value":4294967295}
  ret(denied)
end
fn prior_admission(s:readbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf)
  size:usize = const() {"value":268435456}
  cells:buffer,ok:bool = buffer.try_new(size)
  branch ok arena(s,cells) refuse(cells)
block arena(s1:readbuf,cells1:buffer)
  scratch:usize = const() {"value":67112960}
  nodes:buffer,ready:bool = buffer.try_new(scratch)
  branch ready run(s1,cells1,nodes) release(cells1,nodes)
block release(cells2:buffer,nodes2:buffer)
  _ = owner.drop(nodes2)
  jump refuse(cells2)
block refuse(empty:buffer)
  _ = owner.drop(empty)
  limit:u32 = const() {"value":4294967294}
  ret(limit)
block run(s3:readbuf,cells3:buffer,nodes3:buffer)
  state:mutbuf = borrow.mut(cells3)
  json:mutbuf = borrow.mut(nodes3)
  status:u32 = call(s3,state,json) {"function":"a0"}
  _ = loan.end(json)
  _ = loan.end(state)
  _ = owner.drop(nodes3)
  _ = owner.drop(cells3)
  ret(status)
end
