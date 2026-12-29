fn continue_first(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,e:readbuf,n:u32) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,e:readbuf,n:u32)
  at:usize = int.cast(n) {"mode":"wrap"}
  limit:usize = buffer.len(o)
  fits:bool = compare.le(at,limit)
  branch fits execute(p,o,t,s,d,f,r,w,e,at) reject()
block execute(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,e1:readbuf,i1:usize)
  offset:usize = call(p1,o1,t1,s1,d1,f1,r1,i1) {"function":"lower"}
  zero:usize = const() {"value":0}
  valid:bool = compare.gt(offset,zero)
  branch valid close(o1,t1,s1,f1,r1,w1,e1,offset) reject()
block close(o2:mutbuf,t2:mutbuf,s2:mutbuf,f2:mutbuf,r2:mutbuf,w2:mutbuf,e2:readbuf,i2:usize)
  status:u32 = call(o2,t2,s2,f2,r2,w2,e2,i2) {"function":"finish"}
  ret(status)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
fn lower(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,i:usize) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,i:usize)
  off1:usize = const() {"value":32}
  off2:usize = const() {"value":40}
  off3:usize = const() {"value":48}
  serial:u64 = buffer.load.u64.le(r,off1)
  slots:u64 = buffer.load.u64.le(r,off2)
  id:u64 = buffer.load.u64.le(r,off3)
  first:u64 = const() {"value":1}
  jump step(p,o,t,s,d,f,r,i,first,serial,slots,id)
block step(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,f1:mutbuf,r1:mutbuf,i1:usize,k1:u64,a1:u64,b1:u64,q1:u64)
  n1:u32 = call(s1,r1,f1,k1) {"function":"run_kernel"}
  move1:u64,fresh1:u64,next1:u64 = call(r1,n1,k1,a1,b1,q1) {"function":"route"}
  width1:usize = const() {"value":64}
  after1:usize = call(o1,i1,r1,width1) {"function":"append"}
  z1:usize = const() {"value":0}
  zero1:u64 = const() {"value":0}
  valid1:bool = compare.gt(move1,zero1)
  room1:bool = compare.gt(after1,z1)
  ok1:bool = bool.and(valid1,room1)
  branch ok1 check(p1,o1,t1,s1,d1,f1,r1,after1,move1,fresh1,b1,next1) reject()
block check(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,f2:mutbuf,r2:mutbuf,i2:usize,k2:u64,a2:u64,b2:u64,q2:u64)
  four2:u64 = const() {"value":4}
  dispatch:bool = compare.lt(k2,four2)
  branch dispatch step(p2,o2,t2,s2,d2,f2,r2,i2,k2,a2,b2,q2) check_service(p2,o2,t2,s2,d2,f2,r2,i2,k2,a2,b2,q2)
block check_service(p3:readbuf,o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,i3:usize,k3:u64,a3:u64,b3:u64,q3:u64)
  six:u64 = const() {"value":6}
  final:bool = compare.eq(k3,six)
  branch final done(i3) render(p3,o3,t3,s3,d3,f3,r3,i3,k3,a3,b3,q3)
block render(p4:readbuf,o4:mutbuf,t4:mutbuf,s4:mutbuf,d4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,k4:u64,a4:u64,b4:u64,q4:u64)
  at4:usize = const() {"value":24}
  phase4:u64 = buffer.load.u64.le(r4,at4)
  view4:readbuf = borrow.read(s4)
  n4:u32 = call(view4,r4,f4) {"function":"y0"}
  _ = loan.end(view4)
  count4:usize = int.cast(n4) {"mode":"wrap"}
  after4:usize = call(o4,i4,r4,count4) {"function":"append"}
  z4:usize = const() {"value":0}
  room4:bool = compare.gt(after4,z4)
  branch room4 query(p4,o4,t4,s4,d4,f4,r4,after4,k4,a4,b4,q4,phase4,n4) reject()
block query(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,f5:mutbuf,r5:mutbuf,i5:usize,k5:u64,a5:u64,b5:u64,q5:u64,h5:u64,n5:u32)
  four5:u64 = const() {"value":4}
  two5:u64 = const() {"value":2}
  special:bool = compare.eq(k5,four5)
  kind5:u64 = select(special,four5,two5)
  len5:usize = call(p5,r5,n5,t5,kind5,a5,b5,q5) {"function":"service"}
  after5:usize = call(o5,i5,t5,len5) {"function":"append"}
  z5:usize = const() {"value":0}
  valid5:bool = compare.gt(len5,z5)
  room5:bool = compare.gt(after5,z5)
  ok5:bool = bool.and(valid5,room5)
  branch ok5 types(p5,o5,t5,s5,d5,f5,r5,after5,kind5,a5,b5,q5,h5,len5) reject()
block types(p6:readbuf,o6:mutbuf,t6:mutbuf,s6:mutbuf,d6:mutbuf,f6:mutbuf,r6:mutbuf,i6:usize,k6:u64,a6:u64,b6:u64,q6:u64,h6:u64,len6:usize)
  yes:bool = const() {"value":true}
  n6:u32 = call(t6,d6,s6,len6,yes) {"function":"invoke"}
  size6:usize = int.cast(n6) {"mode":"wrap"}
  after6:usize = call(o6,i6,d6,size6) {"function":"append"}
  bytes6:usize = call(d6,n6,s6,t6,q6,k6) {"function":"response"}
  header6:usize = const() {"value":64}
  valid6:bool = compare.ge(bytes6,header6)
  branch valid6 reply(p6,o6,t6,s6,d6,f6,r6,after6,a6,b6,q6,h6,bytes6) reject()
block reply(p7:readbuf,o7:mutbuf,t7:mutbuf,s7:mutbuf,d7:mutbuf,f7:mutbuf,r7:mutbuf,i7:usize,a7:u64,b7:u64,q7:u64,h7:u64,len7:usize)
  mark7:u64 = const() {"value":3544423394290256200}
  zero7:u64 = const() {"value":0}
  first7:usize = const() {"value":0}
  field7:usize = const() {"value":40}
  _ = buffer.store.u64.le(t7,first7,mark7)
  _ = buffer.store.u64.le(t7,field7,zero7)
  pos7:usize = call(o7,i7,t7,len7) {"function":"append"}
  n7:u32 = call(t7,len7,r7,f7) {"function":"deliver"}
  width7:usize = const() {"value":64}
  after7:usize = call(o7,pos7,r7,width7) {"function":"append"}
  expected7:u64 = const() {"value":3544407953882827080}
  valid7:bool = call(r7,n7,expected7,zero7,zero7,h7,a7,b7,q7,zero7) {"function":"matches"}
  mode7:u64 = const() {"value":1}
  branch valid7 step(p7,o7,t7,s7,d7,f7,r7,after7,mode7,a7,b7,q7) reject()
block done(end:usize)
  ret(end)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn service(p:readbuf,r:mutbuf,n:u32,t:mutbuf,kind:u64,a:u64,b:u64,q:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,r:mutbuf,n:u32,t:mutbuf,kind:u64,a:u64,b:u64,q:u64)
  four:u64 = const() {"value":4}
  special:bool = compare.eq(kind,four)
  branch special partial(r,n,t,a,b,q) parameters(p,r,n,t,kind,a,b,q)
block partial(r1:mutbuf,n1:u32,t1:mutbuf,a1:u64,b1:u64,q1:u64)
  length1:usize = call(r1,n1,t1,a1,b1,q1) {"function":"partial"}
  ret(length1)
block parameters(p2:readbuf,r2:mutbuf,n2:u32,t2:mutbuf,k2:u64,a2:u64,b2:u64,q2:u64)
  magic:u64 = const() {"value":3544406910205774152}
  valid:bool = call(r2,n2,magic,k2,a2,b2,q2) {"function":"stream"}
  branch valid write(p2,r2,t2,k2) reject()
block write(src:readbuf,frame:mutbuf,out:mutbuf,action:u64)
  extent:usize = const() {"value":112}
  length:usize = call(src,frame,out,action,extent) {"function":"request"}
  ret(length)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
