hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn composite(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  bytes:u32 = call(s,o,w) {"function":"qhandoff"}
  count:usize = int.cast(bytes) {"mode":"wrap"}
  zero:usize = const() {"value":0}
  max:usize = const() {"value":1048576}
  some:bool = compare.gt(count,zero)
  fits:bool = compare.lt(count,max)
  ready:bool = bool.and(some,fits)
  branch ready allocate(o,w,count) reject(bytes)
block allocate(o1:mutbuf,w1:mutbuf,n1:usize)
  prefix:usize = const() {"value":1}
  length:usize = int.add.wrap(n1,prefix)
  request:buffer,ok:bool = buffer.try_new(length)
  branch ok expand(o1,w1,n1,request) release(request)
block expand(o2:mutbuf,w2:mutbuf,n2:usize,b2:buffer)
  first:usize = const() {"value":0}
  offset:usize = const() {"value":1}
  tag:u8 = const() {"value":80}
  tape:readbuf = borrow.read(o2)
  framed:mutbuf = borrow.mut(b2)
  _ = buffer.store(framed,first,tag)
  _ = buffer.copy_range(framed,tape,offset,first,n2)
  _ = loan.end(framed)
  _ = loan.end(tape)
  width:usize = const() {"value":1048576}
  clear:u8 = const() {"value":0}
  _ = buffer.fill_range(o2,first,width,clear)
  _ = buffer.fill_range(w2,first,width,clear)
  packet:readbuf = borrow.read(b2)
  result:u32 = call(packet,o2,w2) {"function":"uunpack"}
  _ = loan.end(packet)
  _ = owner.drop(b2)
  size:usize = int.cast(result) {"mode":"wrap"}
  present:bool = compare.gt(size,first)
  bounded:bool = compare.le(size,width)
  valid:bool = bool.and(present,bounded)
  branch valid exact(o2,w2,size) reject(result)
block exact(o3:mutbuf,w3:mutbuf,n3:usize)
  core:buffer,saved:bool = buffer.try_new(n3)
  branch saved check(o3,w3,n3,core) release(core)
block check(o4:mutbuf,w4:mutbuf,n4:usize,b4:buffer)
  original:readbuf = borrow.read(o4)
  target:mutbuf = borrow.mut(b4)
  _ = buffer.copy(target,original,n4)
  _ = loan.end(target)
  _ = loan.end(original)
  source:readbuf = borrow.read(b4)
  status:u32 = call(source,o4,w4) {"function":"compile_core"}
  _ = loan.end(source)
  _ = owner.drop(b4)
  ret(status)
block release(empty:buffer)
  _ = owner.drop(empty)
  full:u32 = const() {"value":4294967294}
  ret(full)
block reject(code:u32)
  budget:u32 = const() {"value":4294967294}
  invalid:u32 = const() {"value":4294967295}
  exhausted:bool = compare.eq(code,budget)
  denied:u32 = select(exhausted,budget,invalid)
  ret(denied)
end
fn g0(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  size:usize = const() {"value":3145728}
  workspace:buffer,ok:bool = buffer.try_new(size)
  branch ok emit(s,o,workspace) release(workspace)
block emit(s1:readbuf,o1:mutbuf,b1:buffer)
  zero:usize = const() {"value":0}
  limit:usize = const() {"value":1048576}
  clear:u8 = const() {"value":0}
  _ = buffer.fill_range(o1,zero,limit,clear)
  state:mutbuf = borrow.mut(b1)
  result:u32 = call(s1,o1,state) {"function":"f0"}
  _ = loan.end(state)
  _ = owner.drop(b1)
  ret(result)
block release(empty:buffer)
  _ = owner.drop(empty)
  full:u32 = const() {"value":4294967294}
  ret(full)
end
