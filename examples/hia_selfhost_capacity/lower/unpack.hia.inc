hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn unpack(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  min:usize = const() {"value":81}
  enough:bool = compare.ge(n,min)
  branch enough header(s,o,w) reject()
block header(s1:readbuf,o1:mutbuf,w1:mutbuf)
  zero:usize = const() {"value":0}
  one:usize = const() {"value":1}
  mode:u8 = buffer.load(s1,zero)
  word:u64 = buffer.load.u64.le(s1,one)
  magic:u64 = const() {"value":3544424446725015880}
  f:u8 = const() {"value":70}
  p:u8 = const() {"value":80}
  function:bool = compare.eq(mode,f)
  program:bool = compare.eq(mode,p)
  choice:bool = bool.or(function,program)
  mark:bool = compare.eq(word,magic)
  ok:bool = bool.and(choice,mark)
  branch ok locate(s1,o1,w1,program) reject()
block locate(s2:readbuf,o2:mutbuf,w2:mutbuf,all2:bool)
  first:usize,last:usize = call(s2) {"function":"locate"}
  tagged:u64 = const() {"value":3544406910205774152}
  z:usize = const() {"value":0}
  pos:usize,stop:usize = call(s2,first,tagged) {"function":"payload"}
  valid:bool = compare.gt(pos,z)
  branch valid read(s2,o2,w2,all2,last,pos,stop,z) reject()
block read(s3:readbuf,o3:mutbuf,w3:mutbuf,all3:bool,last3:usize,i3:usize,n3:usize,z3:usize)
  size3:usize = call(s3,o3,w3,i3,n3,z3) {"function":"decode"}
  cap:usize = const() {"value":65536}
  fits:bool = compare.le(size3,cap)
  present:bool = compare.gt(size3,z3)
  good:bool = bool.and(fits,present)
  branch good choose(s3,o3,w3,all3,last3,size3,z3,cap) reject()
block choose(s4:readbuf,o4:mutbuf,w4:mutbuf,all4:bool,last4:usize,size4:usize,z4:usize,cap4:usize)
  branch all4 outer(s4,o4,w4,last4,size4,z4,cap4) done(size4)
block outer(s5:readbuf,o5:mutbuf,w5:mutbuf,last5:usize,size5:usize,z5:usize,cap5:usize)
  view:readbuf = borrow.read(o5)
  _ = buffer.copy_range(w5,view,cap5,z5,size5)
  _ = loan.end(view)
  marker:u64 = const() {"value":3544415732219595080}
  start5:usize,end5:usize = call(s5,last5,marker) {"function":"payload"}
  available:bool = compare.gt(start5,z5)
  branch available emit(s5,o5,w5,start5,end5,size5) reject()
block emit(s6:readbuf,o6:mutbuf,w6:mutbuf,i6:usize,n6:usize,size6:usize)
  total:usize = call(s6,o6,w6,i6,n6,size6) {"function":"decode"}
  none:usize = const() {"value":0}
  success:bool = compare.gt(total,none)
  branch success done(total) reject()
block done(length:usize)
  result:u32 = int.cast(length) {"mode":"checked"}
  ret(result)
block reject()
  failure:u32 = const() {"value":4294967295}
  ret(failure)
end
fn locate(s:readbuf) -> (usize,usize) effects(read,trap) entry(start)
block start(s:readbuf)
  at:usize = const() {"value":9}
  z:usize = const() {"value":0}
  n:usize = buffer.len(s)
  jump step(s,at,n,z,z,z,z,z,z,z,z)
block step(s1:readbuf,i1:usize,n1:usize,a1:usize,b1:usize,c1:usize,d1:usize,e1:usize,f1:usize,g1:usize,h1:usize)
  done:bool = compare.eq(i1,n1)
  branch done finish(a1,h1) check(s1,i1,n1,b1,c1,d1,e1,f1,g1,h1)
block check(s2:readbuf,i2:usize,n2:usize,b2:usize,c2:usize,d2:usize,e2:usize,f2:usize,g2:usize,h2:usize)
  eight:usize = const() {"value":8}
  body:usize = int.add.checked(i2,eight)
  lower:bool = compare.le(body,n2)
  branch lower record(s2,i2,n2,b2,c2,d2,e2,f2,g2,h2,body) reject()
block record(s3:readbuf,i3:usize,n3:usize,b3:usize,c3:usize,d3:usize,e3:usize,f3:usize,g3:usize,h3:usize,body3:usize)
  word:u64 = buffer.load.u64.le(s3,i3)
  size:usize = int.cast(word) {"mode":"wrap"}
  room:usize = int.sub.checked(n3,body3)
  cap:usize = const() {"value":131072}
  fits:bool = compare.le(size,room)
  bounded:bool = compare.le(size,cap)
  valid:bool = bool.and(fits,bounded)
  next:usize = int.add.wrap(body3,size)
  branch valid step(s3,next,n3,b3,c3,d3,e3,f3,g3,h3,i3) reject()
block finish(first:usize,last:usize)
  ret(first,last)
block reject()
  empty:usize = const() {"value":0}
  ret(empty,empty)
end
fn payload(s:readbuf,start:usize,magic:u64) -> (usize,usize) effects(read,trap) entry(begin)
block begin(s:readbuf,start:usize,magic:u64)
  low:usize = const() {"value":9}
  min:u64 = const() {"value":80}
  max:u64 = const() {"value":65536}
  size:u64 = buffer.load.u64.le(s,start)
  assigned:bool = compare.gt(start,low)
  small:bool = compare.le(size,max)
  enough:bool = compare.ge(size,min)
  range:bool = bool.and(small,enough)
  valid:bool = bool.and(range,assigned)
  branch valid check(s,start,magic,size) reject()
block check(raw:readbuf,at:usize,mark:u64,bytes:u64)
  eight:usize = const() {"value":8}
  sixteen:usize = const() {"value":16}
  head:u64 = const() {"value":64}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  a:usize = int.add.checked(at,eight)
  b:usize = int.add.checked(a,eight)
  c:usize = int.add.checked(b,eight)
  d:usize = int.add.checked(c,eight)
  f:usize = int.add.checked(d,sixteen)
  g:usize = int.add.checked(f,eight)
  h:usize = int.add.checked(g,eight)
  pos:usize = int.add.checked(h,eight)
  size1:u64 = int.sub.checked(bytes,head)
  size2:usize = int.cast(size1) {"mode":"wrap"}
  end:usize = int.add.checked(pos,size2)
  tag:u64 = buffer.load.u64.le(raw,a)
  action:u64 = buffer.load.u64.le(raw,b)
  sequence:u64 = buffer.load.u64.le(raw,c)
  final:u64 = buffer.load.u64.le(raw,d)
  request:u64 = buffer.load.u64.le(raw,g)
  payload:u64 = buffer.load.u64.le(raw,h)
  ok1:bool = compare.eq(tag,mark)
  ok2:bool = compare.eq(action,zero)
  ok3:bool = compare.eq(sequence,zero)
  ok4:bool = compare.eq(final,one)
  ok5:bool = compare.gt(request,zero)
  ok6:bool = compare.eq(payload,size1)
  pair1:bool = bool.and(ok1,ok2)
  pair2:bool = bool.and(ok3,ok4)
  pair3:bool = bool.and(ok5,ok6)
  both:bool = bool.and(pair1,pair2)
  ok:bool = bool.and(both,pair3)
  branch ok done(pos,end) reject()
block done(left:usize,right:usize)
  ret(left,right)
block reject()
  empty:usize = const() {"value":0}
  ret(empty,empty)
end
