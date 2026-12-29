fn preserve(t:mutbuf,d:mutbuf,i:usize,k:u64) -> (bool) effects(read,write,trap) entry(start)
block start(t:mutbuf,d:mutbuf,i:usize,k:u64)
  c_1_:u64 = const() {"value":5}
  task:bool = compare.eq(k,c_1_)
  branch task save(t,d,i) success()
block save(t1:mutbuf,d1:mutbuf,i1:usize)
  c_1_1:usize = const() {"value":104}
  id1:u64 = buffer.load.u64.le(d1,c_1_1)
  c_2_1:usize = const() {"value":780040}
  prev1:u64 = buffer.load.u64.le(t1,c_2_1)
  c_3_1:u64 = const() {"value":0}
  known1:bool = compare.gt(id1,c_3_1)
  new1:bool = compare.eq(prev1,c_3_1)
  c_4_1:usize = const() {"value":65536}
  size1:bool = compare.le(i1,c_4_1)
  c_5_1:usize = const() {"value":0}
  nonempty1:bool = compare.gt(i1,c_5_1)
  valid_tmp0_1:bool = bool.and(known1,new1)
  valid_tmp1_1:bool = bool.and(valid_tmp0_1,size1)
  valid1:bool = bool.and(valid_tmp1_1,nonempty1)
  branch valid1 record(t1,d1,i1,id1) reject()
block record(t2:mutbuf,d2:mutbuf,i2:usize,id2:u64)
  c_1_2:usize = const() {"value":780040}
  _ = buffer.store.u64.le(t2,c_1_2,id2)
  extent2:u64 = int.cast(i2) {"mode":"wrap"}
  c_2_2:usize = const() {"value":780048}
  _ = buffer.store.u64.le(t2,c_2_2,extent2)
  raw_t2:readbuf = borrow.read(t2)
  c_3_2:usize = const() {"value":0}
  _ = buffer.copy_range(d2,raw_t2,c_3_2,c_3_2,i2)
  _ = loan.end(raw_t2)
  raw_d2:readbuf = borrow.read(d2)
  c_4_2:usize = const() {"value":800000}
  _ = buffer.copy_range(t2,raw_d2,c_4_2,c_3_2,i2)
  _ = loan.end(raw_d2)
  jump success()
block success()
  c_1_3:bool = const() {"value":true}
  ret(c_1_3)
block reject()
  invalid4:bool = const() {"value":false}
  ret(invalid4)
end
fn extended(h:u64) -> (u64) effects() entry(start)
block start(h:u64)
  c_1_:u64 = const() {"value":201}
  phase_201:bool = compare.eq(h,c_1_)
  c_2_:u64 = const() {"value":7}
  c_3_:u64 = const() {"value":0}
  move_201:u64 = select(phase_201,c_2_,c_3_)
  c_4_:u64 = const() {"value":210}
  phase_210:bool = compare.eq(h,c_4_)
  move_210:u64 = select(phase_210,c_2_,move_201)
  c_5_:u64 = const() {"value":220}
  phase_220:bool = compare.eq(h,c_5_)
  move_220:u64 = select(phase_220,c_2_,move_210)
  c_6_:u64 = const() {"value":200}
  phase_200:bool = compare.eq(h,c_6_)
  c_7_:u64 = const() {"value":8}
  move_200:u64 = select(phase_200,c_7_,move_220)
  c_8_:u64 = const() {"value":202}
  phase_202:bool = compare.eq(h,c_8_)
  move_202:u64 = select(phase_202,c_7_,move_200)
  c_9_:u64 = const() {"value":190}
  phase_190:bool = compare.eq(h,c_9_)
  c_10_:u64 = const() {"value":9}
  move_190:u64 = select(phase_190,c_10_,move_202)
  c_11_:u64 = const() {"value":211}
  phase_211:bool = compare.eq(h,c_11_)
  move_211:u64 = select(phase_211,c_10_,move_190)
  c_12_:u64 = const() {"value":212}
  phase_212:bool = compare.eq(h,c_12_)
  c_13_:u64 = const() {"value":10}
  move_212:u64 = select(phase_212,c_13_,move_211)
  ret(move_212)
end
fn envelope_header(r:mutbuf,n:u32,a:u64,b:u64,q:u64,k:u64,count:u64,length:u64) -> (bool) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,a:u64,b:u64,q:u64,k:u64,count:u64,length:u64)
  size_head:u32 = const() {"value":64}
  c_1_:u64 = const() {"value":3544406910205774152}
  c_2_:u64 = const() {"value":0}
  c_3_:u64 = const() {"value":1}
  head:bool = call(r,size_head,c_1_,k,c_2_,c_3_,a,b,q,length) {"function":"matches"}
  bytes:u64 = int.cast(n) {"mode":"wrap"}
  c_4_:u64 = const() {"value":64}
  total:u64 = int.add.checked(length,c_4_)
  exact:bool = compare.eq(bytes,total)
  c_5_:usize = const() {"value":64}
  word_0:u64 = buffer.load.u64.le(r,c_5_)
  c_6_:u64 = const() {"value":5}
  valid_0:bool = compare.eq(word_0,c_6_)
  c_7_:usize = const() {"value":72}
  word_1:u64 = buffer.load.u64.le(r,c_7_)
  valid_1:bool = compare.eq(word_1,count)
  c_8_:usize = const() {"value":80}
  word_2:u64 = buffer.load.u64.le(r,c_8_)
  c_9_:u64 = const() {"value":2}
  valid_2:bool = compare.eq(word_2,c_9_)
  c_10_:usize = const() {"value":88}
  word_3:u64 = buffer.load.u64.le(r,c_10_)
  valid_3:bool = compare.eq(word_3,k)
  valid_tmp0_:bool = bool.and(head,exact)
  valid_tmp1_:bool = bool.and(valid_tmp0_,valid_0)
  valid_tmp2_:bool = bool.and(valid_tmp1_,valid_1)
  valid_tmp3_:bool = bool.and(valid_tmp2_,valid_2)
  valid:bool = bool.and(valid_tmp3_,valid_3)
  ret(valid)
end
fn restore(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf)
  c_1_:u64 = const() {"value":5}
  c_2_:u64 = const() {"value":2}
  c_3_:u64 = const() {"value":48}
  valid:bool = call(r,n,a,b,q,c_1_,c_2_,c_3_) {"function":"envelope_header"}
  c_4_:usize = const() {"value":780040}
  id:u64 = buffer.load.u64.le(t,c_4_)
  c_5_:usize = const() {"value":780048}
  bytes:u64 = buffer.load.u64.le(t,c_5_)
  c_6_:usize = const() {"value":96}
  kind:u64 = buffer.load.u64.le(r,c_6_)
  typed:bool = compare.eq(kind,c_2_)
  c_7_:usize = const() {"value":104}
  issued:u64 = buffer.load.u64.le(r,c_7_)
  exact:bool = compare.eq(issued,id)
  c_8_:u64 = const() {"value":0}
  defined:bool = compare.gt(id,c_8_)
  some:bool = compare.gt(bytes,c_8_)
  c_9_:u64 = const() {"value":65536}
  bounded:bool = compare.le(bytes,c_9_)
  good_tmp0_:bool = bool.and(valid,typed)
  good_tmp1_:bool = bool.and(good_tmp0_,exact)
  good_tmp2_:bool = bool.and(good_tmp1_,defined)
  good_tmp3_:bool = bool.and(good_tmp2_,some)
  good:bool = bool.and(good_tmp3_,bounded)
  branch good write(t,d,bytes) reject()
block write(t1:mutbuf,d1:mutbuf,bytes1:u64)
  size1:usize = int.cast(bytes1) {"mode":"wrap"}
  raw_t1:readbuf = borrow.read(t1)
  c_1_1:usize = const() {"value":0}
  c_2_1:usize = const() {"value":800000}
  _ = buffer.copy_range(d1,raw_t1,c_1_1,c_2_1,size1)
  _ = loan.end(raw_t1)
  raw_d1:readbuf = borrow.read(d1)
  _ = buffer.copy_range(t1,raw_d1,c_1_1,c_1_1,size1)
  _ = loan.end(raw_d1)
  ret(size1)
block reject()
  invalid2:usize = const() {"value":0}
  ret(invalid2)
end
fn literal(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf)
  c_1_:usize = const() {"value":104}
  size:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:usize = const() {"value":96}
  kind:u64 = buffer.load.u64.le(r,c_2_)
  c_3_:u64 = const() {"value":1}
  typed:bool = compare.eq(kind,c_3_)
  c_4_:u64 = const() {"value":0}
  some:bool = compare.gt(size,c_4_)
  c_5_:u64 = const() {"value":128}
  bounded:bool = compare.le(size,c_5_)
  good_tmp0_:bool = bool.and(typed,some)
  good:bool = bool.and(good_tmp0_,bounded)
  branch good check(r,n,a,b,q,t,size) reject()
block check(r1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,t1:mutbuf,size1:u64)
  c_1_1:u64 = const() {"value":48}
  length1:u64 = int.add.checked(size1,c_1_1)
  c_2_1:u64 = const() {"value":3}
  c_3_1:u64 = const() {"value":2}
  valid1:bool = call(r1,n1,a1,b1,q1,c_2_1,c_3_1,length1) {"function":"envelope_header"}
  extent1:usize = int.cast(size1) {"mode":"wrap"}
  c_4_1:usize = const() {"value":112}
  stop1:usize = int.add.checked(extent1,c_4_1)
  raw1:readbuf = borrow.read(r1)
  start1:usize = const() {"value":112}
  plain1:bool = call(raw1,start1,stop1) {"function":"plain"}
  _ = loan.end(raw1)
  ok1:bool = bool.and(valid1,plain1)
  branch ok1 write(r1,t1,extent1) reject()
block write(r2:mutbuf,t2:mutbuf,size2:usize)
  c_1_2:usize = const() {"value":0}
  c_2_2:u64 = const() {"value":8224199789121577595}
  _ = buffer.store.u64.le(t2,c_1_2,c_2_2)
  c_3_2:usize = const() {"value":8}
  c_4_2:u64 = const() {"value":3180215846176781157}
  _ = buffer.store.u64.le(t2,c_3_2,c_4_2)
  c_5_2:usize = const() {"value":16}
  c_6_2:u64 = const() {"value":9634068629385762}
  _ = buffer.store.u64.le(t2,c_5_2,c_6_2)
  raw_r2:readbuf = borrow.read(r2)
  c_7_2:usize = const() {"value":23}
  c_8_2:usize = const() {"value":112}
  _ = buffer.copy_range(t2,raw_r2,c_7_2,c_8_2,size2)
  _ = loan.end(raw_r2)
  next2:usize = int.add.checked(size2,c_7_2)
  c_9_2:u64 = const() {"value":32034}
  _ = buffer.store.u64.le(t2,next2,c_9_2)
  c_10_2:usize = const() {"value":2}
  length2:usize = int.add.checked(next2,c_10_2)
  ret(length2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn advanced_type(p:readbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf,k:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64,t:mutbuf,d:mutbuf,k:u64)
  c_1_:u64 = const() {"value":2}
  first:bool = compare.eq(k,c_1_)
  branch first param(p,r,n,a,b,q,t,k) other(r,n,a,b,q,t,d,k)
block param(p1:readbuf,r1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,t1:mutbuf,k1:u64)
  length1:usize = call(p1,r1,n1,t1,k1,a1,b1,q1) {"function":"service"}
  ret(length1)
block other(r2:mutbuf,n2:u32,a2:u64,b2:u64,q2:u64,t2:mutbuf,d2:mutbuf,k2:u64)
  c_1_2:u64 = const() {"value":3}
  ref2:bool = compare.eq(k2,c_1_2)
  branch ref2 ref(r2,n2,a2,b2,q2,t2) task(r2,n2,a2,b2,q2,t2,d2)
block ref(r3:mutbuf,n3:u32,a3:u64,b3:u64,q3:u64,t3:mutbuf)
  length3:usize = call(r3,n3,a3,b3,q3,t3) {"function":"literal"}
  ret(length3)
block task(r4:mutbuf,n4:u32,a4:u64,b4:u64,q4:u64,t4:mutbuf,d4:mutbuf)
  length4:usize = call(r4,n4,a4,b4,q4,t4,d4) {"function":"restore"}
  ret(length4)
end
fn extra(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,k:u64,a:u64,b:u64,q:u64,h:u64,n:u32) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,d:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,k:u64,a:u64,b:u64,q:u64,h:u64,n:u32)
  c_1_:u64 = const() {"value":10}
  is_helper:bool = compare.eq(k,c_1_)
  branch is_helper helper(p,o,t,s,f,r,w,i,a,b,q,h,n) type(p,o,t,s,d,f,r,i,k,a,b,q,h,n)
block helper(p1:readbuf,o1:mutbuf,t1:mutbuf,s1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,b1:u64,q1:u64,h1:u64,n1:u32)
  j1:usize = call(p1,o1,t1,s1,f1,r1,w1,i1,a1,b1,q1,h1,n1) {"function":"helper"}
  ret(j1)
block type(p2:readbuf,o2:mutbuf,t2:mutbuf,s2:mutbuf,d2:mutbuf,f2:mutbuf,r2:mutbuf,i2:usize,k2:u64,a2:u64,b2:u64,q2:u64,h2:u64,n2:u32)
  c_1_2:u64 = const() {"value":8}
  lit2:bool = compare.eq(k2,c_1_2)
  c_2_2:u64 = const() {"value":3}
  c_3_2:u64 = const() {"value":5}
  other2:u64 = select(lit2,c_2_2,c_3_2)
  c_4_2:u64 = const() {"value":7}
  ref2:bool = compare.eq(k2,c_4_2)
  c_5_2:u64 = const() {"value":2}
  kind2:u64 = select(ref2,c_5_2,other2)
  size2:usize = call(p2,r2,n2,a2,b2,q2,t2,d2,kind2) {"function":"advanced_type"}
  j2:usize = call(o2,i2,t2,size2) {"function":"append"}
  c_6_2:usize = const() {"value":0}
  good2:bool = compare.gt(size2,c_6_2)
  room2:bool = compare.gt(j2,i2)
  ok2:bool = bool.and(good2,room2)
  branch ok2 types(o2,t2,s2,d2,f2,r2,j2,kind2,a2,b2,q2,h2,size2) reject()
block types(o3:mutbuf,t3:mutbuf,s3:mutbuf,d3:mutbuf,f3:mutbuf,r3:mutbuf,i3:usize,k3:u64,a3:u64,b3:u64,q3:u64,h3:u64,size3:usize)
  c_1_3:bool = const() {"value":true}
  n3:u32 = call(t3,d3,s3,size3,c_1_3) {"function":"invoke"}
  extent3:usize = int.cast(n3) {"mode":"wrap"}
  j3:usize = call(o3,i3,d3,extent3) {"function":"append"}
  bytes3:usize = call(d3,n3,s3,t3,q3,k3) {"function":"response"}
  c_2_3:usize = const() {"value":64}
  ok3:bool = compare.ge(bytes3,c_2_3)
  room3:bool = compare.gt(j3,i3)
  valid3:bool = bool.and(ok3,room3)
  branch valid3 reply(o3,t3,f3,r3,j3,a3,b3,q3,h3,bytes3) reject()
block reply(o4:mutbuf,t4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,a4:u64,b4:u64,q4:u64,h4:u64,size4:usize)
  c_1_4:usize = const() {"value":0}
  c_2_4:u64 = const() {"value":3544423394290256200}
  _ = buffer.store.u64.le(t4,c_1_4,c_2_4)
  c_3_4:usize = const() {"value":40}
  c_4_4:u64 = const() {"value":0}
  _ = buffer.store.u64.le(t4,c_3_4,c_4_4)
  j4:usize = call(o4,t4,r4,f4,i4,a4,b4,q4,h4,size4) {"function":"acknowledge"}
  ret(j4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
fn acknowledge(o:mutbuf,t:mutbuf,r:mutbuf,f:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,size:usize) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,r:mutbuf,f:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,size:usize)
  j:usize = call(o,i,t,size) {"function":"append"}
  n:u32 = call(t,size,r,f) {"function":"advance_ack"}
  c_1_:u64 = const() {"value":3544407953882827080}
  c_2_:u64 = const() {"value":0}
  ok:bool = call(r,n,c_1_,c_2_,c_2_,h,a,b,q,c_2_) {"function":"matches"}
  width_after:usize = const() {"value":64}
  after:usize = call(o,j,r,width_after) {"function":"append"}
  c_3_:usize = const() {"value":0}
  result:usize = select(ok,after,c_3_)
  ret(result)
end
fn advance_ack(t:mutbuf,n:usize,r:mutbuf,f:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(t:mutbuf,n:usize,r:mutbuf,f:mutbuf)
  owned:buffer,ok:bool = buffer.try_new(n)
  branch ok run(t,n,r,f,owned) reject(owned)
block run(stage:mutbuf,count:usize,out:mutbuf,work:mutbuf,owner:buffer)
  data:readbuf = borrow.read(stage)
  copy:mutbuf = borrow.mut(owner)
  _ = buffer.copy(copy,data,count)
  _ = loan.end(copy)
  _ = loan.end(data)
  input:readbuf = borrow.read(owner)
  result:u32 = call(input,out,work) {"function":"j0"}
  _ = loan.end(input)
  _ = owner.drop(owner)
  ret(result)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
