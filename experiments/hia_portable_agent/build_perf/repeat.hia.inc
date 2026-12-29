fn agent_batch(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  header:usize = const() {"value":10}
  room:usize = buffer.len(w)
  required:usize = const() {"value":16777216}
  enough:bool = compare.ge(room,required)
  payload:bool = compare.gt(n,header)
  ready:bool = bool.and(enough,payload)
  branch ready inspect(s,o,w,n,header) reject()
block inspect(a:readbuf,b:mutbuf,c:mutbuf,len:usize,skip:usize)
  zero:usize = const() {"value":0}
  eight:usize = const() {"value":8}
  nine:usize = const() {"value":9}
  tag:u64 = buffer.load.u64.le(a,zero)
  expect:u64 = const() {"value":3544421165403556168}
  match:bool = compare.eq(tag,expect)
  m:u8 = buffer.load(a,eight)
  k:u8 = buffer.load(a,nine)
  first:u8 = buffer.load(a,skip)
  h:u8 = const() {"value":104}
  brace:u8 = const() {"value":123}
  text:bool = compare.eq(first,h)
  object:bool = compare.eq(first,brace)
  ordinary:bool = bool.or(text,object)
  one:u8 = const() {"value":1}
  limit:u8 = const() {"value":16}
  known:bool = compare.le(m,one)
  positive:bool = compare.ge(k,one)
  bounded:bool = compare.le(k,limit)
  length:bool = bool.and(positive,bounded)
  control:bool = bool.and(match,known)
  valid:bool = bool.and(control,length)
  permitted:bool = bool.and(ordinary,valid)
  size:usize = int.sub.wrap(len,skip)
  branch permitted allocate(a,b,c,m,k,size,skip) reject()
block allocate(src:readbuf,dest:mutbuf,temp:mutbuf,mode:u8,count:u8,extent:usize,offset:usize)
  data:buffer,ok:bool = buffer.try_new(extent)
  branch ok own(src,dest,temp,mode,count,extent,offset,data) release(data)
block own(raw:readbuf,image:mutbuf,arena:mutbuf,f:u8,reps:u8,bytes:usize,head:usize,box:buffer)
  base:usize = const() {"value":0}
  copy:mutbuf = borrow.mut(box)
  _ = buffer.copy_range(copy,raw,base,head,bytes)
  _ = loan.end(copy)
  immutable:readbuf = borrow.read(box)
  result:u32 = call(immutable,image,arena,f,reps) {"function":"agent_select"}
  _ = loan.end(immutable)
  _ = owner.drop(box)
  ret(result)
block release(blank:buffer)
  _ = owner.drop(blank)
  budget:u32 = const() {"value":4294967294}
  ret(budget)
block reject()
  denied:u32 = const() {"value":4294967295}
  ret(denied)
end
fn agent_select(s:readbuf,o:mutbuf,w:mutbuf,m:u8,k:u8) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,m:u8,k:u8)
  opt_in:u8 = const() {"value":1}
  reuse:bool = compare.eq(m,opt_in)
  branch reuse prepare(s,o,w,k) ordinary(s,o,k)
block ordinary(a:readbuf,b:mutbuf,n:u8)
  whole:u64 = const() {"value":2}
  repeated:u32 = call(a,b,n,whole) {"function":"agent_loop"}
  ret(repeated)
block prepare(source:readbuf,target:mutbuf,scratch:mutbuf,reps:u8)
  at:usize = const() {"value":16777208}
  request:u64 = const() {"value":1}
  _ = buffer.store.u64.le(scratch,at,request)
  status:u32 = call(source,target,scratch) {"function":"agent_target"}
  size:usize = int.cast(status) {"mode":"wrap"}
  cap:usize = buffer.len(target)
  fits:bool = compare.le(size,cap)
  branch fits retain(target,scratch,reps,size) failed(status)
block retain(obj:mutbuf,policy:mutbuf,num:u8,len:usize)
  marker:usize = const() {"value":15728640}
  route:u64 = buffer.load.u64.le(policy,marker)
  max:u64 = const() {"value":1}
  plain:bool = compare.le(route,max)
  branch plain allocate(obj,num,len,route) reject()
block allocate(out:mutbuf,howmany:u8,extent:usize,path:u64)
  data:buffer,ok:bool = buffer.try_new(extent)
  branch ok emit(out,howmany,extent,path,data) release(data)
block emit(image:mutbuf,count:u8,bytes:usize,profile:u64,box:buffer)
  input:readbuf = borrow.read(image)
  copy:mutbuf = borrow.mut(box)
  _ = buffer.copy(copy,input,bytes)
  _ = loan.end(copy)
  _ = loan.end(input)
  immutable:readbuf = borrow.read(box)
  result:u32 = call(immutable,image,count,profile) {"function":"agent_loop"}
  _ = loan.end(immutable)
  _ = owner.drop(box)
  ret(result)
block failed(error:u32)
  ret(error)
block release(blank:buffer)
  _ = owner.drop(blank)
  budget:u32 = const() {"value":4294967294}
  ret(budget)
block reject()
  denied:u32 = const() {"value":4294967295}
  ret(denied)
end
fn agent_stage(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  at:usize = const() {"value":16777208}
  requested:u64 = buffer.load.u64.le(w,at)
  active:u64 = const() {"value":1}
  opt:bool = compare.eq(requested,active)
  branch opt retain(s,o) ordinary(s,o,w)
block ordinary(a:readbuf,b:mutbuf,c:mutbuf)
  code:u32 = call(a,b,c) {"function":"g0"}
  ret(code)
block retain(src:readbuf,dst:mutbuf)
  length:usize = buffer.len(src)
  _ = buffer.copy(dst,src,length)
  amount:u32 = int.cast(length) {"mode":"wrap"}
  ret(amount)
end
fn agent_loop(s:readbuf,o:mutbuf,k:u8,route:u64) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,k:u8,route:u64)
  first:bool = const() {"value":true}
  zero:u32 = const() {"value":0}
  jump run(s,o,k,route,first,zero)
block run(raw:readbuf,image:mutbuf,n:u8,mode:u64,initial:bool,expected:u32)
  reported:u32 = call(raw,image,mode,initial,expected) {"function":"agent_once"}
  size:usize = int.cast(reported) {"mode":"wrap"}
  cap:usize = buffer.len(image)
  fits:bool = compare.le(size,cap)
  one:u8 = const() {"value":1}
  left:u8 = int.sub.wrap(n,one)
  more:bool = compare.gt(n,one)
  again:bool = bool.and(fits,more)
  later:bool = const() {"value":false}
  branch again run(raw,image,left,mode,later,reported) done(reported)
block done(result:u32)
  ret(result)
end
fn agent_once(s:readbuf,o:mutbuf,m:u64,first:bool,expected:u32) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,m:u64,first:bool,expected:u32)
  scratch:usize = const() {"value":16777216}
  work:buffer,ok:bool = buffer.try_new(scratch)
  branch ok allocate(s,o,m,first,expected,work) release(work)
block allocate(a:readbuf,b:mutbuf,p:u64,initial:bool,size:u32,c:buffer)
  length:usize = buffer.len(b)
  product:buffer,ready:bool = buffer.try_new(length)
  branch ready run(a,b,p,initial,size,c,product) cleanup(c,product)
block run(source:readbuf,dest:mutbuf,path:u64,start:bool,n:u32,arena:buffer,image:buffer)
  target:mutbuf = borrow.mut(image)
  storage:mutbuf = borrow.mut(arena)
  code:u32 = call(source,target,storage,path) {"function":"agent_build"}
  _ = loan.end(storage)
  _ = loan.end(target)
  _ = owner.drop(arena)
  raw:readbuf = borrow.read(image)
  status:u32 = call(raw,dest,start,n,code) {"function":"agent_verify"}
  _ = loan.end(raw)
  _ = owner.drop(image)
  ret(status)
block cleanup(x:buffer,y:buffer)
  _ = owner.drop(y)
  jump release(x)
block release(empty:buffer)
  _ = owner.drop(empty)
  budget:u32 = const() {"value":4294967294}
  ret(budget)
end
fn agent_build(s:readbuf,o:mutbuf,w:mutbuf,m:u64) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,m:u64)
  route:u64 = const() {"value":2}
  complete:bool = compare.eq(m,route)
  branch complete whole(s,o,w) machine(s,o,w,m)
block whole(source:readbuf,image:mutbuf,scratch:mutbuf)
  at:usize = const() {"value":16777208}
  disabled:u64 = const() {"value":0}
  _ = buffer.store.u64.le(scratch,at,disabled)
  result:u32 = call(source,image,scratch) {"function":"agent_target"}
  ret(result)
block machine(input:readbuf,output:mutbuf,work:mutbuf,mode:u64)
  marker:usize = const() {"value":15728640}
  _ = buffer.store.u64.le(work,marker,mode)
  code:u32 = call(input,output,work) {"function":"g0"}
  ret(code)
end
fn agent_verify(s:readbuf,o:mutbuf,first:bool,n:u32,status:u32) -> (u32) effects(read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,first:bool,n:u32,status:u32)
  count:usize = int.cast(status) {"mode":"wrap"}
  cap:usize = buffer.len(s)
  fits:bool = compare.le(count,cap)
  branch fits check(s,o,first,n,status,count) done(status)
block check(input:readbuf,saved:mutbuf,initial:bool,expected:u32,got:u32,len:usize)
  branch initial keep(input,saved,got,len) compare(input,saved,expected,got,len)
block keep(value:readbuf,output:mutbuf,bytes:u32,extent:usize)
  _ = buffer.copy(output,value,extent)
  ret(bytes)
block compare(left:readbuf,right:mutbuf,a:u32,b:u32,limit:usize)
  equal:bool = compare.eq(a,b)
  zero:usize = const() {"value":0}
  branch equal words(left,right,b,limit,zero) fail()
block words(src:readbuf,dst:mutbuf,amount:u32,last:usize,i:usize)
  eight:usize = const() {"value":8}
  j:usize = int.add.checked(i,eight)
  full:bool = compare.le(j,last)
  branch full test(src,dst,amount,last,i,j) tail(src,dst,amount,last,i)
block test(data:readbuf,prior:mutbuf,written:u32,endpos:usize,k:usize,next:usize)
  x:u64 = buffer.load.u64.le(data,k)
  y:u64 = buffer.load.u64.le(prior,k)
  agree:bool = compare.eq(x,y)
  branch agree words(data,prior,written,endpos,next) fail()
block tail(from:readbuf,to:mutbuf,reported:u32,stop:usize,pos:usize)
  more:bool = compare.lt(pos,stop)
  branch more byte(from,to,reported,stop,pos) done(reported)
block byte(raw:readbuf,out:mutbuf,actual:u32,size:usize,offset:usize)
  low:u8 = buffer.load(raw,offset)
  high:u8 = buffer.load(out,offset)
  ok:bool = compare.eq(low,high)
  one:usize = const() {"value":1}
  following:usize = int.add.checked(offset,one)
  branch ok tail(raw,out,actual,size,following) fail()
block done(result:u32)
  ret(result)
block fail()
  error:u32 = const() {"value":4294967295}
  ret(error)
end
