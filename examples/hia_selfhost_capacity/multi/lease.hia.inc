fn helper(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,n:u32) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,t:mutbuf,s:mutbuf,f:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,b:u64,q:u64,h:u64,n:u32)
  size:usize = call(p,t,s,r,n,a,b,q) {"function":"helper_wire"}
  c_1_:usize = const() {"value":780000}
  count:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780008}
  helpers:u64 = buffer.load.u64.le(t,c_2_)
  c_3_:u64 = const() {"value":1}
  current:u64 = int.add.checked(count,c_3_)
  view_nbytes:readbuf = borrow.read(f)
  nbytes:u32 = call(view_nbytes,r,w) {"function":"b0"}
  _ = loan.end(view_nbytes)
  c_4_:u64 = const() {"value":3544423428800989512}
  c_5_:u64 = const() {"value":3}
  c_6_:u64 = const() {"value":0}
  c_7_:u64 = const() {"value":20}
  lease:bool = call(r,nbytes,c_4_,c_5_,c_6_,c_7_,current,c_6_,count,helpers) {"function":"matches"}
  width_j:usize = const() {"value":64}
  j:usize = call(o,i,r,width_j) {"function":"append"}
  after:usize = call(o,j,t,size) {"function":"append"}
  c_8_:usize = const() {"value":0}
  formed:bool = compare.gt(size,c_8_)
  room:bool = compare.gt(after,i)
  ok_tmp0_:bool = bool.and(lease,formed)
  ok:bool = bool.and(ok_tmp0_,room)
  branch ok allocate(o,t,f,r,w,after,a,b,q,h,size) reject()
block allocate(o1:mutbuf,t1:mutbuf,f1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,b1:u64,q1:u64,h1:u64,size1:usize)
  out_size1:usize = const() {"value":4194304}
  output1:buffer,first1:bool = buffer.try_new(out_size1)
  allocation1:usize = const() {"value":2097152}
  work1:buffer,second1:bool = buffer.try_new(allocation1)
  ok1:bool = bool.and(first1,second1)
  branch ok1 generate(o1,t1,f1,r1,w1,i1,a1,b1,q1,h1,size1,output1,work1) drop(output1,work1)
block drop(output2:buffer,work2:buffer)
  _ = owner.drop(output2)
  _ = owner.drop(work2)
  jump reject()
block generate(o3:mutbuf,t3:mutbuf,f3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,a3:u64,b3:u64,q3:u64,h3:u64,size3:usize,output3:buffer,work3:buffer)
  reply3:mutbuf = borrow.mut(output3)
  local3:mutbuf = borrow.mut(work3)
  j3:usize = call(o3,t3,r3,w3,i3,a3,size3,reply3,local3) {"function":"generate"}
  _ = loan.end(local3)
  _ = loan.end(reply3)
  _ = owner.drop(work3)
  _ = owner.drop(output3)
  valid3:bool = compare.gt(j3,i3)
  branch valid3 ack(o3,t3,f3,r3,j3,a3,b3,q3,h3) reject()
block ack(o4:mutbuf,t4:mutbuf,f4:mutbuf,r4:mutbuf,i4:usize,a4:u64,b4:u64,q4:u64,h4:u64)
  c_1_4:usize = const() {"value":780096}
  serial4:u64 = buffer.load.u64.le(t4,c_1_4)
  c_2_4:u64 = const() {"value":1}
  name4:u64 = int.add.checked(a4,c_2_4)
  j4:usize = call(o4,t4,f4,r4,i4,serial4,b4,q4,h4,name4) {"function":"helper_ack"}
  ret(j4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
fn submit(t:mutbuf,n:usize,r:mutbuf,f:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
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
  result:u32 = call(input,out,work) {"function":"z0"}
  _ = loan.end(input)
  _ = owner.drop(owner)
  ret(result)
block reject(empty:buffer)
  _ = owner.drop(empty)
  fail:u32 = const() {"value":4294967295}
  ret(fail)
end
fn generate(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,size:usize,reply:mutbuf,local:mutbuf) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,r:mutbuf,w:mutbuf,i:usize,a:u64,size:usize,reply:mutbuf,local:mutbuf)
  n:u32 = call(t,size,reply,local) {"function":"submit"}
  width:usize = int.cast(n) {"mode":"wrap"}
  c_1_:usize = const() {"value":100}
  full:bool = compare.ge(width,c_1_)
  c_2_:usize = const() {"value":131072}
  bounded:bool = compare.le(width,c_2_)
  ok:bool = bool.and(full,bounded)
  branch ok header(o,t,r,w,i,a,width,reply,local) reject()
block header(o1:mutbuf,t1:mutbuf,r1:mutbuf,w1:mutbuf,i1:usize,a1:u64,width1:usize,reply1:mutbuf,local1:mutbuf)
  c_1_1:usize = const() {"value":16}
  serial1:u64 = buffer.load.u64.le(reply1,c_1_1)
  c_2_1:u64 = const() {"value":1}
  name1:u64 = int.add.checked(a1,c_2_1)
  c_3_1:usize = const() {"value":64}
  payload1:usize = int.sub.checked(width1,c_3_1)
  bytes1:u64 = int.cast(payload1) {"mode":"wrap"}
  size_valid1:u32 = const() {"value":64}
  c_4_1:u64 = const() {"value":3544421178322012488}
  c_5_1:u64 = const() {"value":0}
  valid1:bool = call(reply1,size_valid1,c_4_1,c_5_1,serial1,name1,bytes1,c_5_1,c_5_1,c_5_1) {"function":"matches"}
  c_6_1:usize = const() {"value":780096}
  _ = buffer.store.u64.le(t1,c_6_1,serial1)
  named1:bool = call(t1,reply1,name1,width1) {"function":"name_bound"}
  fresh1:bool = compare.ge(serial1,name1)
  c_7_1:u64 = const() {"value":8192}
  max1:bool = compare.le(serial1,c_7_1)
  ok_tmp0_1:bool = bool.and(valid1,named1)
  ok_tmp1_1:bool = bool.and(ok_tmp0_1,fresh1)
  ok1:bool = bool.and(ok_tmp1_1,max1)
  branch ok1 lease(o1,t1,r1,w1,i1,width1,reply1,local1) reject()
block lease(o2:mutbuf,t2:mutbuf,r2:mutbuf,w2:mutbuf,i2:usize,width2:usize,reply2:mutbuf,local2:mutbuf)
  j2:usize = call(o2,i2,reply2,width2) {"function":"append"}
  c_1_2:usize = const() {"value":780000}
  count2:u64 = buffer.load.u64.le(t2,c_1_2)
  c_2_2:usize = const() {"value":780008}
  helpers2:u64 = buffer.load.u64.le(t2,c_2_2)
  c_3_2:u64 = const() {"value":1}
  current2:u64 = int.add.checked(count2,c_3_2)
  view_n2:readbuf = borrow.read(local2)
  n2:u32 = call(view_n2,r2,w2) {"function":"b0"}
  _ = loan.end(view_n2)
  c_4_2:u64 = const() {"value":3544423428800989512}
  c_5_2:u64 = const() {"value":7}
  c_6_2:u64 = const() {"value":0}
  c_7_2:u64 = const() {"value":22}
  valid2:bool = call(r2,n2,c_4_2,c_5_2,c_6_2,c_7_2,current2,c_6_2,count2,helpers2) {"function":"matches"}
  width_after2:usize = const() {"value":64}
  after2:usize = call(o2,j2,r2,width_after2) {"function":"append"}
  room2:bool = compare.gt(after2,i2)
  ok2:bool = bool.and(valid2,room2)
  branch ok2 transfer(o2,t2,r2,w2,after2,width2,reply2,current2,count2,helpers2) reject()
block transfer(o3:mutbuf,t3:mutbuf,r3:mutbuf,w3:mutbuf,i3:usize,width3:usize,reply3:mutbuf,current3:u64,count3:u64,helpers3:u64)
  length3:u64 = int.cast(width3) {"mode":"wrap"}
  c_1_3:usize = const() {"value":0}
  c_2_3:u64 = const() {"value":3544412433684711752}
  _ = buffer.store.u64.le(t3,c_1_3,c_2_3)
  c_3_3:usize = const() {"value":8}
  _ = buffer.store.u64.le(t3,c_3_3,current3)
  c_4_3:usize = const() {"value":16}
  _ = buffer.store.u64.le(t3,c_4_3,length3)
  c_5_3:usize = const() {"value":24}
  c_6_3:u64 = const() {"value":4194304}
  _ = buffer.store.u64.le(t3,c_5_3,c_6_3)
  raw_reply3:readbuf = borrow.read(reply3)
  c_7_3:usize = const() {"value":32}
  c_8_3:usize = const() {"value":64}
  _ = buffer.copy_range(t3,raw_reply3,c_7_3,c_1_3,c_8_3)
  _ = loan.end(raw_reply3)
  width_j3:usize = const() {"value":96}
  j3:usize = call(o3,i3,t3,width_j3) {"function":"append"}
  size3:usize = const() {"value":96}
  c_9_3:bool = const() {"value":false}
  n3:u32 = call(t3,size3,r3,w3,c_9_3) {"function":"send"}
  c_10_3:u64 = const() {"value":9223372036854776832}
  handle3:u64 = int.add.checked(helpers3,c_10_3)
  c_11_3:u64 = const() {"value":1}
  next3:u64 = int.add.checked(helpers3,c_11_3)
  c_12_3:u64 = const() {"value":3544423428800989512}
  c_13_3:u64 = const() {"value":5}
  c_14_3:u64 = const() {"value":0}
  c_15_3:u64 = const() {"value":21}
  ok3:bool = call(r3,n3,c_12_3,c_13_3,c_14_3,c_15_3,current3,handle3,count3,next3) {"function":"matches"}
  width_after3:usize = const() {"value":64}
  after3:usize = call(o3,j3,r3,width_after3) {"function":"append"}
  branch ok3 bind(o3,t3,r3,w3,after3,current3,handle3,count3,next3) reject()
block bind(o4:mutbuf,t4:mutbuf,r4:mutbuf,w4:mutbuf,i4:usize,current4:u64,handle4:u64,count4:u64,next4:u64)
  c_1_4:u64 = const() {"value":2}
  c_2_4:u64 = const() {"value":10}
  j4:usize = call(o4,t4,r4,w4,i4,current4,c_1_4,handle4,c_2_4,count4,next4) {"function":"bind"}
  ret(j4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
fn name_bound(t:mutbuf,r:mutbuf,name:u64,width:usize) -> (bool) effects(read,write,trap) entry(start)
block start(t:mutbuf,r:mutbuf,name:u64,width:usize)
  c_1_:usize = const() {"value":64}
  head_0:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:u64 = const() {"value":8243118303831663227}
  token_0:bool = compare.eq(head_0,c_2_)
  c_3_:usize = const() {"value":72}
  head_8:u64 = buffer.load.u64.le(r,c_3_)
  c_4_:u64 = const() {"value":7308604895944981026}
  token_8:bool = compare.eq(head_8,c_4_)
  c_5_:usize = const() {"value":80}
  head_16:u64 = buffer.load.u64.le(r,c_5_)
  c_6_:u64 = const() {"value":8389758821054167586}
  token_16:bool = compare.eq(head_16,c_6_)
  c_7_:usize = const() {"value":88}
  head_24:u64 = buffer.load.u64.le(r,c_7_)
  c_8_:u64 = const() {"value":281474976710655}
  tail:u64 = bit.and(head_24,c_8_)
  c_9_:u64 = const() {"value":104919095734885}
  token_24:bool = compare.eq(tail,c_9_)
  first:usize = const() {"value":0}
  end:usize = call(t,first,name) {"function":"decimal"}
  c_10_:usize = const() {"value":94}
  limit:usize = int.add.checked(end,c_10_)
  quote:u8 = buffer.load(r,limit)
  c_11_:usize = const() {"value":1}
  last:usize = int.sub.checked(width,c_11_)
  close:u8 = buffer.load(r,last)
  c_12_:u8 = const() {"value":34}
  name_end:bool = compare.eq(quote,c_12_)
  c_13_:u8 = const() {"value":125}
  object_end:bool = compare.eq(close,c_13_)
  valid_tmp0_:bool = bool.and(token_0,token_8)
  valid_tmp1_:bool = bool.and(valid_tmp0_,token_16)
  valid_tmp2_:bool = bool.and(valid_tmp1_,token_24)
  valid_tmp3_:bool = bool.and(valid_tmp2_,name_end)
  valid:bool = bool.and(valid_tmp3_,object_end)
  branch valid loop(t,r,first,end) reject()
block loop(t1:mutbuf,r1:mutbuf,i1:usize,end1:usize)
  done1:bool = compare.eq(i1,end1)
  branch done1 valid() value(t1,r1,i1,end1)
block value(t2:mutbuf,r2:mutbuf,i2:usize,end2:usize)
  digit2:u8 = buffer.load(t2,i2)
  c_1_2:usize = const() {"value":94}
  at2:usize = int.add.checked(i2,c_1_2)
  actual2:u8 = buffer.load(r2,at2)
  c_2_2:usize = const() {"value":1}
  next2:usize = int.add.checked(i2,c_2_2)
  same2:bool = compare.eq(digit2,actual2)
  branch same2 loop(t2,r2,next2,end2) reject()
block valid()
  c_1_3:bool = const() {"value":true}
  ret(c_1_3)
block reject()
  invalid4:bool = const() {"value":false}
  ret(invalid4)
end
fn helper_ack(o:mutbuf,t:mutbuf,f:mutbuf,r:mutbuf,i:usize,serial:u64,b:u64,q:u64,h:u64,name:u64) -> (usize) effects(alloc,read,write,trap) entry(start)
block start(o:mutbuf,t:mutbuf,f:mutbuf,r:mutbuf,i:usize,serial:u64,b:u64,q:u64,h:u64,name:u64)
  c_1_:usize = const() {"value":780008}
  count:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780040}
  task:u64 = buffer.load.u64.le(t,c_2_)
  c_3_:usize = const() {"value":780072}
  op:u64 = buffer.load.u64.le(t,c_3_)
  c_4_:u64 = const() {"value":32}
  delta:u64 = int.mul.checked(count,c_4_)
  c_5_:u64 = const() {"value":781000}
  offset:u64 = int.add.checked(delta,c_5_)
  slot:usize = int.cast(offset) {"mode":"wrap"}
  c_6_:usize = const() {"value":0}
  field_task:usize = int.add.checked(slot,c_6_)
  _ = buffer.store.u64.le(t,field_task,task)
  c_7_:usize = const() {"value":8}
  field_op:usize = int.add.checked(slot,c_7_)
  _ = buffer.store.u64.le(t,field_op,op)
  c_8_:usize = const() {"value":16}
  field_name:usize = int.add.checked(slot,c_8_)
  _ = buffer.store.u64.le(t,field_name,name)
  c_9_:usize = const() {"value":24}
  field_q:usize = int.add.checked(slot,c_9_)
  _ = buffer.store.u64.le(t,field_q,q)
  c_10_:u64 = const() {"value":1}
  next:u64 = int.add.checked(count,c_10_)
  _ = buffer.store.u64.le(t,c_1_,next)
  c_11_:u64 = const() {"value":3544423394290256200}
  _ = buffer.store.u64.le(t,c_6_,c_11_)
  _ = buffer.store.u64.le(t,c_7_,q)
  c_12_:u64 = const() {"value":6}
  _ = buffer.store.u64.le(t,c_8_,c_12_)
  c_13_:u64 = const() {"value":0}
  _ = buffer.store.u64.le(t,c_9_,c_13_)
  c_14_:usize = const() {"value":32}
  _ = buffer.store.u64.le(t,c_14_,c_13_)
  c_15_:usize = const() {"value":40}
  _ = buffer.store.u64.le(t,c_15_,serial)
  c_16_:usize = const() {"value":48}
  _ = buffer.store.u64.le(t,c_16_,c_13_)
  c_17_:usize = const() {"value":56}
  _ = buffer.store.u64.le(t,c_17_,c_13_)
  c_18_:usize = const() {"value":64}
  c_19_:u64 = const() {"value":7958535042260087400}
  _ = buffer.store.u64.le(t,c_18_,c_19_)
  c_20_:usize = const() {"value":72}
  c_21_:u64 = const() {"value":6253665}
  _ = buffer.store.u64.le(t,c_20_,c_21_)
  start:usize = const() {"value":75}
  length:usize = call(t,start,name) {"function":"decimal"}
  bytes:usize = int.sub.checked(length,c_18_)
  size:u64 = int.cast(bytes) {"mode":"wrap"}
  _ = buffer.store.u64.le(t,c_16_,size)
  j:usize = call(o,t,r,f,i,serial,b,q,h,length) {"function":"acknowledge"}
  ret(j)
end
