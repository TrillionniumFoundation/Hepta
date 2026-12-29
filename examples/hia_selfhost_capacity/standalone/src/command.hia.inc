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
  product:bool = bool.and(a,b)
  prefix_head:u64 = const() {"value":8386109803858062437}
  prefix_tail:u64 = const() {"value":749132874907607649}
  starts:bool = compare.eq(left,prefix_head)
  ends:bool = compare.eq(right,prefix_tail)
  inspect_core:bool = bool.and(starts,ends)
  selected:bool = bool.or(product,inspect_core)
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
  tag:u8 = buffer.load(s7,start)
  letter:u8 = const() {"value":101}
  want:bool = compare.eq(tag,letter)
  check_mode:u32 = const() {"value":2}
  emit_mode:u32 = const() {"value":1}
  operation:u32 = select(want,check_mode,emit_mode)
  status:u32 = call(source,image,arena,operation) {"function":"composite"}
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
fn primitive(s:readbuf,o:mutbuf,w:mutbuf,mode:u32) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)
  size:usize = const() {"value":16777216}
  scratch:buffer,ok:bool = buffer.try_new(size)
  branch ok emit(s,o,scratch,mode) release(scratch)
block emit(s1:readbuf,o1:mutbuf,b1:buffer,mode1:u32)
  at:usize = const() {"value":15728640}
  plain:u64 = const() {"value":1}
  policy:mutbuf = borrow.mut(b1)
  _ = buffer.store.u64.le(policy,at,plain)
  result:u32 = call(s1,o1,policy,mode1) {"function":"compile_core"}
  _ = loan.end(policy)
  _ = owner.drop(b1)
  ret(result)
block release(empty:buffer)
  _ = owner.drop(empty)
  budget:u32 = const() {"value":4294967294}
  ret(budget)
end
fn composite(s:readbuf,o:mutbuf,w:mutbuf,mode:u32) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)
  bytes:u32 = call(s,o,w) {"function":"qhandoff"}
  count:usize = int.cast(bytes) {"mode":"wrap"}
  zero:usize = const() {"value":0}
  max:usize = const() {"value":1048576}
  some:bool = compare.gt(count,zero)
  fits:bool = compare.lt(count,max)
  ready:bool = bool.and(some,fits)
  branch ready allocate(o,w,count,mode) reject(bytes)
block allocate(o1:mutbuf,w1:mutbuf,n1:usize,mode1:u32)
  prefix:usize = const() {"value":1}
  length:usize = int.add.wrap(n1,prefix)
  request:buffer,ok:bool = buffer.try_new(length)
  branch ok expand(o1,w1,n1,request,mode1) release(request)
block expand(o2:mutbuf,w2:mutbuf,n2:usize,b2:buffer,mode2:u32)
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
  branch valid exact(o2,w2,size,mode2) reject(result)
block exact(o3:mutbuf,w3:mutbuf,n3:usize,mode3:u32)
  core:buffer,saved:bool = buffer.try_new(n3)
  branch saved check(o3,w3,n3,core,mode3) release(core)
block check(o4:mutbuf,w4:mutbuf,n4:usize,b4:buffer,mode4:u32)
  original:readbuf = borrow.read(o4)
  target:mutbuf = borrow.mut(b4)
  _ = buffer.copy(target,original,n4)
  _ = loan.end(target)
  _ = loan.end(original)
  source:readbuf = borrow.read(b4)
  status:u32 = call(source,o4,w4,mode4) {"function":"primitive"}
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
  standard:bool = const() {"value":false}
  status:u32 = call(s3,state,json,standard) {"function":"a0"}
  _ = loan.end(json)
  _ = loan.end(state)
  _ = owner.drop(nodes3)
  _ = owner.drop(cells3)
  ret(status)
end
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
  ordinary:u32 = const() {"value":0}
  json:u32 = call(s4,o4,w4,ordinary) {"function":"compile_core"}
  ret(json)
block text(s5:readbuf,o5:mutbuf,w5:mutbuf)
  raw:u32 = call(s5,o5,w5) {"function":"assemble"}
  ret(raw)
block fail()
  error:u32 = const() {"value":4294967295}
  ret(error)
end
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
  direct:u32 = call(s2,o2,w2) {"function":"dispatch"}
  ret(direct)
block split(s3:readbuf,o3:mutbuf,w3:mutbuf,n3:usize)
  position:u64 = call(s3) {"function":"header_start"}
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
  status:u32 = call(module,o5,w5) {"function":"dispatch"}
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
  fn_at:usize = const() {"value":24}
  block_at:usize = const() {"value":32}
  op_at:usize = const() {"value":40}
  fns:u64 = buffer.load.u64.le(meta,fn_at)
  blocks:u64 = buffer.load.u64.le(meta,block_at)
  ops:u64 = buffer.load.u64.le(meta,op_at)
  choice:u64 = call(w,encoded,fns,blocks,ops) {"function":"choose_counted"}
  ret(choice)
end
fn choose_counted(w:mutbuf,encoded:u64,fns:u64,blocks:u64,ops:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,encoded:u64,fns:u64,blocks:u64,ops:u64)
  saved:usize = const() {"value":15728640}
  first:u64 = const() {"value":1}
  plain:bool = compare.eq(encoded,first)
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
fn choose_core_size(w:mutbuf,d:mutbuf,bounded:bool) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,d:mutbuf,bounded:bool)
  saved:usize = const() {"value":15728640}
  encoded:u64 = buffer.load.u64.le(w,saved)
  first:u64 = const() {"value":1}
  plain:bool = compare.eq(encoded,first)
  general:bool = bool.not(bounded)
  count:bool = bool.and(plain,general)
  branch count module(w,d,encoded) skip(encoded)
block skip(unchanged:u64)
  ret(unchanged)
block module(m:mutbuf,data:mutbuf,mode:u64)
  root:u64 = const() {"value":0}
  functions_key:u64 = const() {"value":4}
  functions:u64 = call(data,root,functions_key) {"function":"modulea0_f17"}
  n:u64 = call(data,functions) {"function":"modulea0_f15"}
  head:u64 = call(data,functions) {"function":"modulea0_f16"}
  jump functions_loop(m,data,mode,n,head,root,root)
block functions_loop(m1:mutbuf,d1:mutbuf,e1:u64,n1:u64,f1:u64,b1:u64,o1:u64)
  none:u64 = const() {"value":18446744073709551615}
  has_fn:bool = compare.ne(f1,none)
  branch has_fn count_blocks(m1,d1,e1,n1,f1,b1,o1) select_size(m1,e1,n1,b1,o1)
block count_blocks(m2:mutbuf,d2:mutbuf,e2:u64,n2:u64,f2:u64,b2:u64,o2:u64)
  blocks_key:u64 = const() {"value":512}
  blocks:u64 = call(d2,f2,blocks_key) {"function":"modulea0_f17"}
  quantity:u64 = call(d2,blocks) {"function":"modulea0_f15"}
  total:u64 = int.add.checked(b2,quantity)
  cursor:u64 = call(d2,blocks) {"function":"modulea0_f16"}
  later:u64 = call(d2,f2) {"function":"modulea0_f26"}
  jump blocks_loop(m2,d2,e2,n2,later,total,o2,cursor)
block blocks_loop(m3:mutbuf,d3:mutbuf,e3:u64,n3:u64,f3:u64,b3:u64,o3:u64,k3:u64)
  end_id:u64 = const() {"value":18446744073709551615}
  has_block:bool = compare.ne(k3,end_id)
  branch has_block count_ops(m3,d3,e3,n3,f3,b3,o3,k3) functions_loop(m3,d3,e3,n3,f3,b3,o3)
block count_ops(m4:mutbuf,d4:mutbuf,e4:u64,n4:u64,f4:u64,b4:u64,o4:u64,k4:u64)
  ops_key:u64 = const() {"value":4096}
  ops:u64 = call(d4,k4,ops_key) {"function":"modulea0_f17"}
  length:u64 = call(d4,ops) {"function":"modulea0_f15"}
  sum:u64 = int.add.checked(o4,length)
  next:u64 = call(d4,k4) {"function":"modulea0_f26"}
  jump blocks_loop(m4,d4,e4,n4,f4,b4,sum,next)
block select_size(m5:mutbuf,e5:u64,n5:u64,b5:u64,o5:u64)
  choice:u64 = call(m5,e5,n5,b5,o5) {"function":"choose_counted"}
  ret(choice)
end
fn assemble(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  bytes:usize = const() {"value":65536}
  area:buffer,ok:bool = buffer.try_new(bytes)
  branch ok parse(s,o,w,area) release(area)
block parse(s1:readbuf,o1:mutbuf,w1:mutbuf,b1:buffer)
  arena:mutbuf = borrow.mut(b1)
  result:u32 = call(s1,o1,arena) {"function":"p0"}
  _ = loan.end(arena)
  count:usize = int.cast(result) {"mode":"wrap"}
  zero:usize = const() {"value":0}
  maxsize:usize = const() {"value":8388608}
  nonzero:bool = compare.gt(count,zero)
  fits:bool = compare.le(count,maxsize)
  success:bool = bool.and(nonzero,fits)
  branch success profile(s1,o1,w1,b1,count) reject(b1,result)
block reject(b2:buffer,result2:u32)
  _ = owner.drop(b2)
  limit:u32 = const() {"value":4294967294}
  bad:u32 = const() {"value":4294967295}
  exceeded:bool = compare.eq(result2,limit)
  fail:u32 = select(exceeded,limit,bad)
  ret(fail)
block profile(s3:readbuf,o3:mutbuf,w3:mutbuf,b3:buffer,len3:usize)
  info:readbuf = borrow.read(b3)
  allowed:bool = call(s3,info) {"function":"profile_ok"}
  chosen:u64 = call(w3,info) {"function":"choose_size"}
  _ = loan.end(info)
  branch allowed own(o3,w3,len3,b3) release(b3)
block own(o4:mutbuf,w4:mutbuf,len4:usize,b4:buffer)
  _ = owner.drop(b4)
  exact:buffer,ready:bool = buffer.try_new(len4)
  branch ready run(o4,w4,len4,exact) release(exact)
block run(o5:mutbuf,w5:mutbuf,len5:usize,b5:buffer)
  original:readbuf = borrow.read(o5)
  target:mutbuf = borrow.mut(b5)
  _ = buffer.copy(target,original,len5)
  _ = loan.end(target)
  _ = loan.end(original)
  source:readbuf = borrow.read(b5)
  ordinary:u32 = const() {"value":0}
  status:u32 = call(source,o5,w5,ordinary) {"function":"compile_core"}
  _ = loan.end(source)
  _ = owner.drop(b5)
  ret(status)
block release(empty:buffer)
  _ = owner.drop(empty)
  full:u32 = const() {"value":4294967294}
  ret(full)
end
fn profile_ok(s:readbuf,c:readbuf) -> (bool) effects(read,trap) entry(begin)
block begin(s:readbuf,c:readbuf)
  length:usize = buffer.len(s)
  zero:usize = const() {"value":0}
  nonempty:bool = compare.gt(length,zero)
  branch nonempty test(s,c,length) invalid(nonempty)
block invalid(denied:bool)
  ret(denied)
block test(s1:readbuf,c1:readbuf,len1:usize)
  mode_at:usize = const() {"value":16}
  schema_at:usize = const() {"value":128}
  functions_at:usize = const() {"value":24}
  blocks_at:usize = const() {"value":32}
  ops_at:usize = const() {"value":40}
  rows_at:usize = const() {"value":112}
  version:u64 = buffer.load.u64.le(c1,mode_at)
  schema:u64 = buffer.load.u64.le(c1,schema_at)
  functions:u64 = buffer.load.u64.le(c1,functions_at)
  blocks:u64 = buffer.load.u64.le(c1,blocks_at)
  ops:u64 = buffer.load.u64.le(c1,ops_at)
  rows:u64 = buffer.load.u64.le(c1,rows_at)
  one:u64 = const() {"value":1}
  nine:u64 = const() {"value":57}
  v1:bool = compare.eq(version,one)
  v9:bool = compare.eq(schema,nine)
  extended:bool = bool.and(v1,v9)
  input_max:usize = const() {"value":1048576}
  function_max:u64 = const() {"value":256}
  block_max:u64 = const() {"value":4096}
  op_max:u64 = const() {"value":16384}
  input_ok:bool = compare.le(len1,input_max)
  functions_ok:bool = compare.le(functions,function_max)
  blocks_ok:bool = compare.le(blocks,block_max)
  ops_ok:bool = compare.le(ops,op_max)
  size:u64 = int.cast(len1) {"mode":"wrap"}
  index:u64 = int.sub.wrap(size,one)
  at:usize = int.cast(index) {"mode":"wrap"}
  last:u8 = buffer.load(s1,at)
  lf:u8 = const() {"value":10}
  empty_last:bool = compare.eq(last,lf)
  next_row:u64 = int.add.wrap(rows,one)
  line_count:u64 = select(empty_last,next_row,rows)
  rows_ok:bool = compare.le(line_count,op_max)
  shape:bool = bool.and(functions_ok,blocks_ok)
  code:bool = bool.and(shape,ops_ok)
  text:bool = bool.and(input_ok,rows_ok)
  standard:bool = bool.and(code,text)
  allowed:bool = bool.or(extended,standard)
  ret(allowed)
end
fn compile_core(s:readbuf,o:mutbuf,w:mutbuf,mode:u32) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,mode:u32)
  size:usize = const() {"value":268435456}
  cells:buffer,ok:bool = buffer.try_new(size)
  branch ok arena(s,o,w,cells,mode) refuse(cells)
block arena(s1:readbuf,o1:mutbuf,w1:mutbuf,cells1:buffer,mode1:u32)
  scratch:usize = const() {"value":67112960}
  nodes:buffer,ready:bool = buffer.try_new(scratch)
  branch ready run(s1,o1,w1,cells1,nodes,mode1) release(cells1,nodes)
block release(cells2:buffer,nodes2:buffer)
  _ = owner.drop(nodes2)
  jump refuse(cells2)
block refuse(empty:buffer)
  _ = owner.drop(empty)
  limit:u32 = const() {"value":4294967294}
  ret(limit)
block run(s3:readbuf,o3:mutbuf,w3:mutbuf,cells3:buffer,nodes3:buffer,mode3:u32)
  state:mutbuf = borrow.mut(cells3)
  json:mutbuf = borrow.mut(nodes3)
  status:u32 = call(s3,o3,w3,state,json,mode3) {"function":"pipeline"}
  _ = loan.end(json)
  _ = loan.end(state)
  _ = owner.drop(nodes3)
  _ = owner.drop(cells3)
  ret(status)
end
fn pipeline(s:readbuf,o:mutbuf,w:mutbuf,c:mutbuf,d:mutbuf,mode:u32) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,c:mutbuf,d:mutbuf,mode:u32)
  zero:u32 = const() {"value":0}
  bounded:bool = compare.gt(mode,zero)
  status:u32 = call(s,c,d,bounded) {"function":"a0"}
  admitted:bool = compare.eq(status,zero)
  branch admitted choose(s,o,w,c,d,mode,bounded) reject(status)
block choose(s0:readbuf,o0:mutbuf,w0:mutbuf,c0:mutbuf,d0:mutbuf,m0:u32,b0:bool)
  query:u32 = const() {"value":2}
  report:bool = compare.eq(m0,query)
  branch report publish(s0,o0) render(s0,o0,w0,c0,d0,b0)
block publish(accepted:readbuf,reply:mutbuf)
  count:usize = buffer.len(accepted)
  _ = buffer.copy(reply,accepted,count)
  written:u32 = int.cast(count) {"mode":"wrap"}
  ret(written)
block render(s1:readbuf,o1:mutbuf,w1:mutbuf,c1:mutbuf,d1:mutbuf,bounded1:bool)
  selected:u64 = call(w1,d1,bounded1) {"function":"choose_core_size"}
  mode_at:usize = const() {"value":40}
  nodes_at:usize = const() {"value":48}
  depth_at:usize = const() {"value":56}
  flat:u64 = const() {"value":0}
  public_nodes:u64 = const() {"value":262144}
  development_nodes:u64 = const() {"value":1048576}
  nodes:u64 = select(bounded1,public_nodes,development_nodes)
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
  result:u32 = call(source,o3,w3) {"function":"g0"}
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
