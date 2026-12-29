fn operation(r:mutbuf,t:mutbuf,size:u64) -> (bool) effects(read,write,trap) entry(start)
block start(r:mutbuf,t:mutbuf,size:u64)
  c_1_:usize = const() {"value":144}
  word:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:u64 = const() {"value":1099511627775}
  bytes_start:u64 = bit.and(word,c_2_)
  c_3_:u64 = const() {"value":500135195763}
  word_start:bool = compare.eq(bytes_start,c_3_)
  c_4_:u64 = const() {"value":5}
  length_start:bool = compare.eq(size,c_4_)
  is_start:bool = bool.and(word_start,length_start)
  c_5_:u64 = const() {"value":0}
  op_start:u64 = select(is_start,c_5_,c_4_)
  c_6_:u64 = const() {"value":4294967295}
  bytes_poll:u64 = bit.and(word,c_6_)
  c_7_:u64 = const() {"value":1819045744}
  word_poll:bool = compare.eq(bytes_poll,c_7_)
  c_8_:u64 = const() {"value":4}
  length_poll:bool = compare.eq(size,c_8_)
  is_poll:bool = bool.and(word_poll,length_poll)
  c_9_:u64 = const() {"value":1}
  op_poll:u64 = select(is_poll,c_9_,op_start)
  c_10_:u64 = const() {"value":281474976710655}
  bytes_cancel:u64 = bit.and(word,c_10_)
  c_11_:u64 = const() {"value":119182715674979}
  word_cancel:bool = compare.eq(bytes_cancel,c_11_)
  c_12_:u64 = const() {"value":6}
  length_cancel:bool = compare.eq(size,c_12_)
  is_cancel:bool = bool.and(word_cancel,length_cancel)
  c_13_:u64 = const() {"value":2}
  op_cancel:u64 = select(is_cancel,c_13_,op_poll)
  bytes_join:u64 = bit.and(word,c_6_)
  c_14_:u64 = const() {"value":1852403562}
  word_join:bool = compare.eq(bytes_join,c_14_)
  length_join:bool = compare.eq(size,c_8_)
  is_join:bool = bool.and(word_join,length_join)
  c_15_:u64 = const() {"value":3}
  op_join:u64 = select(is_join,c_15_,op_cancel)
  bytes_close:u64 = bit.and(word,c_2_)
  c_16_:u64 = const() {"value":435728378979}
  word_close:bool = compare.eq(bytes_close,c_16_)
  length_close:bool = compare.eq(size,c_4_)
  is_close:bool = bool.and(word_close,length_close)
  op_close:u64 = select(is_close,c_8_,op_join)
  c_17_:usize = const() {"value":780072}
  _ = buffer.store.u64.le(t,c_17_,op_close)
  known:bool = compare.lt(op_close,c_4_)
  ret(known)
end
fn helper_header(r:mutbuf,t:mutbuf,n:u32,a:u64,b:u64,q:u64) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,t:mutbuf,n:u32,a:u64,b:u64,q:u64)
  c_1_:usize = const() {"value":136}
  size:u64 = buffer.load.u64.le(r,c_1_)
  c_2_:u64 = const() {"value":4}
  first:bool = compare.ge(size,c_2_)
  c_3_:u64 = const() {"value":6}
  last:bool = compare.le(size,c_3_)
  c_4_:usize = const() {"value":780008}
  helpers:u64 = buffer.load.u64.le(t,c_4_)
  c_5_:u64 = const() {"value":64}
  available:bool = compare.lt(helpers,c_5_)
  c_6_:u64 = const() {"value":8192}
  serial:bool = compare.lt(a,c_6_)
  valid_tmp0_:bool = bool.and(first,last)
  valid_tmp1_:bool = bool.and(valid_tmp0_,available)
  valid:bool = bool.and(valid_tmp1_,serial)
  branch valid check(r,t,n,a,b,q,size) reject()
block check(r1:mutbuf,t1:mutbuf,n1:u32,a1:u64,b1:u64,q1:u64,size1:u64)
  c_1_1:u64 = const() {"value":128}
  payload1:u64 = int.add.checked(size1,c_1_1)
  c_2_1:u64 = const() {"value":6}
  c_3_1:u64 = const() {"value":7}
  shape1:bool = call(r1,n1,a1,b1,q1,c_2_1,c_3_1,payload1) {"function":"envelope_header"}
  c_4_1:usize = const() {"value":780040}
  task1:u64 = buffer.load.u64.le(t1,c_4_1)
  c_5_1:usize = const() {"value":780064}
  step1:u64 = buffer.load.u64.le(t1,c_5_1)
  operation1:bool = call(r1,t1,size1) {"function":"operation"}
  c_6_1:usize = const() {"value":96}
  field_01:u64 = buffer.load.u64.le(r1,c_6_1)
  c_7_1:u64 = const() {"value":2}
  value_01:bool = compare.eq(field_01,c_7_1)
  c_8_1:usize = const() {"value":104}
  field_11:u64 = buffer.load.u64.le(r1,c_8_1)
  value_11:bool = compare.eq(field_11,task1)
  c_9_1:usize = const() {"value":112}
  field_21:u64 = buffer.load.u64.le(r1,c_9_1)
  value_21:bool = compare.eq(field_21,c_7_1)
  c_10_1:usize = const() {"value":120}
  field_31:u64 = buffer.load.u64.le(r1,c_10_1)
  value_31:bool = compare.eq(field_31,step1)
  c_11_1:usize = const() {"value":128}
  field_41:u64 = buffer.load.u64.le(r1,c_11_1)
  c_12_1:u64 = const() {"value":1}
  value_41:bool = compare.eq(field_41,c_12_1)
  count1:usize = int.cast(size1) {"mode":"wrap"}
  c_13_1:usize = const() {"value":144}
  index_01:usize = int.add.checked(count1,c_13_1)
  token_01:u64 = buffer.load.u64.le(r1,index_01)
  match_01:bool = compare.eq(token_01,c_7_1)
  c_14_1:usize = const() {"value":152}
  index_11:usize = int.add.checked(count1,c_14_1)
  token_11:u64 = buffer.load.u64.le(r1,index_11)
  match_11:bool = compare.eq(token_11,a1)
  c_15_1:usize = const() {"value":160}
  index_21:usize = int.add.checked(count1,c_15_1)
  token_21:u64 = buffer.load.u64.le(r1,index_21)
  c_16_1:u64 = const() {"value":0}
  match_21:bool = compare.eq(token_21,c_16_1)
  c_17_1:usize = const() {"value":168}
  index_31:usize = int.add.checked(count1,c_17_1)
  token_31:u64 = buffer.load.u64.le(r1,index_31)
  c_18_1:usize = const() {"value":176}
  index_41:usize = int.add.checked(count1,c_18_1)
  token_41:u64 = buffer.load.u64.le(r1,index_41)
  match_41:bool = compare.eq(token_41,c_16_1)
  c_19_1:usize = const() {"value":184}
  index_51:usize = int.add.checked(count1,c_19_1)
  token_51:u64 = buffer.load.u64.le(r1,index_51)
  c_20_1:usize = const() {"value":780080}
  _ = buffer.store.u64.le(t1,c_20_1,token_31)
  c_21_1:usize = const() {"value":780088}
  _ = buffer.store.u64.le(t1,c_21_1,token_51)
  valid_tmp0_1:bool = bool.and(shape1,operation1)
  valid_tmp1_1:bool = bool.and(valid_tmp0_1,value_01)
  valid_tmp2_1:bool = bool.and(valid_tmp1_1,value_11)
  valid_tmp3_1:bool = bool.and(valid_tmp2_1,value_21)
  valid_tmp4_1:bool = bool.and(valid_tmp3_1,value_31)
  valid_tmp5_1:bool = bool.and(valid_tmp4_1,value_41)
  valid_tmp6_1:bool = bool.and(valid_tmp5_1,match_01)
  valid_tmp7_1:bool = bool.and(valid_tmp6_1,match_11)
  valid_tmp8_1:bool = bool.and(valid_tmp7_1,match_21)
  valid1:bool = bool.and(valid_tmp8_1,match_41)
  c_22_1:usize = const() {"value":0}
  ok1:usize = select(valid1,count1,c_22_1)
  ret(ok1)
block reject()
  invalid2:usize = const() {"value":0}
  ret(invalid2)
end
fn effects(p:readbuf,t:mutbuf,i:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,t:mutbuf,i:usize,id:u64)
  at:usize = int.cast(id) {"mode":"wrap"}
  c_1_:u64 = const() {"value":5}
  length:u64 = call(p,at,c_1_) {"function":"lookup"}
  c_2_:u64 = const() {"value":4096}
  small:bool = compare.le(length,c_2_)
  c_3_:u64 = const() {"value":8}
  list:bool = compare.ge(length,c_3_)
  ok:bool = bool.and(small,list)
  branch ok measure(p,t,i,at,length) reject()
block measure(p1:readbuf,t1:mutbuf,i1:usize,at1:usize,length1:u64)
  size1:usize = int.cast(length1) {"mode":"wrap"}
  c_1_1:usize = const() {"value":16}
  total1:usize = int.add.checked(size1,c_1_1)
  capacity1:usize = buffer.len(p1)
  stop1:usize = int.add.checked(at1,total1)
  ok1:bool = compare.le(stop1,capacity1)
  branch ok1 write(p1,t1,i1,at1,total1) reject()
block write(p2:readbuf,t2:mutbuf,i2:usize,at2:usize,size2:usize)
  _ = buffer.copy_range(t2,p2,i2,at2,size2)
  end2:usize = int.add.checked(i2,size2)
  ret(end2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn helper_wire(p:readbuf,t:mutbuf,s:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,t:mutbuf,s:mutbuf,r:mutbuf,n:u32,a:u64,b:u64,q:u64)
  size:usize = call(r,t,n,a,b,q) {"function":"helper_header"}
  c_1_:usize = const() {"value":0}
  ok:bool = compare.gt(size,c_1_)
  branch ok write(p,t,s,r,size,a) reject()
block write(p1:readbuf,t1:mutbuf,s1:mutbuf,r1:mutbuf,size1:usize,a1:u64)
  zero1:usize = const() {"value":0}
  c_1_1:u64 = const() {"value":11}
  body1:usize = call(t1,zero1,c_1_1) {"function":"array"}
  c_2_1:u64 = const() {"value":2}
  _ = buffer.store.u64.le(t1,body1,c_2_1)
  c_3_1:usize = const() {"value":16}
  begin1:usize = int.add.checked(body1,c_3_1)
  after1:usize = call(t1,begin1,a1) {"function":"decimal"}
  c_4_1:usize = const() {"value":8}
  length1:usize = int.add.checked(body1,c_4_1)
  bytes1:usize = int.sub.checked(after1,begin1)
  digits1:u64 = int.cast(bytes1) {"mode":"wrap"}
  _ = buffer.store.u64.le(t1,length1,digits1)
  c_5_1:u64 = const() {"value":4}
  _ = buffer.store.u64.le(t1,after1,c_5_1)
  name1:usize = int.add.checked(after1,c_4_1)
  width1:u64 = int.cast(size1) {"mode":"wrap"}
  _ = buffer.store.u64.le(t1,name1,width1)
  pos1:usize = int.add.checked(after1,c_3_1)
  raw_r1:readbuf = borrow.read(r1)
  c_6_1:usize = const() {"value":144}
  _ = buffer.copy_range(t1,raw_r1,pos1,c_6_1,size1)
  _ = loan.end(raw_r1)
  start1:usize = int.add.checked(pos1,size1)
  src1:readbuf = borrow.read(s1)
  i1:usize = call(src1,t1,start1) {"function":"task_shape"}
  _ = loan.end(src1)
  ok1:bool = compare.gt(i1,start1)
  branch ok1 poll(p1,t1,i1) reject()
block poll(p2:readbuf,t2:mutbuf,i2:usize)
  c_1_2:usize = const() {"value":780080}
  id2:u64 = buffer.load.u64.le(t2,c_1_2)
  j2:usize = call(p2,t2,i2,id2) {"function":"effects"}
  valid2:bool = compare.gt(j2,i2)
  branch valid2 cancel(p2,t2,j2) reject()
block cancel(p3:readbuf,t3:mutbuf,i3:usize)
  c_1_3:usize = const() {"value":780088}
  id3:u64 = buffer.load.u64.le(t3,c_1_3)
  j3:usize = call(p3,t3,i3,id3) {"function":"effects"}
  valid3:bool = compare.gt(j3,i3)
  c_2_3:usize = const() {"value":131072}
  bounded3:bool = compare.le(j3,c_2_3)
  ok3:bool = bool.and(valid3,bounded3)
  branch ok3 finish(t3,j3) reject()
block finish(t4:mutbuf,i4:usize)
  zero4:usize = const() {"value":0}
  result4:usize = call(t4,zero4,i4) {"function":"seal"}
  ret(result4)
block reject()
  invalid5:usize = const() {"value":0}
  ret(invalid5)
end
