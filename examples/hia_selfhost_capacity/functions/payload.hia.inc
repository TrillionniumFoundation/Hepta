hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn admission(s:readbuf,o:mutbuf,t:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,t:mutbuf)
  n:usize = call(s) {"function":"envelope"}
  z:usize = const() {"value":0}
  good:bool = compare.gt(n,z)
  branch good document(s,o,t,n) reject()
block document(packet:readbuf,dst:mutbuf,work:mutbuf,count:usize)
  base:usize = const() {"value":24}
  suffix:usize = const() {"value":17}
  before:usize = int.sub.checked(count,suffix)
  body:usize = int.sub.checked(before,base)
  _ = buffer.copy_range(work,packet,base,base,body)
  extent:usize = call(packet,work,count,before) {"function":"registry"}
  zero:usize = const() {"value":0}
  maximum:usize = const() {"value":400000}
  small:bool = compare.le(extent,maximum)
  known:bool = compare.gt(extent,zero)
  ok:bool = bool.and(small,known)
  branch ok function(dst,work,extent) reject()
block function(target:mutbuf,temp:mutbuf,total:usize)
  prefix:usize = const() {"value":144}
  yes:bool = const() {"value":true}
  function_size:usize = call(temp,total,yes) {"function":"tail"}
  after:usize = call(temp,function_size,target,prefix,yes) {"function":"invoke"}
  valid:bool = compare.gt(after,prefix)
  branch valid outer(target,temp,total,after) reject()
block outer(output:mutbuf,buf:mutbuf,bytes:usize,offset:usize)
  no:bool = const() {"value":false}
  outer_size:usize = call(buf,bytes,no) {"function":"tail"}
  end:usize = call(buf,outer_size,output,offset,no) {"function":"invoke"}
  accepted:bool = compare.gt(end,offset)
  branch accepted done(end) reject()
block done(length:usize)
  result:u32 = int.cast(length) {"mode":"checked"}
  ret(result)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn envelope(s:readbuf) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf)
  n:usize = buffer.len(s)
  minimum:usize = const() {"value":241}
  enough:bool = compare.ge(n,minimum)
  branch enough split(s,n) reject()
block split(data:readbuf,length:usize)
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  b:usize = const() {"value":16}
  tag:u64 = buffer.load.u64.le(data,z)
  size:u64 = buffer.load.u64.le(data,a)
  fields:u64 = buffer.load.u64.le(data,b)
  two:u64 = const() {"value":2}
  list:u64 = const() {"value":5}
  cap:u64 = const() {"value":196592}
  min:u64 = const() {"value":49}
  smaller:bool = compare.le(size,cap)
  larger:bool = compare.ge(size,min)
  islist:bool = compare.eq(tag,list)
  pair:bool = compare.eq(fields,two)
  bounded:bool = bool.and(smaller,larger)
  named:bool = bool.and(islist,pair)
  ok:bool = bool.and(bounded,named)
  bytes:usize = int.cast(size) {"mode":"wrap"}
  branch ok extent(data,length,bytes) reject()
block extent(src:readbuf,limit:usize,body:usize)
  head:usize = const() {"value":16}
  count:usize = int.add.checked(body,head)
  minframe:usize = const() {"value":176}
  maximum:usize = const() {"value":65536}
  rest:usize = int.sub.wrap(limit,count)
  low:bool = compare.ge(rest,minframe)
  high:bool = compare.le(rest,maximum)
  fits:bool = bool.and(low,high)
  branch fits check(src,count,rest) reject()
block check(input:readbuf,total:usize,frame:usize)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  six:u64 = const() {"value":6}
  m:usize = const() {"value":24}
  h:usize = const() {"value":32}
  bytes1:usize = const() {"value":57}
  bytes2:usize = const() {"value":17}
  before:usize = int.sub.checked(total,bytes1)
  expected:u64 = int.cast(before) {"mode":"wrap"}
  at:usize = int.sub.checked(total,bytes2)
  first:u64 = buffer.load.u64.le(input,m)
  start2:u64 = buffer.load.u64.le(input,h)
  flag:u64 = call(input,at,one) {"function":"token"}
  inc:usize = const() {"value":1}
  position:usize = int.sub.checked(total,inc)
  legacy:u8 = buffer.load(input,position)
  none:u8 = const() {"value":0}
  a1:bool = compare.eq(first,six)
  a2:bool = compare.eq(start2,expected)
  a3:bool = compare.eq(flag,one)
  a4:bool = compare.eq(legacy,none)
  root:bool = bool.and(a1,a2)
  ending:bool = bool.and(a3,a4)
  profile:bool = call(input,total,frame) {"function":"terminal"}
  source:bool = bool.and(root,ending)
  current:bool = bool.and(source,profile)
  branch current done(total) reject()
block done(size1:usize)
  ret(size1)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn terminal(s:readbuf,at:usize,n:usize) -> (bool) effects(read,write,trap) entry(start)
block start(s:readbuf,at:usize,n:usize)
  magic:u64 = const() {"value":3544415732018268488}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  doc:u64 = const() {"value":24}
  limit:u64 = const() {"value":256}
  w1:usize = const() {"value":16}
  w2:usize = const() {"value":32}
  w3:usize = const() {"value":48}
  w4:usize = const() {"value":64}
  w5:usize = const() {"value":80}
  w6:usize = const() {"value":96}
  w7:usize = const() {"value":112}
  w8:usize = const() {"value":128}
  i1:usize = int.add.checked(at,w1)
  i2:usize = int.add.checked(at,w2)
  i3:usize = int.add.checked(at,w3)
  i4:usize = int.add.checked(at,w4)
  i5:usize = int.add.checked(at,w5)
  i6:usize = int.add.checked(at,w6)
  i7:usize = int.add.checked(at,w7)
  i8:usize = int.add.checked(at,w8)
  request:u64 = buffer.load.u64.le(s,i3)
  extent:usize = int.sub.checked(n,w4)
  payload:u64 = int.cast(extent) {"mode":"wrap"}
  a0:u64 = call(s,at,magic) {"function":"token"}
  a1:u64 = call(s,i1,zero) {"function":"token"}
  a2:u64 = call(s,i2,zero) {"function":"token"}
  a3:u64 = call(s,i3,request) {"function":"token"}
  a4:u64 = call(s,i4,five) {"function":"token"}
  a5:u64 = call(s,i5,two) {"function":"token"}
  a6:u64 = call(s,i6,two) {"function":"token"}
  a7:u64 = call(s,i7,three) {"function":"token"}
  a8:u64 = call(s,i8,zero) {"function":"token"}
  b0:bool = compare.eq(a0,zero)
  b1:bool = compare.eq(a1,one)
  b2:bool = compare.eq(a2,zero)
  b3:bool = compare.eq(a3,payload)
  b4:bool = compare.eq(a4,six)
  b5:bool = compare.eq(a5,three)
  b6:bool = compare.ge(a6,one)
  b7:bool = compare.le(a6,three)
  b8:bool = compare.eq(a7,zero)
  b9:bool = compare.eq(a8,doc)
  b10:bool = compare.gt(request,zero)
  b11:bool = compare.le(request,limit)
  c0:bool = bool.and(b0,b1)
  c1:bool = bool.and(b2,b3)
  c2:bool = bool.and(b4,b5)
  c3:bool = bool.and(b6,b7)
  c4:bool = bool.and(b8,b9)
  c5:bool = bool.and(b10,b11)
  d0:bool = bool.and(c0,c1)
  d1:bool = bool.and(c2,c3)
  d2:bool = bool.and(c4,c5)
  f:bool = bool.and(d0,d1)
  valid:bool = bool.and(f,d2)
  ret(valid)
end
fn token(s:readbuf,at:usize,kind:u64) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,at:usize,kind:u64)
  n:usize = buffer.len(s)
  width:usize = const() {"value":16}
  left:usize = int.sub.wrap(n,at)
  lower:bool = compare.ge(n,at)
  upper:bool = compare.ge(left,width)
  valid:bool = bool.and(lower,upper)
  branch valid read(s,at,kind) reject()
block read(data:readbuf,pos:usize,k:u64)
  tag:u64 = buffer.load.u64.le(data,pos)
  same:bool = compare.eq(tag,k)
  branch same load(data,pos) reject()
block load(src:readbuf,i:usize)
  eight:usize = const() {"value":8}
  index:usize = int.add.checked(i,eight)
  value:u64 = buffer.load.u64.le(src,index)
  ret(value)
block reject()
  invalid:u64 = const() {"value":18446744073709551615}
  ret(invalid)
end
