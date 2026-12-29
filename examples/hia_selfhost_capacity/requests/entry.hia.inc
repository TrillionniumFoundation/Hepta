hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn request(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  room:usize = buffer.len(w)
  required:usize = const() {"value":16777216}
  fits:bool = compare.ge(room,required)
  branch fits choose(s,o,w) limit()
block choose(s1:readbuf,o1:mutbuf,w1:mutbuf)
  n:usize = buffer.len(s1)
  threshold:usize = const() {"value":1048576}
  large:bool = compare.gt(n,threshold)
  branch large full(s1,o1,w1) split(s1,o1,w1,n)
block full(s2:readbuf,o2:mutbuf,w2:mutbuf)
  empty:u64 = const() {"value":0}
  full_at:usize = const() {"value":15728640}
  _ = buffer.store.u64.le(w2,full_at,empty)
  direct:u32 = call(s2,o2,w2) {"function":"assemble"}
  ret(direct)
block split(s3:readbuf,o3:mutbuf,w3:mutbuf,n3:usize)
  position:u64 = call(s3) {"function":"module_start"}
  offset:usize = int.cast(position) {"mode":"wrap"}
  valid:bool = compare.lt(offset,n3)
  branch valid suffix(s3,o3,w3,n3,offset,position) invalid()
block suffix(s4:readbuf,o4:mutbuf,w4:mutbuf,n4:usize,k4:usize,p4:u64)
  one:u64 = const() {"value":1}
  encoded:u64 = int.add.wrap(p4,one)
  size_at:usize = const() {"value":15728640}
  head_at:usize = const() {"value":14680064}
  zero:usize = const() {"value":0}
  _ = buffer.copy_range(w4,s4,head_at,zero,k4)
  _ = buffer.store.u64.le(w4,size_at,encoded)
  count:usize = int.sub.wrap(n4,k4)
  payload:buffer,ok:bool = buffer.try_new(count)
  branch ok parse(s4,o4,w4,k4,count,payload) drop(payload)
block parse(s5:readbuf,o5:mutbuf,w5:mutbuf,k5:usize,n5:usize,b5:buffer)
  base:usize = const() {"value":0}
  temp:mutbuf = borrow.mut(b5)
  _ = buffer.copy_range(temp,s5,base,k5,n5)
  _ = loan.end(temp)
  module:readbuf = borrow.read(b5)
  status:u32 = call(module,o5,w5) {"function":"assemble"}
  _ = loan.end(module)
  _ = owner.drop(b5)
  ret(status)
block drop(failed:buffer)
  _ = owner.drop(failed)
  jump limit()
block limit()
  budget:u32 = const() {"value":4294967294}
  ret(budget)
block invalid()
  denied:u32 = const() {"value":4294967295}
  ret(denied)
end
fn g0(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  saved:usize = const() {"value":15728640}
  encoded:u64 = buffer.load.u64.le(w,saved)
  none:u64 = const() {"value":0}
  large:bool = compare.eq(encoded,none)
  branch large big(s,o,w) small(s,o,w,encoded)
block big(s1:readbuf,o1:mutbuf,w1:mutbuf)
  direct:u32 = call(s1,o1,w1) {"function":"m0"}
  ret(direct)
block small(s2:readbuf,o2:mutbuf,w2:mutbuf,e2:u64)
  one:u64 = const() {"value":1}
  size:u64 = int.sub.wrap(e2,one)
  offset:usize = int.cast(size) {"mode":"wrap"}
  n:usize = buffer.len(s2)
  bound:usize = const() {"value":1048576}
  total:usize = int.add.checked(offset,n)
  valid:bool = compare.le(total,bound)
  branch valid create(s2,o2,w2,n,offset,total,bound) limit()
block create(s3:readbuf,o3:mutbuf,w3:mutbuf,n3:usize,k3:usize,t3:usize,max3:usize)
  request_buf:buffer,ok:bool = buffer.try_new(t3)
  branch ok prepare(s3,o3,w3,n3,k3,max3,request_buf) release(request_buf)
block prepare(s4:readbuf,o4:mutbuf,w4:mutbuf,n4:usize,k4:usize,max4:usize,b4:buffer)
  image:buffer,ready:bool = buffer.try_new(max4)
  branch ready build(s4,o4,w4,n4,k4,b4,image) cleanup(b4,image)
block cleanup(a:buffer,b:buffer)
  _ = owner.drop(b)
  jump release(a)
block build(s5:readbuf,o5:mutbuf,w5:mutbuf,n5:usize,k5:usize,b5:buffer,t5:buffer)
  origin:usize = const() {"value":0}
  head_at:usize = const() {"value":14680064}
  header:readbuf = borrow.read(w5)
  target:mutbuf = borrow.mut(b5)
  _ = buffer.copy_range(target,header,origin,head_at,k5)
  _ = buffer.copy_range(target,s5,k5,origin,n5)
  _ = loan.end(target)
  _ = loan.end(header)
  source:readbuf = borrow.read(b5)
  binary:mutbuf = borrow.mut(t5)
  status:u32 = call(source,binary,w5) {"function":"f0"}
  _ = loan.end(binary)
  _ = loan.end(source)
  _ = owner.drop(b5)
  written:usize = int.cast(status) {"mode":"wrap"}
  maximum:usize = const() {"value":1048576}
  success:bool = compare.le(written,maximum)
  branch success finish(o5,t5,written,status) reject(t5,status)
block finish(o6:mutbuf,t6:buffer,n6:usize,code6:u32)
  actual:readbuf = borrow.read(t6)
  _ = buffer.copy(o6,actual,n6)
  _ = loan.end(actual)
  _ = owner.drop(t6)
  ret(code6)
block reject(t7:buffer,code7:u32)
  _ = owner.drop(t7)
  ret(code7)
block release(failed:buffer)
  _ = owner.drop(failed)
  jump limit()
block limit()
  budget:u32 = const() {"value":4294967294}
  ret(budget)
end
fn choose_size(w:mutbuf,meta:readbuf) -> (u64) effects(read,write,trap) entry(begin)
block begin(w:mutbuf,meta:readbuf)
  saved:usize = const() {"value":15728640}
  encoded:u64 = buffer.load.u64.le(w,saved)
  first:u64 = const() {"value":1}
  plain:bool = compare.eq(encoded,first)
  fn_at:usize = const() {"value":24}
  block_at:usize = const() {"value":32}
  op_at:usize = const() {"value":40}
  fns:u64 = buffer.load.u64.le(meta,fn_at)
  blocks:u64 = buffer.load.u64.le(meta,block_at)
  ops:u64 = buffer.load.u64.le(meta,op_at)
  maxfn:u64 = const() {"value":192}
  maxblock:u64 = const() {"value":3072}
  maxop:u64 = const() {"value":16384}
  a:bool = compare.gt(fns,maxfn)
  b:bool = compare.gt(blocks,maxblock)
  c:bool = compare.gt(ops,maxop)
  some:bool = bool.or(a,b)
  extended:bool = bool.or(some,c)
  large:bool = bool.and(plain,extended)
  zero:u64 = const() {"value":0}
  selected:u64 = select(large,zero,encoded)
  _ = buffer.store.u64.le(w,saved,selected)
  ret(selected)
end
