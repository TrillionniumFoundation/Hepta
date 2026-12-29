hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn translate(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  width:usize = const() {"value":10}
  ready:bool = compare.ge(n,width)
  branch ready inspect(s,o,w,n,width) ordinary(s,o,w)
block inspect(s1:readbuf,o1:mutbuf,w1:mutbuf,n1:usize,k1:usize)
  zero:usize = const() {"value":0}
  two:usize = const() {"value":2}
  left:u64 = buffer.load.u64.le(s1,zero)
  right:u64 = buffer.load.u64.le(s1,two)
  head:u64 = const() {"value":8388362703419043683}
  tail:u64 = const() {"value":749132909284126829}
  a:bool = compare.eq(left,head)
  b:bool = compare.eq(right,tail)
  selected:bool = bool.and(a,b)
  branch selected bounded(s1,o1,n1,k1) ordinary(s1,o1,w1)
block ordinary(s2:readbuf,o2:mutbuf,w2:mutbuf)
  standard:u32 = call(s2,o2,w2) {"function":"versions"}
  ret(standard)
block bounded(s3:readbuf,o3:mutbuf,n3:usize,k3:usize)
  size:usize = int.sub.wrap(n3,k3)
  min:usize = const() {"value":1}
  max:usize = const() {"value":1048576}
  nonempty:bool = compare.ge(size,min)
  fits:bool = compare.le(size,max)
  valid:bool = bool.and(nonempty,fits)
  branch valid exact(s3,o3,size,k3,max) reject()
block exact(s4:readbuf,o4:mutbuf,n4:usize,k4:usize,m4:usize)
  input:buffer,ok:bool = buffer.try_new(n4)
  branch ok output(s4,o4,n4,k4,m4,input) release(input)
block output(s5:readbuf,o5:mutbuf,n5:usize,k5:usize,m5:usize,i5:buffer)
  stage:buffer,good:bool = buffer.try_new(m5)
  branch good scratch(s5,o5,n5,k5,m5,i5,stage) discard(i5,stage)
block scratch(s6:readbuf,o6:mutbuf,n6:usize,k6:usize,m6:usize,i6:buffer,d6:buffer)
  temporary:buffer,available:bool = buffer.try_new(m6)
  branch available emit(s6,o6,n6,k6,m6,i6,d6,temporary) cleanup(i6,d6,temporary)
block emit(s7:readbuf,o7:mutbuf,n7:usize,k7:usize,m7:usize,i7:buffer,d7:buffer,t7:buffer)
  start:usize = const() {"value":0}
  dst:mutbuf = borrow.mut(i7)
  _ = buffer.copy_range(dst,s7,start,k7,n7)
  _ = loan.end(dst)
  source:readbuf = borrow.read(i7)
  image:mutbuf = borrow.mut(d7)
  arena:mutbuf = borrow.mut(t7)
  status:u32 = call(source,image,arena) {"function":"composite"}
  _ = loan.end(arena)
  _ = loan.end(image)
  _ = loan.end(source)
  _ = owner.drop(t7)
  _ = owner.drop(i7)
  count:usize = int.cast(status) {"mode":"wrap"}
  success:bool = compare.le(count,m7)
  branch success copy(o7,d7,count,status) denied(d7,status)
block copy(o8:mutbuf,d8:buffer,n8:usize,code8:u32)
  actual:readbuf = borrow.read(d8)
  _ = buffer.copy(o8,actual,n8)
  _ = loan.end(actual)
  _ = owner.drop(d8)
  ret(code8)
block denied(failed:buffer,code:u32)
  _ = owner.drop(failed)
  ret(code)
block cleanup(i9:buffer,d9:buffer,t9:buffer)
  _ = owner.drop(t9)
  jump discard(i9,d9)
block discard(i10:buffer,d10:buffer)
  _ = owner.drop(d10)
  jump release(i10)
block release(i11:buffer)
  _ = owner.drop(i11)
  full:u32 = const() {"value":4294967294}
  ret(full)
block reject()
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn primitive(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  size:usize = const() {"value":16777216}
  scratch:buffer,ok:bool = buffer.try_new(size)
  branch ok emit(s,o,scratch) release(scratch)
block emit(s1:readbuf,o1:mutbuf,b1:buffer)
  at:usize = const() {"value":15728640}
  plain:u64 = const() {"value":1}
  policy:mutbuf = borrow.mut(b1)
  _ = buffer.store.u64.le(policy,at,plain)
  result:u32 = call(s1,o1,policy) {"function":"compile_core"}
  _ = loan.end(policy)
  _ = owner.drop(b1)
  ret(result)
block release(empty:buffer)
  _ = owner.drop(empty)
  budget:u32 = const() {"value":4294967294}
  ret(budget)
end
