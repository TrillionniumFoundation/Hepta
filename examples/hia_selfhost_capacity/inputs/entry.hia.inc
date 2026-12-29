hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn cli(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  zero:usize = const() {"value":0}
  present:bool = compare.gt(n,zero)
  branch present inspect(s,o,w,zero) reject()
block inspect(s1:readbuf,o1:mutbuf,w1:mutbuf,z1:usize)
  first:u8 = buffer.load(s1,z1)
  h:u8 = const() {"value":72}
  forbidden:bool = compare.eq(first,h)
  branch forbidden reject() choose(s1,o1,w1,first)
block choose(s2:readbuf,o2:mutbuf,w2:mutbuf,first2:u8)
  f:u8 = const() {"value":102}
  obj:u8 = const() {"value":111}
  recursive_f:u8 = const() {"value":70}
  recursive_o:u8 = const() {"value":79}
  plain_flat:bool = compare.eq(first2,f)
  plain_elf:bool = compare.eq(first2,obj)
  stack_flat:bool = compare.eq(first2,recursive_f)
  stack_elf:bool = compare.eq(first2,recursive_o)
  ordinary:bool = bool.or(plain_flat,plain_elf)
  bounded:bool = bool.or(stack_flat,stack_elf)
  typed:bool = bool.or(ordinary,bounded)
  branch typed frame(s2,o2,w2) plain(s2,o2,w2)
block plain(s3:readbuf,o3:mutbuf,w3:mutbuf)
  direct:u32 = call(s3,o3,w3) {"function":"request"}
  ret(direct)
block frame(s4:readbuf,o4:mutbuf,w4:mutbuf)
  bytes:u32 = call(s4,o4,w4) {"function":"s0"}
  size:usize = int.cast(bytes) {"mode":"wrap"}
  maxsize:usize = const() {"value":1048576}
  nonempty:usize = const() {"value":1}
  lo:bool = compare.ge(size,nonempty)
  hi:bool = compare.le(size,maxsize)
  valid:bool = bool.and(lo,hi)
  branch valid copy(o4,w4,size) reject()
block copy(o5:mutbuf,w5:mutbuf,n5:usize)
  exact:buffer,ok:bool = buffer.try_new(n5)
  branch ok run(o5,w5,n5,exact) release(exact)
block run(o6:mutbuf,w6:mutbuf,n6:usize,b6:buffer)
  source:readbuf = borrow.read(o6)
  target:mutbuf = borrow.mut(b6)
  _ = buffer.copy(target,source,n6)
  _ = loan.end(target)
  _ = loan.end(source)
  selected:readbuf = borrow.read(b6)
  code:u32 = call(selected,o6,w6) {"function":"request"}
  _ = loan.end(selected)
  _ = owner.drop(b6)
  ret(code)
block release(empty:buffer)
  _ = owner.drop(empty)
  limit:u32 = const() {"value":4294967294}
  ret(limit)
block reject()
  error:u32 = const() {"value":4294967295}
  ret(error)
end
fn header_start(s:readbuf) -> (u64) effects(read,write,trap) entry(begin)
block begin(s:readbuf)
  n:usize = buffer.len(s)
  width:usize = const() {"value":8}
  enough:bool = compare.ge(n,width)
  branch enough test(s) plain(s)
block test(s1:readbuf)
  start:usize = const() {"value":0}
  first:u64 = buffer.load.u64.le(s1,start)
  mask:u64 = const() {"value":4294967295}
  low:u64 = bit.and(first,mask)
  prefix:u64 = const() {"value":827474504}
  marked:bool = compare.eq(low,prefix)
  branch marked recursive() plain(s1)
block recursive()
  size:u64 = const() {"value":4}
  ret(size)
block plain(s2:readbuf)
  offset:u64 = call(s2) {"function":"module_start"}
  ret(offset)
end
fn dispatch(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  zero:usize = const() {"value":0}
  jump scan(s,o,w,n,zero)
block scan(s1:readbuf,o1:mutbuf,w1:mutbuf,n1:usize,i1:usize)
  more:bool = compare.lt(i1,n1)
  branch more test(s1,o1,w1,n1,i1) fail()
block test(s2:readbuf,o2:mutbuf,w2:mutbuf,n2:usize,i2:usize)
  byte:u8 = buffer.load(s2,i2)
  space:u8 = const() {"value":32}
  cr:u8 = const() {"value":13}
  lf:u8 = const() {"value":10}
  tab:u8 = const() {"value":9}
  a:bool = compare.eq(byte,space)
  b:bool = compare.eq(byte,cr)
  c:bool = compare.eq(byte,lf)
  d:bool = compare.eq(byte,tab)
  l:bool = bool.or(a,b)
  r:bool = bool.or(c,d)
  skip:bool = bool.or(l,r)
  one:usize = const() {"value":1}
  next:usize = int.add.checked(i2,one)
  branch skip scan(s2,o2,w2,n2,next) select_kind(s2,o2,w2,byte)
block select_kind(s3:readbuf,o3:mutbuf,w3:mutbuf,b3:u8)
  brace:u8 = const() {"value":123}
  object:bool = compare.eq(b3,brace)
  branch object core(s3,o3,w3) text(s3,o3,w3)
block core(s4:readbuf,o4:mutbuf,w4:mutbuf)
  json:u32 = call(s4,o4,w4) {"function":"compile_core"}
  ret(json)
block text(s5:readbuf,o5:mutbuf,w5:mutbuf)
  raw:u32 = call(s5,o5,w5) {"function":"assemble"}
  ret(raw)
block fail()
  error:u32 = const() {"value":4294967295}
  ret(error)
end
