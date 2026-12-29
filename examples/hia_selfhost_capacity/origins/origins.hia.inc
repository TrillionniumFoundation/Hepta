fn qorigin_extent(s_0:readbuf,pos_0:usize,limit_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,pos_0:usize,limit_0:usize)
  lower_0:bool = compare.le(pos_0,limit_0)
  remaining_0:usize = int.sub.wrap(limit_0,pos_0)
  literal1_0:usize = const() {"value":16}
  room_0:bool = compare.ge(remaining_0,literal1_0)
  ok_0:bool = bool.and(lower_0,room_0)
  branch ok_0 measure(s_0,pos_0,remaining_0) reject()
block measure(s_1:readbuf,pos_1:usize,left_1:usize)
  literal2_1:usize = const() {"value":8}
  at_1:usize = int.add.checked(pos_1,literal2_1)
  extent_1:u64 = buffer.load.u64.le(s_1,at_1)
  size_1:usize = int.cast(extent_1) {"mode":"wrap"}
  literal3_1:usize = const() {"value":16}
  allowed_1:usize = int.sub.checked(left_1,literal3_1)
  fits_1:bool = compare.le(size_1,allowed_1)
  branch fits_1 done(pos_1,size_1) reject()
block done(pos_2:usize,size_2:usize)
  literal4_2:usize = const() {"value":16}
  start_2:usize = int.add.checked(pos_2,literal4_2)
  stop_2:usize = int.add.checked(start_2,size_2)
  ret(stop_2)
block reject()
  literal5_3:usize = const() {"value":0}
  ret(literal5_3)
end
fn qorigin_find(s_0:readbuf,ref_0:usize) -> (bool,usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,ref_0:usize)
  n_0:usize = buffer.len(s_0)
  end_0:usize = call(s_0,ref_0,n_0) {"function":"qorigin_extent"}
  literal6_0:u64 = const() {"value":6}
  kind_0:u64 = call(s_0,ref_0,literal6_0) {"function":"qlookup"}
  literal7_0:u64 = const() {"value":8}
  minimum_0:bool = compare.ge(kind_0,literal7_0)
  within_0:bool = compare.gt(end_0,ref_0)
  valid_0:bool = bool.and(minimum_0,within_0)
  branch valid_0 begin(s_0,ref_0,end_0) reject()
block begin(s_1:readbuf,ref_1:usize,end_1:usize)
  literal8_1:usize = const() {"value":16}
  at_1:usize = int.add.checked(ref_1,literal8_1)
  count_1:u64 = buffer.load.u64.le(s_1,at_1)
  literal9_1:u64 = const() {"value":6}
  lower_1:bool = compare.ge(count_1,literal9_1)
  literal10_1:u64 = const() {"value":7}
  upper_1:bool = compare.le(count_1,literal10_1)
  valid_1:bool = bool.and(lower_1,upper_1)
  literal11_1:usize = const() {"value":8}
  first_1:usize = int.add.checked(at_1,literal11_1)
  literal12_1:usize = const() {"value":0}
  branch valid_1 loop(s_1,first_1,end_1,count_1,literal12_1) reject()
block loop(s_2:readbuf,i_2:usize,stop_2:usize,left_2:u64,found_2:usize)
  literal13_2:u64 = const() {"value":0}
  done_2:bool = compare.eq(left_2,literal13_2)
  branch done_2 finish(i_2,stop_2,found_2) name(s_2,i_2,stop_2,left_2,found_2)
block name(s_3:readbuf,i_3:usize,stop_3:usize,left_3:u64,found_3:usize)
  field_3:usize = call(s_3,i_3,stop_3) {"function":"qorigin_extent"}
  literal14_3:u64 = const() {"value":4}
  name_3:u64 = call(s_3,i_3,literal14_3) {"function":"qlookup"}
  good_3:bool = compare.gt(field_3,i_3)
  literal15_3:u64 = const() {"value":128}
  small_3:bool = compare.le(name_3,literal15_3)
  ok_3:bool = bool.and(good_3,small_3)
  branch ok_3 entry(s_3,i_3,field_3,stop_3,left_3,found_3,name_3) reject()
block entry(s_4:readbuf,i_4:usize,pos_4:usize,stop_4:usize,left_4:u64,found_4:usize,length_4:u64)
  next_4:usize = call(s_4,pos_4,stop_4) {"function":"qorigin_extent"}
  valid_4:bool = compare.gt(next_4,pos_4)
  branch valid_4 test(s_4,i_4,pos_4,stop_4,left_4,found_4,length_4,next_4) reject()
block test(s_5:readbuf,i_5:usize,pos_5:usize,stop_5:usize,left_5:u64,found_5:usize,length_5:u64,next_5:usize)
  literal16_5:u64 = const() {"value":1}
  rest_5:u64 = int.sub.checked(left_5,literal16_5)
  literal17_5:u64 = const() {"value":12}
  exact_5:bool = compare.eq(length_5,literal17_5)
  branch exact_5 key(s_5,i_5,pos_5,stop_5,rest_5,found_5,next_5) loop(s_5,next_5,stop_5,rest_5,found_5)
block key(s_6:readbuf,i_6:usize,pos_6:usize,stop_6:usize,rest_6:u64,found_6:usize,next_6:usize)
  literal18_6:usize = const() {"value":16}
  begin_6:usize = int.add.checked(i_6,literal18_6)
  literal19_6:usize = const() {"value":20}
  at_6:usize = int.add.checked(i_6,literal19_6)
  head_6:u64 = buffer.load.u64.le(s_6,begin_6)
  tail_6:u64 = buffer.load.u64.le(s_6,at_6)
  literal20_6:u64 = const() {"value":7809081716759618930}
  first_6:bool = compare.eq(head_6,literal20_6)
  literal21_6:u64 = const() {"value":8317692692987342450}
  last_6:bool = compare.eq(tail_6,literal21_6)
  exact_6:bool = bool.and(first_6,last_6)
  literal22_6:usize = const() {"value":0}
  known_6:bool = compare.ne(found_6,literal22_6)
  duplicate_6:bool = bool.and(exact_6,known_6)
  current_6:usize = select(exact_6,pos_6,found_6)
  branch duplicate_6 reject() loop(s_6,next_6,stop_6,rest_6,current_6)
block finish(i_7:usize,stop_7:usize,found_7:usize)
  complete_7:bool = compare.eq(i_7,stop_7)
  ret(complete_7,found_7)
block reject()
  literal23_8:bool = const() {"value":false}
  literal24_8:usize = const() {"value":0}
  ret(literal23_8,literal24_8)
end
fn qorigin_annotation(s_0:readbuf,d_0:mutbuf,stack_0:mutbuf,pos_0:usize,index_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,d_0:mutbuf,stack_0:mutbuf,pos_0:usize,index_0:usize)
  n_0:usize = buffer.len(s_0)
  end_0:usize = call(s_0,pos_0,n_0) {"function":"qorigin_extent"}
  literal25_0:u64 = const() {"value":5}
  kind_0:u64 = call(s_0,pos_0,literal25_0) {"function":"qlookup"}
  literal26_0:u64 = const() {"value":8}
  minimum_0:bool = compare.ge(kind_0,literal26_0)
  within_0:bool = compare.gt(end_0,pos_0)
  valid_0:bool = bool.and(minimum_0,within_0)
  branch valid_0 begin(s_0,d_0,stack_0,pos_0,index_0,end_0) reject()
block begin(s_1:readbuf,d_1:mutbuf,stack_1:mutbuf,pos_1:usize,index_1:usize,end_1:usize)
  literal27_1:usize = const() {"value":16}
  at_1:usize = int.add.checked(pos_1,literal27_1)
  count_1:u64 = buffer.load.u64.le(s_1,at_1)
  literal28_1:u64 = const() {"value":64}
  fits_1:bool = compare.le(count_1,literal28_1)
  literal29_1:usize = const() {"value":8}
  first_1:usize = int.add.checked(at_1,literal29_1)
  literal30_1:u64 = const() {"value":7958552634295722540}
  _ = buffer.store.u64.le(d_1,index_1,literal30_1)
  position31_1:usize = int.add.checked(index_1,literal29_1)
  literal32_1:u64 = const() {"value":4189037521326271583}
  _ = buffer.store.u64.le(d_1,position31_1,literal32_1)
  position33_1:usize = int.add.checked(index_1,literal27_1)
  literal34_1:u64 = const() {"value":91}
  _ = buffer.store.u64.le(d_1,position33_1,literal34_1)
  literal35_1:usize = const() {"value":17}
  start_1:usize = int.add.checked(index_1,literal35_1)
  branch fits_1 loop(s_1,d_1,stack_1,first_1,start_1,end_1,count_1) reject()
block loop(s_2:readbuf,d_2:mutbuf,stack_2:mutbuf,i_2:usize,j_2:usize,stop_2:usize,left_2:u64)
  literal36_2:u64 = const() {"value":0}
  done_2:bool = compare.eq(left_2,literal36_2)
  literal37_2:usize = const() {"value":64512}
  room_2:bool = compare.lt(j_2,literal37_2)
  branch room_2 test(s_2,d_2,stack_2,i_2,j_2,stop_2,left_2,done_2) reject()
block test(s_3:readbuf,d_3:mutbuf,stack_3:mutbuf,i_3:usize,j_3:usize,stop_3:usize,left_3:u64,done_3:bool)
  branch done_3 finish(d_3,i_3,j_3,stop_3) probe(s_3,d_3,stack_3,i_3,j_3,stop_3,left_3)
block probe(s_4:readbuf,d_4:mutbuf,stack_4:mutbuf,i_4:usize,j_4:usize,stop_4:usize,left_4:u64)
  next_4:usize = call(s_4,i_4,stop_4) {"function":"qorigin_extent"}
  good_4:bool = compare.gt(next_4,i_4)
  branch good_4 choose(s_4,d_4,stack_4,i_4,j_4,stop_4,left_4,next_4) reject()
block choose(s_5:readbuf,d_5:mutbuf,stack_5:mutbuf,i_5:usize,j_5:usize,stop_5:usize,left_5:u64,next_5:usize)
  kind_5:u64 = buffer.load.u64.le(s_5,i_5)
  literal38_5:u64 = const() {"value":0}
  null_5:bool = compare.eq(kind_5,literal38_5)
  branch null_5 empty(s_5,d_5,stack_5,i_5,j_5,stop_5,left_5,next_5) object(s_5,d_5,stack_5,i_5,j_5,stop_5,left_5,next_5,kind_5)
block empty(s_6:readbuf,d_6:mutbuf,stack_6:mutbuf,i_6:usize,j_6:usize,stop_6:usize,left_6:u64,next_6:usize)
  literal39_6:usize = const() {"value":16}
  exact_6:usize = int.add.checked(i_6,literal39_6)
  simple_6:bool = compare.eq(exact_6,next_6)
  literal40_6:u64 = const() {"value":1819047278}
  _ = buffer.store.u64.le(d_6,j_6,literal40_6)
  literal41_6:usize = const() {"value":4}
  after_6:usize = int.add.checked(j_6,literal41_6)
  branch simple_6 advance(s_6,d_6,stack_6,after_6,stop_6,left_6,next_6) reject()
block object(s_7:readbuf,d_7:mutbuf,stack_7:mutbuf,i_7:usize,j_7:usize,stop_7:usize,left_7:u64,next_7:usize,kind_7:u64)
  literal42_7:u64 = const() {"value":6}
  map_7:bool = compare.eq(kind_7,literal42_7)
  after_7:usize = call(s_7,d_7,stack_7,i_7,j_7) {"function":"qdefinitions"}
  emitted_7:bool = compare.gt(after_7,j_7)
  ok_7:bool = bool.and(emitted_7,map_7)
  branch ok_7 advance(s_7,d_7,stack_7,after_7,stop_7,left_7,next_7) reject()
block advance(s_8:readbuf,d_8:mutbuf,stack_8:mutbuf,after_8:usize,stop_8:usize,left_8:u64,next_8:usize)
  literal43_8:u64 = const() {"value":1}
  rest_8:u64 = int.sub.checked(left_8,literal43_8)
  literal44_8:u64 = const() {"value":0}
  more_8:bool = compare.ne(rest_8,literal44_8)
  literal45_8:u8 = const() {"value":44}
  _ = buffer.store(d_8,after_8,literal45_8)
  literal46_8:usize = const() {"value":1}
  plus_8:usize = int.add.checked(after_8,literal46_8)
  j_8:usize = select(more_8,plus_8,after_8)
  jump loop(s_8,d_8,stack_8,next_8,j_8,stop_8,rest_8)
block finish(d_9:mutbuf,i_9:usize,j_9:usize,stop_9:usize)
  complete_9:bool = compare.eq(i_9,stop_9)
  literal47_9:u64 = const() {"value":32093}
  _ = buffer.store.u64.le(d_9,j_9,literal47_9)
  literal48_9:usize = const() {"value":2}
  end_9:usize = int.add.checked(j_9,literal48_9)
  literal49_9:usize = const() {"value":0}
  result_9:usize = select(complete_9,end_9,literal49_9)
  ret(result_9)
block reject()
  literal50_10:usize = const() {"value":0}
  ret(literal50_10)
end
fn qorigin_request(s_0:readbuf,d_0:mutbuf,t_0:mutbuf,n_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,d_0:mutbuf,t_0:mutbuf,n_0:usize)
  literal51_0:usize = const() {"value":96}
  literal52_0:u64 = const() {"value":0}
  source_0:bool,raw_0:u64 = call(d_0,literal51_0,literal52_0) {"function":"qtoken"}
  literal53_0:usize = const() {"value":112}
  literal54_0:u64 = const() {"value":5}
  list_0:bool,size_0:u64 = call(d_0,literal53_0,literal54_0) {"function":"qtoken"}
  ref_0:usize = int.cast(raw_0) {"mode":"wrap"}
  literal55_0:u64 = const() {"value":64}
  few_0:bool = compare.le(size_0,literal55_0)
  pair_0:bool = bool.and(source_0,list_0)
  valid_0:bool = bool.and(pair_0,few_0)
  literal56_0:usize = const() {"value":0}
  literal57_0:u64 = const() {"value":8008027007007793787}
  _ = buffer.store.u64.le(t_0,literal56_0,literal57_0)
  literal59_0:usize = const() {"value":8}
  position58_0:usize = int.add.checked(literal56_0,literal59_0)
  literal60_0:u64 = const() {"value":3180231204928973170}
  _ = buffer.store.u64.le(t_0,position58_0,literal60_0)
  literal62_0:usize = const() {"value":16}
  position61_0:usize = int.add.checked(literal56_0,literal62_0)
  literal63_0:u64 = const() {"value":2482448084909518882}
  _ = buffer.store.u64.le(t_0,position61_0,literal63_0)
  literal65_0:usize = const() {"value":24}
  position64_0:usize = int.add.checked(literal56_0,literal65_0)
  literal66_0:u64 = const() {"value":23354}
  _ = buffer.store.u64.le(t_0,position64_0,literal66_0)
  literal67_0:usize = const() {"value":128}
  literal68_0:usize = const() {"value":26}
  branch valid_0 loop(s_0,d_0,t_0,n_0,ref_0,literal67_0,literal68_0,size_0) reject()
block loop(s_1:readbuf,d_1:mutbuf,t_1:mutbuf,n_1:usize,ref_1:usize,i_1:usize,j_1:usize,left_1:u64)
  literal69_1:u64 = const() {"value":0}
  last_1:bool = compare.eq(left_1,literal69_1)
  branch last_1 returns(s_1,d_1,t_1,n_1,ref_1,i_1,j_1) name(s_1,d_1,t_1,n_1,ref_1,i_1,j_1,left_1)
block name(s_2:readbuf,d_2:mutbuf,t_2:mutbuf,n_2:usize,ref_2:usize,i_2:usize,j_2:usize,left_2:u64)
  literal70_2:usize = const() {"value":16}
  second_2:usize = int.add.checked(i_2,literal70_2)
  literal71_2:usize = const() {"value":32}
  third_2:usize = int.add.checked(i_2,literal71_2)
  literal72_2:usize = const() {"value":48}
  next_2:usize = int.add.checked(i_2,literal72_2)
  literal73_2:u64 = const() {"value":5}
  pair_2:bool,count_2:u64 = call(d_2,i_2,literal73_2) {"function":"qtoken"}
  literal74_2:u64 = const() {"value":0}
  name_2:bool,raw_2:u64 = call(d_2,second_2,literal74_2) {"function":"qtoken"}
  literal75_2:u64 = const() {"value":2}
  number_2:bool,id_2:u64 = call(d_2,third_2,literal75_2) {"function":"qtoken"}
  pos_2:usize = int.cast(raw_2) {"mode":"wrap"}
  literal76_2:u64 = const() {"value":4}
  label_2:u64 = call(s_2,pos_2,literal76_2) {"function":"qlookup"}
  literal77_2:u64 = const() {"value":128}
  small_2:bool = compare.le(label_2,literal77_2)
  arity_2:bool = compare.eq(count_2,literal75_2)
  array_2:bool = bool.and(pair_2,arity_2)
  source_2:bool = bool.and(name_2,small_2)
  both_2:bool = bool.and(array_2,source_2)
  valid_2:bool = bool.and(both_2,number_2)
  branch valid_2 print(s_2,d_2,t_2,n_2,ref_2,next_2,j_2,left_2,pos_2,id_2) reject()
block print(s_3:readbuf,d_3:mutbuf,t_3:mutbuf,n_3:usize,ref_3:usize,i_3:usize,j_3:usize,left_3:u64,pos_3:usize,id_3:u64)
  literal78_3:u8 = const() {"value":91}
  _ = buffer.store(t_3,j_3,literal78_3)
  literal79_3:usize = const() {"value":1}
  begin_3:usize = int.add.checked(j_3,literal79_3)
  stop_3:usize = call(s_3,t_3,d_3,pos_3,begin_3) {"function":"qdefinitions"}
  done_3:bool = compare.gt(stop_3,begin_3)
  branch done_3 decimal(s_3,d_3,t_3,n_3,ref_3,i_3,stop_3,left_3,id_3) reject()
block decimal(s_4:readbuf,d_4:mutbuf,t_4:mutbuf,n_4:usize,ref_4:usize,i_4:usize,j_4:usize,left_4:u64,id_4:u64)
  literal80_4:u8 = const() {"value":44}
  _ = buffer.store(t_4,j_4,literal80_4)
  literal81_4:usize = const() {"value":1}
  begin_4:usize = int.add.checked(j_4,literal81_4)
  stop_4:usize = call(t_4,begin_4,id_4) {"function":"qnumber"}
  done_4:bool = compare.gt(stop_4,begin_4)
  branch done_4 step(s_4,d_4,t_4,n_4,ref_4,i_4,stop_4,left_4) reject()
block step(s_5:readbuf,d_5:mutbuf,t_5:mutbuf,n_5:usize,ref_5:usize,i_5:usize,j_5:usize,left_5:u64)
  literal82_5:u64 = const() {"value":11357}
  _ = buffer.store.u64.le(t_5,j_5,literal82_5)
  literal83_5:usize = const() {"value":1}
  after_5:usize = int.add.checked(j_5,literal83_5)
  literal84_5:usize = const() {"value":2}
  skip_5:usize = int.add.checked(j_5,literal84_5)
  literal85_5:u64 = const() {"value":1}
  rest_5:u64 = int.sub.checked(left_5,literal85_5)
  literal86_5:u64 = const() {"value":0}
  more_5:bool = compare.ne(rest_5,literal86_5)
  next_5:usize = select(more_5,skip_5,after_5)
  jump loop(s_5,d_5,t_5,n_5,ref_5,i_5,next_5,rest_5)
block returns(s_6:readbuf,d_6:mutbuf,t_6:mutbuf,n_6:usize,ref_6:usize,i_6:usize,j_6:usize)
  literal87_6:u64 = const() {"value":8247626271654292573}
  _ = buffer.store.u64.le(t_6,j_6,literal87_6)
  literal89_6:usize = const() {"value":8}
  position88_6:usize = int.add.checked(j_6,literal89_6)
  literal90_6:u64 = const() {"value":975336302}
  _ = buffer.store.u64.le(t_6,position88_6,literal90_6)
  literal91_6:usize = const() {"value":11}
  at_6:usize = int.add.checked(j_6,literal91_6)
  literal92_6:bool = const() {"value":false}
  used_6:usize,stop_6:usize = call(d_6,t_6,i_6,at_6,literal92_6) {"function":"qvector"}
  literal93_6:u8 = const() {"value":58}
  _ = buffer.store(t_6,at_6,literal93_6)
  exact_6:bool = compare.eq(used_6,n_6)
  valid_6:bool = compare.gt(stop_6,at_6)
  ok_6:bool = bool.and(exact_6,valid_6)
  branch ok_6 locate(s_6,d_6,t_6,ref_6,stop_6) reject()
block locate(s_7:readbuf,d_7:mutbuf,t_7:mutbuf,ref_7:usize,j_7:usize)
  valid_7:bool,pos_7:usize = call(s_7,ref_7) {"function":"qorigin_find"}
  branch valid_7 selected(s_7,d_7,t_7,pos_7,j_7) reject()
block selected(s_8:readbuf,d_8:mutbuf,t_8:mutbuf,pos_8:usize,j_8:usize)
  literal94_8:usize = const() {"value":0}
  exists_8:bool = compare.ne(pos_8,literal94_8)
  branch exists_8 load(s_8,t_8,d_8,pos_8,j_8) close(t_8,j_8)
block load(s_9:readbuf,out_9:mutbuf,stack_9:mutbuf,pos_9:usize,j_9:usize)
  written_9:usize = call(s_9,out_9,stack_9,pos_9,j_9) {"function":"qorigin_annotation"}
  ret(written_9)
block close(out_10:mutbuf,j_10:usize)
  literal95_10:u8 = const() {"value":125}
  _ = buffer.store(out_10,j_10,literal95_10)
  literal96_10:usize = const() {"value":1}
  end_10:usize = int.add.checked(j_10,literal96_10)
  ret(end_10)
block reject()
  literal97_11:usize = const() {"value":0}
  ret(literal97_11)
end
fn qorigin_response(src_0:mutbuf,count_0:u32,dst_0:mutbuf,id_0:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src_0:mutbuf,count_0:u32,dst_0:mutbuf,id_0:u64)
  n_0:usize = int.cast(count_0) {"mode":"wrap"}
  literal98_0:usize = const() {"value":78}
  above_0:bool = compare.ge(n_0,literal98_0)
  literal99_0:usize = const() {"value":65536}
  below_0:bool = compare.le(n_0,literal99_0)
  fits_0:bool = bool.and(above_0,below_0)
  branch fits_0 header(src_0,n_0,dst_0,id_0) reject()
block header(src_1:mutbuf,n_1:usize,dst_1:mutbuf,id_1:u64)
  literal100_1:usize = const() {"value":0}
  magic_1:u64 = buffer.load.u64.le(src_1,literal100_1)
  literal101_1:usize = const() {"value":8}
  status_1:u64 = buffer.load.u64.le(src_1,literal101_1)
  literal102_1:usize = const() {"value":16}
  items_1:u64 = buffer.load.u64.le(src_1,literal102_1)
  literal103_1:usize = const() {"value":24}
  bytes_1:u64 = buffer.load.u64.le(src_1,literal103_1)
  literal104_1:usize = const() {"value":56}
  reserved_1:u64 = buffer.load.u64.le(src_1,literal104_1)
  literal105_1:usize = const() {"value":64}
  payload_1:usize = int.sub.checked(n_1,literal105_1)
  declared_1:usize = int.cast(bytes_1) {"mode":"wrap"}
  literal106_1:u64 = const() {"value":3544423407275821384}
  is_magic_1:bool = compare.eq(magic_1,literal106_1)
  literal107_1:u64 = const() {"value":0}
  success_1:bool = compare.eq(status_1,literal107_1)
  literal108_1:u64 = const() {"value":64}
  fits_1:bool = compare.le(items_1,literal108_1)
  exact_1:bool = compare.eq(payload_1,declared_1)
  clean_1:bool = compare.eq(reserved_1,literal107_1)
  accepted_1:bool = bool.and(is_magic_1,success_1)
  bounded_1:bool = bool.and(fits_1,exact_1)
  valid_1:bool = bool.and(accepted_1,bounded_1)
  ok_1:bool = bool.and(valid_1,clean_1)
  branch ok_1 start_list(src_1,n_1,dst_1,id_1,items_1) reject()
block start_list(src_2:mutbuf,n_2:usize,dst_2:mutbuf,id_2:u64,items_2:u64)
  literal109_2:usize = const() {"value":64}
  head_2:u64 = buffer.load.u64.le(src_2,literal109_2)
  literal110_2:usize = const() {"value":68}
  tail_2:u64 = buffer.load.u64.le(src_2,literal110_2)
  literal111_2:u64 = const() {"value":7956003919315804795}
  first_2:bool = compare.eq(head_2,literal111_2)
  literal112_2:u64 = const() {"value":6573604485269645161}
  last_2:bool = compare.eq(tail_2,literal112_2)
  prefix_2:bool = bool.and(first_2,last_2)
  literal113_2:usize = const() {"value":2}
  end_2:usize = int.sub.checked(n_2,literal113_2)
  literal114_2:usize = const() {"value":1}
  close_2:usize = int.sub.checked(n_2,literal114_2)
  a_2:u8 = buffer.load(src_2,end_2)
  b_2:u8 = buffer.load(src_2,close_2)
  literal115_2:u8 = const() {"value":93}
  list_2:bool = compare.eq(a_2,literal115_2)
  literal116_2:u8 = const() {"value":125}
  object_2:bool = compare.eq(b_2,literal116_2)
  suffix_2:bool = bool.and(list_2,object_2)
  valid_2:bool = bool.and(prefix_2,suffix_2)
  literal117_2:usize = const() {"value":0}
  literal118_2:u64 = const() {"value":3544421229576407368}
  _ = buffer.store.u64.le(dst_2,literal117_2,literal118_2)
  literal119_2:usize = const() {"value":8}
  _ = buffer.store.u64.le(dst_2,literal119_2,id_2)
  literal120_2:usize = const() {"value":16}
  literal121_2:u64 = const() {"value":4}
  _ = buffer.store.u64.le(dst_2,literal120_2,literal121_2)
  literal122_2:usize = const() {"value":24}
  literal123_2:u64 = const() {"value":0}
  _ = buffer.store.u64.le(dst_2,literal122_2,literal123_2)
  literal124_2:usize = const() {"value":32}
  _ = buffer.store.u64.le(dst_2,literal124_2,items_2)
  literal125_2:usize = const() {"value":48}
  _ = buffer.store.u64.le(dst_2,literal125_2,literal123_2)
  literal126_2:usize = const() {"value":56}
  _ = buffer.store.u64.le(dst_2,literal126_2,literal123_2)
  literal127_2:usize = const() {"value":76}
  branch valid_2 loop(src_2,dst_2,literal127_2,literal109_2,end_2,items_2) reject()
block loop(s_3:mutbuf,d_3:mutbuf,i_3:usize,j_3:usize,stop_3:usize,left_3:u64)
  literal128_3:u64 = const() {"value":0}
  done_3:bool = compare.eq(left_3,literal128_3)
  branch done_3 finish(d_3,i_3,j_3,stop_3) check(s_3,d_3,i_3,j_3,stop_3,left_3)
block check(s_4:mutbuf,d_4:mutbuf,i_4:usize,j_4:usize,stop_4:usize,left_4:u64)
  literal129_4:usize = const() {"value":4}
  minimum_4:usize = int.add.checked(i_4,literal129_4)
  room_4:bool = compare.le(minimum_4,stop_4)
  branch room_4 inspect(s_4,d_4,i_4,j_4,stop_4,left_4) reject()
block inspect(s_5:mutbuf,d_5:mutbuf,i_5:usize,j_5:usize,stop_5:usize,left_5:u64)
  literal130_5:usize = const() {"value":1}
  second_5:usize = int.add.checked(i_5,literal130_5)
  first_5:u8 = buffer.load(s_5,i_5)
  next_5:u8 = buffer.load(s_5,second_5)
  literal131_5:u8 = const() {"value":91}
  open_5:bool = compare.eq(first_5,literal131_5)
  literal132_5:u8 = const() {"value":34}
  quote_5:bool = compare.eq(next_5,literal132_5)
  pair_5:bool = bool.and(open_5,quote_5)
  branch pair_5 origin(s_5,d_5,i_5,j_5,stop_5,left_5) empty(s_5,d_5,i_5,j_5,stop_5,left_5)
block empty(s_6:mutbuf,d_6:mutbuf,i_6:usize,j_6:usize,stop_6:usize,left_6:u64)
  literal133_6:usize = const() {"value":1}
  b_6:usize = int.add.checked(i_6,literal133_6)
  literal134_6:usize = const() {"value":2}
  c_6:usize = int.add.checked(i_6,literal134_6)
  literal135_6:usize = const() {"value":3}
  e_6:usize = int.add.checked(i_6,literal135_6)
  a1_6:u8 = buffer.load(s_6,i_6)
  a2_6:u8 = buffer.load(s_6,b_6)
  a3_6:u8 = buffer.load(s_6,c_6)
  a4_6:u8 = buffer.load(s_6,e_6)
  literal136_6:u8 = const() {"value":110}
  n_6:bool = compare.eq(a1_6,literal136_6)
  literal137_6:u8 = const() {"value":117}
  u_6:bool = compare.eq(a2_6,literal137_6)
  literal138_6:u8 = const() {"value":108}
  l1_6:bool = compare.eq(a3_6,literal138_6)
  l2_6:bool = compare.eq(a4_6,literal138_6)
  nu_6:bool = bool.and(n_6,u_6)
  ll_6:bool = bool.and(l1_6,l2_6)
  null_6:bool = bool.and(nu_6,ll_6)
  literal139_6:usize = const() {"value":4}
  next_6:usize = int.add.checked(i_6,literal139_6)
  literal140_6:usize = const() {"value":8}
  size_6:usize = int.add.checked(j_6,literal140_6)
  literal141_6:usize = const() {"value":16}
  slot_6:usize = int.add.checked(j_6,literal141_6)
  literal142_6:usize = const() {"value":24}
  after_6:usize = int.add.checked(j_6,literal142_6)
  literal143_6:u64 = const() {"value":0}
  _ = buffer.store.u64.le(d_6,j_6,literal143_6)
  _ = buffer.store.u64.le(d_6,size_6,literal143_6)
  _ = buffer.store.u64.le(d_6,slot_6,literal143_6)
  branch null_6 advance(s_6,d_6,next_6,after_6,stop_6,left_6) reject()
block origin(s_7:mutbuf,d_7:mutbuf,i_7:usize,j_7:usize,stop_7:usize,left_7:u64)
  literal144_7:usize = const() {"value":2}
  begin_7:usize = int.add.checked(i_7,literal144_7)
  next_7:usize,after_7:usize = call(s_7,d_7,begin_7,j_7,stop_7) {"function":"qorigin_decode"}
  ok_7:bool = compare.gt(next_7,begin_7)
  branch ok_7 advance(s_7,d_7,next_7,after_7,stop_7,left_7) reject()
block advance(s_8:mutbuf,d_8:mutbuf,i_8:usize,j_8:usize,stop_8:usize,left_8:u64)
  literal145_8:u64 = const() {"value":1}
  rest_8:u64 = int.sub.checked(left_8,literal145_8)
  literal146_8:u64 = const() {"value":0}
  last_8:bool = compare.eq(rest_8,literal146_8)
  branch last_8 finish(d_8,i_8,j_8,stop_8) separate(s_8,d_8,i_8,j_8,stop_8,rest_8)
block separate(s_9:mutbuf,d_9:mutbuf,i_9:usize,j_9:usize,stop_9:usize,rest_9:u64)
  c_9:u8 = buffer.load(s_9,i_9)
  literal147_9:u8 = const() {"value":44}
  comma_9:bool = compare.eq(c_9,literal147_9)
  more_9:bool = compare.lt(i_9,stop_9)
  valid_9:bool = bool.and(more_9,comma_9)
  literal148_9:usize = const() {"value":1}
  next_9:usize = int.add.checked(i_9,literal148_9)
  branch valid_9 loop(s_9,d_9,next_9,j_9,stop_9,rest_9) reject()
block finish(d_10:mutbuf,i_10:usize,j_10:usize,stop_10:usize)
  exact_10:bool = compare.eq(i_10,stop_10)
  literal149_10:usize = const() {"value":64}
  amount_10:usize = int.sub.checked(j_10,literal149_10)
  size_10:u64 = int.cast(amount_10) {"mode":"wrap"}
  literal150_10:usize = const() {"value":40}
  _ = buffer.store.u64.le(d_10,literal150_10,size_10)
  literal151_10:usize = const() {"value":0}
  length_10:usize = select(exact_10,j_10,literal151_10)
  ret(length_10)
block reject()
  literal152_11:usize = const() {"value":0}
  ret(literal152_11)
end
fn qorigin_decode(s_0:mutbuf,d_0:mutbuf,begin_0:usize,j_0:usize,stop_0:usize) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s_0:mutbuf,d_0:mutbuf,begin_0:usize,j_0:usize,stop_0:usize)
  jump loop(s_0,d_0,begin_0,j_0,stop_0,begin_0)
block loop(s_1:mutbuf,d_1:mutbuf,begin_1:usize,j_1:usize,stop_1:usize,i_1:usize)
  literal153_1:usize = const() {"value":4}
  minimum_1:usize = int.add.checked(i_1,literal153_1)
  room_1:bool = compare.le(minimum_1,stop_1)
  length_1:usize = int.sub.checked(i_1,begin_1)
  literal154_1:usize = const() {"value":128}
  fits_1:bool = compare.le(length_1,literal154_1)
  valid_1:bool = bool.and(room_1,fits_1)
  branch valid_1 inspect(s_1,d_1,begin_1,j_1,stop_1,i_1,length_1) reject()
block inspect(s_2:mutbuf,d_2:mutbuf,begin_2:usize,j_2:usize,stop_2:usize,i_2:usize,length_2:usize)
  c_2:u8 = buffer.load(s_2,i_2)
  literal155_2:u8 = const() {"value":34}
  final_2:bool = compare.eq(c_2,literal155_2)
  literal156_2:usize = const() {"value":1}
  next_2:usize = int.add.checked(i_2,literal156_2)
  branch final_2 write(s_2,d_2,begin_2,j_2,stop_2,next_2,length_2) loop(s_2,d_2,begin_2,j_2,stop_2,next_2)
block write(s_3:mutbuf,d_3:mutbuf,begin_3:usize,j_3:usize,stop_3:usize,next_3:usize,length_3:usize)
  c_3:u8 = buffer.load(s_3,next_3)
  literal157_3:u8 = const() {"value":44}
  comma_3:bool = compare.eq(c_3,literal157_3)
  literal158_3:usize = const() {"value":0}
  positive_3:bool = compare.ne(length_3,literal158_3)
  ok_3:bool = bool.and(positive_3,comma_3)
  size_3:u64 = int.cast(length_3) {"mode":"wrap"}
  literal159_3:usize = const() {"value":8}
  position_3:usize = int.add.checked(j_3,literal159_3)
  literal160_3:usize = const() {"value":16}
  slot_3:usize = int.add.checked(j_3,literal160_3)
  literal161_3:usize = const() {"value":24}
  text_3:usize = int.add.checked(j_3,literal161_3)
  after_3:usize = int.add.checked(text_3,length_3)
  literal162_3:u64 = const() {"value":1}
  _ = buffer.store.u64.le(d_3,j_3,literal162_3)
  _ = buffer.store.u64.le(d_3,position_3,size_3)
  raw_3:readbuf = borrow.read(s_3)
  _ = buffer.copy_range(d_3,raw_3,text_3,begin_3,length_3)
  _ = loan.end(raw_3)
  literal163_3:usize = const() {"value":1}
  first_3:usize = int.add.checked(next_3,literal163_3)
  literal164_3:u64 = const() {"value":0}
  branch ok_3 digit(s_3,d_3,first_3,after_3,stop_3,slot_3,literal164_3,literal158_3) reject()
block digit(s_4:mutbuf,d_4:mutbuf,i_4:usize,after_4:usize,stop_4:usize,slot_4:usize,current_4:u64,count_4:usize)
  fits_4:bool = compare.lt(i_4,stop_4)
  branch fits_4 load(s_4,d_4,i_4,after_4,stop_4,slot_4,current_4,count_4) reject()
block load(s_5:mutbuf,d_5:mutbuf,i_5:usize,after_5:usize,stop_5:usize,slot_5:usize,current_5:u64,count_5:usize)
  c_5:u8 = buffer.load(s_5,i_5)
  literal165_5:u8 = const() {"value":93}
  close_5:bool = compare.eq(c_5,literal165_5)
  literal166_5:usize = const() {"value":1}
  next_5:usize = int.add.checked(i_5,literal166_5)
  branch close_5 done(d_5,next_5,after_5,slot_5,current_5,count_5) check(s_5,d_5,next_5,after_5,stop_5,slot_5,current_5,count_5,c_5)
block check(s_6:mutbuf,d_6:mutbuf,i_6:usize,after_6:usize,stop_6:usize,slot_6:usize,current_6:u64,count_6:usize,c_6:u8)
  literal167_6:u8 = const() {"value":48}
  lower_6:bool = compare.ge(c_6,literal167_6)
  literal168_6:u8 = const() {"value":57}
  upper_6:bool = compare.le(c_6,literal168_6)
  valid_6:bool = bool.and(lower_6,upper_6)
  literal169_6:usize = const() {"value":3}
  short_6:bool = compare.lt(count_6,literal169_6)
  literal170_6:usize = const() {"value":0}
  first_6:bool = compare.eq(count_6,literal170_6)
  literal171_6:u64 = const() {"value":0}
  nonzero_6:bool = compare.ne(current_6,literal171_6)
  canonical_6:bool = bool.or(first_6,nonzero_6)
  fits_6:bool = bool.and(short_6,canonical_6)
  ok_6:bool = bool.and(fits_6,valid_6)
  branch ok_6 append(s_6,d_6,i_6,after_6,stop_6,slot_6,current_6,count_6,c_6) reject()
block append(s_7:mutbuf,d_7:mutbuf,i_7:usize,after_7:usize,stop_7:usize,slot_7:usize,current_7:u64,count_7:usize,c_7:u8)
  ch_7:u64 = int.cast(c_7) {"mode":"wrap"}
  literal172_7:u64 = const() {"value":48}
  digit_7:u64 = int.sub.checked(ch_7,literal172_7)
  literal173_7:u64 = const() {"value":10}
  tens_7:u64 = int.mul.checked(current_7,literal173_7)
  value_7:u64 = int.add.checked(tens_7,digit_7)
  literal174_7:usize = const() {"value":1}
  more_7:usize = int.add.checked(count_7,literal174_7)
  jump digit(s_7,d_7,i_7,after_7,stop_7,slot_7,value_7,more_7)
block done(d_8:mutbuf,next_8:usize,after_8:usize,slot_8:usize,current_8:u64,count_8:usize)
  literal175_8:usize = const() {"value":0}
  digits_8:bool = compare.gt(count_8,literal175_8)
  literal176_8:u64 = const() {"value":512}
  bounded_8:bool = compare.lt(current_8,literal176_8)
  valid_8:bool = bool.and(digits_8,bounded_8)
  _ = buffer.store.u64.le(d_8,slot_8,current_8)
  written_8:usize = select(valid_8,after_8,literal175_8)
  consumed_8:usize = select(valid_8,next_8,literal175_8)
  ret(consumed_8,written_8)
block reject()
  literal177_9:usize = const() {"value":0}
  ret(literal177_9,literal177_9)
end
fn qorigin_registry(src_0:readbuf,dst_0:mutbuf,index_0:usize,tail_0:usize,begin_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(src_0:readbuf,dst_0:mutbuf,index_0:usize,tail_0:usize,begin_0:usize)
  literal178_0:usize = const() {"value":113}
  profile_0:usize = int.add.checked(begin_0,literal178_0)
  literal179_0:usize = const() {"value":161}
  entries_0:usize = int.add.checked(begin_0,literal179_0)
  literal180_0:u64 = const() {"value":2}
  version_0:u64 = call(src_0,profile_0,literal180_0) {"function":"qlookup"}
  literal181_0:u64 = const() {"value":5}
  functions_0:u64 = call(src_0,entries_0,literal181_0) {"function":"qlookup"}
  literal182_0:u64 = const() {"value":4}
  v4_0:bool = compare.eq(version_0,literal182_0)
  literal183_0:u64 = const() {"value":0}
  expected_0:u64 = select(v4_0,functions_0,literal183_0)
  count_0:u64 = call(src_0,index_0,literal181_0) {"function":"qlookup"}
  exact_0:bool = compare.eq(count_0,expected_0)
  literal184_0:u64 = const() {"value":64}
  fits_0:bool = compare.le(count_0,literal184_0)
  valid_0:bool = bool.and(exact_0,fits_0)
  start_0:usize = call(dst_0,tail_0,count_0) {"function":"qarray"}
  literal185_0:usize = const() {"value":16}
  first_0:usize = int.add.checked(index_0,literal185_0)
  branch valid_0 loop(src_0,dst_0,first_0,start_0,tail_0,begin_0,count_0) reject()
block loop(s_1:readbuf,d_1:mutbuf,i_1:usize,j_1:usize,tail_1:usize,limit_1:usize,left_1:u64)
  literal186_1:u64 = const() {"value":0}
  done_1:bool = compare.eq(left_1,literal186_1)
  branch done_1 finish(s_1,d_1,i_1,j_1,tail_1) guard(s_1,d_1,i_1,j_1,tail_1,limit_1,left_1)
block guard(s_2:readbuf,d_2:mutbuf,i_2:usize,j_2:usize,tail_2:usize,limit_2:usize,left_2:u64)
  literal187_2:u64 = const() {"value":5}
  tag_2:u64 = call(s_2,i_2,literal187_2) {"function":"qlookup"}
  literal188_2:u64 = const() {"value":2}
  pair_2:bool = compare.eq(tag_2,literal188_2)
  literal189_2:usize = const() {"value":399800}
  space_2:bool = compare.lt(j_2,literal189_2)
  ok_2:bool = bool.and(pair_2,space_2)
  branch ok_2 row(s_2,d_2,i_2,j_2,tail_2,limit_2,left_2) reject()
block row(s_3:readbuf,d_3:mutbuf,i_3:usize,j_3:usize,tail_3:usize,limit_3:usize,left_3:u64)
  literal190_3:usize = const() {"value":16}
  key_3:usize = int.add.checked(i_3,literal190_3)
  literal191_3:usize = const() {"value":32}
  list_3:usize = int.add.checked(i_3,literal191_3)
  literal192_3:usize = const() {"value":48}
  first_3:usize = int.add.checked(i_3,literal192_3)
  literal193_3:u64 = const() {"value":5}
  count_3:u64 = call(s_3,list_3,literal193_3) {"function":"qlookup"}
  literal194_3:u64 = const() {"value":64}
  small_3:bool = compare.le(count_3,literal194_3)
  literal195_3:u64 = const() {"value":2}
  begin_3:usize = call(d_3,j_3,literal195_3) {"function":"qarray"}
  after_3:usize = call(s_3,d_3,key_3,begin_3,limit_3) {"function":"qcopy_name"}
  name_3:bool = compare.gt(after_3,begin_3)
  valid_3:bool = bool.and(small_3,name_3)
  branch valid_3 slots(s_3,d_3,first_3,j_3,tail_3,limit_3,left_3,count_3,after_3) reject()
block slots(s_4:readbuf,d_4:mutbuf,i_4:usize,j_4:usize,tail_4:usize,limit_4:usize,left_4:u64,count_4:u64,after_4:usize)
  start_4:usize = call(d_4,after_4,count_4) {"function":"qarray"}
  jump slot(s_4,d_4,i_4,start_4,j_4,tail_4,limit_4,left_4,count_4,after_4)
block slot(s_5:readbuf,d_5:mutbuf,i_5:usize,j_5:usize,row_5:usize,tail_5:usize,limit_5:usize,left_5:u64,count_5:u64,base_5:usize)
  literal196_5:u64 = const() {"value":0}
  done_5:bool = compare.eq(count_5,literal196_5)
  branch done_5 complete(s_5,d_5,i_5,j_5,row_5,tail_5,limit_5,left_5,base_5) decode(s_5,d_5,i_5,j_5,row_5,tail_5,limit_5,left_5,count_5,base_5)
block decode(s_6:readbuf,d_6:mutbuf,i_6:usize,j_6:usize,row_6:usize,tail_6:usize,limit_6:usize,left_6:u64,count_6:u64,base_6:usize)
  next_6:usize,after_6:usize = call(s_6,d_6,i_6,j_6) {"function":"qorigin_slot"}
  good_6:bool = compare.gt(after_6,j_6)
  literal197_6:u64 = const() {"value":1}
  rest_6:u64 = int.sub.checked(count_6,literal197_6)
  branch good_6 slot(s_6,d_6,next_6,after_6,row_6,tail_6,limit_6,left_6,rest_6,base_6) reject()
block complete(s_7:readbuf,d_7:mutbuf,i_7:usize,j_7:usize,row_7:usize,tail_7:usize,limit_7:usize,left_7:u64,base_7:usize)
  next_7:usize = call(d_7,base_7,j_7) {"function":"qseal"}
  after_7:usize = call(d_7,row_7,next_7) {"function":"qseal"}
  literal198_7:u64 = const() {"value":1}
  rest_7:u64 = int.sub.checked(left_7,literal198_7)
  jump loop(s_7,d_7,i_7,after_7,tail_7,limit_7,rest_7)
block finish(s_8:readbuf,d_8:mutbuf,i_8:usize,j_8:usize,tail_8:usize)
  end_8:usize = buffer.len(s_8)
  exact_8:bool = compare.eq(end_8,i_8)
  sealed_8:usize = call(d_8,tail_8,j_8) {"function":"qseal"}
  literal199_8:usize = const() {"value":0}
  response_8:usize = select(exact_8,tail_8,literal199_8)
  ret(response_8)
block reject()
  literal200_9:usize = const() {"value":0}
  ret(literal200_9)
end
fn qorigin_slot(s_0:readbuf,d_0:mutbuf,i_0:usize,j_0:usize) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,d_0:mutbuf,i_0:usize,j_0:usize)
  literal201_0:usize = const() {"value":399800}
  fits_0:bool = compare.lt(j_0,literal201_0)
  branch fits_0 inspect(s_0,d_0,i_0,j_0) reject()
block inspect(s_1:readbuf,d_1:mutbuf,i_1:usize,j_1:usize)
  literal202_1:u64 = const() {"value":4}
  nil_1:u64 = call(s_1,i_1,literal202_1) {"function":"qlookup"}
  literal203_1:u64 = const() {"value":0}
  empty_1:bool = compare.eq(nil_1,literal203_1)
  literal204_1:usize = const() {"value":16}
  next_1:usize = int.add.checked(i_1,literal204_1)
  branch empty_1 null(d_1,j_1,next_1) check(s_1,d_1,i_1,j_1,next_1)
block null(d_2:mutbuf,j_2:usize,next_2:usize)
  literal205_2:usize = const() {"value":8}
  size_2:usize = int.add.checked(j_2,literal205_2)
  literal206_2:usize = const() {"value":16}
  after_2:usize = int.add.checked(j_2,literal206_2)
  literal207_2:u64 = const() {"value":0}
  _ = buffer.store.u64.le(d_2,j_2,literal207_2)
  _ = buffer.store.u64.le(d_2,size_2,literal207_2)
  ret(next_2,after_2)
block check(s_3:readbuf,d_3:mutbuf,i_3:usize,j_3:usize,next_3:usize)
  literal208_3:u64 = const() {"value":5}
  pair_3:u64 = call(s_3,i_3,literal208_3) {"function":"qlookup"}
  literal209_3:u64 = const() {"value":1}
  length_3:u64 = call(s_3,next_3,literal209_3) {"function":"qlookup"}
  literal210_3:u64 = const() {"value":2}
  arity_3:bool = compare.eq(pair_3,literal210_3)
  literal211_3:u64 = const() {"value":0}
  low_3:bool = compare.gt(length_3,literal211_3)
  literal212_3:u64 = const() {"value":128}
  high_3:bool = compare.le(length_3,literal212_3)
  short_3:bool = bool.and(low_3,high_3)
  ok_3:bool = bool.and(arity_3,short_3)
  literal213_3:usize = const() {"value":16}
  first_3:usize = int.add.checked(next_3,literal213_3)
  branch ok_3 position(s_3,d_3,j_3,first_3,length_3) reject()
block position(s_4:readbuf,d_4:mutbuf,j_4:usize,first_4:usize,length_4:u64)
  size_4:usize = int.cast(length_4) {"mode":"wrap"}
  offset_4:usize = int.add.checked(first_4,size_4)
  literal214_4:u64 = const() {"value":2}
  value_4:u64 = call(s_4,offset_4,literal214_4) {"function":"qlookup"}
  literal215_4:u64 = const() {"value":512}
  bounded_4:bool = compare.lt(value_4,literal215_4)
  branch bounded_4 copy(s_4,d_4,j_4,first_4,size_4,offset_4,value_4) reject()
block copy(s_5:readbuf,d_5:mutbuf,j_5:usize,first_5:usize,size_5:usize,offset_5:usize,value_5:u64)
  literal216_5:u64 = const() {"value":2}
  name_5:usize = call(d_5,j_5,literal216_5) {"function":"qarray"}
  literal217_5:usize = const() {"value":16}
  at_5:usize = int.add.checked(name_5,literal217_5)
  end_5:usize = int.add.checked(at_5,size_5)
  literal218_5:u64 = const() {"value":4}
  _ = buffer.store.u64.le(d_5,name_5,literal218_5)
  _ = buffer.copy_range(d_5,s_5,at_5,first_5,size_5)
  slot_5:usize = call(d_5,name_5,end_5) {"function":"qseal"}
  _ = buffer.store.u64.le(d_5,slot_5,literal216_5)
  begin_5:usize = int.add.checked(slot_5,literal217_5)
  after_5:usize = call(d_5,begin_5,value_5) {"function":"qdecimal"}
  stop_5:usize = call(d_5,slot_5,after_5) {"function":"qseal"}
  sealed_5:usize = call(d_5,j_5,stop_5) {"function":"qseal"}
  next_5:usize = int.add.checked(offset_5,literal217_5)
  ret(next_5,sealed_5)
block reject()
  literal219_6:usize = const() {"value":0}
  ret(literal219_6,literal219_6)
end
fn qorigin_send(packet_0:readbuf,tokens_0:mutbuf,output_0:mutbuf,kind_0:u64,size_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(packet_0:readbuf,tokens_0:mutbuf,output_0:mutbuf,kind_0:u64,size_0:usize)
  literal220_0:u64 = const() {"value":4}
  origin_0:bool = compare.eq(kind_0,literal220_0)
  branch origin_0 prepare(packet_0,tokens_0,output_0,size_0) ordinary(packet_0,tokens_0,output_0,kind_0,size_0)
block prepare(p_1:readbuf,t_1:mutbuf,o_1:mutbuf,n_1:usize)
  written_1:usize = call(p_1,t_1,o_1,n_1) {"function":"qorigin_request"}
  ret(written_1)
block ordinary(p_2:readbuf,t_2:mutbuf,o_2:mutbuf,k_2:u64,n_2:usize)
  written_2:usize = call(p_2,t_2,o_2,k_2,n_2) {"function":"qrequest"}
  ret(written_2)
end
fn qorigin_receive(input_0:mutbuf,size_0:u32,session_0:mutbuf,output_0:mutbuf,id_0:u64,kind_0:u64) -> (usize) effects(read,write,trap) entry(start)
block start(input_0:mutbuf,size_0:u32,session_0:mutbuf,output_0:mutbuf,id_0:u64,kind_0:u64)
  literal221_0:u64 = const() {"value":4}
  origin_0:bool = compare.eq(kind_0,literal221_0)
  branch origin_0 prepare(input_0,size_0,output_0,id_0) ordinary(input_0,size_0,session_0,output_0,id_0,kind_0)
block prepare(d_1:mutbuf,n_1:u32,t_1:mutbuf,req_1:u64)
  written_1:usize = call(d_1,n_1,t_1,req_1) {"function":"qorigin_response"}
  ret(written_1)
block ordinary(d_2:mutbuf,n_2:u32,s_2:mutbuf,t_2:mutbuf,req_2:u64,k_2:u64)
  written_2:usize = call(d_2,n_2,s_2,t_2,req_2,k_2) {"function":"qresponse"}
  ret(written_2)
end
