fn primitive(t:mutbuf,i:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(t:mutbuf,i:usize,id:u64)
  c_1_:u64 = const() {"value":1}
  is_bool:bool = compare.eq(id,c_1_)
  c_2_:u64 = const() {"value":1819242338}
  c_3_:u64 = const() {"value":0}
  word_bool:u64 = select(is_bool,c_2_,c_3_)
  c_4_:u64 = const() {"value":4}
  length_bool:u64 = select(is_bool,c_4_,c_3_)
  c_5_:u64 = const() {"value":2}
  is_unit:bool = compare.eq(id,c_5_)
  c_6_:u64 = const() {"value":1953066613}
  word_unit:u64 = select(is_unit,c_6_,word_bool)
  length_unit:u64 = select(is_unit,c_4_,length_bool)
  c_7_:u64 = const() {"value":3}
  is_i8:bool = compare.eq(id,c_7_)
  c_8_:u64 = const() {"value":14441}
  word_i8:u64 = select(is_i8,c_8_,word_unit)
  length_i8:u64 = select(is_i8,c_5_,length_unit)
  is_i16:bool = compare.eq(id,c_4_)
  c_9_:u64 = const() {"value":3551593}
  word_i16:u64 = select(is_i16,c_9_,word_i8)
  length_i16:u64 = select(is_i16,c_7_,length_i8)
  c_10_:u64 = const() {"value":5}
  is_i32:bool = compare.eq(id,c_10_)
  c_11_:u64 = const() {"value":3289961}
  word_i32:u64 = select(is_i32,c_11_,word_i16)
  length_i32:u64 = select(is_i32,c_7_,length_i16)
  c_12_:u64 = const() {"value":6}
  is_i64:bool = compare.eq(id,c_12_)
  c_13_:u64 = const() {"value":3421801}
  word_i64:u64 = select(is_i64,c_13_,word_i32)
  length_i64:u64 = select(is_i64,c_7_,length_i32)
  c_14_:u64 = const() {"value":7}
  is_u8:bool = compare.eq(id,c_14_)
  c_15_:u64 = const() {"value":14453}
  word_u8:u64 = select(is_u8,c_15_,word_i64)
  length_u8:u64 = select(is_u8,c_5_,length_i64)
  c_16_:u64 = const() {"value":8}
  is_u16:bool = compare.eq(id,c_16_)
  c_17_:u64 = const() {"value":3551605}
  word_u16:u64 = select(is_u16,c_17_,word_u8)
  length_u16:u64 = select(is_u16,c_7_,length_u8)
  c_18_:u64 = const() {"value":9}
  is_u32:bool = compare.eq(id,c_18_)
  c_19_:u64 = const() {"value":3289973}
  word_u32:u64 = select(is_u32,c_19_,word_u16)
  length_u32:u64 = select(is_u32,c_7_,length_u16)
  c_20_:u64 = const() {"value":10}
  is_u64:bool = compare.eq(id,c_20_)
  c_21_:u64 = const() {"value":3421813}
  word_u64:u64 = select(is_u64,c_21_,word_u32)
  length_u64:u64 = select(is_u64,c_7_,length_u32)
  c_22_:u64 = const() {"value":11}
  is_isize:bool = compare.eq(id,c_22_)
  c_23_:u64 = const() {"value":435845428073}
  word_isize:u64 = select(is_isize,c_23_,word_u64)
  length_isize:u64 = select(is_isize,c_10_,length_u64)
  c_24_:u64 = const() {"value":12}
  is_usize:bool = compare.eq(id,c_24_)
  c_25_:u64 = const() {"value":435845428085}
  word_usize:u64 = select(is_usize,c_25_,word_isize)
  length_usize:u64 = select(is_usize,c_10_,length_isize)
  c_26_:u64 = const() {"value":13}
  is_buffer:bool = compare.eq(id,c_26_)
  c_27_:u64 = const() {"value":125779835254114}
  word_buffer:u64 = select(is_buffer,c_27_,word_usize)
  length_buffer:u64 = select(is_buffer,c_12_,length_usize)
  c_28_:u64 = const() {"value":14}
  is_readbuf:bool = compare.eq(id,c_28_)
  c_29_:u64 = const() {"value":28839513075836274}
  word_readbuf:u64 = select(is_readbuf,c_29_,word_buffer)
  length_readbuf:u64 = select(is_readbuf,c_14_,length_buffer)
  c_30_:u64 = const() {"value":15}
  is_mutbuf:bool = compare.eq(id,c_30_)
  c_31_:u64 = const() {"value":112654349006189}
  word_mutbuf:u64 = select(is_mutbuf,c_31_,word_readbuf)
  length_mutbuf:u64 = select(is_mutbuf,c_12_,length_readbuf)
  c_32_:u64 = const() {"value":16}
  is_chain:bool = compare.eq(id,c_32_)
  c_33_:u64 = const() {"value":474214393955}
  word_chain:u64 = select(is_chain,c_33_,word_mutbuf)
  length_chain:u64 = select(is_chain,c_10_,length_mutbuf)
  _ = buffer.store.u64.le(t,i,c_4_)
  c_34_:usize = const() {"value":8}
  addr:usize = int.add.checked(i,c_34_)
  _ = buffer.store.u64.le(t,addr,length_chain)
  c_35_:usize = const() {"value":16}
  start:usize = int.add.checked(i,c_35_)
  _ = buffer.store.u64.le(t,start,word_chain)
  size:usize = int.cast(length_chain) {"mode":"wrap"}
  stop:usize = int.add.checked(start,size)
  valid:bool = compare.gt(length_chain,c_3_)
  c_36_:usize = const() {"value":0}
  next:usize = select(valid,stop,c_36_)
  ret(next)
end
fn layout(src:readbuf,t:mutbuf,i:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,id:u64)
  issued_type:u64 = call(src,id) {"function":"c18"}
  c_1_:u64 = const() {"value":1}
  valid_type:bool = compare.eq(issued_type,c_1_)
  branch valid_type measure(src,t,i,id) reject()
block measure(src1:readbuf,t1:mutbuf,i1:usize,id1:u64)
  slot1:u64 = call(id1) {"function":"c17"}
  c_1_1:u64 = const() {"value":152}
  addr_count1:u64 = int.add.checked(slot1,c_1_1)
  count1:u64 = call(src1,addr_count1) {"function":"c39"}
  c_2_1:u64 = const() {"value":160}
  start1:u64 = int.add.checked(slot1,c_2_1)
  c_3_1:u64 = const() {"value":64}
  fits1:bool = compare.le(count1,c_3_1)
  branch fits1 write(src1,t1,i1,start1,count1) reject()
block write(src2:readbuf,t2:mutbuf,i2:usize,start2:u64,count2:u64)
  j2:usize = call(t2,i2,count2) {"function":"array"}
  jump loop(src2,t2,i2,j2,start2,count2)
block loop(src3:readbuf,t3:mutbuf,i3:usize,j3:usize,at3:u64,count3:u64)
  c_1_3:u64 = const() {"value":0}
  done3:bool = compare.eq(count3,c_1_3)
  branch done3 finish(t3,i3,j3) row(src3,t3,i3,j3,at3,count3)
block row(src4:readbuf,t4:mutbuf,i4:usize,j4:usize,at4:u64,count4:u64)
  id4:u64 = call(src4,at4) {"function":"c39"}
  after4:usize = call(t4,j4,id4) {"function":"primitive"}
  c_1_4:u64 = const() {"value":8}
  next4:u64 = int.add.checked(at4,c_1_4)
  c_2_4:u64 = const() {"value":1}
  rest4:u64 = int.sub.checked(count4,c_2_4)
  ok4:bool = compare.gt(after4,j4)
  branch ok4 loop(src4,t4,i4,after4,next4,rest4) reject()
block finish(t5:mutbuf,i5:usize,j5:usize)
  end5:usize = call(t5,i5,j5) {"function":"seal"}
  ret(end5)
block reject()
  invalid6:usize = const() {"value":0}
  ret(invalid6)
end
fn node_name(src:readbuf,t:mutbuf,i:usize,node:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,node:u64)
  c_1_:u64 = const() {"value":67108864}
  past:bool = compare.ge(node,c_1_)
  c_2_:u64 = const() {"value":100663256}
  fits:bool = compare.le(node,c_2_)
  valid:bool = bool.and(past,fits)
  branch valid measure(src,t,i,node) reject()
block measure(src1:readbuf,t1:mutbuf,i1:usize,node1:u64)
  c_1_1:u64 = const() {"value":0}
  addr_kind1:u64 = int.add.checked(node1,c_1_1)
  kind1:u64 = call(src1,addr_kind1) {"function":"c39"}
  c_2_1:u64 = const() {"value":24}
  addr_offset1:u64 = int.add.checked(node1,c_2_1)
  offset1:u64 = call(src1,addr_offset1) {"function":"c39"}
  c_3_1:u64 = const() {"value":32}
  addr_count1:u64 = int.add.checked(node1,c_3_1)
  count1:u64 = call(src1,addr_count1) {"function":"c39"}
  c_4_1:u64 = const() {"value":4}
  text1:bool = compare.eq(kind1,c_4_1)
  c_5_1:u64 = const() {"value":33554304}
  fits1:bool = compare.le(offset1,c_5_1)
  c_6_1:u64 = const() {"value":128}
  size1:bool = compare.le(count1,c_6_1)
  some1:bool = compare.gt(count1,c_1_1)
  ok_tmp0_1:bool = bool.and(text1,fits1)
  ok_tmp1_1:bool = bool.and(ok_tmp0_1,size1)
  ok1:bool = bool.and(ok_tmp1_1,some1)
  branch ok1 write(src1,t1,i1,offset1,count1) reject()
block write(src2:readbuf,t2:mutbuf,i2:usize,offset2:u64,count2:u64)
  c_1_2:u64 = const() {"value":4}
  _ = buffer.store.u64.le(t2,i2,c_1_2)
  c_2_2:usize = const() {"value":8}
  length2:usize = int.add.checked(i2,c_2_2)
  _ = buffer.store.u64.le(t2,length2,count2)
  c_3_2:u64 = const() {"value":67108864}
  data2:u64 = int.add.checked(offset2,c_3_2)
  pos2:usize = int.cast(data2) {"mode":"wrap"}
  width2:usize = int.cast(count2) {"mode":"wrap"}
  c_4_2:usize = const() {"value":16}
  dst2:usize = int.add.checked(i2,c_4_2)
  _ = buffer.copy_range(t2,src2,dst2,pos2,width2)
  stop2:usize = int.add.checked(pos2,width2)
  safe2:bool = call(src2,pos2,stop2) {"function":"plain"}
  next2:usize = int.add.checked(dst2,width2)
  c_5_2:usize = const() {"value":0}
  after2:usize = select(safe2,next2,c_5_2)
  ret(after2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn variant(src:readbuf,t:mutbuf,i:usize,slot:u64,index:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,slot:u64,index:u64)
  record:u64 = int.add.checked(slot,index)
  c_1_:u64 = const() {"value":0}
  addr_node:u64 = int.add.checked(record,c_1_)
  node:u64 = call(src,addr_node) {"function":"c39"}
  c_2_:u64 = const() {"value":8}
  addr_first:u64 = int.add.checked(record,c_2_)
  first:u64 = call(src,addr_first) {"function":"c39"}
  c_3_:u64 = const() {"value":16}
  addr_count:u64 = int.add.checked(record,c_3_)
  count:u64 = call(src,addr_count) {"function":"c39"}
  c_4_:u64 = const() {"value":1}
  ok:bool = compare.eq(count,c_4_)
  c_5_:u64 = const() {"value":2}
  fits:bool = compare.lt(first,c_5_)
  valid:bool = bool.and(ok,fits)
  branch valid write(src,t,i,slot,node,first) reject()
block write(src1:readbuf,t1:mutbuf,i1:usize,slot1:u64,node1:u64,first1:u64)
  c_1_1:u64 = const() {"value":16}
  stride1:u64 = int.mul.checked(first1,c_1_1)
  row1:u64 = int.add.checked(slot1,stride1)
  c_2_1:u64 = const() {"value":4272}
  addr_type1:u64 = int.add.checked(row1,c_2_1)
  type1:u64 = call(src1,addr_type1) {"function":"c39"}
  c_3_1:u64 = const() {"value":2}
  list1:usize = call(t1,i1,c_3_1) {"function":"array"}
  j1:usize = call(src1,t1,list1,node1) {"function":"node_name"}
  valid1:bool = compare.gt(j1,list1)
  branch valid1 fields(src1,t1,i1,j1,type1) reject()
block fields(src2:readbuf,t2:mutbuf,i2:usize,j2:usize,type2:u64)
  c_1_2:u64 = const() {"value":1}
  start2:usize = call(t2,j2,c_1_2) {"function":"array"}
  end2:usize = call(src2,t2,start2,type2) {"function":"layout"}
  valid2:bool = compare.gt(end2,start2)
  branch valid2 finish(t2,i2,j2,end2) reject()
block finish(t3:mutbuf,i3:usize,j3:usize,stop3:usize)
  fields3:usize = call(t3,j3,stop3) {"function":"seal"}
  variant3:usize = call(t3,i3,fields3) {"function":"seal"}
  ret(variant3)
block reject()
  invalid4:usize = const() {"value":0}
  ret(invalid4)
end
fn variants(src:readbuf,t:mutbuf,i:usize,slot:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize,slot:u64)
  c_1_:u64 = const() {"value":2}
  start:usize = call(t,i,c_1_) {"function":"array"}
  c_2_:u64 = const() {"value":37040}
  j:usize = call(src,t,start,slot,c_2_) {"function":"variant"}
  ok:bool = compare.gt(j,start)
  branch ok second(src,t,i,slot,j) reject()
block second(src1:readbuf,t1:mutbuf,i1:usize,slot1:u64,j1:usize)
  c_1_1:u64 = const() {"value":37064}
  end1:usize = call(src1,t1,j1,slot1,c_1_1) {"function":"variant"}
  ok1:bool = compare.gt(end1,j1)
  branch ok1 finish(t1,i1,end1) reject()
block finish(t2:mutbuf,i2:usize,j2:usize)
  end2:usize = call(t2,i2,j2) {"function":"seal"}
  ret(end2)
block reject()
  invalid3:usize = const() {"value":0}
  ret(invalid3)
end
fn task_shape(src:readbuf,t:mutbuf,i:usize) -> (usize) effects(read,write,trap) entry(start)
block start(src:readbuf,t:mutbuf,i:usize)
  c_1_:usize = const() {"value":780040}
  task:u64 = buffer.load.u64.le(t,c_1_)
  c_2_:usize = const() {"value":780064}
  step:u64 = buffer.load.u64.le(t,c_2_)
  issued_task:u64 = call(src,task) {"function":"c18"}
  c_3_:u64 = const() {"value":1}
  valid_task:bool = compare.eq(issued_task,c_3_)
  issued_step:u64 = call(src,step) {"function":"c18"}
  valid_step:bool = compare.eq(issued_step,c_3_)
  ok:bool = bool.and(valid_task,valid_step)
  branch ok lookup(src,t,i,task,step) reject()
block lookup(src1:readbuf,t1:mutbuf,i1:usize,task1:u64,step1:u64)
  outer1:u64 = call(task1) {"function":"c17"}
  inner1:u64 = call(step1) {"function":"c17"}
  c_1_1:u64 = const() {"value":0}
  addr_kind1:u64 = int.add.checked(outer1,c_1_1)
  kind1:u64 = call(src1,addr_kind1) {"function":"c39"}
  c_2_1:u64 = const() {"value":3}
  is_task1:bool = compare.eq(kind1,c_2_1)
  addr_enum1:u64 = int.add.checked(inner1,c_1_1)
  enum1:u64 = call(src1,addr_enum1) {"function":"c39"}
  c_3_1:u64 = const() {"value":2}
  is_enum1:bool = compare.eq(enum1,c_3_1)
  c_4_1:u64 = const() {"value":37032}
  addr_count1:u64 = int.add.checked(inner1,c_4_1)
  count1:u64 = call(src1,addr_count1) {"function":"c39"}
  pair1:bool = compare.eq(count1,c_3_1)
  ok_tmp0_1:bool = bool.and(is_task1,is_enum1)
  ok1:bool = bool.and(ok_tmp0_1,pair1)
  c_5_1:u64 = const() {"value":37808}
  addr_state1:u64 = int.add.checked(outer1,c_5_1)
  state1:u64 = call(src1,addr_state1) {"function":"c39"}
  c_6_1:u64 = const() {"value":37816}
  addr_result1:u64 = int.add.checked(outer1,c_6_1)
  result1:u64 = call(src1,addr_result1) {"function":"c39"}
  c_7_1:u64 = const() {"value":37824}
  addr_poll1:u64 = int.add.checked(outer1,c_7_1)
  poll1:u64 = call(src1,addr_poll1) {"function":"c39"}
  c_8_1:u64 = const() {"value":37832}
  addr_cancel1:u64 = int.add.checked(outer1,c_8_1)
  cancel1:u64 = call(src1,addr_cancel1) {"function":"c39"}
  branch ok1 task(src1,t1,i1,task1,state1,result1,step1,inner1,poll1,cancel1) reject()
block task(src2:readbuf,t2:mutbuf,i2:usize,task2:u64,state2:u64,result2:u64,step2:u64,inner2:u64,poll2:u64,cancel2:u64)
  j2:usize = call(src2,t2,i2,task2) {"function":"layout"}
  valid2:bool = compare.gt(j2,i2)
  branch valid2 state(src2,t2,j2,state2,result2,step2,inner2,poll2,cancel2) reject()
block state(src3:readbuf,t3:mutbuf,i3:usize,state3:u64,result3:u64,step3:u64,inner3:u64,poll3:u64,cancel3:u64)
  j3:usize = call(src3,t3,i3,state3) {"function":"layout"}
  valid3:bool = compare.gt(j3,i3)
  branch valid3 result(src3,t3,j3,result3,step3,inner3,poll3,cancel3) reject()
block result(src4:readbuf,t4:mutbuf,i4:usize,result4:u64,step4:u64,inner4:u64,poll4:u64,cancel4:u64)
  j4:usize = call(src4,t4,i4,result4) {"function":"layout"}
  valid4:bool = compare.gt(j4,i4)
  branch valid4 step(src4,t4,j4,step4,inner4,poll4,cancel4) reject()
block step(src5:readbuf,t5:mutbuf,i5:usize,step5:u64,inner5:u64,poll5:u64,cancel5:u64)
  j5:usize = call(src5,t5,i5,step5) {"function":"layout"}
  valid5:bool = compare.gt(j5,i5)
  branch valid5 inner(src5,t5,j5,inner5,poll5,cancel5) reject()
block inner(src6:readbuf,t6:mutbuf,i6:usize,inner6:u64,poll6:u64,cancel6:u64)
  j6:usize = call(src6,t6,i6,inner6) {"function":"variants"}
  valid6:bool = compare.gt(j6,i6)
  branch valid6 poll(src6,t6,j6,poll6,cancel6) reject()
block poll(src7:readbuf,t7:mutbuf,i7:usize,poll7:u64,cancel7:u64)
  j7:usize = call(src7,t7,i7,poll7) {"function":"node_name"}
  valid7:bool = compare.gt(j7,i7)
  branch valid7 cancel(src7,t7,j7,cancel7) reject()
block cancel(src8:readbuf,t8:mutbuf,i8:usize,cancel8:u64)
  j8:usize = call(src8,t8,i8,cancel8) {"function":"node_name"}
  ret(j8)
block reject()
  invalid9:usize = const() {"value":0}
  ret(invalid9)
end
