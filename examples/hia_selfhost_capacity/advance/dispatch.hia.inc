fn initial(o:mutbuf,t:mutbuf,n:usize,at:usize,w:mutbuf,r:mutbuf,fn:bool) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,n:usize,at:usize,w:mutbuf,r:mutbuf,fn:bool)
  wire:usize = call(t,n,fn) {"function":"tail"}
  pos:usize = call(o,at,t,wire) {"function":"append"}
  result:u32 = call(t,wire,r,w,fn) {"function":"send"}
  first:u64 = const() {"value":3544407953882827080}
  second:u64 = const() {"value":3544423428800989512}
  magic:u64 = select(fn,first,second)
  ok:bool = call(r,result,magic) {"function":"ready"}
  branch ok done(o,r,pos) reject()
block done(dst:mutbuf,reply:mutbuf,offset:usize)
  bytes:usize = const() {"value":64}
  after:usize = call(dst,offset,reply,bytes) {"function":"append"}
  ret(after)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn issue(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf,n:usize,f:mutbuf,w:mutbuf,r:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,nil:readbuf,n:usize,f:mutbuf,w:mutbuf,r:mutbuf)
  flag:u64 = const() {"value":3544424446725015880}
  zero:usize = const() {"value":0}
  begin:usize = const() {"value":8}
  _ = buffer.store.u64.le(o,zero,flag)
  yes:bool = const() {"value":true}
  no:bool = const() {"value":false}
  fn:usize = call(o,t,n,begin,f,r,yes) {"function":"initial"}
  pos:usize = call(o,t,n,fn,w,r,no) {"function":"initial"}
  ok:bool = compare.gt(pos,begin)
  branch ok next(p,o,t,s,d,nil,f,w,r,pos) reject()
block next(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,e1:readbuf,f1:mutbuf,w1:mutbuf,r1:mutbuf,i1:usize)
  view1:readbuf = borrow.read(s1)
  count1:u32 = call(view1,r1,w1) {"function":"b0"}
  _ = loan.end(view1)
  magic1:u64 = const() {"value":3544423428800989512}
  zero1:u64 = const() {"value":0}
  one1:u64 = const() {"value":1}
  two1:u64 = const() {"value":2}
  ten1:u64 = const() {"value":10}
  normal1:bool = call(r1,count1,magic1,two1,zero1,ten1,one1,zero1,zero1,zero1) {"function":"matches"}
  width1:usize = const() {"value":64}
  after1:usize = call(o1,i1,r1,width1) {"function":"append"}
  branch normal1 render(p1,o1,t1,s1,d1,e1,f1,w1,r1,after1) reject()
block render(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,e2:readbuf,f2:mutbuf,w2:mutbuf,r2:mutbuf,i2:usize)
  count2:u32 = call(e2,r2,w2) {"function":"x0"}
  magic2:u64 = const() {"value":3544415732219595080}
  zero2:u64 = const() {"value":0}
  one2:u64 = const() {"value":1}
  normal2:bool = call(r2,count2,magic2,one2,zero2,zero2,one2) {"function":"stream"}
  width2:usize = const() {"value":112}
  after2:usize = call(o2,i2,r2,width2) {"function":"append"}
  branch normal2 command(p2,o2,t2,s2,d2,f2,r2,after2) reject()
block command(p3:readbuf,o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,i3:usize)
  extent3:usize = call(p3,t3,r3) {"function":"select_name"}
  zero3:usize = const() {"value":0}
  valid3:bool = compare.gt(extent3,zero3)
  after3:usize = call(o3,i3,t3,extent3) {"function":"append"}
  branch valid3 select(p3,o3,t3,s3,d3,f3,r3,after3,extent3) reject()
block select(p4:readbuf,o4:mutbuf,t4:mutbuf,s4:mutbuf,d4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,n4:usize)
  fn4:bool = const() {"value":true}
  count4:u32 = call(t4,n4,r4,f4,fn4) {"function":"send"}
  magic4:u64 = const() {"value":3544407953882827080}
  valid4:bool = call(r4,count4,magic4) {"function":"ready"}
  width4:usize = const() {"value":64}
  after4:usize = call(o4,i4,r4,width4) {"function":"append"}
  branch valid4 advance(p4,o4,t4,s4,d4,f4,r4,after4) reject()
block advance(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,f5:mutbuf,r5:mutbuf,i5:usize)
  status:u32 = call(p5,o5,t5,s5,d5,f5,r5,i5) {"function":"process"}
  ret(status)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
end
