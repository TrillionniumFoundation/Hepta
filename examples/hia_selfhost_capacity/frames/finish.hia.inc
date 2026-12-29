fn qfinish_function(o_0:mutbuf,i_0:usize,r_0:mutbuf,n_0:u32,s_0:mutbuf,f_0:mutbuf,a_0:u64,b_0:u64,q_0:u64) -> (usize) effects(read,write,trap) entry(start)
block start(o_0:mutbuf,i_0:usize,r_0:mutbuf,n_0:u32,s_0:mutbuf,f_0:mutbuf,a_0:u64,b_0:u64,q_0:u64)
  literal1_0:usize = const() {"value":24}
  phase_0:u64 = buffer.load.u64.le(r_0,literal1_0)
  literal2_0:u64 = const() {"value":1}
  done_0:bool = compare.eq(phase_0,literal2_0)
  bytes_0:usize = int.cast(n_0) {"mode":"wrap"}
  branch done_0 single(o_0,i_0,r_0,n_0,a_0,b_0,q_0,bytes_0) split(o_0,i_0,r_0,s_0,f_0,a_0,b_0,q_0,bytes_0)
block single(o_1:mutbuf,i_1:usize,r_1:mutbuf,n_1:u32,a_1:u64,b_1:u64,q_1:u64,size_1:usize)
  literal3_1:u64 = const() {"value":3544406910205774152}
  literal4_1:u64 = const() {"value":6}
  literal5_1:u64 = const() {"value":7}
  ok_1:bool = call(r_1,n_1,literal3_1,a_1,b_1,q_1,literal4_1,literal5_1) {"function":"qobject_frame"}
  branch ok_1 save(o_1,i_1,r_1,size_1) reject()
block save(o_2:mutbuf,i_2:usize,r_2:mutbuf,size_2:usize)
  after_2:usize = call(o_2,i_2,r_2,size_2) {"function":"qappend"}
  ret(after_2)
block split(o_3:mutbuf,i_3:usize,r_3:mutbuf,s_3:mutbuf,f_3:mutbuf,a_3:u64,b_3:u64,q_3:u64,size_3:usize)
  literal6_3:usize = const() {"value":65392}
  low_3:bool = compare.gt(size_3,literal6_3)
  literal7_3:usize = const() {"value":65536}
  high_3:bool = compare.le(size_3,literal7_3)
  bounded_3:bool = bool.and(low_3,high_3)
  branch bounded_3 begin(o_3,i_3,r_3,s_3,f_3,a_3,b_3,q_3,size_3) reject()
block begin(o_4:mutbuf,i_4:usize,r_4:mutbuf,s_4:mutbuf,f_4:mutbuf,a_4:u64,b_4:u64,q_4:u64,size_4:usize)
  literal8_4:usize = const() {"value":64}
  body_4:usize = int.sub.checked(size_4,literal8_4)
  payload_4:u64 = int.cast(body_4) {"mode":"wrap"}
  header_4:u32 = int.cast(literal8_4) {"mode":"wrap"}
  literal9_4:u64 = const() {"value":3544406910205774152}
  literal10_4:u64 = const() {"value":0}
  valid_4:bool = call(r_4,header_4,literal9_4,literal10_4,literal10_4,literal10_4,a_4,b_4,q_4,payload_4) {"function":"qmatches"}
  kind_4:u64 = buffer.load.u64.le(r_4,literal8_4)
  literal11_4:usize = const() {"value":72}
  fields_4:u64 = buffer.load.u64.le(r_4,literal11_4)
  literal12_4:u64 = const() {"value":6}
  object_4:bool = compare.eq(kind_4,literal12_4)
  smaller_4:bool = compare.ge(fields_4,literal12_4)
  literal13_4:u64 = const() {"value":7}
  larger_4:bool = compare.le(fields_4,literal13_4)
  range_4:bool = bool.and(smaller_4,larger_4)
  first_4:bool = bool.and(valid_4,object_4)
  correct_4:bool = bool.and(first_4,range_4)
  branch correct_4 next(o_4,i_4,r_4,s_4,f_4,a_4,b_4,q_4,size_4) reject()
block next(o_5:mutbuf,i_5:usize,r_5:mutbuf,s_5:mutbuf,f_5:mutbuf,a_5:u64,b_5:u64,q_5:u64,size_5:usize)
  pos_5:usize = call(o_5,i_5,r_5,size_5) {"function":"qappend"}
  ready_5:bool = compare.gt(pos_5,i_5)
  branch ready_5 resume(o_5,i_5,r_5,s_5,f_5,a_5,b_5,q_5,size_5,pos_5) reject()
block resume(o_6:mutbuf,i_6:usize,r_6:mutbuf,s_6:mutbuf,f_6:mutbuf,a_6:u64,b_6:u64,q_6:u64,size_6:usize,pos_6:usize)
  view_6:readbuf = borrow.read(s_6)
  result_6:u32 = call(view_6,r_6,f_6) {"function":"qy0"}
  _ = loan.end(view_6)
  count_6:usize = int.cast(result_6) {"mode":"wrap"}
  literal14_6:usize = const() {"value":64}
  low_6:bool = compare.ge(count_6,literal14_6)
  literal15_6:usize = const() {"value":65536}
  high_6:bool = compare.le(count_6,literal15_6)
  ok_6:bool = bool.and(low_6,high_6)
  branch ok_6 second(o_6,i_6,r_6,a_6,b_6,q_6,size_6,pos_6,count_6) reject()
block second(o_7:mutbuf,i_7:usize,r_7:mutbuf,a_7:u64,b_7:u64,q_7:u64,size_7:usize,pos_7:usize,count_7:usize)
  literal16_7:usize = const() {"value":64}
  body_7:usize = int.sub.checked(count_7,literal16_7)
  payload_7:u64 = int.cast(body_7) {"mode":"wrap"}
  header_7:u32 = int.cast(literal16_7) {"mode":"wrap"}
  literal17_7:u64 = const() {"value":3544406910205774152}
  literal18_7:u64 = const() {"value":0}
  literal19_7:u64 = const() {"value":1}
  good_7:bool = call(r_7,header_7,literal17_7,literal18_7,literal19_7,literal19_7,a_7,b_7,q_7,payload_7) {"function":"qmatches"}
  total_7:usize = int.add.checked(size_7,body_7)
  literal20_7:usize = const() {"value":131072}
  bounded_7:bool = compare.le(total_7,literal20_7)
  room_7:usize = buffer.len(o_7)
  end_7:usize = int.add.checked(pos_7,body_7)
  fits_7:bool = compare.le(end_7,room_7)
  space_7:bool = bool.and(bounded_7,fits_7)
  valid_7:bool = bool.and(good_7,space_7)
  branch valid_7 join(o_7,i_7,r_7,total_7,pos_7,body_7,end_7) reject()
block join(o_8:mutbuf,i_8:usize,r_8:mutbuf,total_8:usize,pos_8:usize,body_8:usize,end_8:usize)
  src_8:readbuf = borrow.read(r_8)
  literal21_8:usize = const() {"value":64}
  _ = buffer.copy_range(o_8,src_8,pos_8,literal21_8,body_8)
  _ = loan.end(src_8)
  amount_8:usize = int.sub.checked(total_8,literal21_8)
  length_8:u64 = int.cast(total_8) {"mode":"wrap"}
  payload_8:u64 = int.cast(amount_8) {"mode":"wrap"}
  literal22_8:usize = const() {"value":32}
  phase_8:usize = int.add.checked(i_8,literal22_8)
  tail_8:usize = int.add.checked(i_8,literal21_8)
  _ = buffer.store.u64.le(o_8,i_8,length_8)
  literal23_8:u64 = const() {"value":1}
  _ = buffer.store.u64.le(o_8,phase_8,literal23_8)
  _ = buffer.store.u64.le(o_8,tail_8,payload_8)
  ret(end_8)
block reject()
  literal24_9:usize = const() {"value":0}
  ret(literal24_9)
end
