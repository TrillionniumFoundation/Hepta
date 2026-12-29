fn orchestrate(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,e:readbuf,f:mutbuf,w:mutbuf,r:mutbuf,i:usize) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,e:readbuf,f:mutbuf,w:mutbuf,r:mutbuf,i:usize)
  jump next(p,o,t,s,d,e,f,w,r,i)
block next(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,d1:mutbuf,e1:readbuf,f1:mutbuf,w1:mutbuf,r1:mutbuf,i1:usize)
  c_1_1:usize = const() {"value":780000}
  count1:u64 = buffer.load.u64.le(t1,c_1_1)
  c_2_1:usize = const() {"value":780008}
  helpers1:u64 = buffer.load.u64.le(t1,c_2_1)
  c_3_1:u64 = const() {"value":1}
  current1:u64 = int.add.checked(count1,c_3_1)
  view_n1:readbuf = borrow.read(s1)
  n1:u32 = call(view_n1,r1,w1) {"function":"b0"}
  _ = loan.end(view_n1)
  c_4_1:u64 = const() {"value":3544423428800989512}
  c_5_1:u64 = const() {"value":2}
  c_6_1:u64 = const() {"value":0}
  c_7_1:u64 = const() {"value":2000}
  done1:bool = call(r1,n1,c_4_1,c_5_1,c_6_1,c_7_1,count1,c_6_1,count1,helpers1) {"function":"matches"}
  c_8_1:u64 = const() {"value":10}
  more1:bool = call(r1,n1,c_4_1,c_5_1,c_6_1,c_8_1,current1,c_6_1,count1,helpers1) {"function":"matches"}
  c_9_1:u64 = const() {"value":64}
  bounded1:bool = compare.le(current1,c_9_1)
  open1:bool = bool.and(bounded1,more1)
  valid1:bool = bool.or(done1,open1)
  width_j1:usize = const() {"value":64}
  j1:usize = call(o1,i1,r1,width_j1) {"function":"append"}
  room1:bool = compare.gt(j1,i1)
  ok1:bool = bool.and(valid1,room1)
  branch ok1 render(p1,o1,t1,s1,d1,e1,f1,w1,r1,j1,done1,current1,count1) reject()
block render(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,e2:readbuf,f2:mutbuf,w2:mutbuf,r2:mutbuf,i2:usize,done2:bool,current2:u64,count2:u64)
  n2:u32 = call(e2,r2,w2) {"function":"x0"}
  branch done2 final(o2,r2,i2,count2,n2) resume(p2,o2,t2,s2,d2,e2,f2,w2,r2,i2,n2,current2)
block final(o3:mutbuf,r3:mutbuf,i3:usize,count3:u64,n3:u32)
  c_1_3:u64 = const() {"value":3544415732219595080}
  c_2_3:u64 = const() {"value":0}
  c_3_3:u64 = const() {"value":4}
  valid3:bool = call(r3,n3,c_1_3,c_2_3,c_2_3,count3,c_3_3,c_3_3) {"function":"object_frame"}
  size3:usize = int.cast(n3) {"mode":"wrap"}
  j3:usize = call(o3,i3,r3,size3) {"function":"append"}
  room3:bool = compare.gt(j3,i3)
  ok3:bool = bool.and(valid3,room3)
  branch ok3 finish(j3) reject()
block finish(i4:usize)
  length4:u32 = int.cast(i4) {"mode":"wrap"}
  ret(length4)
block resume(p5:readbuf,o5:mutbuf,t5:mutbuf,s5:mutbuf,d5:mutbuf,e5:readbuf,f5:mutbuf,w5:mutbuf,r5:mutbuf,i5:usize,n5:u32,current5:u64)
  c_1_5:u64 = const() {"value":3544415732219595080}
  c_2_5:u64 = const() {"value":1}
  c_3_5:u64 = const() {"value":0}
  valid5:bool = call(r5,n5,c_1_5,c_2_5,c_3_5,c_3_5,current5) {"function":"stream"}
  width_j5:usize = const() {"value":112}
  j5:usize = call(o5,i5,r5,width_j5) {"function":"append"}
  branch valid5 prepare(p5,o5,t5,s5,d5,e5,f5,w5,r5,j5) reject()
block prepare(p6:readbuf,o6:mutbuf,t6:mutbuf,s6:mutbuf,d6:mutbuf,e6:readbuf,f6:mutbuf,w6:mutbuf,r6:mutbuf,i6:usize)
  size6:usize = call(p6,t6,r6) {"function":"select_name"}
  j6:usize = call(o6,i6,t6,size6) {"function":"append"}
  c_1_6:usize = const() {"value":0}
  ok6:bool = compare.gt(size6,c_1_6)
  room6:bool = compare.gt(j6,i6)
  valid6:bool = bool.and(ok6,room6)
  branch valid6 select(p6,o6,t6,s6,d6,e6,f6,w6,r6,j6,size6) reject()
block select(p7:readbuf,o7:mutbuf,t7:mutbuf,s7:mutbuf,d7:mutbuf,e7:readbuf,f7:mutbuf,w7:mutbuf,r7:mutbuf,i7:usize,size7:usize)
  c_1_7:bool = const() {"value":true}
  n7:u32 = call(t7,size7,r7,f7,c_1_7) {"function":"send"}
  c_2_7:usize = const() {"value":780016}
  a7:u64 = buffer.load.u64.le(t7,c_2_7)
  c_3_7:usize = const() {"value":780024}
  b7:u64 = buffer.load.u64.le(t7,c_3_7)
  c_4_7:usize = const() {"value":780032}
  q7:u64 = buffer.load.u64.le(t7,c_4_7)
  c_5_7:u64 = const() {"value":3544407953882827080}
  c_6_7:u64 = const() {"value":0}
  ok7:bool = call(r7,n7,c_5_7,c_6_7,c_6_7,c_6_7,a7,b7,q7,c_6_7) {"function":"matches"}
  c_7_7:usize = const() {"value":780008}
  helpers7:u64 = buffer.load.u64.le(t7,c_7_7)
  c_8_7:usize = const() {"value":780056}
  _ = buffer.store.u64.le(t7,c_8_7,helpers7)
  width_j7:usize = const() {"value":64}
  j7:usize = call(o7,i7,r7,width_j7) {"function":"append"}
  branch ok7 admit(p7,o7,t7,s7,d7,e7,f7,w7,r7,j7) reject()
block admit(p8:readbuf,o8:mutbuf,t8:mutbuf,s8:mutbuf,d8:mutbuf,e8:readbuf,f8:mutbuf,w8:mutbuf,r8:mutbuf,i8:usize)
  n8:u32 = call(p8,o8,t8,s8,d8,f8,r8,i8) {"function":"process"}
  j8:usize = int.cast(n8) {"mode":"wrap"}
  room8:bool = compare.gt(j8,i8)
  c_1_8:usize = const() {"value":1048576}
  fits8:bool = compare.le(j8,c_1_8)
  ok8:bool = bool.and(room8,fits8)
  branch ok8 lower(p8,o8,t8,s8,d8,e8,f8,w8,r8,j8) reject()
block lower(p9:readbuf,o9:mutbuf,t9:mutbuf,s9:mutbuf,d9:mutbuf,e9:readbuf,f9:mutbuf,w9:mutbuf,r9:mutbuf,i9:usize)
  j9:usize = call(p9,o9,t9,s9,d9,f9,r9,w9,i9) {"function":"lower"}
  ok9:bool = compare.gt(j9,i9)
  branch ok9 complete(p9,o9,t9,s9,d9,e9,f9,w9,r9,j9) reject()
block complete(p10:readbuf,o10:mutbuf,t10:mutbuf,s10:mutbuf,d10:mutbuf,e10:readbuf,f10:mutbuf,w10:mutbuf,r10:mutbuf,i10:usize)
  j10:usize = call(o10,t10,s10,f10,r10,w10,i10) {"function":"complete"}
  ok10:bool = compare.gt(j10,i10)
  branch ok10 next(p10,o10,t10,s10,d10,e10,f10,w10,r10,j10) reject()
block reject()
  invalid11:u32 = const() {"value":4294967295}
  ret(invalid11)
end
fn complete(o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize)
  c_1_:usize = const() {"value":32}
  a:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:usize = const() {"value":40}
  b:u64 = buffer.load.u64.le(r,c_2_)
  c_3_:usize = const() {"value":48}
  q:u64 = buffer.load.u64.le(r,c_3_)
  view_n:readbuf = borrow.read(s)
  n:u32 = call(view_n,r,f) {"function":"y0"}
  _ = loan.end(view_n)
  c_4_:u64 = const() {"value":3544406910205774152}
  c_5_:u64 = const() {"value":6}
  c_6_:u64 = const() {"value":7}
  ok:bool = call(r,n,c_4_,a,b,q,c_5_,c_6_) {"function":"object_frame"}
  size:usize = int.cast(n) {"mode":"wrap"}
  j:usize = call(o,i,r,size) {"function":"append"}
  c_7_:usize = const() {"value":780016}
  _ = buffer.store.u64.le(t,c_7_,a)
  c_8_:usize = const() {"value":780024}
  _ = buffer.store.u64.le(t,c_8_,b)
  c_9_:usize = const() {"value":780032}
  _ = buffer.store.u64.le(t,c_9_,q)
  branch ok metadata(o,t,f,r,w,j,a,b,q) reject()
block metadata(o1:mutbuf,t1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,b1:u64,q1:u64)
  c_1_1:usize = const() {"value":0}
  c_2_1:u64 = const() {"value":3544422299073595720}
  _ = buffer.store.u64.le(t1,c_1_1,c_2_1)
  c_3_1:usize = const() {"value":8}
  c_4_1:u64 = const() {"value":0}
  _ = buffer.store.u64.le(t1,c_3_1,c_4_1)
  width_j1:usize = const() {"value":16}
  j1:usize = call(o1,i1,t1,width_j1) {"function":"append"}
  width1:usize = const() {"value":16}
  n1:u32 = call(t1,width1,r1,f1) {"function":"deliver"}
  ok1:bool = call(t1,r1,n1,a1,b1,q1) {"function":"metadata"}
  size1:usize = int.cast(n1) {"mode":"wrap"}
  after1:usize = call(o1,j1,r1,size1) {"function":"append"}
  branch ok1 lease(o1,t1,f1,r1,w1,after1) reject()
block lease(o2:mutbuf,t2:mutbuf,f2:mutbuf,r2:mutbuf,w2:mutbuf,i2:usize)
  c_1_2:usize = const() {"value":780000}
  count2:u64 = buffer.load.u64.le(t2,c_1_2)
  c_2_2:usize = const() {"value":780008}
  helpers2:u64 = buffer.load.u64.le(t2,c_2_2)
  c_3_2:u64 = const() {"value":1}
  current2:u64 = int.add.checked(count2,c_3_2)
  c_4_2:u64 = const() {"value":9223372036854775808}
  handle2:u64 = int.add.checked(count2,c_4_2)
  view_n2:readbuf = borrow.read(f2)
  n2:u32 = call(view_n2,r2,w2) {"function":"b0"}
  _ = loan.end(view_n2)
  c_5_2:u64 = const() {"value":3544423428800989512}
  c_6_2:u64 = const() {"value":4}
  c_7_2:u64 = const() {"value":0}
  c_8_2:u64 = const() {"value":11}
  valid2:bool = call(r2,n2,c_5_2,c_6_2,c_7_2,c_8_2,current2,handle2,current2,helpers2) {"function":"matches"}
  width_j2:usize = const() {"value":64}
  j2:usize = call(o2,i2,r2,width_j2) {"function":"append"}
  _ = buffer.store.u64.le(t2,c_1_2,current2)
  branch valid2 bind(o2,t2,r2,w2,j2,current2,helpers2,handle2) reject()
block bind(o3:mutbuf,t3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,current3:u64,helpers3:u64,handle3:u64)
  c_1_3:u64 = const() {"value":1}
  c_2_3:u64 = const() {"value":0}
  j3:usize = call(o3,t3,r3,w3,i3,current3,c_1_3,handle3,c_2_3,current3,helpers3) {"function":"bind"}
  ret(j3)
block reject()
  invalid4:usize = const() {"value":0}
  ret(invalid4)
end
fn bind(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,current:u64,kind:u64,handle:u64,phase:u64,count:u64,helpers:u64) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,current:u64,kind:u64,handle:u64,phase:u64,count:u64,helpers:u64)
  c_1_:usize = const() {"value":0}
  c_2_:u64 = const() {"value":3544404737103317320}
  _ = buffer.store.u64.le(t,c_1_,c_2_)
  c_3_:usize = const() {"value":8}
  _ = buffer.store.u64.le(t,c_3_,current)
  c_4_:usize = const() {"value":16}
  _ = buffer.store.u64.le(t,c_4_,kind)
  c_5_:usize = const() {"value":24}
  _ = buffer.store.u64.le(t,c_5_,handle)
  width_j:usize = const() {"value":32}
  j:usize = call(o,i,t,width_j) {"function":"append"}
  width:usize = const() {"value":32}
  c_6_:bool = const() {"value":false}
  n:u32 = call(t,width,r,w,c_6_) {"function":"send"}
  c_7_:u64 = const() {"value":3544423428800989512}
  c_8_:u64 = const() {"value":0}
  ok:bool = call(r,n,c_7_,c_8_,c_8_,phase,current,c_8_,count,helpers) {"function":"matches"}
  width_after:usize = const() {"value":64}
  after:usize = call(o,j,r,width_after) {"function":"append"}
  result:usize = select(ok,after,c_1_)
  ret(result)
end
fn metadata(t:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64) -> (bool) effects(read,write,trap) entry(start)
block start(t:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64)
  c_1_:usize = const() {"value":780056}
  old:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780008}
  total:u64 = buffer.load.u64.le(t,c_2_)
  aok:bool = compare.le(old,total)
  c_3_:u64 = const() {"value":64}
  bok:bool = compare.le(total,c_3_)
  valid:bool = bool.and(aok,bok)
  branch valid check(t,r,n,a,b,q,old,total) reject()
block check(t1:mutbuf,r1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,old1:u64,total1:u64)
  added1:u64 = int.sub.checked(total1,old1)
  size_ok1:u32 = const() {"value":64}
  c_1_1:u64 = const() {"value":3544408005422434632}
  c_2_1:u64 = const() {"value":0}
  ok1:bool = call(r1,size_ok1,c_1_1,a1,b1,total1,added1,c_2_1,q1,c_2_1) {"function":"matches"}
  c_3_1:u64 = const() {"value":24}
  width1:u64 = int.mul.checked(total1,c_3_1)
  c_4_1:u64 = const() {"value":64}
  base1:u64 = int.add.checked(width1,c_4_1)
  c_5_1:u64 = const() {"value":8}
  delta1:u64 = int.mul.checked(added1,c_5_1)
  size1:u64 = int.add.checked(base1,delta1)
  bytes1:u64 = int.cast(n1) {"mode":"wrap"}
  exact1:bool = compare.eq(bytes1,size1)
  good1:bool = bool.and(ok1,exact1)
  first1:u64 = const() {"value":0}
  branch good1 next(t1,r1,first1,total1,old1,base1) reject()
block next(t2:mutbuf,r2:mutbuf,row2:u64,total2:u64,old2:u64,base2:u64)
  end2:bool = compare.eq(row2,total2)
  branch end2 success() row(t2,r2,row2,total2,old2,base2)
block row(t3:mutbuf,r3:mutbuf,row3:u64,total3:u64,old3:u64,base3:u64)
  c_1_3:u64 = const() {"value":32}
  stride3:u64 = int.mul.checked(row3,c_1_3)
  c_2_3:u64 = const() {"value":781000}
  entry3:u64 = int.add.checked(stride3,c_2_3)
  source3:usize = int.cast(entry3) {"mode":"wrap"}
  c_3_3:u64 = const() {"value":24}
  width3:u64 = int.mul.checked(row3,c_3_3)
  c_4_3:u64 = const() {"value":64}
  offset3:u64 = int.add.checked(width3,c_4_3)
  target3:usize = int.cast(offset3) {"mode":"wrap"}
  c_5_3:usize = const() {"value":0}
  src_task3:usize = int.add.checked(source3,c_5_3)
  saved_task3:u64 = buffer.load.u64.le(t3,src_task3)
  dst_task3:usize = int.add.checked(target3,c_5_3)
  task3:u64 = buffer.load.u64.le(r3,dst_task3)
  task_ok3:bool = compare.eq(saved_task3,task3)
  c_6_3:usize = const() {"value":8}
  src_operation3:usize = int.add.checked(source3,c_6_3)
  saved_operation3:u64 = buffer.load.u64.le(t3,src_operation3)
  dst_operation3:usize = int.add.checked(target3,c_6_3)
  operation3:u64 = buffer.load.u64.le(r3,dst_operation3)
  operation_ok3:bool = compare.eq(saved_operation3,operation3)
  c_7_3:usize = const() {"value":16}
  src_name3:usize = int.add.checked(source3,c_7_3)
  saved_name3:u64 = buffer.load.u64.le(t3,src_name3)
  dst_name3:usize = int.add.checked(target3,c_7_3)
  name3:u64 = buffer.load.u64.le(r3,dst_name3)
  name_ok3:bool = compare.eq(saved_name3,name3)
  c_8_3:usize = const() {"value":24}
  src_request3:usize = int.add.checked(source3,c_8_3)
  request3:u64 = buffer.load.u64.le(t3,src_request3)
  c_9_3:u64 = const() {"value":1}
  next3:u64 = int.add.checked(row3,c_9_3)
  ok_tmp0_3:bool = bool.and(task_ok3,operation_ok3)
  ok3:bool = bool.and(ok_tmp0_3,name_ok3)
  branch ok3 trace(t3,r3,row3,total3,old3,base3,next3,request3) reject()
block trace(t4:mutbuf,r4:mutbuf,row4:u64,total4:u64,old4:u64,base4:u64,next4:u64,request4:u64)
  known4:bool = compare.lt(row4,old4)
  branch known4 next(t4,r4,next4,total4,old4,base4) check_request(t4,r4,row4,total4,old4,base4,next4,request4)
block check_request(t5:mutbuf,r5:mutbuf,row5:u64,total5:u64,old5:u64,base5:u64,next5:u64,request5:u64)
  delta5:u64 = int.sub.checked(row5,old5)
  c_1_5:u64 = const() {"value":8}
  width5:u64 = int.mul.checked(delta5,c_1_5)
  off5:u64 = int.add.checked(base5,width5)
  at5:usize = int.cast(off5) {"mode":"wrap"}
  reported5:u64 = buffer.load.u64.le(r5,at5)
  ok5:bool = compare.eq(reported5,request5)
  branch ok5 next(t5,r5,next5,total5,old5,base5) reject()
block success()
  c_1_6:bool = const() {"value":true}
  ret(c_1_6)
block reject()
  invalid7:bool = const() {"value":false}
  ret(invalid7)
end
