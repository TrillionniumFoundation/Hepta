fn process(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,i:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,i:usize)
  z:u64 = const() {"value":0}
  jump step(p,o,t,s,d,f,r,i,z,z,z)
block step(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,f1:mutbuf,r1:mutbuf,i1:usize,prev1:u64,serial1:u64,slots1:u64)
  types1:readbuf = borrow.read(s1)
  n1:u32 = call(types1,r1,f1) {"function":"a0"}
  _ = loan.end(types1)
  width1:usize = const() {"value":64}
  after1:usize = call(o1,i1,r1,width1) {"function":"append"}
  off1:usize = const() {"value":24}
  at_a:usize = const() {"value":32}
  at_b:usize = const() {"value":40}
  at_id:usize = const() {"value":48}
  h1:u64 = buffer.load.u64.le(r1,off1)
  a1:u64 = buffer.load.u64.le(r1,at_a)
  b1:u64 = buffer.load.u64.le(r1,at_b)
  id1:u64 = buffer.load.u64.le(r1,at_id)
  ok1:bool,end1:bool = call(r1,n1,prev1,serial1,slots1) {"function":"transition"}
  branch ok1 check(p1,o1,t1,s1,d1,f1,r1,after1,h1,id1,a1,b1,end1) reject()
block check(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,f2:mutbuf,r2:mutbuf,i2:usize,h2:u64,id2:u64,a2:u64,b2:u64,end2:bool)
  branch end2 finish(i2) render(p2,o2,t2,s2,d2,f2,r2,i2,h2,id2,a2,b2)
block render(p3:readbuf,o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,i3:usize,h3:u64,id3:u64,a3:u64,b3:u64)
  types3:readbuf = borrow.read(s3)
  n3:u32 = call(types3,r3,f3) {"function":"y0"}
  _ = loan.end(types3)
  marker3:u64 = const() {"value":3544406910205774152}
  kind3:u64 = const() {"value":2}
  valid3:bool = call(r3,n3,marker3,kind3,a3,b3,id3) {"function":"stream"}
  extent3:usize = const() {"value":112}
  after3:usize = call(o3,i3,r3,extent3) {"function":"append"}
  branch valid3 request(p3,o3,t3,s3,d3,f3,r3,after3,h3,id3,a3,b3,kind3,extent3) reject()
block request(p4:readbuf,o4:mutbuf,t4:mutbuf,s4:mutbuf,d4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,h4:u64,id4:u64,a4:u64,b4:u64,k4:u64,size4:usize)
  n4:usize = call(p4,r4,t4,k4,size4) {"function":"request"}
  after4:usize = call(o4,i4,t4,n4) {"function":"append"}
  z4:usize = const() {"value":0}
  valid4:bool = compare.gt(n4,z4)
  space4:bool = compare.gt(after4,z4)
  ok4:bool = bool.and(valid4,space4)
  branch ok4 parameters(p4,o4,t4,s4,d4,f4,r4,after4,h4,id4,a4,b4,k4,n4) reject()
block parameters(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,f5:mutbuf,r5:mutbuf,i5:usize,h5:u64,id5:u64,a5:u64,b5:u64,k5:u64,size5:usize)
  yes5:bool = const() {"value":true}
  n5:u32 = call(t5,d5,s5,size5,yes5) {"function":"invoke"}
  bytes5:usize = int.cast(n5) {"mode":"wrap"}
  after5:usize = call(o5,i5,d5,bytes5) {"function":"append"}
  length5:usize = call(d5,n5,s5,t5,id5,k5) {"function":"response"}
  header5:usize = const() {"value":64}
  valid5:bool = compare.ge(length5,header5)
  branch valid5 deliver(p5,o5,t5,s5,d5,f5,r5,after5,h5,id5,a5,b5,length5,yes5) reject()
block deliver(p6:readbuf,o6:mutbuf,t6:mutbuf,s6:mutbuf,d6:mutbuf,f6:mutbuf,r6:mutbuf,i6:usize,h6:u64,id6:u64,a6:u64,b6:u64,size6:usize,yes6:bool)
  count6:usize = call(t6,size6,id6) {"function":"ack"}
  cursor6:usize = call(o6,i6,t6,count6) {"function":"append"}
  n6:u32 = call(t6,count6,r6,f6,yes6) {"function":"send"}
  width6:usize = const() {"value":64}
  after6:usize = call(o6,cursor6,r6,width6) {"function":"append"}
  marker6:u64 = const() {"value":3544407953882827080}
  z6:u64 = const() {"value":0}
  ready6:bool = call(r6,n6,marker6,z6,z6,h6,a6,b6,id6,z6) {"function":"matches"}
  branch ready6 step(p6,o6,t6,s6,d6,f6,r6,after6,id6,a6,b6) reject()
block finish(total:usize)
  zero:usize = const() {"value":0}
  fits:bool = compare.gt(total,zero)
  branch fits accept(total) reject()
block accept(bytes:usize)
  status:u32 = int.cast(bytes) {"mode":"checked"}
  ret(status)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn transition(s:mutbuf,n:u32,prev:u64,serial:u64,slots:u64) -> (bool,bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,prev:u64,serial:u64,slots:u64)
  at1:usize = const() {"value":8}
  at2:usize = const() {"value":24}
  at3:usize = const() {"value":32}
  at4:usize = const() {"value":40}
  at5:usize = const() {"value":48}
  action:u64 = buffer.load.u64.le(s,at1)
  phase:u64 = buffer.load.u64.le(s,at2)
  fresh:u64 = buffer.load.u64.le(s,at3)
  used:u64 = buffer.load.u64.le(s,at4)
  id:u64 = buffer.load.u64.le(s,at5)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  four:u64 = const() {"value":4}
  ten:u64 = const() {"value":10}
  final:u64 = const() {"value":100}
  limit:u64 = const() {"value":256}
  max1:u64 = const() {"value":8192}
  max2:u64 = const() {"value":32768}
  marker:u64 = const() {"value":3544407953882827080}
  header:bool = call(s,n,marker,action,zero,phase,fresh,used,id,zero) {"function":"matches"}
  lower1:bool = compare.ge(fresh,serial)
  lower2:bool = compare.ge(used,slots)
  upper1:bool = compare.le(fresh,max1)
  upper2:bool = compare.le(used,max2)
  active1:bool = bool.and(lower1,lower2)
  active2:bool = bool.and(upper1,upper2)
  inventory:bool = bool.and(active1,active2)
  valid:bool = bool.and(header,inventory)
  done:bool = compare.eq(action,ten)
  complete:bool = compare.eq(phase,final)
  terminal:bool = bool.and(done,complete)
  ask:bool = compare.eq(action,two)
  params:bool = compare.eq(phase,two)
  output:bool = compare.eq(phase,four)
  phase_ok:bool = bool.or(params,output)
  service:bool = bool.and(ask,phase_ok)
  mode:bool = bool.or(terminal,service)
  next:u64 = int.add.wrap(prev,one)
  expected:u64 = select(done,prev,next)
  same:bool = compare.eq(expected,id)
  small:bool = compare.le(id,limit)
  bounded:bool = compare.le(prev,limit)
  both:bool = bool.and(small,bounded)
  sequence:bool = bool.and(same,both)
  frame:bool = bool.and(valid,mode)
  ok:bool = bool.and(frame,sequence)
  ret(ok,done)
end
fn ack(t:mutbuf,n:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(t:mutbuf,n:usize,id:u64)
  magic:u64 = const() {"value":3544424519571687752}
  zero:u64 = const() {"value":0}
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  d:usize = const() {"value":24}
  e:usize = const() {"value":32}
  h:usize = const() {"value":64}
  count:u64 = buffer.load.u64.le(t,e)
  _ = buffer.store.u64.le(t,a,magic)
  _ = buffer.store.u64.le(t,b,id)
  _ = buffer.store.u64.le(t,c,zero)
  _ = buffer.store.u64.le(t,d,count)
  jump step(t,n,h,e)
block step(w:mutbuf,len:usize,pos:usize,at:usize)
  done:bool = compare.eq(pos,len)
  branch done finish(at) next(w,len,pos,at)
block next(buf:mutbuf,limit:usize,i:usize,j:usize)
  value:u64 = buffer.load.u64.le(buf,i)
  _ = buffer.store.u64.le(buf,j,value)
  width:usize = const() {"value":8}
  src:usize = int.add.checked(i,width)
  dest:usize = int.add.checked(j,width)
  jump step(buf,limit,src,dest)
block finish(end:usize)
  ret(end)
end
