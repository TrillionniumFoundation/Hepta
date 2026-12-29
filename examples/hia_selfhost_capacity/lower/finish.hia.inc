fn object_frame(r:mutbuf,n:u32,magic:u64,serial:u64,slots:u64,id:u64,minimum:u64,maximum:u64) -> (bool) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,magic:u64,serial:u64,slots:u64,id:u64,minimum:u64,maximum:u64)
  cap:u32 = const() {"value":65536}
  header:u32 = const() {"value":64}
  min:u32 = const() {"value":80}
  first:bool = compare.le(n,cap)
  second:bool = compare.ge(n,min)
  range:bool = bool.and(first,second)
  width:u64 = const() {"value":64}
  full:u64 = int.cast(n) {"mode":"wrap"}
  bytes:u64 = int.sub.wrap(full,width)
  z:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  frame:bool = call(r,header,magic,z,z,one,serial,slots,id,bytes) {"function":"matches"}
  valid:bool = bool.and(range,frame)
  at1:usize = const() {"value":64}
  at2:usize = const() {"value":72}
  kind:u64 = buffer.load.u64.le(r,at1)
  fields:u64 = buffer.load.u64.le(r,at2)
  obj:u64 = const() {"value":6}
  table:bool = compare.eq(kind,obj)
  lo:bool = compare.ge(fields,minimum)
  hi:bool = compare.le(fields,maximum)
  count:bool = bool.and(lo,hi)
  record:bool = bool.and(table,count)
  ok:bool = bool.and(valid,record)
  ret(ok)
end
fn finish(o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,e:readbuf,i:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,e:readbuf,i:usize)
  off1:usize = const() {"value":32}
  off2:usize = const() {"value":40}
  off3:usize = const() {"value":48}
  serial:u64 = buffer.load.u64.le(r,off1)
  slots:u64 = buffer.load.u64.le(r,off2)
  id:u64 = buffer.load.u64.le(r,off3)
  types:readbuf = borrow.read(s)
  n:u32 = call(types,r,f) {"function":"y0"}
  _ = loan.end(types)
  marker:u64 = const() {"value":3544406910205774152}
  min:u64 = const() {"value":6}
  max:u64 = const() {"value":7}
  valid:bool = call(r,n,marker,serial,slots,id,min,max) {"function":"object_frame"}
  bytes:usize = int.cast(n) {"mode":"wrap"}
  branch valid mirror(o,t,s,f,r,w,e,i,bytes,serial,slots,id) reject()
block mirror(o1:mutbuf,t1:mutbuf,s1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,e1:readbuf,i1:usize,n1:usize,a1:u64,b1:u64,q1:u64)
  after1:usize = call(o1,i1,r1,n1) {"function":"append"}
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  width:usize = const() {"value":16}
  h:usize = const() {"value":64}
  zero:u64 = const() {"value":0}
  mark1:u64 = const() {"value":3544422299073595720}
  _ = buffer.store.u64.le(t1,z,mark1)
  _ = buffer.store.u64.le(t1,a,zero)
  pos1:usize = call(o1,after1,t1,width) {"function":"append"}
  size1:u32 = call(t1,width,r1,f1) {"function":"deliver"}
  result1:usize = call(o1,pos1,r1,h) {"function":"append"}
  meta:u64 = const() {"value":3544408005422434632}
  ok1:bool = call(r1,size1,meta,a1,b1,zero,zero,zero,q1,zero) {"function":"matches"}
  branch ok1 lease(o1,t1,s1,f1,r1,w1,e1,result1) reject()
block lease(o2:mutbuf,t2:mutbuf,s2:mutbuf,f2:mutbuf,r2:mutbuf,w2:mutbuf,e2:readbuf,i2:usize)
  view:readbuf = borrow.read(f2)
  n2:u32 = call(view,r2,w2) {"function":"b0"}
  _ = loan.end(view)
  magic2:u64 = const() {"value":3544423428800989512}
  action2:u64 = const() {"value":4}
  phase2:u64 = const() {"value":11}
  one2:u64 = const() {"value":1}
  zero2:u64 = const() {"value":0}
  object2:u64 = const() {"value":9223372036854775808}
  valid2:bool = call(r2,n2,magic2,action2,zero2,phase2,one2,object2,one2,zero2) {"function":"matches"}
  width2:usize = const() {"value":64}
  after2:usize = call(o2,i2,r2,width2) {"function":"append"}
  branch valid2 bind(o2,t2,s2,r2,w2,e2,after2,magic2,one2,zero2,object2) reject()
block bind(o3:mutbuf,t3:mutbuf,s3:mutbuf,r3:mutbuf,w3:mutbuf,e3:readbuf,i3:usize,m3:u64,a3:u64,z3:u64,obj3:u64)
  at0:usize = const() {"value":0}
  at1:usize = const() {"value":8}
  at2:usize = const() {"value":16}
  at3:usize = const() {"value":24}
  request3:usize = const() {"value":32}
  reply3:usize = const() {"value":64}
  mark3:u64 = const() {"value":3544404737103317320}
  _ = buffer.store.u64.le(t3,at0,mark3)
  _ = buffer.store.u64.le(t3,at1,a3)
  _ = buffer.store.u64.le(t3,at2,a3)
  _ = buffer.store.u64.le(t3,at3,obj3)
  pos3:usize = call(o3,i3,t3,request3) {"function":"append"}
  no:bool = const() {"value":false}
  size3:u32 = call(t3,request3,r3,w3,no) {"function":"send"}
  after3:usize = call(o3,pos3,r3,reply3) {"function":"append"}
  ok3:bool = call(r3,size3,m3,z3,z3,z3,a3,z3,a3,z3) {"function":"matches"}
  branch ok3 next(o3,s3,r3,w3,e3,after3,m3,a3,z3) reject()
block next(o4:mutbuf,s4:mutbuf,r4:mutbuf,w4:mutbuf,e4:readbuf,i4:usize,m4:u64,a4:u64,z4:u64)
  desc:readbuf = borrow.read(s4)
  n4:u32 = call(desc,r4,w4) {"function":"b0"}
  _ = loan.end(desc)
  two4:u64 = const() {"value":2}
  last4:u64 = const() {"value":2000}
  other4:u64 = const() {"value":10}
  done4:bool = call(r4,n4,m4,two4,z4,last4,a4,z4,a4,z4) {"function":"matches"}
  more4:bool = call(r4,n4,m4,two4,z4,other4,two4,z4,a4,z4) {"function":"matches"}
  valid4:bool = bool.or(done4,more4)
  width4:usize = const() {"value":64}
  after4:usize = call(o4,i4,r4,width4) {"function":"append"}
  branch valid4 render(o4,r4,w4,e4,after4,done4) reject()
block render(o5:mutbuf,r5:mutbuf,w5:mutbuf,e5:readbuf,i5:usize,done5:bool)
  n5:u32 = call(e5,r5,w5) {"function":"x0"}
  magic5:u64 = const() {"value":3544415732219595080}
  one5:u64 = const() {"value":1}
  zero5:u64 = const() {"value":0}
  branch done5 complete(o5,r5,i5,n5,magic5,one5,zero5) continuation(o5,r5,i5,n5,magic5,one5,zero5)
block complete(o6:mutbuf,r6:mutbuf,i6:usize,n6:u32,m6:u64,a6:u64,z6:u64)
  four6:u64 = const() {"value":4}
  ok6:bool = call(r6,n6,m6,z6,z6,a6,four6,four6) {"function":"object_frame"}
  branch ok6 write(o6,r6,i6,n6) reject()
block continuation(o7:mutbuf,r7:mutbuf,i7:usize,n7:u32,m7:u64,a7:u64,z7:u64)
  two7:u64 = const() {"value":2}
  ok7:bool = call(r7,n7,m7,a7,z7,z7,two7) {"function":"stream"}
  branch ok7 write(o7,r7,i7,n7) reject()
block write(dst:mutbuf,frame:mutbuf,pos:usize,count:u32)
  payload:usize = int.cast(count) {"mode":"wrap"}
  total:usize = call(dst,pos,frame,payload) {"function":"append"}
  empty:usize = const() {"value":0}
  success:bool = compare.gt(total,empty)
  branch success done(total) reject()
block done(end:usize)
  result:u32 = int.cast(end) {"mode":"checked"}
  ret(result)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
